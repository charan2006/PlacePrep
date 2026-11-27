import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import {
  AlertTriangle,
  Bell,
  Briefcase,
  CheckCircle,
  Loader2,
  Lock,
  Mail,
  Save,
  Shield,
  Target,
  User,
} from 'lucide-react'
import { api } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import { getErrorMessage } from '../lib/errors'
import { SearchSelect, type SearchSelectOption } from '../components/SearchSelect'
import type {
  Company,
  ExperienceLevel,
  ProfileUpdate,
  RoleSuggestion,
} from '../types'
import ThemeToggle from '../components/ThemeToggle'
import toast from 'react-hot-toast'

type SettingsTab = 'profile' | 'preferences' | 'account'

interface SettingsForm {
  full_name: string
  target_company: string
  target_role: string
  experience_level: ExperienceLevel
  resume_text: string
  jd_text: string
}

interface Preferences {
  email_notifications: boolean
  weekly_reminder: boolean
  exam_reminders: boolean
}

const experienceLevels: Array<{ value: ExperienceLevel; label: string }> = [
  { value: 'fresher', label: 'Fresher (0 years)' },
  { value: '1-3', label: '1-3 years' },
  { value: '3-5', label: '3-5 years' },
  { value: '5+', label: '5+ years' },
]

const defaultPreferences: Preferences = {
  email_notifications: true,
  weekly_reminder: true,
  exam_reminders: true,
}

function readPreferences(): Preferences {
  try {
    const raw = localStorage.getItem('placeprep_preferences')
    if (raw) return { ...defaultPreferences, ...(JSON.parse(raw) as Preferences) }
  } catch {
    // Ignore malformed local preferences.
  }
  return defaultPreferences
}

export default function Settings() {
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)
  const profile = useAuthStore((state) => state.profile)
  const updateProfile = useAuthStore((state) => state.updateProfile)
  const clearSession = useAuthStore((state) => state.clearSession)

  const [activeTab, setActiveTab] = useState<SettingsTab>('profile')
  const [companyId, setCompanyId] = useState(profile?.target_company || '')
  const [companyName, setCompanyName] = useState('')
  const [roleId, setRoleId] = useState(profile?.target_role || '')
  const [roleName, setRoleName] = useState('')
  const [isResolvingCompany, setIsResolvingCompany] = useState(false)
  const [isResolvingRole, setIsResolvingRole] = useState(false)
  const [companyError, setCompanyError] = useState<string | undefined>()
  const [roleError, setRoleError] = useState<string | undefined>()
  const roleSuggestionsRef = useRef<Map<string, RoleSuggestion>>(new Map())
  const [isSaving, setIsSaving] = useState(false)
  const [preferences, setPreferences] = useState<Preferences>(readPreferences)

  const [showPasswordForm, setShowPasswordForm] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [isChangingPassword, setIsChangingPassword] = useState(false)

  const [showDeleteModal, setShowDeleteModal] = useState(false)
  const [deleteConfirmText, setDeleteConfirmText] = useState('')
  const [isDeleting, setIsDeleting] = useState(false)

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { errors },
  } = useForm<SettingsForm>({
    defaultValues: {
      full_name: profile?.full_name || '',
      target_company: profile?.target_company || '',
      target_role: profile?.target_role || '',
      experience_level: profile?.experience_level || 'fresher',
      resume_text: profile?.resume_text || '',
      jd_text: profile?.jd_text || '',
    },
  })

  useEffect(() => {
    if (profile) {
      reset({
        full_name: profile.full_name || '',
        target_company: profile.target_company || '',
        target_role: profile.target_role || '',
        experience_level: profile.experience_level || 'fresher',
        resume_text: profile.resume_text || '',
        jd_text: profile.jd_text || '',
      })
      setCompanyId(profile.target_company || '')
      setRoleId(profile.target_role || '')
      // Best-effort name hydration for the search inputs
      const hydrate = async () => {
        try {
          if (profile.target_company) {
            const company = await api.getCompany(profile.target_company)
            setCompanyName(company.name)
            if (profile.target_role) {
              const roles = await api.getCompanyRoles(profile.target_company)
              setRoleName(roles.find((r) => r.id === profile.target_role)?.title || '')
            }
          }
        } catch {
          // Names stay empty; user can re-search.
        }
      }
      void hydrate()
    }
  }, [profile, reset])

  const fetchCompanySuggestions = useCallback(
    async (query: string): Promise<SearchSelectOption[]> => {
      const local: Company[] = await api.searchCompanies(query)
      const options: SearchSelectOption[] = local.map((c) => ({
        id: c.id,
        label: c.name,
        hint: c.website_url || undefined,
      }))
      if (query.trim().length >= 2 && options.length < 5) {
        options.push({
          id: `research:${query.trim()}`,
          label: `Search web for "${query.trim()}"`,
          hint: 'Verify any real-world company',
        })
      }
      return options
    },
    []
  )

  const handleCompanyChange = useCallback(
    async (option: SearchSelectOption | null) => {
      if (!option) {
        setCompanyId('')
        setCompanyName('')
        setValue('target_company', '')
        setRoleId('')
        setRoleName('')
        setValue('target_role', '')
        return
      }
      setIsResolvingCompany(true)
      setCompanyError(undefined)
      try {
        if (option.id.startsWith('research:')) {
          const raw = option.id.slice('research:'.length)
          const result = await api.resolveCompany(raw)
          setCompanyId(result.company.id)
          setCompanyName(result.company.name)
          setValue('target_company', result.company.id, { shouldValidate: true })
        } else {
          setCompanyId(option.id)
          setCompanyName(option.label)
          setValue('target_company', option.id, { shouldValidate: true })
          void api.resolveCompany(option.label).catch(() => undefined)
        }
        setRoleId('')
        setRoleName('')
        setValue('target_role', '')
      } catch (error) {
        setCompanyError(getErrorMessage(error, 'Failed to verify company'))
      } finally {
        setIsResolvingCompany(false)
      }
    },
    [setValue]
  )

  const fetchRoleSuggestions = useCallback(
    async (query: string): Promise<SearchSelectOption[]> => {
      const roles: RoleSuggestion[] = companyId
        ? await api.searchCompanyRoles(companyId, query)
        : await api.suggestRoles({
            company_name: companyName || undefined,
            query,
          })
      roleSuggestionsRef.current.clear()
      return roles.map((role) => {
        const id = `${role.title}::${role.level}`
        roleSuggestionsRef.current.set(id, role)
        const areas = role.focus_areas.slice(0, 5).join(', ')
        return {
          id,
          label: role.title,
          hint: [role.level, areas].filter(Boolean).join(' · ') || role.description || undefined,
        }
      })
    },
    [companyId, companyName]
  )

  const handleRoleChange = useCallback(
    async (option: SearchSelectOption | null) => {
      if (!option) {
        setRoleId('')
        setRoleName('')
        setValue('target_role', '')
        return
      }
      if (!companyId) {
        setRoleError('Select a company first')
        return
      }
      setIsResolvingRole(true)
      setRoleError(undefined)
      try {
        const [title, level] = option.id.split('::')
        const suggestion = roleSuggestionsRef.current.get(option.id)
        const role = await api.resolveRole({
          company_id: companyId,
          title: title || option.label,
          level: level || undefined,
          focus_areas: suggestion?.focus_areas?.length
            ? suggestion.focus_areas
            : undefined,
        })
        setRoleId(role.id)
        setRoleName(role.title)
        setValue('target_role', role.id, { shouldValidate: true })
      } catch (error) {
        setRoleError(getErrorMessage(error, 'Failed to save role'))
      } finally {
        setIsResolvingRole(false)
      }
    },
    [companyId, setValue]
  )

  const onSubmit = async (data: SettingsForm) => {
    setIsSaving(true)
    try {
      const payload: ProfileUpdate = {
        full_name: data.full_name.trim() || null,
        target_company: companyId || null,
        target_role: roleId || null,
        experience_level: data.experience_level || null,
        resume_text: data.resume_text.trim() || null,
        jd_text: data.jd_text.trim() || null,
      }
      await updateProfile(payload)
      toast.success('Profile updated successfully')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to update profile'))
    } finally {
      setIsSaving(false)
    }
  }

  const savePreferences = () => {
    localStorage.setItem('placeprep_preferences', JSON.stringify(preferences))
    toast.success('Preferences saved on this device')
  }

  const togglePreference = (key: keyof Preferences) => {
    setPreferences((previous) => ({ ...previous, [key]: !previous[key] }))
  }

  const changePassword = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!currentPassword) {
      toast.error('Enter your current password')
      return
    }
    if (newPassword.length < 6) {
      toast.error('New password must be at least 6 characters')
      return
    }
    if (newPassword !== confirmPassword) {
      toast.error('Passwords do not match')
      return
    }

    setIsChangingPassword(true)
    try {
      await api.changePassword(currentPassword, newPassword)
      toast.success('Password changed successfully')
      setShowPasswordForm(false)
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to change password'))
    } finally {
      setIsChangingPassword(false)
    }
  }

  const deleteAccount = async () => {
    if (deleteConfirmText !== 'DELETE') {
      toast.error('Type DELETE to confirm')
      return
    }
    setIsDeleting(true)
    try {
      await api.deleteAccount()
      clearSession()
      toast.success('Account deleted')
      navigate('/')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to delete account'))
      setIsDeleting(false)
    }
  }

  const tabs: Array<{ id: SettingsTab; label: string; icon: typeof User }> = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'preferences', label: 'Preferences', icon: Bell },
    { id: 'account', label: 'Account', icon: Shield },
  ]

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-600 mt-1">Manage your profile, preferences, and account</p>
      </div>

      <div className="border-b border-gray-200">
        <nav className="flex gap-8" aria-label="Settings tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-1 py-4 text-sm font-medium border-b-2 transition-colors ${
                activeTab === tab.id
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {activeTab === 'profile' && (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          <div className="card p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-6 flex items-center gap-2">
              <User className="w-5 h-5 text-primary-600" />
              Personal Information
            </h2>
            <div className="space-y-4">
              <div>
                <label htmlFor="full_name" className="label">Full Name</label>
                <input
                  {...register('full_name')}
                  id="full_name"
                  type="text"
                  className="input"
                  placeholder="John Doe"
                />
              </div>
              <div>
                <label htmlFor="email" className="label">Email</label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    id="email"
                    type="email"
                    className="input pl-10 bg-gray-50"
                    value={profile?.email || user?.email || ''}
                    disabled
                  />
                </div>
                <p className="mt-1 text-sm text-gray-500">
                  Email changes are managed through your account provider.
                </p>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-6 flex items-center gap-2">
              <Target className="w-5 h-5 text-primary-600" />
              Target Role
            </h2>
            <div className="space-y-4">
              <SearchSelect
                label="Target Company"
                value={companyId}
                valueLabel={companyName}
                placeholder="Search any company..."
                onChange={(option) => void handleCompanyChange(option)}
                fetchSuggestions={fetchCompanySuggestions}
                loading={isResolvingCompany}
                error={companyError}
                icon={Target}
              />
              <SearchSelect
                label="Target Role"
                value={roleId}
                valueLabel={roleName}
                placeholder={
                  companyId
                    ? 'Search all roles at this company...'
                    : 'Search roles (select company to save)...'
                }
                onChange={(option) => void handleRoleChange(option)}
                fetchSuggestions={fetchRoleSuggestions}
                loading={isResolvingRole}
                error={roleError}
                icon={Briefcase}
              />
              <div>
                <label htmlFor="experience_level" className="label">Experience Level</label>
                <select
                  {...register('experience_level')}
                  id="experience_level"
                  className="input"
                >
                  {experienceLevels.map((level) => (
                    <option key={level.value} value={level.value}>
                      {level.label}
                    </option>
                  ))}
                </select>
                {errors.experience_level && (
                  <p className="mt-1 text-sm text-red-600">
                    {errors.experience_level.message}
                  </p>
                )}
              </div>
            </div>
          </div>

          <div className="card p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-6 flex items-center gap-2">
              <Briefcase className="w-5 h-5 text-primary-600" />
              Resume & Job Description
            </h2>
            <div className="space-y-4">
              <div>
                <label htmlFor="resume_text" className="label">Resume / CV</label>
                <textarea
                  {...register('resume_text')}
                  id="resume_text"
                  rows={6}
                  className="input font-mono text-sm"
                  placeholder="Paste your resume text here..."
                />
              </div>
              <div>
                <label htmlFor="jd_text" className="label">Job Description</label>
                <textarea
                  {...register('jd_text')}
                  id="jd_text"
                  rows={6}
                  className="input font-mono text-sm"
                  placeholder="Paste the job description here..."
                />
              </div>
            </div>
          </div>

          <div className="flex justify-end">
            <button type="submit" className="btn-primary px-6" disabled={isSaving}>
              {isSaving ? (
                <span className="flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Saving...
                </span>
              ) : (
                <>
                  <Save className="w-4 h-4 mr-2" />
                  Save changes
                </>
              )}
            </button>
          </div>
        </form>
      )}

      {activeTab === 'preferences' && (
        <div className="space-y-6">
          <section className="study-header flex items-center justify-between gap-4">
            <div><h2 className="font-semibold text-lg">Appearance</h2><p className="text-sm text-muted">Sunrise · Switch between light and dark on this device.</p></div>
            <ThemeToggle />
          </section>
          <div className="card p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-2 flex items-center gap-2">
              <Bell className="w-5 h-5 text-primary-600" />
              Notifications
            </h2>
            <p className="text-sm text-gray-500 mb-6">
              These preferences are saved in this browser.
            </p>
            <div className="space-y-4">
              {[
                {
                  key: 'email_notifications' as const,
                  title: 'Email notifications',
                  description: 'Receive updates about your preparation program.',
                },
                {
                  key: 'weekly_reminder' as const,
                  title: 'Weekly reminder',
                  description: 'Get a nudge to complete your weekly module.',
                },
                {
                  key: 'exam_reminders' as const,
                  title: 'Exam reminders',
                  description: 'Be reminded about mock exams you have scheduled.',
                },
              ].map((item) => (
                <label
                  key={item.key}
                  className="flex items-start justify-between gap-4 p-4 bg-gray-50 rounded-lg cursor-pointer"
                >
                  <span>
                    <span className="block font-medium text-gray-900">{item.title}</span>
                    <span className="block text-sm text-gray-500">{item.description}</span>
                  </span>
                  <input
                    type="checkbox"
                    checked={preferences[item.key]}
                    onChange={() => togglePreference(item.key)}
                    className="mt-1 w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                  />
                </label>
              ))}
            </div>
          </div>

          <div className="flex justify-end">
            <button onClick={savePreferences} className="btn-primary px-6">
              <Save className="w-4 h-4 mr-2" />
              Save preferences
            </button>
          </div>
        </div>
      )}

      {activeTab === 'account' && (
        <div className="space-y-6">
          <div className="card p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-2 flex items-center gap-2">
              <Lock className="w-5 h-5 text-primary-600" />
              Change Password
            </h2>
            <p className="text-sm text-gray-500 mb-4">
              Use your current password to set a new one.
            </p>

            {!showPasswordForm ? (
              <button
                onClick={() => setShowPasswordForm(true)}
                className="btn-secondary"
              >
                Change password
              </button>
            ) : (
              <form onSubmit={changePassword} className="space-y-4">
                <div>
                  <label htmlFor="current_password" className="label">Current Password</label>
                  <input
                    id="current_password"
                    type="password"
                    value={currentPassword}
                    onChange={(event) => setCurrentPassword(event.target.value)}
                    className="input"
                    autoComplete="current-password"
                    disabled={isChangingPassword}
                  />
                </div>
                <div>
                  <label htmlFor="new_password" className="label">New Password</label>
                  <input
                    id="new_password"
                    type="password"
                    value={newPassword}
                    onChange={(event) => setNewPassword(event.target.value)}
                    className="input"
                    autoComplete="new-password"
                    disabled={isChangingPassword}
                  />
                </div>
                <div>
                  <label htmlFor="confirm_new_password" className="label">
                    Confirm New Password
                  </label>
                  <input
                    id="confirm_new_password"
                    type="password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    className="input"
                    autoComplete="new-password"
                    disabled={isChangingPassword}
                  />
                </div>
                <div className="flex gap-3">
                  <button
                    type="submit"
                    className="btn-primary"
                    disabled={isChangingPassword}
                  >
                    {isChangingPassword ? (
                      <span className="flex items-center gap-2">
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Saving...
                      </span>
                    ) : (
                      'Update password'
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowPasswordForm(false)
                      setCurrentPassword('')
                      setNewPassword('')
                      setConfirmPassword('')
                    }}
                    className="btn-secondary"
                    disabled={isChangingPassword}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </div>

          <div className="card p-6 border-red-200">
            <h2 className="text-lg font-semibold text-red-700 mb-2 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5" />
              Delete Account
            </h2>
            <p className="text-sm text-gray-600 mb-4">
              Permanently delete your account, preparation program, practice history, and
              exam results. This action cannot be undone.
            </p>
            <button onClick={() => setShowDeleteModal(true)} className="btn-danger">
              Delete account
            </button>
          </div>
        </div>
      )}

      {showDeleteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl p-6 max-w-md w-full">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center">
                <AlertTriangle className="w-6 h-6 text-red-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900">Delete account?</h3>
            </div>
            <p className="text-gray-600 mb-4">
              Type <strong>DELETE</strong> to permanently remove your account and all data.
            </p>
            <input
              value={deleteConfirmText}
              onChange={(event) => setDeleteConfirmText(event.target.value)}
              className="input mb-4"
              placeholder="DELETE"
              disabled={isDeleting}
            />
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => {
                  setShowDeleteModal(false)
                  setDeleteConfirmText('')
                }}
                className="btn-secondary flex-1"
                disabled={isDeleting}
              >
                Cancel
              </button>
              <button
                onClick={deleteAccount}
                disabled={isDeleting || deleteConfirmText !== 'DELETE'}
                className="btn-danger flex-1"
              >
                {isDeleting ? (
                  <span className="flex items-center justify-center gap-2">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Deleting...
                  </span>
                ) : (
                  <>
                    <CheckCircle className="w-4 h-4 mr-2" />
                    Delete forever
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
