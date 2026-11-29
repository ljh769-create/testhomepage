#!/usr/bin/env python3
"""네이버 광고 주간 보고(원장님 11/29 '광고 정책 전면 재검토' → 매주 월요일 보고).
- 열쇠: 저장소 밖 ~/.gooddream_naverads.json (customer_id, access_license, secret_key). 커밋 금지. 읽기만 한다(설정 변경 없음).
- 지난 7일 vs 그 전 7일: 캠페인별 노출·클릭·비용·클릭당 비용·평균 순위 + 현재 입찰가·하루 예산.
- 결과는 폰 알림(tools/notify.py)과 ~/Desktop/광고_주간보고.txt 에 남긴다.
사용: python3 tools/ads_weekly.py  [--dry]"""
import base64, datetime, hashlib, hmac, json, os, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYF = Path(os.path.expanduser("~/.gooddream_naverads.json"))


def call(K, method, uri, params=None):
    ts = str(int(time.time() * 1000))
    sig = base64.b64encode(hmac.new(K["secret_key"].encode(), f"{ts}.{method}.{uri}".encode(), hashlib.sha256).digest()).decode()
    url = "https://api.searchad.naver.com" + uri + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(url, method=method, headers={"X-Timestamp": ts, "X-API-KEY": K["access_license"],
                                                            "X-Customer": K["customer_id"], "X-Signature": sig})
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.loads(f.read() or b"null")


def stats(K, cid, since, until):
    d = call(K, "GET", "/stats", {"id": cid, "fields": json.dumps(["impCnt", "clkCnt", "salesAmt", "avgRnk"]),
                                  "timeRange": json.dumps({"since": str(since), "until": str(until)}), "timeIncrement": "allDays"})
    x = (d.get("data") or [{}])[0]
    return {k: x.get(k) or 0 for k in ("impCnt", "clkCnt", "salesAmt", "avgRnk")}


def main():
    if not KEYF.exists():
        print("열쇠 없음 — 건너뜀"); return 0
    K = json.loads(KEYF.read_text())
    today = datetime.date.today()
    a1, a0 = today - datetime.timedelta(days=1), today - datetime.timedelta(days=7)
    b1, b0 = a0 - datetime.timedelta(days=1), a0 - datetime.timedelta(days=7)
    lines = [f"[광고 주간] {a0:%m/%d}~{a1:%m/%d} (그 전 주와 비교)"]
    total = [0, 0, 0, 0]
    for c in call(K, "GET", "/ncc/campaigns"):
        now, before = stats(K, c["nccCampaignId"], a0, a1), stats(K, c["nccCampaignId"], b0, b1)
        if not now["impCnt"] and not before["impCnt"]:
            continue
        cpc = lambda s: round(s["salesAmt"] / s["clkCnt"]) if s["clkCnt"] else 0
        bids = [g.get("bidAmt") for g in call(K, "GET", "/ncc/adgroups", {"nccCampaignId": c["nccCampaignId"]})]
        lines.append(f"· {c['name']}: 클릭 {now['clkCnt']}({now['clkCnt'] - before['clkCnt']:+d}) · 비용 {now['salesAmt']:,}원({now['salesAmt'] - before['salesAmt']:+,}) · "
                     f"클릭당 {cpc(now):,}원(전 {cpc(before):,}) · 순위 {now['avgRnk']:.1f}(전 {before['avgRnk']:.1f}) · 입찰 {bids} · 하루 {c.get('dailyBudget') or 0:,}원")
        total[0] += now["clkCnt"]; total[1] += now["salesAmt"]; total[2] += before["clkCnt"]; total[3] += before["salesAmt"]
    lines.append(f"합계: 클릭 {total[0]}(전 {total[2]}) · 비용 {total[1]:,}원(전 {total[3]:,}원) · 한 달 환산 약 {round(total[1] * 30 / 7 / 10000)}만 원")
    lines.append("판정·조정안은 Claude 에게 '광고 주간 보고 봐줘'.")
    msg = "\n".join(lines)
    print(msg)
    if "--dry" not in sys.argv:
        with open(os.path.expanduser("~/Desktop/광고_주간보고.txt"), "a", encoding="utf-8") as f:
            f.write(msg + "\n\n")
        subprocess.run([sys.executable, str(ROOT / "tools" / "notify.py"), msg], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
