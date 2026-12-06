#!/usr/bin/env python3
"""GA4 조회·클릭 자료 → content/_views.json (원장님 최상위 원칙 ① 데이터 연결, 2026-11-28)

사용:  python3 tools/ga4_views.py            (최근 28일)
       python3 tools/ga4_views.py --days 7   (최근 7일)

- 서비스 계정 열쇠: 저장소 밖 ~/.gooddream_ga4.json (커밋 금지). 없으면 아무것도 안 하고 끝난다.
- GA4 속성: site.json 의 ga4_property (없으면 565405666).
- 결과 content/_views.json 은 .gitignore (공개 저장소에 올리지 않음). auto_prompt 4-2-1 '많이 본 글부터 보강'이 이 파일을 쓴다.
- 외부 라이브러리 없이 표준 라이브러리 + openssl(맥 기본)로 서명한다.
"""
import base64, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = Path(os.path.expanduser(os.environ.get("GOODDREAM_GA4_KEY", "~/.gooddream_ga4.json")))
OUT = ROOT / "content" / "_views.json"
CTA_EVENTS = ("kakao_click", "booking_click", "call_click")


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def token(key, scope):
    now = int(time.time())
    head = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    body = b64(json.dumps({"iss": key["client_email"], "scope": scope, "aud": key["token_uri"],
                           "iat": now, "exp": now + 3000}).encode())
    msg = f"{head}.{body}".encode()
    fd, pem = tempfile.mkstemp(prefix="ga4k_", dir=os.path.expanduser("~"))
    try:
        os.chmod(pem, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(key["private_key"])
        sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", pem], input=msg, capture_output=True, check=True).stdout
    finally:
        os.remove(pem)
    data = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": f"{head}.{body}.{b64(sig)}"}).encode()
    with urllib.request.urlopen(urllib.request.Request(key["token_uri"], data=data), timeout=30) as r:
        return json.load(r)["access_token"]


def report(tok, prop, req):
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport"
    r = urllib.request.Request(url, data=json.dumps(req).encode(),
                               headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.load(resp).get("rows", [])


def slug_of(path):
    name = path.rstrip("/").rsplit("/", 1)[-1]
    return name[:-5] if name.endswith(".html") else (name or "index")


def main():
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 28
    if not KEY.exists():
        print(f"열쇠 파일 없음({KEY}) — 건너뜀"); return 0
    key = json.loads(KEY.read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    prop = str(cfg.get("ga4_property", "565405666"))
    tok = token(key, "https://www.googleapis.com/auth/analytics.readonly")
    rng = [{"startDate": f"{days}daysAgo", "endDate": "today"}]
    pages = {}
    for row in report(tok, prop, {"dateRanges": rng, "dimensions": [{"name": "pagePath"}],
                                   "metrics": [{"name": "screenPageViews"}, {"name": "activeUsers"}, {"name": "userEngagementDuration"}],
                                   "limit": 5000}):
        path = row["dimensionValues"][0]["value"]
        v, u, eng = (float(x["value"]) for x in row["metricValues"])
        pages[path] = {"views": int(v), "users": int(u), "engage_sec_per_view": round(eng / v, 1) if v else 0}
    for row in report(tok, prop, {"dateRanges": rng, "dimensions": [{"name": "pagePath"}, {"name": "eventName"}],
                                   "metrics": [{"name": "eventCount"}],
                                   "dimensionFilter": {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(CTA_EVENTS)}}},
                                   "limit": 5000}):
        path, ev = (x["value"] for x in row["dimensionValues"])
        pages.setdefault(path, {"views": 0, "users": 0, "engage_sec_per_view": 0})[ev] = int(row["metricValues"][0]["value"])
    if "/index.html" in pages:   # 홈은 '/' 와 '/index.html' 두 주소로 잡히므로 합친다(users 는 겹칠 수 있어 근삿값)
        a, b = pages.setdefault("/", {"views": 0, "users": 0, "engage_sec_per_view": 0}), pages.pop("/index.html")
        sec = a["engage_sec_per_view"] * a["views"] + b["engage_sec_per_view"] * b["views"]
        for k in ("views", "users", *CTA_EVENTS):
            if k in a or k in b:
                a[k] = a.get(k, 0) + b.get(k, 0)
        a["engage_sec_per_view"] = round(sec / a["views"], 1) if a["views"] else 0
    for p in pages.values():
        p["cta"] = sum(p.get(e, 0) for e in CTA_EVENTS)
    # 클릭 위치별(홈 상담 클릭 개선용). GA4 에 맞춤 측정기준으로 등록된 것만 조회되고, 없으면 건너뛴다.
    cta_where = {}
    for dim in ("customEvent:cta_position", "customEvent:link_location"):
        try:
            for row in report(tok, prop, {"dateRanges": rng,
                                           "dimensions": [{"name": "pagePath"}, {"name": dim}, {"name": "eventName"}],
                                           "metrics": [{"name": "eventCount"}],
                                           "dimensionFilter": {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(CTA_EVENTS)}}},
                                           "limit": 5000}):
                path, loc, ev = (x["value"] for x in row["dimensionValues"])
                if loc in ("", "(not set)"):
                    continue
                if path == "/index.html":
                    path = "/"
                d = cta_where.setdefault(dim.split(":")[1], {}).setdefault(path, {})
                d[f"{loc} · {ev}"] = d.get(f"{loc} · {ev}", 0) + int(row["metricValues"][0]["value"])
        except urllib.error.HTTPError:
            pass
    order = sorted(pages, key=lambda k: (-pages[k]["views"], k))
    out = {"generated": time.strftime("%Y-%m-%d %H:%M"), "days": days, "property": prop,
           "note": "GA4 최근 N일. views=조회, cta=카톡+예약+전화 클릭. 보강 순서는 views 순(auto_prompt 4-2-1), 문의 개선은 cta/views 비율로.",
           "by_views": [slug_of(k) for k in order if "/guide/" in k and slug_of(k) != "index"],   # 글만(분류 대표 페이지 제외)
           "cta_where": cta_where,   # {측정기준: {경로: {"위치 · 이벤트": 횟수}}} — 비어 있으면 GA4 맞춤 정의 미등록
           "pages": {k: pages[k] for k in order}}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tv = sum(p["views"] for p in pages.values()); tc = sum(p["cta"] for p in pages.values())
    print(f"최근 {days}일: 페이지 {len(pages)}개, 조회 {tv}, 카톡·예약·전화 클릭 {tc} → {OUT.relative_to(ROOT)}")
    for k in order[:10]:
        p = pages[k]
        print(f"  {p['views']:>5}회  클릭 {p['cta']:>3}  {k}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:300]
        hint = " — GA4 관리 > 속성 액세스 관리에 서비스 계정이 '뷰어'로 추가됐는지 확인" if e.code == 403 else ""
        print(f"GA4 요청 실패 {e.code}{hint}: {detail}", file=sys.stderr)
        sys.exit(1)
