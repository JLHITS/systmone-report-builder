"""Every ready-made register, compared with the national rule on made-up patients.

RULES is written from the numbered rules and field tables in the QOF v51 documents, not from registers.json, so a slip in
one shows up against the other. `find` follows SystmOne's behaviour as references/joins.md and how-reports-behave.md give it.
This checks the logic. It says nothing about which codes a cluster holds, or about counts at a real unit.
"""
import random
import sys
import unittest
import zlib
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import s1build  # noqa: E402

TODAY = date(2027, 1, 1)
START = date(2026, 4, 1)                 # the quality service start date
DAY = timedelta(days=1)
LOWER_LIMIT = "LLAB LLAC LLAI LLAO LLAP LLBA LLBC LLBO LLMWA LLMWBA LLMWBC LLOA".split()
OTHER_ETHNIC = "LLMO LLOO LLWB LLWGT LLWI LLWO".split()
ETHNIC = ["ETHA" + x for x in LOWER_LIMIT + OTHER_ETHNIC] + ["ETHNICITYND"]
SAME = {"CKD2": "CKD1AND2", "OST": "OSTEO", "PC1": "PALCARE", "DXAT": "DXA2"}            # SystmOne's second names
COMBINED = {"ETHJOURLAT": ETHNIC, "ETHJOURBAMELAT": ["ETHA" + x for x in LOWER_LIMIT]}   # SystmOne's combined clusters


def months(n, day=TODAY):
    y, m = divmod(day.year * 12 + day.month - 1 - n, 12)
    last = (date(y + (m == 11), (m + 1) % 12 + 1, 1) - DAY).day
    return date(y, m + 1, min(day.day, last))


class Patient:
    def __init__(self, born, sex, events):
        self.born, self.sex, self.events = born, sex, events           # events: {cluster: [(date, value, first or new episode)]}

    @property
    def age(self):
        return TODAY.year - self.born.year - ((TODAY.month, TODAY.day) < (self.born.month, self.born.day))

    def age_in_months(self, day):
        return (day.year - self.born.year) * 12 + day.month - self.born.month - (day.day < self.born.day)

    def all(self, name):
        name = SAME.get(name, name)
        return [e for n in COMBINED.get(name, [name]) for e in self.events.get(n, [])]


# ---- what the definition finds --------------------------------------------------------------------------------------------

def _day(v):
    return TODAY if v == "today" else date.fromisoformat(v) if isinstance(v, str) else months(v["months ago"])


def _in_date(c, d):
    if "after" in c:
        return d > _day(c["after"])
    if "before" in c:
        return d < _day(c["before"])
    return _day(c["between"][0]) <= d <= _day(c["between"][1])


COMPARE = {"at least": lambda a, b: a >= b, "at most": lambda a, b: a <= b, "under": lambda a, b: a < b, "over": lambda a, b: a > b}
AGAINST = {"same day as": lambda a, b: a == b, "before": lambda a, b: a < b, "after": lambda a, b: a > b,
           "on or after": lambda a, b: a >= b, "on or before": lambda a, b: a <= b}


def find(reports, key, p, seen):
    """(found, dates of the events that made it so)"""
    if key in seen:
        return seen[key]
    spec = reports[key]
    ok, dates, clinical, left = True, [], False, []
    for c in spec.get("where", []):
        what = c["ask"]
        if what == "age":
            ok &= c["between"][0] <= p.age <= c["between"][1] if "between" in c else p.age >= c["from"]
        elif what == "sex":
            ok &= p.sex == c["is"]
        elif what == "born":
            ok &= _in_date(c, p.born)
        elif what in ("cluster", "reading"):
            clinical = True
            hits = p.all(c.get("name") or c["cluster"])
            if what == "reading":
                hits = [e for e in hits if e[1] is not None]
            if c.get("new episodes"):
                hits = [e for e in hits if e[2]]
            if hits and c["which"] != "any":
                pick = (max if c["which"] == "latest" else min)(e[0] for e in hits)
                hits = [e for e in hits if e[0] == pick]
            dates = [e[0] for e in hits if what == "cluster" or COMPARE[c["is"]](e[1], c["value"])]
        else:
            left.append(c)
    for c in left:                       # these say more about the clinical thing, once it has been picked
        if c["ask"] == "no later cluster":
            dates = [d for d in dates if not any(e[0] > d for e in p.all(c["name"]))]
        elif c["ask"] == "date":
            dates = [d for d in dates if _in_date(c, d)]
        else:
            raise AssertionError(f"this test doesn't know {c['ask']}")
    join = spec.get("join", {})
    many = lambda v: v if isinstance(v, list) else [v]
    found = lambda k: find(reports, k, p, seen)
    for how, v in join.items():
        if how == "in all":
            ok &= all(found(k)[0] for k in many(v))
        elif how == "not in":
            ok &= not any(found(k)[0] for k in many(v))
        elif how == "in any":
            ok &= any(found(k)[0] for k in v)
        elif how == "in at least":
            ok &= sum(found(k)[0] for k in v) >= join["number"]
        elif how == "dated":
            for d in many(v):
                (words, other), = d.items()
                there, others = found(other)
                dates = [x for x in dates if there and any(AGAINST[words](x, y) for y in others)]
        elif how != "number":
            raise AssertionError(f"this test doesn't know {how}")
    ok = bool(ok and (dates or not clinical))
    seen[key] = ok, dates if ok else []
    return seen[key]


# ---- what the national rule says ------------------------------------------------------------------------------------------

def dates(p, name, after=date.min, upto=TODAY):
    return [d for d, _, _ in p.events.get(name, []) if after < d <= upto]


def latest(p, name, **k):
    return max(dates(p, name, **k), default=None)


def ever(p, *names):
    return any(dates(p, n) for n in names)


def unresolved(p, name, resolved):
    last = latest(p, name)
    return last is not None and not dates(p, resolved, after=last)


def ckd(p):
    last = latest(p, "CKD")
    return p.age >= 18 and last is not None and not dates(p, "CKD1AND2", after=last) and not dates(p, "CKDRES", after=last)


def asthma(p):
    return p.age >= 5 and unresolved(p, "AST", "ASTRES") and bool(dates(p, "ASTTRT", after=months(12)))


def episode(p, name):
    return max((d for d, _, new in p.events.get(name, []) if new), default=None)


def copd_dates(p):
    return dates(p, "COPDDIAG") + dates(p, "COPDPROC", after=months(24))


def copd(p):                              # the COPD document: an eligible code strictly after the latest resolved code
    return any(d > (latest(p, "COPDRES") or date.min) for d in copd_dates(p))


def copd_smoking(p):                      # the smoking document: no resolved code after the latest eligible code
    return bool(copd_dates(p)) and not dates(p, "COPDRES", after=max(copd_dates(p)))


def lower_limit(p):
    last = lambda names: max((d for n in names for d in dates(p, n)), default=None)
    low = last(["ETHA" + x for x in LOWER_LIMIT])
    return low is not None and low == last(ETHNIC)


def bmi(p, code, value, lower):
    values = [v for d, v, _ in p.events.get("BMIVAL", []) if v is not None and d > months(12)]
    return bool(dates(p, code, after=months(12))) or any(v >= value for v in values) or lower_limit(p) and any(v >= lower for v in values)


def last_value(p, name):
    within = [e for e in p.events.get(name, []) if e[1] is not None and e[0] > months(12)]
    return [v for d, v, _ in within if d == max(e[0] for e in within)]


def blood_fats(p):
    return (any(dates(p, n, after=months(6)) for n in ("STAT", "BEMPACID", "EZETIMIBE", "INCLISIRAN", "PCSK9I"))
            or any(v >= 4.1 for v in last_value(p, "LDLCCHOL")) or any(v >= 1.7 for v in last_value(p, "TRIGLYC"))
            or any(v < {"male": 1.0, "female": 1.3}.get(p.sex, 0) for v in last_value(p, "HDLCCHOL")))


def four_of_five(p):
    a, h, f, s, d = (ever(p, "ASCVD"), unresolved(p, "HYP", "HYPRES"), blood_fats(p), ever(p, "OBSLPAPNOEA"), unresolved(p, "DMTYPE2", "DMRES"))
    return h and f and s and d or a and f and s and d or a and h and s and d or a and h and f and d or a and h and f and s


PRE_DIABETES = ("NDH", "PRD", "IGT")


def pre_diabetes(p):
    if not (ever(p, "GESTDIAB") or p.age >= 18 and ever(p, *PRE_DIABETES)):
        return False
    if not ever(p, "DM") or dates(p, "DMRES", after=latest(p, "DM")):
        return True
    coded = [d for n in (*PRE_DIABETES, "GESTDIAB") for d in dates(p, n)]
    for d in coded:
        if d >= START:                    # rule 4: not preceded by diabetes that is still unresolved
            before = latest(p, "DM", upto=d)
            if before is None or dates(p, "DMRES", after=before):
                return True
    before = latest(p, "DM", upto=START)  # rule 5: recorded before the year, and no unresolved diabetes when it began
    return any(d < START for d in coded) and (before is None or bool(dates(p, "DMRES", after=before)))


def turned(p, *ages):                     # had this birthday in the service year. Ages in months
    end = date(2027, 3, 31)
    return any(p.age_in_months(date(2026, 3, 31)) < a <= p.age_in_months(end) for a in ages)


VASCULAR = ("CHD", "STRK", "TIA")
RULES = {
    "AFIB_REG": lambda p: unresolved(p, "AFIB", "AFIBRES"),
    "AST_REG": asthma,
    "CAN_REG": lambda p: (episode(p, "CAN") or date.min) >= date(2003, 4, 1),
    "CD_REG": lambda p: ever(p, *VASCULAR),
    "CHD_REG": lambda p: ever(p, "CHD"),
    "CHOL_REG": lambda p: ever(p, "PAD", *VASCULAR) or ckd(p),
    "CHOL2_REG": lambda p: ever(p, "PAD", *VASCULAR),
    "CKD_REG": ckd,
    "COPD_REG": copd,
    "CS_REG": lambda p: p.sex == "female" and not (p.age < 25 or p.age > 64),
    "DEM_REG": lambda p: ever(p, "DEM"),
    "DEP1_REG": lambda p: p.age >= 18 and (episode(p, "DEPR") or date.min) >= date(2006, 4, 1) and not dates(p, "DEPRES", after=episode(p, "DEPR")),
    "DM_REG": lambda p: p.age >= 17 and unresolved(p, "DM", "DMRES"),
    "EPIL_REG": lambda p: p.age >= 18 and unresolved(p, "EPIL", "EPILRES") and bool(dates(p, "EPILDRUG", after=months(6))),
    "HF1_REG": lambda p: unresolved(p, "HF", "HFRES"),
    "HF3_REG": lambda p: unresolved(p, "HF", "HFRES") and ever(p, "REDEJCFRAC"),
    "HYP_REG": lambda p: unresolved(p, "HYP", "HYPRES"),
    "LD5_REG": lambda p: ever(p, "LD") and not dates(p, "LDREM", after=latest(p, "LD") - DAY),
    "MH1_REG": lambda p: ever(p, "MH"),
    "NDH_REG": pre_diabetes,
    "OBES_REG": lambda p: p.age >= 18 and bmi(p, "BMI30", 30, 27.5),
    "OBES2_REG": lambda p: p.age >= 18 and bmi(p, "BMI35", 35, 32.5) and four_of_five(p),
    "OSTEO1_REG": lambda p: 50 <= p.age <= 74 and bool(dates(p, "FF", after=date(2012, 3, 31))) and ever(p, "OSTEO")
        and (ever(p, "DXA") or any(v is not None and v <= -2.5 for _, v, _ in p.events.get("DXA2", []))),
    "OSTEO2_REG": lambda p: p.age >= 75 and bool(dates(p, "FF", after=date(2014, 3, 31))) and ever(p, "OSTEO"),
    "PAD_REG": lambda p: ever(p, "PAD"),
    "PALCARE_REG": lambda p: bool(dates(p, "PALCARE", after=date(2008, 3, 31))) and not dates(p, "PALCARENI", after=latest(p, "PALCARE")),
    "RA_REG": lambda p: p.age >= 16 and ever(p, "RARTH"),
    "SMOK1_REG": lambda p: ever(p, "PAD", "MH", *VASCULAR) or unresolved(p, "HYP", "HYPRES") or p.age >= 17 and unresolved(p, "DM", "DMRES")
        or copd_smoking(p) or asthma(p) or ckd(p),
    "SMOK2_REG": lambda p: p.age >= 15,
    "STIA_REG": lambda p: ever(p, "STRK", "TIA"),
    "VICC001": lambda p: 8 <= p.age_in_months(date(2027, 3, 31)) < 20,
    "VICC002": lambda p: turned(p, 18),
    "VICC003": lambda p: turned(p, 60),
    "VICC004": lambda p: turned(p, 960, 972),
}

# ---- made-up patients, crowded around the cut-offs ------------------------------------------------------------------------

VALUES = {"BMIVAL": (27.4, 27.5, 29.9, 30, 32.4, 32.5, 34.9, 35), "LDLCCHOL": (4.0, 4.1), "TRIGLYC": (1.6, 1.7), "HDLCCHOL": (0.9, 1.0, 1.2, 1.3), "DXA2": (-2.6, -2.5, -2.4)}
AGES = (4, 5, 14, 15, 16, 17, 18, 24, 25, 49, 50, 64, 65, 74, 75)
BIRTHDAYS = [date(*d) + n * DAY for d in ((2025, 8, 1), (2026, 8, 1), (2024, 10, 1), (2025, 10, 1), (2021, 4, 1), (2022, 4, 1), (1945, 4, 1), (1947, 4, 1)) for n in (-1, 0, 1)]


def national(name):
    return COMBINED.get(name, [SAME.get(name, name)])


def edges(specs):
    """The days at either side of every cut-off this register uses, and some in between."""
    cuts = [TODAY, START] + [_day(c["after"]) for r in specs for c in r.get("where", []) if c["ask"] == "date"]
    return [c + n * DAY for c in cuts for n in (-20, -1, 0, 1, 20) if c + n * DAY <= TODAY]


def one_way_on(reports, key, rng):
    """The clusters on one route on to the register. Otherwise, where any of ten things will do, one hides a mistake in another."""
    spec = reports[key]
    names = {n for c in spec.get("where", []) for n in ([c.get("name") or c["cluster"]] if c["ask"] in ("cluster", "reading") else [])}
    for how, v in spec.get("join", {}).items():
        if how in ("in any", "in at least"):
            v = rng.sample(v, spec["join"].get("number", 1))
        if how == "dated":
            v = list(v.values())
        if how not in ("not in", "number"):
            for k in v if isinstance(v, list) else [v]:
                names |= one_way_on(reports, k, rng)
    return names


def made_up(reports, names, near, rng, n):
    chance = dict.fromkeys(names, (.15, .5, .8)[n % 3])
    if n % 4:
        wanted = {x for w in one_way_on(reports, "main", rng) for x in rng.sample(national(w), 1)}
        chance = {x: .95 if x in wanted else .1 if x in VALUES or len(names) > 12 else .25 for x in names}
    born = rng.choice(BIRTHDAYS) if rng.random() < (.1 if names else .5) else date(TODAY.year - rng.choice(AGES), 1, 1) + rng.choice((0, 1)) * DAY
    events = {}
    for x in names:
        if rng.random() < chance[x]:
            events[x] = [(rng.choice(near) if rng.random() < .7 else START + rng.randrange(275) * DAY,
                          rng.choice(VALUES[x]) if x in VALUES and rng.random() < .95 else None, rng.random() < .6) for _ in range(rng.choice((1, 1, 2, 3)))]
    return Patient(born, rng.choice(("female", "male", "unknown")), events)


def clusters(reports):
    asked = {c.get("name") or c.get("cluster") for r in reports for c in r.get("where", [])} - {None}
    return sorted({n for a in asked for n in national(a)})


def returned_diabetes(p):
    """The one case NDH_REG leaves out on purpose: diabetes that was resolved and has come back."""
    coded = dates(p, "DM")
    return unresolved(p, "DM", "DMRES") and any(min(coded) < d <= max(coded) for d in dates(p, "DMRES"))


class Registers(unittest.TestCase):
    def test_every_national_register_has_a_rule_here(self):
        self.assertEqual(set(RULES), set(s1build.library()["registers"]) - {"CURRENT_SMOKER"})

    def test_each_finds_the_patients_the_national_rule_finds(self):
        for name, rule in RULES.items():
            with self.subTest(name):
                specs = s1build.library()["registers"][name]["reports"]
                reports, names, near, rng, sizes = {r["key"]: r for r in specs}, clusters(specs), edges(specs), random.Random(zlib.crc32(name.encode())), [0, 0]
                for n in range(6000 if len(names) > 12 else 3000):
                    p = made_up(reports, names, near, rng, n)
                    ours, theirs = find(reports, "main", p, {})[0], bool(rule(p))
                    sizes[theirs] += 1
                    if name == "NDH_REG" and theirs and not ours and returned_diabetes(p):
                        continue
                    self.assertEqual(ours, theirs, f"{name}: born {p.born}, {p.sex}, {p.events}")
                self.assertGreater(min(sizes), 30, f"{name}: too few patients on one side to mean much, {sizes}")

    def test_combined_ethnicity_follows_the_rule(self):
        self.assertEqual(len(ETHNIC), 19)
        self.assertEqual(len(LOWER_LIMIT), 12)
        listed = {line.split("\t")[1].removesuffix("_COD") for line in s1build.CLUSTERS.read_text(encoding="utf-8").splitlines()
                    if line.startswith("CGPCETH")}
        self.assertEqual(listed, set(ETHNIC))


if __name__ == "__main__":
    unittest.main()
