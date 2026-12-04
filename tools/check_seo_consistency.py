#!/usr/bin/env python3
"""검색 구조 일관성 검사 (2026-12-04 추가). 어긋나면 목록을 보여 주고 종료 코드 1.

1) sitemap.xml 의 모든 주소가 그 페이지의 canonical 과 글자까지 같은지
   (홈은 canonical 이 '/' 인데 sitemap 이 '/index.html' 이던 문제의 재발 방지)
2) videos.html 의 VideoObject 에 필수 항목이 있고 uploadDate 에 시간대가 있으며
   thumbnailUrl·contentUrl 이 사이트 주소이고 파일이 실제로 있는지
build.py 로 sitemap.xml·페이지를 만든 직후에 실행합니다(배포 워크플로가 이 순서로 돕니다).
"""
import json, re, sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
BASE = json.loads((ROOT / "site.json").read_text(encoding="utf-8")).get("base_url", "").rstrip("/")
errors = []

# 1) sitemap ↔ canonical
sitemap = ROOT / "sitemap.xml"
if BASE and sitemap.exists():
    canon_re = re.compile(r"""<link rel=["']canonical["'] href=["']([^"']+)["']""")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap.read_text(encoding="utf-8"))
    for loc in locs:
        path = unquote(urlparse(loc).path)
        rel = (path.lstrip("/") + "index.html") if path.endswith("/") or path == "" else path.lstrip("/")
        f = ROOT / rel
        if not f.exists():
            errors.append(f"사이트맵 주소에 해당하는 파일이 없음: {loc}")
            continue
        m = canon_re.search(f.read_text(encoding="utf-8"))
        if not m:
            errors.append(f"canonical 없음: {loc}")
        elif m.group(1) != loc:
            errors.append(f"사이트맵과 canonical 이 다름: 사이트맵 {loc} / canonical {m.group(1)}")

# 2) VideoObject
videos = ROOT / "videos.html"
if BASE and videos.exists():
    html = videos.read_text(encoding="utf-8")
    tz_date = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})$")
    found = 0
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            errors.append("videos.html: JSON-LD 가 올바른 JSON 이 아님")
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for v in nodes:
            if not isinstance(v, dict) or v.get("@type") != "VideoObject":
                continue
            found += 1
            name = v.get("name", "(이름 없음)")
            for key in ("name", "description", "thumbnailUrl", "contentUrl", "uploadDate"):
                if not v.get(key):
                    errors.append(f"VideoObject '{name}': {key} 없음")
            if v.get("uploadDate") and not tz_date.match(v["uploadDate"]):
                errors.append(f"VideoObject '{name}': uploadDate 는 시간대가 있는 형식이어야 함(예 2026-11-23T00:00:00+09:00): {v['uploadDate']}")
            for key in ("thumbnailUrl", "contentUrl"):
                u = v.get(key, "")
                if u and not u.startswith(BASE + "/"):
                    errors.append(f"VideoObject '{name}': {key} 가 사이트 주소가 아님: {u}")
                elif u and not (ROOT / unquote(urlparse(u).path.lstrip("/"))).exists():
                    errors.append(f"VideoObject '{name}': {key} 파일이 없음: {u}")
    if found == 0:
        errors.append("videos.html 에 VideoObject 가 하나도 없음")

if errors:
    print(f"검색 구조 검사 실패: {len(errors)}건")
    for e in errors[:30]:
        print(" -", e)
    if len(errors) > 30:
        print(f" ... 외 {len(errors) - 30}건")
    sys.exit(1)
print("검색 구조 검사 통과: 사이트맵 주소=canonical, VideoObject 필수 항목·시간대·파일 확인")
