---
name: access-register
description: Record who has access to which team tool, in the team's access register repo, as one pull request a person merges. Use whenever someone is given access to a team tool, accepts an invite to one, has access removed or changed, or is onboarded or offboarded. Triggers on "give <name> access to <tool>", "<name> accepted the <tool> invite", "remove <name> from <tool>", "onboard", "offboard", "add to the access register", "close their access rows". Adds, closes or changes rows in the register only. It never grants or removes access in any tool, and it never stores a password, key, token or recovery code.
---

# access-register

The register is a repo with one file per account (a person or a bot) and one table row per
access. This skill is the standard way to change it. Whoever grants or removes an access
opens the register pull request in the same session. Onboarding and offboarding are meant
to call this skill instead of editing the register themselves.

**No register, no run.** This skill needs a register repo with `accounts/`, `tools.md` and
`scripts/render.py`. If you cannot find one, or the user has none, say so in one line and
stop. Do not create one.

**It records. It does not act.** It never grants or removes access in any tool. Do that
first, in the tool, then record it here. No passwords, keys, tokens or recovery codes go in
the register, not even in Notes.

## Step 0 — what to collect

Ask for anything missing. Never invent a date, a grantor or an access level.

| Need | Notes |
|---|---|
| Account | The person's handbook name (their page name in the handbook's `people/`), or the bot's name and who looks after it |
| Action | `add`, `close` or `change` (see below) |
| Tool | An `id` from the register's `tools.md` |
| Role | One of `owner`, `admin`, `member`, `guest`. When the tool does not state a role, write `member` |
| Access | What else the account can do there, in the tool's own words: seats, teams, scopes. Leave it empty when the role says it all. When the account logs in with an address other than the team's own, add `login: personal address`, never the address itself |
| Admin | `yes` if it lets the account add or remove people or change their rights, `no` if it does not, `not read` when nobody has read the account's admin rights in the tool. Separate from Role: an `admin` role can still be `no`, and a `member` can be `yes` |
| Date | `YYYY-MM-DD`, the day the access was given or removed. `before YYYY-MM-DD` only when the user says the exact day is unknown |
| Granted by | Who gave it. When the user says it is not known, write `not recorded` |
| Source | A ticket link, or `read YYYY-MM-DD` when the row was read from the tool itself |

A tool id that is not in `tools.md`: stop. Tell the user to add the tool to `tools.md`
first (one row: id, tool, what exactly, admin page, who can give access, how the monthly
check reads it; write `not recorded` for what is unknown), in its own pull request.
Then come back.

## Step 1 — get a clean copy of the register

1. Use a fresh clone or a worktree of the register repo, never a checkout with someone's
   uncommitted work. Ask for the repo when you do not know it: it is called `access-register`
   in the team's GitHub org.
2. `git fetch origin`, then branch off `origin/main`: `git switch -c register/<yyyy-mm-dd>-<account>-<tool> origin/main`.
   This works in a worktree too, where `main` may be checked out elsewhere. A change
   spanning several tools or people takes a short name for the whole change.
3. Read `README.md` first. Its rules bind every step below.

## Step 2 — edit the account file only

Find the file before creating one: search `accounts/` for the name and for the person's
github, linear and slack handles, because file names do not always match the name slug.
Create a file only when nothing matches. A new file is `accounts/<handbook-name>.md`, the
lowercase slug of the name (`jane-doe.md`). A guest with no handbook page uses the slug of
their name. Only account files are edited here. `ACCESS.md`
is rebuilt by the script in Step 3, and `tools.md` is not touched.

- **No file for the person yet:** create it. Copy the shape of a neighbouring file: front
  matter with `name`, `type: person`, `handbook` (leave it out for a guest who has no handbook page), then the handles the tool pages show
  (`github`, `linear`, `slack`, only the ones known), a `# Name` heading, and the table with
  the nine columns `Tool | Role | Access | Admin | Onboarded | Offboarded | Granted by | Source | Notes`.
  A bot takes `type: bot` and `looked-after-by`.
- **`add`:** check first for a live row for that tool (`Offboarded` empty). If there is one,
  ask whether this is a `change`. Otherwise append one row. `Offboarded` stays empty.
- **`close`:** find the live row (same tool, `Offboarded` empty). Show it to the user. Fill
  `Offboarded` with the date the access was actually removed. Keep the grant's Source; add
  the ticket or read that records the removal to Notes, with a reason if one is worth
  keeping. Zero or several live rows for that tool: ask which.
- **`change`:** close the old row (`Offboarded` = the change date, add `replaced by <new access> on <date>` to Notes),
  then add the new row with the same date as `Onboarded`. Zero or several live rows for that
  tool: ask which.
- **Offboarding a person:** list every live row in their file. Close them one tool at a
  time, and only after the user confirms the access was removed in that tool. A row whose
  removal is not confirmed stays open, and goes in the pull request body as still to do.

Notes are added to, never replaced: keep what a row's Notes already say, such as a caveat
about what was not read, and append after a semicolon.

A pending invite is not access yet: record it once the person has accepted.

Rows are never deleted or reworded. Do not touch any other row. Avoid `|` in free-text
cells: `render.py` splits on it.

## Step 3 — build and check

From the register's root:

    python3 scripts/render.py
    python3 scripts/render.py --check

`--check` must pass. It fails on an unknown tool, a wrong date, an Admin that is not
`yes`, `no` or `not read`, a Role that is not `owner`, `admin`, `member` or `guest`, an empty Source,
or an ACCESS.md that was not rebuilt. Read the diff once: it should be your rows, the
matching ACCESS.md lines, and nothing else. On a conflict in ACCESS.md, take the other
side's file and run `python3 scripts/render.py` again. Never merge it by hand. On a
conflict in an account file (two pull requests on one person), keep both sides' rows, then
re-render.

## Step 4 — one pull request

Open ONE pull request with `gh pr create`, or the repo's own path. Never
push to main and never merge: a person merges it. The body says, per row, what changed
(added, closed, replaced), the tool, the date and the source, plus any row left open at an
offboarding. No secrets in the body either.

## Guardrails

- Records only. If the access still has to be given or removed in the tool, say so and do
  that first or ask the user to.
- One pull request per run. Several tools for one person go in it together.
- Never reuse an old row for a new access, and never delete one.
- Only Access, Offboarded and Notes may stay blank. When Role, Admin, the date or Source is
  missing, stop and ask: `--check` fails on a blank there, and a guess is worse. Granted by
  is asked too, and is `not recorded` when the user says it is not known.
