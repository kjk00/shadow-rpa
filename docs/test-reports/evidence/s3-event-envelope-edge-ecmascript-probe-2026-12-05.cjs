'use strict';

const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const openapi = JSON.parse(fs.readFileSync(path.join(root, 'docs/contracts/openapi.json'), 'utf8'));
const fixture = JSON.parse(fs.readFileSync(path.join(root, 'docs/test-fixtures/s3-event-envelope-edge-v1.json'), 'utf8'));
const patternSource = process.argv[2] === '--historical-pattern'
  ? '^[A-Za-z][A-Za-z0-9_-]{0,127}$'
  : openapi.components.schemas.ExecutionEvent.properties.step_id.pattern;
const pattern = new RegExp(patternSource);
const patternLabel = process.argv[2] === '--historical-pattern' ? 'historical' : 'current';
let discrepancies = 0;
for (const vector of fixture.step_id_vectors) {
  const value = Object.hasOwn(vector, 'value')
    ? vector.value
    : vector.prefix + vector.repeat_character.repeat(vector.repeat_count);
  const actual = pattern.test(value);
  discrepancies += Number(actual !== vector.expected_valid);
  console.log(`case=${vector.case_id}; schema=ExecutionEvent.step_id; expected=${vector.expected_valid}; actual=${actual}`);
}
console.log(`SUMMARY engine=ECMAScript; version=${process.version}; pattern=${patternLabel}; checks=${fixture.step_id_vectors.length}; discrepancies=${discrepancies}`);
process.exitCode = discrepancies === 0 ? 0 : 1;
