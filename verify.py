"""Rebuild and exercise only this self-contained directory, or check the manifest."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"
MANIFEST = ROOT / "SHA256SUMS.txt"


def files():
    for item in sorted(ROOT.rglob("*")):
        name = item.relative_to(ROOT)
        if item == MANIFEST or any(p.startswith(".") or p=="__pycache__" for p in name.parts):
            continue
        if item.is_symlink():
            raise ValueError("Unexpected symbolic link")
        if item.is_file():
            yield item


def content():
    return "".join(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.relative_to(ROOT).as_posix()+"\n"
                   for path in files())


def verify():
    expected = MANIFEST.read_text(encoding="utf-8")
    if expected != content():
        raise SystemExit("File list or checksum differs from the local manifest.")
    print(f"Verified {len(expected.splitlines())} files.")


def run(args):
    proc = subprocess.run([sys.executable,"-B",*args],cwd=ROOT,stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT,text=True,timeout=90)
    if proc.returncode:
        print(proc.stdout,file=sys.stderr)
        raise SystemExit(proc.returncode)
    return proc.stdout


def rebuild():
    ART.mkdir(exist_ok=True)
    print(run(["portable.py"]).strip())
    run(["benchmark.py"])
    tests = run(["-m","unittest","discover","-s","tests","-v","-b"])
    (ART/"test_report.txt").write_text(tests,encoding="utf-8")
    print(tests[tests.rfind("Ran "):].strip())
    smoke = run(["smoke.py"])
    value = json.loads(smoke)
    if value.get("ok") is not True or len(value["services"]) != 4:
        raise SystemExit("Incomplete smoke test")
    (ART/"smoke.json").write_text(smoke,encoding="utf-8")
    print("Loopback-only startup and review replay passed for four services.")
    MANIFEST.write_text(content(),encoding="utf-8")
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Check the existing file list without rebuilding")
    if parser.parse_args().check:
        verify()
    else:
        rebuild()
