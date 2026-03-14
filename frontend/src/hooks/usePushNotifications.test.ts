import { describe, it, expect, beforeEach, vi } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useNotifStore } from '../store/useNotifStore'
import { usePushNotifications } from './usePushNotifications'

// Mock navigator.serviceWorker
const mockPushManager = {
  subscribe: vi.fn(),
  getSubscription: vi.fn(),
}
const mockRegistration = {
  pushManager: mockPushManager,
}
Object.defineProperty(navigator, 'serviceWorker', {
  value: {
    register: vi.fn().mockResolvedValue(mockRegistration),
    ready: Promise.resolve(mockRegistration),
  },
  writable: true,
})

describe('usePushNotifications', () => {
  beforeEach(() => {
    useNotifStore.setState({ isSubscribed: false, loading: false, error: null })
    vi.clearAllMocks()
  })

  it('registers service worker on mount', () => {
    renderHook(() => usePushNotifications())
    expect(navigator.serviceWorker.register).toHaveBeenCalledWith('/sw.js')
  })

  it('returns isSubscribed=false initially', () => {
    const { result } = renderHook(() => usePushNotifications())
    expect(result.current.isSubscribed).toBe(false)
  })

  it('exposes subscribe and unsubscribe functions', () => {
    const { result } = renderHook(() => usePushNotifications())
    expect(typeof result.current.subscribe).toBe('function')
    expect(typeof result.current.unsubscribe).toBe('function')
  })
})
