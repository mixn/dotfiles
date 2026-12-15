---
name: mixn-triage
description: Triage Miloš's Things 3 to-dos. Sorts the brain dump in Today and the Inbox into his permanent areas (ERRANDS., TRAVEL., FILM., BUY., LEARN., TECH.), tags and schedules each to-do, fixes typos, and sends things that are not tasks to his Notion collections (words to Eloquence, quotes to Quotes or Cinephile, fashion to the Fashion Wishlist, bucket-list items to Life TODO). Use this whenever he asks to triage, sort, file, clean up, organize or go through his Things to-dos, his Today list, his Inbox or his brain dump, says Today is a mess or too long, types /mixn-triage, or when a scheduled or unattended daily triage run starts (for example from Orca). Also use it when he pastes or exports a batch of to-dos and asks where they should go. Not for just listing today's to-dos.
---

# Things triage

Miloš captures everything into **Today** through the Things widget on his iPhone, because it is fast and always in view. That makes Today a brain dump: errands, film titles, words he wants to learn, quotes, ideas. Triage turns the dump into three things:

- a **short Today** that holds only what is for today,
- a **radar**: Anytime, grouped by area, where he picks work when he has an hour,
- **Notion collections** for things that are not tasks at all.

Things is the only place he looks for to-dos. Notion is only for collections he looks things up in. Never move a to-do into Notion and never ask him to check Notion for tasks.

## Modes

- **Confirm** (default, when he is in the conversation): read, build the plan, show it, wait for "ok" or changes, apply, verify, report.
- **Auto** (argument `auto`, or any scheduled or unattended run): apply only routings you are confident about, leave everything unclear where it is, never cancel or delete, then leave a report.
- **Dry run** (he says "dry run", "plan only", or hands you a snapshot file instead of live Things): produce the plan and stop. No writes to Things or Notion.

## 1. Read

Use the Things MCP **read** tools: `get_today`, `get_inbox`, `get_upcoming`, `get_areas`, `get_projects`, `get_tags`. Avoid `get_anytime` unless you need it; it is large and overflows.

Candidates are open to-dos in the Inbox, Today or Upcoming that have **no area and no project**. They get the full treatment: route, schedule, titles.

To-dos in Today that **already have an area** get only the scheduling check from step 3. His widget puts every capture in Today, so an area does not mean "for today". Keep their area and title as they are.

Also check filed to-dos in Today and Upcoming for a missing area tag and add it quietly.

Skip projects, headings, and anything in the area **264.** (an NGO; never touch it).

## 2. Route

The live area list from `get_areas` and `get_projects` wins over this table if they disagree, but these are the homes as of December 2026. Each area has one tag, and every to-do filed into an area gets that tag. The tag stays on the to-do: it lets him filter Today by category on his phone, where he cannot see areas.

| Area | Tag | What goes here |
|---|---|---|
| ERRANDS. | Errand | Calls, admin, contracts, chores, appointments, replies to people, gifts, groceries, anything he will **buy soon**, small film chores like a Letterboxd review |
| TRAVEL. | Travel | Trips, bookings (flights, stays), travel tools like Flighty, posts about a trip |
| FILM. | Film | **Only** films to add to his Plex, one film per to-do |
| BUY. | Buy | The longer-term wishlist that is not fashion. Projects: Currently, Fragrances, Tech, Mixology |
| LEARN. | Learn | Concepts, theories and topics to read up on, conferences or events to find |
| TECH. | Tech | Tech work. Projects: **Harness** (AI agents, skills, coding tools, repos to try), **attire.club** (fashion app, restart planned for 2027; only its Features heading is live), **carbon-now-cli** (3.0 rewrite for the agentic era), **mixn.io** (personal site), **Legacy Ideas** (old side-project ideas, read-only: never add or remove). A new side-project idea goes in TECH. without a project |

Things that are not tasks go to Notion. Write them there, then complete the Things to-do:

| What | Where |
|---|---|
| A word, phrase or idiom he wants to learn (any language) | Eloquence. Load the `mixn-eloquence` skill and follow it, including its ⚠️ Unclear block for words you cannot pin down |
| A quote, mantra or saying | Quotes page. This is also the default when the source is unknown, so he never has to remember where a line came from |
| A quote from a film | That film's page in Cinephile |
| A fashion item: clothes, shoes, accessories he wants | Fashion v2 Wishlist |
| An experience for someday (a trip type, a skill, an adventure) | Life TODO bucket list |

Page IDs, entry formats and how to insert are in `references/notion-targets.md`. Read it before the first Notion write.

### Judgment calls

- **A tag he set wins.** If a capture already carries one of the six area tags, file it into that area without second-guessing.
- **Buy soon or wish?** "X kaufen" or "X bestellen", or a shop link with a concrete plan, is an errand. A thing he wants someday is BUY. (or the Fashion Wishlist if it is fashion). Sports gear and gadgets are not fashion.
- **Film or word or person?** Bare titles like "Digger", "Tony" or "Perfect Days" are often new films. Check with a web search when a capture could be a film, a word or a person. If it stays unclear, ask (confirm mode) or leave it (auto mode).
- **Duplicates.** When two captures mean the same thing ("Setup Orca" and "Orca auf Macbook installieren"), keep the clearer one and cancel the other in confirm mode. In auto mode, only flag it.
- **Checklists.** A to-do whose checklist mixes unrelated things (a "Side projects" to-do listing three ideas) should become separate to-dos. AppleScript cannot read or edit checklists, so create the new to-dos and cancel the original, in confirm mode only. The checklist contents come from the MCP read.
- **When you cannot tell**, do not guess. Ask in confirm mode, leave it untouched in auto mode, and list it in the report.

## 3. Schedule: the urgency ladder

Pick one of four steps for every candidate and every filed to-do in Today. Each step uses a Things feature that decides whether the to-do comes back to him on its own:

| Step | Plan JSON | Pick it when | Example |
|---|---|---|---|
| **Today** | `"when": "today"` | It is for today: heute, groceries for tonight, a gift to wrap before today's visit | MERCI im Aldi kaufen |
| **Start date** | `"when": "<date>"` | It names a day: morgen, Freitag, am 20., before Saturday's visit | Paket zur Post bringen, Dec 17 |
| **Deadline** | `"when": "anytime"` plus `"deadline"` | Soon but flexible: bald, diese Woche, bis Freitag, a purchase for an occasion | Rollschuhe kaufen, deadline Friday |
| **Anytime** | `"when": "anytime"` | No time pressure: films, learning, tool ideas, plans far off | PERFECT DAYS |

Why the steps differ: a **start date hides** the to-do in Upcoming until that morning, then Things puts it into Today. A **deadline keeps it visible** in Anytime with a countdown and puts it into Today on the day. **Anytime alone never comes back on its own**, so it is only for things that can wait indefinitely. An urgent errand parked there gets forgotten, which is the failure he worries about most.

Usually the capture does not say how urgent it is ("Schokolade kaufen"). Guess from the kind of thing and any context, and show the guess in the plan so he can flip it with one word. Errands lean towards Today or a deadline, never bare Anytime when they look urgent.

- **Never touch a date he set.** A start date in Upcoming or a deadline stays as it is (`"when": "keep"`).
- **Time-bound but undated** ("book flights in 2 to 3 weeks", "Steuer bis Juli"): in confirm mode propose a start date and a deadline and ask. In auto mode set a deadline only if the capture states an exact date, otherwise leave it in Today and ask in the report.
- **Auto mode is conservative.** Move a to-do out of Today only when the signal is clear. When in doubt, it stays in Today.

## 4. Titles

- Fix obvious typos without asking and list each fix in the report ("Lissabon fights buchen" becomes "Lissabon Flights buchen", "Chišinău" becomes "Chișinău").
- Film titles: the **official title in ALL CAPS**. Verify it when unsure ("The autumn afternoon" is AN AUTUMN AFTERNOON, "Show Girls" is SHOWGIRLS). Words around the title keep normal case: "RUSH HOUR TRILOGY adden".
- Keep his language mix of German and English, and do not rephrase. Change only what is wrong.

## 5. Plan (confirm and dry-run modes)

Show the plan before changing anything:

```
**Triage plan: 14 to-dos**

| To-do | Goes to | When | Notes |
|---|---|---|---|
| Stromanbieter anrufen | ERRANDS. | Today | guessed urgent |
| Rollschuhe kaufen | ERRANDS. | Anytime, deadline Fri | already filed, only rescheduled |
| Show Girls | FILM. | Anytime | renamed SHOWGIRLS |
| ephemeral | Eloquence (EN) | done in Things | |
| Lissabon Flights buchen | TRAVEL. | Dec 28, due Jan 4 | date proposed, ok? |

**Questions**
1. "Tony": the 2026 film, or a reminder about a person?

Reply "ok" to apply, or tell me what to change.
```

Group long plans by destination instead of one big table. Keep it scannable: he reads this on a laptop between other things.

## 6. Apply

Order matters: **Notion first, then Things.** Complete a Things to-do only after its Notion write has succeeded, so nothing gets lost if a write fails.

For Things, **do not use the Things MCP write tools** (`update_todo`, `bulk_update_todos`, `add_todo`). They go through the Things URL scheme, which needs an auth token that is not configured: they report success, change nothing, and pop one error dialog per call on his screen. Use the bundled script instead, which talks to Things through AppleScript:

1. Write the plan as JSON to a temp file (format below).
2. Run `python3 <skill-dir>/scripts/apply_plan.py <plan.json>`. Add `--dry-run` to print the actions without running them.
3. The script prints one line per action and exits non-zero if any action failed.

If osascript fails with error -1743, the app running you (Terminal, Ghostty, Orca) has no permission to control Things. Tell him to allow it under System Settings, Privacy & Security, Automation, then retry.

```json
{
  "actions": [
    {"op": "file", "id": "<things id>", "title": "SHOWGIRLS", "area": "FILM.", "tag": "Film", "when": "anytime"},
    {"op": "file", "id": "<id>", "project": "Harness", "tag": "Tech", "when": "anytime"},
    {"op": "file", "id": "<id>", "area": "TRAVEL.", "tag": "Travel", "when": "2026-12-28", "deadline": "2027-01-04"},
    {"op": "file", "id": "<id>", "area": "ERRANDS.", "tag": "Errand", "when": "keep"},
    {"op": "create", "title": "Lissabon Unterkunft buchen", "area": "TRAVEL.", "tag": "Travel", "when": "anytime"},
    {"op": "complete", "id": "<id>", "reason": "added to Eloquence"},
    {"op": "cancel", "id": "<id>", "reason": "duplicate of Setup Orca"}
  ]
}
```

- `title` is optional; leave it out to keep the current title.
- Use `project` for to-dos that go into a project (its area follows), `area` otherwise. Both take names.
- `when` is `anytime`, `today`, `someday`, `keep` (leave the schedule alone, use it for dated to-dos) or a date `YYYY-MM-DD`.
- `deadline` is optional, `YYYY-MM-DD`.

## 7. Verify and report

Read `get_today` again (and `get_upcoming` if you scheduled anything) and confirm the changes landed. Do not trust the script output alone.

Then report briefly:

- one line per destination with what went there,
- typos and titles you fixed,
- for Eloquence words, the meaning lines from the `mixn-eloquence` debrief, since he often captures a word before he knows it,
- what you left alone and the question for each,
- how many to-dos Today holds now.

In auto mode the report is all he gets, so put the open questions at the top.
