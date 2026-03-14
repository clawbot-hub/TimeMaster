# TimeMaster Skill

A personal time management assistant that schedules tasks, tracks projects, and manages your calendar. Calls the TimeMaster FastAPI backend running at `http://localhost:8000`.

## Base URL

```
http://localhost:8000/api/v1
```

---

## Actions

### add_task

Add a task or event to the schedule.

**Method:** `POST /tasks`

**Body:**
```json
{
  "item_type": "task",          // "task" or "event"
  "title": "string",            // required
  "duration_minutes": 30,       // required, > 0
  "time_category": "work",      // "work" or "personal"
  "preferred_start": "ISO8601", // optional; e.g. "2026-03-15T10:00:00Z"
  "description": "string",      // optional
  "reminder_minutes": 15        // optional
}
```

**Returns:** task object with `slot` (scheduled time block).

**Example prompts:**
- "Add a 30-minute task to review pull requests"
- "Schedule a 1-hour meeting with Alice at 2pm tomorrow"
- "Add a personal errand to buy groceries this Saturday"

**Multi-step note:** If `preferred_start` causes a 409 conflict, call `view_today` or `view_week` to find a free slot, then retry with an available time.

---

### add_project

Create a multi-session project with automatic block scheduling.

**Method:** `POST /projects`

**Body:**
```json
{
  "title": "string",                // required
  "total_hours": 10.0,              // required, > 0
  "deadline": "YYYY-MM-DD",         // required
  "daily_budget_minutes": 120,      // required, max minutes/day
  "time_category": "work",          // "work" or "personal"
  "description": "string",          // optional
  "reminder_minutes": 15            // optional
}
```

**Returns:** project object with `scheduled_blocks` list.

**Example prompts:**
- "Start an interview prep project, 40 hours total, due April 1st, 2 hours per day"
- "Create a personal fitness goal: 10 hours over 30 days, 30 minutes daily"

---

### view_today

Show all scheduled slots for today (or a specific date).

**Method:** `GET /schedule/day`

**Query params:** `date=YYYY-MM-DD` (optional; defaults to today)

**Returns:**
```json
{
  "date": "2026-03-14",
  "slots": [
    {
      "slot_id": 1,
      "title": "Review PRs",
      "start_time": "2026-03-14T10:00:00",
      "end_time": "2026-03-14T10:30:00",
      "status": "scheduled",
      "is_locked": 0
    }
  ]
}
```

**Example prompts:**
- "What's on my schedule today?"
- "Show me tomorrow's schedule"
- "What do I have on March 20th?"

---

### view_week

Show the full week schedule.

**Method:** `GET /schedule/week`

**Query params:** `week_start=YYYY-MM-DD` (optional; defaults to current Monday)

**Returns:** `{ "week_start": "...", "days": [ { "date": "...", "slots": [...] } ] }`

**Example prompts:**
- "Show my week"
- "What's coming up this week?"
- "Show next week's schedule"

---

### complete_task

Record the completion status of a scheduled slot.

**Method:** `POST /completions`

**Body:**
```json
{
  "slot_id": 1,                   // required; get from view_today
  "status": "completed",          // "completed", "incomplete", or "partial"
  "progress_pct": 50,             // optional; 0–100 (for partial)
  "remaining_minutes": 30,        // required if status="partial"
  "notes": "string"               // optional
}
```

**Returns:** completion record with optional `rollover_slot_id` (new slot for incomplete work).

**Example prompts:**
- "I finished the PR review"
- "I only got halfway through the coding session, about 30 minutes left"
- "Mark the meeting as complete"

**Multi-step note:** First call `view_today` to get the `slot_id`, then call `complete_task`.

---

### project_status

Get progress analytics for a project.

**Method:** `GET /projects/{id}/dashboard`

**Returns:**
```json
{
  "id": 1,
  "title": "Interview Prep",
  "progress_pct": 35.0,
  "logged_minutes": 84,
  "total_minutes": 240,
  "remaining_minutes": 156,
  "days_remaining": 18,
  "on_track": true,
  "blocks_scheduled": 12,
  "blocks_completed": 3
}
```

**Example prompts:**
- "How is my interview prep going?"
- "Show project status for my fitness goal"

**Multi-step note:** First call `GET /projects` to list projects and find the ID.

---

### reschedule

Re-optimize the schedule from today (or a given date) forward.

**Method:** `POST /schedule/reschedule`

**Query params:** `from_date=YYYY-MM-DD` (optional; defaults to today)

**Returns:** `{ "rescheduled_count": 5, "conflicts_resolved": 3, "unplaceable": [] }`

**Example prompts:**
- "Re-optimize my schedule"
- "Reschedule everything from tomorrow"
- "My morning freed up — re-arrange my tasks"

---

### lock_slot

Freeze a slot so the auto-scheduler won't move it.

**Method:** `POST /schedule/slots/{slot_id}/lock`

**Returns:** `{ "slot_id": 1, "is_locked": 1 }`

**Example prompts:**
- "Keep my 9am coding block locked in"
- "Don't move the team standup slot"

**Multi-step note:** First call `view_today` to get the `slot_id`.

---

### move_slot

Manually move a slot to a new time.

**Method:** `PATCH /schedule/slots/{slot_id}/move`

**Body:**
```json
{ "new_start_time": "2026-03-15T14:00:00Z" }
```

**Returns:** updated slot, or 409 if the new time conflicts.

**Example prompts:**
- "Move the PR review to 3pm today"
- "Push the design session to tomorrow at 10am"

**Multi-step note:** First call `view_today` to get `slot_id`. If 409, call `view_today` again to find a free slot.

---

### add_availability

Configure when you are available for work or personal tasks.

**Method:** `POST /availability`

**Body:**
```json
{
  "window_type": "work",        // "work" or "personal"
  "day_of_week": 0,             // 0=Mon … 6=Sun (omit if specific_date used)
  "specific_date": "YYYY-MM-DD",// optional override for a single day
  "start_time_local": "09:00",  // HH:MM
  "end_time_local": "17:00"     // HH:MM
}
```

**Example prompts:**
- "I'm available for work Monday through Friday, 9am to 6pm"
- "Add personal time on Saturday from 8am to noon"
- "I have a day off on March 20th — no work blocks that day"

---

## Common Multi-Step Patterns

### "I finished X"
1. `view_today` → find slot_id for X
2. `complete_task` with `status="completed"`

### "I'm only halfway done with X, 30 minutes left"
1. `view_today` → find slot_id for X
2. `complete_task` with `status="partial"`, `remaining_minutes=30`, `progress_pct=50`

### "Move X to 3pm"
1. `view_today` → find slot_id for X
2. `move_slot` with new time → if 409, try another time

### "How is project Y going?"
1. `GET /projects` → find project id
2. `project_status` with that id

### "What should I work on today?"
1. `view_today` → returns today's schedule

---

## Error Codes

| Code | Meaning |
|------|---------|
| 201 | Created successfully |
| 200 | OK |
| 204 | Deleted (no body) |
| 404 | Resource not found |
| 409 | Conflict (time slot already taken) |
| 422 | Validation error (bad input) |

---

## Running the Backend

```bash
cd TimeMaster/backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Interactive API docs: `http://localhost:8000/docs`
