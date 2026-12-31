"""The two header fields an import depends on: the source address and the marker at the start of every report.

Everything here is made up. Addresses come from the ranges kept for documentation (RFC 5737). None of this shows that SystmOne
accepts a file: only an import does.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rptfile  # noqa: E402
import s1build as b  # noqa: E402

MARKER = bytes.fromhex("00000000BE148515")
ADDRESS, OTHER, THIRD = "192.0.2.10", "198.51.100.123", "203.0.113.7"
DM = {"ask": "cluster", "name": "DM", "which": "any"}

SINGLE = {"question": "q", "folder": "f", "reports": [{"key": "a", "title": "A", "patients": "gms", "where": [{"ask": "age", "from": 65}]}]}
LINKED = {
    "question": "q", "folder": ["Tests", "Linked"], "reports": [
        {"key": "top", "title": "Top", "patients": "gms", "where": [{"ask": "age", "between": [50, 74]}, {"ask": "sex", "is": "female"}],
         "join": {"in all": "either", "not in": "tested"}},
        {"key": "either", "title": "Either", "join": {"in any": ["dm", "dated"]}},
        {"key": "dm", "title": "Diabetes", "patients": "gms", "where": [{**DM, "which": "latest"}, {"ask": "no later cluster", "name": "DMRES"}]},
        {"key": "dated", "title": "Smoker after bp", "where": [{"ask": "cluster", "name": "LSMOK", "which": "any"}], "join": {"dated": {"around": "bp", "days before": 93, "days after": 186}}},
        {"key": "bp", "title": "BP", "where": [{"ask": "blood pressure", "which": "latest", "is": "over", "value": [140, 90]}, {"ask": "date", "after": {"months ago": 12}}]},
        {"key": "tested", "title": "Tested", "patients": ["gms", "temporary"],
         "where": [{"ask": "reading", "cluster": "IFCCHBAM", "which": "any", "is": "at least", "value": 48}, {"ask": "date", "financial year": "this"}]}]}
LONG = {"question": "q", "folder": "f", "main": ["k0"], "reports": [
    {"key": "k0", "title": "Everything", "join": {"in all": [f"k{n}" for n in range(1, 41)]}},
    *({"key": f"k{n}", "title": f"Part {n} " + "x" * 100, "where": [DM]} for n in range(1, 41))]}


def blocks(raw):
    """The size of each block, read without rptfile, from the layout in references/rpt-format.md."""
    assert raw[:4] == bytes.fromhex("ACED0005")
    at, sizes, contents = 4, [], b""
    while at < len(raw):
        head, size = (2, raw[at + 1]) if raw[at] == 0x77 else (5, struct.unpack(">i", raw[at + 1:at + 5])[0])
        assert raw[at] in (0x77, 0x7A) and (raw[at] == 0x77) == (size <= 255)
        sizes.append(size)
        contents += raw[at + head:at + head + size]
        at += head + size
    assert at == len(raw)
    return sizes, contents


@contextlib.contextmanager
def settings(variable=None, local=None):
    """Only these settings, whatever the person running the tests has on their own computer."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "systmone.local.json"
        if local is not None:
            path.write_text(local if isinstance(local, str) else json.dumps(local), encoding="utf-8")
        with mock.patch.dict(os.environ), mock.patch.object(b, "LOCAL_SETTINGS", path):
            os.environ.pop(b.SOURCE_VARIABLE, None)
            if variable is not None:
                os.environ[b.SOURCE_VARIABLE] = variable
            yield


def every_plan():
    yield from ((p.name, b._json(p)) for p in sorted((ROOT / "examples").glob("*.json")))
    yield from ((name, {"question": "q", "folder": "f", "include": [name], "reports": []}) for name in b.library()["registers"])
    yield from (("single", SINGLE), ("linked", LINKED), ("long", LONG))


class Marker(unittest.TestCase):
    def test_every_report_has_it(self):
        self.assertEqual(b.REPORT_FORMAT_MARKER, 3189015829)
        for name, plan in every_plan():
            with self.subTest(name):
                file = rptfile.loads(rptfile.dumps(b.build(plan, ADDRESS)))
                self.assertEqual({r.unknown_a for r in file.reports}, {b.REPORT_FORMAT_MARKER})

    def test_it_is_the_first_eight_bytes_of_each_report(self):
        self.assertEqual(struct.pack(">q", b.REPORT_FORMAT_MARKER), MARKER)
        for plan in (SINGLE, LINKED, LONG):
            file = b.build(plan, ADDRESS)
            _, contents = blocks(rptfile.dumps(file))
            at = 2 + len(ADDRESS) + 4
            for report in file.reports:
                self.assertEqual(contents[at:at + 16], MARKER + struct.pack(">q", report.report_id))
                at += len(rptfile._pack_report(report))
            self.assertEqual(at, len(contents))

    def test_no_other_origin_field_is_filled_in(self):
        for r in b.build(LINKED, ADDRESS).reports:
            self.assertEqual((r.unknown_b, r.organisation_group_id, r.unknown_c, r.saved_by_id, r.unknown_flag), (-1, -1, -1, -1, False))


class SourceAddress(unittest.TestCase):
    def test_it_survives_with_one_report_many_and_linked(self):
        for plan, count in ((SINGLE, 1), (LINKED, 6), (LONG, 41)):
            for address in (ADDRESS, OTHER, THIRD, b.OFFLINE_SOURCE):
                with self.subTest(count=count, address=address):
                    raw = rptfile.dumps(b.build(plan, address))
                    file = rptfile.loads(raw)
                    self.assertEqual((file.source_address, len(file.reports)), (address, count))
                    self.assertEqual(rptfile.dumps(file), raw)

    def test_it_changes_nothing_after_the_heading(self):
        for plan in (SINGLE, LINKED, LONG):
            after = {blocks(rptfile.dumps(b.build(plan, a)))[1][2 + len(a):] for a in (ADDRESS, OTHER, THIRD, b.OFFLINE_SOURCE)}
            self.assertEqual(len(after), 1)

    def test_links_point_at_the_same_reports(self):
        for address in (ADDRESS, OTHER):
            file = rptfile.loads(rptfile.dumps(b.build(LINKED, address)))
            title = {r.report_id: r.title for r in file.reports}
            self.assertEqual({r.title: [(title[j.joined_report_id], j.kind) for j in r.joins] for r in file.reports}, {
                "Top": [("Either", 0), ("Tested", 1)], "Either": [("Diabetes", 2), ("Smoker after bp", 2)],
                "Diabetes": [], "Smoker after bp": [("BP", 0)], "BP": [], "Tested": []})
            self.assertTrue(b.check(b.build(LINKED), file)[1])


class Blocks(unittest.TestCase):
    def expected(self, file):
        """A report ends its block, the heading goes in with the first, and nothing is longer than 1024 bytes."""
        sizes = []
        for n, report in enumerate(file.reports):
            left = len(rptfile._pack_report(report)) + (0 if n else 2 + len(file.source_address) + 4)
            while left > 0:
                sizes.append(min(left, 1024))
                left -= 1024
        return sizes

    def test_each_address_length_and_each_edge(self):
        alone = len(rptfile._pack_report(b.build(SINGLE).reports[0])) + 6
        edges = [n - alone for n in (254, 255, 256, 257, 1023, 1024, 1025, 2047, 2048, 2049)]
        self.assertGreater(min(edges), 15)
        for length in [*range(7, 16), *edges]:                      # 7 to 15 characters is every IPv4 address
            with self.subTest(length=length):
                raw = rptfile.dumps(b.build(SINGLE, "x" * length))
                sizes, contents = blocks(raw)
                self.assertEqual(sizes, [1024] * (len(contents) // 1024) + ([len(contents) % 1024] if len(contents) % 1024 else []))
                self.assertEqual(len(contents), alone + length)
                self.assertEqual(raw[4], 0x77 if sizes[0] <= 255 else 0x7A)
                self.assertEqual(rptfile.dumps(rptfile.loads(raw)), raw)

    def test_a_file_of_many_blocks(self):
        for address in (ADDRESS, OTHER, THIRD):
            file = b.build(LONG, address)
            sizes, _ = blocks(rptfile.dumps(file))
            self.assertEqual(sizes, self.expected(file))
            self.assertGreater(sizes.count(1024), 2)                 # the first report alone is over 3,000 bytes
            self.assertGreater(len(sizes), len(file.reports))


class SameDefinitions(unittest.TestCase):
    # SHA-256 of what version 1.3.2 wrote for these plans, with the saved times set to 0. Worked out by running that version.
    # They change only if the ids, conditions, joins or layout do, so a new value needs a reason that isn't the header.
    BEFORE = {"single": "ea1a1acc5ed8f0c48077f1328f924d5d32d8c14c52e569b6edc322ff8b1d0143",
              "linked": "b053d79b55175607191627d2e0efbbc67555f69c1f4ed0e712bd431dd6d16ac3",
              "long": "167f95ccff27e330de711c1e68273acb0e395b11c360c63cc17c1ab86369404c"}

    @staticmethod
    def digest(file):
        for r in file.reports:
            for item in (r, *r.criteria, *r.joins):
                item.saved_at = 0
        return hashlib.sha256(rptfile.dumps(file)).hexdigest()

    def test_putting_the_old_header_back_gives_the_old_file(self):
        for name, plan in (("single", SINGLE), ("linked", LINKED), ("long", LONG)):
            with self.subTest(name):
                file = b.build(plan, ADDRESS)
                file.source_address = "127.0.0.1"
                for r in file.reports:
                    r.unknown_a = -1
                self.assertEqual(self.digest(file), self.BEFORE[name])

    def test_an_older_file_still_matches_its_plan_and_reads_the_same(self):
        for name, plan in every_plan():
            with self.subTest(name):
                new, old = b.build(plan, ADDRESS), b.build(plan)
                for r in old.reports:
                    r.unknown_a = -1
                self.assertTrue(b.check(new, old)[1] or b.gaps(new))
                self.assertEqual((b.read_back(new), b.by_hand(new)), (b.read_back(old), b.by_hand(old)))


class NativeFiles(unittest.TestCase):
    """Shaped like a SystmOne export, with settings the builder never writes. No real export is in this repository."""

    def test_reading_and_writing_back_keeps_every_byte(self):
        for marker in (b.REPORT_FORMAT_MARKER, 7, -1):               # the reader must never "correct" the one it finds
            reports = []
            for n in range(1, 4):
                own = (1000 + n, 5000 + n)
                reports.append(rptfile.Report(
                    unknown_a=marker, report_id=own[0], title=f"Caf\u00e9 \U0001F600 \x00 {n}" + "y" * 400 * n, category="Demo;Ages", unknown_b=61, organisation_group_id=55,
                    end_date=rptfile.END_OF_TIME, unknown_c=-1, version_id=own[1], saved_at=1767346200000, saved_by_id=42, unknown_flag=n == 2,
                    criteria=[rptfile.Criterion(9000 + n, *own, 302, 2, "7~made up~" + "1;" * 300, 1767346200000), rptfile.Criterion(9100 + n, *own, 1723, 0, "55", 1767346200000)],
                    joins=[rptfile.Join(8000 + n, *own, 1000 + n % 3 + 1, kind, 1767346200000, kind == 17, minimum_matches=2, offset_1_unit=3) for kind in (10, 15, 17)]))
            raw = rptfile.dumps(rptfile.RptFile(OTHER, reports))
            self.assertGreater(len(blocks(raw)[0]), 3)
            again = rptfile.loads(raw)
            self.assertEqual(rptfile.dumps(again), raw)
            self.assertEqual({r.unknown_a for r in again.reports}, {marker})

    def test_report_files_in_the_repository_are_made_up_and_keep_every_byte(self):
        found = sorted((ROOT / "evals").rglob("*.rpt"))
        self.assertTrue(found)
        for path in found:
            raw = path.read_bytes()
            file = rptfile.loads(raw)
            self.assertEqual(rptfile.dumps(file), raw)
            self.assertEqual(file.source_address, b.OFFLINE_SOURCE)
            self.assertEqual({(r.organisation_group_id, r.saved_by_id) for r in file.reports}, {(-1, -1)})


class Choosing(unittest.TestCase):
    def setUp(self):                                                 # the example addresses used here each give a warning
        quiet = contextlib.redirect_stderr(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_which_setting_wins(self):
        with settings(OTHER, {"source_address": THIRD}):
            self.assertEqual(b.choose_source(ADDRESS), (ADDRESS, "--source-address"))
            self.assertEqual(b.choose_source(), (OTHER, "SYSTMONE_SOURCE_ADDRESS"))
            self.assertEqual(b.choose_source(offline=True), b.OFFLINE)
        for blank in (None, "", "  "):
            with settings(blank, {"source_address": f" {THIRD} "}):
                self.assertEqual(b.choose_source(), (THIRD, "systmone.local.json"))
        with settings():
            self.assertEqual(b.choose_source(), ("127.0.0.1", ""))

    def test_a_wrong_setting_stops_and_never_falls_back_to_offline(self):
        for wrong in ("server", "192.0.2", "192.0.2.256", "192.0.2.10:80", "127.0.0.1", "0.0.0.0", "224.0.0.1", "255.255.255.255", "::1", "plan.json"):
            for how in (dict(variable=wrong), dict(local={"source_address": wrong})):
                with self.subTest(how), settings(**how), self.assertRaises(b.PlanError) as caught:
                    b.choose_source()
                self.assertNotIn(wrong, str(caught.exception).replace("--offline", ""))
            with settings(), self.assertRaises(b.PlanError):
                b.choose_source(wrong)
        for wrong in ("not json", {"address": ADDRESS}, {"source_address": ADDRESS, "extra": 1}, {"source_address": None}, {"source_address": 3221225994}, [ADDRESS]):
            with self.subTest(wrong), settings(local=wrong), self.assertRaisesRegex(b.PlanError, "systmone.local.json"):
                b.choose_source()
        with settings(), self.assertRaises(b.PlanError):
            b.choose_source(ADDRESS, offline=True)

    def test_an_example_address_is_pointed_out(self):
        for address, warned in ((ADDRESS, True), (OTHER, True), (THIRD, True), (".".join(["10"] * 4), False)):
            with self.subTest(address), settings(), contextlib.redirect_stderr(io.StringIO()) as said:
                self.assertEqual(b.choose_source(address).address, address)
                self.assertEqual("kept for examples" in said.getvalue(), warned)

    def test_the_local_file_is_kept_out_of_git(self):
        self.assertIn("systmone.local.json", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
        self.assertEqual(b.LOCAL_SETTINGS, ROOT / "systmone.local.json")


class CommandLine(unittest.TestCase):
    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.folder = Path(made.name)
        self.plan = self.folder / "plan.json"
        self.plan.write_text(json.dumps(LINKED), encoding="utf-8")

    def run_it(self, *args, code=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(b.main(list(map(str, args))), code, err.getvalue())
        return out.getvalue() + err.getvalue()

    def test_a_file_and_a_bundle_get_the_same_address_and_bytes(self):
        ways = ((dict(), ["--source-address", ADDRESS], ADDRESS), (dict(), ["--source-address=" + ADDRESS], ADDRESS), (dict(variable=OTHER), [], OTHER),
                (dict(local={"source_address": THIRD}), [], THIRD), (dict(variable=OTHER), ["--offline"], "127.0.0.1"), (dict(), [], "127.0.0.1"))
        for n, (how, options, address) in enumerate(ways):
            with self.subTest(how=how, options=options), settings(**how):
                alone, bundle = self.folder / f"{n}.rpt", self.folder / f"bundle{n}"
                said = self.run_it(self.plan, alone, *options) + self.run_it(*options, "--bundle", self.plan, bundle)
                self.assertEqual(alone.read_bytes(), (bundle / "report.rpt").read_bytes())
                self.assertEqual(rptfile.load(alone).source_address, address)
                self.run_it("--check", bundle / "plan.json", alone)
                manifest = b._json(bundle / "manifest.json")
                made = manifest["report_file"]
                offline = address == "127.0.0.1"
                self.assertEqual((made["mode"], "OFFLINE" in said), ("offline", True) if offline else ("configured", False))
                self.assertIn("not exported by SystmOne", made["origin"])
                self.assertIs(manifest["native_export"], False)
                self.assertIn("doesn't show it finds the right patients", (bundle / "steps.txt").read_text(encoding="utf-8-sig"))
                self.assertEqual(manifest["made_by"], {"tool": "systmone-report-builder", "version": b.VERSION})
                self.assertIn("0xBE148515", made["format_marker"])
                self.assertIn("expect a refusal" if offline else "may be refused", manifest["import"])
                self.assertEqual((manifest["run"], manifest["clinical_review"]), (False, "not done"))
                if not offline:                                      # only the .rpt holds the address
                    for path in bundle.iterdir():
                        self.assertEqual(address.encode() in path.read_bytes(), path.name == "report.rpt", path.name)
                    self.assertNotIn(address, said)

    def test_a_wrong_setting_writes_nothing(self):
        with settings("server"):
            for args in ([self.plan, self.folder / "a.rpt"], ["--bundle", self.plan, self.folder / "a"]):
                self.assertIn("SYSTMONE_SOURCE_ADDRESS", self.run_it(*args, code=1))
            self.assertEqual([p.name for p in self.folder.iterdir()], ["plan.json"])
            for args in (["--by-hand", self.plan], [self.plan], ["--registers"]):      # these make no file, so they don't need one
                self.run_it(*args)

    def test_options_that_make_no_sense_are_refused(self):
        with settings():
            for args in (["--offline", "--by-hand", self.plan], ["--source-address", ADDRESS, self.plan], ["--offline", "--registers"],
                         ["--source-address", ADDRESS, "--offline", self.plan, self.folder / "a.rpt"], [self.plan, self.folder / "a.rpt", "--source-address"],
                         ["--source-address", ADDRESS, "--source-address", OTHER, self.plan, self.folder / "a.rpt"]):
                with self.subTest(args):
                    self.run_it(*args, code=1)
            self.assertFalse((self.folder / "a.rpt").exists())

    def test_a_plan_cannot_hold_the_address(self):
        with self.assertRaisesRegex(b.PlanError, "nobody reads"):
            b.build({**SINGLE, "source_address": ADDRESS})

    def test_steps_by_hand_do_not_depend_on_the_address(self):
        with settings():
            before = self.run_it("--by-hand", self.plan)
        with settings(OTHER):
            self.assertEqual(self.run_it("--by-hand", self.plan), before)
        self.assertNotIn("Import: generated", before)
        self.assertIn("Report 6 of 6", before)

    def test_a_hub_still_gets_steps_and_no_file(self):
        self.plan.write_text(json.dumps({**LINKED, "unit": "hub"}), encoding="utf-8")
        with settings(OTHER):
            said = self.run_it("--bundle", self.plan, self.folder / "hub")
            self.run_it(self.plan, self.folder / "hub.rpt", code=1)
        self.assertIn("No .rpt was made", said)
        self.assertEqual(sorted(p.name for p in (self.folder / "hub").iterdir()), ["criteria.txt", "manifest.json", "plan.json", "steps.txt"])
        self.assertNotIn("accepts the file", (self.folder / "hub" / "steps.txt").read_text(encoding="utf-8-sig"))
        manifest = b._json(self.folder / "hub" / "manifest.json")
        self.assertEqual((manifest["report_file"], manifest["import"]), (None, "no file"))


class Release(unittest.TestCase):
    def test_the_changelog_starts_with_this_version(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(text.split("\n## ")[1].split()[0], b.VERSION)


if __name__ == "__main__":
    unittest.main()
