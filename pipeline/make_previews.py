# -*- coding: utf-8 -*-
"""団体に送る掲載見本の HTML を private/previews/ に作る(公開しない)。"""
import json
import shutil
from generate_site import ROOT, Site, org_page

out = ROOT / "private" / "previews"
shutil.rmtree(out, ignore_errors=True)
S = Site(out)
orgs = [o for o in json.loads((ROOT / "private" / "orgs_all.json").read_text(encoding="utf-8")) if not o["excluded"]]
for o in orgs:
    o["art"] = o["article"]
    org_page(S, o, f"orgs/{o['slug']}/", "../../", [], "preview")
for f in (ROOT / "static").iterdir():
    shutil.copy(f, out / f.name)
n = 0
for f in out.glob("orgs/*/index.html"):
    t = f.read_text(encoding="utf-8")
    n += "大学名は記事に記載なし" in t
    f.write_text(t.replace("大学名は記事に記載なし", "大学名をお知らせください"), encoding="utf-8", newline="\n")
print(len(orgs), "大学名を尋ねる団体", n)
