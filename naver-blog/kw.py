# kw.py — 네이버 검색광고 API 키워드 도구: 월간 검색량(PC/모바일) 조회. 키는 ~/.config/naver-searchad.env (저장소 밖)
# F='불면|잠' N=30 python3 kw.py 상도동한의원 불면증 ...   (한 번에 최대 5개 힌트, 연관 키워드까지 출력)
import sys, time, hmac, hashlib, base64, json, urllib.request, urllib.parse, os
env = dict(l.strip().split('=',1) for l in open(os.path.expanduser('~/.config/naver-searchad.env')) if '=' in l)
def call(path, params):
    ts = str(int(time.time()*1000))
    sig = base64.b64encode(hmac.new(env['NAVER_AD_SECRET'].encode(), f"{ts}.GET.{path}".encode(), hashlib.sha256).digest()).decode()
    req = urllib.request.Request('https://api.searchad.naver.com'+path+'?'+urllib.parse.urlencode(params),
        headers={'X-Timestamp':ts,'X-API-KEY':env['NAVER_AD_ACCESS_LICENSE'],'X-Customer':env['NAVER_AD_CUSTOMER_ID'],'X-Signature':sig})
    return json.load(urllib.request.urlopen(req, timeout=20))
hints = [h.replace(' ','') for h in sys.argv[1:6]]
r = call('/keywordstool', {'hintKeywords': ','.join(hints), 'showDetail': 1})
rows = r['keywordList']
def n(v): return 5 if v == '< 10' else int(v)
rows.sort(key=lambda x: -(n(x['monthlyPcQcCnt'])+n(x['monthlyMobileQcCnt'])))
lim = int(os.environ.get('N', 40))
import re
if os.environ.get('F'): rows=[x for x in rows if re.search(os.environ['F'], x['relKeyword'])]  # F='한의원|불면' 처럼 거르기
print('키워드\t월검색(PC+모바일)\tPC\t모바일\t경쟁')
for x in rows[:lim]:
    print(f"{x['relKeyword']}\t{n(x['monthlyPcQcCnt'])+n(x['monthlyMobileQcCnt'])}\t{x['monthlyPcQcCnt']}\t{x['monthlyMobileQcCnt']}\t{x.get('compIdx','')}")
