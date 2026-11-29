#!/usr/bin/env python3
"""예약 글 공개(publish_tick.sh)용: 빌드가 바꿔 놓고 커밋하지 않는 맨 위 html 을 pull 전에 안전하게 비운다.

왜: build.py 가 doctor-lee.html·explain.html·sleep.html 같은 맨 위 페이지를 매번 다시 쓰는데
publish_tick 은 이 파일들을 커밋하지 않는다. 그래서 다음 pull 때 autostash 로 묶였다가 되돌리며 충돌해
stash 가 쌓였다(11/26~29). 빌드 결과일 뿐이라, 받기 전에 비워 두면 pull 뒤 빌드가 다시 만든다.

안전장치(하나라도 걸리면 그 파일은 건드리지 않고 지금처럼 autostash + 알림으로 넘어간다):
 1) '빌드가 만든 그대로'인 파일만: 빌드 직후 기록한 지문(sha256)과 지금 내용이 한 글자도 다르지 않아야 한다.
    빌드 뒤에 누가 손으로 고쳤으면 지문이 달라져 건드리지 않는다.
 2) 손으로 관리하는 페이지(<!--이름-->...<!--/이름--> 표시가 있는 sleep·diet·index 등)는
    표시 구간 밖이 마지막 커밋과 똑같을 때만. 표시 구간 밖에 손댄 흔적이 있으면 건드리지 않는다.
 3) 비우기 전에 항상 복사본을 .git/gooddream_buildout/<시각>/ 에 남긴다(7일 지나면 지움).
 4) 커밋 대상(index·today·queue)·스테이징된 파일·하위 폴더 파일은 대상 아님.

사용: snap(빌드 직전) → record(빌드 직후) → clean(다음 회차 pull 직전)
"""
import hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GITDIR = Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
REC = GITDIR / "gooddream_built.json"
SNAP = GITDIR / "gooddream_prebuild.json"
BACKUP = GITDIR / "gooddream_buildout"
LOG = Path.home() / "Desktop" / "자동작업_기록.txt"
COMMITTED = {"index.html", "today.html", "queue.html"}  # publish_tick 이 직접 커밋하는 파일
MARK = re.compile(r"<!--([a-z][a-z0-9-]*)-->.*?<!--/\1-->", re.S)


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def top_html():
    return {p.name: sha(p) for p in ROOT.glob("*.html")}


def load(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def log(msg):
    try:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M')}] {msg}\n")
    except Exception:
        pass


def snap():
    SNAP.write_text(json.dumps(top_html()), encoding="utf-8")


def record():
    """빌드가 바꾼 파일 + 지난 기록 중 아직 아무도 안 건드린 파일 = '빌드가 만든 그대로'인 파일들."""
    before, after, prev = load(SNAP), top_html(), load(REC)
    rec = {}
    for name, h in after.items():
        if h != before.get(name):            # 이번 빌드가 바꿈
            rec[name] = h
        elif prev.get(name) == h:            # 지난 빌드 결과 그대로 남아 있음
            rec[name] = h
    REC.write_text(json.dumps(rec), encoding="utf-8")


def clean():
    rec = load(REC)
    dirty = [l for l in git("diff", "--name-only").stdout.split() if "/" not in l and l.endswith(".html")]
    staged = set(git("diff", "--cached", "--name-only").stdout.split())
    safe, kept = [], []
    for name in dirty:
        p = ROOT / name
        if name in COMMITTED or name in staged or not p.exists():
            continue
        if rec.get(name) != sha(p):
            kept.append(f"{name}(빌드 뒤 손댄 흔적)")
            continue
        head = git("show", f"HEAD:{name}")
        if head.returncode != 0:
            continue
        cur = p.read_text(encoding="utf-8")
        if MARK.search(head.stdout) or MARK.search(cur):   # 손으로 관리하는 페이지
            if MARK.sub("", head.stdout) != MARK.sub("", cur):
                kept.append(f"{name}(표시 구간 밖이 커밋과 다름)")
                continue
        safe.append(name)
    if safe:
        dest = BACKUP / time.strftime("%Y%m%d-%H%M%S")
        dest.mkdir(parents=True, exist_ok=True)
        for name in safe:
            shutil.copy2(ROOT / name, dest / name)
        r = git("checkout", "--", *safe)
        if r.returncode != 0:
            log(f"빌드 결과 비우기 실패: {r.stderr.strip()[:200]}")
            sys.exit(1)
    msg = ", ".join(kept)
    last = GITDIR / "gooddream_buildout_kept"
    if msg != (last.read_text(encoding="utf-8") if last.exists() else ""):   # 바뀔 때만 기록(5분마다 같은 줄 쌓이지 않게)
        last.write_text(msg, encoding="utf-8")
        if kept:
            log("빌드 결과 비우기 — 안전장치로 건드리지 않음: " + msg)
    # 오래된 복사본 정리(7일)
    if BACKUP.exists():
        for d in BACKUP.iterdir():
            if d.is_dir() and time.time() - d.stat().st_mtime > 7 * 86400:
                shutil.rmtree(d, ignore_errors=True)
    print(json.dumps({"비움": safe, "둠": kept}, ensure_ascii=False))


if __name__ == "__main__":
    {"snap": snap, "record": record, "clean": clean}[sys.argv[1]]()
