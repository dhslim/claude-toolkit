"""Collect what happened outside basecamp since the last catch-up.

Read-only. Prints a markdown digest for Claude to turn into journal lines and
thread updates. It never writes to basecamp itself; the /catchup skill does that.

Sources:
  1. Claude sessions on both machines (MongoDB, via claude-toolkit's mongo_recent.py)
  2. Git activity in every repo under the usual roots
  3. New files in a few watched folders (reports, exports, job outputs)

Usage: python scripts/catchup.py [--since 2026-11-18T18:45+09:00]
Without --since it uses the latest caught_up / wrapped / started time in journal/.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
HOME = Path.home()
BASECAMP = Path(__file__).resolve().parents[1]
IS_WIN = os.name == "nt"

# CLAUDE_TOOLKIT_DIR overrides; otherwise the usual per-OS checkout location.
TOOLKIT = (Path(os.environ["CLAUDE_TOOLKIT_DIR"]).expanduser() if os.environ.get("CLAUDE_TOOLKIT_DIR")
           else HOME / "Desktop" / "claude-toolkit" if IS_WIN else HOME / "Projects" / "claude-toolkit")
TOOLKIT_PY = TOOLKIT / (".venv/Scripts/python.exe" if IS_WIN else ".venv/bin/python")

# Where repos live. Depth 1 under each root, plus depth 2 under Desktop
# (e.g. a folder that holds several worktrees).
REPO_ROOTS = [HOME, HOME / "Desktop", HOME / "Projects"]
NESTED_ROOTS = [HOME / "Desktop"]

# Folders whose new files are worth a line: fix runs, reports, chat downloads.
WATCH = [
    # Edit to taste: folders where reports, exports or job outputs land.
    HOME / "Downloads",
]

NOISE_PREFIXES = (
    "<task-notification", "Stop hook", "[Image", "Another Claude", "<command-message",
    "Base directory for this skill", "[Request interrupted", "<local-command", "Caveat:",
    "# Workflow authoring reference", "<command-name>", "Your response above was stopped",
)
DEVICE_NAMES: dict[str, str] = {}  # hostname -> friendly name, e.g. {"DESKTOP-ABC123": "Windows"}

LINE_RE = re.compile(r"^(caught_up|wrapped|started):\s*(\S+)", re.M)


def parse_time(s: str) -> datetime | None:
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def last_checkpoint() -> datetime:
    """Latest caught_up / wrapped / started across the newest journal files."""
    files = sorted((BASECAMP / "journal").glob("*/*.md"), reverse=True)[:3]
    best = None
    for f in files:
        for _, val in LINE_RE.findall(f.read_text(encoding="utf-8")):
            t = parse_time(val)
            if t and (best is None or t > best):
                best = t
    return best or datetime.now(KST) - timedelta(days=1)


# ---------- 1. sessions ----------

def sessions_since(since: datetime) -> list[dict]:
    minutes = math.ceil((datetime.now(timezone.utc) - since).total_seconds() / 60) + 5
    script = TOOLKIT / "mongo_recent.py"
    if not TOOLKIT_PY.exists() or not script.exists():
        print(f"> sessions: skipped, {TOOLKIT_PY} or {script} not found\n")
        return []
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([str(TOOLKIT_PY), str(script), f"{minutes}m"], capture_output=True,
                       text=True, encoding="utf-8", env=env, timeout=300)
    if r.returncode != 0:
        print(f"> sessions: mongo_recent.py failed: {r.stderr.strip()[:300]}\n")
        return []
    try:
        return json.loads(r.stdout).get("sessions", [])
    except json.JSONDecodeError:
        print(f"> sessions: could not parse mongo_recent.py output: {r.stdout[:200]}\n")
        return []


def is_basecamp(project: str) -> bool:
    p = project.replace("\\", "/").rstrip("/").lower()
    return p.endswith("/basecamp")


def clean(msg: str) -> str | None:
    m = msg.strip()
    if not m or m.startswith(NOISE_PREFIXES):
        return None
    return re.sub(r"\s+", " ", m)


def print_sessions(sessions: list[dict]) -> set[str]:
    print("## Claude sessions (both machines, basecamp itself excluded)\n")
    projects = set()
    shown = 0
    for s in sorted(sessions, key=lambda s: s.get("last_synced_at_kst", "")):
        project = s.get("project", "?")
        if is_basecamp(project):
            continue
        users = [c for c in (clean(m) for m in s.get("user_messages", [])) if c]
        if not users:
            continue
        shown += 1
        projects.add(project.replace("\\", "/").rstrip("/").lower())
        device = DEVICE_NAMES.get(s.get("device", ""), s.get("device", "?"))
        name = s.get("session_name") or "(unnamed)"
        print(f"### {project} · {device} · session {s.get('session_id')} {name} · last {s.get('last_synced_at_kst', '')[:16]}")
        print(f"User asked ({len(users)} messages, first 25):")
        for u in users[:25]:
            print(f"- {u[:220]}")
        tail = [re.sub(r"\s+", " ", a) for a in s.get("assistant_messages", [])[-2:]]
        if tail:
            print("Claude's last replies:")
            for a in tail:
                print(f"- {a[:900]}")
        print()
    if not shown:
        print("No sessions outside basecamp.\n")
    return projects


# ---------- 2. repos ----------

def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return r.stdout.strip() if r.returncode == 0 else ""


def subdirs(root: Path) -> list[Path]:
    """Non-hidden subfolders; unreadable ones (macOS privacy, chmod 000) are skipped."""
    try:
        children = list(root.iterdir())
    except OSError:
        return []
    out = []
    for c in children:
        try:
            if not c.name.startswith(".") and c.is_dir():
                out.append(c)
        except OSError:
            pass
    return out


def find_repos() -> list[Path]:
    seen, out = set(), []
    def add(p: Path):
        try:
            if (p / ".git").exists() and p.resolve() not in seen:
                seen.add(p.resolve())
                out.append(p)
        except OSError:
            pass
    for root in REPO_ROOTS:
        add(root)
        for child in subdirs(root):
            add(child)
    for root in NESTED_ROOTS:
        for child in subdirs(root):
            for grand in subdirs(child):
                add(grand)
    return [p for p in out if p.resolve() != BASECAMP.resolve() and p != HOME]


def kst_commit(line: str) -> str:
    """'<hash> <ISO date> <rest>' -> '<hash> <MM-DD HH:MM> <rest>' in KST, whatever the machine TZ."""
    try:
        h, iso, rest = line.split(" ", 2)
        return f"{h} {datetime.fromisoformat(iso).astimezone(KST):%m-%d %H:%M} {rest}"
    except ValueError:
        return line


def print_repos(since: datetime, session_projects: set[str]) -> None:
    print("## Repo activity since the checkpoint\n")
    since_iso = since.isoformat()
    since_ts = since.timestamp()
    rows = []
    for repo in find_repos():
        log = git(repo, "log", "--all", f"--since={since_iso}", "--format=%h %aI %an: %s")
        commits = "\n".join(kst_commit(c) for c in log.splitlines())
        status = git(repo, "status", "--porcelain")
        changed_recently = []
        for line in status.splitlines():
            path = line[3:].strip().strip('"').split(" -> ")[-1]
            try:
                if (repo / path).stat().st_mtime >= since_ts:
                    changed_recently.append(line.strip())
            except OSError:
                pass
        had_session = str(repo).replace("\\", "/").rstrip("/").lower() in session_projects
        if not (commits or changed_recently or had_session):
            continue
        branch = git(repo, "branch", "--show-current") or "(detached)"
        upstream = git(repo, "rev-parse", "--abbrev-ref", "@{u}")
        ahead = git(repo, "rev-list", "--count", "@{u}..HEAD") if upstream else ""
        dirty = len(status.splitlines())
        rows.append((repo, branch, upstream, ahead, dirty, commits, changed_recently))
    if not rows:
        print("No repo changed.\n")
        return
    for repo, branch, upstream, ahead, dirty, commits, changed in rows:
        push = f"{ahead} unpushed" if upstream else "no upstream"
        print(f"### {repo} · branch {branch} · {dirty} uncommitted · {push}")
        if commits:
            print("New commits:")
            for c in commits.splitlines()[:15]:
                print(f"- {c}")
        if changed:
            print(f"Files changed since the checkpoint ({len(changed)}, first 15):")
            for c in changed[:15]:
                print(f"- {c}")
        print()


# ---------- 3. watched folders ----------

def print_watch(since: datetime) -> None:
    print("## New files in watched folders\n")
    since_ts = since.timestamp()
    any_hit = False
    for d in WATCH:
        hits = []
        try:
            if not d.is_dir():
                continue
            entries = list(d.iterdir())
        except OSError:  # unreadable (macOS privacy, permissions): skip
            continue
        for p in entries:
            if p.name.startswith(("~$", ".")):
                continue
            try:
                if p.stat().st_mtime >= since_ts:
                    hits.append((p.stat().st_mtime, p))
            except OSError:
                pass
        if hits:
            any_hit = True
            print(f"### {d}")
            for mt, p in sorted(hits)[-20:]:
                kind = "dir " if p.is_dir() else ""
                print(f"- {datetime.fromtimestamp(mt, KST):%m-%d %H:%M} {kind}{p.name}")
            print()
    if not any_hit:
        print("Nothing new.\n")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="ISO time with offset, e.g. 2026-11-18T18:45+09:00")
    a = ap.parse_args()
    since = parse_time(a.since) if a.since else last_checkpoint()
    if since is None:
        sys.exit(f"Could not parse --since {a.since!r}")
    now = datetime.now(KST)
    print(f"# Catch-up digest: {since.astimezone(KST):%Y-%m-%d %H:%M} → {now:%Y-%m-%d %H:%M} KST\n")
    projects = print_sessions(sessions_since(since))
    print_repos(since, projects)
    print_watch(since)


if __name__ == "__main__":
    main()
