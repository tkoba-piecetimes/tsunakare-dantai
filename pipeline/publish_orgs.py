# -*- coding: utf-8 -*-
"""掲載の了承をもらった団体を data/orgs.json に書き出す(手元のPCで動かす)。
private/approved.json の形: {"slug": {"date": "2026-12-20", "by": "LINE", "summary": "直した紹介文(任意)"}}
了承の記録が無い団体は、サイトにも公開リポジトリにも出さない。取り下げは、記録から消してもう一度動かす。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "private"


def main():
    ok = json.loads((P / "approved.json").read_text(encoding="utf-8"))
    orgs = json.loads((P / "orgs_all.json").read_text(encoding="utf-8"))
    unknown = set(ok) - {o["slug"] for o in orgs}
    if unknown:
        raise SystemExit(f"団体データに無い slug: {sorted(unknown)}")
    out = []
    for o in orgs:
        a = ok.get(o["slug"])
        if not a:
            continue
        if not a.get("date") or not a.get("by"):
            raise SystemExit(f"了承の日付か手段が無い: {o['slug']}")
        o = {k: v for k, v in o.items() if k not in ("excluded", "source_article")}
        o["summary"] = a.get("summary") or o["summary"]
        out.append(o)
    (ROOT / "data" / "orgs.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"了承済み {len(out)} / 全 {len(orgs)}")


if __name__ == "__main__":
    main()
