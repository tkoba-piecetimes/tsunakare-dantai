# ツナカレ 学生団体

ガクチカのために学生団体を探す大学生向けのサイト。

- 生成: `python pipeline/generate_site.py`、確認: `python pipeline/check_site.py`
- **団体は、掲載の了承をもらってから載せる。** 了承のない団体は `data/` にも `site/` にも入れない。
- 団体を載せる手順: `private/approved.json` に了承の日付と手段を書き、`python pipeline/publish_orgs.py` で `data/orgs.json` に書き出し、サイトを生成する。取り下げは記録を消して同じ手順。
- `private/` は git の対象外。団体データの全件、記事の本文、根拠、了承の記録を置く。
- 写真とメンバーの氏名は載せない。アイコンは Lucide(`pipeline/icons.py`)。
