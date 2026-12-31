"""Checks for complete handovers and the run-date register logic."""
import contextlib
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_refsets
import rptfile
import s1build as b


def simple():
    return {"question": "Register at run date", "folder": "Review", "unit": "practice",
            "include": ["DM_REG"], "titles": {"DM_REG": "DM REG01 - Diabetes"}, "reports": []}


class Handover(unittest.TestCase):
    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return b.main(list(map(str, args)))

    def test_examples_and_direct_register(self):
        for plan in [simple()] + [b._json(p) for p in (ROOT / "examples").glob("*.json")]:
            with self.subTest(plan["question"]), tempfile.TemporaryDirectory() as d:
                src, dst = Path(d) / "plan.json", Path(d) / "handover"
                src.write_text(json.dumps(plan), encoding="utf-8")
                self.assertEqual(0, self.cli("--bundle", src, dst))
                self.assertEqual(1, self.cli("--bundle", src, dst))
                manifest = b._json(dst / "manifest.json")
                self.assertFalse(manifest["run"])
                for name, digest in manifest["sha256"].items():
                    self.assertEqual(digest, hashlib.sha256((dst / name).read_bytes()).hexdigest())
                if b.gaps(b.build(plan)):
                    self.assertFalse((dst / "report.rpt").exists())
                else:
                    self.assertEqual(0, self.cli("--check", dst / "plan.json", dst / "report.rpt"))
                    self.assertEqual(0, self.cli("--read", dst / "report.rpt"))
                    self.assertTrue(manifest["final_reports"])
                    for title in manifest["final_reports"]:
                        self.assertIn(title, (dst / "steps.txt").read_text(encoding="utf-8-sig"))

    def test_direct_register_definition_and_alias(self):
        p = simple()
        obj = b.build(p)
        self.assertEqual([r.title for r in obj.reports], ["DM REG01 - Diabetes"])
        self.assertEqual({(c.type_code, c.operator, c.parameters) for c in obj.reports[0].criteria},
                         {(1107, 2, "false~DM"), (1109, 2, "false~DMRES"), (1501, 7, "17~0"), (1704, 2, "1")})
        with self.assertRaises(b.PlanError):
            b.build(dict(p, titles={"missing": "No such key"}))

    def test_circular_missing_and_reassigned_ids(self):
        p = simple()
        p["reports"] = [{"key": "answer", "title": "Answer", "join": {"in all": "DM_REG"}}]
        wanted = b.build(p)
        observed = b.build(dict(p, question="Different wording"))
        observed.reports.reverse()
        self.assertTrue(b.check(wanted, observed)[1])
        parent = observed.reports[-1]
        for target in (parent.report_id, -1):
            parent.joins[0].joined_report_id = target
            self.assertFalse(b.check(wanted, observed)[1])

    def test_fields_that_read_the_same(self):
        p = {"question": "q", "folder": "f", "reports": [{"title": "A", "key": "a",
             "where": [{"ask": "cluster", "name": "DM", "which": "any"},
                       {"ask": "date", "after": {"months ago": 12}}]}]}
        wanted, observed = b.build(p), b.build(p)
        date = next(c for c in observed.reports[0].criteria if c.type_code == 1401)
        date.parameters = date.parameters.replace(";1;0;1;0;", ";1;0;22;3;")
        self.assertEqual(b.read_back(wanted), b.read_back(observed))
        self.assertFalse(b.check(wanted, observed)[1])

    def test_hub_is_always_manual_and_requires_local_review(self):
        p = dict(simple(), unit="hub")
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "source.json", Path(d) / "out"
            src.write_text(json.dumps(p), encoding="utf-8")
            self.assertEqual(self.cli("--bundle", src, dst), 0)
            self.assertFalse((dst / "report.rpt").exists())
            simulated = b.build(p)
            group = next(c for c in simulated.reports[0].criteria if c.type_code == b.GROUP)
            group.type_code, group.operator, group.parameters = 1723, 0, "1234"
            report = Path(d) / "synthetic.rpt"
            rptfile.save(simulated, report)
            self.assertEqual(3, self.cli("--check", src, report))

    def test_subset_explicit(self):
        p = simple()
        extra = b.build(dict(p, include=["AFIB_REG"], titles={})).reports[0]
        wanted, observed = b.build(p), b.build(p)
        observed.reports.append(extra)
        self.assertFalse(b.check(wanted, observed)[1])
        self.assertTrue(b.check(wanted, observed, subset=True)[1])

    def test_no_nonfinite_readings_or_wrong_types(self):
        for val in [float("inf"), float("nan"), True]:
            with self.assertRaises(b.PlanError):
                b.criterion({"ask": "reading", "which": "any", "cluster": "IFCCHBAM",
                             "is": "at least", "value": val})
        for key, value in [("include", "DM_REG"), ("reports", 0), ("assumptions", "text"),
                           ("sources", [None]), ("main", ["DM_REG", "DM_REG"])]:
            with self.assertRaises(b.PlanError):
                b.build(dict(simple(), **{key: value}))

    def test_new_membership_with_same_count(self):
        self.assertEqual(list(audit_refsets.changes({"A": {"01", "02"}}, {"A": {"02", "03"}})),
                         [("A", 2, 2, 1, 1)])


class COPD(unittest.TestCase):
    def test_register_on_four_boundary_dates(self):
        # Interpret only the operators in the actual serialised seven-node definition.
        obj = b.build(dict(simple(), include=["COPD_REG"], titles={}))
        obj = rptfile.loads(rptfile.dumps(obj))
        rows = b.build_order(obj)
        self.assertEqual(len(rows), 7)
        self.assertEqual(sum(j.date_operator == 8 for r in rows for j in r.joins), 2)
        self.assertEqual(sum(j.kind == 1 for r in rows for j in r.joins), 2)
        # -1 before the cut-off, 0 exactly 24 months ago, 1 just inside, 2 today.
        histories = [tuple(itertools.compress([-1, 0, 1, 2], mask))
                     for mask in itertools.product((False, True), repeat=4)]
        for diagnosis, admin, resolution in itertools.product(histories, repeat=3):
            last = max(resolution, default=-2)
            expected = any(x > last for x in diagnosis) or any(x > max(0, last) for x in admin)
            data = {"COPDDIAG": diagnosis, "COPDPROC": admin, "COPDRES": resolution}
            bits = {}
            for r in rows:
                values = (True,)
                for c in r.criteria:
                    if c.type_code in (1106, 1107):
                        values = data[c.parameters.split("~")[1]]
                        if c.type_code == 1107:
                            values = values[-1:]
                    elif c.type_code == 1401:
                        self.assertEqual((c.operator, c.parameters), (7, "R;5;-24;1;0;1;0;1;;-1;false;0"))
                        values = tuple(x for x in values if x > 0)
                    else:
                        self.assertEqual((c.type_code, c.parameters), (1704, "1"))
                if r.joins and r.joins[0].kind == 2:
                    self.assertEqual([j.kind for j in r.joins], [2, 2])
                    values = (True,) if any(bits[j.joined_report_id] for j in r.joins) else ()
                else:
                    for j in r.joins:
                        other = bits[j.joined_report_id]
                        if j.date_operator == 8:
                            values = tuple(x for x in values if any(x >= y for y in other))
                        elif bool(other) == (j.kind == 1):
                            values = ()
                bits[r.report_id] = values
            self.assertEqual(expected, bool(bits[rows[-1].report_id]), (diagnosis, admin, resolution))
