# -*- coding: utf-8 -*-
"""data/orgs.json の機械照合。
1. evidence が記事本文に実在するか(空白の違いだけは無視)
2. 紹介文の字数(150〜250)・よさ3点・禁止語
3. 記事に出てくる発言者・担当者の氏名が、data/orgs.json と生成HTMLに出ていないか
記事本文と evidence は private/(git対象外)に置く。evidence が無い環境では1を飛ばす。
使い方: python pipeline/verify_data.py [site_dir]"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
BAD = ["自動", "協賛", "スポンサー", "唯一", "だけ", "日本一", "最大", "No.1", "準備中", "→", "／", "：", "※", "株式会社"]
NOT_NAMES = {"取材", "会場", "日時", "メンバー", "取材・執筆", "執筆", "広報局", "渉外局", "運営統括局", "開発局", "店長", "たく", "よりたく", "今の皆", "多くのお客", "学生の皆", "皆", "みな", "お客", "お母", "お父", "おじ", "おば", "先輩", "後輩", "学生", "留学生", "生徒", "子供", "ユーザー", "社会人", "新入生", "OB", "OG"}


def norm(s):
    return re.sub(r"\s+", "", s)


def names_in(text):
    names = set()
    for m in re.finditer(r"(?:^|[の、，,・\s（(])([一-龥々ぁ-んァ-ヶー]{2,5})さん", text, flags=re.M):
        names.add(m.group(1))
    for m in re.finditer(r"^([^\n：:「」。]{1,12})[：:]", text, flags=re.M):
        names.add(m.group(1).strip())
    clean = set()
    for n in names:
        n = re.sub(r"(さん|氏)$", "", n)
        # 「広報担当の星野」のような接頭を取る
        n = re.split(r"[のと]", n)[-1] if re.search(r"(担当|代表|部長|会長|団長|リーダー|責任者)の", n) else n
        n = re.sub(r"^今回は", "", n)
        if re.search(r"[0-9〜月年局]", n):
            continue
        if 2 <= len(n) <= 5 and n not in NOT_NAMES and not re.search(r"(担当|代表|部長|会長|団長|リーダー|責任者|さん|学部|大学)", n):
            clean.add(n)
    return clean


def main():
    orgs = json.loads((ROOT / "private" / "orgs_all.json").read_text(encoding="utf-8"))
    tf, bf = ROOT / "private" / "article_text.json", ROOT / "private" / "orgs_basis.json"
    if not tf.exists():
        print("[error] private/article_text.json がありません。先に fetch_articles.py を実行してください", file=sys.stderr)
        return 1
    texts = json.loads(tf.read_text(encoding="utf-8"))
    basis = json.loads(bf.read_text(encoding="utf-8")) if bf.exists() else {}
    ev_ok = ev_ng = 0
    problems = []
    for o in orgs:
        text = texts.get(o["source_article"], "")
        nt = norm(text)
        if len(o["points"]) != 3:
            problems.append((o["slug"], "points != 3"))
        for ev in basis.get(o["slug"], {}).get("evidence", []):
            if norm(ev) in nt:
                ev_ok += 1
            else:
                ev_ng += 1
                problems.append((o["slug"], "evidence not found: " + ev[:30]))
        if not 150 <= len(o["summary"]) <= 250:
            problems.append((o["slug"], f"summary len {len(o['summary'])}"))
        blob = o["summary"] + "".join(p["text"] for p in o["points"])
        for w in BAD:
            if w in blob:
                problems.append((o["slug"], "bad word " + w))
    print(f"orgs={len(orgs)} evidence 一致={ev_ok} 不一致={ev_ng} 問題={len(problems)}")
    for p in problems:
        print("  ", p)
    # 氏名
    all_names = {}
    for o in orgs:
        for n in names_in(texts.get(o["source_article"], "")):
            all_names.setdefault(n, o["slug"])
    corpus = {"data/orgs.json": (ROOT / "data" / "orgs.json").read_text(encoding="utf-8")}
    for f in SITE.rglob("*.html"):
        corpus[str(f.relative_to(SITE))] = re.sub(r"松本(?=キャンパス|・|市|地区|）|\)|<)|青山(?=学院|キャンパス|・|祭|）|\)|<)", "", f.read_text(encoding="utf-8"))
    hits = []
    for n, s in all_names.items():
        for k, v in corpus.items():
            if n in v:
                hits.append((n, s, k))
    print(f"記事から抽出した氏名候補={len(all_names)} 検査ファイル数={len(corpus)} 出現={len(hits)}")
    for h in hits[:40]:
        print("   HIT", h)
    if "-v" in sys.argv:
        print(sorted(all_names))
    return 1 if problems or hits else 0


if __name__ == "__main__":
    sys.exit(main())
