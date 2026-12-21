"""Review probes of the target synthetic model, not an independent oracle."""
from pathlib import Path
import copy
import json
import runpy

ROOT = Path(__file__).resolve().parents[3]
model = runpy.run_path(str(ROOT / 'tests/spec/test_verification_authority_spec.py'))
observations = []
for label, edits in [
    ('required_fields_wrong_entity', [('request', 'check', 'required_fields'),
                                      ('field_policy', 'entity', 'order')]),
    ('non_empty_wrong_fixed_source', [('verify', 'source', 'other.rows')]),
]:
    value = copy.deepcopy(model['F']['base'])
    for area, field, replacement in edits:
        value[area][field] = replacement
    outcomes = [model[name](value) for name in
                ('authority_outcome', 'source_outcome', 'content_outcome')]
    observations.append({'probe': label, 'outcomes': outcomes,
                         'unexpectedly_all_eligible': outcomes == ['eligible', 'admitted', 'pass']})
print(json.dumps({'classification': 'synthetic_model_review_probe_not_business_red',
                  'observations': observations}, indent=2))
raise SystemExit(1 if any(item['unexpectedly_all_eligible'] for item in observations) else 0)
