# CrewGage User Manual

CrewGage is a terminal application (built with [Textual](https://textual.textualize.io/)) for tracking field crew performance on a per-job basis: who worked which job, how they scored against a 10-point evaluation checklist, and how a crew is trending week to week.

> **This app is a work in progress.** Some workflows are basic on purpose, some rough edges are documented below under [Known Limitations](#known-limitations), and behavior may change as it's developed further. If something described here doesn't match what you see on screen, the app has likely moved on since this manual was written — treat this as a guide to current intent, not a frozen spec.

---

## 1. Starting the App

Double-click `launch.bat` in the project folder, or run it from a terminal:

```
launch.bat
```

This activates the project's virtual environment and starts the app (`python -m app.main`). If it exits with an error, the window will stay open and show the error code so you can read it before it closes.

---

## 2. Getting Around

The app has four tabs across the top: **Crew**, **Jobs**, **Evaluate**, **Reports**. Click a tab or use the arrow keys while the tab bar is focused to switch between them.

**Keyboard shortcuts** (shown in the footer at the bottom of the screen):

| Key | Action |
|---|---|
| `Ctrl+R` | Refresh the Crew and Jobs tables and reload the crew/revisit-reason dropdowns |
| `Q` | Quit the app |

Tables (Crew, Jobs, Evaluate history, Reports) are navigated with the mouse or arrow keys; click a row or move the cursor onto it to select it before using an action button like "Edit Selected" or "Delete Selected".

---

## 3. Crew Tab

Tracks the people being evaluated.

- **+ Add Crew** — opens a form for First Name, Last Name, and an optional Employee ID. First and last name are required.
- **Edit Selected** — select a row first, then click this to change their name or Employee ID.
- **Deactivate Selected** — marks a crew member inactive rather than deleting them. Inactive crew still appear in this table (so history isn't lost) but **won't show up in the Evaluate tab's Crew Member dropdown** — so past evaluations stay intact, but you can't file new ones against a deactivated person.

There's currently no "Delete" or "Reactivate" option for crew — deactivation is one-directional through the UI.

---

## 4. Jobs Tab

Tracks individual jobs (one row per job number).

- **+ Add Job** — enter a **Job Number**, a **Work Date**, and optionally a Client Name and Job Description.
  - **🔍 Lookup** — if your job number matches an entry in the firm's project list (`app/data/ClientJobDesc.txt`), this auto-fills the Client Name and Description for you. If it's not found, the Client Name field will show `Not found: <number>` instead of an error dialog.
- **Edit Selected** — same form, pre-filled, for changing an existing job's details.
- **Toggle Profitable** — cycles a job's profitability flag between Yes / No (shown in the Profitable column). Cost/revenue figures aren't tracked here — this is just a manual yes/no flag for reporting.
- **Delete Selected** — permanently removes a job. Deleting a job does **not** currently warn you if evaluations are still linked to it — see [Known Limitations](#known-limitations).

**Job Number is the key everything else keys off of.** The Evaluate tab looks up jobs by an **exact, case-sensitive match** on this field — a typo here means evaluations against that job will silently fail to find it (the app will now tell you if that happens; see §5.6).

---

## 5. Evaluate Tab

This is where you score a crew's work against the 10-point checklist from the job README, plus a closing-error measurement.

### 5.1 Filling out the form

| Field | Notes |
|---|---|
| Job Number | Must exactly match a job already added in the Jobs tab. |
| Crew Member | Dropdown of active crew (deactivated crew won't appear here). |
| Eval Date | Defaults to today; format `YYYY-MM-DD`. If left invalid, it silently falls back to today's date on submit. |
| Revisit Reason | Leave as "None – first visit" unless this evaluation is for a repeat visit; the dropdown is populated from whatever revisit reasons exist in the database. |
| Mode | Read-only status showing whether you're creating a new evaluation or editing an existing one (see §5.4). |

### 5.2 The 10 criteria

Each of the 10 checklist items has two switches:

- **Pass/Fail switch** — on (green) = passed, off = failed.
- **N/A switch** — turn this on if the criterion doesn't apply to this job. Turning N/A on automatically turns the pass/fail switch off (and vice versa) since a criterion can't be both scored and marked not-applicable.

N/A items are excluded from the score calculation entirely (see §7 for how scoring works).

### 5.3 Closing Error tracking

Right after criterion #7 ("Closing/check-in error noted on sketch?") there's a **Highest Closing Error (ft)** field. This is separate from the pass/fail switch above it:

- Criterion #7's switch is about *documentation* — did the crew write the closing error on the sketch?
- The **Highest Closing Error** field is the *actual number*, in feet — if the job has more than one traverse or checkpoint closure, enter the **worst (highest)** one here.

This field is optional and numeric-only. The maximum allowed closing error is currently hardcoded at **0.05 ft**. Anywhere this value is shown (the evaluation history table below, and the weekly Reports tab), a value over 0.05 ft is flagged in **bold red with an "OVER" label** so it's easy to spot at a glance.

### 5.4 Loading, editing, and deleting past evaluations

- **Load Evaluations** — type a Job Number and click this to list every evaluation on file for that job in the table at the bottom (it also auto-scrolls that table into view). It does nothing if the Job Number field is empty.
- Select a row in that table, then:
  - **Edit Selected** — loads that evaluation's data back into the form above (including the closing error value) and switches the "Mode" label and the button ("Submit Evaluation" becomes "Update Evaluation") into edit mode.
  - **Delete Selected** — permanently deletes that evaluation. No confirmation prompt.
- **Clear** — resets the whole form back to a blank "new evaluation" state at any time, including out of edit mode.

### 5.5 Submitting

**Submit Evaluation** (or **Update Evaluation**, in edit mode) saves the form. On success, the form clears and the evaluation table reloads automatically.

### 5.6 If nothing seems to happen

A status message appears above the button row explaining exactly why a submit didn't go through:

- *"Enter a Job Number before submitting."*
- *"Select a Crew Member before submitting."*
- *"Job '&lt;number&gt;' not found - add it in the Jobs tab first."* — this is the most common one; it means the Job Number field doesn't exactly match anything in the Jobs tab (usually a typo).
- *"'&lt;text&gt;' isn't a valid closing error value - use a number."*

If you see none of these and the form still doesn't seem to respond, try clicking once and waiting briefly before clicking again — a very fast double-click can occasionally be swallowed by the button's own click animation.

---

## 6. Reports Tab

Shows a per-crew-member weekly rollup.

- Type a **week starting** date (`YYYY-MM-DD`) and click **Load**. The report covers that exact date through 6 days later — it does **not** snap to the nearest Monday, even though the field defaults to one.
- Each row is one crew member, showing:
  - **Jobs** — number of evaluations that week.
  - **Avg Score** — average of each evaluation's percentage score (see §7).
  - One percentage column per criterion — the pass rate among that crew member's evaluations that week, excluding anything marked N/A. Shows "N/A" if every evaluation that week marked that criterion N/A.
  - **Avg Closure (ft)** — average of the Highest Closing Error values recorded that week (ignoring blanks). Flagged red/"OVER" the same way as in the Evaluate tab if it exceeds 0.05 ft.
- Crew members with **zero** evaluations that week don't appear in the report at all — this isn't a full crew roster, it's a summary of who was actually evaluated.
- An invalid date in the week field is silently ignored on Load — the table just won't refresh.

---

## 7. How Scoring Works

An evaluation's score is: *(number of criteria marked pass) ÷ (number of criteria not marked N/A) × 100*. Criteria marked N/A don't count toward the denominator at all. A job with all 10 criteria marked N/A would score 0% (there's nothing to average), though in practice that shouldn't happen.

---

## Known Limitations

Things that are either intentionally simple for now, or not yet built:

- **Single closing-error value per evaluation.** If a job has several traverse/checkpoint closures, only the worst one is recorded — there's no way to log each one individually.
- **No delete confirmation** anywhere in the app (Jobs, Evaluations) — clicking Delete removes the row immediately.
- **Deleting a job doesn't check for linked evaluations.** Deleting a job that has evaluations attached won't warn you first.
- **No crew reactivation** through the UI once deactivated.
- **The 0.05 ft closing-error limit is hardcoded** (`MAX_CLOSING_ERROR` in `app/dashboard.py`) — there's no settings screen to change it.
- **No memos/exports.** The original project notes mention "friendly memos for performance trends" and profit/loss job reports — these aren't built yet; the Reports tab only shows the on-screen weekly table.
- **No duplicate-job-number protection** beyond the database's uniqueness constraint — you'll get a database error rather than a friendly message if you try to add a job number that already exists.
- **Small terminal windows can clip the UI.** Some toolbars have several buttons in a row; a narrow enough terminal can push the last one or two off-screen. If a button seems to have disappeared, try widening the window first.

If you hit a workflow that isn't covered here, or a behavior that seems wrong, that's likely either a gap that hasn't been built yet or a bug worth reporting — check with whoever maintains the app.
