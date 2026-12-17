# -*- coding: utf-8 -*-
"""ガクチカのために学生団体を探す学生向けサイトを生成する(要件: 学生団体サイト 要件定義 v0.1)。
応募の受け口は config.TEAM_URL の1か所。
使い方: python pipeline/generate_site.py [--out site]"""
import argparse
import json
import shutil
from collections import OrderedDict
from datetime import date
from html import escape as e
from pathlib import Path

from config import (COMPANY, CONTACT_URL, GA_MEASUREMENT_ID, INSTAGRAM_ID, INSTAGRAM_URL, MENTOR_URL, OTHER_UNIV, SHUKATSU_BANNER_ALT, SHUKATSU_BANNER_POSITION, SHUKATSU_BANNER_URL, SITE_BASE, SITE_NAME, TEAM_URL,
                    UNIVERSITY_SLUGS)
from experiences import EXPERIENCES, TYPICAL
from icons import icon

ROOT = Path(__file__).resolve().parent.parent
DATA, STATIC = ROOT / "data", ROOT / "static"
SURVEY = "https://service.gakujo.ne.jp/wp-content/uploads/2025/12/251223-navienq.pdf"
OSAKA = "https://www.osaka-u.ac.jp/en/news/topics/2016/05/0524_02"
ART = "https://shukatsu.tunakare.jp/articles/"
NAV = [("shindan/", "診断"), ("hikaku/", "手段を比べる"), ("orgs/", "団体の探し方"), ("erabikata/", "選び方"),
       ("gakuchika/", "ガクチカにする"), ("team/", "学生チーム")]

# 手段: (名前, アイコン, 向いている人, 得られるもの, 先に知っておくこと, 時間, お金, 次のページ, リンクの文)
WAYS = OrderedDict([
    ("org", ("学生団体に入る", "users", "仲間と一緒に、学外にも関わる活動をしたい人", "役割と仲間、人に話しやすいテーマ",
             "途中から入ると、任される役割がはっきりしないことがある", "団体によって差が大きい", "会費や活動費がかかる団体もある", "orgs/", "団体の探し方を見る")),
    ("intern", ("長期インターンに参加する", "briefcase", "仕事の現場を早く知りたい人、収入も必要な人", "実務の経験、社会人からの指摘、給与",
                "選考があり、決まった日数の勤務を求められることが多い", "週に数日が目安", "給与が出る募集が多い", "", "")),
    ("launch", ("自分で立ち上げる", "rocket", "決まった役割より、自分で決めて動きたい人", "課題を見つけて形にした経験を、初めから終わりまで話せる",
                "人も実績もないところから始まり、うまくいかない時期がある", "自分で決められる", "活動によって違うので、始める前に確かめる", "team/", "ツナカレ学生チームを見る（運営会社の募集）")),
    ("circle", ("今のサークルで役割を持つ", "heart-handshake", "新しい場所に入る余裕がない人", "すでにある関係の中で、変えた経験を話せる",
                "楽しむことが目的の場では、変える理由を自分で作る必要がある", "今の活動の延長", "今の会費のまま", "gakuchika/", "活動の残し方を見る")),
    ("baito", ("アルバイトで工夫する", "clipboard-list", "収入が必要で、時間を増やせない人", "給与と、数字で話しやすい改善の経験",
               "同じ題材の学生が多いので、自分で変えた点が要る", "今の勤務のまま", "給与が出る", "gakuchika/", "活動の残し方を見る")),
    ("contest", ("ビジネスコンテストに出る", "trophy", "短い期間に集中したい人", "締切のある中で、提案をまとめた経験",
                 "終わったあとに続く活動になりにくい", "数日から数週間", "参加費の有無は大会ごとに違う", "gakuchika/", "活動の残し方を見る")),
])

# 見出しの上に置く英語の小見出し
EN = {"shindan/": "CHECK", "hikaku/": "COMPARE", "orgs/": "FIND", "erabikata/": "CHOOSE", "gakuchika/": "YOUR STORY", "keisai/": "FOR ORGANIZATIONS", "team/": "STUDENT TEAM"}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@300;400;500;700&family=Open+Sans:wght@300;700&display=swap">')

WAY_HEADS = ["向いている人", "得られるもの", "先に知っておくこと", "時間", "お金"]

QUIZ = [
    ("今の学年は", [("1年生", "g1"), ("2年生", "g2"), ("3年生", "g3"), ("4年生・大学院生", "g4")]),
    ("就活で話せることは、今どれに近いですか", [("まだ思いつかない", "none"), ("アルバイトやサークルはあるが、工夫した話がない", "weak"),
                                ("役割や成果はあるが、うまくまとめられない", "have")]),
    ("新しい活動に使える時間は", [("週に2時間くらいまで", "t1"), ("週に3時間から7時間", "t2"), ("週に8時間以上", "t3")]),
    ("収入は必要ですか", [("必要。減らせない", "m1"), ("あればうれしい", "m2"), ("今は気にしない", "m3")]),
    ("いちばん惹かれるのは", [("自分で決めて、ゼロから作る", "zero"), ("仲間がいる場所に入る", "join"), ("会社の現場で働く", "work"),
                      ("短い期間に集中する", "short"), ("今いる場所を良くする", "now")]),
]

QUESTIONS = [
    ("入って最初の3か月に、何を任されますか", "役割が具体的に返ってくるかを見ます"),
    ("途中から入った人は、今何をしていますか", "冬や春休みに入る人に大事な点です"),
    ("自分で企画を出して、通った例はありますか", "自分から動ける余地が分かります"),
    ("活動は週に何回で、忙しい時期はいつですか", "試験や就活と重なるかを確かめます"),
    ("会費のほかに、かかるお金はありますか", "合宿、遠征、衣装などの費用です"),
    ("活動の成果を、どんな数字で見ていますか", "ガクチカの材料になります"),
    ("学外の人と関わるのは、どんな時ですか", "人と動く経験の量が分かります"),
    ("代表や責任者は、どこの誰ですか", "大学名と連絡先まで確かめます"),
    ("やめたい時は、どうすればよいですか", "答えをにごす団体は、慎重に考えます"),
    ("続けている人は、何が楽しいと話していますか", "続けられるかの手がかりになります"),
]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def date_jp(s):
    y, m, d = map(int, s.split("-"))
    return f"{y}年{m}月{d}日"


def ext(url, label, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{e(url)}" target="_blank" rel="noopener">{e(label)} {icon("external-link")}</a>'


def team_link(place, label, cls="btn"):
    """募集ページへのリンク。place は押した場所の目印(utm_content と計測の両方に使う)。"""
    u = f"{TEAM_URL}?utm_source=dantai&utm_medium=cta&utm_campaign=student_team&utm_content={place}"
    return f'<a class="{cls}" href="{e(u)}" target="_blank" rel="noopener" data-place="{place}">{e(label)} {icon("external-link")}</a>'


def team_box(rel, place, heading="自分の大学で、1人目になる道もあります"):
    return f"""<section class="team-box"><div><p class="own">運営会社の募集</p><h2>{e(heading)}</h2>
<p>ツナカレ学生チームは、企業で働く人と学生がごはんを食べながら話す会を、自分の大学で企画して開くチームです。大学1・2年生なら、どの大学からでも応募できます。</p></div>
<div class="team-act"><a class="btn" href="{rel}team/">どんなチームかを見る {icon('arrow-right')}</a>{team_link(place, '募集ページへ', 'btn sub')}</div></section>"""


def checks(items, ic="check"):
    return '<ul class="checks">' + "".join(f"<li>{icon(ic)}<span>{t}</span></li>" for t in items) + "</ul>"


# 就活相談バナーを置くページ(team/ と keisai/ 以下は置かない。ここに無いページにも置かない)
BANNER_PATHS = ("", "shindan/", "hikaku/", "orgs/", "erabikata/", "gakuchika/")


def shukatsu_banner(rel):
    img = rel + "shukatsu-banner-dantai"
    return (f'<aside class="shukatsu-banner" data-cta="cv_shukatsu_click" data-position="{SHUKATSU_BANNER_POSITION}" aria-label="PR 就活相談のご案内">'
            f'<a href="{e(SHUKATSU_BANNER_URL)}" rel="noopener sponsored" '
            f"onclick=\"window.gtag&&gtag('event','cv_shukatsu_click',{{position:'{SHUKATSU_BANNER_POSITION}'}})\">"
            f'<picture><source media="(max-width: 600px)" srcset="{img}-sp.webp" width="1080" height="720">'
            f'<img src="{img}-pc.webp" width="1440" height="360" alt="{e(SHUKATSU_BANNER_ALT)}" loading="lazy" decoding="async">'
            '</picture></a></aside>')


class Site:
    def __init__(self, out):
        self.out, self.paths = Path(out), []

    def page(self, path, title, body, desc, crumbs=None, head="", bar=""):
        rel = "../" * len([p for p in path.split("/") if p])
        self.paths.append(path)
        url = SITE_BASE + path
        ga = ""
        if GA_MEASUREMENT_ID:
            ga = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>'
                  "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
                  f"gtag('js',new Date());gtag('config','{GA_MEASUREMENT_ID}');</script>")
        nav = "".join(f'<a href="{rel}{h}"{" class=on" if path.startswith(h) else ""}>{t}</a>' for h, t in NAV)
        cr = ""
        if crumbs is not None:
            cr = (f'<nav class="breadcrumb" aria-label="現在の場所"><a href="{rel or "./"}">トップ</a>'
                  + "".join(f' <span>/</span> <a href="{rel}{h}">{e(t)}</a>' for h, t in crumbs) + "</nav>")
        if path:
            body = f'<p class="en">{next(v for k, v in EN.items() if path.startswith(k))}</p>' + body
        banner = shukatsu_banner(rel) if path in BANNER_PATHS or path.startswith("orgs/") else ""
        if banner:
            # 本文 → バナー → 学生チームの帯(team-box) → フッター。帯は下の余白が負で、後ろに置くと重なる
            i = body.rfind('<section class="team-box"')
            body, banner = (body[:i] + banner + body[i:], "") if i >= 0 else (body, banner)
        sticky = f'<div class="sticky"><p>大学1・2年生へ。運営会社の募集</p>{team_link(bar, "学生チームを見る")}</div>' if bar else ""
        html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | {SITE_NAME}</title><meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website">
<meta property="og:url" content="{url}"><meta property="og:site_name" content="{SITE_NAME}"><meta name="twitter:card" content="summary">
<link rel="canonical" href="{url}">{head}{ga}{FONTS}<link rel="stylesheet" href="{rel}style.css"></head>
<body{' class="has-sticky"' if bar else ''}>
<header class="site-header"><div class="header-inner"><a class="brand" href="{rel or './'}">{SITE_NAME}</a><nav class="global-nav" aria-label="メニュー">{nav}</nav></div></header>
<main>{cr}{body}{banner}</main>{sticky}
<footer class="site-footer"><div class="footer-inner"><p class="footer-brand">{SITE_NAME}</p><nav class="footer-nav" aria-label="下部メニュー">{nav}</nav>
<p>このサイトは{COMPANY}が運営しています。学生団体は、了承をいただいてから掲載します。学生チームと就活メンターは、運営会社の募集です。</p>
<p><a href="{rel}keisai/">学生団体の掲載について</a></p><p>お問い合わせ {ext(INSTAGRAM_URL, "Instagram @" + INSTAGRAM_ID)}</p></div></footer>
<script src="{rel}app.js" defer></script></body></html>"""
        f = self.out / path / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html, encoding="utf-8", newline="\n")


def univs(o):
    return o["universities"] or [OTHER_UNIV[0]]


def univ_text(o):
    if o["universities"]:
        return "・".join(o["universities"])
    return "複数大学のインカレ" if o["inter_college"] else "大学名は記事に記載なし"


def exp_chips(o, rel=None):
    r = ""
    for k in o["exp"]:
        name, ic = EXPERIENCES[k][:2]
        r += (f'<a class="chip" href="{rel}orgs/keiken/{k}/">{icon(ic)}{name}</a>' if rel is not None
              else f'<span class="chip">{icon(ic)}{name}</span>')
    return f'<div class="exp{" large" if rel is not None else ""}">{r}</div>'


def card(o, rel):
    us = " ".join(UNIVERSITY_SLUGS.get(u, OTHER_UNIV[1]) for u in univs(o))
    return (f'<article class="card" data-exp="{" ".join(o["exp"])}" data-univ="{us}">{exp_chips(o)}'
            f'<h3><a href="{rel}orgs/{o["slug"]}/">{e(o["display_name"])}</a></h3><p class="meta">{e(univ_text(o))}</p>'
            f'<p>{e(o["points"][0]["text"])}</p></article>')


# 掲載の見本ページに出す、架空の団体
SAMPLE = {"slug": "mihon", "display_name": "見本大学 まち歩き企画団体（架空）", "universities": ["見本大学"], "inter_college": False, "category": "地域・まちづくり",
          "summary": "大学のある町を歩き、商店街の方に話を聞いて、町を紹介する地図と散策イベントをつくる団体です。取材時点で約20名が所属し、企画、取材、デザインの3つの係に分かれて活動しています。",
          "points": [{"text": "1年生も企画の係に入り、イベントの内容を自分で考えて提案できる。"}, {"text": "商店街の方に直接会って話を聞くので、学外の人とのやりとりに慣れていける。"}, {"text": "完成した地図が町で配られ、つくったものが人に届くところまで見られる。"}],
          "exp": ["plan", "outside", "make"], "entry_note": "散策イベントの前の1か月は、週に2回集まります。", "art": {"link": "", "date": ""}}


def org_page(S, o, path, rel, near, mode=""):
    """団体の紹介ページ。mode: sample=架空の見本ページ、preview=団体に送る見本の画像用(公開しない)"""
    a = o["art"]
    asks = [EXPERIENCES[k][3] for k in o["exp"][:2]] + ["活動は週に何回で、忙しい時期はいつですか", "会費のほかに、かかるお金はありますか"]
    note = o.get("entry_note")
    head, top = "", ""
    if mode:
        msg = "この団体は架空です。掲載すると、このような形で載ります。" if mode == "sample" else "ご確認用の見本です。まだ公開していません。"
        head = '<meta name="robots" content="noindex">'
        top = (f'<div class="panel mihon"><h2>掲載の見本</h2><p>{msg}</p></div><h2>一覧での見え方</h2><div class="grid one">{card(o, rel).replace(f"{rel}orgs/{o['slug']}/", "#page")}</div>'
               '<h2 id="page">団体のページ</h2>')
    else:
        ld = json.dumps({"@context": "https://schema.org", "@type": "Organization", "name": o["display_name"], "description": o["summary"]}, ensure_ascii=False)
        head = f'<script type="application/ld+json">{ld}</script>'
    date = f'（{date_jp(a["date"])}公開の記事）' if a["date"] else ""
    article = ext(a["link"], "取材記事の全文を読む", "btn sub") if a["link"] else '<span class="btn sub">取材記事の全文を読む</span>'
    S.page(path, "団体ページの見本" if mode == "sample" else f"{o['display_name']}で積める経験", f"""{top}<h1>{e(o['display_name'])}</h1><p class="meta">{e(univ_text(o))} / {e(o['category'])}</p>
<h2>この団体で積める経験</h2>{exp_chips(o, None if mode else rel)}<p class="note">記事に書かれた活動をもとに、編集部が分類しました。</p>
<h2>どんな活動か</h2><p>{e(o['summary'])}</p><p class="note">人数や実績は取材時点の内容です{date}。</p>
{f'<h2>入る前に知っておくこと</h2><p>{note}</p>' if note else ''}
<h2 id="yosa">この団体のよさ</h2>{checks([e(p['text']) for p in o['points']])}<p>{article}</p>
<div class="panel ask"><h2>{icon('message-circle')} 見学に行くなら、聞きたいこと</h2><ul>{"".join(f'<li>「{q}」</li>' for q in asks)}</ul><p><a href="{rel}erabikata/">見学で聞く10のことをすべて見る</a></p></div>
{f'<h2>似た経験が積める団体</h2><div class="grid">{"".join(card(x, rel) for x in near)}</div>' if near else ''}{team_box(rel, 'org')}""",
           "学生団体の紹介ページの見本です。載せる内容と見え方を確かめられます。" if mode == "sample" else o["summary"][:110],
           [("keisai/", "掲載について"), ("keisai/mihon/", "見本")] if mode == "sample" else [("orgs/", "団体の探し方")], head, bar="" if mode else "org_bar")


def build(out):
    S = Site(out)
    # data/orgs.json には、掲載の了承をもらった団体が入る(publish_orgs.py が書き出す)
    orgs = load("orgs.json")
    for o in orgs:
        o["art"] = o["article"]
    # 企画や立ち上げに関われる団体を先に。大会や公演が中心の団体はその後
    orgs.sort(key=lambda o: o["art"]["date"], reverse=True)
    orgs.sort(key=lambda o: 0 if "zero" in o["exp"] else 1 if "plan" in o["exp"] else 2)
    n = len(orgs)
    by = {k: [o for o in orgs if k in o["exp"]] for k in EXPERIENCES}

    def exp_grid(rel):
        return '<div class="exp-grid">' + "".join(
            f'<a href="{rel}orgs/{f"keiken/{k}/" if by[k] else "#keiken"}"><span class="icon-tile">{icon(v[1])}</span><span><strong>{v[0]}</strong>'
            f'<small>{v[2]}</small>' + (f'<em>{len(by[k])}団体</em>' if by[k] else "") + '</span></a>' for k, v in EXPERIENCES.items()) + "</div>"

    # ---- トップ
    S.page("", "ガクチカのための学生団体の探し方", f"""
<section class="hero"><div><p class="en">FOR STUDENTS</p><h1>ガクチカに自信がない。<br>そこから始める、<br>学生団体選び。</h1>
<p>学生団体に入るか、ほかの手段を選ぶか。自分に合う進め方と、入る前に確かめることがわかります。</p>
<p><a class="btn" href="shindan/">5問で、合う手段を知る {icon('arrow-right')}</a></p></div>
<div class="start"><h2>今の状況から選ぶ</h2>
<a href="hikaku/"><span class="icon-tile">{icon('scale')}</span><span><strong>何から始めるか迷っている</strong><small>学生団体、長期インターン、サークルなど6つを比べる</small></span></a>
<a href="orgs/"><span class="icon-tile">{icon('search')}</span><span><strong>学生団体を探している</strong><small>積みたい経験を決めて、探す場所を知る</small></span></a>
<a href="erabikata/"><span class="icon-tile">{icon('shield-check')}</span><span><strong>気になる団体はあるが、不安</strong><small>見学で聞くことと、注意したい勧誘を確かめる</small></span></a></div></section>
<section class="fact"><p class="big">49.4<small>%</small></p><div><p class="en">DATA</p><h2>自信がない人は、約半数います</h2>
<p>2028年卒の学生への調査では、自分のガクチカに「自信がない」が49.4%、「わからない」が37.5%でした。理由の上位は、経験が少ないと感じることと、どんな経験が評価されるかわからないことです。</p>
<p class="note">{ext(SURVEY, '株式会社学情 2028年卒学生調査')}。2025年11月から12月、回答160件。就職サイトに来た学生が対象です。</p></div></section>
<p class="en">FIND</p><h2>積みたい経験から、団体を選ぶ</h2><p class="lead">団体の名前より先に、入ってから何をするかで選びます。</p>{exp_grid('')}
<p class="en">YOUR STORY</p><h2>面接で話せる経験には、4つの要素がある</h2>
<ol class="four"><li><strong>課題</strong>何がうまくいっていなかったか</li><li><strong>打ち手</strong>自分で考えて、何をしたか</li><li><strong>数字</strong>前と後で、どう変わったか</li><li><strong>学び</strong>次にどう生かすか</li></ol>
<p>役職の名前より、この4つを自分の言葉で話せるかが大事です。団体を選ぶ時も、4つがそろう役割を任されるかを確かめてください。<a href="gakuchika/">活動をガクチカにする方法を見る</a></p>
{team_box('', 'top')}""", "ガクチカのために学生団体を探す大学生へ。積みたい経験からの選び方、長期インターンやサークルとの比較、5問の診断、見学で聞くことをまとめました。")

    # ---- 診断
    qhtml = "".join(f'<fieldset><legend><span>{i}</span>{q}</legend>' + "".join(
        f'<label><input type="radio" name="q{i}" value="{v}"><span>{t}</span></label>' for t, v in ops) + "</fieldset>"
        for i, (q, ops) in enumerate(QUIZ, 1))
    ways = json.dumps({k: {"name": v[0], "fit": v[2], "get": v[3], "hard": v[4], "href": v[7], "label": v[8]} for k, v in WAYS.items()}, ensure_ascii=False)
    S.page("shindan/", "合う手段がわかる5問の診断", f"""<h1>5問で、合う手段を知る</h1>
<p class="lead">学生団体が合うとは限りません。時間、収入、惹かれることから、合いそうな手段を2つ出します。答えはこの画面の中で計算し、送信も保存もしません。</p>
<form id="quiz" class="quiz">{qhtml}<p id="err" role="alert"></p><p><button class="btn" type="submit">結果を見る</button></p></form>
<section id="res" class="hidden" aria-live="polite" tabindex="-1"></section>
<template id="late"><div class="panel"><h3>まず、今ある経験を言葉にする</h3><p>選考が近い時期は、新しく始めるより、今ある経験を4つの要素で書き出すほうが間に合います。</p><p><a class="btn" href="../gakuchika/">書き出し方を見る</a></p><p class="note">後輩の就活を支える側に回りたい方には、{ext(MENTOR_URL, '就活メンターの募集（運営会社）')}があります。</p></div></template>
<script type="application/json" id="ways">{ways}</script>
<noscript><p>診断にはJavaScriptが必要です。<a href="../hikaku/">手段の比較</a>から選べます。</p></noscript>
<p class="note">結果は、編集部が決めた点数のつけ方による目安です。</p>""",
           "学年、時間、収入、惹かれることの5問で、学生団体、長期インターン、サークルなどから合う手段を2つ出します。", [("shindan/", "診断")])

    # ---- 比較
    rows = "".join(f'<tr><th scope="row">{icon(v[1])}{v[0]}</th>' + "".join(f'<td data-l="{h}"><span>{x}</span></td>' for h, x in zip(WAY_HEADS, v[2:7])) + "</tr>" for v in WAYS.values())
    S.page("hikaku/", "学生団体と長期インターン、サークルの比較", f"""<h1>ガクチカのための6つの手段を比べる</h1>
<p class="lead">どれが上ということはありません。使える時間と、話せるようになりたいことから選びます。</p>
<div class="tbl wide"><table><thead><tr><th>手段</th><th>向いている人</th><th>得られるもの</th><th>先に知っておくこと</th><th>時間</th><th>お金</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note">一般的な傾向を編集部がまとめたものです。団体や募集ごとに違うため、参加の前に直接確かめてください。</p>
<h2>迷ったら、こう考える</h2>{checks(['収入を減らせないなら、アルバイトでの工夫か、給与の出る長期インターンから考えます。', '人と一緒に続けたいなら、学生団体を見学します。任される役割を先に聞いてください。', '自分で決めて動きたいなら、立ち上げに関われる場所を選びます。できて間もない団体も候補です。'])}
<p><a class="btn" href="../shindan/">5問の診断で絞る {icon('arrow-right')}</a><a class="btn sub" href="../orgs/">団体の探し方を見る</a></p>
{team_box('../', 'hikaku')}""", "学生団体、長期インターン、サークル、アルバイト、ビジネスコンテスト、自分で立ち上げる。6つの手段を、向いている人と時間、お金で比べます。", [("hikaku/", "手段を比べる")])

    # ---- 団体を探す
    us = {}
    for o in orgs:
        for u in univs(o):
            us[u] = us.get(u, 0) + 1
    opts = "".join(f'<option value="{UNIVERSITY_SLUGS.get(u, OTHER_UNIV[1])}">{e(u)}（{c}）</option>'
                   for u, c in sorted(us.items(), key=lambda x: (x[0] == OTHER_UNIV[0], -x[1], x[0])))
    chips = '<button type="button" data-k="" class="on" aria-pressed="true">すべて</button>' + "".join(
        f'<button type="button" data-k="{k}" aria-pressed="false">{icon(v[1])}{v[0]}</button>' for k, v in EXPERIENCES.items())
    listing = f"""<h2>掲載の了承をいただいた団体</h2><p class="lead">取材した{n}団体です。経験の分類は、記事に書かれた活動をもとに編集部がつけました。今、人を受け入れているかは、各団体に確かめてください。</p>
<div class="filters" id="fl"><p>どんな経験を積みたいですか</p><div class="chips">{chips}</div><label>大学 <select id="uni"><option value="">すべての大学</option>{opts}</select></label><p id="count" class="note" aria-live="polite"></p></div>
<div class="grid" id="grid">{"".join(card(o, '../') for o in orgs)}</div>
<p id="zero" class="panel hidden">条件に合う団体は、まだありません。大学の指定を外すか、<a href="../team/">自分の大学で立ち上げる方法</a>も見てみてください。</p>""" if orgs else ""
    places = [("大学の公認団体の一覧", "大学が把握している団体で、安心して調べられる", "活動の中身や、今の雰囲気までは分かりにくい", "大学の学生支援の窓口か、公式サイト"),
              ("団体の募集をまとめたサイト", "他大学も入れる団体を、地域や分野で探せる", "更新が止まっている団体もあるので、最新の活動日を見る", "検索で「学生団体 募集」と地域名を入れる"),
              ("InstagramやX", "活動の様子や人の雰囲気が分かる", "うまくいっている場面が中心になる。見学で実際を確かめる", "「大学名 学生団体」や活動の分野で検索する"),
              ("先輩や授業の知り合い", "入ってからの実際を聞ける", "知り合いの範囲に限られる", "「途中から入った人はいますか」と聞いてみる")]
    S.page("orgs/", "学生団体の探し方", f"""<h1>学生団体の探し方</h1>
<p class="lead">先に積みたい経験を決めてから探すと、たくさんの団体の中で迷いにくくなります。</p>
<h2 id="keiken">積みたい経験を1つ決める</h2><div class="tbl wide"><table><thead><tr><th>積める経験</th><th>中身</th><th>多い団体</th><th>見学で聞くこと</th></tr></thead><tbody>{"".join(f'<tr><th scope="row">{icon(v[1])}{v[0]}</th><td data-l="中身"><span>{v[2]}</span></td><td data-l="多い団体"><span>{TYPICAL[k]}</span></td><td data-l="見学で聞くこと"><span>「{v[3]}」</span></td></tr>' for k, v in EXPERIENCES.items())}</tbody></table></div>
<h2>探す場所を使い分ける</h2><div class="tbl wide"><table><thead><tr><th>探す場所</th><th>よいところ</th><th>気をつけること</th><th>使い方</th></tr></thead><tbody>{"".join(f'<tr><th scope="row">{p[0]}</th><td data-l="よいところ"><span>{p[1]}</span></td><td data-l="気をつけること"><span>{p[2]}</span></td><td data-l="使い方"><span>{p[3]}</span></td></tr>' for p in places)}</tbody></table></div>
<h2>2つか3つに絞って、話を聞く</h2><p>気になる団体が見つかったら、2つか3つに絞って見学に行きます。比べることで、自分に合う場所が分かりやすくなります。</p><p><a class="btn" href="../erabikata/">見学で聞く10のことを見る {icon('arrow-right')}</a></p>
{listing}<p class="note">学生団体の方へ。このサイトへの掲載は、団体の了承をいただいてから行います。<a href="../keisai/">掲載について</a></p>
{team_box('../', 'orgs', '自分の大学に、合う団体がなかったら')}""",
           "学生団体の探し方。積みたい経験を決め、大学の一覧、募集サイト、SNS、先輩を使い分けて、2つか3つに絞って見学する手順をまとめました。", [("orgs/", "団体の探し方")])
    S.page("keisai/", "学生団体の掲載について", f"""<h1>学生団体の掲載について</h1>
<p class="lead">このサイトでは、団体の了承をいただいてから紹介ページを載せます。了承のない団体は載せません。</p>
<h2>載せるもの、載せないもの</h2><div class="two"><div><h3>載せるもの</h3>{checks(['団体名と大学名', '活動の紹介文', '団体のよさ', '積める経験の分類（編集部がつけます）', '取材記事へのリンク'])}</div>
<div><h3>載せないもの</h3><ul class="plain"><li>団体や活動の写真</li><li>メンバーの氏名と連絡先</li></ul></div></div>
<p><a class="btn sub" href="mihon/">ページの見本を見る {icon('arrow-right')}</a></p>
<h2>掲載までの流れ</h2><ol class="flow"><li><strong>ご連絡</strong>掲載したい旨をお知らせください</li><li><strong>確認</strong>紹介文の案をお送りします</li><li><strong>修正</strong>直したいところを反映します</li><li><strong>掲載</strong>了承をいただいてから載せます</li></ol>
<h2>掲載したあと</h2><p>内容の修正や取り下げは、ご連絡をもとに対応します。</p>
<h2>連絡先</h2><p>掲載のご希望、修正、取り下げは、ツナカレ公式Instagram（@{INSTAGRAM_ID}）のDMで受け付けています。団体名と、ご希望の内容をお送りください。</p><p>{ext(INSTAGRAM_URL, 'InstagramのDMで連絡する', 'btn')}</p>
<p class="note">Instagramを使っていない方は、{ext(CONTACT_URL, 'お問い合わせフォーム')}でも受け付けています。</p>
<p class="note">このサイトは{COMPANY}が運営し、自社の学生チームの募集も案内しています。</p>""",
           "学生団体の掲載は、団体の了承をいただいてから行います。載せる内容、掲載までの流れ、修正と取り下げについて説明します。", [("keisai/", "掲載について")])
    for k, v in EXPERIENCES.items():
        if not by[k]:
            continue
        S.page(f"orgs/keiken/{k}/", f"「{v[0]}」経験が積める学生団体", f"""<h1>「{v[0]}」経験が積める学生団体</h1>
<p class="lead">{v[2]}ができる{len(by[k])}団体です。</p><div class="panel ask"><h2>{icon('message-circle')} 見学で聞いてみる</h2><p>「{v[3]}」</p></div>
<div class="grid">{"".join(card(o, '../../../') for o in by[k])}</div><p><a href="../../">ほかの経験から探す</a></p>{team_box('../../../', 'keiken')}""",
               f"{v[2]}ができる学生団体{len(by[k])}団体を、取材記事をもとに紹介します。", [("orgs/", "団体の探し方"), (f"orgs/keiken/{k}/", v[0])])
    for o in orgs:
        near = sorted((x for x in orgs if x is not o),
                      key=lambda x: -len(set(x["exp"]) & set(o["exp"])) - bool(set(x["universities"]) & set(o["universities"])))[:3]
        org_page(S, o, f"orgs/{o['slug']}/", "../../", near)
    org_page(S, SAMPLE, "keisai/mihon/", "../../", [], "sample")

    # ---- 選び方
    warn = ["他大学の学生や社会人が、責任者になっている", "興味のあることを聞き出してから、それに合わせて誘ってくる", "活動の中心が、カフェやシェアハウスなど大学の外にある",
            "最初に聞いた話と、実際の活動が違う", "団体の成り立ちがはっきりせず、名前がよく変わる"]
    S.page("erabikata/", "学生団体の選び方と、怪しい勧誘の見分け方", f"""<h1>入ってから後悔しない、学生団体の選び方</h1>
<p class="lead">見学は、入るかを決める場所ではなく、確かめる場所です。話を聞いたうえで、断っても問題ありません。</p>
<h2>見学で聞く10のこと</h2><ol class="q10">{"".join(f"<li><strong>{q}</strong><span>{w}</span></li>" for q, w in QUESTIONS)}</ol>
<h2>注意したい勧誘の特徴</h2><p>サークルや勉強会の形をとり、本当の目的を隠して誘う団体があります。大阪大学は、次のような特徴に注意を呼びかけています。</p>{checks(warn, 'triangle-alert')}
<p class="note">{ext(OSAKA, '大阪大学の注意喚起（2016年、英語ページ）')}をもとに要約しました。当てはまると必ず危険というわけではありません。迷ったら、その場で決めずに大学の学生相談の窓口へ相談してください。</p>
<h2>運営会社の募集も、同じ目で見てください</h2><p>ツナカレ学生チームは会社が運営しています。上の「社会人が責任者」に当てはまるので、先にお伝えします。</p>
<dl class="own-dl"><dt>運営</dt><dd>{COMPANY}</dd><dt>すること</dt><dd>企業で働く人と学生がごはんを食べながら話す会の企画と開催、企業への営業、学生の集客</dd><dt>始め方</dt><dd>応募、オンラインで30分の説明、2週間のお試し、本メンバーの順</dd><dt>説明で確かめること</dt><dd>報酬、食事代や交通費の扱い、やめる時の手続き</dd></dl>
<p><a class="btn" href="../team/">学生チームの中身を見る {icon('arrow-right')}</a></p>""",
           "学生団体の見学で聞く10の質問と、大学が注意を呼びかける勧誘の特徴。時間、お金、任される役割の確かめ方をまとめました。", [("erabikata/", "選び方")], bar="erabikata_bar")

    # ---- ガクチカにする
    S.page("gakuchika/", "活動をガクチカにする方法", f"""<h1>活動を、ガクチカにする</h1><p class="lead">終わってから思い出すより、続けている間に少しずつ残すほうが楽です。学生団体でも、アルバイトでも、残し方は同じです。</p>
<h2>4つの要素で残す</h2><div class="tbl"><table><thead><tr><th>要素</th><th>書くこと</th><th>イベント集客の例</th></tr></thead><tbody>
<tr><th scope="row">課題</th><td>何がうまくいっていなかったか。なぜそう分かったか</td><td>前回の参加者は20人。案内を見ていない人が多かった</td></tr>
<tr><th scope="row">打ち手</th><td>自分で考えて、何を変えたか</td><td>授業ごとに声をかける人を決め、案内を1枚にまとめた</td></tr>
<tr><th scope="row">数字</th><td>前と後で、どう変わったか</td><td>参加者が20人から45人になった</td></tr>
<tr><th scope="row">学び</th><td>次にどう生かすか。指摘されて直したこと</td><td>人に頼む時は、目的から伝えるようになった</td></tr></tbody></table></div>
<p class="note">例は、書き方を示すために作ったものです。</p>
<h2>週に3分の記録</h2><p>週の終わりに、この5行を埋めてください。面接の前に読み返すと、話す材料を選びやすくなります。</p>
<div class="memo"><pre id="memo">今週やったこと：
困ったこと、うまくいかなかったこと：
自分で考えて変えたこと：
数字（人数、回数、時間など）：
人に言われて気づいたこと：</pre><button class="btn sub" type="button" id="copy">コピーする</button><span id="copied" class="note" aria-live="polite"></span></div>
<h2>書き方をもっと知る</h2><ul class="plain"><li>{ext(ART + 'gakuseidantai-gakuchika-reibun', '学生団体のガクチカの例文')}</li><li>{ext(ART + 'gakuseidantai-shukatsu-hyoka', '学生団体は就活でどう見られるか')}</li><li>{ext(ART + 'circle-gakuseidantai-chigai', 'サークルと学生団体の違い')}</li></ul>
{team_box('../', 'gakuchika', '4つの要素を、自分で作りにいく')}""",
           "学生団体やアルバイトの活動をガクチカにする方法。課題、打ち手、数字、学びの4つの要素と、週に3分の記録のひな型を紹介します。", [("gakuchika/", "ガクチカにする")])

    # ---- 学生チーム
    S.page("team/", "ツナカレ学生チーム 立ち上げメンバー", f"""<section class="team-hero"><p class="own">運営会社の募集 / 大学1・2年生</p><h1>できあがった団体に入るか。<br>自分の大学で、1人目になるか。</h1>
<p class="lead">ツナカレ学生チームは、企業で働く人と学生が同じ卓でごはんを食べながら話す「ツナカレご飯」を、自分の大学で企画して開くチームです。</p><p>{team_link('team_top', '募集の詳細と応募')}</p></section>
<h2>足りないのは、情報ではなく話す時間</h2><p>企業の情報は、検索すればいくらでも出てきます。それでも進路に迷うのは、人と向き合って話す時間が足りないからだと、私たちは考えています。説明会の資料には載らない話が、ごはんの席では出てきます。その席を用意できるのは、同じキャンパスにいるあなたです。</p>
<h2>4つの要素が、そのまま活動になる</h2><div class="tbl"><table><thead><tr><th>要素</th><th>学生チームでの活動</th></tr></thead><tbody>
<tr><th scope="row">課題</th><td>自分の大学に、企業で働く人と気軽に話せる場がない</td></tr><tr><th scope="row">打ち手</th><td>会を企画し、来てほしい企業に自分で提案し、学生を集める</td></tr>
<tr><th scope="row">数字</th><td>何社に提案し、何回開き、何人が来たか</td></tr><tr><th scope="row">学び</th><td>社会人から受けた指摘と、次の回で直したこと</td></tr></tbody></table></div>
<h2>ほかの手段と比べて</h2><div class="two"><div><h3>学生チームのほうが合う人</h3>{checks(['決まった役割より、自分で決めて動きたい', '社会人に提案する経験を、早いうちにしたい', '決まった活動時間がない形で、授業やサークルと両立したい'])}</div>
<div><h3>ほかの手段のほうが合う人</h3><ul class="plain"><li>決まった給与が必要な人には、長期インターンやアルバイト</li><li>先輩や仲間が大勢いる場所がよい人には、すでにある<a href="../orgs/">学生団体</a></li><li>実績のある組織で役割を学びたい人にも、すでにある学生団体</li></ul></div></div>
<h2>先にお伝えすること</h2><ul class="plain"><li>これから大学ごとに立ち上げる段階です。実績はメンバーと一緒につくります。</li><li>{COMPANY}が運営しています。</li><li>報酬は個別にご相談します。食事代や交通費の扱いも、説明の時に確かめてください。</li><li>決まった活動時間はありませんが、週に1回、30分のオンライン定例があります。</li></ul>
<h2>参加までの流れ</h2><ol class="flow"><li><strong>応募</strong>フォームに答える</li><li><strong>説明</strong>オンラインで30分。話を聞いてから決められる</li><li><strong>お試し</strong>2週間やってみる</li><li><strong>本メンバー</strong>自分の大学で動き始める</li></ol>
<p>{team_link('team_bottom', '募集の詳細と応募')}</p><p class="note">大学3・4年生の方は、{ext(MENTOR_URL, '就活メンターの募集（運営会社）')}をご覧ください。</p>""",
           "自分の大学で、企業で働く人と学生がごはんを食べながら話す会を企画して開くチームです。大学1・2年生の立ち上げメンバーの募集を紹介します。", [("team/", "学生チーム")])
    return S, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "site"))
    out = Path(ap.parse_args().out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    S, n = build(out)
    for f in ("style.css", "app.js", "shukatsu-banner-dantai-pc.webp", "shukatsu-banner-dantai-sp.webp"):
        shutil.copy(STATIC / f, out / f)
    urls = "".join(f"<url><loc>{SITE_BASE}{p}</loc><lastmod>{date.today()}</lastmod></url>" for p in S.paths if p != "keisai/mihon/")
    (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_BASE}sitemap.xml\n", encoding="utf-8")
    print(f"OK: {len(S.paths)} pages / {n} orgs")


if __name__ == "__main__":
    main()
