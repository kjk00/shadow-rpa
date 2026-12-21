"""Independent S3.16 continuation evidence; never overwrite prior runs."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
LABEL = sys.argv[1]
PREFIX = ROOT / ("docs/test-reports/evidence/s3-persist-count-content-cont-test-" + LABEL + "-2026-12-11")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def source_files():
    return sorted(p for p in (ROOT / "src").rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts)

def inputs():
    core = [ROOT / p for p in (
        "docs/adr/0033-persist-count-content-assessment.md",
        "docs/test-plans/s3-persist-count-content-v1.md",
        "docs/traceability.csv", "tools/check_m0.py")]
    return sorted(set(core + source_files()
                      + list((ROOT / "tests/unit").glob("*.py"))
                      + list((ROOT / "tests/spec").glob("*.py"))))

def digests(paths):
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}

assert sys.version_info[:2] == (3, 12)
module = ROOT / "src/shadow_rpa/execution/persist_count.py"
assert module.is_file()
red = json.loads((ROOT / "docs/test-reports/evidence/s3-persist-count-content-test-red-2026-12-11.metadata.json").read_text())
for relative, expected in red["inputs_before"].items():
    assert sha(ROOT / relative) == expected, relative
metadata_path = Path(str(PREFIX) + ".metadata.json")
assert not metadata_path.exists(), "Evidence path already exists"
meta = dict(classification="independent_local_pure_behavior_regression_not_service_uat_or_production",
            label=LABEL, started_utc=datetime.now(timezone.utc).isoformat(), python=sys.version,
            inputs_before=digests(inputs()),
            exact_src_files_before=[str(p.relative_to(ROOT)) for p in source_files()], commands=[])
commands = [
    ("target", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/unit", "-p", "test_persist_count_content.py", "-v"]),
    ("unit", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/unit", "-q"]),
    ("spec", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-q"]),
]
for label, command in commands:
    output_path = Path(str(PREFIX) + "-" + label + ".txt")
    assert not output_path.exists(), "Evidence output already exists"
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    output = result.stdout + result.stderr
    with output_path.open("x") as stream:
        stream.write(output)
    meta["commands"].append(dict(label=label, command=command, started_utc=started,
        finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=result.returncode,
        output_path=str(output_path.relative_to(ROOT)), output_sha256=sha(output_path)))
    print(label + ": exit " + str(result.returncode) + "; " + output[-500:])
meta["inputs_after"] = digests(inputs())
meta["exact_src_files_after"] = [str(p.relative_to(ROOT)) for p in source_files()]
meta["inputs_unchanged"] = meta["inputs_before"] == meta["inputs_after"]
meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
with metadata_path.open("x") as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
assert meta["inputs_unchanged"], "Execution inputs changed"
