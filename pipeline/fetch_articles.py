# -*- coding: utf-8 -*-
"""自社メディアの取材記事(university-students)を WordPress REST から取得し private/articles.json を更新する。
失敗したら既存データを維持する。写真は取得しない。
本文は氏名を含むため data/ には入れず、照合用に private/(git対象外)へ置く。"""
import html as htmlmod
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "private" / "articles.json"
TEXT = ROOT / "private" / "article_text.json"
API = "https://media.tunakare.jp/wp-json/wp/v2/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def get(url):
    time.sleep(1.0)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def to_text(h):
    h = re.sub(r"<(script|style).*?</\1>", "", h, flags=re.S)
    h = re.sub(r"</(p|h\d|li|div|blockquote|tr)>|<br\s*/?>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = htmlmod.unescape(h)
    return "\n".join(l.strip() for l in h.split("\n") if l.strip())


def main():
    items = []
    try:
        page = 1
        while True:
            try:
                batch = get(f"{API}university-students?per_page=100&page={page}&_fields=id,slug,date,modified,title,link,content")
            except urllib.error.HTTPError as e:
                if e.code == 400 and page > 1:
                    break
                raise
            items += batch
            if len(batch) < 100:
                break
            page += 1
    except Exception as e:  # noqa: BLE001
        print(f"[error] REST取得に失敗。既存データを維持します: {e}", file=sys.stderr)
        return 0
    if len(items) < 100:
        print("[error] 件数が少なすぎるため既存データを維持します", file=sys.stderr)
        return 0
    out = []
    for it in items:
        slug = it["slug"]
        out.append({
            "id": it["id"], "slug": slug, "date": it["date"][:10],
            "title": htmlmod.unescape(re.sub(r"<[^>]+>", "", it["title"]["rendered"])),
            "link": it["link"],
        })
    out.sort(key=lambda a: (a["date"], a["id"]), reverse=True)
    TEXT.parent.mkdir(exist_ok=True)
    TEXT.write_text(json.dumps({it["slug"]: to_text(it["content"]["rendered"]) for it in items}, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"articles={len(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
