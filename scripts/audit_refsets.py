"""Compare two unmodified NHS Primary Care Domain content TSV files locally.

    python scripts/audit_refsets.py previous.txt current.txt

No codes or clinical descriptions are published. All identifiers stay as text.
The NHS content file excludes drug lists. Obtain those through TRUD separately.
"""
import csv
import hashlib
from pathlib import Path
import sys


def memberships(path, catalogue):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        fields = {"PCD Refset ID", "Cluster_ID", "SNOMED_code"}
        if not fields.issubset(rows.fieldnames or []):
            raise ValueError("Expected the NHS PCD_Refset_Content tab-separated file")
        data = {}
        for row in rows:
            name = row["Cluster_ID"]
            if name not in catalogue:
                continue
            code, ref = row["SNOMED_code"], row["PCD Refset ID"]
            if ref != catalogue[name] or not code or not code.isdecimal():
                raise ValueError(f"Inspect the reference-set ID or code format for {name}")
            data.setdefault(name, set()).add(code)
        if not data:
            raise ValueError("No recognised reference sets")
        return data


def changes(before, after):
    for name in sorted(before.keys() | after.keys()):
        old, new = before.get(name, set()), after.get(name, set())
        if old != new:
            yield name, len(old), len(new), len(new - old), len(old - new)


def main(old, new):
    table = Path(__file__).resolve().parents[1] / "references" / "clusters.tsv"
    with table.open(encoding="utf-8-sig") as stream:
        rows = csv.DictReader((s for s in stream if not s.startswith("#")), delimiter="\t")
        catalogue = {r["national name"]: r["refset"] for r in rows if r["refset"]}
    a, b = (memberships(p, catalogue) for p in (old, new))
    for path in (old, new):
        print(Path(path).name, hashlib.sha256(Path(path).read_bytes()).hexdigest())
    print("National names with membership in the second file:", len(b))
    print("No membership found, verify separately:", ", ".join(sorted(catalogue.keys() - b.keys())))
    print("Cluster\tPrevious\tCurrent\tAdded\tRemoved")
    for row in changes(a, b):
        print(*row, sep="\t")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError) as error:
        sys.exit(str(error))
