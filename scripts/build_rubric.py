#!/usr/bin/env python3
"""Build and check THE Official Watch-A-Long Rubric.

    python scripts/build_rubric.py          # validate rubric.yaml, rebuild RUBRIC.md + rubric.json
    python scripts/build_rubric.py --check  # validate, and fail if the built files or printables are out of date (CI)

The printables (Couch Card + Cheat Sheet) have their own builder, since it needs Chrome:
    python scripts/build_printable.py

Needs: pip install pyyaml jsonschema
"""
import hashlib
import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
RUBRIC_YAML = ROOT / "rubric" / "rubric.yaml"
SCHEMA = ROOT / "schema" / "rubric.schema.json"
HISTORY = ROOT / "rubric" / "history" / "scoring.yaml"
CHANGELOG = ROOT / "CHANGELOG.md"
OUT_MD = ROOT / "rubric" / "RUBRIC.md"
OUT_JSON = ROOT / "rubric" / "rubric.json"
PRINTABLES = ROOT / "printables"
REACTIONS = ("corrosive", "cozy")  # the Cringe Factor's two directions, as each level names them


class RubricError(Exception):
    pass


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def validate(rubric):
    problems = [f"{'/'.join(map(str, e.path)) or '(top)'}: {e.message}"
                for e in Draft202012Validator(load_yaml_json(SCHEMA)).iter_errors(rubric)]
    if problems:
        raise RubricError("rubric.yaml doesn't match the schema:\n  - " + "\n  - ".join(problems))

    def unique(kind, ids):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            problems.append(f"duplicate {kind} ids: {', '.join(dupes)}")

    unique("category", [c["id"] for c in rubric["categories"]])
    unique("violation", [v["id"] for v in rubric["chaos"]["violations"]])
    unique("judge note", [n["id"] for n in rubric["judge_notes"]])
    unique("vibes", [q["id"] for q in rubric["vibes"]["questions"]])

    scale = rubric["scale"]
    expected = scale["min"]
    for band in scale["bands"]:
        lo, hi = band["range"]
        if lo != expected or hi < lo:
            problems.append(f"scale bands must run from {scale['min']} to {scale['max']} with no gaps "
                            f"(problem at {band['range']})")
            break
        expected = hi + 1
    else:
        if expected - 1 != scale["max"]:
            problems.append(f"scale bands stop at {expected - 1}, but the scale max is {scale['max']}")

    for c in rubric["categories"]:
        if len(c["bands"]) != len(scale["bands"]):
            problems.append(f"category {c['id']} has {len(c['bands'])} band descriptions; "
                            f"the scale has {len(scale['bands'])} bands")

    tax = rubric.get("tinsel_tax")
    if tax:
        if tax["category"] not in [c["id"] for c in rubric["categories"]]:
            problems.append(f"the Tinsel Tax is based on '{tax['category']}', which isn't a category")
        taxed = [r["score"] for r in tax["rates"]]
        unique("Tinsel Tax score", [str(s) for s in taxed])
        for s in taxed:
            if not scale["min"] <= s <= scale["max"]:
                problems.append(f"the Tinsel Tax has a rate for {s}, which isn't on the {scale['min']}–{scale['max']} scale")
        if scale["max"] in taxed:
            problems.append(f"a {scale['max']} can't be taxed, or nobody could reach the max score")

    cf = rubric.get("cringe_factor")
    if cf:
        levels = [lvl["level"] for lvl in cf["levels"]]
        if levels != list(range(len(levels))):
            problems.append("the Cringe Factor's levels must run 0, 1, 2… in order, with no gaps")
        dirs = [d["id"] for d in cf["directions"]]
        if sorted(dirs) != list(REACTIONS):
            problems.append(f"the Cringe Factor's directions must be {' and '.join(REACTIONS)}")
        unique("Cringe Factor direction", dirs + [cf["split"]["id"]])
        for lvl in cf["levels"]:
            named = [d for d in REACTIONS if d in lvl]
            if lvl["level"] == 0 and named:
                problems.append("Cringe Factor level 0 means nobody flinched, so it can't go either way")
            if lvl["level"] > 0 and len(named) != len(REACTIONS):
                problems.append(f"Cringe Factor level {lvl['level']} needs a reaction for both "
                                f"{' and '.join(REACTIONS)}")
        for t in cf["trophies"]:
            if t["direction"] not in dirs:
                problems.append(f"{t['name']} goes to '{t['direction']}', which isn't a Cringe Factor direction")

    final_max = totals(rubric)["final_max"]
    mins = [v["min"] for v in rubric["verdicts"]]
    if mins != sorted(mins, reverse=True) or len(set(mins)) != len(mins):
        problems.append("verdicts must be listed highest first, each with a lower min than the one above")
    if mins[-1] != 0:
        problems.append("the last verdict must have min: 0, so every score gets a verdict")
    if mins[0] > final_max:
        problems.append(f"the top verdict needs {mins[0]}, but the most anyone can score is {final_max}")

    changelog = CHANGELOG.read_text(encoding="utf-8") if CHANGELOG.exists() else ""
    if f"## [{rubric['version']}]" not in changelog:
        problems.append(f"CHANGELOG.md has no '## [{rubric['version']}]' entry")

    history = load_yaml(HISTORY)["versions"]
    if rubric["version"] in history:
        problems.append(f"version {rubric['version']} is already in rubric/history/scoring.yaml; bump the version")
    for ver, rules in history.items():
        t = rules.get("tiers", {})
        if not (t.get("classic", 0) > t.get("wait", 0) > t.get("background", 0) > 0 and rules.get("final_max", 0) >= t.get("classic", 0)):
            problems.append(f"history version {ver} has tiers that don't add up")

    if problems:
        raise RubricError("rubric.yaml has problems:\n  - " + "\n  - ".join(problems))


def load_yaml_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def totals(rubric):
    base_max = len(rubric["categories"]) * rubric["scale"]["max"]
    return {"base_max": base_max, "chaos_max": rubric["chaos"]["cap"], "final_max": base_max + rubric["chaos"]["cap"]}


def band_label(band):
    lo, hi = band["range"]
    return f"{lo}–{hi}"


def tax_free(rubric):
    """The scores that pay no Tinsel Tax, as a label like '4–10'."""
    tax, scale = rubric["tinsel_tax"], rubric["scale"]
    free = [s for s in range(scale["min"], scale["max"] + 1) if s not in {r["score"] for r in tax["rates"]}]
    runs, start = [], free[0]
    for a, b in zip(free, free[1:] + [None]):
        if b != a + 1:
            runs.append(f"{start}" if start == a else f"{start}–{a}")
            start = b
    return ", ".join(runs)


def tax_lines(rubric):
    """The Tinsel Tax section of RUBRIC.md."""
    tax = rubric["tinsel_tax"]
    cat = next(c for c in rubric["categories"] if c["id"] == tax["category"])
    out = [f"## {tax['emoji']} {tax['name']} *(each Judge)*", "",
           f"*{tax['motto']}*", "",
           f"Christmas has to show up. Your own {cat['emoji']} {cat['name'].title()} score sets your tax:", "",
           f"| {cat['name'].title()} | Multiply your score by |", "| :-: | :-: |"]
    out += [f"| {r['score']} | ×{r['multiplier']:g} |" for r in sorted(tax["rates"], key=lambda r: r["score"])]
    out += [f"| {tax_free(rubric)} | No tax |", "",
            "Round to the nearest whole point (.5 rounds up), then find your verdict.", ""]
    return out


def cringe_lines(rubric):
    """The Cringe Factor section of RUBRIC.md."""
    cf = rubric["cringe_factor"]
    dirs = {d["id"]: d for d in cf["directions"]}
    cz, co, sp = dirs["cozy"], dirs["corrosive"], cf["split"]
    box = "☐"

    def reaction(r):
        return f"**{r['name']}:** {r['detail']}" if r else ""

    out = [f"## {cf['emoji']} {cf['name']} *(once per couch, live)*", "",
           f"*{cf['motto']}*", "",
           f"{cf['prompt']} No points: it never moves a score.", "",
           f"| CF | The reaction | {cz['emoji']} {cz['name']} | {co['emoji']} {co['name']} |",
           "| :-: | :-- | :-- | :-- |"]
    for lvl in cf["levels"]:
        out.append(f"| {lvl['level']} | **{lvl['name']}:** {lvl['detail']} | "
                   f"{reaction(lvl.get('cozy'))} | {reaction(lvl.get('corrosive'))} |")
    top = cf["levels"][-1]["level"]
    out += ["",
            f"- {cz['emoji']} **{cz['name']}:** {cz['detail']}",
            f"- {co['emoji']} **{co['name']}:** {co['detail']}",
            f"- {sp['emoji']} **{sp['name']}:** {sp['detail']}",
            "",
            f"*{cf['tiebreaker']}*",
            "",
            f"**Tonight's peak:** CF-___ (0–{top}) {box} {cz['emoji']} {cz['name']} {box} {co['emoji']} {co['name']} "
            f"{box} {sp['emoji']} {sp['name']}  ",
            f"*Write it like CF-4{co['emoji']}.*",
            ""]
    if cf["trophies"]:
        out += ["**Leaderboard trophies:** " + " · ".join(f"{t['emoji']} **{t['name']}**, {t['detail'][0].lower()}"
                                                       f"{t['detail'][1:].rstrip('.')}" for t in cf["trophies"])
                + f". A {sp['emoji']} {sp['name']} counts for both, but a clean {cz['emoji']} or {co['emoji']} "
                  "wins a tie at the same level.", ""]
    return out


def render_md(rubric):
    t = totals(rubric)
    scale = rubric["scale"]
    chaos = rubric["chaos"]
    box = "☐"
    out = []
    w = out.append

    w(f"# 🎄 {rubric['title']}")
    w("")
    w(f"**v{rubric['version']} · {rubric['edition']}**")
    w("")
    w(f"*{rubric['tagline']}*")
    w("")
    if rubric.get("scope"):
        w(f"🎬 **What we score:** {rubric['scope']}")
        w("")
    w("> This file is built from [`rubric.yaml`](rubric.yaml). To change the rubric, edit that file and run "
      "`python scripts/build_rubric.py`. See [CONTRIBUTING.md](../CONTRIBUTING.md).")
    w("")
    w("## 🎬 MOVIE INFO *(once per couch)*")
    w("")
    w("**Movie Title:** ______________________________ **Year:** ______")
    w("")
    w("**Crew:** ______________________________ **Date Watched:** ______________")
    w("")
    w("**Platform:** " + " ".join(f"{box} {p}" for p in rubric["movie_info"]["platforms"]))
    w("")
    w("**Beverage Involved:** " + " ".join(f"{box} {b}" for b in rubric["movie_info"]["beverages"]))
    w("")
    w("---")
    w("")
    w(f"### 🎯 {scale['title']}")
    w("")
    for band in scale["bands"]:
        w(f"- **{band_label(band)}:** {band['label']}  ")
        w(f"  *{band['detail']}*")
    w("")
    w(f"## 🗳️ THE CATEGORIES *(every Judge scores every one, {scale['min']}–{scale['max']})*")
    w("")
    for c in rubric["categories"]:
        w(f"### {c['emoji']} {c['name']}")
        w("")
        w(f"*{c['question']}*")
        w("")
        for band, text in zip(scale["bands"], c["bands"]):
            w(f"- **{band_label(band)}:** {text}")
        w("")
    w("---")
    w("")
    w("# CHAOS & CULTURAL RECORD")
    w("")
    w(f"## 🎁 {chaos['name']} *(once per couch)*")
    w("")
    w(f"*(Each check = +{chaos['points_each']} Chaos Point, max +{chaos['cap']}. "
      "One count per couch, added to every Judge's score.)*")
    w("")
    for v in chaos["violations"]:
        w(f"{box} {v['text']}  ")
    if chaos["write_in"]["enabled"]:
        pts = f" (+{chaos['points_each']})" if chaos["write_in"]["counts_toward_chaos"] else ""
        w(f"{box} **{chaos['write_in']['label']}:** ______________________________{pts}")
    w("")
    if chaos["write_in"]["enabled"]:
        w(f"*Once {chaos['write_in']['promotion_threshold_judges']} different Judges have written in the same "
          "violation, it joins the official list.*")
        w("")
    w(f"**Chaos Bonus (0–{chaos['cap']}):** _____")
    w("")
    if rubric.get("cringe_factor"):
        out.extend(cringe_lines(rubric))
    for n in rubric["judge_notes"]:
        w(f"## {n['emoji']} {n['name']} *(each Judge)*")
        w("")
        w(f"*{n['prompt']}*")
        w("")
    w(f"## ⭐ {rubric['vibes']['title']} *(once per couch)*")
    w("")
    for q in rubric["vibes"]["questions"]:
        pick = " *(pick any)*" if q["multiple"] else ""
        w(f"**{q['question']}**{pick}  ")
        w(" ".join(f"{box} {o}" for o in q["options"]))
        w("")
    w("## 🏁 FINAL SCORES *(each Judge)*")
    w("")
    w(f"**Base Score** (sum of all {len(rubric['categories'])} categories, out of {t['base_max']})  ")
    w(f"**+ Chaos Bonus** (the couch's count, +0–{t['chaos_max']})  ")
    if rubric.get("tinsel_tax"):
        tax = rubric["tinsel_tax"]
        taxed = sorted(r["score"] for r in tax["rates"])
        cat = next(c for c in rubric["categories"] if c["id"] == tax["category"])
        w(f"**× {tax['emoji']} Tinsel Tax** (only if your {cat['name'].title()} was {taxed[0]}–{taxed[-1]})  ")
    w(f"**= Final Score** (out of {t['final_max']})")
    w("")
    if rubric.get("tinsel_tax"):
        out.extend(tax_lines(rubric))
    w("## 🏆 CANON VERDICT")
    w("")
    w("| Verdict | Final Score | |")
    w("| :-- | :-: | :-- |")
    tops = [t["final_max"]] + [v["min"] - 1 for v in rubric["verdicts"][:-1]]
    for v, top in zip(rubric["verdicts"], tops):
        rng = f"under {rubric['verdicts'][-2]['min']}" if v["min"] == 0 and len(rubric["verdicts"]) > 1 else f"{v['min']}–{top}"
        w(f"| {box} **{v['name']}** | {rng} | {v['motto']} |")
    w("")
    return "\n".join(out) + "\n"


def render_json(rubric):
    data = dict(rubric)
    data["totals"] = totals(rubric)
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def printables_problem(rubric, json_text):
    """Every version ships a Couch Card and a Cheat Sheet built from its own rubric.json."""
    v = rubric["version"]
    folder = PRINTABLES / f"v{v}"
    missing = [f"printables/v{v}/{n}" for n in (f"couch-card-v{v}.pdf", f"cheat-sheet-v{v}.pdf", "built-from.txt")
               if not (folder / n).exists()]
    if missing:
        return "missing: " + ", ".join(missing)
    want = f"rubric.json sha256 {hashlib.sha256(json_text.encode('utf-8')).hexdigest()}"
    if (folder / "built-from.txt").read_text(encoding="utf-8").strip() != want:
        return f"printables/v{v} were built from a different rubric.json"
    return None


def main(argv):
    check = "--check" in argv
    try:
        rubric = load_yaml(RUBRIC_YAML)
        validate(rubric)
    except RubricError as e:
        print(f"❌ {e}")
        return 1
    built = {OUT_MD: render_md(rubric), OUT_JSON: render_json(rubric)}
    if check:
        stale = [p.relative_to(ROOT) for p, text in built.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != text]
        if stale:
            print("❌ These files are out of date. Run `python scripts/build_rubric.py` and commit them:")
            for p in stale:
                print(f"   - {p}")
            return 1
        problem = printables_problem(rubric, built[OUT_JSON])
        if problem:
            print(f"❌ The printables are out of date ({problem}).")
            print("   Run `python scripts/build_printable.py` (needs Chrome) and commit printables/.")
            return 1
        print(f"✅ Rubric v{rubric['version']} checks out, and the built files and printables are up to date.")
        return 0
    for path, text in built.items():
        path.write_text(text, encoding="utf-8")
        print(f"built {path.relative_to(ROOT)}")
    print(f"✅ Rubric v{rubric['version']} ({totals(rubric)['final_max']} points max)")
    if printables_problem(rubric, built[OUT_JSON]):
        print("🖨️  Next: python scripts/build_printable.py, so the Couch Card and Cheat Sheet match.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
