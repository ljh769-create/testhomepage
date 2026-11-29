#!/usr/bin/env python3
"""배포 폴더(_site)에서 어떤 페이지도 쓰지 않는 그림을 뺀다(공개 사이트 1GB 한도, 2026-11-29).
저장소 파일은 건드리지 않는다. GitHub Actions 배포 단계에서만 돌린다:  python tools/prune_site_images.py _site"""
import re, sys
from pathlib import Path
from urllib.parse import unquote

site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
used = set()
for f in site.rglob("*"):
    if f.is_file() and f.suffix in (".html", ".js", ".css", ".json", ".xml", ".txt", ".webmanifest", ".md"):
        for m in re.findall(r"images/([^\s'\"()<>,;\\]+)", f.read_text(encoding="utf-8", errors="ignore")):
            used.add(unquote(m.split("?")[0].split("#")[0]))
gone = kb = 0
for f in (site / "images").rglob("*"):
    if f.is_file() and f.relative_to(site / "images").as_posix() not in used:
        kb += f.stat().st_size // 1024; f.unlink(); gone += 1
total = sum(f.stat().st_size for f in site.rglob("*") if f.is_file()) / 2**20
print(f"쓰지 않는 그림 {gone}개({kb // 1024}MB) 뺌 → 배포 폴더 {total:.0f}MB")
if total > 1000:
    print("::warning::배포 폴더가 1GB에 가깝습니다")
