"""Regression tests for linked verification, input validation and manual instructions."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rptfile  # noqa: E402
import s1build as builder  # noqa: E402


def one(*criteria):
    return {"question": "Synthetic test only", "folder": "Offline tests",
            "reports": [{"key": "result", "title": "Result", "patients": "gms",
                         "where": list(criteria)}]}


def linked(age=65):
    plan = one()
    plan["reports"][0]["join"] = {"in all": "age"}
    plan["reports"].append({"key": "age", "title": "Age filter", "patients": "gms",
                            "where": [{"ask": "age", "from": age}]})
    return plan


def round_trip(obj):
    return rptfile.loads(rptfile.dumps(obj))


def cluster():
    return {"ask": "cluster", "name": "DM", "which": "latest"}


def check_ok(expected, observed):
    return builder.check(expected, round_trip(observed))[1]


class Controls(unittest.TestCase):
    def test_unmodified_round_trip_passes(self):
        expected = builder.build(linked())
        self.assertTrue(check_ok(expected, expected))

    def test_ordinary_age_mismatch_is_caught(self):
        self.assertFalse(check_ok(builder.build(linked()), builder.build(linked(66))))

    def test_two_smoking_definitions_are_joined_by_date(self):
        p = one()
        p["include"] = ["CURRENT_SMOKER"]
        p["reports"][0]["join"] = {"in all": "CURRENT_SMOKER"}
        obj = round_trip(builder.build(p))
        # Pin the two distinct date-linked roles without relying on report names.
        role = {c.parameters.split("~")[1]: r for r in obj.reports
                for c in r.criteria if c.type_code == 1107}
        self.assertEqual(set(role), {"LSMOK", "SMOK"})
        self.assertEqual([(j.joined_report_id, j.date_operator)
                          for j in role["LSMOK"].joins], [(role["SMOK"].report_id, 0)])


class VerifyExport(unittest.TestCase):
    def test_duplicate_title_does_not_mask_wrong_live_join(self):
        wanted = builder.build(linked(65))
        observed = builder.build(linked(66))
        # The parent still points at the 66+ child. Add an unlinked 65+ copy last.
        decoy = copy.deepcopy(next(r for r in wanted.reports if r.title == "Age filter"))
        self.assertNotIn(decoy.report_id, {r.report_id for r in observed.reports})
        observed.reports.append(decoy)
        self.assertFalse(check_ok(wanted, observed), "The joined age is 66. A decoy hides it.")

    def test_mixed_organisation_groups_fail(self):
        expected = builder.build(dict(linked(), unit="hub"))
        observed = copy.deepcopy(expected)
        for index, report in enumerate(observed.reports):
            g = next(c for c in report.criteria if c.type_code == builder.GROUP)
            # Same synthetic export representation as test_builder.HubUnits.
            g.type_code, g.operator, g.parameters = 1723, 0, str(100 + index)
        self.assertFalse(check_ok(expected, observed), "Each node has a different group.")

    def test_extra_report_prevents_unqualified_whole_file_success(self):
        # A separately requested subset comparison could legitimately allow extras.
        expected = builder.build(linked())
        other = one({"ask": "age", "under": 18})
        other["reports"][0]["title"] = "Unrequested list"
        observed = copy.deepcopy(expected)
        observed.reports.extend(builder.build(other).reports)
        self.assertFalse(check_ok(expected, observed), "Unexpected extra report.")

    def test_unrecognised_cluster_operator_is_not_a_match(self):
        expected = builder.build(one(cluster()))
        observed = copy.deepcopy(expected)
        next(c for c in observed.reports[0].criteria if c.type_code == 1107).operator = 999
        self.assertFalse(check_ok(expected, observed), "Read-back drops an unknown operator.")


class ValidatePlan(unittest.TestCase):
    def test_missing_catalogue_stops_unknown_cluster(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(builder, "CLUSTERS", Path(d) / "absent.tsv"):
                with self.assertRaises(builder.PlanError):
                    builder.build(one(dict(cluster(), name="MADEUP")))

    def test_whitespace_is_not_evidence(self):
        with self.assertRaises(builder.PlanError):
            builder.build(one(dict(cluster(), name="MADEUP", because="  ")))

    def test_invalid_rolling_interval(self):
        with self.assertRaises(builder.PlanError):
            builder.build(one(cluster(), {"ask": "date", "between": [
                {"months ago": 1}, {"months ago": 12}]}))

    def test_empty_status_has_no_meaning(self):
        with self.assertRaises(builder.PlanError):
            builder.build(one({"ask": "status", "is": []}))

    def test_empty_exclusion_is_not_silently_dropped(self):
        p = one()
        p["reports"][0]["join"] = {"not in": []}
        with self.assertRaises(builder.PlanError):
            builder.build(p)

    def test_duplicate_json_field_cannot_erase_a_condition(self):
        p = json.dumps(one({"ask": "age", "from": 65}))
        payload = p.replace('"where": [', '"where": [{"ask":"cluster","name":"DM",'
                            '"which":"latest"}], "where": [', 1)
        self.assertEqual(payload.count('"where"'), 2)
        with tempfile.TemporaryDirectory() as d:
            source, target = Path(d) / "test.json", Path(d) / "output.rpt"
            source.write_text(payload, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = builder.main([str(source), str(target)])
            self.assertNotEqual(code, 0, "Second where silently replaced the first.")
            self.assertFalse(target.exists())


class RenderByHand(unittest.TestCase):
    def test_two_of_two_becomes_both_or_is_refused_at_validation(self):
        p = linked()
        p["reports"].append({"key": "d", "title": "Diagnosis", "patients": "gms",
                             "where": [cluster()]})
        p["reports"][0]["join"] = {"in at least": ["age", "d"], "number": 2}
        try:
            obj = builder.build(p)
        except builder.PlanError:
            return
        try:
            steps = builder.by_hand(obj)
        except KeyError as exc:
            self.fail("Manual instructions crashed with KeyError " + str(exc))
        self.assertIn("both the joined reports", steps.lower())

    def test_mixed_code_exclusion_is_rendered_or_refused(self):
        # Non-clinical digit string for testing the renderer. Never import it.
        token = "000000"
        p = one(cluster(), {"ask": "no later codes", "system": "snomed",
                            "exactly": [token], "because": "Synthetic shape test only"})
        try:
            obj = builder.build(p)
        except builder.PlanError:
            return
        self.assertIn(token, builder.read_back(obj))
        self.assertIn(token, builder.by_hand(obj), "Manual instructions lost the exclusion.")
