// premium.mjs — 프리미엄 블로그 그림 생성기 (cards.mjs 는 그대로 두고 따로 씀)
// 사용: node premium.mjs <slug>   → cards-premium/<slug>.json → images/<slug>/01.png(jpg) …
// 종류: coverPhoto / photo / five / chapter / check / compare / quote / steps / warn / selfcheck / note / info
// 사진 src 는 hanui/images/real/ 기준 파일 이름(예: "director-portrait.jpg")
//
// 카드마다 쓸 수 있는 선택 항목 (없어도 예전 JSON 그대로 그려짐)
//   k: 0~4        원칙 색 [금·세이지·남색·자주·적] — chapter 숫자 색 + 카드 맨 위 6px 띠
//   brand: "…"    이 카드만 아래 글씨 바꾸기 / staff: true → "좋은꿈참사랑한의원 의료진"
//   photo·coverPhoto 의 who 가 대표원장이 아니면 자동으로 "의료진" 표기
//   chapter: pos(사진 위치, 기본 "50% 50%"), label(한글 권장 — 서수 뒤에 붙음)
//   quote: zoom(얼굴 확대, 예 2.6), pos(얼굴 위치, 예 "50% 37%")
//   check: mark "box"(기본) | "q" | "dot" | "num"
//   five: focus 0~4 → 그 항목만 강조, 나머지 흐리게
// 상자형 카드(check/steps/warn/compare/selfcheck/info/five)는 내용 길이를 재서 1080 또는 1350(4:5) 높이를 자동 선택.
// 찍은 뒤 아래 글씨(.brand/.pg)가 가려지거나 내용이 겹치면 ⚠️ 줄을 찍음 (전체 실행은 계속).
// PREMIUM_DUMP=<폴더> 를 주면 카드별 HTML 을 그 폴더에 저장 (검사 도구용).
import { chromium } from 'playwright';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REAL = path.join(__dirname, '..', 'images', 'real');
const slug = process.argv[2];
if (!slug) { console.error('사용: node premium.mjs <slug>'); process.exit(1); }
// slug 대신 .json 파일 경로를 줘도 됨 (시험용) → 결과는 PREMIUM_OUT 또는 images/<파일이름>
const specFile = slug.endsWith('.json') ? path.resolve(slug) : path.join(__dirname, 'cards-premium', `${slug}.json`);
const spec = JSON.parse(fs.readFileSync(specFile, 'utf8'));
const NAME = path.basename(specFile, '.json');
const outDir = process.env.PREMIUM_OUT || path.join(__dirname, 'images', NAME);
fs.mkdirSync(outDir, { recursive: true });
const DUMP = process.env.PREMIUM_DUMP;
if (DUMP) fs.mkdirSync(DUMP, { recursive: true });

// 숫자와 단위·앞말이 줄 끝에서 떨어지지 않게 (약 200m, 하루 3회, 3 회 …)
const UNIT = '(?:분|회|번|개|시간|시|일|주|개월|달|년|세|살|층|호|잔|컵|초|도|명|곳|가지|kg|km|cm|mm|m|%)';
const bind = (s) => s
  .replace(/(^|[\s(·])([가-힣]{1,2}) (?=[~\d])/g, '$1$2 ')
  .replace(new RegExp(`(\\d) (?=${UNIT})`, 'g'), '$1 ');
const esc = (s) => bind(String(s ?? '')).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>');
const MIME = { '.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp' };
const img = (f) => `data:image/${MIME[path.extname(f).toLowerCase()] || 'jpeg'};base64,${fs.readFileSync(path.join(REAL, f)).toString('base64')}`;
const BRAND = spec.brand || '좋은꿈참사랑한의원 · 대표원장 이종호';
const STAFF = '좋은꿈참사랑한의원 의료진';
const isDirector = (who) => /대표원장|이종호/.test(String(who));
const brandOf = (card) => card.brand
  || ((card.staff || (['photo', 'coverPhoto'].includes(card.type) && card.who && !isDirector(card.who))) ? STAFF : BRAND);

// 얼굴이 원을 채우도록 알려진 인물 사진의 기본 확대·위치 (quote 카드에 zoom/pos 가 없을 때)
const FOCAL = { 'director-portrait.jpg': [3.6, '50% 35%'], 'director-portrait-sm.jpg': [3.6, '50% 35%'], 'director-portrait.webp': [3.6, '50% 35%'] };

// 글꼴: 이 컴퓨터에 Pretendard / Noto Serif KR 이 깔려 있으면 그것을, 없으면 애플 기본 글꼴 (인터넷에서 받지 않음)
const fontDirs = [path.join(os.homedir(), 'Library', 'Fonts'), '/Library/Fonts'];
const has = (re) => fontDirs.some((d) => { try { return fs.readdirSync(d).some((f) => re.test(f)); } catch { return false; } });
const HAS_PRETENDARD = has(/pretendard/i);
const HAS_NOTO_SERIF = has(/notoserif(kr|cjk)|noto serif (kr|cjk)/i);
const SANS = `${HAS_PRETENDARD ? "'Pretendard','Pretendard Variable'," : ''}'Apple SD Gothic Neo','Malgun Gothic',sans-serif`;
const SERIF = `${HAS_NOTO_SERIF ? "'Noto Serif KR','Noto Serif CJK KR'," : ''}'AppleMyungjo','Nanum Myeongjo',serif`;

const C = { ivory: '#F7F2EA', paper: '#FFFDF9', ink: '#1F2A37', sub: '#6A6358', gold: '#A8834A', goldSoft: '#EFE3CF',
  sage: '#5C7A68', sageSoft: '#E3ECE5', navy: '#22334A', red: '#A6402F', redSoft: '#F6E2DC' };
// [선·면 색, 옅은 바탕, 옅은 바탕 위 글자색(대비 4.5:1 이상)]
const ACC = { gold: [C.gold, C.goldSoft, '#7A5C2E'], sage: [C.sage, C.sageSoft, '#46604F'], navy: [C.navy, '#DDE3EC', C.navy], red: [C.red, C.redSoft, C.red] };
const K = [C.gold, C.sage, C.navy, '#8A6A8E', C.red]; // 다섯 원칙 색
const K_ON_NAVY = [C.gold, '#93B49F', '#A9BCD4', '#BFA0C2', '#D98A78']; // 남색 바탕 위에서 읽히는 같은 계열
const kIdx = (card) => (Number.isInteger(card.k) && card.k >= 0 && card.k <= 4 ? card.k : null);
const ORD = ['첫째', '둘째', '셋째', '넷째', '다섯째', '여섯째', '일곱째', '여덟째', '아홉째', '열째'];
const EN_ORD = /^(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|CHAPTER)$/i;

// 좋은꿈 — 가는 선 초승달 (남색 카드 아래 모서리)
const MOON = (color, size = 76, op = 0.42) => `<svg class="moon" aria-hidden="true" viewBox="0 0 100 100" width="${size}" height="${size}" style="opacity:${op}">
  <path d="M48.45 12.03A38 38 0 1 0 85.41 63.78A32 32 0 1 1 48.45 12.03Z" fill="none" stroke="${color}" stroke-width="1.8" stroke-linejoin="round"/>
  <circle cx="80" cy="22" r="2.2" fill="${color}"/></svg>`;

const FOOT_RESERVE = 132; // 상자형 카드에서 내용과 아래 글씨 사이 확보 높이

const base = (w, h) => `*{box-sizing:border-box;margin:0;padding:0}
html,body{width:${w}px;height:${h}px;overflow:hidden}
body{position:relative;font-family:${SANS};color:${C.ink};word-break:keep-all;overflow-wrap:break-word;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.serif{font-family:${SERIF};font-weight:600;letter-spacing:-.5px}
.brand,.pg{position:absolute;bottom:40px;z-index:50;font-size:28px;line-height:1.2;color:${C.sub}}
.brand{left:72px;letter-spacing:0}
.pg{right:72px;letter-spacing:1px;font-variant-numeric:tabular-nums}
.kick{display:inline-block;font-size:28px;font-weight:700;letter-spacing:.5px;line-height:1.3;padding:11px 24px;border-radius:999px}
.krule{position:absolute;left:0;right:0;top:0;height:6px;z-index:40}
.moon{position:absolute;z-index:5;pointer-events:none}`;

function page(card, i, n, H, probe = false) {
  const [acc, soft, deep] = ACC[card.accent || 'gold'] || ACC.gold;
  const W = 1080;
  const k = kIdx(card);
  const rule = k !== null ? `<div class="krule" style="background:${K[k]}"></div>` : '';
  const foot = `${rule}<div class="brand">${esc(brandOf(card))}</div><div class="pg">${String(i).padStart(2, '0')} / ${String(n).padStart(2, '0')}</div>`;

  // 상자형: 위에 제목, 아래 목록. probe 때는 자연 높이를 재고, 실제 찍을 때는 남는 높이를 목록 간격·위아래로 나눠 균형을 잡음
  const box = (inner, bg = C.ivory) => ({ W, H, mode: 'choose', html: `<style>${base(W, H)}
    .wrap{position:absolute;left:0;right:0;top:0;${probe ? '' : 'bottom:0;'}background:${bg};padding:96px 88px 0;display:flex;flex-direction:column}
    body{background:${bg}}
    h2{font-size:56px;line-height:1.3;font-weight:800;letter-spacing:-1px}
    .lead{font-size:36px;line-height:1.55;color:${C.sub};margin-top:20px}
    .list{list-style:none;margin-top:44px;display:flex;flex-direction:column;gap:22px}
    .list>li{display:flex;gap:24px;align-items:flex-start;font-size:38px;line-height:1.42;background:${C.paper};border-radius:22px;padding:26px 32px;box-shadow:0 2px 6px rgba(31,42,55,.05)}
    .n{flex:none;width:54px;height:54px;border-radius:50%;background:${acc};color:#fff;font-weight:800;font-size:29px;display:flex;align-items:center;justify-content:center;margin-top:0}
    .bx{flex:none;width:40px;height:40px;border:4px solid ${acc};border-radius:10px;margin-top:7px}
    .dot{flex:none;width:16px;height:16px;border-radius:50%;background:${acc};margin-top:20px}
    .qm{flex:none;width:44px;font-family:${SERIF};font-size:50px;line-height:54px;font-weight:600;color:#7A5C2E;text-align:center}
  </style><div class="wrap fit bal">${inner}</div>${foot}` });

  switch (card.type) {
    case 'coverPhoto': return { W, H: 1350, mode: 'fixed', html: `<style>${base(W, 1350)}
      .bg{position:absolute;inset:0;background:url(${img(card.src)}) center ${card.pos || '30%'}/cover}
      .sh{position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,24,30,0) 26%,rgba(20,24,30,.62) 50%,rgba(20,24,30,.8) 68%,rgba(20,24,30,.94) 100%)}
      .tx{position:absolute;left:80px;right:80px;bottom:150px;color:#fff}
      .kick{background:${C.gold};color:#fff}
      h1{font-size:72px;line-height:1.25;font-weight:800;letter-spacing:-1.5px;margin-top:30px;text-shadow:0 2px 18px rgba(0,0,0,.25)}
      .s{font-size:36px;line-height:1.5;margin-top:26px;color:#EDE4D3}
      .brand,.pg{color:#D9CFBE}</style>
      <div class="bg"></div><div class="sh"></div><div class="tx fit">${card.kicker ? `<span class="kick">${esc(card.kicker)}</span>` : ''}<h1>${esc(card.title)}</h1>${card.sub ? `<div class="s">${esc(card.sub)}</div>` : ''}</div>${foot}` };

    case 'photo': return { W, H, mode: 'photo', html: `<style>${base(W, H)}
      body{background:${C.ivory}}
      .ph{position:absolute;left:0;top:0;width:${W}px;height:760px;background:url(${img(card.src)}) center ${card.pos || '50%'}/cover}
      .fit{position:absolute;left:72px;right:72px;top:792px}
      .cap{font-size:34px;line-height:1.42;color:${C.ink};display:flex;gap:20px;align-items:flex-start}
      .cap:before{content:'';width:36px;height:3px;background:${C.gold};flex:none;margin-top:23px}
      .brand,.pg{bottom:24px;font-size:24px}</style>
      <div class="ph"></div><div class="fit"><div class="cap">${esc(card.caption)}</div></div>${foot}` };

    case 'chapter': {
      const ph = !!card.src;
      const num = parseInt(String(card.num ?? '').replace(/\D/g, ''), 10);
      const ord = /^\d+$/.test(String(card.num ?? '').trim()) && num >= 1 && num <= 10 ? ORD[num - 1] : '';
      // 영어만으로 된 label(FIRST, WHAT, NECK · SHOULDER …)은 쓰지 않음 — 한글 label 만 서수 뒤에 붙임
      const lab = card.label && !EN_ORD.test(String(card.label).trim()) && /[가-힣]/.test(card.label) ? String(card.label) : '';
      const labTxt = [ord, lab].filter(Boolean).join(' · ');
      const numColor = k !== null ? K_ON_NAVY[k] : C.gold;
      const PW = 560; // 사진 판 너비
      return { W, H: 1080, mode: 'fixed', html: `<style>${base(W, 1080)}
      body{background:${C.navy};color:#fff}
      ${ph ? `.ph{position:absolute;right:0;top:0;width:${PW}px;height:1080px;background:url(${img(card.src)}) ${card.pos || '50% 50%'}/cover;filter:saturate(.9) contrast(1.05)}
      .fade{position:absolute;right:0;top:0;width:${PW}px;height:1080px;background:linear-gradient(90deg,${C.navy} 0%,rgba(34,51,74,.78) 8%,rgba(34,51,74,.34) 18%,rgba(34,51,74,0) 28%)}
      .fade2{position:absolute;right:0;bottom:0;width:${PW}px;height:190px;background:linear-gradient(0deg,${C.navy} 0%,rgba(34,51,74,.86) 38%,rgba(34,51,74,0) 100%)}
      .pg{background:rgba(26,38,56,.78);color:#E6EBF1;padding:8px 18px;border-radius:999px;right:56px;bottom:32px}` : ''}
      .tx{position:absolute;left:88px;top:96px;bottom:${FOOT_RESERVE}px;width:${ph ? W - PW - 88 : 820}px;display:flex;flex-direction:column;justify-content:center}
      .num{font-size:${ph ? 190 : 220}px;line-height:.9;color:${numColor};letter-spacing:-2px}
      .lab{font-size:28px;letter-spacing:1px;color:#C9BBA2;margin-top:28px;font-weight:600}
      h2{font-size:84px;line-height:1.18;font-weight:800;margin-top:34px;letter-spacing:-2px}
      .s{font-size:34px;line-height:1.55;color:#D6DCE4;margin-top:32px}
      .brand{color:#9FAFC2}${ph ? '' : `.pg{color:#9FAFC2}`}
      .moon{${ph ? `left:${W - PW - 92}px;top:84px` : 'right:84px;bottom:112px'}}</style>
      ${ph ? '<div class="ph"></div><div class="fade"></div><div class="fade2"></div>' : ''}${MOON('#D8C39A', ph ? 60 : 84, ph ? 0.38 : 0.42)}
      <div class="tx fit"><div class="num serif">${esc(card.num)}</div>${labTxt ? `<div class="lab">${esc(labTxt)}</div>` : ''}<h2 class="autofit" data-min="56" data-lines="3">${esc(card.title)}</h2>${card.sub ? `<div class="s">${esc(card.sub)}</div>` : ''}</div>${foot}` };
    }

    case 'five': {
      const f = Number.isInteger(card.focus) ? card.focus : null;
      return box(`${card.kicker ? `<div><span class="kick" style="background:${soft};color:${deep}">${esc(card.kicker)}</span></div>` : ''}
      <h2 style="margin-top:28px">${esc(card.title)}</h2>
      <div class="list" style="gap:18px">
      ${card.items.map((x, j) => `<div style="background:${C.paper};border-radius:24px;padding:26px 32px;display:flex;gap:28px;align-items:center;box-shadow:${f === j ? `inset 0 0 0 3px ${K[j % 5]},` : ''}0 2px 6px rgba(31,42,55,.05);${f !== null && f !== j ? 'opacity:.45;' : ''}">
        <div style="flex:none;width:76px;height:76px;border-radius:50%;background:${K[j % 5]};color:#fff;font-size:36px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1;display:flex;align-items:center;justify-content:center">${j + 1}</div>
        <div><div style="font-size:42px;font-weight:800;line-height:1.25;letter-spacing:-.5px">${esc(x.t)}</div>${x.d ? `<div style="font-size:32px;color:${C.sub};margin-top:8px;line-height:1.42">${esc(x.d)}</div>` : ''}</div></div>`).join('')}
      </div>`);
    }

    case 'check': case 'steps': case 'warn': {
      const warn = card.type === 'warn';
      const [a2] = warn ? ACC.red : [acc];
      const m = card.type === 'steps' ? 'num' : card.type === 'warn' ? 'dot' : (card.mark || 'box');
      const mark = (j) => m === 'num' ? `<span class="n" style="background:${a2}">${j + 1}</span>`
        : m === 'q' ? '<span class="qm">Q</span>'
          : m === 'dot' ? `<span class="dot" style="background:${a2}"></span>` : '<span class="bx"></span>';
      const kick = card.kicker || (warn ? '먼저 병원 진료를 권합니다' : '');
      return box(`${kick ? `<div><span class="kick" style="background:${warn ? C.redSoft : soft};color:${warn ? C.red : deep}">${esc(kick)}</span></div>` : ''}
        <h2 style="margin-top:28px;${warn ? `color:${C.red}` : ''}">${esc(card.title)}</h2>${card.sub ? `<div class="lead">${esc(card.sub)}</div>` : ''}
        <ul class="list">${card.items.map((x, j) => `<li>${mark(j)}<span>${esc(x)}</span></li>`).join('')}</ul>`, warn ? '#FBF1EE' : C.ivory);
    }

    case 'compare': return box(`${card.kicker ? `<div><span class="kick" style="background:${soft};color:${deep}">${esc(card.kicker)}</span></div>` : ''}
      <h2 style="margin-top:28px">${esc(card.title)}</h2>
      <div class="list">${card.cols.map((c, j) => `
        <div style="background:${C.paper};border-radius:24px;padding:30px 36px;box-shadow:0 2px 6px rgba(31,42,55,.05)">
        <div style="display:flex;gap:20px;align-items:center"><span style="flex:none;width:10px;height:42px;border-radius:5px;background:${[C.gold, C.sage, C.navy][j % 3]}"></span><div style="font-size:38px;font-weight:800;line-height:1.3">${esc(c.head)}</div></div>
        <div style="font-size:33px;color:${C.sub};margin-top:12px;margin-left:30px;line-height:1.5">${esc(c.body)}</div></div>`).join('')}</div>`);

    case 'selfcheck': return box(`${card.kicker ? `<div><span class="kick" style="background:${soft};color:${deep}">${esc(card.kicker)}</span></div>` : ''}
      <h2 style="margin-top:24px">${esc(card.title)}</h2>
      <div class="list" style="gap:18px">${card.rows.map((r, j) => `
        <div style="background:${C.paper};border-radius:22px;padding:28px 32px;display:flex;gap:28px;align-items:flex-start;box-shadow:0 2px 6px rgba(31,42,55,.05)">
        <div style="flex:none;width:170px;font-size:40px;line-height:1.3;font-weight:800;color:${K[j % 5]}">${esc(r.head)}</div>
        <div style="display:flex;flex-direction:column;gap:12px">${r.items.map((x) => `<div style="font-size:36px;line-height:1.4;display:flex;gap:16px;align-items:flex-start"><span style="flex:none;width:34px;height:34px;border:3px solid ${C.sub};border-radius:7px;margin-top:8px"></span><span>${esc(x)}</span></div>`).join('')}</div></div>`).join('')}</div>`);

    case 'quote': {
      const [fz, fp] = FOCAL[card.src] || [1, '50% 20%'];
      const zoom = Number(card.zoom) || fz;
      const pos = card.pos || fp;
      return { W, H: 1080, mode: 'fixed', html: `<style>${base(W, 1080)}
      body{background:${C.ivory}}
      .mk{position:absolute;left:58px;top:20px;font-family:Georgia,'Times New Roman',serif;font-size:420px;line-height:1;color:${C.goldSoft};z-index:0}
      .q{position:absolute;left:96px;right:96px;top:120px;bottom:${FOOT_RESERVE}px;display:flex;flex-direction:column;justify-content:center;z-index:1}
      .t{font-size:56px;line-height:1.5;color:${C.ink}}
      .by{display:flex;align-items:center;gap:28px;margin-top:64px}
      .ph{flex:none;width:156px;height:156px;border-radius:50%;overflow:hidden;border:6px solid ${C.paper};box-shadow:0 6px 20px rgba(31,42,55,.14)}
      .ph img{width:100%;height:100%;object-fit:cover;object-position:${pos};transform:scale(${zoom});transform-origin:${pos}}
      .w{font-size:30px;line-height:1.45;color:${C.sub}}</style>
      <div class="mk" aria-hidden="true">“</div>
      <div class="q fit"><div class="t serif">${esc(card.text)}</div><div class="by">${card.src ? `<div class="ph"><img src="${img(card.src)}" alt=""></div>` : ''}<div class="w">${esc(card.who)}</div></div></div>${foot}` };
    }

    case 'note': return { W, H: 1080, mode: 'fixed', html: `<style>${base(W, 1080)}
      body{background:${C.navy};color:#fff}
      .t{position:absolute;left:96px;right:96px;top:96px;bottom:${FOOT_RESERVE}px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start}
      .kick{background:${C.gold};color:#fff}
      .b{font-size:66px;line-height:1.45;margin-top:40px}
      .s{font-size:34px;line-height:1.6;color:#C9D2DD;margin-top:36px;max-width:780px}
      .brand,.pg{color:#9FAFC2}
      .moon{right:84px;bottom:112px}</style>
      ${MOON('#D8C39A')}
      <div class="t fit">${card.kicker ? `<span class="kick">${esc(card.kicker)}</span>` : ''}<div class="b serif">${esc(card.title)}</div>${card.sub ? `<div class="s">${esc(card.sub)}</div>` : ''}</div>${foot}` };

    case 'info': return box(`<div><span class="kick" style="background:${soft};color:${deep}">${esc(card.kicker || '오시는 길 · 진료시간')}</span></div>
      <h2 style="margin-top:28px">${esc(card.title)}</h2>
      <div class="list" style="gap:0;background:${C.paper};border-radius:28px;padding:16px 40px;box-shadow:0 2px 6px rgba(31,42,55,.05)">${card.rows.map(([kk, v], j) => {
        const tel = /전화/.test(kk);
        const val = tel ? esc(v).replace(/(\d{2,4}-\d{3,4}-\d{4})/g, `<span style="font-size:46px;font-weight:800;color:${C.navy};letter-spacing:.5px;white-space:nowrap">$1</span>`) : esc(v);
        return `<div style="display:flex;gap:30px;align-items:baseline;padding:26px 0;${j ? 'border-top:2px solid #EEE6D8' : ''}"><div style="flex:none;width:180px;font-size:30px;font-weight:800;color:${acc}">${esc(kk)}</div><div style="font-size:33px;line-height:1.45">${val}</div></div>`;
      }).join('')}</div>`);

    default: throw new Error('모르는 종류: ' + card.type);
  }
}

// 찍기 전 손질: 큰 제목 자동 축소, 상자형 카드 세로 균형
const prep = (reserve) => {
  for (const el of document.querySelectorAll('.autofit')) {
    const min = Number(el.dataset.min || 40), maxLines = Number(el.dataset.lines || 3);
    let fs = parseFloat(getComputedStyle(el).fontSize);
    const lines = () => Math.round(el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight));
    while (fs > min && (el.scrollWidth > el.clientWidth + 1 || lines() > maxLines)) { fs -= 2; el.style.fontSize = fs + 'px'; }
  }
  const wrap = document.querySelector('.bal');
  if (wrap) {
    const list = wrap.querySelector('.list');
    const footTop = document.querySelector('.brand').getBoundingClientRect().top;
    const last = wrap.lastElementChild.getBoundingClientRect().bottom;
    let L = footTop - (reserve - 74) - last; // 74 ≈ 아래 글씨 높이 + 바닥 여백
    if (L > 0 && list) {
      const cs = getComputedStyle(list);
      const gaps = Math.max(1, list.children.length - 1);
      const g = cs.rowGap === 'normal' || parseFloat(cs.rowGap) === 0 ? 0 : Math.min((L * 0.45) / gaps, 18);
      if (g) { list.style.rowGap = parseFloat(cs.rowGap) + g + 'px'; L -= g * gaps; }
      // 항목 안쪽 위아래 여백도 조금 키워 빈 바닥을 줄임
      const kids = [...list.children].filter((c) => parseFloat(getComputedStyle(c).paddingTop) > 0);
      if (kids.length && L > 0) {
        const p = Math.min((L * 0.4) / (kids.length * 2), 12);
        for (const c of kids) { const cc = getComputedStyle(c); c.style.paddingTop = parseFloat(cc.paddingTop) + p + 'px'; c.style.paddingBottom = parseFloat(cc.paddingBottom) + p + 'px'; }
        L -= p * 2 * kids.length;
      }
      const mt = Math.min(L * 0.25, 24); list.style.marginTop = parseFloat(cs.marginTop) + mt + 'px'; L -= mt;
      if (L > 0) wrap.style.paddingTop = parseFloat(getComputedStyle(wrap).paddingTop) + L / 2 + 'px';
    }
  }
};

// 찍은 뒤 점검: 아래 글씨가 맨 위에 보이는지, 내용이 아래 글씨에 닿거나 넘치지 않는지
const check = () => {
  const out = [];
  const foot = [...document.querySelectorAll('.brand,.pg')];
  for (const el of foot) {
    const r = el.getBoundingClientRect();
    if (r.bottom > innerHeight || r.right > innerWidth) out.push(`${el.className} 이 화면 밖`);
    for (const fx of [0.15, 0.5, 0.85]) {
      const hit = document.elementFromPoint(r.left + r.width * fx, r.top + r.height / 2);
      if (!hit || !el.contains(hit)) { out.push(`${el.className} 이 가려짐`); break; }
    }
  }
  const footTop = Math.min(...foot.map((e) => e.getBoundingClientRect().top));
  for (const el of document.querySelectorAll('.fit')) {
    // 둥근 틀(overflow:hidden) 안에서 확대한 사진처럼 잘려 보이지 않는 부분은 빼고 잼
    const clipped = (e) => { for (let p = e.parentElement; p && p !== el; p = p.parentElement) if (getComputedStyle(p).overflow === 'hidden') return true; return false; };
    const kids = [...el.querySelectorAll('*')].filter((e) => e.getBoundingClientRect().height > 0 && !clipped(e));
    const bottom = Math.max(...kids.map((e) => e.getBoundingClientRect().bottom), 0);
    if (bottom > footTop - 12) out.push(`내용 아래끝 ${Math.round(bottom)}px 이 아래 글씨(${Math.round(footTop)}px)에 닿음`);
    const right = Math.max(...kids.map((e) => e.getBoundingClientRect().right), 0);
    const er = el.getBoundingClientRect();
    if (right > er.right + 2 || el.scrollWidth > el.clientWidth + 2) out.push(`내용이 오른쪽으로 넘침 (${Math.round(right)} > ${Math.round(er.right)})`);
    if (el.scrollHeight > el.clientHeight + 2 && getComputedStyle(el).position === 'absolute' && el.clientHeight > 0 && getComputedStyle(el).bottom !== 'auto') out.push('내용이 상자 높이를 넘침');
  }
  // chapter: 글자가 사진 판에 닿는지
  const ph = document.querySelector('.ph');
  const tx = document.querySelector('.tx');
  if (ph && tx) {
    const pl = ph.getBoundingClientRect().left;
    const rg = document.createRange(); rg.selectNodeContents(tx);
    const maxR = Math.max(...[...rg.getClientRects()].map((r) => r.right));
    if (maxR > pl + 24) out.push(`제목이 사진에 닿음 (${Math.round(maxR)} > ${Math.round(pl)})`);
  }
  return out;
};

const browser = await chromium.launch({ channel: 'chrome', headless: true });
// 카드마다 새 창 + 사진 디코딩·그리기 끝까지 기다림 (한 창에서 크기를 바꿔 가며 찍으면 사진이 캡션 위에 겹쳐 찍히는 일이 있었음, 2026-11-27)
async function open(W, H, html) {
  const pg = await browser.newPage({ deviceScaleFactor: 1, viewport: { width: W, height: H } });
  await pg.setContent(`<!doctype html><html lang="ko"><head><meta charset="utf-8"></head><body>${html}</body></html>`, { waitUntil: 'load' });
  await pg.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map((im) => im.decode().catch(() => {})));
    const urls = [...document.querySelectorAll('*')].map((e) => getComputedStyle(e).backgroundImage).filter((b) => b.startsWith('url('));
    await Promise.all(urls.map((u) => new Promise((r) => { const im = new Image(); im.onload = im.onerror = r; im.src = u.slice(5, -2); })));
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  });
  return pg;
}

const n = spec.cards.length;
const warns = [];
let failed = 0;
console.log(`글꼴: ${HAS_PRETENDARD ? 'Pretendard' : 'Apple SD Gothic Neo'} / ${HAS_NOTO_SERIF ? 'Noto Serif KR' : 'AppleMyungjo'}`);
for (let i = 0; i < n; i++) {
  const c = spec.cards[i];
  const no = String(i + 1).padStart(2, '0');
  try {
    let { W, H, html, mode } = page(c, i + 1, n, 1080);
    if (mode !== 'fixed') {
      // 1차: 넉넉한 높이에서 내용의 자연 높이를 잰 뒤 높이 결정
      const probe = page(c, i + 1, n, 2400, mode === 'choose');
      const pp = await open(probe.W, 2400, probe.html);
      const need = await pp.evaluate(() => Math.max(...[...document.querySelectorAll('.fit *')].map((e) => e.getBoundingClientRect().bottom)));
      await pp.close();
      if (mode === 'choose') H = need + FOOT_RESERVE <= 1080 ? 1080 : 1350;
      else H = Math.max(900, Math.ceil((need + 76) / 10) * 10); // photo: 캡션 길이에 맞춰
      if (mode === 'choose' && need + FOOT_RESERVE > 1350) warns.push(`⚠️ ${no} (${c.type}): 1350 높이에도 내용이 넘칩니다 — 항목 수나 글 길이를 줄여 주세요`);
      ({ html } = page(c, i + 1, n, H));
    }
    if (DUMP) fs.writeFileSync(path.join(DUMP, `${NAME}-${no}.html`), `<!doctype html><html lang="ko"><head><meta charset="utf-8"></head><body>${html}</body></html>`);
    const pg = await open(W, H, html);
    await pg.evaluate(prep, FOOT_RESERVE);
    await pg.waitForTimeout(120);
    const issues = await pg.evaluate(check);
    for (const s of issues) warns.push(`⚠️ ${no} (${c.type}): ${s}`);
    const file = path.join(outDir, no + (c.type === 'photo' ? '.jpg' : '.png'));
    // 예전 확장자로 남은 같은 번호 파일 정리 (png↔jpg)
    for (const ext of ['.png', '.jpg']) { const o = path.join(outDir, no + ext); if (o !== file && fs.existsSync(o)) fs.unlinkSync(o); }
    await pg.screenshot(c.type === 'photo' ? { path: file, type: 'jpeg', quality: 88 } : { path: file });
    await pg.close();
  } catch (e) {
    failed++;
    warns.push(`⚠️ ${no} (${c.type}): 그리지 못함 — ${e.message.split('\n')[0]}`);
  }
}
await browser.close();
for (const w of warns) console.log(w);
console.log(`${failed ? '⚠️' : '✅'} ${n - failed}/${n}장: ${outDir}`);
if (failed) process.exitCode = 1;
