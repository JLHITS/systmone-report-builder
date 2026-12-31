"""Synthetic catalogue fixtures only. No network connection or live exports."""
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import s1build
import s1codelist as oc


def catalogue(**fields):
    version = {"hash": "deadbeef", "tag": "2020-01-01", "full_slug": "example/synthetic/2020-01-01",
               "status": "published", "downloadable": True, "updated_date": "2020-01-01", **fields}
    return {"coding_system_id": "ctv3", "name": "Synthetic list", "full_slug": "example/synthetic",
            "versions": [version]}


def entries(*items):
    return oc.catalogue(json.dumps({"codelists": items}))


def plan(unit="practice"):
    return {"question": "Synthetic test only", "unit": unit, "folder": "Tests",
            "reports": [{"key": "test", "patients": "gms", "title": "TEST 01 - Synthetic list", "where": [
                {"ask": "to agree", "what": "OpenCodelists deadbeef"}]}]}


CSV = '\ufeffCTV3ID,CTV3PreferredTermDesc,Source\r\nAq0..,"Example, one",1\r\nAQ0..,Two,1\r\nAq0..,"Example, one",2'
ENTRY = entries(catalogue())[0]


class ListTest(unittest.TestCase):
    def test_published_versions_and_exact_host_only(self):
        data = entries(catalogue(), catalogue(status="draft"), catalogue(status="under review"),
                       catalogue(downloadable=False), catalogue(hash="../x!"),
                       {**catalogue(), "coding_system_id": "snomedct"},
                       {**catalogue(), "full_slug": "../test"}, catalogue(full_slug="other/mislabelled/2020-01-01"))
        self.assertEqual(data, [ENTRY])
        self.assertEqual(oc.find(data, "SYNTHETIC example"), data)
        self.assertEqual(oc.find(data, "nonexistent"), [])
        self.assertTrue(ENTRY["url"].endswith("/example/synthetic/deadbeef/"))
        for key in (ENTRY["url"], ENTRY["tagged"], "deadbeef"):
            self.assertEqual(oc.resolve(data, key), ENTRY)
        for key in ("https://example.com/" + ENTRY["url"], ENTRY["url"] + "?x", "current", "2020-01-01"):
            with self.assertRaises(ValueError):
                oc.resolve(data, key)
        with self.assertRaises(ValueError):
            entries(catalogue(), catalogue())

    def test_user_lists(self):
        data = entries({**catalogue(tag=None, full_slug="user/example/synthetic/deadbeef"),
                        "full_slug": "user/example/synthetic"})
        self.assertEqual(data[0]["owner"], "user/example")

    def test_strict_csv(self):
        self.assertEqual(oc.review(ENTRY, CSV)["rows"], [("Aq0..", "Example, one"), ("AQ0..", "Two")])
        self.assertEqual(oc.review(ENTRY, "code,term\n00Q..,One")["count"], 1)
        for invalid in ("", "code,term\n", "code,id,term\n00Q..,00Q..,One", "conceptid,term\n1234567,One",
                        "code,term\n.....,Root", "code,term\n00Q,Short", "code,term\n00Q..,",
                        "code,term\n00Q..,One\n00Q..,Conflict", "code,term\n00Q..,One\n00q..",
                        'code,term\n00Q..,"Quotation', "code,term\n00Q..,bad\x00data", "code,term\n00Q..,One\n\n"):
            with self.subTest(invalid=invalid), self.assertRaises((csv.Error, ValueError)):
                oc.review(ENTRY, invalid)
        with patch.object(oc, "MAX_CODES", 1), self.assertRaises(ValueError):
            oc.review(ENTRY, CSV)

    def test_only_reviewed_members(self):
        data = oc.review(ENTRY, CSV)
        for only in ([], ["XXXXX"], ["Aq0..", "Aq0.."]):
            with self.assertRaises(ValueError):
                oc.selection(data, data["sha256"], only)
        with self.assertRaises(ValueError):
            oc.selection(oc.review(ENTRY, CSV + "\n"), data["sha256"])
        selected = oc.selection(data, data["sha256"], ["Aq0.."])
        self.assertIn("1 of 2", selected["source"])
        self.assertNotIn("Two", selected["because"])
        for unit in ("practice", "hub"):
            updated = oc.apply(plan(unit), "deadbeef", selected, "latest")
            item = updated["reports"][0]["where"][0]
            self.assertEqual(item["exactly"], ["Aq0.."])
            self.assertEqual(item["system"], "ctv3")
            self.assertNotIn("with children", item)
            self.assertIn(data["sha256"], updated["sources"][0])
            self.assertIn("Example, one", item["because"])
        with self.assertRaises(ValueError):
            oc.apply(plan(), "feedbeef", selected, "any")

    def test_cli_review_and_apply_without_sending_plan_or_query(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(oc, "_get") as get, redirect_stdout(io.StringIO()):
            meta = json.dumps({"codelists": [catalogue()]})
            get.side_effect = [meta, meta, CSV, meta, CSV, meta, CSV]
            oc.main(["search", "synthetic query stays local"])
            oc.main(["review", "deadbeef"])
            source, dest = Path(tmp) / "input.json", Path(tmp) / "resolved.json"
            source.write_text(json.dumps(plan()), encoding="utf-8")
            command = ["apply", "deadbeef", "--which", "any", "--sha256", oc.review(ENTRY, CSV)["sha256"],
                       str(source), str(dest)]
            oc.main(command)
            self.assertEqual(s1build._json(source), plan())
            self.assertEqual(s1build._json(dest)["reports"][0]["where"][0]["exactly"], ["Aq0..", "AQ0.."])
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                oc.main(command)
            self.assertEqual({c.args[0] for c in get.call_args_list}, {oc.CATALOGUE, ENTRY["url"] + "download.csv"})
