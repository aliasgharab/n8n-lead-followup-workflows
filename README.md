# N8N Lead Management Workflows

## Overview

This repository contains a comprehensive set of N8N workflows designed to automate lead management processes, including follow-up reminders, lead stage updates, email campaigns, and data synchronization between Google Sheets, HubSpot, and Slack.

## Workflow Descriptions

### WK1: Lead Reminder
**Purpose**: Automated lead follow-up reminders via Slack

**Key Features**:
- Runs daily at 9 AM, 12 PM, and 4 PM
- Filters leads that need follow-up based on:
  - Lead Stage: "1. Booking In progress"
  - RT not started
  - Has LinkedIn link
  - Last contact date is 3+ days old
- Sends formatted Slack messages with lead details and LinkedIn buttons
- Tracks button interactions to update lead records

**Nodes Used**: Google Sheets, Filter, Switch, Code (JavaScript), Slack, Webhook

**Output**: Interactive Slack messages with up to ``maxLeads`` requiring follow-up

---

### WK2: Lead Stage Update after Meeting
**Purpose**: Automatically update lead stages based on meeting outcomes

**Key Features**:
- Runs every 10 minutes during business hours (9 AM-11 PM)
- Monitors HubSpot for completed meetings
- Extracts AI-generated meeting summaries
- Uses OpenAI to classify leads into categories:
  - Pitched Platform
  - Didn't Go Well (Cold Lead)
  - Irrelevant
- Updates Google Sheets with new lead stages
- Handles missing contacts with Slack notifications

**Nodes Used**: HubSpot, HTTP Request, Code, OpenAI, Google Sheets, Slack

**Classification Logic for OpenAI LLM**:
- Analyzes meeting purpose, next steps, and action items
- Returns category + contact ID for precise updates

---

### WK3: No Show Drip Campaign
**Purpose**: Automated email campaigns for leads who didn't show up to meetings

**Key Features**:
- Runs at 9 AM, 12 PM, and 4 PM
- Targets leads with:
  - Lead Stage: "3. No Show"
  - RT not started
  - Recent last contact date (after July 1, 2025)
- Sends timed emails (3 days and 10 days after last contact)
- Dual email sourcing strategy:
  - Primary: Email from Google Sheets
  - Fallback: Email lookup via HubSpot
- HTML email templates with personalized content

**Nodes Used**: Google Sheets, Filter, HubSpot, Microsoft Outlook, Switch, Slack

**Email Timing**:
- Day 3: Initial follow-up
- Day 10: Secondary follow-up

---

### WK4: Lead Stage Update to Call Booked
**Purpose**: Real-time lead stage updates when meetings are scheduled

**Key Features**:
- Runs every 5 minutes during business hours
- Monitors HubSpot for new scheduled/rescheduled meetings
- Updates lead stage in Google Sheets for matching contacts
- Handles contact matching failures with Slack notifications

**Nodes Used**: Schedule Trigger, HTTP Request, Code, HubSpot, Google Sheets, Slack

**Trigger Conditions**:
- Meeting type: MEETING
- Outcome: SCHEDULED or RESCHEDULED
- Created within last 5 minutes

---

### WK5: Summary Email after Meeting
**Purpose**: Automated meeting summary emails using AI

**Key Features**:
- Runs every 5 minutes during business hours
- Processes completed meetings from HubSpot
- Extracts structured meeting data (purpose, takeaways, action items)
- Uses OpenAI to generate professional meeting summaries
- Creates draft emails in Microsoft Outlook
- Personalized with contact first names

**Nodes Used**: HubSpot, HTTP Request, Code, OpenAI, Microsoft Outlook

**AI Summary Generation**:
- Creates 2-sentence professional summaries
- Based on meeting purpose, key takeaways, and next steps
- Casual, professional tone

---

### WK6: Populate Missing Emails in Sheet
**Purpose**: Data enrichment by finding missing emails from HubSpot

**Key Features**:
- Runs daily at 12 PM
- Identifies leads with missing emails in Google Sheets
- Batch processes leads with rate limiting (2-second delays)
- Cross-references HubSpot contacts using name matching
- Updates Google Sheets with found emails
- Handles large datasets efficiently

**Nodes Used**: Google Sheets, Filter, Split in Batches, HubSpot, Wait

**Processing**:
- Filters rows with empty email cells
- Uses name-based matching in HubSpot
- Implements rate limiting to avoid API limits

---

## Integration Points

### Data Sources
- **Google Sheets**: Primary lead database
- **HubSpot**: CRM for contact data and meeting information
- **Slack**: Notifications and interactive reminders
- **Microsoft Outlook**: Email campaign management

### Authentication
- Google Service Account for Sheets access
- HubSpot App Token for CRM access
- Slack Webhooks for messaging
- Microsoft Outlook for email drafting


## Setup Requirements

1. **Credentials**:
   - Google Service Account for Sheets access
   - HubSpot App Token
   - Slack Webhook URLs
   - Microsoft Outlook connection
   - OpenAI API key

2. **Configuration**:
   - Google Sheet IDs, sheet names, and property mappings
   - Slack channel IDs
   - HubSpot property mappings
   - Schedule timing adjustments


## Maintenance Notes

- Monitor Slack error channels for workflow issues
- Regularly review AI classification accuracy


This suite of workflows provides end-to-end automation for lead management, from initial contact through follow-up and classification, ensuring consistent engagement and data accuracy across platforms.
