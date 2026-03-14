import { http, HttpResponse } from 'msw'

const BASE = '/api/v1'

// ---- Fixtures --------------------------------------------------------------

export const mockDaySchedule = {
  date: '2026-03-14',
  slots: [
    {
      slot_id: 1,
      slot_type: 'task',
      ref_id: 1,
      title: 'Review PRs',
      color_hex: '#4A90E2',
      start_time: '2026-03-14T10:00:00',
      end_time: '2026-03-14T10:30:00',
      is_user_set: 1,
      is_locked: 0,
      out_of_category: 0,
      status: 'scheduled',
    },
  ],
}

export const mockWeekSchedule = {
  week_start: '2026-03-09',
  days: Array.from({ length: 7 }, (_, i) => ({
    date: `2026-03-${String(9 + i).padStart(2, '0')}`,
    slots: i === 5 ? [mockDaySchedule.slots[0]] : [],
  })),
}

export const mockProject = {
  id: 1,
  title: 'Interview Prep',
  description: null,
  total_hours: 10,
  deadline: '2026-04-01',
  daily_budget_minutes: 120,
  time_category: 'work',
  color_hex: '#7B68EE',
  status: 'active',
  logged_minutes: 0,
  reminder_minutes: 15,
  scheduled_blocks: [
    { id: 10, start_time: '2026-03-15T09:00:00', end_time: '2026-03-15T11:00:00', is_user_set: 0, is_locked: 0, status: 'scheduled' },
  ],
}

export const mockDashboard = {
  id: 1,
  title: 'Interview Prep',
  status: 'active',
  progress_pct: 35.0,
  logged_minutes: 126,
  total_minutes: 360,
  remaining_minutes: 234,
  days_remaining: 18,
  projected_completion: '2026-04-01',
  on_track: true,
  blocks_scheduled: 6,
  blocks_completed: 2,
}

export const mockPendingSlots = [
  {
    slot_id: 5,
    slot_type: 'task',
    ref_id: 2,
    start_time: '2026-03-13T10:00:00',
    end_time: '2026-03-13T10:30:00',
    title: 'Old Task',
  },
]

// ---- Handlers --------------------------------------------------------------

export const handlers = [
  http.get(`${BASE}/schedule/day`, () => HttpResponse.json(mockDaySchedule)),
  http.get(`${BASE}/schedule/week`, () => HttpResponse.json(mockWeekSchedule)),
  http.post(`${BASE}/schedule/slots/:id/lock`, ({ params }) =>
    HttpResponse.json({ slot_id: Number(params.id), is_locked: 1 })
  ),
  http.delete(`${BASE}/schedule/slots/:id/lock`, ({ params }) =>
    HttpResponse.json({ slot_id: Number(params.id), is_locked: 0 })
  ),
  http.post(`${BASE}/schedule/slots/:id/skip`, () =>
    HttpResponse.json({ ...mockDaySchedule.slots[0], status: 'skipped' })
  ),
  http.patch(`${BASE}/schedule/slots/:id/move`, () =>
    HttpResponse.json({ ...mockDaySchedule.slots[0], start_time: '2026-03-15T14:00:00' })
  ),
  http.post(`${BASE}/schedule/reschedule`, () =>
    HttpResponse.json({ rescheduled_count: 3, conflicts_resolved: 1, unplaceable: [] })
  ),

  http.get(`${BASE}/tasks`, () => HttpResponse.json([])),
  http.post(`${BASE}/tasks`, async ({ request }) => {
    const body = await request.json() as Record<string, unknown>
    return HttpResponse.json(
      {
        id: 99,
        ...body,
        color_hex: '#4A90E2',
        reminder_minutes: 15,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        slot: {
          id: 99,
          slot_type: body.item_type,
          start_time: '2026-03-15T10:00:00',
          end_time: '2026-03-15T10:30:00',
          is_user_set: 1,
          is_locked: 0,
          out_of_category: 0,
          status: 'scheduled',
        },
      },
      { status: 201 }
    )
  }),

  http.get(`${BASE}/projects`, () => HttpResponse.json([mockProject])),
  http.get(`${BASE}/projects/:id`, () => HttpResponse.json(mockProject)),
  http.post(`${BASE}/projects`, async ({ request }) => {
    const body = await request.json() as Record<string, unknown>
    return HttpResponse.json({ ...mockProject, ...body }, { status: 201 })
  }),
  http.get(`${BASE}/projects/:id/dashboard`, () => HttpResponse.json(mockDashboard)),

  http.get(`${BASE}/completions/pending`, () => HttpResponse.json(mockPendingSlots)),
  http.post(`${BASE}/completions`, () =>
    HttpResponse.json(
      { id: 1, slot_id: 5, recorded_at: new Date().toISOString(), status: 'completed', progress_pct: null, remaining_minutes: null, notes: null, rollover_slot_id: null },
      { status: 201 }
    )
  ),

  http.get(`${BASE}/availability`, () => HttpResponse.json([])),
  http.post(`${BASE}/availability`, async ({ request }) => {
    const body = await request.json() as Record<string, unknown>
    return HttpResponse.json({ id: 1, is_active: 1, ...body }, { status: 201 })
  }),

  http.get(`${BASE}/notifications/vapid-public-key`, () =>
    HttpResponse.json({ public_key: 'BFakePublicKey==' })
  ),
  http.post(`${BASE}/notifications/subscribe`, () =>
    HttpResponse.json({ id: 1, endpoint: 'https://fcm.example.com', is_active: 1 }, { status: 201 })
  ),
]
