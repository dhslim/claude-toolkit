# Claude in Chrome: why auto mode doesn't prompt and bypass does

Observed and tested 2026-11-27, Claude Code 2.1.332 on Windows, VS Code session, site `link.dentium.com`.

## Finding

In **auto mode**, Claude in Chrome actions (navigate, find, scroll, screenshot, zoom) run with no prompt.
In **bypass permissions** mode, the same actions show the extension's own dialog:

```text
Claude in Chrome wants to zoom in on link.dentium.com
1. Allow
2. Allow all actions on link.dentium.com for this session
3. Deny (esc)
```

So for browser work, auto mode is the one that actually runs hands-off, even though bypass is described as
"everything runs without asking".

## Why

Every Chrome action passes two separate gates:

1. **Claude Code's permission check**: the one the permission mode controls.
2. **The Chrome extension's per-site check**: "Claude in Chrome wants to … on <site>". It belongs to the
   extension, not to the mode.

| Mode | Gate 1 (Claude Code) | Gate 2 (extension site check) |
|---|---|---|
| Auto | The classifier reviews the action and approves it | Skipped **because the classifier approved the call** |
| Bypass | Skipped, with no classifier | Nobody approved it, so the extension asks you |

The docs, *Use Claude Code with Chrome → Manage site permissions*:

> In auto mode, when the classifier itself approves a browser call to a site, the extension can skip its own
> per-site check for that call, unless your permission rules deny any site to Claude in Chrome.

The same page, *Permission prompts in VS Code sessions*: with Chrome enabled by default, Claude Code asks before
browser actions on a site you haven't allowed in Manual, Edit automatically, Auto **and Bypass permissions**
modes. In Auto and Bypass that holds until you type `@browser` in the session.

Bypass doesn't approve anything; it skips. Only an approver, the auto mode classifier, can satisfy the
extension's gate. Bypass "skipping" the first gate leaves the second one to you.

## Test (same session, same site)

| Time | Mode | Action | Result |
|---|---|---|---|
| 15:26 | Bypass | `zoom` | Prompted (dialog above) |
| 15:27 to 15:30 | Auto | navigate, find, scroll, screenshot ×3 | No prompt |
| 15:30 | Auto | the same `zoom` | No prompt |

## What to do

- **Browser work:** use auto mode (`"defaultMode": "auto"`).
- **In bypass:** pick "Allow all actions on <site> for this session" once per session.
- **Auto mode trade-off:** its classifier can still block actions, for example piping `Y` into a migration
  CLI prompt. Bypass would not block that.

## Related bugs

- [#110465](https://github.com/anthropics/claude-code/issues/110465): since 2026-11-16, Chrome asks on every
  action even in bypassPermissions and with allow rules (CLI 2.1.325).
- [#95842](https://github.com/anthropics/claude-code/issues/95842): Chrome tools are deliberately held to the
  auto mode classifier even in bypassPermissions.
- [#96096](https://github.com/anthropics/claude-code/issues/96096): Chrome tools prompt on every call in Bypass
  on Windows; "Always allow" ignored.
- [#74715](https://github.com/anthropics/claude-code/issues/74715): "Always allow" for site permissions is saved
  as `once`, so the prompt repeats.

## Sources

- [Use Claude Code with Chrome](https://code.claude.com/docs/en/chrome)
- [Choose a permission mode](https://code.claude.com/docs/en/permission-modes)
