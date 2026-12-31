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
        # Every example, made offline and then with a made-up address from a range kept for documentation (RFC 5737)
        modes = (("offline", ["--offline"], b"127.0.0.1"), ("configured", ["--source-address", "192.0.2.10"], b"192.0.2.10"))
        for example, (mode, options, address) in ((e, m) for e in examples for m in modes):
            dst = Path(d) / f"{example.stem}-{mode}"
            made = subprocess.run(cmd + ["--bundle", example, dst] + options, cwd=d, capture_output=True, text=True, encoding="utf-8")
            if made.returncode:                                      # shown only now: the example address gives a warning each time
                raise ValueError(f"{example.name}, {mode}: {made.stderr}")
            manifest = json.loads((dst / "manifest.json").read_text(encoding="utf-8"))
            if manifest["native_export"] is not False:
                raise ValueError("A generated handover is not marked as generated")
            rpt = dst / "report.rpt"
            if manifest["gaps"]:
                if rpt.exists():
                    raise ValueError("A partial file was produced")
                if manifest["report_file"] is not None:
                    raise ValueError("The manifest describes a file that was not made")
                manual += 1
            else:
                raw = rpt.read_bytes()
                if manifest["report_file"]["mode"] != mode or address not in raw[:40]:
                    raise ValueError("Wrong source address or mode in the " + mode + " file")
                if raw.count(bytes.fromhex("00000000BE148515")) != manifest["reports"]:
                    raise ValueError("A report is missing the format marker")
                for args in (["--read", rpt], ["--check", dst / "plan.json", rpt]):
                    subprocess.run(cmd + args, check=True, cwd=d, stdout=subprocess.DEVNULL)
                complete += 1
        if not complete or not manual:
            raise ValueError("Expected both a complete report and a manual example")
        print(f"Verified {len(names)} files, {complete} complete handovers and {manual} manual ones, offline and with a source address")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python tests/check_release.py systmone-report-builder.zip")
    verify(sys.argv[1])
