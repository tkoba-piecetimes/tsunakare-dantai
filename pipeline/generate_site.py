# -*- coding: utf-8 -*-
"""data/ から静的サイト(site/)を生成する。

  /                       トップ
  /orgs/                  団体一覧(分野・大学で絞り込み)
  /orgs/category/<slug>/  分野別 / /orgs/university/<slug>/ 大学別
  /orgs/<slug>/           団体ページ
  /articles/              取材記事の一覧(本文は載せず元記事へ送る)
  /events/                イベント(これから／過去、月別、大学別)
使い方: python pipeline/generate_site.py [--events data/events.json] [--out site] [--today YYYY-MM-DD]
"""
import argparse
import json
import re
import shutil
import sys
from collections import OrderedDict, defaultdict
from datetime import date
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, WEEKDAYS_JP, load_json, today_jst  # noqa: E402
from icons import icon
from config import (CATEGORIES, CATEGORY_ICONS, CONTACT_URL, GA_MEASUREMENT_ID, OTHER_UNIV, SHUKATSU_EVENT,  # noqa: E402
                    SHUKATSU_URL, SITE_BASE, SITE_NAME, UNIVERSITY_SLUGS)

DATA = ROOT / "data"
STATIC = ROOT / "static"
SITE = ROOT / "site"
_sitemap: list[str] = []
CAT_SLUG = {c[0]: c[1] for c in CATEGORIES}
CAT_DESC = {c[0]: c[2] for c in CATEGORIES}
KINDS = {"学園祭", "新歓", "公演", "交流", "その他"}


def e(s):
    return escape(str(s), quote=True)


def date_jp(iso, with_year=True):
    d = date.fromisoformat(iso)
    return (f"{d.year}年" if with_year else "") + f"{d.month}月{d.day}日（{WEEKDAYS_JP[d.weekday()]}）"


# ---------------------------------------------------------------- data

def uni_slug(name, _used={}):
    if name in UNIVERSITY_SLUGS:
        return UNIVERSITY_SLUGS[name]
    return _used.setdefault(name, f"u{len(_used) + 1:02d}")


def org_univs(o):
    """(表示名, slug)の一覧。大学名が無い団体は『インカレ・大学名の記載なし』。"""
    if o["universities"]:
        return [(u, uni_slug(u)) for u in o["universities"]]
    return [OTHER_UNIV]


def univ_label(o):
    if o["universities"]:
        s = "・".join(o["universities"])
        return s + ("（インカレ）" if o["inter_college"] and len(o["universities"]) == 1 else
                    "（複数大学）" if len(o["universities"]) > 1 else "")
    return "複数大学のインカレ（記事に大学名の記載なし）" if o["inter_college"] else "大学名は記事に記載なし"


def load_events(path, today, warn):
    raw = load_json(path, []) or []
    out = []
    for ev in raw:
        miss = [k for k in ("id", "name", "university", "kind", "date_status") if k not in ev]
        if miss or ev["kind"] not in KINDS or ev["date_status"] not in ("公表", "未公表"):
            warn(f"events: 形式が不正のため読み飛ばし: {ev.get('id')} {miss}")
            continue
        if ev["date_status"] == "公表" and not ev.get("date_start"):
            warn(f"events: 公表なのに date_start が無い: {ev['id']}")
            continue
        ev = dict(ev)
        end = ev.get("date_end") or ev.get("date_start")
        ev["past"] = bool(ev["date_status"] == "公表" and end and end < today.isoformat())
        out.append(ev)
    return out


# ---------------------------------------------------------------- html

class Site:
    def __init__(self, out):
        self.out = Path(out)

    def page(self, path, title, body, *, desc="", crumbs=None, head_extra="", og_type="website"):
        depth = len([p for p in path.split("/") if p])
        rel = "../" * depth
        _sitemap.append(path)
        url = SITE_BASE + path
        desc = desc or f"{SITE_NAME}。大学の学生団体を、取材記事をもとに紹介しています。"
        ga = ""
        if GA_MEASUREMENT_ID:
            ga = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>'
                  "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
                  f"gtag('js',new Date());gtag('config','{GA_MEASUREMENT_ID}');</script>")
        og = '<meta name="twitter:card" content="summary">\n'
        nav_items = [("", "トップ"), ("orgs/", "団体一覧"), ("articles/", "取材記事"), ("events/", "イベント")]
        nav = "".join(f'<a href="{rel}{h}">{e(l)}</a>' for h, l in nav_items)
        crumb_html = ""
        if crumbs:
            crumb_html = '<nav class="breadcrumb">' + " › ".join(
                f'<a href="{rel}{h}">{e(l)}</a>' for h, l in crumbs) + "</nav>"
        html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{e(url)}">
<meta property="og:site_name" content="{e(SITE_NAME)}">
{og}<link rel="canonical" href="{e(url)}">
{head_extra}{ga}
<link rel="stylesheet" href="{rel}style.css">
</head>
<body>
<header class="site-header"><div class="header-inner">
<a class="brand" href="{rel}">{icon('users')}{e(SITE_NAME)}</a>
<nav class="global-nav">{nav}</nav>
</div></header>
<main>
{crumb_html}
{body}
</main>
<footer class="site-footer"><div class="footer-inner">
<p class="footer-brand">{e(SITE_NAME)}</p>
<nav class="footer-nav">{nav}<a href="{e(CONTACT_URL)}" rel="noopener" target="_blank">情報の修正・掲載の依頼</a></nav>
<p>団体の紹介は、ツナカレの取材記事をもとにまとめています。記事の全文は、各団体ページから元の記事でご覧ください。</p>
</div></footer>
</body>
</html>"""
        f = self.out / path / "index.html" if path else self.out / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html, encoding="utf-8")


def contact_block(heading="情報の修正・掲載の依頼"):
    return ('<section class="panel"><h2 style="margin-top:0">' + e(heading) + '</h2>'
            "<p>掲載内容の修正や、団体の掲載のご依頼は、こちらのフォームから受け付けています。</p>"
            f'<p><a class="btn" href="{e(CONTACT_URL)}" rel="noopener" target="_blank">修正・掲載を依頼する</a></p></section>')


def shukatsu_band():
    return ('<section class="cta-band" data-cta="%s" data-position="shukatsu_band">'
            '<p class="cta-band-head"><span class="pr-badge">PR</span>部活やサークルと就活の両立、一人で悩んでいませんか？</p>'
            '<p class="note">ツナカレ就活では、学生団体で活動する人の就活相談を無料で受け付けています。</p>'
            '<p><a class="btn" href="%s" target="_blank" rel="noopener sponsored" '
            "onclick=\"window.gtag&&gtag('event','%s')\">就活相談に登録する</a></p></section>"
            % (SHUKATSU_EVENT, e(SHUKATSU_URL), SHUKATSU_EVENT))


def org_card(o, art, rel):
    ul = "・".join(o["universities"]) if o["universities"] else ("インカレ" if o["inter_college"] else "")
    cs = CAT_SLUG[o["category"]]
    return (f'<article class="card" data-cat="{cs}" data-univ="{" ".join(s for _, s in org_univs(o))}">'
            f'<div class="body">'
            f'<span class="chip">{e(o["category"])}</span>'
            f'<h3><a href="{rel}orgs/{o["slug"]}/">{e(o["display_name"])}</a></h3>'
            f'<p class="meta">{e(ul)}</p><p class="card-text">{e(o["points"][0]["text"])}</p></div></article>')


def event_item(ev, rel, orgs_by_slug):
    if ev["date_status"] == "公表" and ev.get("date_start"):
        d = date_jp(ev["date_start"])
        if ev.get("date_end") and ev["date_end"] != ev["date_start"]:
            d += f" から {date_jp(ev['date_end'])}"
    else:
        d = "日程は未公表"
    parts = [f'<span class="date">{icon("calendar-days")} {e(d)}</span>　<strong>{e(ev["name"])}</strong>',
             f'<span class="chip">{e(ev["kind"])}</span>']
    meta = "・".join(ev["university"]) if ev["university"] else ""
    if ev.get("venue"):
        meta += ("　会場: " if meta else "会場: ") + ev["venue"]
    if meta:
        parts.append(f'<p class="meta">{e(meta)}</p>')
    links = []
    if ev.get("official_url"):
        links.append(f'<a href="{e(ev["official_url"])}" rel="noopener" target="_blank">公式サイト {icon("external-link")}</a>')
    if ev.get("source_url"):
        links.append(f'<a href="{e(ev["source_url"])}" rel="noopener" target="_blank">情報の出所 {icon("external-link")}</a>')
    slug = ev.get("org_slug")
    if slug and slug in orgs_by_slug:
        links.append(f'<a href="{rel}orgs/{slug}/">{e(orgs_by_slug[slug]["display_name"])}の紹介</a>')
    if links:
        parts.append('<p class="meta">' + "　".join(links) + "</p>")
    if ev.get("note"):
        parts.append(f'<p class="meta">{e(ev["note"])}</p>')
    if ev.get("checked_at"):
        parts.append(f'<p class="note">{e(ev["checked_at"])}時点の情報</p>')
    return "<li>" + "".join(parts) + "</li>"


def jsonld_event(ev):
    if ev["date_status"] != "公表" or not ev.get("date_start"):
        return ""
    d = {"@context": "https://schema.org", "@type": "Event", "name": ev["name"],
         "startDate": ev["date_start"], "eventStatus": "https://schema.org/EventScheduled",
         "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode"}
    if ev.get("date_end"):
        d["endDate"] = ev["date_end"]
    if ev.get("venue"):
        d["location"] = {"@type": "Place", "name": ev["venue"]}
    if ev.get("official_url"):
        d["url"] = ev["official_url"]
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"


def group_by_month(evs):
    g = OrderedDict()
    for ev in evs:
        k = ev["date_start"][:7] if ev.get("date_start") and ev["date_status"] == "公表" else "未公表"
        g.setdefault(k, []).append(ev)
    return g


def month_label(k):
    return "日程が未公表のもの" if k == "未公表" else f"{int(k[:4])}年{int(k[5:])}月"


def events_sections(evs, rel, orgs_by_slug, prefix):
    """月ごとの見出し＋一覧のHTMLと、月ナビ。"""
    if not evs:
        return "", ""
    g = group_by_month(evs)
    nav = '<div class="chips subnav">' + "".join(
        f'<a href="#{prefix}-{k}">{e(month_label(k))}</a>' for k in g) + "</div>"
    html = ""
    for k, items in g.items():
        html += (f'<h3 id="{prefix}-{k}">{e(month_label(k))}</h3><ul class="event-list">'
                 + "".join(event_item(x, rel, orgs_by_slug) for x in items) + "</ul>")
    return nav, html


# ---------------------------------------------------------------- build

def build(out, events_path, today, warn):
    S = Site(out)
    orgs = load_json(DATA / "orgs.json")
    arts_all = load_json(DATA / "articles.json", [])
    art = {a["slug"]: a for a in arts_all}
    for o in orgs:
        if o["source_article"] not in art:
            raise SystemExit(f"記事が見つかりません: {o['source_article']}")
    reg = {o["source_article"] for o in orgs}
    reviewed = set(load_json(DATA / "reviewed_slugs.json", []))
    for a in arts_all:
        if a["slug"] not in reg and a["slug"] not in reviewed:
            warn(f"団体一覧に無い新しい記事(手作業で追加を検討): {a['date']} {a['slug']} {a['title']}")
    events = load_events(events_path, today, warn)
    by_slug = {o["slug"]: o for o in orgs}
    cats = [c for c in CATEGORIES if any(o["category"] == c[0] for o in orgs)]
    for o in orgs:
        o["_cat"] = CAT_SLUG[o["category"]]
    new_articles = sorted(orgs, key=lambda o: art[o["source_article"]]["date"], reverse=True)

    # 大学
    univ = OrderedDict()
    for o in orgs:
        for n, s in org_univs(o):
            univ.setdefault(s, {"name": n, "orgs": []})["orgs"].append(o)
    univ_sorted = sorted(univ.items(), key=lambda kv: (kv[0] == OTHER_UNIV[1], -len(kv[1]["orgs"]), kv[1]["name"]))

    up = sorted([x for x in events if not x["past"]], key=lambda x: (x.get("date_start") or "9999", x["name"]))
    past = sorted([x for x in events if x["past"]], key=lambda x: (x.get("date_start") or ""), reverse=True)

    # ---- 団体一覧
    def listing(path, title, heading, orgs_sub, lead, crumbs, filters=True, desc=""):
        rel = "../" * len([p for p in path.split("/") if p])
        fl = ""
        if filters:
            fl = ('<div class="filters" id="filters"><p>分野から絞り込む</p><div class="chips" id="cat-chips">'
                  f'<a href="{rel}orgs/" data-cat="" class="{"on" if path == "orgs/" else ""}">すべて</a>'
                  + "".join(f'<a href="{rel}orgs/category/{c[1]}/" data-cat="{c[1]}" class="{"on" if path.endswith("category/" + c[1] + "/") else ""}">{e(c[0])}</a>' for c in cats)
                  + '</div><p style="margin-top:.8rem">大学から絞り込む</p><div class="chips">'
                  + "".join(f'<a href="{rel}orgs/university/{s}/" data-univ="{s}">{e(v["name"])}（{len(v["orgs"])}）</a>' for s, v in univ_sorted)
                  + '</div><p class="note" id="count"></p></div>')
        cards = '<div class="grid" id="org-grid">' + "".join(org_card(o, art, rel) for o in orgs_sub) + "</div>"
        script = ""
        if path == "orgs/":
            script = FILTER_JS
        S.page(path, title, f"<h1>{e(heading)}</h1><p class=\"lead\">{e(lead)}</p>{fl}{cards}{script}",
               desc=desc or lead, crumbs=crumbs)

    top_c = [("", "トップ")]
    listing("orgs/", f"団体一覧 | {SITE_NAME}", "学生団体の一覧", orgs,
            f"取材記事で紹介した{len(orgs)}の団体を、分野や大学から探せます。", top_c)
    for c in cats:
        sub = [o for o in orgs if o["category"] == c[0]]
        listing(f"orgs/category/{c[1]}/", f"{c[0]}の学生団体 | {SITE_NAME}", f"{c[0]}の学生団体", sub,
                f"{c[2]}。{len(sub)}団体を紹介しています。", top_c + [("orgs/", "団体一覧")])
    for s, v in univ_sorted:
        sub = v["orgs"]
        heading = f"{v['name']}の学生団体" if s != OTHER_UNIV[1] else "インカレ・大学名の記載がない団体"
        lead = (f"{v['name']}の学生が活動する{len(sub)}団体です。" if s != OTHER_UNIV[1] else
                f"複数の大学の学生が集まる団体や、記事に大学名の記載がない{len(sub)}団体です。")
        listing(f"orgs/university/{s}/", f"{heading} | {SITE_NAME}", heading, sub, lead,
                top_c + [("orgs/", "団体一覧")], desc=lead)

    # ---- 団体ページ
    for o in orgs:
        a = art[o["source_article"]]
        rel = "../../"
        rel_orgs = [x for x in orgs if x is not o]
        def score(x):
            return ((x["category"] == o["category"]) * 2 + bool(set(x["universities"]) & set(o["universities"])) * 3, x["slug"])
        related = sorted(rel_orgs, key=score, reverse=True)
        related = [x for x in related if score(x)[0] > 0][:4]
        evs = [x for x in events if x.get("org_slug") == o["slug"]]
        ev_html = ""
        if evs:
            ev_html = "<h2>この団体のイベント</h2><ul class=\"event-list\">" + "".join(event_item(x, rel, by_slug) for x in sorted(evs, key=lambda x: x.get("date_start") or "9999")) + "</ul>"
        rel_html = ""
        if related:
            rel_html = '<h2>関連する団体</h2><div class="grid">' + "".join(org_card(x, art, rel) for x in related) + "</div>"
        pts = "".join(f"<li>{icon('check')}<span>{e(p['text'])}</span></li>" for p in o["points"])
        body = f"""<h1>{e(o['display_name'])}</h1>
<p class="meta"><a class="chip" href="{rel}orgs/category/{CAT_SLUG[o['category']]}/">{e(o['category'])}</a>{e(univ_label(o))}</p>
<h2>活動の紹介</h2>
<p>{e(o['summary'])}</p>
<p class="note">人数や実績などは、取材時点（{e(date_jp(a['date']))}公開の記事）の内容です。</p>
<h2>この団体のよさ</h2>
<ol class="points">{pts}</ol>
<h2>取材記事</h2>
<div class="panel"><p>取材日（記事の公開日）は{e(date_jp(a['date']))}です。インタビューの全文は、元の記事で読めます。</p>
<p><a class="btn" href="{e(a['link'])}" rel="noopener" target="_blank">元の記事を読む {icon('external-link')}</a></p>
<p class="note"><span class="at">{e(a['title'])}</span></p></div>
{ev_html}{rel_html}
<div style="margin-top:2.6rem">{contact_block()}</div>
{shukatsu_band()}"""
        ld = {"@context": "https://schema.org", "@type": "Organization", "name": o["display_name"],
              "description": o["summary"], "url": SITE_BASE + f"orgs/{o['slug']}/",
              "sameAs": [a["link"]]}
        if o["universities"]:
            ld["parentOrganization"] = [{"@type": "CollegeOrUniversity", "name": u} for u in o["universities"]]
        S.page(f"orgs/{o['slug']}/", f"{o['display_name']}（{'・'.join(o['universities']) or o['category']}） | {SITE_NAME}", body,
               desc=o["summary"][:110], crumbs=[("", "トップ"), ("orgs/", "団体一覧"), (f"orgs/category/{CAT_SLUG[o['category']]}/", o["category"])],
               og_type="article",
               head_extra='<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n")

    # ---- 記事一覧
    rows = ""
    for o in new_articles:
        a = art[o["source_article"]]
        rows += (f'<div class="article-row"><div class="body">'
                 f'<p class="meta">{e(date_jp(a["date"]))}公開　<a href="../orgs/{o["slug"]}/">{e(o["display_name"])}</a></p>'
                 f'<h3><a href="{e(a["link"])}" rel="noopener" target="_blank"><span class="at">{e(a["title"])}</span></a></h3>'
                 f'<p class="note">元の記事（ツナカレ取材記事）へ移動します。</p></div></div>')
    S.page("articles/", f"取材記事の一覧 | {SITE_NAME}",
           f'<h1>取材記事の一覧</h1><p class="lead">学生団体への取材記事です。全文は元の記事で読めます。公開日の新しい順に並べています。</p>{rows}',
           desc="学生団体への取材記事の一覧。", crumbs=[("", "トップ")])

    # ---- イベント
    def ev_page(path, title, heading, ups, pasts, crumbs, lead):
        rel = "../" * len([p for p in path.split("/") if p])
        if not ups and not pasts:
            inner = "<p>現在、掲載できる日程の情報がありません。学園祭などの日程は、公式の発表を確認できたものから順に掲載します。</p>"
        else:
            n1, h1 = events_sections(ups, rel, by_slug, "up")
            n2, h2 = events_sections(pasts, rel, by_slug, "past")
            inner = ("<h2>これからの予定</h2>" + (n1 + h1 if ups else "<p>今後の予定として掲載できる日程は、今のところありません。</p>")
                     + "<h2>これまでの日程</h2>" + (n2 + h2 if pasts else "<p>これまでの日程の掲載はまだありません。</p>"))
        un = defaultdict(int)
        for x in events:
            for u in x["university"]:
                un[u] += 1
        uni_nav = ""
        if un and path == "events/":
            uni_nav = ('<h2>大学から探す</h2><div class="chips">' + "".join(
                f'<a href="{rel}events/university/{uni_slug(u)}/">{e(u)}（{n}）</a>' for u, n in sorted(un.items())) + "</div>")
        S.page(path, title, f'<h1>{e(heading)}</h1><p class="lead">{e(lead)}</p>{uni_nav}{inner}',
               desc=lead, crumbs=crumbs,
               head_extra="".join(jsonld_event(x) + "\n" for x in ups + pasts if jsonld_event(x)))

    ev_page("events/", f"学園祭などのイベント日程 | {SITE_NAME}", "学園祭などのイベント日程", up, past,
            [("", "トップ")], "大学の学園祭や新歓、公演などの日程です。公式の発表で日付を確かめたものを掲載しています。")
    un_all = sorted({u for x in events for u in x["university"]})
    for u in un_all:
        ev_page(f"events/university/{uni_slug(u)}/", f"{u}のイベント日程 | {SITE_NAME}", f"{u}のイベント日程",
                [x for x in up if u in x["university"]], [x for x in past if u in x["university"]],
                [("", "トップ"), ("events/", "イベント")], f"{u}の学園祭などの日程です。")

    # ---- トップ
    hero_list = "".join(
        f'<li><a href="orgs/{o["slug"]}/"><span class="meta">{e(o["display_name"])}</span>'
        f'<strong>{e(re.split("――|——|──", art[o["source_article"]]["title"])[0])}</strong></a></li>' for o in new_articles[:3])
    cat_cards = ""
    for c in cats:
        sub = [o for o in orgs if o["category"] == c[0]]
        names = "、".join(o["display_name"] for o in sub[:2]) + ("など" if len(sub) > 2 else "")
        cat_cards += (f'<a class="cat-card" href="orgs/category/{c[1]}/">'
                      f'<div class="cat-body"><span class="icon-tile">{icon(CATEGORY_ICONS[c[1]])}</span><strong>{e(c[0])}</strong><span>{len(sub)}団体</span><p>{e(names)}</p></div></a>')
    if up:
        ev_top = ('<ul class="event-list">' + "".join(event_item(x, "", by_slug) for x in up[:4]) + "</ul>"
                  '<p><a class="btn sub" href="events/">イベントをすべて見る</a></p>')
    else:
        ev_top = ('<p>現在、掲載できる日程の情報がありません。学園祭などの日程は、公式の発表を確認できたものから順に掲載します。</p>'
                  '<p><a class="btn sub" href="events/">イベントのページへ</a></p>')
    new_cards = '<div class="grid">' + "".join(org_card(o, art, "") for o in new_articles[3:9]) + "</div>"
    uni_list = '<ul class="uni-list">' + "".join(
        f'<li><a href="orgs/university/{s}/">{e(v["name"])}</a>（{len(v["orgs"])}）</li>' for s, v in univ_sorted) + "</ul>"
    body = f"""<section class="hero"><div>
<h1>大学の学生団体を、取材記事から知る</h1>
<p>学園祭の実行委員会、国際協力、応援団、ダンス、スポーツなど、{len(orgs)}の団体の活動と、仲間と取り組む理由を紹介しています。</p>
<p><a class="btn" href="orgs/">団体の一覧を見る {icon('arrow-right')}</a><a class="btn sub" href="articles/">取材記事を読む</a></p></div>
<div class="hero-list"><p>新しい取材から</p><ul>{hero_list}</ul></div></section>
<h2>分野から探す</h2><div class="cat-grid">{cat_cards}</div>
<h2>これからのイベント</h2>{ev_top}
<h2>取材した団体</h2>{new_cards}
<p><a class="btn sub" href="articles/">取材記事の一覧へ</a></p>
<h2>大学から探す</h2>{uni_list}
<h2>掲載の依頼</h2>{contact_block("団体の掲載・情報の修正を依頼する")}"""
    S.page("", f"{SITE_NAME} | 大学の学生団体を取材記事から知る", body,
           desc=f"大学の学生団体{len(orgs)}団体を、取材記事をもとに紹介。分野や大学から探せます。")
    return orgs, art, events, up, past


FILTER_JS = """<script>
(function(){
  var grid=document.getElementById('org-grid'); if(!grid) return;
  var cards=[].slice.call(grid.children), cat='', uni='';
  var count=document.getElementById('count');
  function apply(){
    var n=0;
    cards.forEach(function(c){
      var ok=(!cat||c.dataset.cat===cat)&&(!uni||(' '+c.dataset.univ+' ').indexOf(' '+uni+' ')>-1);
      c.classList.toggle('hidden',!ok); if(ok) n++;
    });
    document.querySelectorAll('#filters a[data-cat]').forEach(function(a){a.classList.toggle('on',a.dataset.cat===cat&&!uni);});
    document.querySelectorAll('#filters a[data-univ]').forEach(function(a){a.classList.toggle('on',a.dataset.univ===uni);});
    count.textContent=n+'団体を表示しています';
  }
  document.querySelectorAll('#filters a').forEach(function(a){
    a.addEventListener('click',function(ev){
      ev.preventDefault();
      if(a.dataset.univ!==undefined){uni=a.dataset.univ;cat='';} else {cat=a.dataset.cat;uni='';}
      apply();
    });
  });
  apply();
})();
</script>"""


def write_extras(out, today):
    out = Path(out)
    shutil.copy(STATIC / "style.css", out / "style.css")
    urls = "".join(f"<url><loc>{SITE_BASE}{p}</loc><lastmod>{today.isoformat()}</lastmod></url>" for p in _sitemap)
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + "</urlset>", encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_BASE}sitemap.xml\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default=str(DATA / "events.json"))
    ap.add_argument("--out", default=str(SITE))
    ap.add_argument("--today", default="")
    ns = ap.parse_args()
    today = date.fromisoformat(ns.today) if ns.today else today_jst()
    out = Path(ns.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    _sitemap.clear()
    warns = []

    def warn(m):
        warns.append(m)
        print("[info]", m)
    orgs, art, events, up, past = build(out, ns.events, today, warn)
    write_extras(out, today)
    print(f"OK: {len(_sitemap)} pages / 団体{len(orgs)} / イベント 予定{len(up)} 過去{len(past)} -> {out}")


if __name__ == "__main__":
    main()
