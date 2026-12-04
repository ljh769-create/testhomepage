#!/usr/bin/env python3
"""배포 폴더(_site)가 한도(1GB)에 가까워졌을 때만 본문 그림을 줄인다(2026-12-04).
저장소 파일은 건드리지 않는다. GitHub Actions 배포 단계에서 prune_site_images.py 다음에 돌린다:
    python tools/shrink_site_images.py _site [기준MB=950]
기준보다 작으면 아무것도 하지 않는다. 크면 images/body 의 WebP 를 큰 그림 1200px, 작은 그림(-sm) 800px 로 줄인다."""
import sys
from multiprocessing import Pool
from pathlib import Path


def shrink(f):
    from PIL import Image
    width = 800 if f.stem.endswith("-sm") else 1200
    im = Image.open(f)
    if im.width <= width:
        return 0
    before = f.stat().st_size
    tmp = f.with_suffix(".tmp")
    im.convert("RGB").resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(tmp, "WEBP", quality=72, method=4)
    saved = before - tmp.stat().st_size
    if saved > 0:
        tmp.replace(f)
        return saved
    tmp.unlink()
    return 0


def total_mb(site):
    return sum(f.stat().st_size for f in site.rglob("*") if f.is_file()) / 2**20


if __name__ == "__main__":
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 950
    now = total_mb(site)
    if now <= limit:
        print(f"배포 폴더 {now:.0f}MB — 기준 {limit:.0f}MB 이하라 그림을 줄이지 않음")
        sys.exit(0)
    with Pool() as p:
        saved = sum(p.map(shrink, sorted((site / "images" / "body").glob("*.webp")), 32))
    print(f"본문 그림 {saved / 2**20:.0f}MB 줄임 → 배포 폴더 {total_mb(site):.0f}MB")
