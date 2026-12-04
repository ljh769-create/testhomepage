#!/usr/bin/env python3
"""네이버 검색광고 비즈채널 상태 감시 (원장님 12/3 "네이버비즈도 알아서 체크").
- API 로 비즈채널 상태를 읽어 tools/.naver_channel.json 에 남기고, 바뀌면 텔레그램으로 원장님께 알림.
- 재검토 요청 자체는 API 로 못 함(화면 전용) → 노출제한이 이어지면 하루 한 번(09시대)만 다시 알림.
"""
import datetime, json, os, sys, urllib.parse, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ads_weekly as A
STATE = HERE / ".naver_channel.json"
CHAT = "8033222471"

def tg(text):
    env = Path.home() / ".claude/channels/telegram/.env"
    tok = next((l.split("=", 1)[1].strip().strip('"') for l in env.read_text().splitlines() if "TOKEN" in l), "")
    if not tok: return
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=20)

def main():
    kf = Path.home() / ".gooddream_naverads.json"
    if not kf.exists(): return 0
    K = json.loads(kf.read_text())
    now = {c["nccBusinessChannelId"]: f'{c.get("status")}/{c.get("statusReason")}'
           for c in A.call(K, "GET", "/ncc/channels")}
    names = {c["nccBusinessChannelId"]: c.get("channelKey") for c in A.call(K, "GET", "/ncc/channels")}
    # 12/5: 파워링크 소재 심사 결과도 함께 감시(노출제한 문자 받은 뒤)
    for c in A.call(K, "GET", "/ncc/campaigns"):
        if c.get("userLock"): continue
        for g in A.call(K, "GET", "/ncc/adgroups", {"nccCampaignId": c["nccCampaignId"]}):
            for a in A.call(K, "GET", "/ncc/ads", {"nccAdgroupId": g["nccAdgroupId"]}):
                now[a["nccAdId"]] = f'{a.get("status")}/{a.get("statusReason")}'
                names[a["nccAdId"]] = f'{c["name"]} 소재 "{(a.get("ad") or {}).get("description", "")[:20]}…"'
    old = json.loads(STATE.read_text()) if STATE.exists() else {}
    prev = old.get("status", {})
    msgs = [f"· {names[i]}: {prev.get(i, '없음')} → {s}" for i, s in now.items() if prev and prev.get(i) != s]
    today = datetime.date.today().isoformat()
    bad = [names[i] for i, s in now.items() if i.startswith("bsn") and "DISAPPROVED" in s or "UNDER_REVIEW" in s or "INSPECT" in s]
    remind = bad and old.get("reminded") != today and datetime.datetime.now().hour >= 9
    if msgs:
        tg("[네이버 비즈채널 상태 바뀜]\n" + "\n".join(msgs))
    elif remind:
        tg("[네이버 비즈채널] 아직 검토 중이거나 노출제한: " + ", ".join(bad) +
           "\n재검토 요청은 searchad.naver.com → 도구 → 비즈채널 관리에서 원장님이 눌러 주셔야 합니다.")
    STATE.write_text(json.dumps({"checked": datetime.datetime.now().isoformat(timespec="minutes"), "status": now,
                                 "reminded": today if remind else old.get("reminded")}, ensure_ascii=False, indent=1))
    print("비즈채널:", {names[i]: s for i, s in now.items()})
    return 0

if __name__ == "__main__":
    sys.exit(main())
