import axios from 'axios'
import { ReadCache } from '../lib/readCache'
import type { AxiosError, AxiosInstance, AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios'
import type {
  AuthResponse,
  AdminUserReport,
  DirectoryUser,
  AuthSession,
  Company,
  CompanyResolveResult,
  ExamAttempt,
  ExamResults,
  ExamWithQuestions,
  MockExam,
  ModuleWithQuestions,
  PracticeSession,
  PrepModule,
  PrepProgram,
  Profile,
  ProfileUpdate,
  ProgressSummary,
  ProgressTopic,
  Question,
  QuestionResponse,
  QuestionSolution,
  Role,
  RoleSuggestion,
  UserProgress,
} from '../types'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const ACCESS_TOKEN_KEY = 'placeprep.access_token'
const REFRESH_TOKEN_KEY = 'placeprep.refresh_token'

export const UNAUTHORIZED_EVENT = 'placeprep:unauthorized'

type RetriableRequest = InternalAxiosRequestConfig & { _retry?: boolean }

function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null
  }
}

function writeStorage(key: string, value: string | null) {
  try {
    if (value) window.localStorage.setItem(key, value)
    else window.localStorage.removeItem(key)
  } catch {
    // Storage can be unavailable in private browsing; tokens stay in memory.
  }
}

class ApiClient {
  private reads = new ReadCache()
  private client: AxiosInstance
  private accessToken: string | null
  private refreshToken: string | null
  private refreshPromise: Promise<string | null> | null = null

  constructor() {
    this.accessToken = readStorage(ACCESS_TOKEN_KEY)
    this.refreshToken = readStorage(REFRESH_TOKEN_KEY)

    this.client = axios.create({
      baseURL: `${API_URL}/api`,
      headers: { 'Content-Type': 'application/json' },
      timeout: 60000,
    })

    this.client.interceptors.request.use((config) => {
      if (this.accessToken) {
        config.headers.Authorization = `Bearer ${this.accessToken}`
      }
      return config
    })

    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const config = error.config as RetriableRequest | undefined
        const url = config?.url || ''
        const isAuthCall =
          url.startsWith('/auth/login') ||
          url.startsWith('/auth/register') ||
          url.startsWith('/auth/refresh') ||
          url.startsWith('/auth/forgot-password') ||
          url.startsWith('/auth/reset-password')

        if (error.response?.status === 401 && config && !config._retry && !isAuthCall) {
          config._retry = true
          const token = await this.refreshAccessToken()
          if (token) {
            config.headers.Authorization = `Bearer ${token}`
            return this.client.request(config)
          }
          this.clearSession()
          window.dispatchEvent(new Event(UNAUTHORIZED_EVENT))
        }
        return Promise.reject(error)
      }
    )
  }

  hasToken(): boolean {
    return Boolean(this.accessToken)
  }

  setSession(session: AuthSession | null) {
    this.reads.clear()
    this.accessToken = session?.access_token || null
    this.refreshToken = session?.refresh_token || null
    writeStorage(ACCESS_TOKEN_KEY, this.accessToken)
    writeStorage(REFRESH_TOKEN_KEY, this.refreshToken)
  }

  setToken(token: string | null) {
    this.reads.clear()
    this.accessToken = token
    writeStorage(ACCESS_TOKEN_KEY, token)
  }

  clearSession() {
    this.setSession(null)
  }

  private async refreshAccessToken(): Promise<string | null> {
    if (!this.refreshToken) return null
    if (this.refreshPromise) return this.refreshPromise

    this.refreshPromise = (async () => {
      try {
        const response = await axios.post<AuthResponse>(
          `${API_URL}/api/auth/refresh`,
          { refresh_token: this.refreshToken },
          { headers: { 'Content-Type': 'application/json' }, timeout: 15000 }
        )
        this.setSession(response.data.session)
        return response.data.session.access_token
      } catch {
        return null
      } finally {
        this.refreshPromise = null
      }
    })()

    return this.refreshPromise
  }

  private async request<T>(config: AxiosRequestConfig): Promise<T> {
    const response = await this.client.request<T>(config)
    if (config.method !== 'GET') this.reads.clear()
    return response.data
  }

  private read<T>(url: string, params?: Record<string, string | number | boolean | undefined>) {
    const config = { method: 'GET', url, params }
    return this.reads.get(this.client.getUri(config), () => this.request<T>(config))
  }

  // Administrator workspace: read fresh data after account and program changes.
  listAdminUsers(page: number, perPage: number) {
    return this.request<DirectoryUser[]>({ method: 'GET', url: '/admin/users', params: { page, per_page: perPage } })
  }

  getAdminUserReport(id: string) {
    return this.request<AdminUserReport>({ method: 'GET', url: `/admin/users/${id}` })
  }

  adminAddUser(data: { full_name: string; email: string; password: string }) {
    return this.request<DirectoryUser>({ method: 'POST', url: '/admin/users', data })
  }

  adminDeleteUser(id: string) {
    return this.request<void>({ method: 'DELETE', url: `/admin/users/${id}` })
  }

  adminCreateProgram(id: string, data: { company_id: string; role_id: string; total_weeks: number }) {
    return this.request<PrepProgram>({ method: 'POST', url: `/admin/users/${id}/programs`, data, timeout: 180000 })
  }

  // Auth
  async register(email: string, password: string, fullName?: string) {
    return this.request<AuthResponse>({
      method: 'POST',
      url: '/auth/register',
      data: { email, password, full_name: fullName },
    })
  }

  async login(email: string, password: string) {
    return this.request<AuthResponse>({
      method: 'POST',
      url: '/auth/login',
      data: { email, password },
    })
  }

  async logout() {
    return this.request<{ message: string }>({ method: 'POST', url: '/auth/logout' })
  }

  async getProfile() {
    return this.request<Profile>({ method: 'GET', url: '/auth/me' })
  }

  async updateProfile(updates: ProfileUpdate) {
    return this.request<Profile>({ method: 'PUT', url: '/auth/me', data: updates })
  }

  async deleteAccount() {
    return this.request<void>({ method: 'DELETE', url: '/auth/me' })
  }

  async changePassword(currentPassword: string, newPassword: string) {
    return this.request<{ message: string }>({
      method: 'POST',
      url: '/auth/change-password',
      data: { current_password: currentPassword, new_password: newPassword },
    })
  }

  async forgotPassword(email: string, redirectTo?: string) {
    return this.request<{ message: string }>({
      method: 'POST',
      url: '/auth/forgot-password',
      data: { email, redirect_to: redirectTo },
    })
  }

  async resetPassword(accessToken: string, newPassword: string) {
    return this.request<{ message: string }>({
      method: 'POST',
      url: '/auth/reset-password',
      data: { access_token: accessToken, new_password: newPassword },
    })
  }

  // Companies
  async getCompanies(params?: { active_only?: boolean; limit?: number; offset?: number }) {
    return this.request<Company[]>({ method: 'GET', url: '/companies', params })
  }

  async getCompany(id: string) {
    return this.read<Company>(`/companies/${id}`)
  }

  async getCompanyBySlug(slug: string) {
    return this.request<Company>({ method: 'GET', url: `/companies/slug/${slug}` })
  }

  async getCompanyRoles(companyId: string) {
    return this.read<Role[]>(`/companies/${companyId}/roles`)
  }

  async searchCompanyRoles(companyId: string, q: string) {
    return this.request<RoleSuggestion[]>({
      method: 'GET',
      url: `/companies/${companyId}/roles/search`,
      params: { q },
    })
  }

  async searchCompanies(q: string) {
    return this.request<Company[]>({ method: 'GET', url: '/companies/search', params: { q } })
  }

  async resolveCompany(name: string) {
    return this.request<CompanyResolveResult>({
      method: 'POST',
      url: '/companies/resolve',
      data: { name },
    })
  }

  async suggestRoles(payload: { company_id?: string; company_name?: string; query?: string }) {
    return this.request<RoleSuggestion[]>({
      method: 'POST',
      url: '/companies/role-suggestions',
      data: payload,
    })
  }

  async resolveRole(payload: {
    company_id: string
    title: string
    level?: string
    focus_areas?: string[]
  }) {
    return this.request<Role>({
      method: 'POST',
      url: '/companies/roles/resolve',
      data: payload,
    })
  }

  // Questions
  async getQuestions(params?: {
    company_id?: string
    role_id?: string
    topic?: string
    difficulty?: string
    type?: string
    verified_only?: boolean
    limit?: number
    offset?: number
  }) {
    return this.read<Question[]>('/questions', params)
  }

  async getTopics(companyId?: string) {
    return this.read<string[]>('/questions/topics', { company_id: companyId })
  }

  async getQuestion(id: string) {
    return this.request<Question>({ method: 'GET', url: `/questions/${id}` })
  }

  async getSolution(id: string) {
    return this.request<QuestionSolution>({ method: 'GET', url: `/questions/${id}/solution` })
  }

  async submitSolution(id: string, code: string, language = 'python') {
    return this.request<QuestionResponse>({
      method: 'POST',
      url: `/questions/${id}/submit`,
      data: { code, language },
    })
  }

  // Prep Programs
  async generatePrepProgram(data: {
    company_id?: string
    role_id?: string
    company_name?: string
    role_title?: string
    total_weeks?: number
    focus_areas?: Record<string, unknown>
  } = {}) {
    return this.request<PrepProgram>({ method: 'POST', url: '/prep/generate', data, timeout: 180000 })
  }

  async listPrograms() {
    return this.read<PrepProgram[]>('/prep/programs')
  }

  async deleteProgram(programId: string) {
    return this.request<void>({ method: 'DELETE', url: `/prep/program/${programId}` })
  }

  async getCurrentProgram(programId?: string | null) {
    return this.request<PrepProgram | null>({
      method: 'GET',
      url: '/prep/program',
      params: programId ? { program_id: programId } : undefined,
    })
  }

  async getProgram(programId: string) {
    return this.request<PrepProgram>({ method: 'GET', url: `/prep/program/${programId}` })
  }

  async getProgramModules(programId: string) {
    return this.read<PrepModule[]>(`/prep/program/${programId}/modules`)
  }

  async getModuleWithQuestions(moduleId: string) {
    return this.read<ModuleWithQuestions>(`/prep/modules/${moduleId}`)
  }

  async completeModule(moduleId: string) {
    return this.request<PrepModule>({
      method: 'PUT',
      url: `/prep/modules/${moduleId}/complete`,
    })
  }

  // Practice
  async createPracticeSession(data: {
    question_id: string
    module_id?: string
    language?: string
  }) {
    return this.request<PracticeSession>({ method: 'POST', url: '/practice', data })
  }

  async getPracticeSessions(params?: {
    question_id?: string
    module_id?: string
    limit?: number
  }) {
    return this.request<PracticeSession[]>({
      method: 'GET',
      url: '/practice/sessions',
      params,
    })
  }

  async getPracticeSession(sessionId: string) {
    return this.request<PracticeSession>({
      method: 'GET',
      url: `/practice/sessions/${sessionId}`,
    })
  }

  async updatePracticeSession(
    sessionId: string,
    updates: { language?: string; time_spent_seconds?: number }
  ) {
    return this.request<PracticeSession>({
      method: 'PUT',
      url: `/practice/sessions/${sessionId}`,
      data: updates,
    })
  }

  async submitPracticeSolution(
    sessionId: string,
    code: string,
    language = 'python',
    timeSpentSeconds = 0
  ) {
    return this.request<QuestionResponse>({
      method: 'POST',
      url: `/practice/sessions/${sessionId}/submit`,
      data: { code, language, time_spent_seconds: timeSpentSeconds },
    })
  }

  // Exams
  async generateExam(data: {
    program_id?: string
    time_limit_minutes?: number
    question_count?: number
  } = {}) {
    return this.request<MockExam>({ method: 'POST', url: '/exams/generate', data })
  }

  async getExams() {
    return this.read<MockExam[]>('/exams')
  }

  async getExam(examId: string) {
    return this.request<ExamWithQuestions>({ method: 'GET', url: `/exams/${examId}` })
  }

  async startExam(examId: string) {
    return this.request<MockExam>({ method: 'POST', url: `/exams/${examId}/start` })
  }

  async submitExamAnswer(
    examId: string,
    questionId: string,
    code: string,
    language = 'python',
    timeSpentSeconds = 0
  ) {
    return this.request<ExamAttempt>({
      method: 'POST',
      url: `/exams/${examId}/submit`,
      data: {
        question_id: questionId,
        user_code: code,
        language,
        time_spent_seconds: timeSpentSeconds,
      },
    })
  }

  async completeExam(examId: string) {
    return this.request<ExamResults>({ method: 'POST', url: `/exams/${examId}/complete` })
  }

  async getExamResults(examId: string) {
    return this.request<ExamResults>({ method: 'GET', url: `/exams/${examId}/results` })
  }

  // Progress
  async getProgressSummary() {
    return this.read<ProgressSummary>('/progress')
  }

  async getWeakAreas(limit = 5) {
    return this.request<ProgressTopic[]>({
      method: 'GET',
      url: '/progress/weak-areas',
      params: { limit },
    })
  }

  async getRecommendations(topics: string[], limit = 3) {
    return this.request<string[]>({
      method: 'GET',
      url: '/progress/recommendations',
      params: { topics: topics.join(','), limit },
    })
  }

  async getTopicProgress(topic: string) {
    return this.request<UserProgress>({ method: 'GET', url: `/progress/topic/${topic}` })
  }
}

export const api = new ApiClient()
