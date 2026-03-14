import { create } from 'zustand'
import { scheduleApi } from '../api/schedule'
import type { DaySchedule, RescheduleResult, SlotWithMeta, WeekSchedule } from '../types'

interface ScheduleState {
  daySchedule: DaySchedule | null
  weekSchedule: WeekSchedule | null
  loading: boolean
  error: string | null

  fetchDay: (date?: string) => Promise<void>
  fetchWeek: (weekStart?: string) => Promise<void>
  lockSlot: (slotId: number) => Promise<void>
  unlockSlot: (slotId: number) => Promise<void>
  moveSlot: (slotId: number, newStartTime: string) => Promise<SlotWithMeta>
  skipSlot: (slotId: number) => Promise<void>
  reschedule: (fromDate?: string) => Promise<RescheduleResult>
}

export const useScheduleStore = create<ScheduleState>((set, get) => ({
  daySchedule: null,
  weekSchedule: null,
  loading: false,
  error: null,

  fetchDay: async (date) => {
    set({ loading: true, error: null })
    try {
      const res = await scheduleApi.getDay(date)
      set({ daySchedule: res.data, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  fetchWeek: async (weekStart) => {
    set({ loading: true, error: null })
    try {
      const res = await scheduleApi.getWeek(weekStart)
      set({ weekSchedule: res.data, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  lockSlot: async (slotId) => {
    await scheduleApi.lockSlot(slotId)
    // Refresh current day if loaded
    const { daySchedule } = get()
    if (daySchedule) await get().fetchDay(daySchedule.date)
  },

  unlockSlot: async (slotId) => {
    await scheduleApi.unlockSlot(slotId)
    const { daySchedule } = get()
    if (daySchedule) await get().fetchDay(daySchedule.date)
  },

  moveSlot: async (slotId, newStartTime) => {
    const res = await scheduleApi.moveSlot(slotId, newStartTime)
    // Refresh
    const { daySchedule } = get()
    if (daySchedule) await get().fetchDay(daySchedule.date)
    return res.data
  },

  skipSlot: async (slotId) => {
    await scheduleApi.skipSlot(slotId)
    const { daySchedule } = get()
    if (daySchedule) await get().fetchDay(daySchedule.date)
  },

  reschedule: async (fromDate) => {
    const res = await scheduleApi.reschedule(fromDate)
    // Refresh both views
    const { daySchedule, weekSchedule } = get()
    if (daySchedule) await get().fetchDay(daySchedule.date)
    if (weekSchedule) await get().fetchWeek(weekSchedule.week_start)
    return res.data
  },
}))
