// Native RegExp and explicit JSON string gate only; not a JSON Schema engine.
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const fixturePath = path.join(root, 'docs/test-fixtures/s3-fencing-token-v1.json');
const bytes = fs.readFileSync(fixturePath);
const fixture = JSON.parse(bytes);
const patterns = { old: '^[1-9][0-9]*$', current: '^[1-9][0-9]*(?![\\s\\S])' };
const results = Object.fromEntries(Object.entries(patterns).map(([name, pattern]) => {
  const regex = new RegExp(pattern);
  const rows = fixture.vectors.map(vector => ({
    case_id: vector.case_id, expected_valid: vector.expected_valid,
    actual_valid: typeof vector.value === 'string' && regex.test(vector.value),
  }));
  return [name, { pattern, checked: rows.length,
    mismatches: rows.filter(row => row.actual_valid !== row.expected_valid), rows }];
}));
console.log(JSON.stringify({ utc: new Date().toISOString(), executable: process.execPath,
  node: process.version, v8: process.versions.v8,
  fixture_sha256: crypto.createHash('sha256').update(bytes).digest('hex'),
  scope: 'native RegExp with explicit typeof string gate; no JSON Schema engine', results }, null, 2));
process.exitCode = Object.values(results).some(result => result.mismatches.length) ? 1 : 0;
