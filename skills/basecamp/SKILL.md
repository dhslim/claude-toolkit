---
name: basecamp
description: Load the context basecamp (the user's journal and control tower at ~/basecamp) holds about the current repo — open threads, promises and deadlines, who asked, recent decisions, clinic and schema facts, gotchas. Use at the start of work in any repo other than basecamp, or when the user asks what basecamp knows, what's open, or what was decided about this repo.
argument-hint: "[topic to focus on, e.g. a client or project name]"
---

# Context from basecamp

basecamp lives at `~/basecamp` (Windows `C:\Users\user\basecamp`, Mac `~/basecamp`). This skill only **reads** it.
basecamp collects work from other repos itself with its own `/catchup`, so don't write to it from here.

1. `git -C ~/basecamp pull -q`. If that fails, read what's on disk and say it may be stale.
2. Work out what this session is about:
   - the current repo: its folder name and `git remote -v`
   - `$ARGUMENTS`, if given, narrows it further (a client, a topic)
3. Read these from `~/basecamp` and keep only the parts about this repo, its clinics and schemas, or the topic:
   - `repos.md`: this repo's row (purpose, notes)
   - any other index files in basecamp (e.g. a clients or environments list): the entries this repo touches
   - `threads.md`: matching threads in Active, Waiting on others, and recent Done
   - `journal/<YYYY-MM>/`: today's file and the two before it. Log lines about this repo, its clinics or the topic, and the Tomorrow lists
   - `incidents.md`, and `handover/overview.md` (the section for this repo), only if they mention it
4. Pull the detail from basecamp's own conversations. The files above are one-line summaries;
   the user talks things through in basecamp sessions, and that's where the why, the numbers
   and the exact asks live. Search them, don't load them (a day's session runs to thousands of messages):
   ```
   <toolkit>/.venv/Scripts/python.exe <toolkit>/skills/basecamp/basecamp_context.py <terms> --days 14
   ```
   (`<toolkit>` is the claude-toolkit checkout; on the Mac the interpreter is `.venv/bin/python`.)
   Terms: the repo name plus every clinic, schema and topic word step 3 surfaced, plus `$ARGUMENTS`.
   It prints matching exchanges newest first, capped and redacted. If it finds too much, narrow the terms
   or lower `--max-chars`; if the warehouse is unreachable, say so and continue with the files.
5. Reply with a brief, about 25 lines at most:
   - **Open here:** threads, next steps, who asked, deadlines or promises (with dates)
   - **Recent:** what was done or decided lately, with dates
   - **From basecamp conversations:** the decisions, numbers, open questions and pending answers
     that the files don't carry, each with its date and session ID (e.g. `0e4e5e06, 11-23 12:50`)
   - **Watch out:** gotchas and warnings, e.g. which environment is really production, or a shared dev database someone overwrote
   - Cite the basecamp file for each file-based point, as a full path
   Keep the full matching exchanges in mind for the rest of the session; quote them when asked.
6. If neither the files nor the conversations mention this repo, say so in one line and stop.

Before changing this repo, still read its own `CLAUDE.md`; basecamp context doesn't replace it.
Never repeat secrets or personal data (national ID numbers, customer names or phone numbers), even if a basecamp file contains one by mistake.
