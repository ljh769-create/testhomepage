#!/usr/bin/env python3
"""실사진 속 광고성 포스터(가격·'본원만의 특별한'·상품 광고·'완치' 문구)를 흐리게 가린다 (의료광고 검수 2026-11-25).
좌표는 사진 가로·세로를 10으로 나눈 값. 같은 사진을 새로 넣거나 다시 만들면 한 번 다시 실행한다(여러 번 돌려도 모양은 같다)."""
import os, sys
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def R(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
MASKS0 = {
    "consult": [R(4.22, 2.3, 5.8, 5.35), R(4.65, 5.3, 5.9, 7.75)],
    "chuna-neck1": [R(1.75, 1.5, 5.68, 4.7)],
    "chuna-neck2": [R(0, 2.05, 3.98, 7.25)],
    "chuna-shoulder": [[(0.6, 0), (5.95, 0), (5.95, .85), (4.95, 1.35), (4.55, 2.4), (4.45, 4.0), (.6, 4.0)]],
    "consult-tablet": [[(1.3, .85), (5.48, .85), (5.48, 4.15), (3.55, 4.15), (3.4, 2.7), (3.22, 2.0), (2.85, 1.65), (2.4, 1.7), (1.98, 2.6), (1.92, 4.15), (1.3, 4.15)]],
    "doc-wst": [[(.2, 3.65), (3.6, 3.65), (3.2, 5.0), (2.88, 6.5), (.2, 6.5)]],
    "doc-room": [[(1.3, 3.65), (5.05, 3.65), (4.75, 4.4), (4.05, 5.05), (1.3, 5.05)]],
    "team-herbset": [R(8.92, 2.4, 10, 6.4), R(7.62, .4, 8.35, 2.9)],
    "treat-vice1": [R(8.18, 0, 10, 3.1)],
    # 2026-11-29 개인정보: 모니터 속 환자 이름·나이·차트번호·촬영일, 진료기록 화면, 다른 기관명, 면허증 이름
    "treat-vice1-monitor": [R(7.95, 3.1, 10, 6.75)],
    "treat-vice2": [R(6.3, 1.95, 9.95, 5.45)],
    "explain-monitor1": [R(6.85, 0, 10, 5.7)],
    "explain-monitor2": [R(6.95, 0, 10, 5.0)],
    "vice-desk-monitor": [R(4.3, 2.95, 5.0, 5.35), R(6.8, 2.35, 7.6, 5.05), R(7.6, 0.55, 9.65, 5.3), R(7.3, 4.5, 8.95, 5.6)],
    "director-desk-monitor": [R(4.25, 2.15, 4.85, 5.0), R(6.4, 2.0, 7.6, 5.0), R(7.7, 0, 10, 5.05)],
    "consult-monitor": [R(0, 2.95, 1.33, 5.65), R(2.8, 3.0, 2.92, 5.6), R(0, 0.3, 0.78, 2.25), R(0, 5.5, 0.3, 7.1)],
    "vice-desk": [R(8.35, 5.65, 10, 9.35)],
    "director-desk": [R(8.35, 5.0, 10, 8.85)],
    "room-device1": [R(0, 0, 3.3, 2.8)],
    "room-device2": [R(0, 0, 3.65, 2.7), R(5.35, 0, 7.35, 2.25), R(3.6, 0, 5.4, .48), R(3.95, 1.95, 6.05, 2.45)],
    "room-entrance": [R(5.75, 2.7, 7.95, 4.2), R(6.35, 5.1, 8.55, 6.95), R(2.52, 4.22, 4.4, 4.92)],
    # 2026-12-04 사진 재점검: MRI 환자정보 머리글, 가격 안내지, 효과 문구 현수막, 광고 포스터
    "explain-xray": [R(7.42, .95, 8.45, 1.62), R(9.05, .2, 9.9, .82)],
    "room-hall1": [R(4.78, 3.32, 5.38, 4.42), R(6.35, 3.58, 6.78, 3.98)],
    "room-bed-hall": [R(6.6, 3.72, 7.2, 4.38)],
    "room-desk": [R(1.5, 5.75, 3.0, 6.65)],
    "room-consult3": [R(1.65, 5.98, 3.05, 6.72)],
    "consult-tablet-monitor": [R(0, 5.98, .36, 8.58), R(.6, 5.98, 1.02, 8.5)],
}
# 2026-11-29: 같은 사진의 추가 가림(-monitor)은 원래 키에 합친다
MASKS = {}
for _k, _v in MASKS0.items():
    MASKS.setdefault(_k.removesuffix("-monitor"), []).extend(_v)
# images/ 바로 아래·gallery 의 사진 (.jpg·.webp). 다시 가린 뒤에는 해당 images/thumb/ 파일을 지우고 tools/make_thumbs.py 실행.
OTHER = {
    "banner-herbroom-1": [R(8.5, 1.8, 10, 10)],
    "banner-herbroom-2": [R(4.9, 0, 8.25, 10)],
    "banner-herbroom-3": [R(2.35, 0, 5.65, 10)],
    "clinic-herbroom": [R(5.15, .6, 7.35, 7.4)],
    "gallery/entrance1": MASKS["room-entrance"],
    "gallery/entrance2": [R(6.12, 5.5, 7.98, 6.98), R(5.52, 3.02, 6.42, 5.55), R(0, 2.82, .75, 5.38)],
}
def apply(path, polys):
    im = Image.open(path).convert("RGB"); w, h = im.size
    m = Image.new("L", im.size, 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([(x * w / 10, y * h / 10) for x, y in p], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w / 300))
    soft = im.resize((max(1, w // 40), max(1, h // 40)), Image.BILINEAR).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(w / 110))
    out = Image.composite(soft, im, m)
    out.save(path, quality=88) if path.endswith(".jpg") else out.save(path, "WEBP", quality=84, method=6)
if __name__ == "__main__":
    n = 0
    for k, polys in ({} if "--other" in sys.argv else MASKS).items():
        for suf in (".jpg", "-sm.jpg", ".webp", "-sm.webp"):
            p = os.path.join(ROOT, "images", "real", k + suf)
            if os.path.exists(p): apply(p, polys); n += 1
    for k, polys in OTHER.items():
        for suf in (".jpg", ".webp"):
            p = os.path.join(ROOT, "images", k + suf)
            if os.path.exists(p) and "--other" in sys.argv: apply(p, polys); n += 1
    print("가린 파일", n)
