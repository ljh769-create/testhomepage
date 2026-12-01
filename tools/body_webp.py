#!/usr/bin/env python3
"""images/body 의 JPG 를 WebP 로 바꾸고 JPG 를 지운다(저장소·공개 사이트 1GB 한도, 2026-11-29).
대표 그림의 작은 JPG(<slug>-1-sm.jpg)만 카톡·SNS 미리보기용으로 남긴다. build.py 는 WebP 를 먼저, 없으면 JPG 를 쓴다.
새 그림을 images/body 에 옮긴 뒤 한 번 돌리면 된다:  python3 tools/body_webp.py"""
import glob, os
from multiprocessing import Pool
from PIL import Image


def conv(f):
    w = f[:-4] + ".webp"
    if not os.path.exists(w):
        Image.open(f).save(w, "WEBP", quality=74, method=6)   # 12/1: 배포 폴더가 1GB 에 가까워져 새 그림은 조금 더 줄임
    if os.path.getsize(w) > 1000 and not f.endswith("-1-sm.jpg"):
        os.remove(f)
    return f


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    fs = sorted(glob.glob("images/body/*.jpg"))
    with Pool(8) as p:
        list(p.imap_unordered(conv, fs, 64))
    print(f"JPG {len(fs)}개 처리, 남은 JPG {len(glob.glob('images/body/*.jpg'))}개(대표 미리보기용)")
