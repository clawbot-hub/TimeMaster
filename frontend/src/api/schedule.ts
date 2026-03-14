import client from './client'
import type {
  DaySchedule,
  LockResponse,
  RescheduleResult,
  SlotWithMeta,
  WeekSchedule,
} from '../types'

export const scheduleApi = {
  getDay: (date?: string) =>
    client.get<DaySchedule>('/schedule/day', { params: date ? { date } : {} }),

  getWeek: (weekStart?: string) =>
    client.get<WeekSchedule>('/schedule/week', {
      params: weekStart ? { week_start: weekStart } : {},
    }),

  lockSlot: (slotId: number) =>
    client.post<LockResponse>(`/schedule/slots/${slotId}/lock`),

  unlockSlot: (slotId: number) =>
    client.delete<LockResponse>(`/schedule/slots/${slotId}/lock`),

  moveSlot: (slotId: number, newStartTime: string) =>
    client.patch<SlotWithMeta>(`/schedule/slots/${slotId}/move`, {
      new_start_time: newStartTime,
    }),

  skipSlot: (slotId: number) =>
    client.post<SlotWithMeta>(`/schedule/slots/${slotId}/skip`),

  reschedule: (fromDate?: string) =>
    client.post<RescheduleResult>('/schedule/reschedule', null, {
      params: fromDate ? { from_date: fromDate } : {},
    }),
}
