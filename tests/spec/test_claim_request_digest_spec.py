"""Pure standard-library checks for ClaimRequest's current digest value domain.

These checks validate fixture consistency, the current ClaimRequest value domain,
and one explicitly non-ClaimRequest JCS primitive probe. They are not a general
RFC 8785 implementation and do not prove a production encoder or recovery service.
"""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/s3-claim-response-recovery-vectors-v1.json"
OPENAPI_PATH = ROOT / "docs/contracts/openapi.json"


class DuplicateObjectKey(ValueError):
    pass


class InvalidUnicodeScalar(ValueError):
    pass


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateObjectKey(key)
        result[key] = value
    return result


def _reject_surrogates(value: Any) -> None:
    if isinstance(value, str):
        if any(0xD800 <= ord(character) <= 0xDFFF for character in value):
            raise InvalidUnicodeScalar("isolated surrogate")
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)


def parse_raw_json(raw: str | bytes) -> Any:
    if isinstance(raw, bytes):
        text = raw.decode("utf-8", errors="strict")
    else:
        text = raw
    value = json.loads(text, object_pairs_hook=_reject_duplicate_pairs)
    _reject_surrogates(value)
    return value


def _jcs_primitive_object_bytes(raw: str) -> bytes:
    """Serialize only the fixture's object/string primitive without a JCS library."""
    value = parse_raw_json(raw)
    if not isinstance(value, dict) or any(not isinstance(item, str) for item in value.values()):
        raise ValueError("primitive probe requires an object of string values")

    def utf16_sort_key(text: str) -> bytes:
        return text.encode("utf-16-be", errors="strict")

    members = []
    for key in sorted(value, key=utf16_sort_key):
        key_json = json.dumps(key, ensure_ascii=False, separators=(",", ":"))
        value_json = json.dumps(value[key], ensure_ascii=False, separators=(",", ":"))
        members.append(f"{key_json}:{value_json}")
    return ("{" + ",".join(members) + "}").encode("utf-8", errors="strict")


def _schema_errors(instance: Any, schema: dict[str, Any], openapi: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(instance, dict):
        return ["ClaimRequest must be an object"]
    required = schema.get("required", [])
    for name in required:
        if name not in instance:
            errors.append(f"missing:{name}")
    properties = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        for name in instance.keys() - properties.keys():
            errors.append(f"unknown:{name}")

    for name, value in instance.items():
        if name not in properties:
            continue
        rule = properties[name]
        reference = rule.get("$ref")
        if reference:
            target = openapi["components"]["schemas"][reference.rsplit("/", 1)[-1]]
            if target.get("type") == "object":
                errors.extend(f"{name}:{error}" for error in _schema_errors(value, target, openapi))
            elif target.get("type") == "string":
                if not isinstance(value, str):
                    errors.append(f"type:{name}")
                elif "enum" in target and value not in target["enum"]:
                    errors.append(f"enum:{name}")
            continue
        if rule.get("type") == "string":
            if not isinstance(value, str):
                errors.append(f"type:{name}")
                continue
            if "enum" in rule and value not in rule["enum"]:
                errors.append(f"enum:{name}")
            if len(value) < rule.get("minLength", 0) or len(value) > rule.get("maxLength", float("inf")):
                errors.append(f"length:{name}")
        elif rule.get("type") == "array":
            if not isinstance(value, list):
                errors.append(f"type:{name}")
                continue
            if len(value) < rule.get("minItems", 0) or len(value) > rule.get("maxItems", float("inf")):
                errors.append(f"items:{name}")
                continue
            item_rule = rule["items"]
            if "$ref" in item_rule:
                target = openapi["components"]["schemas"][item_rule["$ref"].rsplit("/", 1)[-1]]
                for index, item in enumerate(value):
                    errors.extend(f"{name}[{index}]:{error}" for error in _schema_errors(item, target, openapi))
            else:
                for index, item in enumerate(value):
                    if item_rule.get("type") == "string":
                        if not isinstance(item, str):
                            errors.append(f"type:{name}[{index}]")
                        elif len(item) < item_rule.get("minLength", 0) or len(item) > item_rule.get("maxLength", float("inf")):
                            errors.append(f"length:{name}[{index}]")
    return errors


def _jcs_object_bytes(value: dict[str, Any]) -> bytes:
    """Canonicalize the current string/object/array ClaimRequest value domain."""
    if any(not isinstance(item, str) for item in value.values() if not isinstance(item, (dict, list))):
        raise ValueError("unexpected scalar type")

    def encode(item: Any) -> str:
        if isinstance(item, str):
            return json.dumps(item, ensure_ascii=False, separators=(",", ":"))
        if isinstance(item, list):
            return "[" + ",".join(encode(child) for child in item) + "]"
        if isinstance(item, dict):
            ordered = sorted(item, key=lambda key: key.encode("utf-16-be", errors="strict"))
            return "{" + ",".join(encode(key) + ":" + encode(item[key]) for key in ordered) + "}"
        raise ValueError("number, boolean and null are outside current ClaimRequest domain")

    return encode(value).encode("utf-8", errors="strict")


class ClaimRequestDigestSpecificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        cls.openapi = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
        cls.schema = cls.openapi["components"]["schemas"]["ClaimRequest"]
        cls.vectors = {vector["id"]: vector for vector in cls.fixture["vectors"]}

    def test_base_request_matches_schema_canonical_bytes_and_sha256(self) -> None:
        request = self.fixture["base_request"]
        self.assertEqual(_schema_errors(request, self.schema, self.openapi), [])
        canonical = _jcs_object_bytes(request)
        self.assertEqual(canonical.decode("utf-8"), self.fixture["base_canonical_utf8"])
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), self.fixture["base_sha256"])
        self.assertEqual(set(request), set(self.schema["required"]))

    def test_cr09_utf16_sort_primitive_bytes_and_digest(self) -> None:
        vector = self.vectors["CR-CANON-09"]
        self.assertEqual(vector["kind"], "jcs-primitive-probe-not-a-ClaimRequest")
        canonical = _jcs_primitive_object_bytes(vector["raw_json"])
        self.assertEqual(canonical.decode("utf-8"), vector["canonical_utf8"])
        self.assertEqual(canonical.hex(), vector["canonical_utf8_hex"])
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), vector["canonical_sha256"])
        parsed = parse_raw_json(vector["raw_json"])
        self.assertTrue(_schema_errors(parsed, self.schema, self.openapi))

    def test_raw_parser_rejects_duplicate_keys_and_isolated_surrogates(self) -> None:
        vector = self.vectors["CR-CANON-10"]
        for raw in vector["raw_json_cases"]:
            with self.subTest(raw=raw):
                with self.assertRaises((DuplicateObjectKey, InvalidUnicodeScalar)):
                    parse_raw_json(raw)
        valid_pair = parse_raw_json('{"os":"linux","os_version":"\\uD800\\uDC00"}')
        self.assertEqual(valid_pair["os_version"], "𐀀")
        self.assertEqual(_schema_errors(valid_pair, self.schema, self.openapi), [
            "missing:architecture", "missing:agent_version", "missing:dsl_versions", "missing:adapters"
        ])

    def test_raw_parser_rejects_invalid_utf8(self) -> None:
        with self.assertRaises(UnicodeDecodeError):
            parse_raw_json(b'{"os_version":"\xed\xa0\x80"}')

    def test_claim_request_schema_negative_cases_precede_digest(self) -> None:
        base = self.fixture["base_request"]
        cases: list[tuple[str, Any]] = []
        unknown = dict(base)
        unknown["unexpected"] = "x"
        cases.append(("unknown property", unknown))
        missing = dict(base)
        del missing["agent_version"]
        cases.append(("missing required field", missing))
        for name, value in (("os_version", None), ("architecture", 3), ("os", "plan9"), ("agent_version", ""), ("os_version", "x" * 129)):
            invalid = dict(base)
            invalid[name] = value
            cases.append((f"invalid {name}", invalid))
        numeric = dict(base)
        numeric["agent_version"] = 1
        cases.append(("number in string field", numeric))
        for label, instance in cases:
            with self.subTest(case=label):
                self.assertTrue(_schema_errors(instance, self.schema, self.openapi))

    def test_fixture_schema_negative_raw_inputs_are_rejected_before_digest(self) -> None:
        for vector_id in ("CR-CANON-11", "CR-CANON-12"):
            vector = self.vectors[vector_id]
            self.assertEqual(vector["expected_canonical_utf8"], "not_applicable_rejected_before_digest")
            self.assertEqual(vector["expected_sha256"], "not_applicable_rejected_before_digest")
            for raw in vector["raw_json_cases"]:
                with self.subTest(vector=vector_id, raw=raw):
                    instance = parse_raw_json(raw)
                    self.assertTrue(_schema_errors(instance, self.schema, self.openapi))
                    canonicalizer = Mock(side_effect=_jcs_object_bytes)
                    schema_errors = _schema_errors(instance, self.schema, self.openapi)
                    if schema_errors:
                        canonical = None
                    else:
                        canonical = canonicalizer(instance)
                    self.assertIsNone(canonical)
                    canonicalizer.assert_not_called()

    def test_array_order_and_duplicate_elements_are_preserved(self) -> None:
        base = self.fixture["base_request"]
        first = dict(base, dsl_versions=["1", "2"], adapters=[{"id": "a", "version": "1"}, {"id": "b", "version": "1"}])
        reordered = dict(base, dsl_versions=["2", "1"], adapters=[{"id": "b", "version": "1"}, {"id": "a", "version": "1"}])
        duplicate = dict(base, dsl_versions=["1", "1"])
        self.assertEqual(_schema_errors(first, self.schema, self.openapi), [])
        self.assertEqual(_schema_errors(reordered, self.schema, self.openapi), [])
        self.assertEqual(_schema_errors(duplicate, self.schema, self.openapi), [])
        first_bytes = _jcs_object_bytes(first)
        reordered_bytes = _jcs_object_bytes(reordered)
        duplicate_bytes = _jcs_object_bytes(duplicate)
        self.assertNotEqual(first_bytes, reordered_bytes)
        self.assertNotEqual(hashlib.sha256(first_bytes).digest(), hashlib.sha256(reordered_bytes).digest())
        self.assertEqual(duplicate["dsl_versions"], ["1", "1"])
        self.assertNotEqual(_jcs_object_bytes(base), duplicate_bytes)

    def test_fixture_vectors_have_complete_raw_inputs_and_expected_oracles(self) -> None:
        for vector_id in (
            "CR-CANON-01", "CR-CANON-02", "CR-CANON-03", "CR-CANON-04",
            "CR-CANON-05", "CR-CANON-06", "CR-CANON-07", "CR-CANON-08",
            "CR-CANON-11", "CR-CANON-12", "CR-CANON-13",
        ):
            with self.subTest(vector=vector_id):
                vector = self.vectors[vector_id]
                self.assertTrue(vector.get("raw_json_cases"), vector_id)
                for raw in vector["raw_json_cases"]:
                    self.assertIsInstance(raw, str, vector_id)
                    self.assertTrue(raw, vector_id)
                if vector.get("expected") == "reject before digest":
                    self.assertEqual(vector.get("expected_canonical_utf8"), "not_applicable_rejected_before_digest", vector_id)
                    self.assertEqual(vector.get("expected_sha256"), "not_applicable_rejected_before_digest", vector_id)
                else:
                    self.assertIn("expected_canonical_utf8", vector, vector_id)
                    self.assertTrue(vector.get("expected_sha256"), vector_id)
                    self.assertNotIn("TO_BE_FILLED", vector["expected_sha256"], vector_id)

        key_vector = self.vectors["CR-CANON-13"]
        self.assertEqual(key_vector["expected_canonical_utf8"], self.fixture["base_canonical_utf8"])
        self.assertEqual(key_vector["expected_sha256"], self.fixture["base_sha256"])
        self.assertEqual(len(key_vector.get("idempotency_keys", [])), 2)
        self.assertNotEqual(key_vector["idempotency_keys"][0], key_vector["idempotency_keys"][1])

    def test_claim_vectors_match_independent_reference_bytes_and_hashes(self) -> None:
        evidence = json.loads((ROOT / "docs/test-reports/evidence/claim-jcs-node-reference-2026-12-21.json").read_text(encoding="utf-8"))
        self.assertEqual(evidence["node_version"], "v26.13.1")
        self.assertEqual(evidence["method"], "JSON.parse(raw); recursively sort object keys by JS default UTF-16 order; JSON.stringify; SHA-256 UTF-8")
        oracle = {item["id"]: item for item in evidence["vectors"]}
        for vector_id in ("CR-CANON-01", "CR-CANON-02", "CR-CANON-03", "CR-CANON-04", "CR-CANON-05", "CR-CANON-06", "CR-CANON-07", "CR-CANON-08"):
            vector = self.vectors[vector_id]
            reference = oracle[vector_id]
            with self.subTest(vector=vector_id):
                self.assertEqual(reference["raw_json"], vector["raw_json_cases"][0])
                self.assertEqual(reference["canonical_utf8"], vector["expected_canonical_utf8"])
                self.assertEqual(reference["sha256"], vector["expected_sha256"])
                self.assertEqual(reference["canonical_utf8_hex"], reference["canonical_utf8"].encode("utf-8").hex())
                self.assertEqual(
                    hashlib.sha256(reference["canonical_utf8"].encode("utf-8")).hexdigest(),
                    reference["sha256"],
                )

    def test_current_vectors_match_their_canonical_bytes_and_hashes(self) -> None:
        for vector_id in ("CR-CANON-01", "CR-CANON-02", "CR-CANON-03", "CR-CANON-04", "CR-CANON-05", "CR-CANON-06", "CR-CANON-07", "CR-CANON-08"):
            vector = self.vectors[vector_id]
            with self.subTest(vector=vector_id):
                for raw in vector["raw_json_cases"]:
                    request = parse_raw_json(raw)
                    self.assertEqual(_schema_errors(request, self.schema, self.openapi), [])
                    canonical = _jcs_object_bytes(request)
                    self.assertEqual(canonical.decode("utf-8"), vector["expected_canonical_utf8"])
                    self.assertEqual(hashlib.sha256(canonical).hexdigest(), vector["expected_sha256"])

    def test_equivalent_and_distinct_vector_relations(self) -> None:
        def digest(raw: str) -> tuple[bytes, str]:
            request = parse_raw_json(raw)
            self.assertEqual(_schema_errors(request, self.schema, self.openapi), [])
            canonical = _jcs_object_bytes(request)
            return canonical, hashlib.sha256(canonical).hexdigest()

        def pair(left: str, right: str, same: bool) -> None:
            left_bytes, left_hash = digest(left)
            right_bytes, right_hash = digest(right)
            self.assertEqual(left_bytes == right_bytes, same)
            self.assertEqual(left_hash == right_hash, same)

        base = json.dumps(self.fixture["base_request"], separators=(",", ":"), ensure_ascii=False)
        pair(base, self.vectors["CR-CANON-01"]["raw_json_cases"][0], True)
        pair(
            '{"os":"linux","os_version":"1","architecture":"x86_64","agent_version":"1","dsl_versions":["1"],"adapters":[{"id":"a","version":"1"}]}',
            self.vectors["CR-CANON-02"]["raw_json_cases"][0], True,
        )
        pair(
            '{"os":"linux","os_version":"café","architecture":"x86_64","agent_version":"1","dsl_versions":["1"],"adapters":[]}',
            self.vectors["CR-CANON-06"]["raw_json_cases"][0], True,
        )
        pair(
            '{"os":"linux","os_version":"café","architecture":"x86_64","agent_version":"1","dsl_versions":["1"],"adapters":[]}',
            self.vectors["CR-CANON-07"]["raw_json_cases"][0], False,
        )
        for vector_id in ("CR-CANON-03", "CR-CANON-04", "CR-CANON-05", "CR-CANON-08"):
            with self.subTest(vector=vector_id):
                pair(base, self.vectors[vector_id]["raw_json_cases"][0], False)

    def test_idempotency_key_is_outside_body_digest(self) -> None:
        vector = self.vectors["CR-CANON-13"]
        canonical = _jcs_object_bytes(parse_raw_json(vector["raw_json_cases"][0]))
        self.assertEqual(canonical.decode("utf-8"), vector["expected_canonical_utf8"])
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), vector["expected_sha256"])
        self.assertEqual(len(set(vector["idempotency_keys"])), 2)
        self.assertNotIn("Idempotency-Key", parse_raw_json(vector["raw_json_cases"][0]))


if __name__ == "__main__":
    unittest.main()
