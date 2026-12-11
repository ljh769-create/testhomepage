#!/bin/bash
# 미니맥 자동 운영: launchd가 15분마다 부르고, 한 번에 약 45분씩 쉬지 않고 일함 → Claude를 화면 없이 띄워 tools/auto_prompt.md 대로 일하고 배포한다.
# 로그: ~/Desktop/자동작업_기록.txt   잠금: tools/.auto_run.lock (55분 안에 겹쳐 실행되지 않게)
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
PROJ="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$HOME/Desktop/자동작업_기록.txt"
LOCK="$PROJ/tools/.auto_run.lock"
FLAG="$PROJ/tools/.limit_flag"
log() { echo "[$(date '+%Y-%m-%d %H:%M')] $*" >> "$LOG"; }
notify() { osascript -e "display notification \"$1\" with title \"좋은꿈 홈페이지 작업\"" 2>/dev/null; python3 "$PROJ/tools/notify.py" "$1" >/dev/null 2>&1; }

cd "$PROJ" || exit 1
python3 tools/write_status.py >/dev/null 2>&1

# 겹쳐 실행 방지 (55분 이내 잠금이 있으면 건너뜀)
# 한도에 걸려 쉬는 중이면 Claude 없이 예약 글만 시간 맞춰 공개
[ -f "$FLAG" ] && [ ! -f "$LOCK" ] && bash "$PROJ/tools/publish_tick.sh"
if [ -f "$LOCK" ] && [ -n "$(find "$LOCK" -mmin -55 2>/dev/null)" ]; then
  log "이전 자동 작업이 아직 진행 중이라 건너뜀"; exit 0
fi
# 원장님 지시(2026-11-26 "리필되면 바로 다시 시작"): 리셋이 15분 안이면 다음 launchd 호출을 기다리지 않고 리셋 시각까지 자고 곧바로 시작
UNTIL="$(python3 tools/pace.py until 2>/dev/null || echo 0)"
REFILL=0
if [ "${UNTIL:-0}" -gt 0 ] && [ "$UNTIL" -le 900 ]; then
  log "한도 리셋 $((UNTIL / 60))분 뒤 — 리셋까지 기다렸다가 바로 시작"
  date > "$LOCK"; sleep $((UNTIL + 30)); rm -f "$LOCK"
  python3 tools/pace.py clearhit >/dev/null 2>&1
  REFILL=1; [ -f "$FLAG" ] || date > "$FLAG"   # 아래 확인 단계에서 한도 풀림을 실측하고 알림
fi
# 속도 조절(원장님 지시 2026-11-25): 5시간 한도 리셋 시각에 맞춰 고르게 다 쓰기. 쉬는 시간이면 Claude 를 띄우지 않고 끝냄.
# 한도에 걸려 있던 중(FLAG)이면 속도 조절보다 '리필 확인'이 먼저 — 풀렸으면 바로 시작한다.
# 원장님 11/29 "쉬지 말고 해": 속도 조절로 쉬지 않는다(tools/.pace_rest 파일이 있을 때만 예전처럼 쉼). 한도에 걸리면 위 FLAG 로 리필 대기.
if [ "$REFILL" = 0 ] && [ ! -f "$FLAG" ] && [ -f "$PROJ/tools/.pace_rest" ] && ! PACE_MSG="$(python3 tools/pace.py gate)"; then
  [ ! -f "$LOCK" ] && [ -f "$PROJ/tools/publish_tick.sh" ] && bash "$PROJ/tools/publish_tick.sh"   # 쉬는 동안에도 예약 글은 시간 맞춰 공개
  [ "$(date +%M)" -lt 15 ] && log "$PACE_MSG"   # 기록이 너무 많아지지 않게 한 시간에 한 번만
  exit 0
fi
# 원장님 12/6 "비효율 골라서 효율 올려": git 이 멈춘 상태(리베이스·병합 중, 분리 HEAD)면 Claude 가 띄워져도 '정리할 사람이 필요합니다' 하고 몇 분 만에 끝났다.
# 그때마다 프롬프트(약 23k토큰) 읽기·도구 로딩 비용만 나가므로 Claude 를 띄우지 않고 알림만(1시간에 한 번). 풀리면 바로 다시 일한다.
GITDIR="$(git rev-parse --git-dir 2>/dev/null)"
if [ -d "$GITDIR/rebase-merge" ] || [ -d "$GITDIR/rebase-apply" ] || [ -f "$GITDIR/MERGE_HEAD" ] || ! git symbolic-ref -q HEAD >/dev/null 2>&1; then
  if [ -z "$(find "$GITDIR/gooddream_autorun_skip" -mmin -60 2>/dev/null)" ]; then
    date > "$GITDIR/gooddream_autorun_skip"; log "git 이 멈춘 상태라 Claude 를 띄우지 않음(토큰 낭비 방지)"
    notify "자동 작업 대기: git 정리(리베이스/병합/분리 HEAD)가 필요합니다. 미니맥에서 Claude 에게 'hanui git 상태 봐줘' 라고 해 주세요."
  fi
  exit 0
fi
# 12/11: 직전 실행이 헛실행(10분 안에 끝나고 기록 파일 말고 바뀐 것이 없음)이면 15→30→60분 쉰다. 쉬는 동안에도 예약 글은 공개한다.
IDLE="$GITDIR/gooddream_idle"   # 내용: "다시 시작할 시각(초) 연속횟수"
read -r IDLE_UNTIL IDLE_N 2>/dev/null < "$IDLE" || { IDLE_UNTIL=0; IDLE_N=0; }
if [ "$REFILL" = 0 ] && [ ! -f "$FLAG" ] && [ "${IDLE_UNTIL:-0}" -gt "$(date +%s)" ]; then
  [ ! -f "$LOCK" ] && bash "$PROJ/tools/publish_tick.sh"
  exit 0
fi
STAMP="$PROJ/tools/.last_run"
# 원장님 지시(2026-11-25): "100% 쓸 때까지 작업을 찾아서" → 간격 제한 없음. 잠금만으로 겹침 방지, 끝나면 15분 안에 다음 실행.
date > "$STAMP"
date > "$LOCK"
# 작업이 길어져도(서브에이전트 등) 잠금이 오래된 것으로 보이지 않게 5분마다 갱신
( while sleep 300; do [ -f "$LOCK" ] && date > "$LOCK"; done ) &
TOUCHER=$!
trap 'kill $TOUCHER 2>/dev/null; rm -f "$LOCK"' EXIT

command -v claude >/dev/null || { log "Claude 실행 파일을 찾지 못함"; exit 1; }

# 처음 한 번: 자동 실행에 필요한 권한 파일 만들기 (gitignore 라 저장소에 없음)
if [ ! -f .claude/settings.local.json ]; then
  mkdir -p .claude
  cat > .claude/settings.local.json <<'EOF'
{"permissions":{"allow":["Bash","Edit","Write","Read","Glob","Grep","WebFetch","WebSearch","Skill","Agent","ToolSearch","NotebookEdit"]}}
EOF
fi

# 원장님 허용(2026-11-25): 티로 '읽기' 도구만 추가(12/5 원장님 허용: auth_status·search·fetch 더함)(수정·공유 도구는 허용하지 않음). 규칙은 auto_prompt.md 4-0-1.
python3 - <<'PY'
import json
p = ".claude/settings.local.json"
d = json.load(open(p, encoding="utf-8"))
allow = d.setdefault("permissions", {}).setdefault("allow", [])
new = ["mcp__claude_ai_tiro__" + n for n in ("list_notes", "search_notes", "get_note", "get_note_transcript", "auth_status", "search", "fetch")]
add = [t for t in new if t not in allow]
if add:
    allow.extend(add)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
PY

PROMPT='Read tools/auto_prompt.md (UTF-8, Korean) in this project and carry out every step in it exactly. Reply in Korean. You are running on macOS (the Mac mini server): use python3 instead of python, use ~/Desktop for the Desktop folder, and replace every "msg *" popup with: osascript -e '"'"'display notification "<message>" with title "좋은꿈 홈페이지"'"'"'.'

START=$(date +%s)
# 한 번 불릴 때 Claude 를 한 번 돌리고, 걸린 시간에 비례해 쉰다(tools/pace.py 가 다음 실행 시각을 정함).
git pull --rebase --autostash >/dev/null 2>&1
bash tools/sync_memory.sh >/dev/null 2>&1 || true   # 두 컴퓨터 장기기억 맞추기
python3 tools/ga4_views.py >/dev/null 2>&1 || true   # 최상위 원칙 ①(11/28): GA4 조회·클릭 → content/_views.json (보강 순서·문의 개선에 씀)
python3 tools/gsc_queries.py >/dev/null 2>&1 || true   # 12/2 서치콘솔 연결: 검색어·페이지 → content/_gsc.json
python3 tools/naver_channel_check.py >/dev/null 2>&1 || true   # 12/3 원장님 "네이버비즈 알아서 체크": 상태 바뀌면 텔레그램
date > "$LOCK"
log "자동 작업 시작"
# 원장님 지시(2026-11-26 "리필되면 바로 시작하고 알람주고"): 한도 중이면 짧게 확인만 하고, 풀렸으면 바로 알림 뒤 시작
if [ -f "$FLAG" ]; then
  PROBE="$(claude -p "ok" --model sonnet 2>&1 | tail -2 | tr '\n' ' ')"
  if echo "$PROBE" | grep -qiE 'hit your .*limit|usage limit|rate limit|429'; then
    log "아직 한도 중: $PROBE"; exit 0
  fi
  rm -f "$FLAG"; notify "토큰이 리필되어 작업을 바로 시작합니다 ($(date '+%m-%d %H:%M'))"
  ( bash "$PROJ/tools/wake_all.sh" & )   # 다른 Claude 창도 모두 깨우기(원장님 11/27)
fi
# 원장님 11/29 "오푸스 자제, 금요일 충전까지 99% 맞춰 쓰고 멈추지는 말 것": 모델·생각 깊이·서브에이전트 수를 pace.py plan 이 정함
PLAN_ERR="$(mktemp)"
read -r MODEL EFF AGENTS <<< "$(python3 tools/pace.py plan 2>"$PLAN_ERR")"
MODEL=sonnet   # 원장님 12/11: Haiku 로 내리지 않는다
case "$EFF" in medium|high|xhigh) ;; *) EFF=medium ;; esac
case "$AGENTS" in [1-6]) ;; *) AGENTS=2 ;; esac
log "모델: $MODEL (생각 $EFF, 서브에이전트 ${AGENTS}개까지) · $(tail -1 "$PLAN_ERR")"; rm -f "$PLAN_ERR"
PROMPT="$PROMPT 이번 실행의 사용량 조절(auto_prompt.md 의 서브에이전트 개수보다 우선): 동시에 띄우는 서브에이전트는 최대 ${AGENTS}개이고, Opus 모델은 쓰지 않는다. 할 일을 마치면 기다리지 말고 끝낸다(푸시 관문이 닫혀 있으면 다음 실행이 푸시한다). 글·코드가 바뀌지 않은 점검은 handoff.md·auto_state.json 에 적거나 커밋하지 않고, 실사이트 감사 기록만 바뀐 커밋 때문에 푸시하지 않는다."
export CLAUDE_CODE_SUBAGENT_MODEL="$MODEL"
# 12/07: -p 실행은 마지막 응답 뒤 보조 작업을 기본 10분만 기다리고 끊는다(12/07 10:55 글 보강이 11:05 에 끊겨 검수·메모 없이 남음). 40분으로 늘림.
export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=2400000
# 원장님 12/6 효율: 쓰지 않는 스킬 목록(요청마다 약 15k 토큰)을 빼고(--disable-slash-commands), 보조 작업 모델을 이번 단계 모델로 고정한다
# (사용자 설정의 기본값 sonnet 이 Haiku 단계에서도 적용되지 않도록 --settings 로 덮어씀).
# 원장님 12/11 "비효율 고쳐": Claude 가 ScheduleWakeup 으로 스스로를 28번 다시 깨워 20시간 동안 자리를 차지한 일이 있어 막는다.
CLAUDE_FLAGS=(--disallowedTools "ScheduleWakeup,CronCreate" --disable-slash-commands --settings "{\"env\":{\"CLAUDE_CODE_SUBAGENT_MODEL\":\"$MODEL\"}}")
HEAD0="$(git rev-parse HEAD)"; T0=$(date +%s)
# 12/11: 한 번의 실행은 길어도 90분(걸리면 perl alarm 이 끝냄) — 20시간 붙잡혀 다음 실행이 막힌 일이 있었다.
OUT="$(perl -e 'alarm shift; exec @ARGV' 5400 claude -p "$PROMPT" --model sonnet --effort "$EFF" "${CLAUDE_FLAGS[@]}" 2>&1)"
ALL="$OUT"
LAST="$(echo "$OUT" | grep -v '^[[:space:]]*$' | tail -3 | tr '\n' ' ' | cut -c1-400)"
log "끝: $LAST"
printf '%s' "$OUT" > "$PROJ/tools/.last_out.txt"
WORK="$(git diff --name-only "$HEAD0" HEAD -- . ':!tools/handoff.md' ':!tools/auto_state.json' ':!content/_audit.json' 2>/dev/null | head -1)"
if [ -z "$WORK" ] && [ $(( $(date +%s) - T0 )) -lt 600 ]; then
  IDLE_N=$(( ${IDLE_N:-0} + 1 )); case "$IDLE_N" in 1) REST=15 ;; 2) REST=30 ;; *) REST=60 ;; esac
  echo "$(( $(date +%s) + REST * 60 )) $IDLE_N" > "$IDLE"; log "할 일이 없어 ${REST}분 뒤에 다시 봄(연속 ${IDLE_N}번)"
else rm -f "$IDLE"; fi
python3 tools/pace.py record "$START" "$(date +%s)" "$PROJ/tools/.last_out.txt" >/dev/null 2>&1
log "속도: $(python3 tools/pace.py status | head -1)"
OUT="$ALL"

if echo "$LAST" | grep -qiE 'hit your .*limit|usage limit|rate limit|429'; then
  if [ ! -f "$FLAG" ]; then date > "$FLAG"; notify "사용 한도에 걸려 잠시 멈춤. 풀리면 15분 안에 자동으로 이어서 합니다."; fi
elif [ -f "$FLAG" ]; then
  rm -f "$FLAG"; notify "한도가 풀려 작업을 다시 시작했습니다."
  ( bash "$PROJ/tools/wake_all.sh" & )
fi

# 실행 뒤 안전 점검: 차단 항목이 남아 있으면 폰 알림
if ! python3 tools/ad_check.py --quiet >/tmp/ad_check_last.txt 2>&1; then
  notify "의료광고 검수 차단 항목이 있습니다. 미니맥 확인 필요: $(head -c 300 /tmp/ad_check_last.txt | tr -s '
' ' ')"
fi
# Claude 가 아예 못 돌았으면 알림 (로그인 만료 등)
if echo "$OUT" | grep -qiE 'not logged in|please run /login|invalid api key|authentication'; then
  notify "Claude 로그인이 풀렸습니다. 미니맥에서 claude 를 열어 다시 로그인해 주세요."
fi
# 하루 한 번 생존 신호 (오전 9시 이후 첫 실행)
HB="$PROJ/tools/.heartbeat_date"
if [ "$(date +%H)" -ge 9 ] && [ "$(cat "$HB" 2>/dev/null)" != "$(date +%F)" ]; then
  date +%F > "$HB"; notify "미니맥 자동 운영 정상 작동 중 ($(date '+%m-%d %H:%M'))"
fi
