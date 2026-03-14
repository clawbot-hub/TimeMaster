// ---- Slot / Schedule -------------------------------------------------------

export interface SlotWithMeta {
  slot_id: number
  slot_type: 'task' | 'event' | 'project_block'
  ref_id: number
  title: string
  color_hex: string
  start_time: string
  end_time: string
  is_user_set: 0 | 1
  is_locked: 0 | 1
  out_of_category: 0 | 1
  status: 'scheduled' | 'completed' | 'incomplete' | 'skipped'
}

export interface DaySchedule {
  date: string
  slots: SlotWithMeta[]
}

export interface WeekSchedule {
  week_start: string
  days: DaySchedule[]
}

export interface LockResponse {
  slot_id: number
  is_locked: 0 | 1
}

export interface RescheduleResult {
  rescheduled_count: number
  conflicts_resolved: number
  unplaceable: { type: string; ref_id: number }[]
}

// ---- Task ------------------------------------------------------------------

export type ItemType = 'task' | 'event'
export type TimeCategory = 'work' | 'personal'

export interface SlotDetail {
  id: number
  slot_type: string
  start_time: string
  end_time: string
  is_user_set: 0 | 1
  is_locked: 0 | 1
  out_of_category: 0 | 1
  status: string
}

export interface Task {
  id: number
  item_type: ItemType
  title: string
  description: string | null
  duration_minutes: number
  time_category: TimeCategory
  color_hex: string
  reminder_minutes: number
  created_at: string
  updated_at: string
  slot: SlotDetail | null
}

export interface TaskCreate {
  item_type: ItemType
  title: string
  description?: string
  duration_minutes: number
  time_category: TimeCategory
  preferred_start?: string
  color_hex?: string
  reminder_minutes?: number
}

export interface TaskUpdate {
  title?: string
  description?: string
  duration_minutes?: number
  time_category?: TimeCategory
  color_hex?: string
  reminder_minutes?: number
}

// ---- Project ---------------------------------------------------------------

export type ProjectStatus = 'active' | 'paused' | 'completed' | 'archived' | 'at_risk'

export interface ProjectBlock {
  id: number
  start_time: string
  end_time: string
  is_user_set: 0 | 1
  is_locked: 0 | 1
  status: string
}

export interface Project {
  id: number
  title: string
  description: string | null
  total_hours: number
  deadline: string
  daily_budget_minutes: number
  time_category: TimeCategory
  color_hex: string
  status: ProjectStatus
  logged_minutes: number
  reminder_minutes: number
  scheduled_blocks: ProjectBlock[]
}

export interface ProjectCreate {
  title: string
  description?: string
  total_hours: number
  deadline: string
  daily_budget_minutes: number
  time_category: TimeCategory
  color_hex?: string
  reminder_minutes?: number
}

export interface ProjectUpdate {
  title?: string
  description?: string
  total_hours?: number
  deadline?: string
  daily_budget_minutes?: number
  time_category?: TimeCategory
  color_hex?: string
  reminder_minutes?: number
}

export interface ProjectDashboard {
  id: number
  title: string
  status: ProjectStatus
  progress_pct: number
  logged_minutes: number
  total_minutes: number
  remaining_minutes: number
  days_remaining: number
  projected_completion: string | null
  on_track: boolean
  blocks_scheduled: number
  blocks_completed: number
}

// ---- Completion ------------------------------------------------------------

export type CompletionStatus = 'completed' | 'incomplete' | 'partial'

export interface CompletionCreate {
  slot_id: number
  status: CompletionStatus
  progress_pct?: number
  remaining_minutes?: number
  notes?: string
}

export interface CompletionResponse {
  id: number
  slot_id: number
  recorded_at: string
  status: CompletionStatus
  progress_pct: number | null
  remaining_minutes: number | null
  notes: string | null
  rollover_slot_id: number | null
}

export interface PendingSlot {
  slot_id: number
  slot_type: string
  ref_id: number
  start_time: string
  end_time: string
  title: string | null
}

// ---- Availability ----------------------------------------------------------

export interface AvailabilityBlock {
  id: number
  window_type: TimeCategory
  day_of_week: number | null
  specific_date: string | null
  start_time_local: string
  end_time_local: string
  is_active: 0 | 1
}

export interface AvailabilityCreate {
  window_type: TimeCategory
  day_of_week?: number
  specific_date?: string
  start_time_local: string
  end_time_local: string
}

// ---- Notifications ---------------------------------------------------------

export interface SubscribeRequest {
  endpoint: string
  p256dh: string
  auth: string
  user_agent?: string
}

export interface SubscribeResponse {
  id: number
  endpoint: string
  is_active: 0 | 1
}
