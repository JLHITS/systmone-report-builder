"""Turns a report plan (JSON) into a SystmOne .rpt file, and says in plain English exactly what the file asks for.

    python s1build.py plan.json out.rpt        check the plan, write the file, print the read-back
    python s1build.py plan.json                check the plan and print the read-back only
    python s1build.py --read some.rpt          read back any report file
    python s1build.py --check plan.json my.rpt compare any report file with the plan
    python s1build.py --by-hand plan.json      print the same reports as steps to type into SystmOne, for when a file can't be imported
    python s1build.py --by-hand plan.json steps.txt      the same, saved to a file ready to send
    python s1build.py --registers              list the ready-made registers

The plan format is described in references/plan-format.md. Whoever writes the plan, person or model, never writes bytes or
SystmOne's numbers: this file does that, from settings whose meaning was matched to SystmOne's own Report Information window.
Anything else is refused, because a report that is quietly wrong is worse than no report.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rptfile  # noqa: E402
from rptfile import NONE, Criterion, Join, Report, RptFile  # noqa: E402

LIBRARY = Path(__file__).resolve().parent.parent / "references" / "registers.json"
CLUSTERS = Path(__file__).resolve().parent.parent / "references" / "clusters.tsv"


class PlanError(ValueError):
    """The plan asks for something that is wrong, unclear or not yet proven."""


PATIENTS = {"gms": 1, "private": 2, "temporary": 4, "applied": 16, "another service": 8, "no type": 32, "walk-in": 64, "online user": 512}
ANY_PATIENT = 127
SEX = {"female": "F", "male": "M", "indeterminate": "I", "unknown": "U"}
STATUS = {"active": 1, "deceased": 2, "deducted": 4}
COMPARE = {"between": 4, "under": 6, "over": 7, "at most": 8, "at least": 9, "any": 10}
WHICH_CLUSTER = {"any": 1106, "latest": 1107, "earliest": 1108}
WHICH_CODE = {"any": 1102, "latest": 1103, "earliest": 1104}
MEASURE = {"height": 1, "weight": 2, "bmi": 3}
EPOCH = date(1970, 1, 1)
SOURCE = "127.0.0.1"          # a real export names the machine it came from here; this says "nowhere in particular"


def ask(kind: int, operator: int, parameters: str) -> Criterion:
    """A criterion that doesn't know yet which report it is in."""
    return Criterion(NONE, NONE, NONE, kind, operator, parameters, NONE)


def link(report_id: int, kind: int, **more) -> Join:
    """A join that doesn't know yet which report it is in."""
    return Join(NONE, NONE, NONE, report_id, kind, NONE, **more)


def _need(item: dict, *names: str, optional: tuple = ()) -> None:
    missing = [n for n in names if n not in item]
    extra = [n for n in item if n not in names + optional + ("ask", "because")]
    if missing:
        raise PlanError(f"'{item.get('ask')}' needs {', '.join(missing)}")
    if extra:
        raise PlanError(f"'{item.get('ask')}' does not take {', '.join(extra)}")


def _pick(table: dict, value, what: str):
    if not isinstance(value, str) or value not in table:
        raise PlanError(f"{what} must be one of {', '.join(map(str, table))}, not {value!r}")
    return table[value]


def _whole(value, what: str, low: int = 0, high: int = 10 ** 9) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise PlanError(f"{what} must be a whole number from {low} to {high}, not {value!r}")
    return value


def _known_clusters(readings: bool = False) -> set[str]:
    """The clusters in clusters.tsv, or only those SystmOne's Numerics page offers."""
    if not CLUSTERS.exists():
        return set()
    lines = [x for x in CLUSTERS.read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    return {x.split("\t")[0] for x in lines[1:] if not readings or x.split("\t")[5] == "yes"}


def _cluster(name, item: dict) -> str:
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z0-9_]{2,40}", name):
        raise PlanError(f"{name!r} is not a cluster name. Use the short name in capitals, without the _COD ending")
    if name.endswith("_COD"):
        raise PlanError(f"In SystmOne {name} is called {name[:-4]}: leave off the _COD ending")
    known = _known_clusters()
    if known and name not in known and not item.get("because"):
        raise PlanError(f"{name} is not in clusters.tsv. If you know it exists in SystmOne, add \"because\" saying how you know")
    return name


def _reading_cluster(item: dict) -> str:
    name = _cluster(item["cluster"], item)
    if name in _known_clusters() - _known_clusters(readings=True):
        raise PlanError(f"{name} is not on SystmOne's Numerics page, so it can't be asked for as a reading. Ask for it as a cluster, or look in clusters.tsv for one with 'yes' under 'reading'")
    return name


def _number(value) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PlanError(f"{value!r} is not a number")
    return str(float(value))


# ---- dates ----------------------------------------------------------------------------------------------------------------

def _day(value) -> str:
    """One end of a date test: a fixed day ("2026-04-01"), or a day that moves: "today", {"days ago": 365}, {"months ago": 12}."""
    if value == "today":
        return "R;1;0;1;0;1;0;1;;-1;false;0"
    if isinstance(value, dict) and list(value) == ["days ago"]:
        n = _whole(value["days ago"], "days ago", 1, 40000)
        return f"R;1;-{n};1;0;1;0;1;;-1;false;0"
    if isinstance(value, dict) and list(value) == ["months ago"]:
        n = _whole(value["months ago"], "months ago", 1, 1200)
        return f"R;5;-{n};1;0;1;0;1;;-1;false;0"
    try:
        return f"N;{(date.fromisoformat(value) - EPOCH).days * 86400000}"
    except (TypeError, ValueError):
        raise PlanError(f"{value!r} is not a date. Use \"2026-04-01\", \"today\", {{\"days ago\": 365}} or {{\"months ago\": 12}}") from None


YEARS = {"last": -1, "this": 0}


def _dates(item: dict, kind: int) -> Criterion:
    """SystmOne's own words are on, after, before and between. After and before leave the day itself out; between counts both ends."""
    given = [n for n in ("on", "after", "before", "between", "financial year") if n in item]
    if len(given) != 1:
        raise PlanError(f"'{item['ask']}' takes exactly one of on, after, before, between or financial year")
    how, value = given[0], item[given[0]]
    if how == "financial year":
        n = _pick(YEARS, value, "financial year")
        return ask(kind, 4, f"R;3;{n};1;3;1;3;1;;-1;false;0~R;3;{n + 1};1;3;31;2;1;;-1;false;0")
    if how == "between":
        if not isinstance(value, list) or len(value) != 2:
            raise PlanError("between takes two dates, first and last, both counted")
        ends = [_day(v) for v in value]
        if all(e.startswith("N;") for e in ends) and int(ends[0][2:]) > int(ends[1][2:]):
            raise PlanError("between has its dates the wrong way round")
        return ask(kind, 4, "~".join(ends))
    return ask(kind, {"on": 0, "before": 6, "after": 7}[how], _day(value))


def _age(item: dict, kind: int) -> Criterion:
    """Whole years. SystmOne's 'over 65' includes people who are 65, so the plan says 'from' to keep that in view."""
    given = [n for n in ("from", "under", "between") if n in item]
    if len(given) != 1:
        raise PlanError("age takes exactly one of from, under or between. For \"over 65\" decide first: from 65, or from 66")
    how, value = given[0], item[given[0]]
    if how == "between":
        if not isinstance(value, list) or len(value) != 2:
            raise PlanError("between takes two whole ages, lowest first, both counted")
        low, high = (_whole(v, "age", 0, 130) for v in value)
        if low > high:
            raise PlanError("between has its ages the wrong way round")
        return ask(kind, 4, f"{low}~{high}~0~0")
    return ask(kind, {"under": 6, "from": 7}[how], f"{_whole(value, 'age', 0, 130)}~0")


def _codes(item: dict, kind: int) -> Criterion:
    system = _pick({"ctv3": "false", "snomed": "true"}, item["system"], "system")
    exact, family = item.get("exactly", []), item.get("with children", [])
    shape = r"[0-9]{6,18}" if system == "true" else r"[A-Za-z0-9.]{5}"
    if not exact and not family:
        raise PlanError("codes needs a list under 'exactly' or 'with children'")
    if not item.get("because"):
        raise PlanError("codes needs \"because\": say where the code list came from. Codes must not come from memory")
    for code in [*exact, *family]:
        if not isinstance(code, str) or not re.fullmatch(shape, code):
            raise PlanError(f"{code!r} is not a {item['system'].upper()} code. Give codes as text, in quotation marks")
    return ask(kind, 2, f"false~{';'.join(exact)}~{';'.join(family)}~~~{system}~50~{system}")


def _reading(item: dict, kind: int, about: str) -> Criterion:
    how = _pick(COMPARE, item["is"], "is")
    if how == 10:
        if "value" in item:
            raise PlanError("a reading of any value takes no value")
        return ask(kind, how, f"false~{about}")
    value = item.get("value")
    if value is None:
        raise PlanError(f"'{item['ask']}' needs value")
    if how == 4:
        if not isinstance(value, list) or len(value) != 2 or not float(_number(value[0])) <= float(_number(value[1])):
            raise PlanError("a reading between needs two numbers, lowest first")
        return ask(kind, how, f"false~{about}~{'~'.join(_number(v) for v in value)}")
    return ask(kind, how, f"false~{about}~{_number(value)}")


def criterion(item: dict) -> Criterion:
    about = item.get("ask")
    if about == "cluster":
        _need(item, "name", "which", optional=("new episodes",))
        if item.get("new episodes", True) is not True:
            raise PlanError("'new episodes' is true, or left out")
        fresh = "true" if "new episodes" in item else "false"
        return ask(_pick(WHICH_CLUSTER, item["which"], "which"), 2, f"{fresh}~{_cluster(item['name'], item)}")
    if about == "no later cluster":
        _need(item, "name")
        return ask(1109, 2, f"false~{_cluster(item['name'], item)}")
    if about == "codes":
        _need(item, "system", "which", optional=("exactly", "with children"))
        return _codes(item, _pick(WHICH_CODE, item["which"], "which"))
    if about == "no later codes":
        _need(item, "system", optional=("exactly", "with children"))
        return _codes(item, 1105)
    if about == "reading":
        _need(item, "cluster", "which", "is", optional=("value",))
        return _reading(item, _pick({"any": 1005, "latest": 1006}, item["which"], "which"), _reading_cluster(item))
    if about == "no later reading":
        _need(item, "cluster", "is", optional=("value",))
        return _reading(item, 1007, _reading_cluster(item))
    if about == "measurement":
        _need(item, "of", "which", "is", optional=("value",))
        return _reading(item, _pick({"any": 1002, "latest": 1003}, item["which"], "which"), str(_pick(MEASURE, item["of"], "of")))
    if about == "blood pressure":
        _need(item, "which", "is", "value")
        value = item["value"]
        if not isinstance(value, list) or len(value) != 2:
            raise PlanError("blood pressure takes two whole numbers, systolic then diastolic")
        top, low = (_whole(v, "blood pressure", 20, 300) for v in value)
        latest = _pick({"any": "false", "latest": "true"}, item["which"], "which")
        return ask(1302, _pick({"under": 6, "over": 7}, item["is"], "is"), f"{latest}~{top}~{low}")
    if about == "date":
        _need(item, optional=("on", "after", "before", "between", "financial year"))
        return _dates(item, 1401)
    if about == "registered":
        _need(item, optional=("on", "after", "before", "between", "financial year"))
        return _dates(item, 1710)
    if about == "born":
        _need(item, optional=("on", "after", "before", "between", "financial year"))
        return _dates(item, 1503)
    if about == "age":
        _need(item, optional=("from", "under", "between"))
        return _age(item, 1501)
    if about == "age at event":
        _need(item, optional=("from", "under", "between"))
        return _age(item, 1510)
    if about == "sex":
        _need(item, "is")
        chosen = item["is"] if isinstance(item["is"], list) else [item["is"]]
        letters = {_pick(SEX, c, "sex") for c in chosen}
        return ask(1502, 0, "~".join(v for v in ("F", "M", "I", "U") if v in letters))
    if about == "status":
        _need(item, "is")
        chosen = item["is"] if isinstance(item["is"], list) else [item["is"]]
        return ask(1709, 2, str(sum({_pick(STATUS, c, "status") for c in chosen})))
    if about == "more than":
        _need(item, "matches")
        return ask(1404, 7, str(_whole(item["matches"], "matches", 1, 10000)))
    if about in ("to agree", "by hand"):
        _need(item, *(("what",) if about == "to agree" else ("page", "set")), optional=("page",) if about == "to agree" else ())
        words = [item[k] for k in ("what", "page", "set") if k in item]
        if not all(isinstance(w, str) and w.strip() and "~" not in w for w in words):
            raise PlanError(f"'{about}' takes plain text")
        return ask(GAP if about == "to agree" else HAND, NONE, "~".join(words))
    raise PlanError(f"Nothing called {about!r} can be asked. See references/plan-format.md for what can")


def patients(value) -> Criterion:
    chosen = [value] if isinstance(value, str) else value
    if chosen == ["any"]:
        return ask(1704, 2, str(ANY_PATIENT))
    return ask(1704, 2, str(sum({_pick(PATIENTS, c, "patients") for c in chosen})))


# ---- joins ----------------------------------------------------------------------------------------------------------------

HOW = {"in all": 0, "in any": 2, "earliest in": 3, "latest in": 4, "in at least": 7}
IN_GROUP = "in an organisation group (which one depends on the unit)"
GAP, HAND, GROUP = 1, 2, 3           # made-up numbers for what a file can't hold: a code list still to be agreed, and a page this script can't write
CLINICAL = {GAP, HAND, 1002, 1003, 1005, 1006, 1102, 1103, 1104, 1106, 1107, 1108, 1302}      # one of these in a report
ALREADY_ONE = {1003, 1006, 1103, 1104, 1107, 1108}                                 # these pick the most recent or the earliest themselves
BESIDE_EARLIEST = {1401, 1704, 1709}       # all that SystmOne allows on a report that takes an earliest or latest date from another
ABOUT_IT = {1004, 1007, 1105, 1109, 1401, 1404, 1510}                              # these say more about that one
# The same number points opposite ways depending on how many joins compare dates (references/joins.md, section 2):
#   one join:              the joined report's date (number) this report's date plus an offset
#   two joins, both dated: this report's date (number) the joined report's date plus an offset
#   two joins, one dated:  the first report's date (number) the second report's date. This report's own date isn't looked at
AGAINST = {"same day as": 0, "after": 6, "before": 7, "on or after": 8, "on or before": 9}
FACING = {"same day as": 0, "after": 7, "before": 6, "on or after": 9, "on or before": 8}


def _joins(spec: dict, ids: dict, dated_things: bool) -> list[Join]:
    join = spec.get("join")
    if not join:
        return []
    number = join.get("number")
    asked = [k for k in join if k != "number"]
    for k in asked:
        _pick({**HOW, "not in": 1, "dated": 0, "compare": 0}, k, "join")
    out = []

    def child(key):
        if key not in ids:
            raise PlanError(f"'{spec['title']}' joins to {key!r}, which is not in the plan")
        if key == spec["key"]:
            raise PlanError(f"'{spec['title']}' joins to itself")
        return ids[key]
    many = lambda v: v if isinstance(v, list) else [v]
    if "compare" in asked:
        c = join["compare"]
        if len(join) > 1 or not isinstance(c, dict) or set(c) != {"first", "is", "second"} or c["first"] == c["second"]:
            raise PlanError("compare stands alone and takes 'first', 'is' and 'second': two different reports, and how the first one's date sits against the second's")
        return [link(child(c["first"]), 0, date_operator=_pick(FACING, c["is"], "is"), offset_1=0, offset_2=6), link(child(c["second"]), 0)]
    others = [k for k in asked if k in HOW]
    if len(others) > 1 or ("not in" in asked or "dated" in asked) and others and others != ["in all"]:
        raise PlanError(f"'{spec['title']}' mixes kinds of join. Only 'in all', 'not in' and 'dated' go together. Use another report for the rest")
    for k in others:
        members = many(join[k])
        if k in ("earliest in", "latest in") and len(members) != 1:
            raise PlanError(f"'{k}' takes one report")
        if k in ("in any", "in at least") and len(members) < 2:
            raise PlanError(f"'{k}' needs two or more reports")
        if k == "in at least":
            _whole(number, "number", 2, len(members))
        elif number is not None:
            raise PlanError("'number' only goes with 'in at least'")
        out += [link(child(m), HOW[k], minimum_matches=number if k == "in at least" else NONE) for m in members]
    out += [link(child(m), 1) for m in many(join.get("not in", []))]
    pair = len(many(join.get("dated", []))) == 2
    for d in many(join.get("dated", [])):
        if "around" in d:
            if pair:
                raise PlanError(f"'{spec['title']}' uses 'around' beside another date comparison. Give each its own report")
            if set(d) - {"around", "days before", "days after"} or not dated_things:
                raise PlanError("around takes 'days before' and 'days after', in a report with a dated thing of its own")
            early, late = (_whole(d.get(k, 0), k, 0, 40000) for k in ("days before", "days after"))
            out.append(link(child(d["around"]), 0, date_operator=4, offset_1=-late, offset_2=early, offset_1_unit=2, offset_2_unit=2))
            continue
        words = [w for w in d if w in AGAINST]
        if len(words) != 1 or set(d) - {words[0], "days"}:
            raise PlanError(f"dated takes one of around, {', '.join(AGAINST)}, and 'days' if it is a window")
        if not dated_things:
            raise PlanError(f"'{spec['title']}' compares dates but has no dated thing of its own")
        days = _whole(d.get("days", 0), "days", 0, 40000)
        if days and words[0] not in ("on or after", "on or before"):
            raise PlanError("days goes with 'on or after' (from that many days before it) or 'on or before' (up to that many days after it)")
        # The file keeps the test the other way round: the joined report's date compared with this one's date plus an offset
        # when it is the only join, and the plain way round when there are two
        offset = (days if words[0] == "on or after" else -days) * (-1 if pair else 1)
        out.append(link(child(d[words[0]]), 0, date_operator=(FACING if pair else AGAINST)[words[0]], offset_1=offset, offset_2=6, offset_1_unit=2 if days else 0))
    if len(out) > 50:
        raise PlanError("SystmOne joins up to 50 reports at once. Join them in groups, then join the groups")
    if len({j.joined_report_id for j in out}) != len(out):
        raise PlanError(f"'{spec['title']}' joins to the same report twice. For a window either side of a date, use 'around'")
    # SystmOne has one page for one join, one for two, and one for more. The last takes one kind only and compares no dates.
    # In thousands of real reports there is no exception, so a file that breaks this holds something SystmOne can't show.
    kinds, dated = {j.kind for j in out}, any(j.date_operator != NONE for j in out)
    if len(out) > 2 and (len(kinds) > 1 or dated):
        raise PlanError(f"'{spec['title']}' has {len(out)} joins of different kinds, or with dates compared. With three or more, SystmOne takes one kind and no dates. Put some in a report of their own and join to that")
    if len(out) == 2 and dated and not all(j.date_operator != NONE for j in out):
        raise PlanError(f"'{spec['title']}' has 'dated' beside another join. SystmOne would compare the two joined reports with each other. Put the date comparison in a report of its own and join to that")
    return out


def _dates_to_pass_on(reports: list[Report]) -> None:
    """A date can only be taken from a report that has one: its own code or reading, or an earliest or latest it takes itself.
    SystmOne refuses the rest. Its own national reports have a kind of 'in any' that keeps dates (17), but the Create Report window
    offers no way to make one, so an 'in any' is refused here too."""
    by = {r.report_id: r for r in reports}
    for r in reports:
        used = [j for j in r.joins if j.date_operator != NONE or j.kind in (3, 4)]
        if len(r.joins) == 2 and len(used) == 1:                       # two reports compared with each other: both need a date
            used = r.joins
        for j in used:
            other = by[j.joined_report_id]
            kinds = {x.kind for x in other.joins}
            if any(c.type_code in CLINICAL for c in other.criteria) or kinds and kinds <= {3, 4}:
                continue
            why = "It is an 'in any', and SystmOne doesn't keep the dates of those. \"The earliest or latest of either\" in joins.md, section 3, has a way round" if 2 in kinds else "Join to the report that has the code or reading itself"
            raise PlanError(f"'{r.title}' uses the date in '{other.title}', which has none to give. {why}")


# ---- the plan -------------------------------------------------------------------------------------------------------------

def _title(value, what: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > 140 or any(ord(c) < 32 for c in value) or ";" in value:
        raise PlanError(f"{what} must be plain text of up to 140 characters with no semicolon: {value!r}")
    return value


def library() -> dict:
    return json.loads(LIBRARY.read_text(encoding="utf-8")) if LIBRARY.exists() else {}


def expand(plan: dict) -> list[dict]:
    """The plan's own reports, with those of each included register put in front. The register's name is the key to join to."""
    known, out = library().get("registers", {}), []
    for name in plan.get("include", []):
        if name not in known:
            raise PlanError(f"There is no ready-made register called {name!r}. Run --registers to list them")
        for r in known[name]["reports"]:
            r = json.loads(json.dumps(r))
            local = {x["key"]: name if x["key"] == "main" else f"{name}.{x['key']}" for x in known[name]["reports"]}
            swap = lambda v: local[v] if isinstance(v, str) else [swap(x) for x in v] if isinstance(v, list) else {k: x if k.startswith("days") else swap(x) for k, x in v.items()}
            r["key"] = local[r["key"]]
            if "join" in r:
                r["join"] = {k: v if k == "number" else swap(v) for k, v in r["join"].items()}
            out.append(r)
    return out + [dict(r) if isinstance(r, dict) else r for r in plan["reports"]]      # copies, so that the plan itself is never changed


def build(plan: dict) -> RptFile:
    if not isinstance(plan, dict):
        raise PlanError("The plan must be one JSON object")
    for name in ("question", "folder", "reports"):
        if not plan.get(name):
            raise PlanError(f"The plan needs '{name}'")
    unknown = set(plan) - {"question", "basis", "folder", "include", "reports", "assumptions", "main", "unit"}
    if unknown:
        raise PlanError(f"The plan has parts nobody reads: {', '.join(sorted(unknown))}")
    folder = plan["folder"] if isinstance(plan["folder"], list) else [plan["folder"]]
    if not 1 <= len(folder) <= 2:
        raise PlanError("folder is a category, or a category and a sub-category")
    folder = ";".join(_title(f, "folder") for f in folder)
    specs = expand(plan)
    if any(isinstance(r, dict) and "group" in r for r in plan["reports"]):
        raise PlanError("The organisation group goes on every report or none: put \"unit\": \"hub\" at the top of the plan and leave it off the reports")
    where = _pick({"practice": "", "hub": "hub", "not known": "not known"}, plan.get("unit", "practice"), "unit")
    if where:
        # A hub has no active patients of its own, so every report, the joined ones too, has to be pointed at the group of practices.
        # The group's number is different at every unit, so a person chooses it and no file is made.
        for r in specs:
            r["group"] = where
    keys = [r.get("key") for r in specs]
    if None in keys or len(set(keys)) != len(keys):
        raise PlanError("Every report needs its own 'key'")
    titles = [_title(r.get("title"), "title") for r in specs]
    if len({t.lower() for t in titles}) != len(titles):
        raise PlanError("Two reports have the same title, so nobody could tell them apart in SystmOne")
    # Large made-up numbers, always the same for the same plan. SystmOne gives each report its own number as it imports it.
    seed = int(hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:8], 16) % 900_000
    ids = {k: 9_000_000_000 + seed * 1000 + n for n, k in enumerate(keys, 1)}
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    now, row, reports = int(today.timestamp() * 1000), 0, []
    for spec in specs:
        extra = set(spec) - {"key", "title", "patients", "where", "join", "because", "group"}
        if extra:
            raise PlanError(f"'{spec['title']}' has parts nobody reads: {', '.join(sorted(extra))}")
        number = ids[spec["key"]]
        report = Report(unknown_a=NONE, report_id=number, title=spec["title"], category=folder, unknown_b=NONE, organisation_group_id=NONE,
                        end_date=rptfile.END_OF_TIME, unknown_c=NONE, version_id=number + 500, saved_at=now, saved_by_id=NONE, unknown_flag=False)
        asked = [criterion(i) for i in spec.get("where", [])]
        if "patients" in spec:
            asked.append(patients(spec["patients"]))
        if "group" in spec:
            asked.append(ask(GROUP, NONE, spec["group"]))
        kinds = [c.type_code for c in asked]
        if len(set(kinds)) != len(kinds):
            raise PlanError(f"'{spec['title']}' asks the same kind of thing twice. Give each its own report and join them")
        clinical = [k for k in kinds if k in CLINICAL]
        if len(clinical) > 1:
            raise PlanError(f"'{spec['title']}' asks about two clinical things. SystmOne takes one in each report: split them and join")
        if ABOUT_IT & set(kinds) and not clinical:
            raise PlanError(f"'{spec['title']}' has a date, 'no later', 'more than' or 'age at event' without the code or reading it is about")
        if {1004, 1007, 1105, 1109} & set(kinds) and set(clinical) & {1002, 1005, 1102, 1106}:
            raise PlanError(f"'{spec['title']}' has 'no later' beside \"which\": \"any\". SystmOne takes it only with \"latest\" or \"earliest\"")
        joins = _joins(spec, ids, bool(clinical))
        report.criteria, report.joins = sorted(asked, key=lambda c: c.type_code), joins
        for line in report.criteria + report.joins:
            row += 1
            line.row_id, line.report_id, line.version_id, line.saved_at = ids[keys[0]] + 999_000_000 + row, number, number + 500, now
        if not report.criteria and not report.joins:
            raise PlanError(f"'{spec['title']}' asks for nothing, so it would count everybody")
        reports.append(report)
    _no_circles(reports)
    by = {r.report_id: r for r in reports}
    for r in reports:
        for j in r.joins:
            if j.kind in (3, 4) and any(c.type_code == GROUP for c in r.criteria):
                raise PlanError(f"'{r.title}' takes the earliest or latest of another report. SystmOne doesn't allow an organisation group on that kind of report, so it can't be counted at a hub. For one cluster, ask for \"which\": \"earliest\" or \"latest\" in the report itself")
            if j.kind in (3, 4) and {c.type_code for c in r.criteria} - BESIDE_EARLIEST:
                raise PlanError(f"'{r.title}' takes the earliest or latest of another report. Beside that, SystmOne allows only an event date, a registration status and a registration type. Put the rest in a report of its own and join to this one")
            if j.kind in (3, 4) and {c.type_code for c in by[j.joined_report_id].criteria} & ALREADY_ONE:
                # SystmOne could not run this in our tests, and no real report does it
                raise PlanError(f"'{r.title}' takes the earliest or latest of '{by[j.joined_report_id].title}', which already picks one entry. Ask for \"which\": \"any\" there")
    _dates_to_pass_on(reports)
    ordered = _parents_first(reports)
    tops = {r.report_id for r in reports} - {j.joined_report_id for r in reports for j in r.joins}
    main = plan.get("main", [])
    main = [main] if isinstance(main, str) else main
    if set(main) - set(keys):
        raise PlanError(f"'main' names reports that are not in the plan: {', '.join(sorted(set(main) - set(keys)))}")
    if len(tops) > 1 and tops - {ids[k] for k in main}:
        loose = ", ".join(r.title for r in reports if r.report_id in tops - {ids[k] for k in main})
        raise PlanError(f"These reports are not joined to anything: {loose}. Join them, or set \"main\" to the list of keys people should run")
    return RptFile(SOURCE, ordered)


def _no_circles(reports: list[Report]) -> None:
    by, done = {r.report_id: r for r in reports}, set()

    def visit(r: Report, trail: tuple) -> None:
        if r.report_id in trail:
            raise PlanError(f"'{r.title}' ends up joining to itself")
        if r.report_id not in done:
            for j in r.joins:
                visit(by[j.joined_report_id], trail + (r.report_id,))
            done.add(r.report_id)
    for r in reports:
        visit(r, ())


def _parents_first(reports: list[Report]) -> list[Report]:
    """A report, then what it joins to: the order that reads best."""
    by, out = {r.report_id: r for r in reports}, []

    def add(r: Report) -> None:
        if r not in out:
            out.append(r)
            for j in r.joins:
                add(by[j.joined_report_id])
    used = {j.joined_report_id for r in reports for j in r.joins}
    for r in [r for r in reports if r.report_id not in used] + reports:
        add(r)
    return out


def gaps(file: RptFile) -> list[str]:
    """What stops these reports being a file: codes nobody has agreed yet, and pages that have to be filled in by a person."""
    return [f"'{r.title}': {say(c)}" for r in file.reports for c in r.criteria if c.type_code in (GAP, HAND)] + (
        ["the organisation group, which every report at a hub needs and which has a different number at each unit"] if any(c.type_code == GROUP for r in file.reports for c in r.criteria) else [])


# ---- the read-back --------------------------------------------------------------------------------------------------------

# What SystmOne calls the two dates its own QOF reports count from. It works them out from the payment year
FROM = {"0": "baseline date", "1": "reference date"}
MONTHS = "January February March April May June July August September October November December".split()


def _say_day(part: str) -> str:
    b = part.split(";")
    if b[0] == "N" and len(b) == 2 and b[1].lstrip("-").isdigit():
        return (EPOCH + timedelta(milliseconds=int(b[1]))).strftime("%d %b %Y").lstrip("0")
    if b[0] == "R" and len(b) == 12:
        n = int(b[2])
        if b[1] == "1" and b[9] == "-1" and b[10] == "false":
            return "today" if n == 0 else f"{-n} days ago" if n < 0 else f"{n} days from now"
        if b[1] == "3" and b[9] == "-1" and b[10] == "false":                 # a set day in a year that changes on a set day; months are counted from 0
            which = {-1: "last year", 0: "this year", 1: "next year"}.get(n, f"{abs(n)} years {'ago' if n < 0 else 'from now'}")
            starts = f"{b[3]} {MONTHS[int(b[4])]}"
            return f"{b[5]} {MONTHS[int(b[6])]} {which}" + ("" if (b[3], b[4]) == ("1", "0") else f" (years counted from {starts})")
        if b[1] == "2" and b[9] == "-1":
            day = "the last day" if b[5] == "31" else f"day {b[5]}"
            return f"{day} of " + (f"the month {-n} months ago" if n < 0 else "this month" if n == 0 else f"the month {n} months from now")
        if b[1] == "5" and b[9] == "-1" and b[10] == "false":
            return f"{-n} months ago" if n < 0 else "today" if n == 0 else f"{n} months from now"
        if b[1] in ("1", "5") and b[9] in FROM and b[10] in ("true", "false") and b[11].lstrip("-").isdigit():
            step, extra = {"1": "days", "5": "months"}[b[1]], int(b[11]) if b[10] == "true" else 0
            shift = "" if n == 0 else f" {'minus' if n < 0 else 'plus'} {abs(n)} {step}"
            return f"the {FROM[b[9]]}{shift}" + ("" if not extra else f", {'plus' if extra > 0 else 'minus'} {abs(extra)} day{'s' if abs(extra) > 1 else ''}")
    return f"NOT READ: a moving date ({part})"


def _say_dates(c: Criterion, what: str) -> str:
    year = re.fullmatch(r"R;3;(-?\d+);1;3;1;3;1;;-1;false;0~R;3;(-?\d+);1;3;31;2;1;;-1;false;0", c.parameters)
    if c.operator == 4 and year and int(year[2]) == int(year[1]) + 1:
        n = int(year[1])
        return f"{what} in " + {0: "this financial year", -1: "the last financial year"}.get(n, f"the financial year {-n} years before this one") + " (1 April to 31 March, both days counted)"
    ends = [_say_day(p) for p in c.parameters.split("~")]
    if c.operator == 4 and len(ends) == 2:
        return f"{what} from {ends[0]} to {ends[1]}, both days counted"
    return what + {0: " on ", 6: " before ", 7: " after "}.get(c.operator, f" NOT READ (comparison {c.operator}) ") + ends[0] + (", that day not counted" if c.operator in (6, 7) else "")


def _say_age(c: Criterion, what: str) -> str:
    v = c.parameters.split("~")
    if v[-1] != "0":
        return f"NOT READ: {what} ({c.parameters}), not in years"
    if c.operator == 4:
        return f"{what} {v[0]} to {v[1]}, both counted"
    return what + {6: f" under {v[0]}", 7: f" {v[0]} or over (SystmOne shows this as \"> {v[0]} years\")"}.get(c.operator, f" NOT READ (comparison {c.operator}) {v[0]}")


# What these ask is known, but the detail is a list of SystmOne's or the unit's own numbers. They can be read, not written.
LOCAL = {101: "has a current repeat template", 102: "has a current repeat template of listed drugs (SystmOne's own numbers)",
         103: "has a current repeat template in an action group (SystmOne's own number)", 202: "has medication in an action group (SystmOne's own number)",
         303: "has a vaccination with certain contents (SystmOne's own number)", 1408: "the event was done by a named member of staff",
         1409: "the event was at a named place", 1723: IN_GROUP, GROUP: IN_GROUP,
         1729: "lives at one of the listed residential institutes", 1736: "patients at the listed organisations", 1740: "has one of the chosen communication methods",
         4401: "the appointment is at a certain place", 4408: "the appointment is on a certain type of rota", 4409: "the appointment has a certain status",
         9901: "a certain questionnaire has been answered"}


def say(c: Criterion) -> str:
    v = c.parameters.split("~")
    if c.type_code == GAP:
        return f"STILL TO AGREE: {v[0]}" + (f" (goes on {v[1]})" if len(v) > 1 else "")
    if c.type_code == HAND:
        return f"by hand: {v[0]}, {v[1]}"
    code_kinds = {1102: "has a code", 1103: "most recent matching code is", 1104: "earliest matching code is", 1105: "and no more recent code of"}
    cluster_kinds = {1106: "has a code in cluster", 1107: "most recent code in cluster", 1108: "earliest code in cluster", 1109: "and no more recent code in cluster"}
    reading = {1005: "has a reading in cluster", 1006: "most recent reading in cluster", 1007: "and no more recent reading in cluster",
               1002: "has a reading of", 1003: "most recent reading of", 1004: "and no more recent reading of"}
    signs = {4: "between", 6: "<", 7: ">", 8: "<=", 9: ">=", 10: "of any value"}
    if c.type_code in cluster_kinds:
        return f"{cluster_kinds[c.type_code]} {v[1]}" + (", counting only new episodes" if v[0] == "true" else "")
    if c.type_code in code_kinds and len(v) >= 3:
        lists = [(v[1], ""), (v[2], "or its children")]
        said = " or ".join(f"{x.replace(';', ', ')} {note}".strip() for x, note in lists if x)
        return f"{code_kinds[c.type_code]} {said}" + (", counting only new episodes" if v[0] == "true" else "") + "".join(f", leaving out {x.replace(';', ', ')}{note}" for x, note in zip(v[3:5], ("", " and its children")) if x)
    if c.type_code in reading:
        thing = {str(n): k for k, n in MEASURE.items()}.get(v[1], v[1] if c.type_code > 1004 else f"SystmOne's reading number {v[1]}")
        return f"{reading[c.type_code]} {thing} {signs.get(c.operator, f'NOT READ (comparison {c.operator})')} {' and '.join(v[2:])}".rstrip()
    if c.type_code == 1302 and len(v) >= 3 and c.operator in (6, 7):
        return ("most recent " if v[0] == "true" else "has a ") + "blood pressure " + (f"over {v[1]}/{v[2]} (either number)" if c.operator == 7 else f"under {v[1]}/{v[2]} (both numbers)") + (f", of type {v[4].replace('¬', ', ').lower()}" if len(v) > 4 else "")
    if c.type_code == 1301:
        return "has a blood pressure reading"
    if c.type_code in (108, 109, 206, 1401, 1503, 1710, 4402):
        return _say_dates(c, {108: "last issued", 109: "first issued", 206: "medication started", 1401: "dated", 1503: "born", 1710: "registered", 4402: "appointment"}[c.type_code])
    if c.type_code in (1501, 1510):
        return _say_age(c, {1501: "age now", 1510: "age at the time"}[c.type_code])
    if c.type_code == 1502:
        return "sex: " + ", ".join({b: a for a, b in SEX.items()}.get(x, x) for x in v)
    if c.type_code == 1416 and len(v) in (2, 3) and v[0] in ("6", "7", "8", "9"):
        shift = f" {'plus' if v[1] == '1' else 'minus'} {v[2]} days" if len(v) == 3 and v[1] in ("1", "2") else ""
        return f"dated {dict(zip('6789', ('before', 'after', 'on or before', 'on or after')))[v[0]]} the latest registration date{shift}"
    if c.type_code == 1404 and c.operator == 7:
        return f"more than {c.parameters} matches"
    if c.type_code == 1704 and c.parameters.isdigit():
        n, names = int(c.parameters), {b: k for k, b in PATIENTS.items()}
        return "registration: " + ("any type" if n == ANY_PATIENT else ", ".join(names[b] for b in sorted(names) if n & b)) + (" and others NOT READ" if n & ~sum(names) else "")
    if c.type_code == 1709 and c.parameters.isdigit():
        return "status: " + ", ".join(k for k, b in STATUS.items() if int(c.parameters) & b)
    if c.type_code in LOCAL:
        return LOCAL[c.type_code]
    return f"NOT READ: kind {c.type_code}, setting {c.operator}, {c.parameters[:80]!r}. Look at Report Information in SystmOne"


def say_joins(r: Report, by: dict) -> list[str]:
    """One line for each join, or one line for two reports that are compared with each other."""
    name = lambda j: by.get(j.joined_report_id, f"a report that is not in this file ({j.joined_report_id})")
    dated = [j for j in r.joins if j.date_operator != NONE]
    if len(r.joins) == 2 and dated and all(j.kind == 0 for j in r.joins):
        sides = {v: k for k, v in FACING.items()}
        if len(dated) == 1:
            a, b = dated[0], next(j for j in r.joins if j is not dated[0])
            if a.date_operator in sides and a.offset_1 == 0 and a.offset_2 == 6:
                return [f"IN \"{name(a)}\" and IN \"{name(b)}\", where the first one's date is {sides[a.date_operator]} the second one's"]
            return [f"NOT READ: \"{name(a)}\" and \"{name(b)}\" with their dates compared ({a.date_operator}, {a.offset_1}, {a.offset_2})"]
        out = []
        for j in dated:
            if j.date_operator not in sides or j.offset_2 != 6 or (j.offset_1 and j.offset_1_unit not in UNITS):
                out.append(f"NOT READ: a date comparison with \"{name(j)}\" ({j.date_operator}, {j.offset_1}, {j.offset_2})")
            else:
                shift = "" if not j.offset_1 else f" plus {j.offset_1} {UNITS[j.offset_1_unit]}" if j.offset_1 > 0 else f" minus {-j.offset_1} {UNITS[j.offset_1_unit]}"
                out.append(f"IN \"{name(j)}\", where this date is {sides[j.date_operator]} that one{shift}")
        return out
    if len(r.joins) > 2 and dated:
        return [f"NOT READ: a date comparison among {len(r.joins)} joined reports"]
    return [say_join(j, name(j), len(r.joins)) for j in r.joins]


UNITS = {0: "months", 1: "weeks", 2: "days", 3: "hours", 4: "years"}


def say_join(j: Join, title: str, one_of: int) -> str:
    """A join on its own."""
    if j.date_operator != NONE and j.kind in (0, 1):
        units = UNITS
        if j.date_operator == 4 and {j.offset_1_unit, j.offset_2_unit} <= set(units):
            end = lambda n, unit: "that same day" if n == 0 else f"{abs(n)} {units[unit]} {'before' if n > 0 else 'after'} it"
            return ("IN" if j.kind == 0 else "NOT IN") + f" \"{title}\", where this date is from {end(j.offset_2, j.offset_2_unit)} to {end(j.offset_1, j.offset_1_unit)}"
        words = {v: k for k, v in AGAINST.items()}.get(j.date_operator)
        if words is None or j.offset_2 != 6:
            return f"NOT READ: a date comparison with \"{title}\" ({j.date_operator}, {j.offset_1}, {j.offset_2})"
        if j.offset_1 and j.offset_1_unit not in UNITS:
            return f"NOT READ: a date comparison with \"{title}\" in unit {j.offset_1_unit}"
        window = "" if not j.offset_1 else f" minus {j.offset_1} {UNITS[j.offset_1_unit]}" if j.offset_1 > 0 else f" plus {-j.offset_1} {UNITS[j.offset_1_unit]}"
        return ("IN" if j.kind == 0 else "NOT IN") + f" \"{title}\", where this date is {words} that one{window}"
    plain = {0: f"IN \"{title}\"", 1: f"NOT IN \"{title}\"", 2: f"IN \"{title}\" (any one of {one_of} is enough)", 3: f"IN \"{title}\", taking its earliest date",
             4: f"IN \"{title}\", taking its latest date", 7: f"IN \"{title}\" (at least {j.minimum_matches} of {one_of})",
             17: f"IN \"{title}\" (any one of {one_of} is enough), keeping its entries"}
    return plain.get(j.kind, f"NOT READ: join {j.kind} to \"{title}\"") if j.date_operator == NONE else f"NOT READ: join {j.kind} to \"{title}\" with a date comparison"


def build_order(file: RptFile) -> list[Report]:
    """Joined reports before the ones that use them. The read-back and the steps both count in this order."""
    by, order = {r.report_id: r for r in file.reports}, []

    def add(r: Report, trail: tuple = ()) -> None:
        if r not in order and r.report_id not in trail:
            for j in r.joins:
                if j.joined_report_id in by:
                    add(by[j.joined_report_id], trail + (r.report_id,))
            order.append(r)
    for r in file.reports:
        add(r)
    return order


def read_back(file: RptFile) -> str:
    by, out = {r.report_id: r.title for r in file.reports}, []
    for n, r in enumerate(build_order(file), 1):
        out.append(f"{n}. {r.title}   [{r.category.replace(';', ' / ')}]")
        out += [f"     - {say(c)}" for c in r.criteria]
        out += [f"     - {line}" for line in say_joins(r, by)]
        if not any(c.type_code == 1704 for c in r.criteria) and not r.joins:
            out.append("     - no registration type set: SystmOne's default applies")
    return "\n".join(out)


CHECKS = ["   1. Right-click each report you were told to run, choose Report Information, then Expand All Joins. Check it says the same as these steps.",
          "   2. Look at the count of each joined report, not only the last one. A whole QOF register, with no extra age or other limit on it, should be close to SystmOne's own figure.",
          "   3. Check three patients you know: one who should be in, one who shouldn't, and one on the edge.",
          "   4. Compare with a list you already trust, if there is one.",
          "   5. Ask a clinician to agree the question before anyone is contacted, treated or left out because of it.",
          "   Run it again just before you use it. Counts come from the copy of the data made overnight."]
BOXES = {1: "Registered for GMS", 16: "Applied for GMS", 2: "Privately registered", 4: "Temporary residents", 64: "Walk-in patients", 8: "Registered for another service", 32: "Patients without a registration type", 512: "Registered online service user"}
SIGNS = {0: "Equals", 4: "Between", 6: "Under", 7: "Over"}


def _type_day(part: str) -> str:
    """How to put one end of a date test into SystmOne, in the words its Relative Date Setup window uses."""
    b = part.split(";")
    if b[0] == "N":
        return f"type {(EPOCH + timedelta(milliseconds=int(b[1]))).strftime('%d/%m/%Y')}"
    n, setup, today = int(b[2]), "tick Relative and press Setup. ", date.today()
    if b[1] == "1" and n == 0:
        return setup + "In Presets choose \"The current date\" and press Ok. The page should then say \"today\""
    if part == "R;3;0;1;3;1;3;1;;-1;false;0":
        return setup + "In Presets choose \"Start of current financial year\" and press Ok. The page should then say \"1st of April, this year\""
    if part == "R;3;1;1;3;31;2;1;;-1;false;0":
        return setup + "In Presets choose \"End of current financial year\", use Preview to check it gives 31 March, and press Ok"
    if b[1] in ("1", "5") and n < 0 and b[9] == "-1":
        # SystmOne works out the gap from today by itself, so the person types a real date and it moves on from there
        back = 12 * today.year + today.month - 1 + n
        when = today + timedelta(days=n) if b[1] == "1" else date(back // 12, back % 12 + 1, min(today.day, monthrange(back // 12, back % 12 + 1)[1]))
        gap, moves = (f"{-n} days", "Daily") if b[1] == "1" else (f"{-n} months", "Daily (Exact Months)")
        return setup + f"In Advance choose \"{moves}\". As the Anchor date type the day exactly {gap} before the day you are doing this (on {today:%d/%m/%Y} that is {when:%d/%m/%Y}), and press Ok. The page should then say \"{_say_day(part)}\""
    return setup + f"Set it to {_say_day(part)}, and use Preview to check"


def _type_reading(c: Criterion) -> str:
    """The cluster, the comparison and the number, as the Numerics page wants them."""
    _, cluster, *numbers = c.parameters.split("~")
    sign = {4: "between", 6: "<", 7: ">", 8: "<=", 9: ">=", 10: "exists"}[c.operator]
    typed = " and ".join(n.removesuffix(".0") for n in numbers)
    return f"choose {cluster}, then choose \"{sign}\"" + (f" and type {typed}" if typed else "")


def _steps_for(r: Report) -> list[str]:
    """What to do on each page, in SystmOne's own words where we have seen them."""
    c, out = {x.type_code: x for x in r.criteria}, []
    dates = lambda x: {0: "On", 4: "Between", 6: "Before", 7: "After"}[x.operator] + ", then " + ", and ".join(_type_day(d) for d in x.parameters.split("~"))
    for kind, x in c.items():
        v = x.parameters.split("~")
        if kind == GAP:
            out.append(f"STILL TO AGREE: {v[0]}." + (f" It goes on {v[1]}." if len(v) > 1 else ""))
        elif kind == GROUP:
            out.append(("ONLY AT A HUB OR PCN UNIT: " if x.parameters == "not known" else "") + "Registration > Organisation Group: tick \"Organisation group\" and choose the group that holds your practices. If you don't see one, ask whoever looks after SystmOne at your unit.")
        elif kind == HAND:
            out.append(f"{v[0]}: {v[1]}.")
        elif kind in (1106, 1107, 1108):
            line = f"Clinical > Coded Entries: tick \"Code in a cluster\" and choose {v[1]}."
            line += {1106: "", 1107: " Tick \"Only report on the most recent match\".", 1108: " Tick \"Only report on the earliest match\"."}[kind]
            line += " Tick \"Only report on new episodes\"." if v[0] == "true" else ""
            line += f" Tick \"Without having a more recent\" and choose {c[1109].parameters.split('~')[1]}." if 1109 in c else ""
            out.append(line)
        elif kind == 1401:
            out.append(f"Clinical > Event Dates: tick \"Event date\", choose {dates(x)}.")
        elif kind == 1710:
            out.append(f"Registration > Registration Status: tick \"Registration date\", choose {dates(x)}.")
        elif kind == 1503:
            out.append(f"Demographics > Age: tick \"Date of birth\", choose {dates(x)}.")
        elif kind in (1501, 1510):
            box = {1501: "Current age", 1510: "Age at event"}[kind]
            out.append(f"Demographics > Age: tick \"{box}\", choose {SIGNS[x.operator]}, type {' and '.join(v[:2] if x.operator == 4 else v[:1])}, choose Years." + (f" (SystmOne's \"Over {v[0]}\" includes people who are {v[0]}.)" if x.operator == 7 else ""))
        elif kind == 1502:
            out.append("Demographics > Sex: tick only " + ", ".join({"F": "Female", "M": "Male", "I": "Indeterminate", "U": "Unspecified/Unknown"}[s] for s in v) + ".")
        elif kind == 1704:
            n = int(x.parameters)
            if n == ANY_PATIENT:
                out.append("Registration > Registration Type: tick every box except \"Registered online service user\".")
            else:
                out.append("Registration > Registration Type: tick only " + ", ".join(f"\"{BOXES[b]}\"" for b in BOXES if n & b) + "." + (" Untick \"Applied for GMS\", which starts ticked." if not n & 16 else ""))
        elif kind == 1709:
            out.append("Registration > Registration Status: tick only " + ", ".join(f"\"{k.capitalize()}\"" for k, b in STATUS.items() if int(x.parameters) & b) + ".")
        elif kind == 1302 and len(v) == 3:
            out.append(f"Clinical > Blood Pressure: tick \"BP reading\", choose {'>' if x.operator == 7 else '<'} and type {v[1]}/{v[2]}." + (" Tick \"Report on latest reading\"." if v[0] == "true" else ""))
        elif kind == 1404:
            out.append(f"Clinical > Event Counts: tick \"Matching event count\", choose > and type {v[0]}. That means more than {v[0]} matching entries.")
        elif kind in (1005, 1006):
            out.append(f"Clinical > Numerics: tick \"Numeric reading in Read code cluster\", {_type_reading(x)}." + (" Tick \"Only report on the most recent reading\"." if kind == 1006 else "") + (f" Tick \"Without having a more recent numeric reading in Read code cluster\", {_type_reading(c[1007])}." if 1007 in c else ""))
        elif kind not in (1109, 1004, 1007, 1105):
            page = "Blood Pressure" if kind == 1302 else "Numerics" if kind < 1100 else "Coded Entries"
            also = "".join(f", {say(c[k])}" for k in (1004, 1007, 1105) if k in c and (k == 1105) == (kind > 1100))
            out.append(f"Clinical > {page}: set it to \"{say(x)}{also}\".")
    return out


def _join_steps(r: Report, name: dict) -> list[str]:
    if not r.joins:
        return []
    js = r.joins; said = [name[j.joined_report_id] for j in js]; dated = [j for j in js if j.date_operator != NONE]
    if len(js) == 1:
        j, sides = js[0], {v: k for k, v in AGAINST.items()}
        line = f"Report Joining > Join to one report: press Select report and choose {said[0]}. "
        if j.kind == 1:
            return [line + "Press the button \"Only report on patients not found in the joined report\"."]
        if j.kind in (3, 4):
            return [line + f"Choose \"Report on the {'earliest' if j.kind == 3 else 'latest'} event date in the joined report\"."]
        if not dated:
            return [line + "Leave it on \"Only report on patients found in the joined report\"."]
        if j.date_operator == 4:
            return [line + f"Choose \"Compare clinical event dates\", then X between Y - {j.offset_2} days and Y + {-j.offset_1} days."]
        same = {"same day as": "on"}.get(sides[j.date_operator], sides[j.date_operator])
        return [line + f"Choose \"Compare clinical event dates\", then X {same} Y" + ("." if not j.offset_1 else f" {'-' if j.offset_1 > 0 else '+'} {abs(j.offset_1)} days.")]
    if any(j.kind == 17 for j in js):
        return ["Report Joining: this joins reports with \"or\" and keeps their dates. The Create Report window has no way to make that. Copy the original report in SystmOne instead."]
    if len(js) == 2:
        line = f"Report Joining > Join to two reports: report one is {said[0]}, report two is {said[1]}. "
        both, kinds = "Press the button \"Report on patients found in both the joined reports\". The page starts on \"either\", so don't skip this.", [j.kind for j in js]
        if dated:
            return [line + both + " Then compare the event dates: " + "; ".join(say_joins(r, name)) + "."]
        return [line + {(0, 0): both, (2, 2): "Leave it on \"Report on patients found in either (or both) of the joined reports\".", (0, 1): "Press the button \"Report on patients found in report one, but not in report two\". The page starts on \"either\", so don't skip this.",
                        (1, 0): "Press the button \"Report on patients found in report two and not in report one\". The page starts on \"either\", so don't skip this.", (1, 1): "Press the button \"Report on patients not found in either of the joined reports\". The page starts on \"either\", so don't skip this."}[tuple(kinds)]]
    how = {0: "to report on patients found in all of the joined reports", 1: "to report on patients not found in any of the joined reports", 2: "to report on patients found in any of the joined reports", 7: f"to report on patients found in at least {js[0].minimum_matches} of the joined reports"}[js[0].kind]
    return [f"Report Joining > Join to more than two reports: add {', '.join(said)}. Choose {how}."]


def by_hand(file: RptFile) -> str:
    """The same reports as steps to follow in SystmOne: joined reports first, because a report can only join to one that exists."""
    order = build_order(file)
    name = {r.report_id: f"\"{r.title}\" (report {n})" for n, r in enumerate(order, 1)}
    category, _, sub = file.reports[0].category.partition(";")
    group = {c.parameters for r in order for c in r.criteria if c.type_code == GROUP}
    if "not known" in group:
        out = ["First, which SystmOne is this? In a GP practice's own unit, skip every line marked ONLY AT A HUB OR PCN UNIT. In a hub or PCN unit, do that line on every report, the joined ones too: without it a report finds nobody, and one that should leave people out leaves out nobody.", ""]
    elif group:
        out = ["These are for a hub or PCN unit. Every report has the organisation group set on it, the joined ones too. Don't skip it on any: without it a report finds nobody, and one that should leave people out leaves out nobody.", ""]
    else:
        out = ["These are for a GP practice's own SystmOne unit. At a hub or PCN unit every report also needs Registration > Organisation Group, the joined ones too. Without it a report finds nobody, and one that should leave people out leaves out nobody.", ""]
    out += [f"In Clinical Reporting, press New for each report. Build them in this order. Put them all in the category \"{category}\"" + (f", sub category \"{sub}\"." if sub else ".")]
    out.append("After typing a number or a date, click in another box before you press Ok, and check that it still shows what you typed.")
    for n, r in enumerate(order, 1):
        out += ["", f"Report {n} of {len(order)}", f"   Name: {r.title}"]
        gap = any(c.type_code == GAP for c in r.criteria)
        out += ["   Don't build this one until the gap below is settled."] if gap else []
        out += [f"   - {line}" for line in _steps_for(r) + _join_steps(r, name)] + ["   - Press Ok."]
    used = {j.joined_report_id for r in file.reports for j in r.joins}
    last = ", ".join(name[r.report_id] for r in order if r.report_id not in used)
    waiting = any(c.type_code == GAP for r in order for c in r.criteria)
    out += ["", f"Don't run {last} until every gap is settled: the number would look right and be wrong." if waiting else f"Then run: {last}. Select it and press \"Run the selected report(s)\" above the list, then Refresh until a count shows. To see who is in it, press \"Show the patients in the selected report\".", "", "Before anyone uses the list", *CHECKS]
    taken_out = [name[j.joined_report_id] for r in order for j in r.joins if j.kind == 1]
    if taken_out:
        out.append(f"   These are used to leave people out: {', '.join(dict.fromkeys(taken_out))}. If one finds nobody, or far fewer than you'd expect, stop and check it: people who should be left out are still in.")
    return "\n".join(out)


def check(plan: RptFile, built: RptFile) -> tuple[str, bool]:
    """The reports in a file, against the plan. Report by report, by title, in plain English."""
    ours, theirs = {r.report_id: r.title for r in plan.reports}, {r.report_id: r.title for r in built.reports}
    found, out, good = {r.title: r for r in built.reports}, [], True
    for r in plan.reports:
        if r.title not in found:
            out.append(f"MISSING    {r.title}")
            good = False
            continue
        b = found[r.title]
        want, got = [say(c) for c in r.criteria] + say_joins(r, ours), [say(c) for c in b.criteria] + say_joins(b, theirs)
        same = sorted(want) == sorted(got)
        good &= same
        out.append(f"{'the same ' if same else 'DIFFERENT'}  {r.title}")
        out += [f"             the plan says: {x}" for x in want if x not in got] + [f"             the file says: {x}" for x in got if x not in want]
    extra = len(set(found) - {r.title for r in plan.reports})
    if extra:
        out.append(f"({extra} other reports in the file are not in the plan)")
    return "\n".join(out), good


def main(args: list[str]) -> int:
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if args == ["--registers"]:
        for name, r in library().get("registers", {}).items():
            print(f"{name:14} {r['says']}")
        return 0
    if len(args) == 2 and args[0] == "--read":
        print(read_back(rptfile.load(args[1])))
        return 0
    if len(args) == 3 and args[0] == "--check":
        try:
            said, good = check(build(json.loads(Path(args[1]).read_text(encoding="utf-8-sig"))), rptfile.load(args[2]))
        except (PlanError, rptfile.RptError, json.JSONDecodeError) as problem:
            print(f"Not checked: {problem}", file=sys.stderr)
            return 1
        print(said + ("\n\nEverything matches the plan." if good else "\n\nPut the differences right before anyone uses these."))
        return 0 if good else 1
    steps = len(args) in (2, 3) and args[0] == "--by-hand"
    if steps:
        args = args[1:]
    if len(args) not in (1, 2) or args[0].startswith("-"):
        print(__doc__)
        return 2
    try:
        plan = json.loads(Path(args[0]).read_text(encoding="utf-8-sig"))      # Windows editors often add a mark at the start
        file = build(plan)
        missing = gaps(file)
        if missing and len(args) == 2 and not steps:
            raise PlanError("An .rpt can't hold these, so use --by-hand: " + "; ".join(missing))
        raw = b"" if missing else rptfile.dumps(file)
        if raw and rptfile.dumps(rptfile.loads(raw)) != raw:
            raise PlanError("The file did not read back the same. Nothing was written")
    except (PlanError, rptfile.RptError, json.JSONDecodeError) as problem:
        print(f"Not built: {problem}", file=sys.stderr)
        return 1
    lines = [f"Question: {plan['question']}"] + ([f"Basis: {plan['basis']}"] if plan.get("basis") else []) + [f"Assumed: {a}" for a in plan.get("assumptions", [])]
    said = "\n".join(lines) + "\n\n" + (by_hand(file) if steps else read_back(file))
    if steps and len(args) == 2:
        Path(args[1]).write_text(said + "\n", encoding="utf-8-sig")      # the mark at the start lets Notepad show it properly
        print(f"Written: {args[1]} ({len(file.reports)} reports to build)")
        return 0
    print(said)
    if len(args) == 2:
        Path(args[1]).write_bytes(raw)
        print(f"\nWritten: {args[1]} ({len(file.reports)} reports, {len(raw):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
