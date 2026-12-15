# -*- coding: utf-8 -*-
"""生成物の確認: サイト内リンク切れ・禁止語・協賛/企業名の混入。"""
import re
import sys
from pathlib import Path
from urllib.parse import urldefrag, urlparse

SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "site"
BAD_WORDS = ["自動", "協賛", "スポンサー", "TUNAKARE", "唯一", "だけ", "日本一", "準備中", "最大級",
             "株式会社", "有限会社", "合同会社", "（株）", "㈱", "募集中"]


def main():
    broken, bad = [], []
    pages = list(SITE.rglob("*.html"))
    for f in pages:
        h = f.read_text(encoding="utf-8")
        # 取材記事の題名(元記事の表記)は禁止語の検査から外す
        text = re.sub(r"<script.*?</script>|<style.*?</style>|<span class=\"at\">.*?</span>", "", h, flags=re.S).replace("株式会社PieceTimes", "").replace("株式会社学情", "")
        for w in BAD_WORDS:
            if w in text:
                bad.append((str(f.relative_to(SITE)), w))
        for href in re.findall(r'(?:href|src)="([^"]+)"', h):
            u = urlparse(href)
            if u.scheme or href.startswith(("mailto:", "#")):
                continue
            t = (f.parent / urldefrag(u.path)[0]).resolve()
            if t.is_dir():
                t = t / "index.html"
            if not t.exists():
                broken.append((str(f.relative_to(SITE)), href))
    print(f"pages={len(pages)} broken_links={len(broken)} bad_words={len(bad)}")
    for b in broken[:20]:
        print("BROKEN", b)
    for b in bad[:30]:
        print("BAD", b)
    return 1 if broken or bad else 0


if __name__ == "__main__":
    sys.exit(main())
