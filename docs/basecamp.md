# The basecamp pattern

basecamp is a private git repo that works as your daily journal and control tower. You open Claude Code there
every day and do the day's work from it, whatever repo it touches. Claude keeps the record current as you go:
today's log, open threads, who asked for what, and which repo each thing lives in.

It answers the questions that get lost between sessions: what did I promise, to whom, by when; what happened in
the other repo yesterday; what is still open before I hand this over.

## The loop

```
 other repos (their own sessions)            basecamp
 ─────────────────────────────────           ─────────────────────────────────────
 work happens, sessions are synced    ──▶    /catchup  reads sessions (MongoDB warehouse),
 to MongoDB by this toolkit                  git activity, watched folders → journal + threads

 /basecamp  ◀──  reads threads, journal, repos, decisions for *this* repo (read-only)
```

- **`/catchup`** (basecamp only, writes): collects everything since the last checkpoint and turns it into Log lines,
  thread updates and warnings. Run it when opening a day, before wrapping, or whenever you ask what happened elsewhere.
- **`/basecamp`** (any repo, read-only; installed by INSTALL step 16): briefs a repo session on what basecamp knows about it.
- Other repos install nothing. basecamp collects.

## Layout

| Path | What |
|---|---|
| `CLAUDE.md` | the rules: session start, the day rule, keeping the record current, what never to store |
| `threads.md` | every open loop: Active, Waiting on others, Done (last 7 days) |
| `repos.md` | every repo, its path on each machine, its purpose |
| `incidents.md` | links to postmortems |
| `journal/YYYY-MM/YYYY-MM-DD.md` | one file per day, front matter `started` / `wrapped` / `caught_up` |
| `scripts/catchup.py` | read-only collector behind `/catchup` |
| `.claude/skills/catchup/` | the `/catchup` skill (project skill: only loads in basecamp sessions) |

## Set one up

1. Install this toolkit first (session sync to MongoDB is what `/catchup` reads).
2. Copy `templates/basecamp/` to `~/basecamp`, `git init`, and push it to a **private** repo.
3. Edit `scripts/catchup.py`: `REPO_ROOTS` (where your repos live), `WATCH` (folders worth noticing),
   `DEVICE_NAMES` (hostname to friendly name, e.g. `DESKTOP-ABC123` and `Your-MacBook.local`), and `TOOLKIT`
   (this repo's path; defaults to `~/Desktop/claude-toolkit` on Windows and `~/Projects/claude-toolkit` on the
   Mac, or set the `CLAUDE_TOOLKIT_DIR` environment variable instead of editing it).
   On the Mac, macOS may block reading Desktop, Documents and Downloads until your terminal app is granted access
   (System Settings > Privacy & Security > Files and Folders). catchup skips folders it cannot read rather than
   failing, so a missing repo or watched folder in the digest usually means that permission is off.
4. In `.claude/skills/catchup/SKILL.md`, replace `<claude-toolkit path>` with this repo's path.
5. Open Claude Code in `~/basecamp`. It opens the first day itself.

## Rules that make it work

- One line per meaningful event, with the time and a `[repo]` tag. Write what was done or decided, not what was asked.
- Every thread says who asked, where, the next concrete step, and the full path of the repo.
- Flag anything that changes what others rely on (production writes, shared data, slipping promises) with ⚠.
- Commit and push basecamp after each meaningful update, so both machines agree.
- Never store passwords, tokens or personal data. Summarize chat exports; never paste them.
