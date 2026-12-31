"""Run against the trusted git archive before and after releasing the asset."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zipfile


def verify(archive):
    root = Path(__file__).resolve().parents[1]
    prefix = "systmone-report-builder/"
    expected = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()
                and (p.relative_to(root).parts[0] in ("examples", "references", "scripts")
                     or p.relative_to(root).as_posix() in ("SKILL.md", "AGENTS.md", "README.md", "LICENSE"))
                and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    with tempfile.TemporaryDirectory() as d:
        with zipfile.ZipFile(archive) as z:
            names = [x for x in z.namelist() if not x.endswith("/")]
            if sorted(names) != sorted(prefix + n for n in expected):
                raise ValueError("Archive file list differs from the release tree")
            for name, path in expected.items():
                payload = z.read(prefix + name)
                if payload != path.read_bytes():
                    raise ValueError("Content differs for " + name)
                dest = Path(d) / prefix / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(payload)
        folder = Path(d) / prefix
        examples = list((folder / "examples").glob("*.json"))
        if not examples:
            raise ValueError("No examples in the ZIP")
        cmd = [sys.executable, "-B", "-X", "utf8", str(folder / "scripts" / "s1build.py")]
        complete = manual = 0
        for example in examples:
            dst = Path(d) / example.stem
            subprocess.run(cmd + ["--bundle", example, dst], check=True, cwd=d, stdout=subprocess.DEVNULL)
            manifest = json.loads((dst / "manifest.json").read_text(encoding="utf-8"))
            rpt = dst / "report.rpt"
            if manifest["gaps"]:
                if rpt.exists():
                    raise ValueError("A partial file was produced")
                manual += 1
            else:
                for args in (["--read", rpt], ["--check", dst / "plan.json", rpt]):
                    subprocess.run(cmd + args, check=True, cwd=d, stdout=subprocess.DEVNULL)
                complete += 1
        if not complete or not manual:
            raise ValueError("Expected both a complete report and a manual example")
        print(f"Verified {len(names)} files, {complete} complete examples, {manual} manual examples")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python tests/check_release.py systmone-report-builder.zip")
    verify(sys.argv[1])
