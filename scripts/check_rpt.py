"""Check that .rpt files survive being read and written back: check.py file.rpt [more.rpt ...]

For each file, confirms that loads() then dumps() gives back identical bytes. Prints counts only,
never titles or ids. The exit code is 0 only if every file passes.
"""
import sys

import rptfile


def check(path: str) -> bool:
    with open(path, "rb") as stream:
        data = stream.read()
    try:
        parsed = rptfile.loads(data)
        again = rptfile.dumps(parsed)
    except rptfile.RptError as error:
        print(f"FAILED     {len(data)} bytes: {error}")
        return False
    same = again == data
    print(f"{'identical' if same else 'DIFFERENT'}  {len(data)} bytes in, {len(again)} out, "
          f"{len(parsed.reports)} reports, {sum(len(r.criteria) for r in parsed.reports)} criteria, "
          f"{sum(len(r.joins) for r in parsed.reports)} joins")
    return same


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [check(path) for path in sys.argv[1:]]
    print(f"{sum(results)} of {len(results)} files identical")
    sys.exit(0 if all(results) else 1)
