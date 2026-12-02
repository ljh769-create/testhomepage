#!/usr/bin/env python3
"""서치콘솔 검색어·페이지 자료 → content/_gsc.json (원장님 최상위 원칙 ① 데이터 연결, 2026-12-02 연결)
- 열쇠는 ga4_views.py 와 같은 서비스 계정(~/.gooddream_ga4.json, 서치콘솔 '제한됨' 사용자).
- 최근 28일(서치콘솔은 2~3일 늦음): 검색어 상위 100, 페이지 상위 100, 검색어×페이지 상위 200.
- 결과는 공개 저장소에 올리지 않는다(.gitignore). 보강 순서·주간 보고에 쓴다.
"""
import datetime, json, os, sys, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ga4_views as G
SITE = "https://gooddreamclinic.com/"
OUT = ROOT / "content" / "_gsc.json"

def q(tok, dims, n, a, b):
    u = "https://www.googleapis.com/webmasters/v3/sites/" + urllib.parse.quote(SITE, safe="") + "/searchAnalytics/query"
    r = urllib.request.Request(u, data=json.dumps({"startDate": a, "endDate": b, "dimensions": dims, "rowLimit": n}).encode(),
                               headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return [{"k": x["keys"], "clicks": x["clicks"], "imp": x["impressions"], "pos": round(x["position"], 1)}
                for x in json.load(resp).get("rows", [])]

def main():
    if not G.KEY.exists():
        print("열쇠 없음 — 건너뜀"); return 0
    key = json.loads(G.KEY.read_text(encoding="utf-8"))
    tok = G.token(key, "https://www.googleapis.com/auth/webmasters.readonly")
    b = datetime.date.today() - datetime.timedelta(days=3); a = b - datetime.timedelta(days=27)
    a, b = a.isoformat(), b.isoformat()
    out = {"site": SITE, "from": a, "to": b, "made": datetime.datetime.now().isoformat(timespec="minutes"),
           "queries": q(tok, ["query"], 100, a, b), "pages": q(tok, ["page"], 100, a, b),
           "query_page": q(tok, ["query", "page"], 200, a, b)}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    t = sum(x["clicks"] for x in out["pages"]); i = sum(x["imp"] for x in out["pages"])
    print(f"서치콘솔 {a}~{b}: 클릭 {t:.0f} · 노출 {i:.0f} · 검색어 {len(out['queries'])}개 → {OUT.name}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
