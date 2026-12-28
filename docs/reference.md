# scripta reference

The details behind the [README](../README.md): every skill, updates, the hooks, settings,
Zoom, the `prototype` plugin, and what is not done yet. To set up a team, start with
[Getting started](getting-started.md).

## Every skill, in detail

Eleven skills, all under the `scripta:` namespace in the slash menu:

| Skill | Status | What it does |
|---|---|---|
| `setup` | shipped | gets your Claude Code wired to the handbook: clone/locate the repo, folder config, auto-update repair. A team with no handbook gets a new, empty one from the template, and an existing one is checked for the files the skills need. Idempotent — safe to re-run |
| `daily-digest` | shipped | transcript (your Zoom / file / paste) → digest + candidate decisions → **you triage** → draft ADR PRs to the handbook, plus (opt-in) proposed task updates for your task board — matches existing items before proposing new ones, never edits the board itself. Where the handbook's weekly lane is on (the Hub's by default), every run also adds the meeting's confirmed finished work to the week's weekly-update draft PR. Optional on a Mac or Windows PC: a noon schedule opens it at 12:00 on weekdays for your own meetings (see the skill's "Run it every day at noon"). |
| `document` | shipped | saves a verified fact from the current chat into the right handbook page as a small PR, in about 30 seconds |
| `compound` | shipped | the end-of-session sweep as its own command: finds every nugget worth saving in a long session and triages them with you (document's sweep mode as a menu item) |
| `catch-up` | shipped | the returner's briefing: "what did I miss" answered from the decision log and merged changes for your absence window. Read-only |
| `deep-plan` | shipped | the enforced plan → clear → execute flow: plan with full context, write the plan to a file, execute from a fresh session that reads only the plan |
| `curate` | shipped, in use | the declutter step: freshness lint + `last-verified` scan over the handbook → **you triage** → owner-nudge PRs |
| `hardening-interview` | shipped | a short interview (max 10 questions) that re-verifies the pages in your own domain, from the handbook's `people/` map |
| `weekly-update` | shipped | the blocks each digest added to the week's draft PR (the dailies only where a block is missing) plus the fixed number sources → one draft entry for the whole team → **the PMs confirm it in a draft PR** → merging publishes it. Writes to the handbook's `updates/`, never to `status.md`. Can also build a readable page of every week, when the handbook names one |
| `access-register` | shipped | the standard way to change the team's access register (a repo of who has which tool, since when, and who gave it): `add` a row, `close` one when access is removed, or `change` (close and add), then rebuild the table, run the register's check and open one pull request a person merges. Offboarding closes every live row, one tool at a time, after each removal is confirmed. It records only: it never grants or removes access and never stores a secret |
| `writing` | shipped | **not a command** — the shared write gate the five handbook-writing skills load before they commit. Four questions per sentence: is this source of truth, does it need saying, is it the fewest words, is it one atom with what the repo already says. Also the single home for the `last-verified` rule, the verbatim-quote boundary, and the deslop handoff |

## Updates

**Updating later — turn on auto-updates (recommended).** A marketplace added via
`/plugin marketplace add` does NOT update itself. Declare it in `~/.claude/settings.json` with
`"autoUpdate": true` and it refreshes on every session start:

```json
{ "extraKnownMarketplaces": {
    "scripta-plugin": { "source": { "source": "github", "repo": "team-blue-Hub/scripta" },
                 "autoUpdate": true } } }
```

Manual alternative: `/plugin update scripta@scripta-plugin`, or the "Update now" button
under `/plugin` → Installed.

## Optional pieces

**A deslop skill.** The skills run their new text through a deslop skill when
one is installed, and do a short check of their own when none is. (At the Hub, it comes with
`core@ai-recipes`.)

**Zoom connector.** Connect Zoom in your claude.ai connector settings and
daily-digest pulls transcripts of meetings you attended, by itself. Without it, hand the
skill a transcript file or paste text — same result, one manual step more.

**A check for calls with no summary.** One day's digest PR holds every call of that
day, so a day where one call was summarized looks done even when another call has no
summary. `skills/daily-digest/scripts/missed_summaries.py` names each call with no
summary over the last 5 weekdays. A call counts as summarized when its block is in the
week's update, a decision's `## Source` names it, or a digest PR lists it under
`## Meetings`. List the calls in the handbook's `scripta.json`:

```json
{ "digest": { "calls": [
  { "title": "Team - Daily", "days": "tue-fri", "owner": "gh-login", "backup": "gh-login" },
  { "title": "Team - Planning", "days": "mon", "owner": "gh-login" }
] } }
```

`title` is the call's Zoom title, `days` uses the noon schedule's format, and `owner` and
`backup` are GitHub logins, mentioned next to a missing call. Run it from a handbook
checkout to see the list. To run it every weekday morning, add a workflow to the handbook
repo. With `--issue` it opens one "Call summaries missing" issue there, comments on it
each morning while a call is missing, and closes it once none is:

```yaml
on:
  schedule:
    - cron: '0 7 * * 1-5'
  workflow_dispatch:
permissions:
  contents: read
  pull-requests: read
  issues: write
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/checkout@v4
        with:
          repository: team-blue-Hub/scripta
          path: .scripta
      - run: python3 .scripta/skills/daily-digest/scripts/missed_summaries.py --issue
        env:
          GH_TOKEN: ${{ github.token }}
```

The check has no Zoom access, so a holiday or a cancelled call shows up as missing too.

## Zoom troubleshooting (read before your first digest)

1. **"No permission" on transcript/summary of a meeting you attended** — the host's
   recording-share settings gate attendee access, and Zoom does NOT update permissions
   when attendees are added to an existing invite. Fix is host-side: tell the host,
   don't work around it.
2. **The meeting's assets come back with no transcript (`has_permission: false`)** — do NOT
   reconnect the connector, it does not help. Zoom switches on your API access to a recording
   when you first open its share link in the browser. Open the `play_url` once, then retry —
   the transcript appears within seconds. If `processing: true`, the recording itself isn't
   ready yet; that clears within the hour, and the click rule applies after.
3. Old meetings from before an invite recreation stay invisible. That's expected;
   ask the host for the transcript file instead.

## The knowledge hooks: relevance-gated, not every session

Two hooks work together:

- `hooks/load_scripta_context.py` (SessionStart) points every session at the handbook
  without loading it: the path, that it's authoritative for team facts only (decisions,
  strategy, org, how-we-work), and that it never outranks the current session's work,
  the code, or the user's own memory. It still runs the freshness `git pull` at most
  every 30 min (`SCRIPTA_HOOK_TTL_MIN`).
- `hooks/load_scripta_on_prompt.py` (UserPromptSubmit) injects the map pages
  (`index.md` + `where-truth-lives.md`) only when the prompt looks like a team-fact
  question, via a conservative trigger match checked before any file or git access.
  Everything else passes through untouched. Claude Code moves a hook text over 10,000
  characters to a file, so the maps travel in parts of at most 9,000 bytes: `hooks.json`
  registers this hook three times (`--part 1` to `--part 3`), and each registration
  sends one part. A small handbook is one part; a bigger one uses more, so every
  registry row still arrives. The freshness pull here runs after the read, in the
  background, so it shows from the next prompt on.

The session-start hook also warns about dead links. When a link in `where-truth-lives.md`
did not open for you, because it is gone or you have no access, the session gets one line
naming it, so it says it could not read that source instead of guessing. The check runs in
the background at most once a day (`SCRIPTA_LINK_CHECK_HOURS`, default 24), with your own
GitHub login, so session start stays instant. A check that cannot run, for example
offline, keeps the last warning. The result is kept in the handbook
checkout's `.git/`, so a checkout that is a git worktree gets no warning.
`SCRIPTA_LINK_CHECK=0` turns it off.

Handbook location defaults to `~/PROJECTS/hub-scripta-handbook`, falling back to
`~/PROJECTS/scripta`. To point at a checkout elsewhere, set
`"handbook_path"` in `~/.config/scripta/config.json`, or the `SCRIPTA_HANDBOOK_PATH`
env var (env wins). Every skill looks in the same order as the hooks, and `setup` writes
`handbook_path` for any checkout that is not `~/PROJECTS/hub-scripta-handbook`.

A handbook names its own Linear in `scripta.json` at its root:
`{ "linear": { "workspace": "...", "team": "...", "label": "..." } }`. The daily
digest's task and status lanes use it. Without the file, the Hub's handbook keeps
the Hub's Linear, and any other handbook runs the digest with no Linear.

The same file turns the digest's weekly lane on or off: `{ "weekly": { "enabled": true } }`.
Without it, the lane runs on the Hub's handbook, as before, and is off on any
other handbook, since only the Hub has a weekly update today.

Registration is automatic — both hooks are declared in `hooks/hooks.json`, so they load
wherever `scripta` is enabled (per-project via `enabledPlugins`) and resolve
`${CLAUDE_PLUGIN_ROOT}` at runtime. Nothing to wire by hand, and they survive plugin
updates. Both stay silent where no handbook checkout is found, so a global enable is
harmless. (The commands use `python3`; on Windows you may need `python` or `py -3` instead.)

## Known issues / not yet

- Two attendees digesting the same meeting create duplicate decision PRs — dedup by meeting
  UUID in the ADR Source header is planned; until then the PR reviewer catches it.
- Zoom dual-channel transcripts (two speech models writing garbage twins) are handled;
  orphan garbled lines are reconstructed and explicitly flagged for verification.
- The knowledge hooks are new and not yet measured at scale. Per-prompt injection of every prompt stays off the table
  (measured and rejected); the trigger-gated version above is a different shape
  and has not itself been measured yet.
- Report anything confusing during install as an issue.

## A second plugin in this marketplace: `prototype`

`/prototype` (plugin `prototype`) turns a described idea into a self-contained
web page and opens it locally for you to review. When you ask to publish, it opens a PR
to your team's prototypes repo and returns an unguessable GitHub Pages URL. Prototypes are one kind of page it builds; dashboards, screens and
report mocks are equally in scope. It routes on whether the page needs a durable,
linkable URL, not on whether it is product-shaped: a product-shaped page gets the live
styles and the live widget, a design page gets the team's generated token artifact and
no widget, and a genuinely throwaway page nobody links to afterwards goes to a Claude
artifact instead. The prototypes repo is the default destination, not the only one: ask
for the page in your own project and it is built there, styled the same way, with no
repo and no PR. Generic by
design: the target repo comes from the `TB_PROTOTYPES_REPO` env var (`org/name`), set
once per team in a shared `.claude/settings.json`; when it's not set, the skill uses
`<org>/prototypes` for that run if exactly one of your orgs has it, with Pages served
from `main` and push access, else it asks and stops instead of writing anywhere else.
It's a standalone plugin on purpose, not a
skill bundled into the `scripta` pack — generic so any team can adopt
it without company-specific tooling.

Being a separate plugin means it needs its own one-time install: the marketplace clone
auto-updates over time, but that only refreshes plugins already installed, never a
brand-new one that just appeared in the listing. Run `/plugin` in Claude Code, find
"prototype" under the scripta-plugin marketplace, and click Install. After that,
`/prototype` is available and auto-updates like any other installed plugin. Details:
[plugins/prototype/README.md](../plugins/prototype/README.md).
