#!/usr/bin/env python3
"""Build the weekly update page: one index.html with every week, past entries and, when given, the changelogs.

Usage: page.py CONTENT.json OUT_DIR [--archive HANDBOOK/updates]

CONTENT.json is described in the skill (section "The page"); example-page.json is a made-up one.
A missing figure is written as null and shows as "not available". Images and clips live in OUT_DIR/media.
Python 3.9+, standard library only.
"""
import argparse
import datetime
import html
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

CSS = """:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}:root{color-scheme:light dark;--canvas:light-dark(#f8f9fc,#0E1D43);--card:light-dark(#fff,#152A5A);--ink:light-dark(#101329,#EEF3FF);--ink2:light-dark(#5B6A88,#B3C4E8);--line:light-dark(#e3e6ef,#2B385A);--soft:light-dark(#f2f4fc,#24365E);--brand:light-dark(#555ac2,#7BA3ED);--ok:light-dark(#06994E,#65D68A);--muted:light-dark(#B9C2D6,#707F9D);--warn:light-dark(#885703,#FFBE6B)}
*{box-sizing:border-box}body{margin:0;background:var(--canvas);color:var(--ink);font:400 17px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}main{max-width:960px;margin:0 auto;padding:40px 24px 80px}
h1,h2,h3{letter-spacing:-.02em;line-height:1.2;margin:0;text-wrap:balance}h1{font-size:44px}h2{font-size:26px;margin:64px 0 20px;padding-top:20px;border-top:1px solid var(--line)}h3{font-size:20px}p{margin:0;max-width:62ch}a{color:var(--brand);text-underline-offset:3px}a:focus-visible,summary:focus-visible{outline:3px solid var(--brand);outline-offset:3px}
header{display:flex;justify-content:space-between;align-items:end;gap:20px;flex-wrap:wrap}header p,.sub{color:var(--ink2)}nav a{margin-left:16px}ul{margin:0;padding-left:20px}li{margin:0 0 8px;max-width:66ch}.hl{margin-top:28px;font-size:19px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.stats div,.trend{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px}.stats span{color:var(--ink2);font-size:15px;display:block}.stats b{font-size:30px;letter-spacing:-.02em;font-variant-numeric:tabular-nums}.pl{display:block;height:6px;border-radius:99px;background:var(--soft);margin:10px 0 8px;overflow:hidden}.pl u{display:block;height:100%;background:var(--brand)}
.two{grid-template-columns:1fr 1fr;margin-bottom:16px}.four{grid-template-columns:1fr 1fr}.two b{font-size:38px}.trend{margin-top:16px}.trend svg{display:block;width:100%;height:auto;margin-top:10px}.trend text{font-size:13px;fill:var(--ink2)}.trend .v{fill:var(--ink);font-weight:600}.note{font-size:15px;color:var(--ink2);margin-top:14px}
.e{display:grid;grid-template-columns:120px 1fr;gap:24px;padding:28px 0;border-top:1px solid var(--line)}h2+.e{border-top:0;padding-top:4px}.when{color:var(--ink2);font-size:15px}.chip{display:table;margin-top:8px;padding:2px 10px;border-radius:99px;background:var(--soft);color:var(--ink);font-size:14px}.chip.Live{color:var(--ok)}.chip.Staging,.chip.Allowlist{color:var(--warn)}.e p{margin:8px 0}.vis{margin-top:16px}.vis img,.vis video{display:block;width:100%;border-radius:16px;border:1px solid var(--line);background:#0A1734}.vis video{aspect-ratio:16/9}.cap{font-size:15px;color:var(--ink2)}
.miss{border:1.5px dashed var(--muted);border-radius:16px;padding:28px;color:var(--ink2);text-align:center}.card{display:flex;gap:16px;max-width:520px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px}.card svg{flex:none;border-radius:8px}.card p{font-size:15px;color:var(--ink2)}.btn,.btn2{display:inline-block;font-size:15px;padding:8px 14px;border-radius:99px;margin-top:4px}.btn{background:#555ac2;color:#fff}
.hb{display:grid;grid-template-columns:max-content 1fr max-content;gap:10px 14px;align-items:center;font-size:15px;max-width:560px}.hb i{height:14px;background:var(--soft);border-radius:4px}.hb u{display:block;height:100%;border-radius:4px}.hb b{font-variant-numeric:tabular-nums}
.top{display:flex;gap:8px 20px;flex-wrap:wrap;margin-bottom:32px;font-size:16px}.top a{margin:0!important}.stats>div:last-child:nth-child(odd){grid-column:1/-1}.stats:not(.two):not(.four)>div:last-child{grid-column:auto}.top a[aria-current]{color:var(--ink);font-weight:600;text-decoration:none}
.vids{display:grid;grid-template-columns:1fr 1fr;gap:28px 20px}.vids video{display:block;width:100%;aspect-ratio:16/9;border-radius:12px;background:#0A1734}.vids h4{margin:10px 0 2px;font-size:17px}.vids p,.tag{font-size:15px;color:var(--ink2)}h3.g{margin:28px 0 14px}
.ill{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.ill.two{grid-template-columns:1fr 1fr;margin:0;max-width:480px}.ill>div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;font-size:15px}.ill span{color:var(--ink2);font-size:14px}.ask{background:var(--soft);border-radius:12px;padding:10px 12px}.ft{background:#101329;color:#fff;border-radius:8px;padding:12px;margin-top:8px}.ft b,.ft i{display:block;font-style:normal;font-size:14px}.ft s{opacity:.6}.ft mark{background:#9BE9B0;color:#002E12;border-radius:3px;padding:0 3px}
.ph{height:210px;border:5px solid var(--ink2);border-radius:20px;margin:10px auto 0;max-width:140px;padding:10px;display:flex;flex-direction:column;gap:8px;background:light-dark(#fff,#0A1734)}.ph .bar{height:6px;width:46%;border-radius:9px;background:var(--line)}.ph b{font-size:15px;line-height:1.2;margin-top:18px}.ill .ph b{font-size:15px}.ph u{background:#555ac2;color:#fff;text-decoration:none;border-radius:99px;font-size:12px;padding:5px 8px;text-align:center}.ph em{font-style:normal;font-size:13px;border:1px solid var(--line);border-radius:8px;padding:12px 8px}
.pan{--c:var(--ok);border:2px solid var(--c);border-radius:20px;padding:0 20px 24px;margin-top:24px;overflow:hidden}.pan.staging{--c:var(--warn);border-style:dashed}.pan h3{background:var(--c);color:var(--canvas);margin:0 -20px;padding:12px 20px}.pan h3 span{font-weight:400;font-size:16px;margin-left:8px}.pan>p{margin:14px 0 18px}.tags{display:flex;gap:8px;margin-top:10px}.tags .chip{margin:0}.st{background:var(--c);color:var(--canvas);font-weight:600;font-size:14px;padding:2px 10px;border-radius:99px}
.jump{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;gap:8px;background:var(--canvas);padding:12px 0;margin-top:20px;border-bottom:1px solid var(--line)}.jump a{margin:0;padding:6px 14px;border-radius:99px;background:var(--soft);color:var(--ink);text-decoration:none;font-size:15px}.jump a[aria-current]{background:var(--ink);color:var(--canvas)}.jump b{font-variant-numeric:tabular-nums;margin-left:4px}#changelog section{scroll-margin-top:72px}#changelog h2{margin-top:44px}
.old li{max-width:74ch}.rows a{display:flex;justify-content:space-between;gap:16px;padding:14px 0;border-top:1px solid var(--line);text-decoration:none}.rows a:hover b{text-decoration:underline}.rows span{color:var(--ink2);font-size:15px}
details{margin-top:64px;border-top:1px solid var(--line);padding-top:20px}summary{cursor:pointer;font-weight:600}details ul{margin-top:14px}footer{margin-top:24px;color:var(--ink2);font-size:15px}
@media(max-width:700px){.jump{gap:6px}.jump a{padding:5px 10px;font-size:14px}#changelog section{scroll-margin-top:120px}.pan{padding:0 14px 20px}.pan h3{margin:0 -14px;padding:12px 14px}.stats:not(.two):not(.four)>div:last-child{grid-column:1/-1!important}.vids,.ill{grid-template-columns:1fr}.two{margin-bottom:10px}.two b{font-size:27px!important}main{padding:28px 16px 56px}h1{font-size:36px}.stats{grid-template-columns:1fr 1fr;gap:10px}.stats div{padding:14px}.stats b{font-size:25px}.e{grid-template-columns:1fr;gap:10px}.when{display:flex;gap:12px;align-items:center}.chip{margin:0}nav a{margin:0 16px 0 0}}"""
JS = """<script>{const all=[...document.querySelectorAll('main')],links=[...document.querySelectorAll('.jump a')];const mark=()=>{let c=links[0];for(const l of links){const s=document.querySelector(l.getAttribute('href'));if(s.getBoundingClientRect().top<140)c=l}if(innerHeight+scrollY>=document.documentElement.scrollHeight-4&&scrollY>0)c=links.find(l=>l.getAttribute('href')===location.hash)||c;for(const l of links)l===c?l.setAttribute('aria-current','true'):l.removeAttribute('aria-current')};const show=()=>{const el=location.hash&&document.getElementById(location.hash.slice(1)),on=(el&&el.closest('main'))||all[0];for(const m of all){m.hidden=m!==on;if(m!==on)m.querySelectorAll('video').forEach(v=>v.pause())}el&&el!==on?el.scrollIntoView():scrollTo(0,0);mark()};addEventListener('hashchange',show);addEventListener('scroll',mark,{passive:true});show()}</script></body></html>"""
RULES = [
    "<b>Feature:</b> when it first works on staging, then when customers get it. The label shows which.",
    "<b>Marketing:</b> when it is published. Drafts are left out.",
    "<b>Test:</b> when it starts, then with its result.",
    "<b>Feature video:</b> it stays on the page every week until a newer clip replaces it. The label shows since which week the clip is the same.",
    "<b>Decision:</b> in the week it was made, once its record is merged.",
    "<b>Joining or leaving:</b> in the week of the first or last day.",
]
STATES = [
    ("live", "Live", "Customers or the team have it."),
    ("partly", "Live for some", "Only some brands or listed accounts have it."),
    ("switch", "Switched off in production", "Built, and kept off by a switch."),
    ("staging", "On staging", "Customers don’t have it yet."),
    ("confirm", "To confirm", "We are still checking whether these are live."),
]
NA = "not available"
E = html.escape


def day(s):
    return datetime.date.fromisoformat(s)


def week_no(s):
    return day(s).isocalendar()[1]


def week_id(s):
    """Same naming as the entry file: the Friday's calendar year, then its ISO week."""
    return f"week-{day(s).year}-{week_no(s):02d}"


def long_date(d):
    return f"{d.day} {d:%B %Y}"


# An access key in a link ("?sk=..."), as written or with its "&" escaped.
KEYED = re.compile(r"(?:[?&#]|&amp;)sk=", re.I)


def keyed(s):
    """Also finds a key inside an encoded redirect link ("%3Fsk%3D"), encoded up to three times."""
    for _ in range(4):
        if KEYED.search(s):
            return True
        s = urllib.parse.unquote(s)
    return False


def url(u):
    if not re.match(r"https?://", u):
        sys.exit(f"Not a web address: {u}")
    if keyed(u):
        sys.exit(f"This link carries an access key, use one without it. It goes to {re.split('[/?#]', u)[2]}")
    return E(u, quote=True)


DRAWING_TAGS = set("svg g path rect circle ellipse line polyline polygon text tspan title desc defs lineargradient radialgradient stop clippath div span p b i u s em strong mark br small ul ol li".split())


def drawing(x):
    """An illustration goes into the page as it is, so stop on anything that could run or load something."""
    # The XML reader skips comments and the like without a word, but a browser may not.
    if "<!" in x or "<?" in x:
        sys.exit("Not allowed in an illustration: a comment, a doctype or CDATA")
    try:
        root = ET.fromstring(f"<drawing>{x}</drawing>")
    except ET.ParseError as e:
        sys.exit(f"An illustration must be valid XML, with every tag closed and every value in quotes: {e}")
    for el in list(root.iter())[1:]:
        tag = el.tag.split("}")[-1].lower()
        attrs = [(k.split("}")[-1].lower(), v) for k, v in el.attrib.items()]
        bad = [k for k, v in attrs if k.startswith("on") or k in ("href", "src", "srcdoc", "action") or (k != "class" and re.search(r"url\s*\(\s*['\"]?(?!#)|javascript:|@import|image-set|\\", v, re.I))]
        if tag not in DRAWING_TAGS or bad:
            sys.exit(f"Not allowed in an illustration: <{tag}{' ' + bad[0] if bad else ''}>")
    return x


def num(v, cur=""):
    return NA if v is None else f"{cur}{v:,}"


def plan_line(v, plan, cur="", gap=None, note=""):
    if v is None or plan is None:
        return "Plan " + num(plan, cur)
    d = round(abs(v - plan), 2) if gap is None else gap
    where = "On plan" if d == 0 else f"{cur}{d:,} {'above' if v > plan else 'below'} plan"
    return f"{where} ({cur}{plan:,}){', ' + E(note) if note else ''}"


def stat(x, cur=""):
    v, plan = x.get("value"), x.get("plan")
    bar = f'<i class="pl"><u style="width:{max(0, min(100, round(v / plan * 100)))}%"></u></i>' if v is not None and plan else ""
    return f'<div><span>{E(x["name"])}</span><b>{num(v, cur)}</b>{bar}<span>{plan_line(v, plan, cur, x.get("gap"))}</span></div>'


def player(name, title):
    n = E(name, quote=True)
    return f'<video controls preload="none" playsinline poster="media/{n}.jpg" src="media/{n}.mp4" aria-label="{E(title, quote=True)}"></video>'


def item(e):
    if e.get("video"):
        v = player(e["video"], e["title"])
    elif e.get("image"):
        v = f'<img src="media/{E(e["image"], quote=True)}" alt="{E(e["alt"], quote=True)}" loading="lazy" width="1280" height="720" style="height:auto">'
    else:
        v = drawing(e.get("illustration") or "")
    cap = f'<p class="cap">{E(e["caption"])}</p>' if e.get("caption") else ""
    vis = f'<div class="vis">{v}{cap}</div>' if v or cap else ""
    label, link = e["link"]
    return f'<article class="e"><div class="when">{E(e["date"])}<span class="chip {E(e["status"], quote=True)}">{E(e["status"])}</span></div><div><h3>{E(e["title"])}</h3><p>{E(e["text"])}</p><a href="{url(link)}">{E(label)}</a>{vis}</div></article>'


def place(v, date):
    """A clip that went live later stays on staging in the weeks before."""
    return "staging" if v["where"] == "live" and v.get("live_since", date) > date else v["where"]


def clip(v, date):
    new = f'New, recorded {E(v["recorded"])}' if v.get("recorded") else "New this week"
    tag = new if v["since"] == date else f"Same clip since week {week_no(v['since'])}"
    changed = f'<p><b>Changed on staging since this clip:</b> {E(v["changed"])}</p>' if v.get("changed") and date > v["since"] and date >= v.get("changed_since", date) else ""
    return f'<div>{player(v["file"], v["title"])}<p class="tags"><span class="st">{"Live" if place(v, date) == "live" else "Staging"}</span><span class="chip">{tag}</span></p><h4>{E(v["title"])}</h4><p>{E(v["text"])}</p>{changed}</div>'


def clips(videos, w):
    used = {e.get("video") for e in w["shipped"]}
    # A clip that replaces another takes its place from its own week on. Older weeks keep the old one.
    gone = {v["replaces"] for v in videos if v.get("replaces") and v["since"] <= w["date"]}
    show = sorted((v for v in videos if v["since"] <= w["date"] and v["file"] not in used | gone), key=lambda v: v["since"], reverse=True)
    out = ""
    if show and not any(v["since"] == w["date"] for v in videos):
        out += f'<p class="sub">No new feature clips this week. The latest are from week {week_no(max(v["since"] for v in show))}.</p>'
    for k, t, d in (("live", "Live for customers", "Customers can use this today."), ("staging", "On staging only", "Customers don’t have this yet.")):
        part = [v for v in show if place(v, w["date"]) == k]
        if part:
            out += f'<section class="pan {k}"><h3>{t} <span>{len(part)} {"clip" if len(part) == 1 else "clips"}</span></h3><p>{d}</p><div class="vids">' + "".join(clip(v, w["date"]) for v in part) + "</div></section>"
    return out


def trend(t):
    high = max((v for _, v in t if v is not None), default=0) or 1
    out = ""
    for i, (d, v) in enumerate(t):
        h, x = 110 * (v or 0) / high, 10 + i * 150
        if v is not None:
            out += f'<rect x="{x}" y="{140 - h:.0f}" width="110" height="{h:.0f}" rx="6" style="fill:var(--{"brand" if i == len(t) - 1 else "muted"})"/>'
        out += f'<text class="v" x="{x + 55}" y="{132 - h:.0f}" text-anchor="middle">{NA if v is None else f"{v}k"}</text><text x="{x + 55}" y="160" text-anchor="middle">{E(d)}</text>'
    label = E(", ".join(f"{d}: {NA if v is None else f'{v} thousand'}" for d, v in t), quote=True)
    return f'<svg viewBox="0 0 {len(t) * 150 - 20} 168" role="img" aria-label="{label}">{out}</svg>'


def nav(current, latest, has_past, has_log):
    links = [(latest, "Latest update")] + ([("past", "Past updates")] if has_past else [])
    if has_log:
        links += [("changelog", "Internal changelog"), ("changelog-public", "Public changelog")]
    return '<nav class="top" aria-label="Pages">' + "".join(f'<a href="#{i}"{" aria-current=page" if i == current else ""}>{t}</a>' for i, t in links) + "</nav>"


def bullets(rows):
    return "<ul>" + "".join(f"<li>{r}</li>" for r in rows) + "</ul>" if rows else ""


def section(title, body):
    return f'<h2>{title}</h2>{body or NONE}'


NONE = '<p class="sub">Nothing this week.</p>'


def arr_year(w):
    """The year named by the year-to-date figure, so the note under the figures always matches it."""
    for x in w["arr"]:
        m = re.search(r"\b20\d\d\b", x["name"])
        if m:
            return m[0]
    sys.exit(f'Week of {w["date"]}: "arr_viewed" needs a figure in "arr" that names its year, such as "2027 to date".')


def week_view(c, w, top, hidden):
    n, people, views = week_no(w["date"]), w["people"], w["views"]
    seen = f' With those, {arr_year(w)} stands at {num(w["arr_viewed"], "€")}.' if w.get("arr_viewed") is not None else ""
    arr_note = f'''<p class="note">The team.blue brands make these sales and keep the revenue. The Hub doesn’t sell anything here. The figures show the yearly value of the brands’ new recurring sales that we attribute to the Hub’s notifications and footer.</p><p class="note"><b>Expanded</b> means the customer expanded the notification before buying, whether or not they clicked. Sales where the customer only viewed the notification are left out.{seen} The plan includes them, so this comparison is stricter than the plan.</p>'''
    chart = f'<div class="trend"><b>All notifications viewed, by week starting</b>{trend(w["trend"])}</div>' if w.get("trend") else ""
    notes = "".join(f'<p class="note">{E(x)}</p>' for x in w.get("notes", []))
    return f'''<main id="{week_id(w["date"])}"{" hidden" if hidden else ""}>{top}
<header><div><p>{E(c["title"])}</p><h1>Week {n}</h1><p>{E(w["dates"])}</p></div></header>
<div class="hl">{bullets([E(i) for i in w["highlights"]])}</div>
<h2>Numbers, {E(w["measured"])}</h2><div class="stats two"><div><span>People reached</span><b>{num(people["value"])}</b><span>{E(people.get("note", ""))}</span></div><div><span>Notifications viewed</span><b>{num(views["value"])}</b><span>{plan_line(views["value"], views["plan"], note=views.get("note", ""))}</span></div></div>
<h3 class="g">Brands’ new ARR attributed to the Hub (expanded)</h3><div class="stats">{"".join(stat(x, "€") for x in w["arr"])}</div>{arr_note}
<h3 class="g">Notifications and sign-ups</h3><div class="stats four">{"".join(stat(x) for x in w["numbers"])}</div>
{chart}
<p class="note">People reached comes from the week {n} entry. All other numbers come from the <a href="{url(c["forecast_url"])}">forecast</a> of {E(w["forecast_date"])}. Attributed ARR can still rise as late sales arrive. Notifications viewed counts the same person again for each notification, website and day.</p>{notes}
{section("Shipped", "".join(map(item, w["shipped"])))}
{section("Feature videos", clips(c.get("videos", []), w))}
{section("Marketing", "".join(map(item, w["marketing"])))}
{section("Decisions", bullets([f'{E(t)} <a href="{url(u)}">Record</a>' for t, u in w["decisions"]]))}
{section("Team", bullets([E(i) for i in w["team"]]))}
<details><summary>What gets reported, and when</summary>{bullets(RULES)}</details>
<footer>Source: the <a href="{url(w["entry_url"])}">week {n} entry</a> in the handbook.</footer></main>'''


def markdown(s):
    s = E(s)
    # A link that carries an access key must never be repeated on the page: keep its words only.
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: m[1] if keyed(m[2]) else f'<a href="{m[2]}">{m[1]}</a>', s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r'(?<!")https?://[^\s<>"]+', lambda m: "(link removed)" if keyed(m[0]) else m[0], s)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s).replace("**", "")


def old_view(c, path, top):
    d = path.name[:10]
    out, notes = "", False
    for line in path.read_text(encoding="utf-8").split("---", 2)[-1].splitlines():
        if re.match(r"##? ", line):
            notes = bool(re.match(r"## From the dailies", line, re.I))  # working notes a digest left behind
        line = "" if notes else line.strip().lstrip("-* ").strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"\**([A-Z][\w ,()-]{2,60}?)\**:\**\s+(.+)", line)
        out += (f"<h3 class=g>{markdown(m[1])}</h3>" if m else "") + bullets([markdown(x) for x in re.split(r" / ", m[2] if m else line)])
    return f'<main id="{week_id(d)}" class="old" hidden>{top}<header><div><p>{E(c["title"])}</p><h1>Week {week_no(d)}</h1><p>Friday {long_date(day(d))}</p></div></header>{out}<footer>From the handbook, in the format used at the time.</footer></main>'


def past_view(rows, top):
    return f'<main id="past" hidden>{top}<h1>Past updates</h1><div class="rows" style="margin-top:28px">' + "".join(f'<a href="#{week_id(d)}"><b>Week {week_no(d)}</b><span>{E(t)}</span></a>' for d, t in rows) + "</div></main>"


def log_row(x, below):
    d = day(x["date"])
    return f'<article class="e"><div class="when">{d.day} {d:%b}</div><div><h3>{E(x["title"])}</h3><p>{E(x["what"])}</p>{below}</div></article>'


def log_views(j, top_in, top_pub):
    of = lambda k: [x for x in j["internal"] if x["state"] == k]
    a = f'<main id="changelog" hidden>{top_in}<h1>Internal changelog</h1><p>Last checked on {E(j["checked"])}.</p><nav class="jump" aria-label="Sections">'
    a += "".join(f'<a href="#changelog-{k}">{t}<b>{len(of(k))}</b></a>' for k, t, _ in STATES) + "</nav>"
    for k, t, d in STATES:
        a += f'<section id="changelog-{k}"><h2>{t}</h2><p class="sub">{d}</p>' + "".join(log_row(x, f'<p class="cap">{E(x["area"])}. Who has it: {E(x["who"])}.</p>') for x in of(k)) + "</section>"
    b = f'<main id="changelog-public" hidden>{top_pub}<h1>What’s new</h1><p>Only features customers can use today.</p>'
    b += "".join(log_row(x, f'<div class="vis">{player(x["clip"], x["title"])}</div>' if x.get("clip") else "") for x in j["public"])
    return a + "</main>" + b + "</main>"


def check(c, archive):
    """Stop on mistakes that would otherwise leave something out without a word."""
    dates = [w["date"] for w in c["weeks"]]
    twice = sorted({d for d in dates if dates.count(d) > 1})
    if twice:
        sys.exit("More than one week with the date " + ", ".join(twice))
    for v in c.get("videos", []):
        if v["where"] not in ("live", "staging"):
            sys.exit(f'Clip {v["file"]}: "where" is live or staging, not {v["where"]}')
    for x in (c.get("changelog") or {}).get("internal", []):
        if x["state"] not in [k for k, *_ in STATES]:
            sys.exit(f'Changelog "{x["title"]}": unknown state {x["state"]}')
    if archive and not any(Path(archive).glob("????-??-??-week-*.md")):
        sys.exit(f"No weekly entries in {archive}")


def build(c, archive=None):
    check(c, archive)
    weeks = sorted(c["weeks"], key=lambda w: w["date"], reverse=True)
    done = {w["date"] for w in weeks}
    old = sorted((p for p in Path(archive).glob("????-??-??-week-*.md") if p.name[:10] not in done), reverse=True) if archive else []
    rows = sorted([(w["date"], w["dates"]) for w in weeks] + [(p.name[:10], "Friday " + long_date(day(p.name[:10]))) for p in old], reverse=True)
    latest, log = week_id(weeks[0]["date"]), c.get("changelog")
    top = lambda i: nav(i, latest, len(rows) > 1, bool(log))
    body = "".join(week_view(c, w, top(week_id(w["date"])), i > 0) for i, w in enumerate(weeks))
    if len(rows) > 1:
        body += past_view(rows, top("past"))
    body += "".join(old_view(c, p, top("")) for p in old)
    if log:
        body += log_views(log, top("changelog"), top("changelog-public"))
    if keyed(body):
        sys.exit("A text in the content file has a link with an access key. Remove it, then build again.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{E(c["title"])}</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>{body}{JS}'''


def missing_media(page, out):
    names = set(re.findall(r'(?:src|poster)="(media/[^"]+)"', page))
    return sorted(n for n in names if not (out / html.unescape(n)).is_file())


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("content", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--archive", type=Path, help="the handbook's updates/ folder, for the past entries")
    o = a.parse_args()
    page = build(json.loads(o.content.read_text(encoding="utf-8")), o.archive)
    o.out.mkdir(parents=True, exist_ok=True)
    (o.out / "index.html").write_text(page, encoding="utf-8")
    print(o.out / "index.html")
    gone = missing_media(page, o.out)
    if gone:
        sys.exit("Missing files: " + ", ".join(gone))


if __name__ == "__main__":
    main()
