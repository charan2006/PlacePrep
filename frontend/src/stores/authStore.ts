import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { AuthResponse, Profile, ProfileUpdate, User } from '../types'
import { api, UNAUTHORIZED_EVENT } from '../services/api'

interface AuthState {
  user: User | null
  profile: Profile | null
  isLoading: boolean
  isAuthenticated: boolean

  initialize: () => Promise<void>
  login: (email: string, password: string) => Promise<Profile | null>
  register: (email: string, password: string, fullName?: string) => Promise<Profile | null>
  logout: () => Promise<void>
  clearSession: () => void
  updateProfile: (updates: ProfileUpdate) => Promise<Profile>
  setProfile: (profile: Profile | null) => void
}

let initializePromise: Promise<void> | null = null
let unauthorizedListenerAttached = false

function applyAuthResponse(set: (partial: Partial<AuthState>) => void, data: AuthResponse) {
  api.setSession(data.session)
  const profile = data.profile
    ? { ...data.profile, email: data.profile.email || data.user.email || null }
    : null
  set({ user: data.user, profile, isAuthenticated: true, isLoading: false })
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      profile: null,
      isLoading: true,
      isAuthenticated: false,

      initialize: async () => {
        if (initializePromise) return initializePromise

        initializePromise = (async () => {
          try {
            if (!api.hasToken()) {
              set({ user: null, profile: null, isAuthenticated: false, isLoading: false })
              return
            }
            const profile = await api.getProfile()
            set({ profile, isAuthenticated: true })
          } catch (error) {
            const status = (error as { response?: { status?: number } })?.response?.status
            if (status === 401 || status === 403) {
              // Genuinely signed out.
              api.clearSession()
              set({ user: null, profile: null, isAuthenticated: false })
            } else if (api.hasToken()) {
              // Cold backend / network blip: keep the session instead of
              // logging the user out over a timeout. The next request will
              // refresh or surface a real 401.
              set({ isAuthenticated: true })
            } else {
              set({ user: null, profile: null, isAuthenticated: false })
            }
          } finally {
            set({ isLoading: false })
            if (!unauthorizedListenerAttached) {
              unauthorizedListenerAttached = true
              window.addEventListener(UNAUTHORIZED_EVENT, () => {
                api.clearSession()
                useAuthStore.setState({
                  user: null,
                  profile: null,
                  isAuthenticated: false,
                  isLoading: false,
                })
              })
            }
          }
        })()

        return initializePromise
      },

      login: async (email, password) => {
        const data = await api.login(email, password)
        if (!data?.user || !data?.session) throw new Error('Login failed')
        applyAuthResponse(set, data)
        return data.profile
      },

      register: async (email, password, fullName) => {
        const data = await api.register(email, password, fullName)
        if (!data?.user) throw new Error('Registration failed')
        if (!data?.session) {
          throw new Error('Account created. Check your email to confirm it, then sign in.')
        }
        applyAuthResponse(set, data)
        return data.profile
      },

      logout: async () => {
        try {
          await api.logout()
        } catch {
          // The local session is cleared regardless of network state.
        }
        api.clearSession()
        set({ user: null, profile: null, isAuthenticated: false, isLoading: false })
      },

      clearSession: () => {
        api.clearSession()
        set({ user: null, profile: null, isAuthenticated: false, isLoading: false })
      },

      updateProfile: async (updates) => {
        const profile = await api.updateProfile(updates)
        set({ profile: { ...profile, email: profile.email || undefined } })
        return profile
      },

      setProfile: (profile) => set({ profile }),
    }),
    {
      name: 'placeprep-auth',
      partialize: (state) => ({
        user: state.user,
        profile: state.profile,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)
