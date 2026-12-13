# n8n Lead Follow-Up Workflows

A set of [n8n](https://docs.n8n.io) workflows that automate lead follow-up
between a Google Sheets lead tracker (the system of record), HubSpot (meetings
and contacts), Slack (reminders and error alerts), and Microsoft Outlook
(draft emails for a human to review and send).

| # | Workflow | Schedule (instance timezone) | What it does |
|---|----------|------------------------------|--------------|
| WK1 | [Lead Reminder](workflows/wk1-lead-reminder.json) | 09:00, 12:00, 16:00 daily (`0 9,12,16 * * *`) | Posts stale leads to Slack with LinkedIn buttons; button presses update the sheet via webhook |
| WK2 | [Lead Stage Update after Meeting](workflows/wk2-lead-stage-update-after-meeting.json) | Every 10 min, 09:00–23:59 (`*/10 9-23 * * *`) | Classifies completed HubSpot meetings with OpenAI and writes the new lead stage to the sheet |
| WK3 | [No Show Drip Campaign](workflows/wk3-no-show-drip-campaign.json) | 09:00, 12:00, 16:00 daily (`0 9,12,16 * * *`) | Creates day-3 and day-10 Outlook **drafts** for no-show leads |
| WK4 | [Lead Stage Update to Call Booked](workflows/wk4-lead-stage-update-to-call-booked.json) | Every 5 min, 09:00–23:59 (`*/5 9-23 * * *`) | When a meeting is scheduled/rescheduled in HubSpot, marks the matching lead in the sheet |
| WK5 | [Summary Email after Meeting](workflows/wk5-summary-email-after-meeting.json) | Every 5 min, 09:00–23:59 (`*/5 9-23 * * *`) | Summarises completed meetings with OpenAI and creates an Outlook **draft** |
| WK6 | [Populate Missing Emails in Sheet](workflows/wk6-populate-missing-emails-in-sheet.json) | Daily 12:00 | Looks up missing emails in HubSpot by name and backfills the sheet, with rate limiting |

Each workflow also contains sticky notes explaining its nodes — read those
first when adapting one.

## How they fit together

```mermaid
flowchart LR
    subgraph CRM["HubSpot"]
        ENG["Meeting engagements"]
        CON["Contacts"]
    end
    SHEET[("Google Sheets<br/>lead tracker")]
    WK1["WK1<br/>Lead Reminder"]
    WK2["WK2<br/>Stage after meeting"]
    WK3["WK3<br/>No-show drip"]
    WK4["WK4<br/>Stage to Call Booked"]
    WK5["WK5<br/>Summary email"]
    WK6["WK6<br/>Backfill emails"]
    SLACK["Slack<br/>reminders + errors"]
    OUTLOOK["Outlook<br/>drafts (human sends)"]
    OAI["OpenAI<br/>gpt-4"]

    SHEET --> WK1 --> SLACK
    SLACK -. button press .-> WK1
    ENG --> WK2 --> OAI
    WK2 --> SHEET
    WK2 -. unmatched .-> SLACK
    SHEET --> WK3 --> OUTLOOK
    CON -. email fallback .-> WK3
    ENG --> WK4 --> SHEET
    WK4 -. unmatched .-> SLACK
    ENG --> WK5 --> OAI
    WK5 --> OUTLOOK
    SHEET --> WK6 --> CON
    WK6 --> SHEET
    WK3 -. missing email .-> SLACK
```

## Prerequisites

- A recent **n8n 1.x** instance. The exports use, among others:
  Google Sheets 4.6, HubSpot 2.1, Slack 2.3, Microsoft Outlook 2,
  HTTP Request 4.2, and the LangChain OpenAI nodes
  (`@n8n/n8n-nodes-langchain.lmChatOpenAi` 1.2, `chainLlm` 1.7).
  If a node imports as an unknown version, upgrade n8n.
- Credentials (create these in **your** n8n instance — see
  [Importing](#importing) for why):
  - **Google Sheets** — service-account credential with access to your tracker.
  - **HubSpot** — a private-app access token with read access to contacts and
    engagements (used both by the HubSpot node and as a Bearer token on the
    `Get Recent Engagements` HTTP nodes).
  - **Slack** — an n8n Slack credential; WK1 also needs a Slack app with
    **Interactivity** enabled so button presses can reach the webhook below.
  - **Microsoft Outlook** — OAuth2 credential (WK3/WK5 only *create drafts*).
  - **OpenAI API** key (WK2/WK5).
- A lead-tracker sheet with columns compatible with
  [Configuration reference](#configuration-reference).

## Importing

These files are **sanitized templates**: credential references are
placeholders (`id: null`, named `REPLACE: …`), Slack channel IDs are blank,
and instance-specific metadata (`meta.instanceId`, workflow IDs) has been
removed. n8n workflow JSON never contains secret *values* — only credential
references — but references to someone else's instance are useless to you, so
expect to reconnect everything after importing. Workflows import **inactive**;
keep them inactive until you've finished step 3.

1. **Import each file** — in the n8n UI: *Workflow menu → Import from File*
   (or *Import from URL* with the raw GitHub URL), or from the CLI:

   ```bash
   n8n import:workflow --input=workflows/wk1-lead-reminder.json
   # …or all of them at once from a self-hosted instance:
   n8n import:workflow --separate --input=workflows/
   ```

2. **Reconnect credentials** on every node showing a `REPLACE: …` placeholder
   (Google Sheets, HubSpot, Slack, Outlook, OpenAI, and the Bearer-auth HTTP
   nodes).

3. **Re-select resources** — pick your document and sheet in every Google
   Sheets node, pick your Slack channels, and **map the column(s) each
   Sheets *update* node writes** (column mappings are not stored in these
   exports). Then check the items in
   [Configuration reference](#configuration-reference) for your workflow.

4. **WK1 only:** point your Slack app's Interactivity Request URL at the
   `Listen for button press` webhook's **production** URL
   (path: `slack-button`, POST). Test the button flow before activating —
   the message only renders correctly if the [Block Kit](https://docs.slack.dev/block-kit/)
   payload from the `Create block message for Slack` code node stays intact.

5. **Replace the email copy in WK3 and WK5** (see
   [Known limitations](#known-limitations)) — then test with the workflow
   inactive (manual executions), confirm the sheet/Slack/draft output, and
   only then activate.

## Configuration reference

### Google Sheets lead tracker

| Column | Used by | Notes |
|--------|---------|-------|
| `Name` | WK1, WK3, WK6 | HubSpot lookups in WK3/WK6 search by name |
| `Email` | WK3, WK4, WK6 | WK6 backfills empty cells; WK4 matches HubSpot contacts to rows by email |
| `Lead Stage` | WK1 (`1. Booking In progress`), WK3 (`3. No Show`), WK2/WK4 (write) | WK2/WK4 write the updated stage — map this in the update nodes after importing |
| `RT Started` | WK1, WK3 | Must be empty for a lead to be eligible |
| `Date of Action` | WK1 | Eligible when ≥ 3 days ago (or empty — see the Switch node) |
| `Last Date of Contact` | WK1 (≥ 3 days ago, oldest first), WK3 (exactly 3 or 10 days ago) | WK3 also requires it to be after 2025-07-01 — update that date |
| `Link` | WK1 | LinkedIn URL behind each Slack button |
| `Notes` | WK1 | Shown in the Slack message |
| `row_number` | WK1, WK6 | Row identifier returned by the Sheets node; WK1 round-trips it through the Slack button value |

### HubSpot

- **Engagements** are polled via
  `GET https://api.hubapi.com/engagements/v1/engagements/recent/modified`
  (`count=10` in WK2/WK5, `count=100` in WK4) with Bearer auth.
- WK2/WK5 only process engagements where `type = MEETING`,
  `meetingOutcome = COMPLETED`, `internalMeetingNotes` is non-empty, and the
  meeting ended within the last 10 minutes. They extract
  `meetingPurpose`, `nextSteps`, `actionItems`, and `keyTakeaways` from the
  (Fathom) AI summary.
- WK4 only processes `MEETING` engagements with outcome `SCHEDULED` or
  `RESCHEDULED` created within the last 5 minutes.
- **Contact search** uses `hs_object_id` (WK2/WK4/WK5, via
  `associations.contactIds[0]`) or `hs_full_name_or_email` (WK3/WK6, via the
  sheet's `Name`).

### Slack

- WK1 posts to the channel named **`lead-reminder`** (re-select yours after
  importing); its code node sends at most `maxLeads = 10` leads per message —
  change that constant to adjust the batch size.
- WK2, WK3, and WK4 post errors/unmatched-lead alerts to the channel named
  **`errors`**.

### OpenAI

- WK2 and WK5 use `gpt-4` via the LangChain chat model node. WK5 asks for a
  maximum two-sentence summary; WK2 asks for a category (see the WK2 caveat
  under [Known limitations](#known-limitations)).

### Microsoft Outlook

- WK3 (4 nodes) and WK5 (1 node) create **drafts only** — nothing is sent
  automatically, so a human still reviews and sends each email.

## Per-workflow notes

- **WK1 — Lead Reminder.** Filters leads at stage `1. Booking In progress`
  with `RT Started` empty, a LinkedIn link, and a Date of Action / Last Date
  of Contact at least 3 days old; sorts oldest first; posts Block Kit buttons.
  Pressing a button hits the webhook, which updates that lead's row
  (`Parse Slack Payload` → `Update Lead Record`).
- **WK2 — Lead Stage Update after Meeting.** Polls completed meetings, sends
  the extracted summary to OpenAI, and updates the sheet for
  `Pitched Platform` / cold leads; unmatched contacts alert the `errors`
  channel. **Read the category-label caveat below before enabling.**
- **WK3 — No Show Drip Campaign.** For `3. No Show` leads it drafts a day-3
  and/or day-10 follow-up: from the sheet's email when present, otherwise by
  looking the lead up in HubSpot by name (and alerting Slack if no email
  exists anywhere). The day calculation must hit **exactly** 3 or 10 days.
- **WK4 — Lead Stage Update to Call Booked.** On a newly scheduled/rescheduled
  meeting, finds the HubSpot contact and the matching tracker row (by email)
  and updates its stage; alerts Slack when no row matches.
- **WK5 — Summary Email after Meeting.** For each completed meeting, drafts a
  personalised Outlook email whose body starts with the OpenAI
  two-sentence summary. WK2 and WK5 intentionally both consume the same
  meetings (stage update + summary draft).
- **WK6 — Populate Missing Emails in Sheet.** Daily batch job: rows with an
  empty `Email` are processed one batch at a time with a 2-second wait
  between HubSpot lookups, and any email found by name is written back.

## Known limitations

These are flagged (not silently fixed) so adopters know what to check:

1. **WK2 category labels don't line up.** The OpenAI prompt says "four
   categories" but lists three, and labels the second one **"Didn't Go
   Well"**; the validity IF node checks for **"Cold Lead"**, the Switch node
   checks for text containing **"Not"**, and the sticky note says
   **"Not Interested"**. As exported, a "Didn't Go Well" verdict can fall
   through every branch. Pick one canonical set of labels and align the
   prompt, the IF/Switch conditions, and the values written to the sheet.
2. **WK3/WK5 email subjects and bodies are Lorem ipsum placeholders.** Replace
   them with real copy (per branch: HubSpot-sourced vs sheet-sourced, day 3
   vs day 10 in WK3) before activating — the sticky notes say the same.
3. **WK3 hard-codes 2025-07-01** ("Last Date of Contact after July 1") to
   target recent leads. Move that filter date forward for your own campaign
   windows.
4. **No idempotency or checkpointing.** The polling workflows rely on time
   windows (5/10 minutes) matched against their schedules, so downtime can
   skip meetings and overlapping windows (e.g. WK5 every 5 minutes accepting
   meetings from the last 10) can duplicate drafts. Add your own
   "processed" marker (a sheet column or a datastore) if duplicates matter.
5. **Exports are templates, not turnkey copies.** Sheets documents/columns,
   Slack channels, and all credentials must be re-selected after importing
   (see [Importing](#importing)).

## Security

- Committed workflow JSON contains **no secret values** — only credential
  placeholders (`id: null`). Never commit real keys, tokens, webhook URLs, or
  un-sanitized exports from your instance; `.gitignore` covers `.env` files
  and local backups, and `scripts/validate_workflows.py` (run in CI) rejects
  live credential IDs, channel IDs, instance IDs, and obvious secret patterns.
- WK3/WK5 only create Outlook **drafts**; review before sending, since the
  recipients come from your tracker/CRM data.

## Repository structure

```
.
├── workflows/                  # one sanitized n8n export per workflow (kebab-case)
│   ├── wk1-lead-reminder.json
│   ├── wk2-lead-stage-update-after-meeting.json
│   ├── wk3-no-show-drip-campaign.json
│   ├── wk4-lead-stage-update-to-call-booked.json
│   ├── wk5-summary-email-after-meeting.json
│   └── wk6-populate-missing-emails-in-sheet.json
├── scripts/
│   └── validate_workflows.py   # JSON/structure/secret checks (also run in CI)
├── .github/workflows/
│   └── validate.yml
├── LICENSE                     # MIT
└── README.md
```

## Contributing

1. Add or update **one workflow per file** in `workflows/`, kebab-case,
   keeping the top-level shape (`name`, `nodes`, `connections`, `pinData`,
   `meta`).
2. Sanitize your export first: no `meta.instanceId`, credential `id`s set to
   `null` with a `REPLACE: …` name, and no live channel/sheet IDs.
3. Run the validator locally — it must pass (warnings are OK):

   ```bash
   python3 scripts/validate_workflows.py
   ```

4. Keep the sticky notes in each workflow up to date; they are the primary
   documentation for whoever adapts the workflow next.

## Licence

MIT — see [LICENSE](LICENSE).
