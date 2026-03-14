import { describe, it, expect } from 'vitest'
import {
  toDateStr,
  toTimeStr,
  isoToTimeStr,
  isoToDayLabel,
  getMondayOf,
  getWeekDates,
  minutesFromMidnight,
  durationMinutes,
  today,
  currentWeekStart,
} from './dateUtils'

describe('dateUtils', () => {
  it('toDateStr formats as YYYY-MM-DD', () => {
    expect(toDateStr(new Date('2026-03-14T12:00:00'))).toBe('2026-03-14')
  })

  it('toTimeStr formats as h:mm a', () => {
    const result = toTimeStr(new Date('2026-03-14T09:00:00'))
    expect(result).toMatch(/9:00 AM/i)
  })

  it('isoToTimeStr converts ISO to time string', () => {
    expect(isoToTimeStr('2026-03-14T14:30:00')).toMatch(/2:30 PM/i)
  })

  it('isoToDayLabel returns readable label', () => {
    const label = isoToDayLabel('2026-03-14T00:00:00')
    expect(label).toMatch(/Sat, Mar 14/i)
  })

  it('getMondayOf returns Monday', () => {
    // 2026-03-14 is a Saturday → Monday should be 2026-03-09
    const mon = getMondayOf(new Date(2026, 2, 14))  // local: March 14, 2026
    expect(mon.getDay()).toBe(1)
    expect(toDateStr(mon)).toBe('2026-03-09')
  })

  it('getWeekDates returns 7 dates', () => {
    const mon = new Date(2026, 2, 9)  // local time: March 9, 2026
    const dates = getWeekDates(mon)
    expect(dates).toHaveLength(7)
    expect(toDateStr(dates[0])).toBe('2026-03-09')
    expect(toDateStr(dates[6])).toBe('2026-03-15')
  })

  it('minutesFromMidnight calculates correctly', () => {
    expect(minutesFromMidnight('2026-03-14T09:30:00')).toBe(9 * 60 + 30)
  })

  it('durationMinutes calculates gap', () => {
    expect(durationMinutes('2026-03-14T09:00:00', '2026-03-14T09:30:00')).toBe(30)
  })

  it('today returns YYYY-MM-DD string', () => {
    expect(today()).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  })

  it('currentWeekStart is a Monday', () => {
    const d = new Date(currentWeekStart() + 'T00:00:00')
    expect(d.getDay()).toBe(1)
  })
})
