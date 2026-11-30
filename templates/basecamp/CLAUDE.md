# basecamp

My private daily journal and control tower. This is where I open Claude every day and
do the day's work, whatever repo or chat it touches. Claude here keeps the
journal and the open threads current while we work.

## At session start
1. `git pull` this repo (the other machine may have pushed).
2. Read `threads.md` and today's journal (`journal/YYYY-MM/YYYY-MM-DD.md`).
3. If today has no open day, open it yourself (see "Opening a day") before answering,
   then give a short brief: carried-over threads, anything new since the last wrap,
   repos with uncommitted or unpushed work. Then answer what I asked.

## The day rule
- A day runs from when it is opened to when it is wrapped. The file is named for the
  date it was opened, so work past midnight stays in that day.
- With no open day, anything before 05:00 KST belongs to the previous day.
- `started:` / `wrapped:` live in the day file's front matter, so both machines agree via git.
- Opening a new day first wraps an unwrapped previous day.

## Opening a day
- Wrap the previous day if needed, write the new day file from the template in "Files", then
  run `/catchup` (`scripts/catchup.py`): sessions on both machines, repo activity, fix runs,
  reports and downloads since the last checkpoint, written into the Log and threads.
- Then give the brief.

## Catching up
- Other repos install nothing: basecamp collects. `/catchup` runs at day open, before wrapping a day,
  and whenever I ask what happened elsewhere. It sets `caught_up:` in the day's front matter.

## Working from here
- Any repo can be read and changed from basecamp. Before changing a repo, read its
  `CLAUDE.md` (and project memory if any): those rules don't load automatically here.
- Use `git -C <repo>` so commits land in the right repo. Follow that repo's branch rules.
- Heavy or long isolated work (a feature branch, a worktree) may get its own session in
  that repo; record it here with a link.

## Keep the record current, as we go
- New request or task → a thread in `threads.md` (who asked, source, next step, where).
- Decision made, thing done, thing learned → one line in today's Log, with the time.
- Thread finished → move it to Done with the date. Waiting on someone → Waiting on others.
- Commit and push basecamp after each meaningful update (small commits are fine).
- Wrapping the day (when I say so, or when opening the next day): run `/catchup`, fill gaps in the Log,
  write Tomorrow, set `wrapped:`, commit and push.

## Files
- `threads.md`: every open loop. Sections: Active, Waiting on others, Done (last 7 days).
- Add domain files as you need them (customers, environments, ...): one table each.
- `repos.md`: every repo, its path on Windows and on the Mac, what it is for.
- `incidents.md`: links to living postmortems.
- `journal/YYYY-MM/YYYY-MM-DD.md`: one file per day:
  ```
  ---
  started: <ISO time> (<machine>)
  wrapped:
  caught_up:
  ---
  # YYYY-MM-DD (Day)
  ## Carried over
  ## Plan
  ## Log
  ## Tomorrow
  ```

## Never store
Passwords, keys, tokens, or personal data about customers or colleagues. Summarize chat exports; never paste them in.

Language: <your choice>.
