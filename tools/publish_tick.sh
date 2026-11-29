#!/bin/bash
# 예약 글을 시간에 맞춰 공개(빌드·점검·푸시만, Claude 안 씀). auto_run_mac.sh 가 Claude 작업이 없을 때(한도 대기 등) 부른다.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")/.." || exit 1

# git 이 멈춘 상태면 이번 회차는 건너뛰고 원장님께 알린다(알림은 1시간에 한 번만).
# 2026-11-28: pull 충돌로 rebase 가 멈춘 채 하루 동안 커밋만 쌓이고 푸시가 조용히 실패한 일이 있었다.
GITDIR="$(git rev-parse --git-dir)"
git_alert() {
  local stamp="$GITDIR/gooddream_git_alert"
  [ -n "$(find "$stamp" -mmin -60 2>/dev/null)" ] && return
  date > "$stamp"
  echo "[$(date '+%Y-%m-%d %H:%M')] 예약 글 공개 멈춤: $1" >> "$HOME/Desktop/자동작업_기록.txt"
  osascript -e "display notification \"$1\" with title \"좋은꿈 홈페이지: 예약 글 공개 멈춤\"" 2>/dev/null
  python3 tools/notify.py "좋은꿈 홈페이지 예약 글 공개가 멈췄습니다: $1 — 미니맥에서 Claude 에게 'hanui git 상태 봐줘' 라고 해 주세요." >/dev/null 2>&1
}
if [ -d "$GITDIR/rebase-merge" ] || [ -d "$GITDIR/rebase-apply" ] || [ -f "$GITDIR/MERGE_HEAD" ]; then
  git_alert "git 정리(rebase/merge)가 중간에 멈춰 있음"; exit 1
fi
if ! git symbolic-ref -q HEAD >/dev/null; then
  git_alert "브랜치가 아닌 분리된 상태(detached HEAD)"; exit 1
fi
# 2026-11-29: 배포(worktree 푸시)와 같은 순간에 받으면 같은 .git 을 동시에 써서 한 번 실패하고 다음 회차엔 된다(06:13·09:05·12:08·15:06 알림).
# 그래서 실패하면 30초 뒤 한 번 더 받아 보고, 그래도 안 될 때만 알린다.
# 2026-11-29: 빌드가 바꿔 놓고 커밋 안 하는 맨 위 html(doctor-lee·explain 등)이 pull 때마다 autostash 로 묶이던 것 —
# 빌드가 만든 그대로인 것만 받기 전에 비운다(손댄 흔적 있으면 그대로 둠, 복사본은 .git/gooddream_buildout/). 자세한 건 tools/build_output_guard.py
python3 tools/build_output_guard.py clean >/dev/null 2>&1
pull_ok() { git pull -q --rebase --autostash >/dev/null 2>&1; }
if ! pull_ok && { { [ -d "$GITDIR/rebase-merge" ] || [ -d "$GITDIR/rebase-apply" ]; } && git rebase --abort >/dev/null 2>&1; sleep 30; ! pull_ok; }; then
  # 충돌로 멈췄으면 받기 전 상태로 되돌려 둔다(멈춘 채로 커밋이 쌓이지 않게)
  { [ -d "$GITDIR/rebase-merge" ] || [ -d "$GITDIR/rebase-apply" ]; } && git rebase --abort >/dev/null 2>&1
  git_alert "GitHub 최신본 받기 실패(충돌 또는 네트워크)"; exit 1
fi
# 2026-11-29: 받기는 성공했는데 작업 중이던 파일을 되돌리다 충돌하면 autostash 가 stash 에 조용히 남는다(11/26~28 사이 22개 쌓임).
# 공개는 계속하고, 알림만 6시간에 한 번.
AUTOSTASH_N="$(git stash list --format=%gs 2>/dev/null | grep -c '^autostash$')"
if [ "${AUTOSTASH_N:-0}" -gt 0 ] && [ -z "$(find "$GITDIR/gooddream_stash_alert" -mmin -360 2>/dev/null)" ]; then
  date > "$GITDIR/gooddream_stash_alert"
  echo "[$(date '+%Y-%m-%d %H:%M')] git 보관분(autostash) ${AUTOSTASH_N}개 남음 — 작업 중이던 수정이 묶여 있을 수 있음" >> "$HOME/Desktop/자동작업_기록.txt"
  python3 tools/notify.py "좋은꿈 홈페이지: 자동 작업 보관분(stash)이 ${AUTOSTASH_N}개 남았습니다. 급하진 않아요 — 미니맥에서 Claude 에게 'hanui stash 정리해줘' 라고 해 주세요." >/dev/null 2>&1
fi

python3 tools/build_output_guard.py snap >/dev/null 2>&1
python3 build.py >/dev/null 2>&1 || exit 1
python3 tools/build_output_guard.py record >/dev/null 2>&1
python3 tools/check_links.py | grep -q "끊긴 링크 0개" || exit 1
python3 tools/final_check.py | python3 -c "import json,sys;d=json.load(sys.stdin);sys.exit(0 if d['노량진점']==0 and not d['JSON-LD 오류'] and not d['H1 1개 아닌 페이지'] else 1)" || exit 1
git add -A guide today.html data llms.txt llms-full.txt sitemap.xml feed.xml index.html queue.html 2>/dev/null
git diff --cached --quiet && exit 0
git commit -q -m "예약 글 시간별 공개($(date '+%m/%d %H시'))"
# 원장님 지시(2026-11-26): 푸시(배포)는 3시간마다 — 커밋만 해 두고 때가 되면 한꺼번에 푸시
if python3 tools/push_gate.py check >/dev/null; then
  if git push -q >/dev/null 2>&1; then
    python3 tools/push_gate.py done >/dev/null
  else
    git_alert "GitHub 올리기(push) 실패"
  fi
fi
