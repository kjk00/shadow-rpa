"""Review-only final identity readback and narrow wide-child freeze probe."""
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from shadow_rpa.execution import synthetic_row as m

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / 'docs/test-reports/evidence'
def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()

start = datetime.now(timezone.utc).isoformat()
prior = json.loads((EVIDENCE / 's3-synthetic-row-shared-review-probes-02-2026-12-12.json').read_text())
assert prior['exit_code'] == 0 and prior['before'] == prior['after']
before = {path: digest(path) for path in prior['before']}
assert before == prior['before']
raw_prior = EVIDENCE / 's3-synthetic-row-shared-review-probes-02-2026-12-12.txt'
assert hashlib.sha256(raw_prior.read_bytes()).hexdigest() == prior['raw_sha256']
assert Path(m.__file__).resolve() == ROOT / 'src/shadow_rpa/execution/synthetic_row.py'

# Confirm the corrected source has no rescan loop at container close.
tree = ast.parse((ROOT / 'src/shadow_rpa/execution/synthetic_row.py').read_text())
frame = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == '_Frame')
freeze = next(node for node in frame.body if isinstance(node, ast.FunctionDef) and node.name == 'freeze')
assert not any(isinstance(node, (ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)) for node in ast.walk(freeze))

# 1000 empty child arrays: root, key, parent array, 1000 children = 1003 nodes.
uid = '00000001-0000-0000-0000-000000000000'
raw = ('{"occurrence_id":"' + uid + '","value":{"x":[' + ','.join(['[]'] * 1000) + ']}}\n').encode()
policy = dict(max_bytes=len(raw), max_nodes=1003, max_text_codepoints=1, max_depth=2, max_integer_bits=0)
def run(cutoff):
    ledger = m._RowLedger(policy=policy)
    checkpoint = m._RowCheckpoint(stop_before_step=cutoff)
    result = m._decode_synthetic_row_shared(raw, expected_occurrence_id=uid, ledger=ledger, checkpoint=checkpoint)
    return result, ledger, checkpoint

result, ledger, checkpoint = run(None)
assert result.passed and (ledger.nodes_used, ledger.text_codepoints_used) == (1003, 1)
assert result.copy_row()['value'] == {'x': [[] for _ in range(1000)]}
trace = checkpoint.copy_trace()
counts = Counter(item[0] for item in trace)
assert counts['freeze_node'] == 1003
assert counts['freeze_before'] == counts['freeze_after'] == 1002
cutoff = next(step for stage, ordinal, step in trace if stage == 'freeze_node' and ordinal == 500)
result, ledger, stopped = run(cutoff)
assert result.error_code == 'SYNTHETIC_ROW_CHECKPOINT_STOPPED' and ledger.failed
assert stopped.copy_trace() == trace[:cutoff]
assert sum(item[0] == 'freeze_node' for item in stopped.copy_trace()) == 500
assert result.copy_row() is None
fresh = m._RowCheckpoint(stop_before_step=None)
closed = m._decode_synthetic_row_shared(b'bad', expected_occurrence_id=uid, ledger=ledger, checkpoint=fresh)
assert closed.error_code == 'SYNTHETIC_ROW_CONTEXT_CLOSED' and fresh.copy_trace() == ()
after = {path: digest(path) for path in prior['before']}
assert before == after
record = dict(
    scope='Independent continuation review: prior final probe02 readback and narrow wide-child resource probe; no runtime/time acceptance',
    started_utc=start, finished_utc=datetime.now(timezone.utc).isoformat(),
    command=[sys.executable, '-B', 'docs/test-reports/evidence/s3-synthetic-row-shared-review-continuation-2026-12-12.py'],
    exit_code=0, module_origin=str(Path(m.__file__).resolve()),
    source_sha256=before['src/shadow_rpa/execution/synthetic_row.py'],
    prior_probe02_identity_and_raw_verified=True, before=before, after=after, input_stable=True,
    freeze_has_no_rescan_loop=True, wide_child_nodes=1003, wide_child_containers=1002,
    cutoff_freeze_prefix=500, post_failure_checkpoint_steps=fresh.steps_completed,
    script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
)
target = EVIDENCE / 's3-synthetic-row-shared-review-continuation-2026-12-12.json'
with target.open('x') as stream:
    json.dump(record, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print('PASS continuation review: probe02 readback; no freeze rescan loop; 1003 wide-child nodes; cutoff500; closed ledger zero checkpoint')
