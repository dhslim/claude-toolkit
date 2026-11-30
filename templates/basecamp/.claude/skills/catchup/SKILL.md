---
name: catchup
description: Bring basecamp up to date with work done elsewhere — Claude sessions in other repos (both machines), repo commits and changes, new fix runs, reports and chat downloads — since the last catch-up. Use when opening a day, before wrapping a day, or when the user asks what happened in other repos or sessions.
argument-hint: "[--since 2026-01-01T18:00+09:00]"
---

# Catch up the tower

basecamp collects; other repos install nothing. Run from `~/basecamp`.

1. `git pull` basecamp.
2. Run the collector (read-only). It prints a markdown digest:
   - Windows: `<claude-toolkit path>\.venv\Scripts\python.exe scripts\catchup.py $ARGUMENTS`
   - Mac: `<claude-toolkit path>/.venv/bin/python scripts/catchup.py $ARGUMENTS`
   - Set `PYTHONIOENCODING=utf-8`. Without `--since` it starts from the latest `caught_up:` / `wrapped:` / `started:` in `journal/`.
   - If the digest is long, write it to the scratchpad and read it from there.
3. Read `threads.md` and today's journal, then turn the digest into the record:
   - **Log:** one line per meaningful event, with its time and `[repo]` tag. Write what was done or decided, not what was asked. Skip chit-chat, quizzes, and sessions that only read things.
   - **Threads:** finished → Done with the date. Moved forward → update its next step. New request → new thread (who asked, source, next step, where).
   - **Warnings:** flag anything that changes what someone else relies on, such as writes to production, overwritten shared dev data, deadlines slipping or promises made in a session. Put ⚠ in front.
   - **Repos:** a repo not in `repos.md` → add it. Unpushed or uncommitted work only matters if it changed since the checkpoint.
   - **Files:** reports and chat downloads. Note them, and open one only if it bears on an open thread .
4. Set `caught_up: <now ISO>+09:00 (<machine>)` in today's front matter, adding the line under `wrapped:` if it is missing.
5. Commit and push basecamp. Then tell the user, in a few bullets: what happened elsewhere, what changed in threads, and anything flagged ⚠.

Never copy personal data, passwords or tokens into basecamp. Summarize sessions; never paste them.
