#!/usr/bin/env python3
"""Build the printables from the rubric: phones down, pencils up.

    python scripts/build_printable.py            # writes printables/vX.Y.Z/couch-card-vX.Y.Z.pdf
                                                 #    and printables/vX.Y.Z/cheat-sheet-vX.Y.Z.pdf

- Couch Card: one sheet (both sides) per couch per movie. Room for 6 Judges.
- Cheat Sheet: every category's 1-3 / 4-6 / 7-10 guide on one page. Print once, keep it by the popcorn.

Needs: pip install playwright, plus Chrome or Chromium (playwright install chromium, or pass --chrome PATH).
"""
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "printables" / "fonts"
JUDGE_SLOTS = 6


def e(s):
    return html.escape(str(s))


def md(s):
    """The rubric's text uses **bold** and *italic*; nothing else."""
    out = []
    for i, part in enumerate(str(s).split("**")):
        bits = part.split("*")
        txt = "".join(f"<i>{e(b)}</i>" if j % 2 else e(b) for j, b in enumerate(bits))
        out.append(f"<b>{txt}</b>" if i % 2 else txt)
    return "".join(out)


SMALL_WORDS = {"of", "a", "an", "the", "and", "or", "to", "in", "on", "for"}


def nice(name):
    def cap(w):
        lead = len(w) - len(w.lstrip("(“\"'"))
        return w[:lead] + w[lead:lead + 1].upper() + w[lead + 1:]
    words = name.lower().split()
    return " ".join(w if (i and w in SMALL_WORDS) else cap(w) for i, w in enumerate(words))


def font_face(family, file, weight=400, style="normal"):
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")


def boxes(options, cls="opt"):
    return "".join(f'<span class="{cls}"><i class="box"></i>{e(o)}</span>' for o in options)


def tier_ranges(r):
    tiers, top, out = r["verdicts"], r["totals"]["final_max"], []
    for i, t in enumerate(tiers):
        hi = top if i == 0 else tiers[i - 1]["min"] - 1
        out.append((t, f"{t['min']}–{hi}" if t["min"] > 0 else f"Under {tiers[i - 1]['min']}"))
    return out


CSS = """
@page { size: Letter; margin: 0.4in 0.45in; }
* { box-sizing: border-box; }
body { margin:0; font-family:Nunito, 'Noto Color Emoji', sans-serif; color:#1d2a24; font-size:8.8pt; line-height:1.25; }
.page { height:10.2in; display:flex; flex-direction:column; page-break-after:always; overflow:hidden; }
.page:last-child { page-break-after:auto; }
h1 { font-family:Shrikhand, serif; font-weight:400; color:#0f3d2e; font-size:22pt; margin:0; line-height:1; }
h2 { font-family:Shrikhand, serif; font-weight:400; color:#0f3d2e; font-size:12.5pt; margin:0 0 3pt; }
.top { display:flex; justify-content:space-between; align-items:flex-end; border-bottom:2.5pt solid #f2c14e; padding-bottom:4pt; margin-bottom:6pt; }
.top .sub { font-weight:800; letter-spacing:.02em; margin-top:3pt; }
.top .tag { font-style:italic; }
.top .r { text-align:right; font-family:Shrikhand, serif; color:#0f3d2e; font-size:11pt; line-height:1.15; }
.line { display:inline-block; border-bottom:0.8pt solid #1d2a24; min-width:1in; height:12pt; vertical-align:bottom; flex:1; }
.info { display:grid; grid-template-columns: 3.2fr 1.2fr 1.7fr; gap:4pt 12pt; margin:2pt 0 5pt; font-size:9.5pt; }
.field { display:flex; gap:4pt; align-items:flex-end; font-weight:800; }
.opts { margin:2.5pt 0; } .opts b { margin-right:4pt; }
.opt { display:inline-flex; align-items:center; margin-right:8pt; white-space:nowrap; }
.box { display:inline-block; width:8.5pt; height:8.5pt; border:0.9pt solid #1d2a24; border-radius:1.5pt; margin-right:3pt; flex:none; }
.guide { background:#fdf4dc; border-radius:4pt; padding:4pt 7pt; margin:5pt 0 6pt; }
table { border-collapse:collapse; width:100%; }
th, td { border:0.8pt solid #9aa8a0; }
th { background:#0f3d2e; color:#fff; font-weight:800; text-align:left; padding:3pt 5pt; }
th.j { width:0.62in; vertical-align:bottom; padding:3pt 4pt; }
th.j .who { display:block; font-size:7pt; opacity:.8; }
th.j .line { border-color:#fff; min-width:0; width:100%; display:block; height:13pt; }
td.cat { padding:2.5pt 6pt; height:0.42in; }
.cn { font-weight:800; font-size:9.5pt; }
.cq { font-style:italic; color:#46564e; }
td.s { width:0.62in; }
tr.tot td { background:#fdf4dc; height:0.3in; }
tr.tot td.cat { font-size:9.5pt; }
.foot { margin-top:auto; flex:none; display:flex; justify-content:space-between; font-size:7.5pt; color:#46564e; border-top:0.8pt solid #9aa8a0; padding-top:3pt; }
.more { font-size:7.8pt; color:#46564e; margin-top:4pt; }
ul.viol { list-style:none; padding:0; margin:0; columns:2; column-gap:14pt; }
ul.viol li { display:flex; align-items:flex-start; margin:0 0 4pt; break-inside:avoid; font-size:9.3pt; }
ul.viol li .box { margin-top:1.5pt; }
ul.viol li.wi { column-span:all; margin-top:2pt; }
.chaosline { display:flex; justify-content:space-between; align-items:center; background:#fdf4dc; border-radius:4pt; padding:5pt 8pt; margin:5pt 0 10pt; font-size:9.3pt; }
.bonus { font-family:Shrikhand, serif; color:#0f3d2e; font-size:12pt; white-space:nowrap; }
.bonus .boxbig { display:inline-block; width:0.5in; height:0.3in; border:1pt solid #1d2a24; border-radius:3pt; vertical-align:middle; margin-left:4pt; background:#fff; }
.vibes { display:grid; grid-template-columns:1fr 1fr; gap:5pt 16pt; margin-bottom:10pt; font-size:9.3pt; }
.vq div { margin-top:2pt; }
.notes { display:grid; grid-template-columns:repeat(3, 1fr); gap:7pt 10pt; margin-bottom:10pt; }
.note { border:0.8pt solid #9aa8a0; border-radius:4pt; padding:5pt 8pt 7pt; }
.note .who { display:flex; gap:4pt; font-weight:800; margin-bottom:2pt; }
.nl { display:flex; gap:4pt; align-items:flex-end; margin-top:6pt; }
.nlab { font-weight:800; margin-top:6pt; font-size:8.5pt; }
.nl b { white-space:nowrap; }
.tiers { display:grid; grid-template-columns:repeat(4, 1fr); gap:6pt; margin-bottom:10pt; }
.tier { border:0.8pt solid #9aa8a0; border-radius:4pt; padding:4pt 6pt; display:flex; flex-direction:column; gap:1pt; }
.tier .rng { font-family:Shrikhand, serif; color:#0f3d2e; font-size:11pt; }
.tier i { color:#46564e; font-size:7.8pt; }
.after { background:#0f3d2e; color:#fff; border-radius:5pt; padding:7pt 10pt; font-size:9.3pt; }
.after b { color:#f2c14e; }
.cats { columns:2; column-gap:16pt; }
.cblock { break-inside:avoid; border-left:3pt solid #f2c14e; padding:2pt 0 2pt 7pt; margin:0 0 7pt; }
.cblock .cn { font-size:10pt; }
.cblock ul { margin:2pt 0 0; padding:0; list-style:none; }
.cblock li { margin:1pt 0; display:grid; grid-template-columns:28pt 1fr; } .cblock li > b { color:#0f3d2e; }
.howto { display:grid; grid-template-columns:1fr 1fr; gap:6pt 16pt; margin:4pt 0 8pt; }
.howto div { background:#fdf4dc; border-radius:4pt; padding:5pt 7pt; }
"""


def tax_rates(r):
    """'Spirit 1? ×0.6 · 2? ×0.7 · 3? ×0.8', short enough for one line of the Couch Card."""
    tax = r["tinsel_tax"]
    rates = sorted(tax["rates"], key=lambda x: x["score"])
    bits = [f"{x['score']}? ×{x['multiplier']:g}" for x in rates]
    return "Spirit " + " · ".join(bits)


def page_top(r, label, right):
    return (f'<div class="top"><div><h1>The Fair Christmas Multiverse</h1>'
            f'<div class="sub">{e(r["title"])} · {e(label)}</div><div class="tag">{e(r["tagline"])}</div></div>'
            f'<div class="r">{right}</div></div>')


def foot(r, label):
    return (f'<div class="foot"><span>v{e(r["version"])} · {e(r["edition"])}</span><span>{e(label)}</span></div>')


def guide_line(r):
    lo, hi = r["scale"]["min"], r["scale"]["max"]
    bands = " · ".join(f"<b>{b['range'][0]}–{b['range'][1]}</b> {e(b['label'])}" for b in r["scale"]["bands"])
    return f'<b>{e(r["scale"]["title"])}</b> &nbsp; Every Judge scores every category, {lo} to {hi}. &nbsp; {bands}'


def doc(r, title, pages):
    fonts = (font_face("Shrikhand", "shrikhand-latin-400-normal.woff2")
             + font_face("Nunito", "nunito-latin-400-normal.woff2", 400)
             + font_face("Nunito", "nunito-latin-400-italic.woff2", 400, "italic")
             + font_face("Nunito", "nunito-latin-600-normal.woff2", 600)
             + font_face("Nunito", "nunito-latin-800-normal.woff2", 800))
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(title)} v{e(r["version"])}</title>'
            f'<style>{fonts}{CSS}</style></head><body>{"".join(pages)}</body></html>')


def couch_card(r):
    t, ch = r["totals"], r["chaos"]
    heads = "".join('<th class="j"><span class="who">Judge</span><span class="line"></span></th>'
                    for _ in range(JUDGE_SLOTS))
    cells = '<td class="s"></td>' * JUDGE_SLOTS
    rows = "".join(f'<tr><td class="cat"><div class="cn">{c["emoji"]} {e(nice(c["name"]))}</div>'
                   f'<div class="cq">{e(c["question"])}</div></td>{cells}</tr>' for c in r["categories"])
    totals = [("Categories, added up", f"max {t['base_max']}"),
              ("+ Chaos Bonus", f"from the back, max +{t['chaos_max']}")]
    if r.get("tinsel_tax"):
        tax = r["tinsel_tax"]
        totals.append((f"{tax['emoji']} × Tinsel Tax", f"{tax_rates(r)}, rounded"))
    totals += [("Final Score", f"max {t['final_max']}"), ("Canon Verdict", "tiers on the back")]
    for a, b in totals:
        rows += f'<tr class="tot"><td class="cat"><b>{a}</b> &nbsp;<span class="cq">{b}</span></td>{cells}</tr>'
    front = (f'<section class="page">{page_top(r, "Couch Card", "Phones down.<br>Pencils up.")}'
             '<div class="info"><div class="field">Movie <span class="line"></span></div>'
             '<div class="field">Date <span class="line"></span></div>'
             '<div class="field">Crew <span class="line"></span></div></div>'
             f'<div class="opts"><b>Platform:</b>{boxes(r["movie_info"]["platforms"])}</div>'
             f'<div class="opts"><b>Beverage Involved:</b>{boxes(r["movie_info"]["beverages"])}</div>'
             f'<div class="guide">{guide_line(r)} &nbsp;<i>(Every category\'s guide is on the Cheat Sheet.)</i></div>'
             f'<table><thead><tr><th>Category</th>{heads}</tr></thead><tbody>{rows}</tbody></table>'
             f'<div class="more">More than {JUDGE_SLOTS} Judges on the couch? Print a second card and staple it on. '
             'The more the merrier.</div>'
             f'{foot(r, "Couch Card · side 1 of 2")}</section>')

    viol = "".join(f'<li><i class="box"></i><span>{md(x["text"])}</span></li>' for x in ch["violations"])
    if ch["write_in"]["enabled"]:
        viol += (f'<li class="wi"><i class="box"></i><span style="display:flex;flex:1;gap:4pt">'
                 f'{e(ch["write_in"]["label"])}: <span class="line"></span></span></li>')
    counts = " (the write-in counts too)" if ch["write_in"]["enabled"] and ch["write_in"]["counts_toward_chaos"] else ""
    vibes = "".join(f'<div class="vq"><b>{e(q["question"])}</b>{" <i>(pick any)</i>" if q["multiple"] else ""}'
                    f'<div>{boxes(q["options"])}</div></div>' for q in r["vibes"]["questions"])
    note_lines = "".join(f'<div class="nlab">{n["emoji"]} {e(nice(n["name"]))}</div>'
                         + '<div class="nl"><span class="line"></span></div>' * 2 for n in r["judge_notes"])
    notes = "".join('<div class="note"><div class="who">Judge <span class="line"></span></div>'
                    f'{note_lines}</div>' for _ in range(JUDGE_SLOTS))
    verdicts = "".join(f'<div class="tier"><b>{e(tv["name"])}</b><span class="rng">{rg}</span>'
                       f'<i>{e(tv["motto"])}</i></div>' for tv, rg in tier_ranges(r))
    back = (f'<section class="page"><h2>🎁 {md(ch["name"])}</h2>'
            '<div class="cq" style="margin-bottom:5pt">Checked once for the whole couch.</div>'
            f'<ul class="viol">{viol}</ul>'
            f'<div class="chaosline"><span>+{ch["points_each"]} for every box checked{counts}, max +{ch["cap"]}. '
            'It goes on every Judge\'s score.</span><span class="bonus">Chaos Bonus +<span class="boxbig"></span></span></div>'
            f'<h2>⭐ {e(nice(r["vibes"]["title"]))}</h2><div class="vibes">{vibes}</div>'
            f'<h2>🗣️ Judges\' Notes</h2><div class="notes">{notes}</div>'
            f'<h2>🏆 Canon Verdict</h2><div class="tiers">{verdicts}</div>'
            '<div class="after"><b>After the credits:</b> one of you enters this card on the Ballot Box (it takes '
            'two minutes), or snaps a photo and sends it to the Keeper of the Canon. Paper scores count exactly the same.</div>'
            f'{foot(r, "Couch Card · side 2 of 2")}</section>')
    return doc(r, "Couch Card", [front, back])


def cheat_sheet(r):
    ranges = [f"{b['range'][0]}–{b['range'][1]}" for b in r["scale"]["bands"]]
    cats = "".join(f'<div class="cblock"><div class="cn">{c["emoji"]} {e(nice(c["name"]))}</div>'
                   f'<div class="cq">{e(c["question"])}</div><ul>'
                   + "".join(f"<li><b>{rg}</b><span>{md(b)}</span></li>" for rg, b in zip(ranges, c["bands"]))
                   + "</ul></div>" for c in r["categories"])
    ch, t = r["chaos"], r["totals"]
    verdicts = " · ".join(f"<b>{e(tv['name'])}</b> {rg}" for tv, rg in tier_ranges(r))
    tax = r.get("tinsel_tax")
    taxed = (f' Then the <b>{tax["emoji"]} Tinsel Tax</b>, from your own Christmas Spirit score: '
             f'{e(tax_rates(r)[len("Spirit "):])}, rounded. Anything else pays no tax.') if tax else ""
    page = (f'<section class="page">{page_top(r, "Cheat Sheet", "Print once.<br>Keep it by the popcorn.")}'
            f'<div class="guide">{guide_line(r)}</div>'
            f'<div class="cats">{cats}</div>'
            '<div class="howto">'
            f'<div><b>Final Score</b> = all {len(r["categories"])} categories added up (max {t["base_max"]}) + the couch\'s '
            f'Chaos Bonus (max +{t["chaos_max"]}).{taxed} Max {t["final_max"]}.</div>'
            f'<div><b>Canon Verdict:</b> {verdicts}</div></div>'
            f'{foot(r, "Cheat Sheet")}</section>')
    return doc(r, "Cheat Sheet", [page])


def render(html_doc, out, chrome=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}), args=["--no-sandbox"])
        page = b.new_page()
        page.set_content(html_doc, wait_until="load")
        page.evaluate("document.fonts.ready")
        over = page.evaluate("[...document.querySelectorAll('section.page')].filter(s => s.scrollHeight > s.clientHeight + 1).length")
        page.pdf(path=str(out), format="Letter", print_background=True, prefer_css_page_size=True)
        b.close()
    if over:
        raise SystemExit(f"❌ {out.name}: {over} side(s) overflow the page. Trim the text or the layout.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rubric", default=str(ROOT / "rubric" / "rubric.json"))
    ap.add_argument("--chrome", help="path to Chrome or Chromium, if Playwright's own isn't installed")
    ap.add_argument("--html", action="store_true", help="also write the HTML next to each PDF (for layout tweaks)")
    a = ap.parse_args()
    source = Path(a.rubric).read_text(encoding="utf-8")
    r = json.loads(source)
    v = r["version"]
    outdir = ROOT / "printables" / f"v{v}"
    outdir.mkdir(parents=True, exist_ok=True)
    for name, build in (("couch-card", couch_card), ("cheat-sheet", cheat_sheet)):
        out = outdir / f"{name}-v{v}.pdf"
        d = build(r)
        if a.html:
            out.with_suffix(".html").write_text(d, encoding="utf-8")
        render(d, out, a.chrome)
        print(f"built {out.relative_to(ROOT)}")
    # build_rubric.py --check compares this with rubric.json, so stale printables fail the check.
    (outdir / "built-from.txt").write_text(
        f"rubric.json sha256 {hashlib.sha256(source.encode('utf-8')).hexdigest()}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
