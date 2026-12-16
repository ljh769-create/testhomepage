#!/usr/bin/env python3
"""2026-12-05 원장님이 보낸 실사진 묶음(카톡 '홈페이지블로그용' 폴더, 410장 → 중복 빼고 340장)에서 쓸 만한 사진 중 다른 세션이 먼저 올린 35장(r6-*)과 겹치지 않는 81장을 웹용으로 만든다.
사용: python3 tools/prep_real3.py ~/Downloads/홈페이지블로그용
결과: images/real/<이름>.jpg(1600)·-sm.jpg(1024)·.webp·-sm.webp, images/thumb/real_<이름>.jpg(640x360), content/real_photos.json(사진 목록·설명)
- 위치 정보 등 사진 속 기록(EXIF)은 지운다(다시 저장할 때 넣지 않음).
- 가림: 효과·'본원만의 특별한'·가격 문구 포스터, '명확한 효과' 입간판 글자를 흐리게(좌표는 가로·세로 10분율).
- 왕진 사진(r5-homevisit-*)은 2026-12-06 원장님이 '환자 동의받음'을 확인해 주셔서 얼굴을 가리지 않고 쓴다(거의 같은 4장은 뺌).
- 뺀 것(쓰지 않음): 이미 사이트에 있는 사진 23장, 상담 중 환자 얼굴, 열화상 화면(환자 몸), 회식·개인 사진, 아이,
  다른 지점·예전 이름 간판(4층 5334, 상도동 명함), 공사 중 사진, 효과 문구가 큰 방송 화면, 환자 편지 벽(치료 경험담), 현금이 보이는 사진."""
import json, os, sys
from PIL import Image, ImageOps, ImageFilter, ImageDraw
Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = {"doctor": "의료진", "chuna": "추나·진료", "space": "원내 공간", "herb": "약제실·탕전", "gongjin": "공진단 만들기",
       "exterior": "찾아오는 길", "media": "방송·언론", "farm": "약초밭", "homevisit": "왕진"}
R6CAT = {"의료진": "doctor", "진료 공간": "space", "치료실": "space", "약제실": "herb", "진료 모습": "chuna", "편의 시설": "space", "오시는 길": "exterior"}
PICK = {
    'r5-director-scrubs-hall': ('01.jpg', 'doctor', '진료복 차림으로 원내 복도에 선 대표원장', []),
    'r5-director-reception': ('04.jpg', 'doctor', '접수대 옆에 선 대표원장', [(4.8, 2.75, 8.3, 4.6)]),
    'r5-director-office-seated': ('07.jpg', 'doctor', '책장 앞 원장실 책상에 앉은 대표원장', [(2.55, 2.0, 3.6, 3.4), (2.55, 3.4, 2.95, 6.0), (4.7, 2.65, 9.7, 3.75)]),
    'r5-director-office-pc': ('11.jpg', 'doctor', '원장실에서 진료 기록을 살피는 대표원장', [(3.8, 1.2, 5.55, 4.4), (7.2, 2.7, 10, 4.6)]),
    'r5-director-office-smile': ('13.jpg', 'doctor', '원장실 책상 앞에서 웃는 대표원장', [(2.4, 0.6, 3.05, 3.0), (2.4, 0.6, 3.6, 1.6), (4.15, 2.25, 8.4, 3.65)]),
    'r5-director-consult': ('14.jpg', 'doctor', '원장실에서 마주 앉아 상담하는 대표원장', [(4.3, 1.0, 6.3, 2.95), (7.3, 1.9, 10, 3.4)]),
    'r5-director-spine-model': ('08.jpg', 'doctor', '척추·골반 모형으로 설명하는 대표원장', [(0.6, 1.0, 1.55, 2.9), (5.1, 1.9, 6.6, 4.2)]),
    'r5-director-explain-hands': ('09.jpg', 'doctor', '손짓으로 설명하는 대표원장', []),
    'r5-doctor-entrance': ('KakaoTalk_Image_2026-12-05-22-56-21_017.jpeg', 'doctor', '원내 입구 쪽에 선 원장', [(4.65, 5.2, 5.95, 8.1)]),
    'r5-doctor-seated': ('KakaoTalk_Photo_2026-12-05-22-55-15 001.jpeg', 'doctor', '원내 입구 의자에 앉은 원장', [(6.55, 4.2, 7.75, 10), (8.8, 9.3, 10, 10)]),
    'r5-director-desk-spine': ('KakaoTalk_Photo_2026-12-05-22-54-13 016.jpeg', 'doctor', '척추 모형이 놓인 진료실 책상 앞의 대표원장', []),
    'r5-director-desk-spine-2': ('KakaoTalk_Photo_2026-12-05-22-54-14 017.jpeg', 'doctor', '척추 모형 옆 진료실 책상에 앉은 대표원장', []),
    'r5-director-herb-room': ('KakaoTalk_Photo_2026-12-05-23-01-32 001.jpeg', 'doctor', '약재장 앞의 대표원장', []),
    'r5-director-herb-room-2': ('KakaoTalk_Photo_2026-12-05-23-01-32 003.jpeg', 'doctor', '약재 병이 놓인 약제실의 대표원장', []),
    'r5-director-study': ('KakaoTalk_Photo_2026-12-05-23-01-32 002.jpeg', 'doctor', '책장 앞 원장실의 대표원장', []),
    'r5-chuna-table': ('10.jpg', 'chuna', '추나 치료대에서 자세를 잡아 주는 대표원장', [(0, 2.3, 4.3, 4.8)]),
    'r5-chuna-practice-1': ('KakaoTalk_Photo_2026-12-05-23-00-12 001.jpeg', 'chuna', '의료진이 서로 추나 자세를 맞춰 보는 연습 시간', []),
    'r5-chuna-practice-3': ('KakaoTalk_Photo_2026-12-05-23-00-12 008.jpeg', 'chuna', '추나 치료대에서 자세를 잡는 연습', []),
    'r5-chuna-practice-4': ('KakaoTalk_Photo_2026-12-05-23-00-12 011.jpeg', 'chuna', '의료진끼리 추나 동작을 맞춰 보는 모습', []),
    'r5-bed-room-curtain': ('KakaoTalk_Photo_2026-12-05-22-50-14 003.jpeg', 'space', '커튼을 걷은 치료 침상과 장비', []),
    'r5-bed-room-device': ('KakaoTalk_Photo_2026-12-05-22-50-14 004.jpeg', 'space', '침상 옆 치료 장비와 커튼', []),
    'r5-front-desk': ('KakaoTalk_Photo_2026-12-05-22-50-15 005.jpeg', 'space', '접수 데스크 안쪽에서 본 원내', []),
    'r5-shockwave-bed': ('KakaoTalk_Photo_2026-12-05-22-50-15 006 복사본.jpeg', 'space', '침상과 치료 장비가 있는 처치실', [(2.8, 3.5, 5.2, 6.0)]),
    'r5-treat-room-dark': ('KakaoTalk_Photo_2026-12-05-22-50-16 007.jpeg', 'space', '장비가 놓인 1인 처치 공간', []),
    'r5-treat-room-curtain': ('KakaoTalk_Photo_2026-12-05-22-50-16 008.jpeg', 'space', '회색 커튼으로 나뉜 침상 공간', []),
    'r5-consult-room-d': ('KakaoTalk_Photo_2026-12-05-22-52-16 015.jpeg', 'space', '진료 책상·초음파·추나대가 있는 진료실 전경', []),
    'r5-consult-room-e': ('KakaoTalk_Photo_2026-12-05-22-52-16 017.jpeg', 'space', '진료 책상과 장비가 놓인 진료실', []),
    'r5-consult-room-f': ('KakaoTalk_Photo_2026-12-05-22-54-00 003.jpeg', 'space', '모니터 여러 대와 초음파가 있는 진료실', [(0, 0, 1.7, 2.6), (7.0, 0.6, 8.9, 3.2)]),
    'r5-staff-room-prep': ('KakaoTalk_Photo_2026-12-05-22-54-01 004.jpeg', 'space', '진료 준비 중인 의료진', []),
    'r5-new-room-glass': ('KakaoTalk_Photo_2026-12-05-22-57-11 003.jpeg', 'space', '유리문 너머의 진료실', []),
    'r5-new-bed-room-2': ('KakaoTalk_Photo_2026-12-05-22-57-13 010.jpeg', 'space', '커튼과 침상이 있는 새 치료실', []),
    'r5-new-hall': ('KakaoTalk_Photo_2026-12-05-22-58-47 006.jpeg', 'space', '유리 칸막이 복도와 대기 공간', []),
    'r5-new-consult': ('KakaoTalk_Photo_2026-12-05-22-58-48 007.jpeg', 'space', '책장이 있는 새 상담실', []),
    'r5-new-consult-door': ('KakaoTalk_Photo_2026-12-05-22-58-48 008.jpeg', 'space', '유리문 너머 상담실', []),
    'r5-new-hall-2': ('KakaoTalk_Photo_2026-12-05-22-58-49 009.jpeg', 'space', '유리 칸막이로 나뉜 진료 공간', []),
    'r5-new-bed-hall': ('KakaoTalk_Photo_2026-12-05-22-58-49 010.jpeg', 'space', '침상이 놓인 밝은 치료실', []),
    'r5-curtain-beds-2': ('KakaoTalk_Photo_2026-12-05-22-59-34 010.jpeg', 'space', '조용한 커튼 침상 구역', []),
    'r5-new-exam-device': ('KakaoTalk_Photo_2026-12-05-22-59-12 003.jpeg', 'space', '검사 장비가 놓인 작은 방', []),
    'r5-restroom-1': ('KakaoTalk_Photo_2026-12-05-23-03-50 003.jpeg', 'space', '새로 고친 원내 화장실', []),
    'r5-restroom-3': ('KakaoTalk_Photo_2026-12-05-23-03-50 006.jpeg', 'space', '원내 화장실 입구', []),
    'r5-herb-fridge-2': ('KakaoTalk_Photo_2026-12-05-22-58-49 011.jpeg', 'herb', '약재 냉장고와 조리대', []),
    'r5-herb-prep': ('KakaoTalk_Photo_2026-12-05-22-58-52 016.jpeg', 'herb', '약재 냉장고와 달임 솥이 있는 약제실', []),
    'r5-herb-prep-2': ('KakaoTalk_Photo_2026-12-05-22-59-12 001.jpeg', 'herb', '약재 냉장고 앞 달임 준비대', []),
    'r5-herb-prep-3': ('KakaoTalk_Photo_2026-12-05-22-59-12 002.jpeg', 'herb', '약제실 전경', []),
    'r5-herb-pouch': ('KakaoTalk_Photo_2026-12-05-22-51-43 012.jpeg', 'herb', "'따뜻하게 하루 2번' 복용 안내가 적힌 한약 봉투", []),
    'r5-gongjin-check': ('KakaoTalk_Image_2026-12-05-22-56-03_007.jpeg', 'gongjin', '공진단을 하나씩 살펴보는 원장들', [(4.9, 0, 8.3, 1.3)]),
    'r5-gongjin-check-2': ('KakaoTalk_Image_2026-12-05-22-56-26_021.jpeg', 'gongjin', '장갑을 끼고 공진단 재료를 다루는 원장', [(4.6, 0, 6.6, 2.3)]),
    'r5-gongjin-wrap-2': ('KakaoTalk_Photo_2026-12-05-22-51-41 006.jpeg', 'gongjin', '쟁반에 줄지어 놓인 공진단', []),
    'r5-gongjin-wrap-4': ('KakaoTalk_Photo_2026-12-05-22-51-41 008.jpeg', 'gongjin', '의료진이 함께하는 공진단 포장', []),
    'r5-herb-boxes': ('KakaoTalk_Photo_2026-12-05-22-51-42 009.jpeg', 'gongjin', '포장을 마친 한약 상자', []),
    'r5-gongjin-clean-1': ('KakaoTalk_Photo_2026-12-05-23-01-33 007.jpeg', 'gongjin', '위생복을 입고 공진단을 빚는 대표원장', []),
    'r5-gongjin-clean-2': ('KakaoTalk_Photo_2026-12-05-23-03-55.jpeg', 'gongjin', '위생복 차림으로 공진단 쟁반을 든 대표원장', []),
    'r5-gongjin-clean-4': ('KakaoTalk_Photo_2026-12-05-23-04-11 003.jpeg', 'gongjin', '위생모를 쓴 대표원장', []),
    'r5-antler-seal': ('KakaoTalk_Photo_2026-12-05-23-02-05 012.jpeg', 'gongjin', '녹용 원산지 표시 인증 스티커', []),
    'r5-sign-street': ('KakaoTalk_Photo_2026-12-05-22-50-38 015.jpeg', 'exterior', '골목 입구의 3층 안내 입간판', []),
    'r5-sign-street-2': ('KakaoTalk_Photo_2026-12-05-22-50-38 016.jpeg', 'exterior', '건물 앞 안내 입간판', []),
    'r5-street-snow': ('KakaoTalk_Photo_2026-12-05-22-58-45 002.jpeg', 'exterior', '눈 덮인 한의원 앞 거리', []),
    'r5-sign-snow-2': ('KakaoTalk_Photo_2026-12-05-22-58-46 003.jpeg', 'exterior', '눈 내린 골목의 한의원 안내판', []),
    'r5-sign-night-2': ('KakaoTalk_Photo_2026-12-05-22-59-32 003.jpeg', 'exterior', '밤에 불이 켜진 입구 안내판', []),
    'r5-tv-panel': ('KakaoTalk_Photo_2026-12-05-22-50-32 003.png', 'media', '건강 프로그램 패널로 출연한 대표원장', []),
    'r5-tv-solo': ('KakaoTalk_Photo_2026-12-05-22-50-33 005.png', 'media', '방송에서 보약을 설명하는 대표원장', []),
    'r5-tv-spine-exam': ('KakaoTalk_Photo_2026-12-05-22-50-34 006.png', 'media', '방송에서 척추 질환 진단 도구를 설명하는 장면', []),
    'r5-tv-musk': ('KakaoTalk_Photo_2026-12-05-22-50-34 008.png', 'media', '방송에서 사향을 설명하는 장면', []),
    'r5-video-gongjin': ('KakaoTalk_Photo_2026-12-05-22-50-36 012.png', 'media', '영상에서 공진단을 설명하는 대표원장', []),
    'r5-video-gongjin-2': ('KakaoTalk_Photo_2026-12-05-22-50-37 013.png', 'media', '영상 강의 중인 대표원장', []),
    'r5-video-qa': ('KakaoTalk_Photo_2026-12-05-22-50-37 014.png', 'media', '영상 질문에 답하는 대표원장', []),
    'r5-tv-studio': ('KakaoTalk_Photo_2026-12-05-22-52-32 004.jpeg', 'media', '방송 스튜디오에서 출연진과 함께', []),
    'r5-tv-reflux': ('KakaoTalk_Photo_2026-12-05-23-02-36 001.jpeg', 'media', '방송에서 역류성 식도염과 추나를 설명하는 장면', []),
    'r5-tv-studio-2': ('KakaoTalk_Photo_2026-12-05-23-02-37 003.jpeg', 'media', '방송 스튜디오에서 함께 출연한 의료진', []),
    'r5-tv-tmj': ('KakaoTalk_Photo_2026-12-05-23-02-37 005.png', 'media', '방송에서 턱관절 이야기를 하는 장면', []),
    'r5-tv-accident': ('KakaoTalk_Photo_2026-12-05-23-02-37 006.png', 'media', '방송에서 교통사고 후유증을 설명하는 장면', []),
    'r5-tv-closeup': ('KakaoTalk_Photo_2026-12-05-23-02-37 011.jpeg', 'media', '방송 화면 속 대표원장', []),
    'r5-tv-studio-3': ('KakaoTalk_Photo_2026-12-05-23-03-07 001.jpeg', 'media', '방송 녹화를 마치고 출연진과 함께', []),
    'r5-magazine': ('KakaoTalk_Photo_2026-12-05-23-03-08 006.jpeg', 'media', '잡지에 실린 대표원장 인터뷰', []),
    'r5-show-card': ('KakaoTalk_Photo_2026-12-05-23-00-34 009.jpeg', 'media', "'한방이 답이다' 출연 카드를 든 대표원장", []),
    'r5-show-card-2': ('KakaoTalk_Photo_2026-12-05-23-00-34 011.jpeg', 'media', "'한방이 답이다' 녹화 날의 대표원장", []),
    'r5-farm-peony': ('KakaoTalk_Photo_2026-12-05-23-02-00 001.jpeg', 'farm', '작약이 핀 약초밭의 대표원장', []),
    'r5-farm-peony-2': ('KakaoTalk_Photo_2026-12-05-23-02-01 003.jpeg', 'farm', '작약꽃 사이에 선 대표원장', []),
    'r5-farm-peony-3': ('KakaoTalk_Photo_2026-12-05-23-02-01 004.jpeg', 'farm', '약초밭에서 작약을 살피는 대표원장', []),
    'r5-farm-herb': ('KakaoTalk_Photo_2026-12-05-23-02-03 007.jpeg', 'farm', '약초밭 이랑 사이의 대표원장', []),
    'r5-farm-wide': ('KakaoTalk_Photo_2026-12-05-23-02-05 011.jpeg', 'farm', '약초밭 전경과 대표원장', []),
    'r5-homevisit-hands': ('KakaoTalk_Photo_2026-12-05-22-52-15 001.jpeg', 'homevisit', '왕진 가서 어르신의 손을 잡고 살피는 대표원장', []),
    'r5-homevisit-leg': ('KakaoTalk_Photo_2026-12-05-22-52-16 003.jpeg', 'homevisit', '방바닥에 누운 어르신의 다리를 살피는 대표원장', []),
    'r5-homevisit-arms': ('KakaoTalk_Photo_2026-12-05-22-52-16 004.jpeg', 'homevisit', '어르신과 두 손을 맞잡고 팔 움직임을 보는 왕진', []),
    'r5-homevisit-knee': ('KakaoTalk_Photo_2026-12-05-22-52-16 005.jpeg', 'homevisit', '침대에 나란히 앉아 무릎을 살피는 왕진', []),
    'r5-homevisit-floor': ('KakaoTalk_Photo_2026-12-05-22-52-16 006.jpeg', 'homevisit', '방바닥에 누운 어르신을 살피는 왕진', []),
    'r5-homevisit-talk': ('KakaoTalk_Photo_2026-12-05-22-52-16 007.jpeg', 'homevisit', '방에 앉은 어르신과 눈을 맞추며 이야기하는 대표원장', []),
    'r5-homevisit-shoulder': ('KakaoTalk_Photo_2026-12-05-22-52-16 008.jpeg', 'homevisit', '소파에 앉은 어르신의 목과 어깨를 살피는 대표원장', []),
    'r5-homevisit-sofa': ('KakaoTalk_Photo_2026-12-05-22-52-16 009.jpeg', 'homevisit', '소파에 앉은 어르신 곁에서 무릎을 살피는 대표원장', []),
    'r5-homevisit-arm': ('KakaoTalk_Photo_2026-12-05-22-52-16 012.jpeg', 'homevisit', '누운 어르신의 팔을 살피는 대표원장', []),
    'r5-homevisit-mat': ('KakaoTalk_Photo_2026-12-05-22-52-16 018.jpeg', 'homevisit', '매트에 누운 어르신 곁에서 치료하는 왕진', []),
    'r5-homevisit-stretch': ('KakaoTalk_Photo_2026-12-05-22-52-16 019.jpeg', 'homevisit', '앉은 어르신의 팔을 당겨 움직임을 보는 대표원장', []),
}


def mask(im, boxes):
    if not boxes:
        return im
    w, h = im.size
    bl = im.filter(ImageFilter.GaussianBlur(max(w, h) / 70))
    m = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1 in boxes:
        d.rectangle([x0 * w / 10, y0 * h / 10, x1 * w / 10, y1 * h / 10], fill=255)
    return Image.composite(bl, im, m.filter(ImageFilter.GaussianBlur(4)))


def main(src):
    os.makedirs(f"{ROOT}/images/real", exist_ok=True)
    os.makedirs(f"{ROOT}/images/thumb", exist_ok=True)
    out = []
    for name, (f, cat, alt, boxes) in PICK.items():
        p = os.path.join(src, f)
        if not os.path.exists(p):
            print("없음", f); continue
        im = mask(ImageOps.exif_transpose(Image.open(p)).convert("RGB"), boxes)
        for suf, size, q in (("", 1600, 80), ("-sm", 1024, 74)):
            t = im.copy(); t.thumbnail((size, size))
            t.save(f"{ROOT}/images/real/{name}{suf}.jpg", quality=q, optimize=True, progressive=True)
            t.save(f"{ROOT}/images/real/{name}{suf}.webp", quality=q - 2, method=6)
        big = im.copy(); big.thumbnail((1600, 1600))
        ImageOps.fit(im, (640, 360), centering=(0.5, 0.35)).save(f"{ROOT}/images/thumb/real_{name}.jpg", quality=74, optimize=True, progressive=True)
        out.append({"name": name, "src": f"images/real/{name}.webp", "cat": cat, "cat_ko": CAT[cat], "alt": alt,
                    "w": big.width, "h": big.height, "masked": bool(boxes)})
    # 같은 날 다른 세션이 먼저 올린 r6-* 사진도 목록에 함께 싣는다(설명은 content/gallery.json 것 그대로)
    for g in json.load(open(f"{ROOT}/content/gallery.json", encoding="utf-8")):
        n = os.path.basename(g["src"]).rsplit(".", 1)[0]
        if n.startswith("r6-") and os.path.exists(f"{ROOT}/{g['src']}"):
            w, h = Image.open(f"{ROOT}/{g['src']}").size
            out.append({"name": n, "src": g["src"], "cat": R6CAT.get(g["cat"], "space"), "cat_ko": g["cat"], "alt": g["alt"], "w": w, "h": h, "masked": False})
    with open(f"{ROOT}/content/real_photos.json", "w", encoding="utf-8") as fp:
        json.dump({"_설명": "실제 한의원 사진 목록(2026-12-05 원장님 제공분, tools/prep_real3.py). 글에 넣을 때 alt 를 그대로 쓰고, 사진에 없는 내용을 설명에 덧붙이지 않는다. "
                   "doctor 의 '대표원장'은 이종호 원장. 'r5-doctor-*'·'r5-homevisit-*'(왕진, 환자 동의 확인 2026-12-06)·공진단 사진의 다른 원장은 이름을 쓰지 않는다. media 는 방송·영상 화면이라 작게, 출처(방송)를 밝혀 쓴다.",
                   "photos": out}, fp, ensure_ascii=False, indent=1)
    print("done", len(out))


if __name__ == "__main__":
    main(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Downloads/홈페이지블로그용"))
