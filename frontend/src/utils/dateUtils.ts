import {
  addDays,
  format,
  isMonday,
  nextMonday,
  previousMonday,
  startOfWeek,
} from 'date-fns'

/** Format a Date to YYYY-MM-DD */
export function toDateStr(d: Date): string {
  return format(d, 'yyyy-MM-dd')
}

/** Format a Date to a human-readable time, e.g. "9:00 AM" */
export function toTimeStr(d: Date): string {
  return format(d, 'h:mm a')
}

/** Format an ISO string to "9:00 AM" */
export function isoToTimeStr(iso: string): string {
  return toTimeStr(new Date(iso))
}

/** Format an ISO string to "Mon, Mar 14" */
export function isoToDayLabel(iso: string): string {
  return format(new Date(iso), 'EEE, MMM d')
}

/** Return the Sunday of the week containing `d` */
export function getMondayOf(d: Date): Date {
  return startOfWeek(d, { weekStartsOn: 0 })
}

/** Return 7 dates starting from `weekStart` */
export function getWeekDates(weekStart: Date): Date[] {
  return Array.from({ length: 7 }, (_, i) => addDays(weekStart, i))
}

/** Minutes from midnight for a datetime (used for positioning in grid) */
export function minutesFromMidnight(iso: string): number {
  const d = new Date(iso)
  return d.getHours() * 60 + d.getMinutes()
}

/** Duration in minutes between two ISO strings */
export function durationMinutes(start: string, end: string): number {
  return Math.round((new Date(end).getTime() - new Date(start).getTime()) / 60000)
}

/** Today as YYYY-MM-DD */
export function today(): string {
  return toDateStr(new Date())
}

/** Current ISO week start (Monday) as YYYY-MM-DD */
export function currentWeekStart(): string {
  return toDateStr(getMondayOf(new Date()))
}
