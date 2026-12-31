"""Run from the top folder:  python -m unittest discover tests        Everything here is made up."""
import contextlib
import copy
import io
import json
import re
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rptfile  # noqa: E402
import s1build  # noqa: E402

GOOD = {
    "question": "Women aged 50 to 74 with diabetes and no HbA1c this year",
    "folder": ["Report builder", "Test"],
    "include": ["DM_REG"],
    "reports": [
        {"key": "answer", "title": "Answer", "patients": "gms", "where": [{"ask": "age", "between": [50, 74]}, {"ask": "sex", "is": "female"}],
         "join": {"in all": ["DM_REG"], "not in": ["tested"]}},
        {"key": "tested", "title": "Tested", "patients": "gms",
         "where": [{"ask": "reading", "cluster": "IFCCHBAM", "which": "any", "is": "any"}, {"ask": "date", "financial year": "this"}]},
    ],
}


def plan(**changes):
    p = copy.deepcopy(GOOD)
    p.update(changes)
    return p


def one(where, **more):
    """A plan with a single report that asks this."""
    return {"question": "q", "folder": "f", "reports": [{"key": "a", "title": "A", "where": where, **more}]}


def only(where):
    return s1build.build(one(where)).reports[0].criteria


CODE = {"ask": "cluster", "name": "DM", "which": "any"}


class Files(unittest.TestCase):
    def same(self, file):
        raw = rptfile.dumps(file)
        self.assertEqual(rptfile.dumps(rptfile.loads(raw)), raw)
        return raw

    def test_examples_build_and_read_back_the_same(self):
        found = sorted((ROOT / "examples").glob("*.json"))
        self.assertTrue(found)
        for path in found:
            with self.subTest(path.name):
                file = s1build.build(json.loads(path.read_text(encoding="utf-8")))
                self.same(file)
                self.assertNotIn("NOT READ", s1build.read_back(file))

    def test_every_register_builds(self):
        for name in s1build.library()["registers"]:
            with self.subTest(name):
                file = s1build.build({"question": "q", "folder": "f", "include": [name],
                                      "reports": [{"key": "a", "title": "A", "patients": "gms", "where": [{"ask": "age", "from": 18}], "join": {"in all": [name]}}]})
                self.same(file)
                self.assertNotIn("NOT READ", s1build.read_back(file))
                for r in file.reports:
                    self.assertIn("1704", {str(c.type_code) for c in r.criteria}, f"{r.title} has no registration type")

    def test_blocks_are_never_over_1024_bytes(self):
        reports = [{"key": f"k{n}", "title": f"Report {n} " + "x" * 100, "where": [CODE]} for n in range(60)]
        reports[0]["join"] = {"in all": [f"k{n}" for n in range(1, 40)]}
        raw = self.same(s1build.build({"question": "q", "folder": "f", "reports": reports, "main": ["k0"] + [f"k{n}" for n in range(40, 60)]}))
        self.assertIn(b"\x7a\x00\x00\x04\x00", raw)

    def test_damaged_files_are_refused(self):
        raw = rptfile.dumps(s1build.build(GOOD))
        for cut in range(0, len(raw), 37):
            with self.assertRaises(rptfile.RptError):
                rptfile.loads(raw[:cut])
        with self.assertRaises(rptfile.RptError):
            rptfile.loads(raw + b"\x77\x01\x00")

    def test_the_same_plan_makes_the_same_ids(self):
        ids = lambda: [r.report_id for r in s1build.build(GOOD).reports]
        self.assertEqual(ids(), ids())
        self.assertEqual(len(set(ids())), len(ids()))

    def test_nothing_about_the_maker_is_written(self):
        file = s1build.build(GOOD)
        self.assertEqual(file.source_address, "127.0.0.1")
        for r in file.reports:
            self.assertEqual((r.unknown_a, r.organisation_group_id, r.saved_by_id), (s1build.REPORT_FORMAT_MARKER, -1, -1))

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            source, target = Path(folder) / "p.json", Path(folder) / "o.rpt"
            gap = {**GOOD, "include": [], "reports": [{"key": "a", "title": "A", "where": [{"ask": "to agree", "what": "codes for housebound"}]}]}
            source.write_text(json.dumps(gap), encoding="utf-8")
            self.assertEqual(s1build.main(["--by-hand", str(source)]), 0)
            self.assertEqual(s1build.main([str(source), str(target)]), 1)
            self.assertFalse(target.exists())
            self.assertEqual(s1build.main(["--by-hand", str(source), str(target.with_suffix(".txt"))]), 0)
            self.assertIn("STILL TO AGREE", target.with_suffix(".txt").read_text(encoding="utf-8-sig"))
            source.write_text(json.dumps(GOOD), encoding="utf-8-sig")
            self.assertEqual(s1build.main(["--by-hand", str(source)]), 0)
            source.write_text(json.dumps(GOOD), encoding="utf-8")
            self.assertEqual(s1build.main([str(source), str(target)]), 0)
            self.assertEqual(s1build.main(["--read", str(target)]), 0)
            source.write_text(json.dumps(plan(folder="")), encoding="utf-8")
            target.unlink()
            self.assertEqual(s1build.main([str(source), str(target)]), 1)
            self.assertFalse(target.exists())


def made(join, where=None):
    """The joins of a report with an item of its own and two others to join to."""
    parts = [{"key": "a", "title": "A", "where": where or [CODE], "join": join},
             {"key": "b", "title": "B", "where": [CODE]}]
    if '"c"' in json.dumps(join):
        parts.append({"key": "c", "title": "C", "where": [CODE]})
    return s1build.build({"question": "q", "folder": "f", "reports": parts}).reports[0].joins


class Meaning(unittest.TestCase):
    """The numbers SystmOne uses. Each was matched to its own wording: don't change one without looking."""

    def check(self, where, *expected):
        self.assertEqual([(c.type_code, c.operator, c.parameters) for c in only(where)], list(expected))

    def test_settings(self):
        self.check([CODE], (1106, 2, "false~DM"))
        self.check([{**CODE, "which": "latest"}, {"ask": "no later cluster", "name": "DMRES"}], (1107, 2, "false~DM"), (1109, 2, "false~DMRES"))
        self.check([{"ask": "age", "from": 65}], (1501, 7, "65~0"))
        self.check([{"ask": "age", "between": [50, 74]}], (1501, 4, "50~74~0~0"))
        self.check([CODE, {"ask": "date", "after": "1970-01-02"}], (1106, 2, "false~DM"), (1401, 7, "N;86400000"))
        self.check([CODE, {"ask": "date", "before": {"months ago": 12}}], (1106, 2, "false~DM"), (1401, 6, "R;5;-12;1;0;1;0;1;;-1;false;0"))
        self.check([{"ask": "blood pressure", "which": "latest", "is": "over", "value": [140, 90]}], (1302, 7, "true~140~90"))
        self.check([{"ask": "measurement", "of": "bmi", "which": "latest", "is": "at least", "value": 30}], (1003, 9, "false~3~30.0"))
        self.check([{"ask": "sex", "is": ["male", "female"]}], (1502, 0, "F~M"))
        self.assertEqual(s1build.patients("any").parameters, "127")
        self.check([{**CODE, "new episodes": True}], (1106, 2, "true~DM"))

    def test_joins(self):
        self.assertEqual([j.kind for j in made({"in all": ["b"], "not in": ["c"]})], [0, 1])
        self.assertEqual([(j.kind, j.minimum_matches) for j in made({"in at least": ["b", "c"], "number": 2})], [(0, s1build.NONE), (0, s1build.NONE)])
        window = made({"dated": {"around": "b", "days before": 93, "days after": 186}})[0]
        self.assertEqual((window.date_operator, window.offset_1, window.offset_2, window.offset_1_unit, window.offset_2_unit), (4, -186, 93, 2, 2))
        self.assertEqual((made({"dated": {"after": "b"}})[0].date_operator, made({"dated": {"before": "b"}})[0].date_operator), (6, 7))
        late = made({"dated": {"on or before": "b", "days": 186}})[0]
        self.assertEqual((late.date_operator, late.offset_1, late.offset_1_unit), (9, -186, 2))

    def test_two_date_comparisons_point_the_other_way(self):
        """Matched to SystmOne's words for one of its own reports: on or after Report 1 + 7 days, on or before Report 2 + 93 days."""
        first, second = made({"dated": [{"on or after": "b"}, {"on or before": "c", "days": 93}]})
        self.assertEqual((first.date_operator, first.offset_1), (9, 0))
        self.assertEqual((second.date_operator, second.offset_1, second.offset_1_unit), (8, 93, 2))
        same = made({"dated": [{"same day as": "b"}, {"same day as": "c"}]})
        self.assertEqual([(j.kind, j.date_operator) for j in same], [(0, 0), (0, 0)])

    def test_two_reports_compared_with_each_other(self):
        """Matched to SystmOne's words: date of Report 1 after date of Report 2."""
        one, two = made({"compare": {"first": "b", "is": "after", "second": "c"}})
        self.assertEqual((one.date_operator, one.offset_1, one.offset_2, two.date_operator), (7, 0, 6, s1build.NONE))

    def test_dates_and_episodes_are_read_in_full(self):
        say = lambda kind, how, what: s1build.say(s1build.ask(kind, how, what))
        self.assertEqual(say(1401, 6, "R;5;-12;1;0;1;0;1;;1;true;1"), "dated before the reference date minus 12 months, plus 1 day, that day not counted")
        self.assertEqual(say(1401, 6, "R;5;0;1;0;18;4;1;;0;false;0"), "dated before the baseline date, that day not counted")
        self.assertIn("only new episodes", say(1107, 2, "true~CAN"))
        self.assertIn("NOT READ", say(1401, 6, "R;1;-5;1;0;1;0;1;;-1;true;1"))


class Refusals(unittest.TestCase):
    def refused(self, bad, words):
        with self.assertRaises(s1build.PlanError) as caught:
            s1build.build(bad)
        self.assertIn(words, str(caught.exception))

    def test_wrong_plans(self):
        self.refused(one([CODE, {"ask": "codes", "system": "snomed", "which": "any", "exactly": ["13645005"], "because": "x"}]), "two clinical things")
        self.refused(one([{"ask": "date", "after": "2026-01-01"}]), "without the code or reading")
        self.refused(one([{"ask": "cluster", "name": "DM_COD", "which": "any"}]), "leave off the _COD")
        self.refused(one([{"ask": "cluster", "name": "MADEUP", "which": "any"}]), "not in clusters.tsv")
        self.refused(one([{"ask": "codes", "system": "snomed", "which": "any", "exactly": ["13645005"]}]), "because")
        self.refused(one([{"ask": "codes", "system": "snomed", "which": "any", "exactly": [13645005], "because": "x"}]), "not a SNOMED code")
        self.refused(one([{"ask": "age", "over": 65}]), "does not take over")
        self.refused(one([{"ask": "age", "from": "65"}]), "whole number")
        self.refused(one([CODE, {"ask": "date", "after": "01/04/2026"}]), "not a date")
        self.refused(one([CODE, {"ask": "date", "between": ["2026-04-01", "2025-04-01"]}]), "wrong way round")
        self.refused(one([]), "asks for nothing")
        self.refused(one([{"ask": "star sign", "is": "leo"}]), "Nothing called")
        self.refused(one([CODE], colour="red"), "nobody reads")
        self.refused(plan(folder=["a", "b", "c"]), "sub-category")
        self.refused(plan(include=["NOT_REG"]), "no ready-made register")
        self.refused(plan(main=["nobody"]), "not in the plan")

    def test_wrong_joins(self):
        def joined(join, where=(CODE,)):
            return {"question": "q", "folder": "f", "reports": [{"key": "a", "title": "A", "where": list(where), "join": join}, {"key": "b", "title": "B", "where": [CODE]}]}
        self.refused(joined({"in all": ["zz"]}), "not in the plan")
        self.refused(joined({"in all": ["a"]}), "itself")
        self.refused(joined({"in any": ["b"]}), "two or more")
        self.refused(joined({"in any": ["b", "b"], "in all": ["b"]}), "mixes kinds")
        self.refused(joined({"in all": ["b"], "not in": ["b"]}), "same report twice")
        self.refused(joined({"dated": {"after": "b"}}, [{"ask": "age", "from": 18}]), "no dated thing")
        self.refused(joined({"dated": {"after": "b", "days": 7}}), "days goes with")
        self.refused({"question": "q", "folder": "f", "main": ["a"], "reports": [
            {"key": "a", "title": "A", "where": [CODE], "join": {"in all": "b"}}, {"key": "b", "title": "B", "where": [CODE], "join": {"in all": "a"}}]}, "joining to itself")
        self.refused(plan(reports=GOOD["reports"] + [{"key": "spare", "title": "Spare", "where": [CODE]}]), "not joined to anything")
        self.refused(plan(reports=GOOD["reports"] + [{"key": "spare", "title": "ANSWER", "where": [CODE]}]), "same title")


class Pages(unittest.TestCase):
    def test_pages_named_in_the_skill_exist(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for name in set(re.findall(r"`((?:references|scripts|examples)/[\w./-]+)`", text)):
            self.assertTrue((ROOT / name).exists(), name)
        self.assertLess(len(text.splitlines()), 500)

    def test_every_register_is_described(self):
        listed = set(re.findall(r"^\| `(\w+)` \|", (ROOT / "references" / "registers.md").read_text(encoding="utf-8"), re.M))
        self.assertEqual(listed, set(s1build.library()["registers"]))

    def test_plans_shown_in_the_guide_work(self):
        text = (ROOT / "references" / "plan-format.md").read_text(encoding="utf-8")
        whole = json.loads(re.search(r"```json\n(\{.*?\n\})\n```", text, re.S).group(1))
        s1build.build(whole)
        for block in re.findall(r"```json\n(.*?)```", text, re.S):
            for line in block.splitlines():
                if line.startswith('{"ask"') and "..." not in line:
                    s1build.criterion(json.loads(line))

    def test_nothing_that_looks_private(self):
        for path in ROOT.rglob("*"):
            if path == s1build.LOCAL_SETTINGS:                                      # the operator's own, and git ignores it
                continue
            if path.is_file() and ".git" not in path.parts and path.suffix in {".md", ".py", ".json", ".tsv", ".yaml", ".yml"}:
                text = path.read_text(encoding="utf-8")
                # Only ranges kept for documentation, and addresses no server can have. A real one must never be published
                addresses = {a for a in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text) if not a.startswith(("192.0.2.", "198.51.100.", "203.0.113."))}
                addresses -= {"127.0.0.1", "0.0.0.0", "224.0.0.1", "255.255.255.255"}
                self.assertFalse(addresses, f"{path.name}: {addresses}")
                self.assertFalse(re.findall(r"[\w.+-]+@(?!example\.)[\w-]+\.\w+", text), path.name)
                self.assertNotRegex(text, r"[A-Z]:\\\\?Users\\\\?\w", path.name)


class ShapesSystmOneCannotHold(unittest.TestCase):
    """Real reports never mix these, because SystmOne has no page for them."""

    def refuses(self, join, where=()):
        code = lambda k: {"key": k, "title": k, "where": [{"ask": "cluster", "name": "SMOK", "which": "latest"}]}
        plan = {"question": "x", "folder": "x", "reports": [{"key": "z", "title": "z", "where": list(where), "join": join}, code("a"), code("b"), code("c")], "main": ["z", "a", "b", "c"]}
        with self.assertRaises(s1build.PlanError):
            s1build.build(plan)

    def test_refused(self):
        smoker = [{"ask": "cluster", "name": "LSMOK", "which": "latest"}]
        self.refuses({"in all": ["a", "b"], "not in": "c"})
        self.refuses({"in all": "a", "in any": ["b", "c"]})
        self.refuses({"in all": "a", "dated": {"after": "b"}}, smoker)
        self.refuses({"not in": "a", "dated": {"after": "b"}}, smoker)
        self.refuses({"dated": {"after": "a"}})                                    # nothing of its own to date
        self.refuses({"dated": [{"after": "a"}, {"around": "b", "days before": 3}]}, smoker)
        self.refuses({"compare": {"first": "a", "is": "after", "second": "a"}})
        self.refuses({"compare": {"first": "a", "is": "near", "second": "b"}})
        self.refuses({"in any": ["a"]})
        self.refuses({"in at least": ["a", "b"], "number": 3})
        self.refuses({"in all": ["a", "a"]})
        self.refuses({"in all": "missing"})


class StepsForPeople(unittest.TestCase):
    def test_typing_is_checked_and_every_final_report_is_named(self):
        part = lambda key, **more: {"key": key, "title": key, "where": [{"ask": "cluster", "name": "AST", "which": "any"}, {"ask": "age", "between": [5, 11]}], **more}
        text = s1build.by_hand(s1build.build({"question": "x", "folder": "x", "main": ["one", "two"], "reports": [part("one"), part("two")]}))
        self.assertIn("click in another box before you press Ok", text)
        self.assertRegex(text, r'Then run: "one" \(report \d\), "two" \(report \d\)')
        self.assertIn("each report you were told to run", text)


class MovingDates(unittest.TestCase):
    """The steps must give a real date to type, because that is how SystmOne's Relative Date Setup window works."""

    def steps(self, **date_test):
        report = {"key": "a", "title": "a", "where": [{"ask": "cluster", "name": "SMOK", "which": "any"}, {"ask": "date", **date_test}]}
        return s1build.by_hand(s1build.build({"question": "x", "folder": "x", "reports": [report]}))

    def test_days_ago(self):
        text = self.steps(after={"days ago": 90})
        self.assertIn('choose "Daily".', text)
        self.assertIn((date.today() - timedelta(days=90)).strftime("%d/%m/%Y"), text)

    def test_months_ago_lands_on_a_day_that_exists(self):
        class On31August(date):
            @classmethod
            def today(cls):
                return date(2026, 8, 31)
        real, s1build.date = s1build.date, On31August
        try:
            text = self.steps(after={"months ago": 6})
        finally:
            s1build.date = real
        self.assertIn('choose "Daily (Exact Months)".', text)
        self.assertIn("28/02/2026", text)

    def test_this_financial_year_uses_the_presets(self):
        text = self.steps(**{"financial year": "this"})
        self.assertIn('"Start of current financial year"', text)
        self.assertIn('"End of current financial year"', text)
        self.assertNotIn("Presets", self.steps(**{"financial year": "last"}))


class HubUnits(unittest.TestCase):
    PLAN = {"question": "x", "folder": "x", "include": ["COPD_REG"], "reports": [{"key": "a", "title": "a", "where": [{"ask": "age", "from": 65}], "join": {"in all": "COPD_REG"}}]}

    def test_every_report_gets_the_group(self):
        practice, hub = s1build.build(self.PLAN), s1build.build({**self.PLAN, "unit": "hub"})
        grouped = lambda file: [any(c.type_code == s1build.GROUP for c in r.criteria) for r in file.reports]
        self.assertTrue(all(grouped(hub)))
        self.assertFalse(any(grouped(practice)))
        self.assertGreater(len(hub.reports), 1)
        self.assertEqual(s1build.by_hand(hub).count("Registration > Organisation Group: tick"), len(hub.reports))
        self.assertIn("Registered for GMS", s1build.by_hand(hub))
        self.assertIn("At a hub or PCN unit every report also needs", s1build.by_hand(practice))

    def test_one_set_of_steps_when_the_unit_is_not_known(self):
        plan = s1build.build({**self.PLAN, "unit": "not known"})
        self.assertEqual(s1build.by_hand(plan).count("- ONLY AT A HUB OR PCN UNIT: Registration > Organisation Group"), len(plan.reports))
        self.assertIn("First, which SystmOne is this?", s1build.by_hand(plan))

    def test_no_file_is_made_for_a_hub(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()) as said:
            plan, target = Path(folder, "p.json"), Path(folder, "out.rpt")
            plan.write_text(json.dumps({**self.PLAN, "unit": "hub"}), encoding="utf-8")
            self.assertEqual(s1build.main([str(plan), str(target)]), 1)
            self.assertFalse(target.exists())
        self.assertIn("organisation group", said.getvalue())

    def test_built_at_a_hub_matches_its_plan(self):
        plan = s1build.build({**self.PLAN, "unit": "hub"})
        built = copy.deepcopy(plan)
        for r in built.reports:
            for c in r.criteria:
                if c.type_code == s1build.GROUP:
                    c.type_code, c.operator, c.parameters = 1723, 0, "1234"
        self.assertTrue(s1build.check(plan, built)[1])
        built.reports[-1].criteria = [c for c in built.reports[-1].criteria if c.type_code != 1723]
        self.assertFalse(s1build.check(plan, built)[1])

    def test_refused(self):
        own = {**self.PLAN, "reports": [{**self.PLAN["reports"][0], "group": "mine"}]}
        for plan in (own, {**self.PLAN, "unit": "PCN"}):
            with self.assertRaises(s1build.PlanError):
                s1build.build(plan)


class EarliestOfTheLatest(unittest.TestCase):
    def test_refused_unless_the_joined_report_finds_any(self):
        plan = lambda which: {"question": "x", "folder": "x", "reports": [{"key": "a", "title": "a", "join": {"earliest in": "b"}}, {"key": "b", "title": "b", "where": [{"ask": "cluster", "name": "COPDDIAG", "which": which}]}]}
        s1build.build(plan("any"))
        for which in ("latest", "earliest"):
            with self.assertRaises(s1build.PlanError):
                s1build.build(plan(which))


class BesideAnEarliest(unittest.TestCase):
    PARTS = [{"key": "b", "title": "b", "where": [{"ask": "cluster", "name": "COPDDIAG", "which": "any"}]}]

    def plan(self, **more):
        top = {"key": "a", "title": "a", "join": {"earliest in": "b"}, **more}
        return {"question": "x", "folder": "x", "reports": [top] + self.PARTS}

    def test_a_registration_type_is_allowed(self):
        self.assertEqual(len(s1build.build(self.plan(patients="gms")).reports), 2)

    def test_an_age_or_a_hub_is_not(self):
        for plan in (self.plan(where=[{"ask": "age", "from": 65}]), {**self.plan(), "unit": "hub"}):
            with self.assertRaises(s1build.PlanError):
                s1build.build(plan)


class DatesToPassOn(unittest.TestCase):
    CODE = lambda self, key, name: {"key": key, "title": key, "where": [{"ask": "cluster", "name": name, "which": "any"}]}
    EITHER = {"join": {"in any": ["a", "b"]}}

    def plan(self, middle, top):
        return {"question": "x", "folder": "x", "reports": [{"key": "t", "title": "t", **top}, {"key": "m", "title": "m", **middle}, self.CODE("a", "COPDDIAG"), self.CODE("b", "COPDPROC")]}

    def test_a_report_with_no_date_to_give_is_refused(self):
        dated = {"where": [{"ask": "cluster", "name": "LSMOK", "which": "any"}], "join": {"dated": {"after": "m"}}}
        for middle, says in (({"join": {"in all": ["a", "b"]}}, "the code or reading itself"), (self.EITHER, "a way round")):
            for top in (dated, {"join": {"earliest in": "m"}}, {"join": {"compare": {"first": "m", "is": "after", "second": "a"}}}):
                with self.subTest(middle=middle, top=top), self.assertRaisesRegex(s1build.PlanError, says):
                    s1build.build(self.plan(middle, top))

    def test_either_is_fine_when_only_the_people_matter(self):
        file = s1build.build(self.plan(self.EITHER, {"join": {"in all": "m"}}))
        self.assertEqual([j.kind for r in file.reports if r.title == "m" for j in r.joins], [2, 2])

    def test_the_way_round_builds(self):
        since = lambda key, name, **d: {"key": key, "title": key, "where": [{"ask": "cluster", "name": name, "which": "any"}, {"ask": "date", **d}]}
        parts = [since("a new", "COPDDIAG", after="2026-03-31"), since("b new", "COPDPROC", after="2026-03-31"), since("a old", "COPDDIAG", before="2026-04-01"), since("b old", "COPDPROC", before="2026-04-01")]
        s1build.build({"question": "x", "folder": "x", "reports": [{"key": "t", "title": "t", "join": {"in all": "new", "not in": "old"}}, {"key": "new", "title": "new", "join": {"in any": ["a new", "b new"]}}, {"key": "old", "title": "old", "join": {"in any": ["a old", "b old"]}}] + parts})


class ExactSteps(unittest.TestCase):
    def one(self, *where):
        return s1build.build({"question": "x", "folder": "x", "reports": [{"key": "a", "title": "a", "patients": "gms", "where": list(where)}]})

    def test_the_boxes_systmone_shows(self):
        smok = {"ask": "cluster", "name": "SMOK", "which": "any"}
        for where, says in ((({"ask": "blood pressure", "which": "latest", "is": "over", "value": [140, 90]},), 'tick "BP reading", choose > and type 140/90. Tick "Report on latest reading".'),
                            ((smok, {"ask": "more than", "matches": 6}), 'tick "Matching event count", choose > and type 6.'),
                            (({"ask": "reading", "cluster": "IFCCHBAM", "which": "latest", "is": "at least", "value": 48}, {"ask": "no later reading", "cluster": "IFCCHBAM", "is": "any"}),
                             'choose IFCCHBAM, then choose ">=" and type 48. Tick "Only report on the most recent reading". Tick "Without having a more recent numeric reading in Read code cluster", choose IFCCHBAM, then choose "exists".')):
            with self.subTest(says=says):
                self.assertIn(says, s1build.by_hand(self.one(*where)))

    def test_what_systmone_has_no_box_for(self):
        hba1c = {"ask": "reading", "cluster": "IFCCHBAM", "which": "any", "is": "at least", "value": 48}
        for where in (({**hba1c, "cluster": "COPDDIAG"},), (hba1c, {"ask": "no later reading", "cluster": "IFCCHBAM", "is": "any"}), ({"ask": "cluster", "name": "COPDDIAG", "which": "any"}, {"ask": "no later cluster", "name": "COPDRES"})):
            with self.subTest(where=where), self.assertRaises(s1build.PlanError):
                self.one(*where)


class Gaps(unittest.TestCase):
    def test_a_gap_says_where_it_goes_and_stops_the_run(self):
        plan = {"question": "x", "folder": "x", "reports": [
            {"key": "a", "title": "Answer", "join": {"in all": "gout", "not in": "tested"}},
            {"key": "gout", "title": "Gout", "where": [{"ask": "to agree", "what": "the gout codes", "page": "Clinical > Coded Entries"}]},
            {"key": "tested", "title": "Tested", "where": [{"ask": "cluster", "name": "BP", "which": "any"}]}]}
        file = s1build.build(plan)
        self.assertIn("STILL TO AGREE: the gout codes (goes on Clinical > Coded Entries)", s1build.read_back(file))
        steps = s1build.by_hand(file)
        self.assertIn("STILL TO AGREE: the gout codes. It goes on Clinical > Coded Entries.", steps)
        self.assertIn("Don't run \"Answer\" (report 3) until every gap is settled", steps)
        self.assertNotIn("Then run", steps)
        self.assertIn("These are used to leave people out: \"Tested\"", steps)


class Examples(unittest.TestCase):
    def test_every_example_builds(self):
        found = sorted((ROOT / "examples").glob("*.json"))
        self.assertGreaterEqual(len(found), 5)
        for path in found:
            with self.subTest(path.name):
                file = s1build.build(json.loads(path.read_text(encoding="utf-8")))
                self.assertNotIn("NOT READ", s1build.read_back(file))
                steps = s1build.by_hand(file)
                self.assertNotIn("NOT READ", steps)
                for n, r in enumerate(file.reports, 1):
                    self.assertIn(f"   Name: {r.title}\n", steps)
                # Every joined report is built before the one that uses it
                place = {line[9:]: i for i, line in enumerate(steps.splitlines()) if line.startswith("   Name: ")}
                titles = {r.report_id: r.title for r in file.reports}
                for r in file.reports:
                    for j in r.joins:
                        self.assertLess(place[titles[j.joined_report_id]], place[r.title])


class CheckAgainstPlan(unittest.TestCase):
    """Reports built by hand and exported from SystmOne are held against the plan."""

    def test_same_and_different(self):
        plan = s1build.build(GOOD)
        self.assertTrue(s1build.check(plan, s1build.build(GOOD))[1])
        # The mistake a script makes when it types an age and SystmOne doesn't take it
        built = s1build.build(GOOD)
        for r in built.reports:
            for c in r.criteria:
                if c.type_code == 1501:
                    c.parameters = "0~0"
        said, good = s1build.check(plan, built)
        self.assertFalse(good)
        self.assertIn("the file says: age now 0 or over", said)
        built.reports.pop()
        self.assertIn("MISSING", s1build.check(plan, built)[0])


if __name__ == "__main__":
    unittest.main()
