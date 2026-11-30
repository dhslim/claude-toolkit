"""Search basecamp's own conversations for what was discussed about a repo or topic.

basecamp is where the user talks through everything centrally. Its notes files keep only
one-line summaries; this pulls the matching exchanges (user message + Claude's reply) from
basecamp sessions on every machine, via the Mongo warehouse, so a repo session can start a
deeper dive with the full central context.

    python basecamp_context.py hanaro 명치과 ymdc --days 14

An exchange matches when any term appears in it (case-insensitive). Newest first, trimmed,
capped by --max-chars. Secrets and personal data are redacted before printing.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from _shared import force_utf8_io, get_db  # noqa: E402

KST = timezone(timedelta(hours=9))

REDACT = [
    (re.compile(r"\b\d{6}-?[1-4]\d{6}\b"), "[주민번호]"),
    (re.compile(r"\b01[016789][-\s]?\d{3,4}[-\s]?\d{4}\b"), "[전화번호]"),
    (re.compile(r"(?i)((?:비밀번호|비번|password|passwd|pw|token|api[_-]?key)\s*[:=：]?\s*)\S+"), r"\1[redacted]"),
]


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text") or "" for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def is_real_user(text: str) -> bool:
    """A message the user typed, not a tool result, hook output or skill body."""
    t = text.lstrip()
    return bool(t) and not t.startswith(("<", "[Request interrupted", "Base directory for this skill",
                                         "Stop hook feedback", "Caveat:"))


def redact(text: str) -> str:
    for pat, repl in REDACT:
        text = pat.sub(repl, text)
    return text


def trim(text: str, limit: int) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " …"


def parse_ts(value) -> datetime | None:
    """Message timestamps are ISO strings ('...Z') in the warehouse; tolerate datetimes too."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def exchanges(session: dict, since_utc: datetime):
    """Yield (timestamp_kst, user_text, reply_text) per user turn."""
    cur = None
    for m in session.get("messages") or []:
        text = text_of(m.get("content"))
        if m.get("role") == "user" and is_real_user(text):
            if cur:
                yield cur
            ts = parse_ts(m.get("timestamp"))
            cur = None
            if ts is None or ts >= since_utc:
                cur = [str(m.get("timestamp_kst") or "")[:16], text, []]
        elif m.get("role") == "assistant" and cur and text.strip():
            cur[2].append(text)
    if cur:
        yield cur


def main() -> None:
    force_utf8_io()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("terms", nargs="+", help="repo, clinic, schema or topic words to match")
    ap.add_argument("--days", type=int, default=14, help="look back this many days (default 14)")
    ap.add_argument("--max-chars", type=int, default=30000, help="total output cap (default 30000)")
    args = ap.parse_args()
    # a huge --days overflows datetime arithmetic; ten years covers all history
    args.days = max(0, min(args.days, 3650))

    terms = [t.casefold() for t in args.terms if t.strip()]
    since_utc = datetime.now(timezone.utc) - timedelta(days=args.days)
    client, db = get_db()
    sessions = list(db["sessions"].find(
        {"project": {"$regex": r"[\\/]basecamp$"}, "last_synced_at": {"$gte": since_utc.replace(tzinfo=None)}},
        {"session_id": 1, "device": 1, "messages": 1},
    ))
    client.close()

    hits = []
    for s in sessions:
        for ts, user, replies in exchanges(s, since_utc):
            reply = "\n\n".join(replies)
            blob = (user + "\n" + reply).casefold()
            score = sum(blob.count(t) for t in terms)
            if score:
                hits.append((ts, s["session_id"][:8], s.get("device", "?"), user, reply, score))

    if not hits:
        print(f"No basecamp conversation in the last {args.days} days mentions: {', '.join(args.terms)}")
        return

    hits.sort(key=lambda h: h[0], reverse=True)
    print(f"# basecamp conversations about: {', '.join(args.terms)}")
    print(f"{len(hits)} matching exchanges in {len(sessions)} session(s), last {args.days} days, newest first\n")
    used, shown = 0, 0
    for ts, sid, device, user, reply, score in hits:
        block = (f"## {ts} KST · session {sid} · {device}\n"
                 f"**User:** {trim(redact(user), 800)}\n\n"
                 f"**Claude:** {trim(redact(reply), 2500)}\n")
        if used + len(block) > args.max_chars and shown:
            print(f"_…{len(hits) - shown} older matching exchanges not shown (raise --max-chars or narrow the terms)._")
            break
        print(block)
        used += len(block)
        shown += 1


if __name__ == "__main__":
    main()
