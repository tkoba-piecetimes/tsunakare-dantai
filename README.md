# ツナカレ 学生団体(第1段)

大学の学生団体を、自社メディアの取材記事をもとに紹介する静的サイト。

- 団体の追加は手作業: `data/orgs.json` に追記(source_article 必須。3点それぞれの根拠の文は `private/orgs_basis.json` に書く)。新しい記事が未登録のときは生成ログに出る(確認済みの記事は `data/reviewed_slugs.json`)。
- イベントは `data/events.json` を読む(項目は pipeline/generate_site.py の load_events を参照)。
- 設定は `pipeline/config.py` の1か所。
- ローカル確認: `python pipeline/generate_site.py && python pipeline/verify_data.py && python pipeline/check_site.py`、`python -m http.server --directory site`
- 記事の更新: `python pipeline/fetch_articles.py`(写真は取得しない。記事の全文と照合の根拠は `private/` に置き、git には入れない)。
