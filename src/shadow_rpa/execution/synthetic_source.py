"""REQ-DATA-002: bounded synthetic source runtime (ADR-0054/0055 minimal slices).

The module creates its own dedicated roots, validates a frozen control plane,
and performs bounded read, publish and original-key recovery over synthetic
fixtures. It performs no network, database, browser or credential access and
exposes no workflow/Agent construction surface.
"""
from __future__ import annotations

import ctypes
import errno
from dataclasses import dataclass
import hashlib
import os
import stat
import sys
import threading
import time
import uuid

from shadow_rpa.execution.synthetic_row import (
    _RowLedger, _RowCheckpoint, _decode_synthetic_row_shared,
)

__all__ = [
    "RuntimeCreationDecision",
    "SyntheticRuntime",
    "SyntheticControlFixture",
    "SyntheticClock",
    "SyntheticProbe",
    "create_synthetic_runtime",
]

_INVALID_POLICY = "INVALID_SYNTHETIC_READ_POLICY"
_INVALID_CONTROL = "INVALID_SYNTHETIC_CONTROL_INPUT"
_UNAVAILABLE = "SYNTHETIC_SOURCE_UNAVAILABLE"
_TRUST = "SYNTHETIC_TRUST_UNAVAILABLE"
_FORMAT = "SYNTHETIC_FORMAT_UNSUPPORTED"
_BUDGET = "SYNTHETIC_BUDGET_EXCEEDED"
_PACKAGE = "SYNTHETIC_PACKAGE_INVALID"
_SNAPSHOT = "SYNTHETIC_SNAPSHOT_CHANGED"
_REGISTRATION = "SYNTHETIC_REGISTRATION_CONFLICT"
_CLEANUP_MAX_DEPTH = 8

_POLICY_KEYS = (
    "max_catalog_bytes", "max_file_bytes", "max_package_bytes", "max_io_bytes",
    "max_directory_entries", "max_files", "max_occurrences",
    "max_payload_nodes", "max_payload_text_codepoints", "max_payload_depth",
    "max_payload_integer_bits", "max_read_ms", "max_recovery_attempts",
    "max_recovery_ms",
)
_SUBJECT_KEYS = frozenset(
    ("subject_id", "authorization_revision", "publish_handles", "read_handles"))
_OUTPUT_KEYS = frozenset((
    "output_handle", "definition_id", "tenant_id", "account_id", "output_slot",
    "source_kind", "entity", "publisher_id", "publisher_version",
    "authorization_revision_at_publish", "job_id", "attempt_id",
    "producer_record_id", "package_id", "manifest_id", "manifest_revision",
    "registration_id", "fencing_token", "producer_step_id",
    "producer_step_ordinal", "package_revision", "manifest_sha256",
    "producer_state", "producer_committed",
))
_TRUST_KEYS = frozenset((
    "publisher_id", "publisher_version", "publisher_epoch", "catalog_epoch",
    "format_epoch", "catalog_format_version", "format_version",
    "publisher_trusted", "catalog_trusted", "format_trusted",
))
_STR_FIELDS = frozenset((
    "output_handle", "definition_id", "tenant_id", "account_id", "output_slot",
    "source_kind", "entity", "publisher_id", "publisher_version",
    "authorization_revision_at_publish",
))
_UUID_FIELDS = frozenset((
    "job_id", "attempt_id", "producer_record_id", "package_id", "manifest_id",
    "manifest_revision", "registration_id",
))
_PROBE_STAGES = frozenset((
    "root_locate", "catalog_open", "catalog_read", "catalog_validated",
    "manifest_open", "manifest_read", "manifest_validated", "directory_next",
    "shard_open", "shard_read", "row_token", "before_final_snapshot",
    "before_final_qualification", "package_before_publish", "package_after_publish",
    "catalog_before_publish", "catalog_after_publish", "before_response",
    "recovery_before_lookup", "cleanup_before_remove",
))
_PROBE_ACTIONS = frozenset((
    "barrier", "advance_time", "raise_before_effect", "raise_after_effect",
    "drop_response",
))
_BEFORE_STAGES = frozenset(("package_before_publish", "catalog_before_publish"))
_AFTER_STAGES = frozenset(("package_after_publish", "catalog_after_publish"))
_HEX = frozenset("0123456789abcdef")
_UUID_LEN = 36
_READ_STAGES = frozenset(("catalog_read", "manifest_read", "shard_read"))
_FILE_ROLES = frozenset(("catalog", "manifest", "shard"))

_CATALOG_FORMAT = "shadow-rpa.synthetic-catalog"
_MANIFEST_FORMAT = "shadow-rpa.synthetic-package"
_CATALOG_KEYS = frozenset((
    "catalog_format", "catalog_format_version", "registration_id", "package_id",
    "package_revision", "manifest_id", "manifest_revision", "manifest_sha256",
    "format_version", "package_relative_path", "output_binding",
    "producer_record_id", "publisher_id", "publisher_version",
    "authorization_revision_at_publish",
))
_BINDING_KEYS = frozenset((
    "tenant_id", "account_id", "job_id", "attempt_id", "fencing_token",
    "definition_id", "producer_step_id", "producer_step_ordinal", "output_slot",
    "source_kind", "entity",
))
_MANIFEST_KEYS = frozenset((
    "format", "format_version", "package_id", "package_revision", "manifest_id",
    "manifest_revision", "output_binding", "shards",
))
_SHARD_KEYS = frozenset((
    "shard_id", "ordinal", "path", "sha256", "occurrences",
))
_META_STRING_MAX = 256
_CHUNK = 4096


class _ReaderStop(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _fail(code: str = _PACKAGE):
    raise _ReaderStop(code)


def _native_str(value, *, low=1, high=None):
    if type(value) is not str:
        return False
    size = len(value)
    return size >= low and (high is None or size <= high)


def _uuid(value):
    if not _native_str(value, low=_UUID_LEN, high=_UUID_LEN):
        return False
    for index, ch in enumerate(value):
        if index in (8, 13, 18, 23):
            if ch != "-":
                return False
        elif ch not in _HEX:
            return False
    return True


def _sha(value):
    return _native_str(value, low=64, high=64) and all(ch in _HEX for ch in value)


def _bounded_decimal(value):
    if type(value) is not int or value < 0 or value.bit_length() > 64:
        return None
    return str(value)


def _native_copy(value):
    kind = type(value)
    if kind is dict:
        return {key: _native_copy(item) for key, item in value.items()}
    if kind is list:
        return [_native_copy(item) for item in value]
    return value


def _validate_policy(policy):
    """Return a frozen tuple of 14 ints, or None. No hooks on unknown values."""
    if type(policy) is not dict or len(policy) != len(_POLICY_KEYS):
        return None
    for key in policy:
        if type(key) is not str:
            return None
    if frozenset(policy) != frozenset(_POLICY_KEYS):
        return None
    values = []
    for key in _POLICY_KEYS:
        value = policy[key]
        if type(value) is not int or value < 0:
            return None
        values.append(value)
    return tuple(values)


def _exact_dict(value, keys):
    if type(value) is not dict or len(value) != len(keys):
        return False
    for key in value:
        if type(key) is not str:
            return False
    return frozenset(value) == keys


def _validate_output(record):
    if not _exact_dict(record, _OUTPUT_KEYS):
        return False
    for key in _STR_FIELDS:
        if not _native_str(record[key]):
            return False
    for key in _UUID_FIELDS:
        if not _uuid(record[key]):
            return False
    if not _native_str(record["fencing_token"]):
        return False
    if not _native_str(record["producer_step_id"]):
        return False
    if type(record["producer_step_ordinal"]) is not int or record["producer_step_ordinal"] < 0:
        return False
    if type(record["package_revision"]) is not int or record["package_revision"] < 1:
        return False
    if record["package_revision"].bit_length() > 64:
        return False
    if not _sha(record["manifest_sha256"]):
        return False
    return (record["producer_state"] == "succeeded"
            and type(record["producer_state"]) is str
            and record["producer_committed"] is True
            and type(record["producer_committed"]) is bool)


def _validate_trust(record):
    if not _exact_dict(record, _TRUST_KEYS):
        return False
    for key in ("publisher_id", "publisher_version", "publisher_epoch",
                "catalog_epoch", "format_epoch"):
        if not _native_str(record[key]):
            return False
    for key in ("catalog_format_version", "format_version"):
        if type(record[key]) is not int or record[key] != 1:
            return False
    for key in ("publisher_trusted", "catalog_trusted", "format_trusted"):
        if type(record[key]) is not bool:
            return False
    return True


def _validate_subject(record, outputs):
    if not _exact_dict(record, _SUBJECT_KEYS):
        return False
    if not _native_str(record["subject_id"]) or not _native_str(record["authorization_revision"]):
        return False
    for key in ("publish_handles", "read_handles"):
        handles = record[key]
        if type(handles) is not tuple:
            return False
        seen = set()
        for handle in handles:
            if not _native_str(handle) or handle in seen or handle not in outputs:
                return False
            seen.add(handle)
    return True


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class RuntimeCreationDecision:
    passed: bool
    error_code: str | None
    _runtime: object = None

    def __repr__(self):
        return ("RuntimeCreationDecision(passed=" + repr(self.passed)
                + ", error_code=" + repr(self.error_code) + ")")

    __str__ = __repr__

    def take_runtime(self):
        return self._runtime


class SyntheticClock:
    """Manual or system monotonic clock; advance is the only manual driver."""

    __slots__ = ("_mode", "_ns")

    def __init__(self, *, mode, initial_ns):
        if type(mode) is not str or mode not in ("system", "manual"):
            raise ValueError(_INVALID_CONTROL)
        if type(initial_ns) is not int or initial_ns < 0:
            raise ValueError(_INVALID_CONTROL)
        if mode == "system" and initial_ns != 0:
            raise ValueError(_INVALID_CONTROL)
        object.__setattr__(self, "_mode", mode)
        object.__setattr__(self, "_ns", initial_ns)

    def now(self):
        if self._mode == "system":
            return time.monotonic_ns()
        return self._ns

    def advance(self, *, delta_ns):
        if type(delta_ns) is not int or delta_ns < 0:
            raise ValueError(_INVALID_CONTROL)
        if self._mode != "manual":
            raise ValueError(_INVALID_CONTROL)
        object.__setattr__(self, "_ns", self._ns + delta_ns)

    def __setattr__(self, name, value):
        raise AttributeError("SyntheticClock is read-only")


class SyntheticProbe:
    """Deterministic fault/barrier script with unique stage-ordinals and labels."""

    __slots__ = ("_script", "_ordinals", "_labels", "_events", "_barriers",
                 "_seen", "_lock", "_run_id", "_clock", "_effect")

    def __init__(self, *, script):
        if type(script) is not tuple:
            raise ValueError(_INVALID_CONTROL)
        ordinals = set()
        labels = set()
        frozen = []
        for item in script:
            if type(item) is not dict or len(item) != 4:
                raise ValueError(_INVALID_CONTROL)
            for key in item:
                if type(key) is not str:
                    raise ValueError(_INVALID_CONTROL)
            if frozenset(item) != frozenset(("stage", "ordinal", "action", "argument")):
                raise ValueError(_INVALID_CONTROL)
            stage, ordinal, action, argument = (
                item["stage"], item["ordinal"], item["action"], item["argument"])
            if type(stage) is not str or stage not in _PROBE_STAGES:
                raise ValueError(_INVALID_CONTROL)
            if type(ordinal) is not int or ordinal < 0:
                raise ValueError(_INVALID_CONTROL)
            if type(action) is not str or action not in _PROBE_ACTIONS:
                raise ValueError(_INVALID_CONTROL)
            marker = (stage, ordinal)
            if marker in ordinals:
                raise ValueError(_INVALID_CONTROL)
            ordinals.add(marker)
            if action == "barrier":
                if not _native_str(argument) or argument in labels:
                    raise ValueError(_INVALID_CONTROL)
                labels.add(argument)
            elif action == "advance_time":
                if type(argument) is not int or argument < 0:
                    raise ValueError(_INVALID_CONTROL)
            elif action in ("raise_before_effect", "raise_after_effect"):
                allowed = _BEFORE_STAGES if action == "raise_before_effect" else _AFTER_STAGES
                if stage not in allowed or argument is not None:
                    raise ValueError(_INVALID_CONTROL)
            else:  # drop_response
                if stage != "before_response" or argument is not None:
                    raise ValueError(_INVALID_CONTROL)
            frozen.append(dict(item))
        barriers = {label: (threading.Event(), threading.Event()) for label in labels}
        object.__setattr__(self, "_script", tuple(frozen))
        object.__setattr__(self, "_ordinals", ordinals)
        object.__setattr__(self, "_labels", labels)
        object.__setattr__(self, "_events", [])
        object.__setattr__(self, "_barriers", barriers)
        object.__setattr__(self, "_seen", {})
        object.__setattr__(self, "_lock", threading.RLock())
        object.__setattr__(self, "_run_id", None)
        object.__setattr__(self, "_clock", None)
        object.__setattr__(self, "_effect", 0)

    def _bind(self, *, run_id, clock):
        if not _native_str(run_id) or type(clock) is not SyntheticClock:
            raise ValueError(_INVALID_CONTROL)
        with self._lock:
            object.__setattr__(self, "_run_id", run_id)
            object.__setattr__(self, "_clock", clock)
            object.__setattr__(self, "_seen", {})
            object.__setattr__(self, "_effect", 0)
            for reached, released in self._barriers.values():
                reached.clear()
                released.clear()

    def copy_trace(self):
        with self._lock:
            return [dict(event) for event in self._events]

    def wait_until_barrier(self, *, name, timeout_ms):
        if not _native_str(name) or name not in self._labels:
            raise ValueError(_INVALID_CONTROL)
        if type(timeout_ms) is not int or timeout_ms < 0:
            raise ValueError(_INVALID_CONTROL)
        reached, _ = self._barriers[name]
        limit = time.monotonic_ns() + min(timeout_ms, 5000) * 1_000_000
        while time.monotonic_ns() < limit:
            if reached.wait(timeout=0.01):
                return True
        return False

    def release_barrier(self, *, name):
        if not _native_str(name) or name not in self._labels:
            raise ValueError(_INVALID_CONTROL)
        _, released = self._barriers[name]
        released.set()
        return None

    def close(self):
        with self._lock:
            for reached, released in self._barriers.values():
                reached.set()
                released.set()
        return None

    def _hit(self, *, stage, file_role=None, shard_ordinal=None,
             requested_bytes=0, counters=None, error_code=None,
             deadline=None, effect=None):
        if stage not in _PROBE_STAGES:
            _fail(_UNAVAILABLE)
        if file_role is not None and file_role not in _FILE_ROLES:
            _fail(_UNAVAILABLE)
        with self._lock:
            ordinal = self._seen.get(stage, 0)
            self._seen[stage] = ordinal + 1
            action = None
            argument = None
            for item in self._script:
                if item["stage"] == stage and item["ordinal"] == ordinal:
                    action, argument = item["action"], item["argument"]
                    break
            reached = released_event = None
            if action == "barrier":
                reached, released_event = self._barriers[argument]
                reached.set()
            object.__setattr__(self, "_effect", self._effect + 1)
            effect_ordinal = self._effect
        returned = 0
        raised = None
        value = None
        try:
            if released_event is not None:
                while not released_event.wait(timeout=0.01):
                    if deadline is not None:
                        deadline()
            if action == "advance_time":
                if self._clock is None or self._clock._mode != "manual":
                    _fail(_UNAVAILABLE)
                self._clock.advance(delta_ns=argument)
            if action == "raise_before_effect":
                _fail(_UNAVAILABLE)
            if deadline is not None:
                deadline()
            if effect is not None:
                value = effect()
                if _native_str(value) or isinstance(value, (bytes, bytearray)):
                    returned = len(value)
            if action in ("raise_after_effect", "drop_response"):
                _fail(_UNAVAILABLE)
        except _ReaderStop as stop:
            raised = stop.code
            error_code = raised
        except OSError:
            raised = _UNAVAILABLE
            error_code = raised
        with self._lock:
            snapshot = counters() if callable(counters) else (dict(counters) if counters else {})
            event = dict(
                run_id=self._run_id, stage=stage, ordinal=ordinal,
                file_role=file_role, shard_ordinal=shard_ordinal,
                requested_bytes=requested_bytes, returned_bytes=returned,
                counters=snapshot, error_code=error_code,
                effect_ordinal=effect_ordinal,
            )
            self._events.append(event)
        if deadline is not None:
            deadline()
        if raised is not None:
            raise _ReaderStop(raised)
        return value

    def __setattr__(self, name, value):
        raise AttributeError("SyntheticProbe is read-only")


class SyntheticControlFixture:
    """Frozen control plane with subjects, outputs and trust; management is atomic."""

    __slots__ = ("_subjects", "_outputs", "_trust", "_gate", "_retired_revisions",
                 "_retired_epochs")

    def __init__(self, *, subjects, outputs, trust):
        if type(subjects) is not tuple or type(outputs) is not tuple or type(trust) is not tuple:
            raise ValueError(_INVALID_CONTROL)
        frozen_outputs = {}
        for record in outputs:
            if not _validate_output(record):
                raise ValueError(_INVALID_CONTROL)
            frozen = dict(record)
            key = frozen["output_handle"]
            if key in frozen_outputs:
                raise ValueError(_INVALID_CONTROL)
            frozen_outputs[key] = frozen
        seen_packages = set()
        for record in frozen_outputs.values():
            marker = (record["package_id"], record["package_revision"])
            if marker in seen_packages:
                raise ValueError(_INVALID_CONTROL)
            seen_packages.add(marker)
        seen_reg = set()
        for record in frozen_outputs.values():
            if record["registration_id"] in seen_reg:
                raise ValueError(_INVALID_CONTROL)
            seen_reg.add(record["registration_id"])
        frozen_trust = {}
        for record in trust:
            if not _validate_trust(record):
                raise ValueError(_INVALID_CONTROL)
            frozen = dict(record)
            key = (frozen["publisher_id"], frozen["publisher_version"])
            if key in frozen_trust:
                raise ValueError(_INVALID_CONTROL)
            frozen_trust[key] = frozen
        for record in frozen_outputs.values():
            key = (record["publisher_id"], record["publisher_version"])
            if key not in frozen_trust:
                raise ValueError(_INVALID_CONTROL)
        frozen_subjects = {}
        for record in subjects:
            if not _validate_subject(record, frozen_outputs):
                raise ValueError(_INVALID_CONTROL)
            frozen = dict(record)
            key = frozen["subject_id"]
            if key in frozen_subjects:
                raise ValueError(_INVALID_CONTROL)
            frozen_subjects[key] = frozen
        retired_epochs = {}
        for record in frozen_trust.values():
            for key in ("publisher_epoch", "catalog_epoch", "format_epoch"):
                retired_epochs[(record["publisher_id"], record["publisher_version"], key)] = set()
        object.__setattr__(self, "_subjects", frozen_subjects)
        object.__setattr__(self, "_outputs", frozen_outputs)
        object.__setattr__(self, "_trust", frozen_trust)
        object.__setattr__(self, "_gate", threading.RLock())
        object.__setattr__(self, "_retired_revisions", {})
        object.__setattr__(self, "_retired_epochs", retired_epochs)

    def _gate_lock(self):
        return self._gate

    def replace_subject(self, *, subject_id, authorization_revision,
                        publish_handles, read_handles):
        candidate = dict(subject_id=subject_id,
                         authorization_revision=authorization_revision,
                         publish_handles=publish_handles, read_handles=read_handles)
        with self._gate:
            if subject_id not in self._subjects or not _validate_subject(candidate, self._outputs):
                raise ValueError(_INVALID_CONTROL)
            current = self._subjects[subject_id]
            retired = self._retired_revisions.setdefault(subject_id, set())
            if (authorization_revision == current["authorization_revision"]
                    or authorization_revision in retired):
                raise ValueError(_INVALID_CONTROL)
            retired.add(current["authorization_revision"])
            self._subjects[subject_id] = candidate

    def replace_trust(self, *, publisher_id, publisher_version, publisher_epoch,
                      catalog_epoch, format_epoch, publisher_trusted,
                      catalog_trusted, format_trusted):
        key = (publisher_id, publisher_version)
        candidate = dict(publisher_id=publisher_id, publisher_version=publisher_version,
                         publisher_epoch=publisher_epoch, catalog_epoch=catalog_epoch,
                         format_epoch=format_epoch, publisher_trusted=publisher_trusted,
                         catalog_trusted=catalog_trusted, format_trusted=format_trusted)
        with self._gate:
            if key not in self._trust:
                raise ValueError(_INVALID_CONTROL)
            current = self._trust[key]
            candidate["catalog_format_version"] = current["catalog_format_version"]
            candidate["format_version"] = current["format_version"]
            if not _validate_trust(candidate):
                raise ValueError(_INVALID_CONTROL)
            for name in ("publisher_epoch", "catalog_epoch", "format_epoch"):
                if candidate[name] == current[name] or candidate[name] in self._retired_epochs[(key[0], key[1], name)]:
                    raise ValueError(_INVALID_CONTROL)
            for name in ("publisher_epoch", "catalog_epoch", "format_epoch"):
                self._retired_epochs[(key[0], key[1], name)].add(current[name])
            self._trust[key] = candidate

    def __setattr__(self, name, value):
        raise AttributeError("SyntheticControlFixture is read-only")


class _MetaParser:
    """Small explicit metadata parser; unknown values are never constructed."""

    __slots__ = ("text", "size", "index")

    def __init__(self, data):
        if type(data) is not bytes or not data or data.startswith(b"\xef\xbb\xbf"):
            _fail()
        try:
            self.text = data.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            _fail()
        if any(ord(ch) < 32 and ch not in "\n\r\t" for ch in self.text):
            _fail()
        self.size = len(self.text)
        self.index = 0

    def ws(self):
        while self.index < self.size and self.text[self.index] in " \t\r\n":
            self.index += 1

    def peek(self):
        self.ws()
        return self.text[self.index] if self.index < self.size else ""

    def take(self, expected):
        if self.peek() != expected:
            _fail()
        self.index += 1

    def string(self, maximum=_META_STRING_MAX):
        self.take('"')
        chars = []
        count = 0
        while self.index < self.size:
            ch = self.text[self.index]
            self.index += 1
            if ch == '"':
                if count == 0:
                    _fail()
                return "".join(chars)
            if ord(ch) < 32:
                _fail()
            if ch == "\\":
                if self.index >= self.size:
                    _fail()
                escape = self.text[self.index]
                self.index += 1
                mapping = {'"': '"', "\\": "\\", "/": "/", "b": "\b",
                           "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                if escape == "u":
                    if self.index + 4 > self.size:
                        _fail()
                    digits = self.text[self.index:self.index + 4]
                    if any(digit not in "0123456789abcdefABCDEF" for digit in digits):
                        _fail()
                    point = int(digits, 16)
                    if 0xD800 <= point <= 0xDFFF:
                        _fail()
                    ch = chr(point)
                    self.index += 4
                elif escape in mapping:
                    ch = mapping[escape]
                else:
                    _fail()
            count += 1
            if count > maximum:
                _fail()
            chars.append(ch)
        _fail()

    def integer(self, *, minimum=0, maximum_bits=64):
        self.ws()
        start = self.index
        if self.index >= self.size or not ("0" <= self.text[self.index] <= "9"):
            _fail()
        if self.text[self.index] == "0":
            self.index += 1
            if self.index < self.size and "0" <= self.text[self.index] <= "9":
                _fail()
        else:
            value = 0
            while self.index < self.size and "0" <= self.text[self.index] <= "9":
                digit = ord(self.text[self.index]) - 48
                value = value * 10 + digit
                if value.bit_length() > maximum_bits:
                    _fail()
                self.index += 1
        lexeme = self.text[start:self.index]
        value = 0 if lexeme == "0" else int(lexeme)
        if value < minimum:
            _fail()
        char = self.peek()
        if char and char not in ",}] \t\r\n":
            _fail()
        return value

    def finish(self):
        self.ws()
        if self.index != self.size:
            _fail()


def _parse_binding(parser):
    parser.take("{")
    result = {}
    while True:
        key = parser.string(64)
        if key not in _BINDING_KEYS or key in result:
            _fail()
        parser.take(":")
        if key == "producer_step_ordinal":
            result[key] = parser.integer()
        else:
            result[key] = parser.string(128)
        char = parser.peek()
        if char == "}":
            parser.take("}")
            break
        parser.take(",")
    if set(result) != _BINDING_KEYS:
        _fail()
    return result


def _parse_catalog(data):
    parser = _MetaParser(data)
    parser.take("{")
    result = {}
    while True:
        key = parser.string(64)
        if key not in _CATALOG_KEYS or key in result:
            _fail()
        parser.take(":")
        if key == "output_binding":
            result[key] = _parse_binding(parser)
        elif key in ("catalog_format_version", "package_revision", "format_version"):
            result[key] = parser.integer(minimum=1)
        else:
            result[key] = parser.string(128)
        char = parser.peek()
        if char == "}":
            parser.take("}")
            break
        parser.take(",")
    parser.finish()
    if set(result) != _CATALOG_KEYS:
        _fail()
    return result


def _parse_shard_entry(parser):
    parser.take("{")
    result = {}
    while True:
        key = parser.string(64)
        if key not in _SHARD_KEYS or key in result:
            _fail()
        parser.take(":")
        if key == "ordinal":
            result[key] = parser.integer()
        elif key == "occurrences":
            parser.take("[")
            values = []
            if parser.peek() != "]":
                while True:
                    values.append(parser.string(_UUID_LEN))
                    char = parser.peek()
                    if char == "]":
                        parser.take("]")
                        break
                    parser.take(",")
            else:
                parser.take("]")
            result[key] = tuple(values)
        else:
            result[key] = parser.string(128)
        char = parser.peek()
        if char == "}":
            parser.take("}")
            break
        parser.take(",")
    if set(result) != _SHARD_KEYS:
        _fail()
    return result


def _parse_manifest(data):
    parser = _MetaParser(data)
    parser.take("{")
    result = {}
    while True:
        key = parser.string(64)
        if key not in _MANIFEST_KEYS or key in result:
            _fail()
        parser.take(":")
        if key == "output_binding":
            result[key] = _parse_binding(parser)
        elif key == "shards":
            parser.take("[")
            shards = []
            if parser.peek() != "]":
                while True:
                    shards.append(_parse_shard_entry(parser))
                    char = parser.peek()
                    if char == "]":
                        parser.take("]")
                        break
                    parser.take(",")
            else:
                parser.take("]")
            result[key] = tuple(shards)
        elif key in ("format_version", "package_revision"):
            result[key] = parser.integer(minimum=1)
        else:
            result[key] = parser.string(128)
        char = parser.peek()
        if char == "}":
            parser.take("}")
            break
        parser.take(",")
    parser.finish()
    if set(result) != _MANIFEST_KEYS:
        _fail()
    return result


def _validate_binding(binding, output):
    if set(binding) != _BINDING_KEYS:
        return False
    for key in _BINDING_KEYS:
        expected = output[key]
        if type(binding[key]) is not type(expected) or binding[key] != expected:
            return False
    return True


def _validate_catalog(catalog, output):
    if not _validate_binding(catalog["output_binding"], output):
        return False
    checks = (
        ("registration_id", output["registration_id"]),
        ("package_id", output["package_id"]),
        ("package_revision", output["package_revision"]),
        ("manifest_id", output["manifest_id"]),
        ("manifest_revision", output["manifest_revision"]),
        ("manifest_sha256", output["manifest_sha256"]),
        ("package_relative_path", output["package_id"] + "/" + str(output["package_revision"])),
        ("producer_record_id", output["producer_record_id"]),
        ("publisher_id", output["publisher_id"]),
        ("publisher_version", output["publisher_version"]),
        ("authorization_revision_at_publish", output["authorization_revision_at_publish"]),
    )
    for key, expected in checks:
        if type(catalog[key]) is not type(expected) or catalog[key] != expected:
            return False
    return True


def _validate_manifest(manifest, output):
    if not _validate_binding(manifest["output_binding"], output):
        return False
    checks = (
        ("package_id", output["package_id"]),
        ("package_revision", output["package_revision"]),
        ("manifest_id", output["manifest_id"]),
        ("manifest_revision", output["manifest_revision"]),
    )
    for key, expected in checks:
        if type(manifest[key]) is not type(expected) or manifest[key] != expected:
            return False
    seen_ids = set()
    seen_occurrences = set()
    for index, shard in enumerate(manifest["shards"]):
        if type(shard) is not dict or set(shard) != _SHARD_KEYS:
            return False
        if not _uuid(shard["shard_id"]) or shard["shard_id"] in seen_ids:
            return False
        seen_ids.add(shard["shard_id"])
        if type(shard["ordinal"]) is not int or shard["ordinal"] != index:
            return False
        expected_path = "shards/" + shard["shard_id"] + ".jsonl"
        if type(shard["path"]) is not str or shard["path"] != expected_path:
            return False
        if not _sha(shard["sha256"]):
            return False
        if type(shard["occurrences"]) is not tuple or not shard["occurrences"]:
            return False
        for occurrence in shard["occurrences"]:
            if not _uuid(occurrence) or occurrence in seen_occurrences:
                return False
            seen_occurrences.add(occurrence)
    return True


def _row_failure_code(code):
    if code in ("SYNTHETIC_ROW_NODE_BUDGET_EXCEEDED",
                "SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED",
                "SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED",
                "SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED",
                "SYNTHETIC_ROW_CHECKPOINT_STOPPED"):
        return _BUDGET
    return _PACKAGE


def _component(name):
    return (_native_str(name) and "/" not in name and "\x00" not in name
            and name not in (".", ".."))


def _parent_fd(path):
    if not os.path.isabs(path):
        return None
    parts = [part for part in path.split(os.sep) if part]
    if not parts or any(not _component(part) for part in parts[:-1]):
        return None
    fd = os.open(os.sep, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd, parts[-1]
    except OSError:
        os.close(fd)
        return None


def _open_at(root_fd, components, *, directory=False, initial=True):
    current = root_fd
    opened = []
    try:
        for index, part in enumerate(components):
            final = index == len(components) - 1
            if not _component(part):
                _fail(_SNAPSHOT if not initial else _UNAVAILABLE)
            flags = os.O_RDONLY | os.O_NOFOLLOW
            if directory or not final:
                flags |= os.O_DIRECTORY
            else:
                flags |= os.O_NONBLOCK
            fd = os.open(part, flags, dir_fd=current)
            opened.append(fd)
            before = os.fstat(fd)
            after = os.stat(part, dir_fd=current, follow_symlinks=False)
            same = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink) == (
                after.st_dev, after.st_ino, after.st_mode, after.st_nlink)
            if not same:
                _fail(_SNAPSHOT if not initial else _UNAVAILABLE)
            if directory or not final:
                if not stat.S_ISDIR(before.st_mode):
                    _fail(_SNAPSHOT if not initial else _UNAVAILABLE)
                current = fd
            else:
                if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                    _fail(_SNAPSHOT if not initial else _UNAVAILABLE)
                return fd, before
        return current, os.fstat(current)
    except _ReaderStop:
        for fd in opened:
            try:
                os.close(fd)
            except OSError:
                pass
        raise
    except OSError:
        for fd in opened:
            try:
                os.close(fd)
            except OSError:
                pass
        _fail(_UNAVAILABLE)


def _publish_no_replace(parent_fd, source_name, target_name, *, directory=False):
    """Publish source to a non-existing target via the opened parent directory."""
    libc = ctypes.CDLL(None, use_errno=True)
    source_b, target_b = os.fsencode(source_name), os.fsencode(target_name)
    if sys.platform == "darwin":
        result = libc.renameatx_np(parent_fd, source_b, parent_fd, target_b, 4)
    else:
        if not hasattr(libc, "renameat2"):
            _fail(_UNAVAILABLE)
        result = libc.renameat2(parent_fd, source_b, parent_fd, target_b, 1)
    if result != 0:
        if ctypes.get_errno() in (errno.EEXIST, errno.ENOTEMPTY):
            _fail(_REGISTRATION)
        _fail(_UNAVAILABLE)
    return target_name


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _OperationDecision:
    state: str
    passed: bool
    error_code: str | None
    _can_retry: bool = False

    @property
    def can_retry_original(self):
        return self._can_retry

    def __repr__(self):
        return ("OperationDecision(state=" + repr(self.state)
                + ", passed=" + repr(self.passed)
                + ", error_code=" + repr(self.error_code) + ")")


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _ReadDecision:
    state: str
    passed: bool
    error_code: str | None
    _rows: tuple = ()

    @property
    def can_retry_original(self):
        return False

    def copy_rows(self):
        if not self.passed or self.state != "read_complete":
            return None
        return [_native_copy(row) for row in self._rows]

    def __repr__(self):
        return ("ReadDecision(state=" + repr(self.state)
                + ", passed=" + repr(self.passed)
                + ", error_code=" + repr(self.error_code) + ")")


class SyntheticRuntime:
    """Single runtime over dedicated roots; operations are serial and bounded."""

    __slots__ = ("_catalog_root", "_package_root", "_control", "_clock",
                 "_probe", "_policy", "_roots", "_root_stats", "_closed",
                 "_busy", "_lock", "_ledgers")

    def __init__(self, catalog_root, package_root, control, clock, probe,
                 policy, roots, root_stats):
        object.__setattr__(self, "_catalog_root", catalog_root)
        object.__setattr__(self, "_package_root", package_root)
        object.__setattr__(self, "_control", control)
        object.__setattr__(self, "_clock", clock)
        object.__setattr__(self, "_probe", probe)
        object.__setattr__(self, "_policy", policy)
        object.__setattr__(self, "_roots", roots)
        object.__setattr__(self, "_root_stats", root_stats)
        object.__setattr__(self, "_closed", False)
        object.__setattr__(self, "_busy", False)
        object.__setattr__(self, "_lock", threading.RLock())
        object.__setattr__(self, "_ledgers", {})

    def read(self, *, subject_id, output_handle):
        with self._lock:
            if self._closed or self._busy:
                return _ReadDecision("rejected", False, _UNAVAILABLE)
            object.__setattr__(self, "_busy", True)
        try:
            return self._read(subject_id, output_handle)
        finally:
            with self._lock:
                object.__setattr__(self, "_busy", False)

    # ---- publish/recover implementation (ADR-0055) -------------------------
    def publish(self, *, subject_id, output_handle, bundle):
        with self._lock:
            if self._closed or self._busy:
                return _OperationDecision("rejected", False, _UNAVAILABLE)
            object.__setattr__(self, "_busy", True)
        try:
            return self._publish(subject_id, output_handle, bundle)
        finally:
            with self._lock:
                object.__setattr__(self, "_busy", False)

    def recover_original(self, *, subject_id, output_handle):
        with self._lock:
            if self._closed or self._busy:
                return _OperationDecision("unknown", False, _UNAVAILABLE)
            object.__setattr__(self, "_busy", True)
        try:
            return self._recover(subject_id, output_handle)
        finally:
            with self._lock:
                object.__setattr__(self, "_busy", False)

    @staticmethod
    def _bundle_identity(bundle):
        if type(bundle) is not dict:
            _fail(_UNAVAILABLE)
        for key in bundle:
            if type(key) is not str:
                _fail(_UNAVAILABLE)
        if frozenset(bundle) != frozenset(
                ("catalog_bytes", "manifest_bytes", "shards")):
            _fail(_UNAVAILABLE)
        catalog_bytes = bundle["catalog_bytes"]
        manifest_bytes = bundle["manifest_bytes"]
        shards = bundle["shards"]
        if type(catalog_bytes) is not bytes or type(manifest_bytes) is not bytes:
            _fail(_UNAVAILABLE)
        if type(shards) is not tuple:
            _fail(_UNAVAILABLE)
        frozen = []
        for item in shards:
            if type(item) is not tuple or len(item) != 2:
                _fail(_UNAVAILABLE)
            shard_id, raw = item
            if type(shard_id) is not uuid.UUID or type(raw) is not bytes:
                _fail(_UNAVAILABLE)
            frozen.append((shard_id, raw))
        return catalog_bytes, manifest_bytes, tuple(frozen)

    def _publish_qualification(self, subject_id, output_handle):
        control = self._control
        with control._gate_lock():
            subjects = dict(control._subjects)
            outputs = dict(control._outputs)
            trust = dict(control._trust)
        subject = subjects.get(subject_id)
        output = outputs.get(output_handle)
        if subject is None or output is None or subject_id != output["publisher_id"]:
            _fail(_UNAVAILABLE)
        if output_handle not in subject["publish_handles"]:
            _fail(_UNAVAILABLE)
        record = trust.get((output["publisher_id"], output["publisher_version"]))
        if (record is None or not record["publisher_trusted"]
                or not record["catalog_trusted"] or not record["format_trusted"]):
            _fail(_TRUST)
        marker = (
            subject_id, subject["authorization_revision"],
            tuple(subject["publish_handles"]),
            output["output_handle"], output["publisher_id"], output["publisher_version"],
            output["authorization_revision_at_publish"], output["package_id"],
            output["package_revision"], output["manifest_id"], output["manifest_revision"],
            output["registration_id"], output["manifest_sha256"],
            record["publisher_epoch"], record["catalog_epoch"], record["format_epoch"],
            record["publisher_trusted"], record["catalog_trusted"], record["format_trusted"],
        )
        return output, marker

    def _publish_gate(self, ledger):
        try:
            _, marker = self._publish_qualification(
                ledger["subject_id"], ledger["output_handle"])
        except _ReaderStop:
            _fail(_SNAPSHOT)
        if marker != ledger["marker"]:
            _fail(_SNAPSHOT)

    def _validate_publish_bundle(self, bundle, output, state, t0):
        identity = self._bundle_identity(bundle)
        catalog_bytes, manifest_bytes, shards = identity
        if len(catalog_bytes) > min(self._policy[0], self._policy[1]):
            _fail(_BUDGET)
        if len(manifest_bytes) > self._policy[1]:
            _fail(_BUDGET)
        self._deadline(t0)
        catalog = _parse_catalog(catalog_bytes)
        if (catalog["catalog_format"] != _CATALOG_FORMAT
                or catalog["catalog_format_version"] != 1
                or catalog["format_version"] != 1):
            _fail(_FORMAT)
        if not _validate_catalog(catalog, output):
            _fail(_PACKAGE)
        manifest = _parse_manifest(manifest_bytes)
        if manifest["format"] != _MANIFEST_FORMAT or manifest["format_version"] != 1:
            _fail(_FORMAT)
        if not _validate_manifest(manifest, output):
            _fail(_PACKAGE)
        if hashlib.sha256(manifest_bytes).hexdigest() != catalog["manifest_sha256"]:
            _fail(_PACKAGE)
        declared = manifest["shards"]
        if len(shards) != len(declared):
            _fail(_PACKAGE)
        state["files"] = 1 + len(shards)
        if state["files"] > self._policy[5]:
            _fail(_BUDGET)
        state["logical_package_bytes"] = len(manifest_bytes)
        ledger = _RowLedger(policy=dict(
            max_bytes=self._policy[1], max_nodes=self._policy[7],
            max_text_codepoints=self._policy[8], max_depth=self._policy[9],
            max_integer_bits=self._policy[10]))
        checkpoint = _RowCheckpoint(stop_before_step=None)
        for index, (shard, item) in enumerate(zip(declared, shards)):
            shard_id, raw = item
            if str(shard_id) != shard["shard_id"]:
                _fail(_PACKAGE)
            if len(raw) > self._policy[1]:
                _fail(_BUDGET)
            if hashlib.sha256(raw).hexdigest() != shard["sha256"]:
                _fail(_PACKAGE)
            state["logical_package_bytes"] += len(raw)
            if state["logical_package_bytes"] > self._policy[2]:
                _fail(_BUDGET)
            lines = []
            buffer = bytearray()
            for byte in raw:
                if byte == 13:
                    _fail(_PACKAGE)
                if byte == 10:
                    lines.append(bytes(buffer) + b"\n")
                    buffer.clear()
                else:
                    buffer.append(byte)
                    if len(buffer) > self._policy[1]:
                        _fail(_BUDGET)
            if buffer or len(lines) != len(shard["occurrences"]):
                _fail(_PACKAGE)
            state["declared_occurrences"] += len(shard["occurrences"])
            if state["declared_occurrences"] > self._policy[6]:
                _fail(_BUDGET)
            for line, occurrence in zip(lines, shard["occurrences"]):
                before = checkpoint.steps_completed
                decision = _decode_synthetic_row_shared(
                    line, expected_occurrence_id=occurrence,
                    ledger=ledger, checkpoint=checkpoint)
                state["parse_steps"] += checkpoint.steps_completed - before
                if not decision.passed:
                    _fail(_row_failure_code(decision.error_code))
                state["rows"] += 1
                state["payload_nodes"] = ledger.nodes_used
                state["payload_text_codepoints"] = ledger.text_codepoints_used
            self._deadline(t0)
        return identity

    def _write_staged(self, parent_fd, name, data, state, role, t0):
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=parent_fd)
        try:
            view = memoryview(data)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    _fail(_UNAVAILABLE)
                view = view[written:]
                state["write_bytes"] += written
                self._deadline(t0)
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
        read_fd, stat_result = _open_at(parent_fd, (name,), initial=True)
        try:
            raw, _ = self._read_fd(
                read_fd, stat_result, state=state, t0=t0, role=role,
                shard_ordinal=None, limit=self._policy[1] if role == "catalog" else self._policy[1])
        finally:
            try:
                os.close(read_fd)
            except OSError:
                pass
        if raw != data:
            _fail(_PACKAGE)

    def _stage_package(self, output, stage_fd, identity, state, t0):
        _, manifest_bytes, shards = identity
        self._write_staged(stage_fd, "manifest.json", manifest_bytes, state,
                           "manifest", t0)
        os.mkdir("shards", 0o700, dir_fd=stage_fd)
        shards_fd = os.open("shards", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=stage_fd)
        try:
            for index, (shard_id, raw) in enumerate(shards):
                self._write_staged(shards_fd, str(shard_id) + ".jsonl", raw,
                                   state, "shard", t0)
        finally:
            try:
                os.close(shards_fd)
            except OSError:
                pass

    def _ensure_parent(self, root_fd, name):
        try:
            os.mkdir(name, 0o700, dir_fd=root_fd)
        except FileExistsError:
            pass
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                     dir_fd=root_fd)
        try:
            info = os.fstat(fd)
            if not stat.S_ISDIR(info.st_mode):
                _fail(_UNAVAILABLE)
        except BaseException:
            try:
                os.close(fd)
            except OSError:
                pass
            raise
        return fd, (info.st_dev, info.st_ino, info.st_mode)

    def _parent_ok(self, root_fd, name, parent_fd, expected):
        try:
            now = os.fstat(parent_fd)
        except OSError:
            _fail(_SNAPSHOT)
        if (now.st_dev, now.st_ino, now.st_mode) != expected:
            _fail(_SNAPSHOT)
        try:
            fd, info = _open_at(root_fd, (name,), directory=True, initial=True)
        except _ReaderStop:
            _fail(_SNAPSHOT)
        try:
            if (info.st_dev, info.st_ino, info.st_mode) != expected:
                _fail(_SNAPSHOT)
        finally:
            try:
                os.close(fd)
            except OSError:
                pass

    def _cleanup_file(self, parent_fd, name):
        try:
            os.unlink(name, dir_fd=parent_fd)
        except OSError:
            pass

    def _cleanup_stage(self, parent_fd, name):
        try:
            stage_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                               dir_fd=parent_fd)
        except OSError:
            return
        try:
            self._cleanup_dir(stage_fd, 1)
        finally:
            try:
                os.close(stage_fd)
            except OSError:
                pass
        try:
            os.rmdir(name, dir_fd=parent_fd)
        except OSError:
            pass

    def _cleanup_dir(self, dir_fd, depth):
        try:
            entries = os.listdir(dir_fd)
        except OSError:
            entries = []
        for entry in entries:
            try:
                os.unlink(entry, dir_fd=dir_fd)
            except OSError:
                pass
            if depth < _CLEANUP_MAX_DEPTH:
                try:
                    child_fd = os.open(
                        entry, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=dir_fd)
                except OSError:
                    continue
                try:
                    self._cleanup_dir(child_fd, depth + 1)
                finally:
                    try:
                        os.close(child_fd)
                    except OSError:
                        pass
            try:
                os.rmdir(entry, dir_fd=dir_fd)
            except OSError:
                pass

    def _published_paths(self, output):
        revision = _bounded_decimal(output["package_revision"])
        if revision is None:
            _fail(_UNAVAILABLE)
        return (
            (output["package_id"], revision + ".json"),
            (output["package_id"], revision),
        )

    def _exists_at(self, root_fd, components, *, directory=False):
        current = root_fd
        opened = []
        try:
            for index, part in enumerate(components):
                final = index == len(components) - 1
                if not _component(part):
                    _fail(_UNAVAILABLE)
                flags = os.O_RDONLY | os.O_NOFOLLOW
                if directory or not final:
                    flags |= os.O_DIRECTORY
                else:
                    flags |= os.O_NONBLOCK
                try:
                    fd = os.open(part, flags, dir_fd=current)
                except FileNotFoundError:
                    return False
                except OSError:
                    _fail(_UNAVAILABLE)
                opened.append(fd)
                try:
                    before = os.fstat(fd)
                    after = os.stat(part, dir_fd=current, follow_symlinks=False)
                except OSError:
                    _fail(_UNAVAILABLE)
                if (before.st_dev, before.st_ino, before.st_mode,
                        before.st_nlink) != (after.st_dev, after.st_ino,
                                             after.st_mode, after.st_nlink):
                    _fail(_UNAVAILABLE)
                if directory or not final:
                    if not stat.S_ISDIR(before.st_mode):
                        _fail(_UNAVAILABLE)
                    current = fd
                else:
                    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                        _fail(_UNAVAILABLE)
                    return True
            return True
        finally:
            for fd in opened:
                try:
                    os.close(fd)
                except OSError:
                    pass

    def _published_exists(self, output, *, catalog_only=False):
        catalog_components, package_components = self._published_paths(output)
        if self._exists_at(self._roots[0], catalog_components):
            return True
        if catalog_only:
            return False
        return self._exists_at(self._roots[1], package_components, directory=True)

    def _verify_published_facts(self, output, identity, state, t0, marker):
        catalog_bytes, manifest_bytes, shards = identity
        catalog_components, package_components = self._published_paths(output)
        catalog_fd, catalog_stat = _open_at(self._roots[0], catalog_components, initial=True)
        try:
            actual, _ = self._read_fd(
                catalog_fd, catalog_stat, state=state, t0=t0, role="catalog",
                shard_ordinal=None, limit=min(self._policy[0], self._policy[1]))
        finally:
            try:
                os.close(catalog_fd)
            except OSError:
                pass
        if actual != catalog_bytes:
            _fail(_REGISTRATION)
        package_fd, package_stat = _open_at(
            self._roots[1], package_components, directory=True, initial=True)
        try:
            self._enumerate(package_fd, {"manifest.json", "shards"}, state=state,
                            t0=t0, file_role="manifest", shard_ordinal=None)
            manifest_fd, manifest_stat = _open_at(
                package_fd, ("manifest.json",), initial=True)
            try:
                actual_manifest, manifest_digest = self._read_fd(
                    manifest_fd, manifest_stat, state=state, t0=t0,
                    role="manifest", shard_ordinal=None, limit=self._policy[1])
            finally:
                try:
                    os.close(manifest_fd)
                except OSError:
                    pass
        finally:
            try:
                os.close(package_fd)
            except OSError:
                pass
        if actual_manifest != manifest_bytes:
            _fail(_REGISTRATION)
        if manifest_digest != output["manifest_sha256"]:
            _fail(_REGISTRATION)
        manifest = _parse_manifest(actual_manifest)
        if len(manifest["shards"]) != len(shards):
            _fail(_REGISTRATION)
        shards_fd, _ = _open_at(
            self._roots[1], package_components + ("shards",),
            directory=True, initial=True)
        try:
            for shard, (shard_id, raw) in zip(manifest["shards"], shards):
                if str(shard_id) != shard["shard_id"]:
                    _fail(_REGISTRATION)
                fd, stat_result = _open_at(
                    shards_fd, (str(shard_id) + ".jsonl",), initial=True)
                try:
                    actual_raw, digest = self._read_fd(
                        fd, stat_result, state=state, t0=t0, role="shard",
                        shard_ordinal=None, limit=self._policy[1])
                finally:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                if actual_raw != raw or digest != shard["sha256"]:
                    _fail(_REGISTRATION)
        finally:
            try:
                os.close(shards_fd)
            except OSError:
                pass
        self._root_ok()
        self._publish_gate({"subject_id": marker[0], "output_handle": marker[3],
                            "marker": marker})

    def _publish_state(self, ledger):
        return dict(
            io_bytes=ledger["io_bytes"], write_bytes=ledger["write_bytes"],
            logical_package_bytes=0, directory_entries=0, files=0,
            declared_occurrences=0, rows=0, payload_nodes=0,
            payload_text_codepoints=0, parse_steps=0)

    def _ledger_counters(self, ledger, state):
        ledger["io_bytes"] = state["io_bytes"]
        ledger["write_bytes"] = state["write_bytes"]

    def _publish_failure(self, ledger, state, code):
        phase = ledger["phase"]
        if phase not in ("pending", "not_committed"):
            return _OperationDecision("rejected", False, code)
        if state is not None:
            self._ledger_counters(ledger, state)
        if ledger.get("package_visible", False):
            ledger["phase"] = "unknown"
            mapped = _SNAPSHOT if code == _SNAPSHOT else _UNAVAILABLE
            return _OperationDecision("unknown", False, mapped)
        ledger["phase"] = "not_committed"
        if phase == "pending":
            ledger["retryable"] = True
        return _OperationDecision("rejected", False, code)

    def _publish(self, subject_id, output_handle, bundle):
        t0 = self._clock.now()
        ledger = None
        state = None
        try:
            self._deadline(t0)
            if not _native_str(subject_id) or not _native_str(output_handle):
                return _OperationDecision("rejected", False, _UNAVAILABLE)
            if self._clock._mode != "manual":
                for item in self._probe._script:
                    if item["action"] == "advance_time":
                        return _OperationDecision("rejected", False, _UNAVAILABLE)
            identity = self._bundle_identity(bundle)
            output, marker = self._publish_qualification(subject_id, output_handle)
            existing = self._ledgers.get(output_handle)
            if existing is not None:
                if existing["phase"] in ("pending", "unknown"):
                    return _OperationDecision("rejected", False, _UNAVAILABLE)
                if identity != existing["identity"]:
                    return _OperationDecision("conflict", False, _REGISTRATION)
                ledger = existing
                state = self._publish_state(existing)
                self._deadline(existing["t0"])
                self._publish_gate(existing)
                if existing["phase"] == "committed":
                    self._verify_published_facts(output, identity, state,
                                                 existing["t0"], existing["marker"])
                    self._ledger_counters(existing, state)
                    return _OperationDecision("reused", True, None)
                if not existing["retryable"]:
                    return _OperationDecision("rejected", False, _UNAVAILABLE)
                t0 = existing["t0"]
            else:
                state = {
                    "io_bytes": 0, "write_bytes": 0,
                    "logical_package_bytes": 0, "directory_entries": 0,
                    "files": 0, "declared_occurrences": 0, "rows": 0,
                    "payload_nodes": 0, "payload_text_codepoints": 0,
                    "parse_steps": 0,
                }
                identity = self._validate_publish_bundle(bundle, output, state, t0)
                run_id = uuid.uuid4().hex
                ledger = dict(
                    output_handle=output_handle, subject_id=subject_id,
                    run_id=run_id, t0=t0, marker=marker, identity=identity,
                    io_bytes=0, write_bytes=0, attempts=0, recovery_elapsed_ns=0,
                    phase="pending", catalog_called=False, retryable=False)
                self._ledgers[output_handle] = ledger
                self._probe._bind(run_id=run_id, clock=self._clock)
            catalog_components, package_components = self._published_paths(output)
            if self._published_exists(output):
                if self._published_exists(output, catalog_only=True):
                    self._verify_published_facts(
                        output, identity, state, t0, marker)
                    self._ledger_counters(ledger, state)
                    ledger["phase"] = "committed"
                    return _OperationDecision("reused", True, None)
                ledger["phase"] = "unknown"
                self._ledger_counters(ledger, state)
                return _OperationDecision("unknown", False, _UNAVAILABLE)
            catalog_parent, catalog_identity = self._ensure_parent(
                self._roots[0], output["package_id"])
            try:
                package_parent, package_identity = self._ensure_parent(
                    self._roots[1], output["package_id"])
            except BaseException:
                try:
                    os.close(catalog_parent)
                except OSError:
                    pass
                raise
            package_stage = ".stage-" + uuid.uuid4().hex
            catalog_stage = ".stage-" + uuid.uuid4().hex + ".json"
            try:
                os.mkdir(package_stage, 0o700, dir_fd=package_parent)
                stage_fd = os.open(
                    package_stage,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=package_parent)
                try:
                    self._stage_package(output, stage_fd, identity, state, t0)
                finally:
                    try:
                        os.close(stage_fd)
                    except OSError:
                        pass

                def package_effect():
                    self._root_ok()
                    self._parent_ok(self._roots[1], output["package_id"],
                                    package_parent, package_identity)
                    self._publish_gate(ledger)
                    _publish_no_replace(package_parent, package_stage,
                                        package_components[1], directory=True)
                    ledger["package_visible"] = True
                    return None

                self._hit(stage="package_before_publish", state=state, t0=t0,
                          effect=package_effect)
                self._hit(stage="package_after_publish", state=state, t0=t0)
                self._write_staged(catalog_parent, catalog_stage, identity[0],
                                   state, "catalog", t0)

                def catalog_effect():
                    self._root_ok()
                    self._parent_ok(self._roots[0], output["package_id"],
                                    catalog_parent, catalog_identity)
                    self._publish_gate(ledger)
                    ledger["catalog_called"] = True
                    _publish_no_replace(catalog_parent, catalog_stage,
                                        catalog_components[1])
                    ledger["catalog_visible"] = True
                    return None

                self._hit(stage="catalog_before_publish", state=state, t0=t0,
                          effect=catalog_effect)
                self._hit(stage="catalog_after_publish", state=state, t0=t0)
                self._hit(stage="before_response", state=state, t0=t0)
                self._publish_gate(ledger)
                ledger["phase"] = "committed"
                self._ledger_counters(ledger, state)
                return _OperationDecision("published", True, None)
            except _ReaderStop as stop:
                return self._publish_failure(ledger, state, stop.code)
            except Exception:
                return self._publish_failure(ledger, state, _UNAVAILABLE)
            finally:
                self._cleanup_stage(package_parent, package_stage)
                self._cleanup_file(catalog_parent, catalog_stage)
                for fd in (package_parent, catalog_parent):
                    try:
                        os.close(fd)
                    except OSError:
                        pass
        except _ReaderStop as stop:
            if ledger is None:
                return _OperationDecision("rejected", False, stop.code)
            return self._publish_failure(ledger, state, stop.code)
        except Exception:
            if ledger is None:
                return _OperationDecision("rejected", False, _UNAVAILABLE)
            return self._publish_failure(ledger, state, _UNAVAILABLE)

    def _retryable(self, ledger):
        try:
            self._deadline(ledger["t0"])
            self._publish_gate(ledger)
        except _ReaderStop:
            return False
        return (ledger["attempts"] < self._policy[12]
                and ledger["recovery_elapsed_ns"] < self._policy[13] * 1_000_000)

    def _recover(self, subject_id, output_handle):
        if not _native_str(subject_id) or not _native_str(output_handle):
            return _OperationDecision("rejected", False, _UNAVAILABLE)
        ledger = self._ledgers.get(output_handle)
        if ledger is None or ledger["subject_id"] != subject_id or self._closed:
            return _OperationDecision("unknown", False, _UNAVAILABLE)
        t0 = ledger["t0"]
        try:
            self._deadline(t0)
        except _ReaderStop:
            return _OperationDecision("unknown", False, _BUDGET)
        if (ledger["attempts"] >= self._policy[12]
                or ledger["recovery_elapsed_ns"] >= self._policy[13] * 1_000_000):
            return _OperationDecision("unknown", False, _BUDGET)
        ledger["attempts"] += 1
        lookup_start = self._clock.now()
        state = self._publish_state(ledger)
        try:
            self._hit(stage="recovery_before_lookup", state=state, t0=t0)
            try:
                output, marker = self._publish_qualification(
                    ledger["subject_id"], output_handle)
            except _ReaderStop:
                _fail(_SNAPSHOT)
            if marker != ledger["marker"]:
                _fail(_SNAPSHOT)
            if ledger["phase"] == "not_committed":
                if self._published_exists(output):
                    _fail(_UNAVAILABLE)
                self._ledger_counters(ledger, state)
                return _OperationDecision(
                    "not_committed", False, _UNAVAILABLE, self._retryable(ledger))
            self._verify_published_facts(
                output, ledger["identity"], state, t0, ledger["marker"])
            ledger["phase"] = "committed"
            self._ledger_counters(ledger, state)
            return _OperationDecision("committed_same", True, None)
        except _ReaderStop as stop:
            if stop.code == _REGISTRATION:
                return _OperationDecision("conflict", False, _REGISTRATION)
            return _OperationDecision("unknown", False, stop.code)
        except Exception:
            return _OperationDecision("unknown", False, _UNAVAILABLE)
        finally:
            ledger["recovery_elapsed_ns"] += max(0, self._clock.now() - lookup_start)

    def close(self):
        with self._lock:
            if self._closed:
                return None
            for root in self._roots:
                try:
                    os.close(root)
                except OSError:
                    pass
            self._probe.close()
            object.__setattr__(self, "_closed", True)
            return None

    def __setattr__(self, name, value):
        raise AttributeError("SyntheticRuntime is read-only")

    # ---- read implementation ------------------------------------------------
    def _counters(self, state):
        return dict(state)

    def _deadline(self, t0):
        limit = self._policy[11] * 1_000_000
        elapsed = self._clock.now() - t0
        if elapsed < 0 or elapsed >= limit:
            _fail(_BUDGET)

    def _hit(self, *, stage, state, t0, file_role=None, shard_ordinal=None,
             requested=0, error_code=None, effect=None):
        return self._probe._hit(
            stage=stage, file_role=file_role, shard_ordinal=shard_ordinal,
            requested_bytes=requested,
            counters=lambda: self._counters(state), error_code=error_code,
            deadline=lambda: self._deadline(t0), effect=effect)

    def _snapshot(self):
        control = self._control
        with control._gate_lock():
            subjects = dict(control._subjects)
            outputs = dict(control._outputs)
            trust = dict(control._trust)
        return subjects, outputs, trust

    def _qualification(self, subject_id, output_handle):
        subjects, outputs, trust = self._snapshot()
        subject = subjects.get(subject_id)
        output = outputs.get(output_handle)
        if subject is None or output is None:
            _fail(_UNAVAILABLE)
        if output_handle not in subject["read_handles"]:
            _fail(_UNAVAILABLE)
        record = trust.get((output["publisher_id"], output["publisher_version"]))
        if (record is None or not record["publisher_trusted"]
                or not record["catalog_trusted"] or not record["format_trusted"]):
            _fail(_TRUST)
        marker = (
            subject["authorization_revision"],
            record["publisher_epoch"], record["catalog_epoch"], record["format_epoch"],
            record["publisher_trusted"], record["catalog_trusted"], record["format_trusted"],
            output["output_handle"], output["package_id"], output["package_revision"],
            output["manifest_id"], output["manifest_revision"], output["registration_id"],
            output["manifest_sha256"],
        )
        return output, marker

    def _final_qualification(self, subject_id, output_handle, marker):
        subjects, outputs, trust = self._snapshot()
        subject = subjects.get(subject_id)
        output = outputs.get(output_handle)
        if subject is None or output is None:
            _fail(_SNAPSHOT)
        record = trust.get((output["publisher_id"], output["publisher_version"]))
        if record is None:
            _fail(_SNAPSHOT)
        current = (
            subject["authorization_revision"],
            record["publisher_epoch"], record["catalog_epoch"], record["format_epoch"],
            record["publisher_trusted"], record["catalog_trusted"], record["format_trusted"],
            output["output_handle"], output["package_id"], output["package_revision"],
            output["manifest_id"], output["manifest_revision"], output["registration_id"],
            output["manifest_sha256"],
        )
        if current != marker:
            _fail(_SNAPSHOT)

    def _root_ok(self):
        for fd, expected in zip(self._roots, self._root_stats):
            try:
                now = os.fstat(fd)
            except OSError:
                _fail(_SNAPSHOT)
            if (now.st_dev, now.st_ino, now.st_mode) != (
                    expected.st_dev, expected.st_ino, expected.st_mode):
                _fail(_SNAPSHOT)
        if self._root_stats[0].st_dev == self._root_stats[1].st_dev and (
                self._root_stats[0].st_ino == self._root_stats[1].st_ino):
            _fail(_UNAVAILABLE)

    def _read_fd(self, fd, expected, *, state, t0, role, shard_ordinal, limit,
                 catalog_bytes=None):
        data = bytearray()
        digest = hashlib.sha256()
        offset = 0
        while offset < expected.st_size:
            remaining = min(_CHUNK, expected.st_size - offset,
                            self._policy[3] - state["io_bytes"], limit - offset)
            if remaining <= 0:
                _fail(_BUDGET)
            stage = role + "_read"

            def effect(remaining=remaining):
                self._deadline(t0)
                chunk = os.read(fd, remaining)
                if not chunk:
                    _fail(_PACKAGE)
                state["io_bytes"] += len(chunk)
                digest.update(chunk)
                data.extend(chunk)
                return chunk

            self._hit(stage=stage, state=state, t0=t0, file_role=role,
                      shard_ordinal=shard_ordinal, requested=remaining, effect=effect)
            offset = len(data)
            current = os.fstat(fd)
            if (current.st_dev, current.st_ino, current.st_size,
                    current.st_mtime_ns, current.st_ctime_ns, current.st_nlink) != (
                    expected.st_dev, expected.st_ino, expected.st_size,
                    expected.st_mtime_ns, expected.st_ctime_ns, expected.st_nlink):
                _fail(_SNAPSHOT)
        raw = bytes(data)
        if len(raw) != expected.st_size:
            _fail(_PACKAGE)
        return raw, digest.hexdigest()

    def _enumerate(self, fd, allowed, *, state, t0, file_role, shard_ordinal):
        found = set()
        iterator = os.scandir(fd)
        try:
            while True:
                try:
                    entry = next(iterator)
                except StopIteration:
                    self._hit(stage="directory_next", state=state, t0=t0,
                              file_role=file_role, shard_ordinal=shard_ordinal)
                    break
                name = entry.name
                if not _component(name):
                    _fail(_PACKAGE)

                def effect(name=name):
                    state["directory_entries"] += 1
                    if state["directory_entries"] > self._policy[4] or name not in allowed or name in found:
                        _fail(_BUDGET if state["directory_entries"] > self._policy[4] else _PACKAGE)
                    return None

                self._hit(stage="directory_next", state=state, t0=t0,
                          file_role=file_role, shard_ordinal=shard_ordinal, effect=effect)
                found.add(name)
        finally:
            iterator.close()
        if found != set(allowed):
            _fail(_PACKAGE)
        return found

    def _read(self, subject_id, output_handle):
        t0 = self._clock.now()
        self._deadline(t0)
        if not _native_str(subject_id) or not _native_str(output_handle):
            return _ReadDecision("rejected", False, _UNAVAILABLE)
        if self._clock._mode != "manual":
            for item in self._probe._script:
                if item["action"] == "advance_time":
                    return _ReadDecision("rejected", False, _UNAVAILABLE)
        try:
            output, marker = self._qualification(subject_id, output_handle)
            run_id = uuid.uuid4().hex
            self._probe._bind(run_id=run_id, clock=self._clock)
            state = {
                "io_bytes": 0, "write_bytes": 0, "logical_package_bytes": 0,
                "directory_entries": 0, "files": 0, "declared_occurrences": 0,
                "rows": 0, "payload_nodes": 0, "payload_text_codepoints": 0,
                "parse_steps": 0,
            }
            self._root_ok()
            self._hit(stage="root_locate", state=state, t0=t0)

            revision = _bounded_decimal(output["package_revision"])
            if revision is None:
                _fail(_UNAVAILABLE)
            catalog_components = (output["package_id"], revision + ".json")
            catalog_fd, catalog_stat = _open_at(self._roots[0], catalog_components, initial=True)
            try:
                if catalog_stat.st_size > min(self._policy[0], self._policy[1]):
                    _fail(_BUDGET)
                self._hit(stage="catalog_open", state=state, t0=t0, file_role="catalog")
                catalog_bytes, _ = self._read_fd(
                    catalog_fd, catalog_stat, state=state, t0=t0, role="catalog",
                    shard_ordinal=None, limit=min(self._policy[0], self._policy[1]))
            finally:
                try:
                    os.close(catalog_fd)
                except OSError:
                    pass
            catalog = _parse_catalog(catalog_bytes)
            if (catalog["catalog_format"] != _CATALOG_FORMAT
                    or catalog["catalog_format_version"] != 1
                    or catalog["format_version"] != 1):
                _fail(_FORMAT)
            if not _validate_catalog(catalog, output):
                _fail(_PACKAGE)
            self._hit(stage="catalog_validated", state=state, t0=t0, file_role="catalog")

            package_components = (output["package_id"], revision)
            package_fd, package_stat = _open_at(
                self._roots[1], package_components, directory=True, initial=True)
            try:
                expected_entries = {"manifest.json", "shards"}
                self._enumerate(package_fd, expected_entries, state=state, t0=t0,
                                file_role="manifest", shard_ordinal=None)
                manifest_fd, manifest_stat = _open_at(
                    package_fd, ("manifest.json",), initial=True)
                try:
                    if manifest_stat.st_size > self._policy[1]:
                        _fail(_BUDGET)
                    state["files"] += 1
                    if state["files"] > self._policy[5]:
                        _fail(_BUDGET)
                    state["logical_package_bytes"] += manifest_stat.st_size
                    if state["logical_package_bytes"] > self._policy[2]:
                        _fail(_BUDGET)
                    self._hit(stage="manifest_open", state=state, t0=t0, file_role="manifest")
                    manifest_bytes, manifest_digest = self._read_fd(
                        manifest_fd, manifest_stat, state=state, t0=t0, role="manifest",
                        shard_ordinal=None, limit=self._policy[1])
                finally:
                    try:
                        os.close(manifest_fd)
                    except OSError:
                        pass
            finally:
                try:
                    os.close(package_fd)
                except OSError:
                    pass

            if manifest_digest != catalog["manifest_sha256"]:
                _fail(_PACKAGE)
            manifest = _parse_manifest(manifest_bytes)
            if manifest["format"] != _MANIFEST_FORMAT or manifest["format_version"] != 1:
                _fail(_FORMAT)
            if not _validate_manifest(manifest, output):
                _fail(_PACKAGE)
            declared = sum(len(shard["occurrences"]) for shard in manifest["shards"])
            state["declared_occurrences"] = declared
            if declared > self._policy[6]:
                _fail(_BUDGET)
            self._hit(stage="manifest_validated", state=state, t0=t0, file_role="manifest")

            shards_fd, shards_stat = _open_at(
                self._roots[1], package_components + ("shards",),
                directory=True, initial=True)
            try:
                allowed_shards = {shard["path"].split("/")[1] for shard in manifest["shards"]}
                self._enumerate(shards_fd, allowed_shards, state=state, t0=t0,
                                file_role="shard", shard_ordinal=None)
                ledger = _RowLedger(policy=dict(
                    max_bytes=self._policy[1],
                    max_nodes=self._policy[7],
                    max_text_codepoints=self._policy[8],
                    max_depth=self._policy[9],
                    max_integer_bits=self._policy[10],
                ))
                checkpoint = _RowCheckpoint(stop_before_step=None)
                rows = []
                stored_stats = []
                for ordinal, shard in enumerate(manifest["shards"]):
                    shard_name = shard["path"].split("/")[1]
                    shard_fd, shard_stat = _open_at(
                        shards_fd, (shard_name,), initial=True)
                    try:
                        if shard_stat.st_size > self._policy[1]:
                            _fail(_BUDGET)
                        state["files"] += 1
                        if state["files"] > self._policy[5]:
                            _fail(_BUDGET)
                        state["logical_package_bytes"] += shard_stat.st_size
                        if state["logical_package_bytes"] > self._policy[2]:
                            _fail(_BUDGET)
                        self._hit(stage="shard_open", state=state, t0=t0,
                                  file_role="shard", shard_ordinal=ordinal)
                        raw, digest = self._read_fd(
                            shard_fd, shard_stat, state=state, t0=t0, role="shard",
                            shard_ordinal=ordinal, limit=self._policy[1])
                        if digest != shard["sha256"]:
                            _fail(_PACKAGE)
                        buffer = bytearray()
                        lines = []
                        for byte in raw:
                            if byte == 13:
                                _fail(_PACKAGE)
                            if byte == 10:
                                lines.append(bytes(buffer) + b"\n")
                                buffer.clear()
                            else:
                                buffer.append(byte)
                                if len(buffer) > self._policy[1]:
                                    _fail(_BUDGET)
                        if buffer:
                            _fail(_PACKAGE)
                        if len(lines) != len(shard["occurrences"]):
                            _fail(_PACKAGE)
                        stored_stats.append((shard_name, self._identity(shard_stat)))
                        for line, occurrence in zip(lines, shard["occurrences"]):
                            before_steps = checkpoint.steps_completed
                            decision = _decode_synthetic_row_shared(
                                line, expected_occurrence_id=occurrence,
                                ledger=ledger, checkpoint=checkpoint)
                            state["parse_steps"] += checkpoint.steps_completed - before_steps
                            if not decision.passed:
                                _fail(_row_failure_code(decision.error_code))
                            state["rows"] += 1
                            if state["rows"] > declared:
                                _fail(_PACKAGE)
                            copied = decision.copy_row()
                            if type(copied) is not dict:
                                _fail(_PACKAGE)
                            rows.append(copied)
                            state["payload_nodes"] = ledger.nodes_used
                            state["payload_text_codepoints"] = ledger.text_codepoints_used
                            self._hit(stage="row_token", state=state, t0=t0,
                                      file_role="shard", shard_ordinal=ordinal)
                    finally:
                        try:
                            os.close(shard_fd)
                        except OSError:
                            pass
            finally:
                try:
                    os.close(shards_fd)
                except OSError:
                    pass

            state["payload_nodes"] = ledger.nodes_used
            state["payload_text_codepoints"] = ledger.text_codepoints_used
            self._hit(stage="before_final_snapshot", state=state, t0=t0)

            final_fd, final_stat = _open_at(self._roots[0], catalog_components, initial=False)
            try:
                if (final_stat.st_dev, final_stat.st_ino, final_stat.st_nlink) != (
                        catalog_stat.st_dev, catalog_stat.st_ino, catalog_stat.st_nlink):
                    _fail(_SNAPSHOT)
                final_bytes, _ = self._read_fd(
                    final_fd, final_stat, state=state, t0=t0, role="catalog",
                    shard_ordinal=None, limit=min(self._policy[0], self._policy[1]))
                if final_bytes != catalog_bytes:
                    _fail(_SNAPSHOT)
            finally:
                try:
                    os.close(final_fd)
                except OSError:
                    pass

            package_fd, package_now = _open_at(self._roots[1], package_components,
                                               directory=True, initial=False)
            try:
                os.close(package_fd)
            except OSError:
                pass
            if self._identity(package_now) != self._identity(package_stat):
                _fail(_SNAPSHOT)
            shards_fd, shards_now = _open_at(self._roots[1], package_components + ("shards",),
                                             directory=True, initial=False)
            try:
                os.close(shards_fd)
            except OSError:
                pass
            if self._identity(shards_now) != self._identity(shards_stat):
                _fail(_SNAPSHOT)
            for name, identity in stored_stats:
                fd, stat_result = _open_at(
                    self._roots[1], package_components + ("shards", name), initial=False)
                try:
                    os.close(fd)
                except OSError:
                    pass
                if self._identity(stat_result) != identity:
                    _fail(_SNAPSHOT)
            self._root_ok()

            self._hit(stage="before_final_qualification", state=state, t0=t0)
            self._final_qualification(subject_id, output_handle, marker)
            self._hit(stage="before_response", state=state, t0=t0)
            frozen = tuple(rows)
            return _ReadDecision("read_complete", True, None, frozen)
        except _ReaderStop as stop:
            return _ReadDecision("rejected", False, stop.code)
        except (OSError, ValueError, TypeError):
            return _ReadDecision("rejected", False, _UNAVAILABLE)

    @staticmethod
    def _identity(value):
        return (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                value.st_mtime_ns, value.st_ctime_ns, value.st_nlink)


def create_synthetic_runtime(*, catalog_root, package_root, control, clock,
                             probe, policy, **kwargs):
    """Create a runtime in runner-owned dedicated roots, or an identity decision."""
    if kwargs:
        return RuntimeCreationDecision(False, _INVALID_CONTROL)
    limits = _validate_policy(policy)
    if limits is None:
        return RuntimeCreationDecision(False, _INVALID_POLICY)
    if limits[11] == 0:
        return RuntimeCreationDecision(False, _BUDGET)
    if type(control) is not SyntheticControlFixture:
        return RuntimeCreationDecision(False, _UNAVAILABLE)
    if type(clock) is not SyntheticClock or type(probe) is not SyntheticProbe:
        return RuntimeCreationDecision(False, _UNAVAILABLE)
    if not (_native_str(catalog_root) and _native_str(package_root)):
        return RuntimeCreationDecision(False, _UNAVAILABLE)
    if not (os.path.isabs(catalog_root) and os.path.isabs(package_root)):
        return RuntimeCreationDecision(False, _UNAVAILABLE)
    if catalog_root == package_root or "\x00" in catalog_root or "\x00" in package_root:
        return RuntimeCreationDecision(False, _UNAVAILABLE)
    if (catalog_root.startswith(package_root + os.sep)
            or package_root.startswith(catalog_root + os.sep)):
        return RuntimeCreationDecision(False, _UNAVAILABLE)

    roots = []
    parent_fds = []
    try:
        for path in (catalog_root, package_root):
            located = _parent_fd(path)
            if located is None:
                raise OSError(errno.EINVAL, "unsafe parent chain")
            parent_fds.append(located)
        for (parent_fd, name), path in zip(parent_fds, (catalog_root, package_root)):
            os.mkdir(name, 0o700, dir_fd=parent_fd)
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                         dir_fd=parent_fd)
            roots.append(fd)
        stats = tuple(os.fstat(fd) for fd in roots)
        if (stats[0].st_dev, stats[0].st_ino) == (stats[1].st_dev, stats[1].st_ino):
            raise OSError(errno.EEXIST, "roots share identity")
    except (OSError, ValueError, TypeError):
        for fd in roots:
            try:
                os.close(fd)
            except OSError:
                pass
        for path in (catalog_root, package_root):
            try:
                os.rmdir(path)
            except OSError:
                pass
        return RuntimeCreationDecision(False, _UNAVAILABLE)
    finally:
        for parent_fd, _ in parent_fds:
            try:
                os.close(parent_fd)
            except OSError:
                pass
    runtime = SyntheticRuntime(catalog_root, package_root, control, clock,
                               probe, limits, tuple(roots), stats)
    return RuntimeCreationDecision(True, None, runtime)
