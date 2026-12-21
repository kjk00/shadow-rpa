"""REQ-DATA-002: bounded decoding of one given synthetic JSONL row.

This pure decoder establishes no file completeness, source authority or rights.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import re


_LIMITS = ("max_bytes", "max_nodes", "max_text_codepoints",
           "max_depth", "max_integer_bits")
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_FORMAT = "INVALID_SYNTHETIC_ROW_FORMAT"
_STOPPED = "SYNTHETIC_ROW_CHECKPOINT_STOPPED"
_CLOSED = "SYNTHETIC_ROW_CONTEXT_CLOSED"


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _Object:
    items: tuple


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _Array:
    items: tuple


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class SyntheticRowDecision:
    """Identity result with private immutable content and explicit copying."""

    passed: bool
    error_code: str | None
    _occurrence: str | None = None
    _content: _Object | None = None

    def __repr__(self) -> str:
        return ("SyntheticRowDecision(passed=" + repr(self.passed)
                + ", error_code=" + repr(self.error_code) + ")")

    def copy_row(self) -> dict | None:
        if not self.passed:
            return None
        root = {}
        # Each continuation consumes one child, never schedules all siblings.
        stack = [(iter(self._content.items), root, True)]
        while stack:
            iterator, target, is_object = stack[-1]
            try:
                item = next(iterator)
            except StopIteration:
                stack.pop()
                continue
            if is_object:
                key, value = item
            else:
                value = item
            kind = type(value)
            if kind is _Object:
                copied = {}
            elif kind is _Array:
                copied = []
            else:
                copied = value
            if is_object:
                target[key] = copied
            else:
                target.append(copied)
            if kind is _Object or kind is _Array:
                stack.append((iter(value.items), copied, kind is _Object))
        return {"occurrence_id": self._occurrence, "value": root}


class _Rejected(Exception):
    def __init__(self, code: str):
        self.code = code


def _fail(code: str = _FORMAT):
    raise _Rejected(code)


def _uuid(value: object) -> bool:
    return type(value) is str and len(value) == 36 and _UUID.fullmatch(value) is not None


def _policy_limits(policy: object) -> tuple | None:
    if type(policy) is not dict or len(policy) != len(_LIMITS):
        return None
    if any(type(key) is not str for key in policy):
        return None
    if set(policy) != set(_LIMITS):
        return None
    limits = tuple(policy[key] for key in _LIMITS)
    if any(type(limit) is not int or limit < 0 for limit in limits):
        return None
    return limits


class _RowLedger:
    """Trusted, serial context; only payload nodes and text accumulate."""

    __slots__ = ("_limits", "_nodes", "_text", "_failed")

    def __init__(self, *, policy: object):
        limits = _policy_limits(policy)
        if limits is None:
            raise ValueError("INVALID_SYNTHETIC_ROW_CONTEXT")
        self._limits = limits
        self._nodes = self._text = 0
        self._failed = False

    @property
    def nodes_used(self) -> int:
        return self._nodes

    @property
    def text_codepoints_used(self) -> int:
        return self._text

    @property
    def failed(self) -> bool:
        return self._failed

    def __repr__(self) -> str:
        return ("_RowLedger(nodes_used=" + repr(self._nodes)
                + ", text_codepoints_used=" + repr(self._text)
                + ", failed=" + repr(self._failed) + ")")


class _RowCheckpoint:
    """Deterministic microstep cutoff, deliberately without a clock."""

    __slots__ = ("_stop", "_steps", "_stopped", "_ordinals", "_trace")

    def __init__(self, *, stop_before_step: object):
        if (stop_before_step is not None
                and (type(stop_before_step) is not int or stop_before_step < 0)):
            raise ValueError("INVALID_SYNTHETIC_ROW_CONTEXT")
        self._stop = stop_before_step
        self._steps = 0
        self._stopped = False
        self._ordinals = {}
        self._trace = []

    @property
    def steps_completed(self) -> int:
        return self._steps

    @property
    def stopped(self) -> bool:
        return self._stopped

    def copy_trace(self) -> tuple:
        return tuple(self._trace)

    def __repr__(self) -> str:
        return ("_RowCheckpoint(steps_completed=" + repr(self._steps)
                + ", stopped=" + repr(self._stopped) + ")")

    def _guard(self):
        if self._stopped or (self._stop is not None and self._steps >= self._stop):
            self._stopped = True
            _fail(_STOPPED)

    def _visit(self, stage: str):
        self._guard()
        ordinal = self._ordinals.get(stage, 0)
        self._trace.append((stage, ordinal, self._steps))
        self._ordinals[stage] = ordinal + 1
        self._steps += 1


class _Frame:
    __slots__ = ("object", "items", "seen", "state", "depth", "key")

    def __init__(self, is_object: bool, depth: int):
        self.object = is_object
        self.items = []
        self.seen = set() if is_object else None
        self.state = "first"
        self.depth = depth
        self.key = None

    def append(self, value, checkpoint: _RowCheckpoint):
        if self.object:
            checkpoint._visit("freeze_node")  # Object key.
        kind = type(value)
        if kind is not _Object and kind is not _Array:
            checkpoint._visit("freeze_node")
        if self.object:
            self.items.append((self.key, value))
        else:
            self.items.append(value)
        self.state = "after"

    def freeze(self, checkpoint: _RowCheckpoint):
        checkpoint._visit("freeze_node")  # This container, after children.
        checkpoint._visit("freeze_before")
        frozen = _Object(tuple(self.items)) if self.object else _Array(tuple(self.items))
        checkpoint._visit("freeze_after")
        return frozen


class _Parser:
    __slots__ = ("source", "size", "index", "ledger", "checkpoint",
                 "max_nodes", "max_text", "max_depth", "max_bits")

    def __init__(self, source: str, ledger: _RowLedger, checkpoint: _RowCheckpoint):
        self.source = source
        self.size = len(source)
        self.index = 0
        self.ledger = ledger
        self.checkpoint = checkpoint
        _, self.max_nodes, self.max_text, self.max_depth, self.max_bits = ledger._limits

    def whitespace(self):
        while self.index < self.size and self.source[self.index] in " \t":
            self.checkpoint._visit("syntax_char")
            self.index += 1

    def peek(self):
        self.whitespace()
        return self.source[self.index] if self.index < self.size else ""

    def take(self, expected: str):
        if self.peek() != expected:
            _fail()
        self.checkpoint._visit("syntax_char")
        self.index += 1

    def charge(self, depth: int):
        # Token-entry charges belong to the next scanner/structure step.
        self.checkpoint._guard()
        if depth > self.max_depth:
            _fail("SYNTHETIC_ROW_DEPTH_EXCEEDED")
        if self.ledger._nodes >= self.max_nodes:
            _fail("SYNTHETIC_ROW_NODE_BUDGET_EXCEEDED")
        self.ledger._nodes += 1

    def hex4(self, start: int):
        if start + 4 > self.size:
            return None
        value = 0
        for offset in range(4):
            self.checkpoint._visit("escape_digit")
            char = self.source[start + offset]
            if "0" <= char <= "9":
                digit = ord(char) - 48
            elif "a" <= char <= "f":
                digit = ord(char) - 87
            elif "A" <= char <= "F":
                digit = ord(char) - 55
            else:
                return None
            value = value * 16 + digit
        return value

    def string(self, *, payload: bool, maximum: int = 0):
        self.take('"')
        chars = []
        count = 0
        while self.index < self.size:
            char = self.source[self.index]
            if char == '"':
                self.checkpoint._visit("syntax_char")
                self.index += 1
                return "".join(chars)
            self.checkpoint._visit("string_scan")
            self.index += 1
            if ord(char) < 32:
                _fail()
            if char == "\\":
                if self.index >= self.size:
                    _fail()
                self.checkpoint._visit("string_scan")
                escape = self.source[self.index]
                self.index += 1
                if escape == "u":
                    point = self.hex4(self.index)
                    if point is None:
                        _fail()
                    self.index += 4
                    # Only a complete valid low escape joins a high surrogate.
                    if (0xD800 <= point <= 0xDBFF
                            and self.source.startswith("\\u", self.index)):
                        low = self.hex4(self.index + 2)
                        if low is not None and 0xDC00 <= low <= 0xDFFF:
                            self.checkpoint._visit("string_scan")
                            self.checkpoint._visit("string_scan")
                            point = 0x10000 + ((point - 0xD800) << 10) + low - 0xDC00
                            self.index += 6
                    char = chr(point)
                elif escape in '"\\/':
                    char = escape
                elif escape == "b":
                    char = "\b"
                elif escape == "f":
                    char = "\f"
                elif escape == "n":
                    char = "\n"
                elif escape == "r":
                    char = "\r"
                elif escape == "t":
                    char = "\t"
                else:
                    _fail()
            self.checkpoint._visit("string_codepoint")
            if payload:
                if self.ledger._text >= self.max_text:
                    _fail("SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED")
                self.ledger._text += 1
            elif count >= maximum:
                _fail()
            count += 1
            chars.append(char)
        _fail()

    def delimiter(self, index: int):
        return index == self.size or self.source[index] in " \t,]}"

    def number(self):
        end = self.index
        state = "start"
        is_float = False
        # One inspected character per step, including the terminal delimiter.
        while True:
            self.checkpoint._visit("number_scan")
            char = self.source[end] if end < self.size else ""
            digit = bool(char) and "0" <= char <= "9"
            if state == "start" or state == "sign":
                if state == "start" and char == "-":
                    state = "sign"
                elif char == "0":
                    state = "zero"
                elif digit:
                    state = "integer"
                else:
                    _fail()
            elif state == "zero" or state == "integer":
                if state == "integer" and digit:
                    pass
                elif char == ".":
                    state = "fraction_start"
                    is_float = True
                elif char == "e" or char == "E":
                    state = "exponent_start"
                    is_float = True
                elif self.delimiter(end):
                    break
                else:
                    _fail()
            elif state == "fraction_start":
                if not digit:
                    _fail()
                state = "fraction"
            elif state == "fraction":
                if digit:
                    pass
                elif char == "e" or char == "E":
                    state = "exponent_start"
                elif self.delimiter(end):
                    break
                else:
                    _fail()
            elif state == "exponent_start" or state == "exponent_sign":
                if state == "exponent_start" and (char == "+" or char == "-"):
                    state = "exponent_sign"
                elif digit:
                    state = "exponent_digits"
                else:
                    _fail()
            elif state == "exponent_digits":
                if digit:
                    pass
                elif self.delimiter(end):
                    break
                else:
                    _fail()
            end += 1
        if is_float:
            self.checkpoint._visit("float_before")
            value = float(self.source[self.index:end])
            if not math.isfinite(value):
                _fail()
            self.checkpoint._visit("float_after")
        else:
            negative = self.source[self.index] == "-"
            start = self.index + (1 if negative else 0)
            value = 0
            for index in range(start, end):
                self.checkpoint._visit("integer_digit")
                digit = ord(self.source[index]) - 48
                value = value * 10 + digit
                if value.bit_length() > self.max_bits:
                    _fail("SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED")
            if negative:
                value = -value
        self.index = end
        return value

    def value(self, depth: int):
        char = self.peek()
        if not char or char not in '{["-0123456789tfn':
            _fail()
        self.charge(depth)
        if char == "{" or char == "[":
            self.checkpoint._visit("syntax_char")
            self.index += 1
            return _Frame(char == "{", depth)
        if char == '"':
            return self.string(payload=True)
        if char == "-" or "0" <= char <= "9":
            return self.number()
        token, result = {"t": ("true", True), "f": ("false", False),
                         "n": ("null", None)}[char]
        for expected in token:
            self.checkpoint._visit("syntax_char")
            if self.index >= self.size or self.source[self.index] != expected:
                _fail()
            self.index += 1
        if not self.delimiter(self.index):
            _fail()
        return result

    def payload(self):
        if self.peek() != "{":
            _fail()
        stack = [self.value(0)]
        while stack:
            frame = stack[-1]
            char = self.peek()
            close = "}" if frame.object else "]"
            if ((frame.state == "first" or frame.state == "after")
                    and char == close):
                self.checkpoint._visit("syntax_char")
                self.index += 1
                completed = frame.freeze(self.checkpoint)
                stack.pop()
                if not stack:
                    return completed
                stack[-1].append(completed, self.checkpoint)
                continue
            if frame.state == "after":
                if char != ",":
                    _fail()
                self.checkpoint._visit("syntax_char")
                self.index += 1
                frame.state = "required"
                continue
            if frame.object and frame.state != "value":
                if char != '"':
                    _fail()
                self.charge(frame.depth + 1)
                key = self.string(payload=True)
                if key in frame.seen:
                    _fail()
                frame.seen.add(key)
                frame.key = key
                self.take(":")
                frame.state = "value"
                continue
            child = self.value(frame.depth + 1)
            if type(child) is _Frame:
                stack.append(child)
            else:
                frame.append(child, self.checkpoint)
        _fail()

    def row(self):
        self.take("{")
        seen = set()
        occurrence = content = None
        if self.peek() == "}":
            _fail()
        while True:
            key = self.string(payload=False, maximum=13)
            if key in seen or key not in ("occurrence_id", "value"):
                _fail()
            seen.add(key)
            self.take(":")
            if key == "occurrence_id":
                occurrence = self.string(payload=False, maximum=36)
                if not _uuid(occurrence):
                    _fail()
            else:
                content = self.payload()
            char = self.peek()
            if char == "}":
                self.checkpoint._visit("syntax_char")
                self.index += 1
                break
            self.take(",")
        if len(seen) != 2 or self.peek() != "":
            _fail()
        return occurrence, content


def _decode_synthetic_row_shared(
    raw: object, *, expected_occurrence_id: object,
    ledger: object, checkpoint: object,
) -> SyntheticRowDecision:
    """Decode a given row with trusted, serial ADR-0041 contexts."""
    invalid = "INVALID_SYNTHETIC_ROW_INPUT"
    if type(ledger) is not _RowLedger or type(checkpoint) is not _RowCheckpoint:
        return SyntheticRowDecision(False, invalid)
    if not _uuid(expected_occurrence_id) or type(raw) is not bytes:
        return SyntheticRowDecision(False, invalid)
    if ledger._failed:
        return SyntheticRowDecision(False, _CLOSED)
    try:
        checkpoint._visit("entry")
        size = len(raw)
        if size > ledger._limits[0]:
            _fail("SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED")
        if not size:
            _fail()
        for index in range(size):
            checkpoint._visit("framing_byte")
            byte = raw[index]
            if byte == 13 or (byte == 10 and index != size - 1):
                _fail()
            if index == size - 1 and byte != 10:
                _fail()
        if size == 1:
            _fail()
        checkpoint._visit("utf8_before")
        try:
            source = raw[:-1].decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            _fail("INVALID_SYNTHETIC_ROW_ENCODING")
        checkpoint._visit("utf8_after")
        if source.startswith("\ufeff"):
            _fail("INVALID_SYNTHETIC_ROW_ENCODING")
        occurrence, content = _Parser(source, ledger, checkpoint).row()
        if occurrence != expected_occurrence_id:
            _fail("SYNTHETIC_ROW_OCCURRENCE_MISMATCH")
        checkpoint._visit("before_result")
    except _Rejected as rejected:
        ledger._failed = True
        return SyntheticRowDecision(False, rejected.code)
    return SyntheticRowDecision(True, None, occurrence, content)


def decode_synthetic_row(
    raw: object, *, expected_occurrence_id: object, policy: object,
) -> SyntheticRowDecision:
    """Decode ADR-0039's given row with fresh unlimited private contexts."""
    try:
        ledger = _RowLedger(policy=policy)
    except ValueError:
        return SyntheticRowDecision(False, "INVALID_SYNTHETIC_ROW_INPUT")
    return _decode_synthetic_row_shared(
        raw, expected_occurrence_id=expected_occurrence_id, ledger=ledger,
        checkpoint=_RowCheckpoint(stop_before_step=None),
    )
