import { useCallback, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import {
  ArrowLeft,
  ArrowRight,
  BadgeCheck,
  Briefcase,
  CheckCircle,
  FileText,
  Loader2,
  Sparkles,
  Target,
} from 'lucide-react'
import { api } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import { getErrorMessage } from '../lib/errors'
import { SearchSelect, type SearchSelectOption } from '../components/SearchSelect'
import { setSelectedProgramId } from '../lib/selectedProgram'
import type { CompanyResearch, ExperienceLevel, ProfileUpdate, RoleSuggestion } from '../types'
import ThemeToggle from '../components/ThemeToggle'
import toast from 'react-hot-toast'

interface OnboardingForm {
  target_company: string
  target_role: string
  experience_level: ExperienceLevel
  resume_text: string
  jd_text: string
}

const experienceLevels: Array<{ value: ExperienceLevel; label: string }> = [
  { value: 'fresher', label: 'Fresher (0 years)' },
  { value: '1-3', label: '1-3 years' },
  { value: '3-5', label: '3-5 years' },
  { value: '5+', label: '5+ years' },
]

const steps = [
  { number: 1, title: 'Target', desc: 'Company & Role' },
  { number: 2, title: 'Profile', desc: 'Resume & JD' },
  { number: 3, title: 'Generate', desc: 'Your Plan' },
]

export default function Onboarding() {
  const navigate = useNavigate()
  const profile = useAuthStore((state) => state.profile)
  const updateProfile = useAuthStore((state) => state.updateProfile)
  const [currentStep, setCurrentStep] = useState(1)
  const [isLoading, setIsLoading] = useState(false)
  const [isGenerating, setIsGenerating] = useState(false)

  const [companyId, setCompanyId] = useState<string>(profile?.target_company || '')
  const [companyName, setCompanyName] = useState('')
  const [companyResearch, setCompanyResearch] = useState<CompanyResearch | null>(null)
  const [isResolvingCompany, setIsResolvingCompany] = useState(false)
  const [companyError, setCompanyError] = useState<string | undefined>()

  const [roleId, setRoleId] = useState<string>(profile?.target_role || '')
  const [roleName, setRoleName] = useState('')
  const [isResolvingRole, setIsResolvingRole] = useState(false)
  const [roleError, setRoleError] = useState<string | undefined>()
  const roleSuggestionsRef = useRef<Map<string, RoleSuggestion>>(new Map())

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<OnboardingForm>({
    defaultValues: {
      target_company: profile?.target_company || '',
      target_role: profile?.target_role || '',
      experience_level: profile?.experience_level || 'fresher',
      resume_text: profile?.resume_text || '',
      jd_text: profile?.jd_text || '',
    },
  })

  const fetchCompanySuggestions = useCallback(async (query: string): Promise<SearchSelectOption[]> => {
    const local = await api.searchCompanies(query)
    const options: SearchSelectOption[] = local.map((c) => ({
      id: c.id,
      label: c.name,
      hint: c.website_url || c.description?.slice(0, 60) || undefined,
    }))
    if (query.trim().length >= 2 && options.length < 5) {
      // Offer live web research for companies not in the local catalog
      options.push({
        id: `research:${query.trim()}`,
        label: `Search web for "${query.trim()}"`,
        hint: 'Verify any real-world company',
      })
    }
    return options
  }, [])

  const resolveCompanyByName = useCallback(async (name: string): Promise<SearchSelectOption> => {
    setIsResolvingCompany(true)
    setCompanyError(undefined)
    try {
      const result = await api.resolveCompany(name)
      setCompanyId(result.company.id)
      setCompanyName(result.company.name)
      setCompanyResearch(result.research)
      setValue('target_company', result.company.id, { shouldValidate: true })
      // Role suggestions need a clean slate for the new company
      setRoleId('')
      setRoleName('')
      setValue('target_role', '')
      if (!result.research.is_real) {
        setCompanyError('Could not verify this company in real-world data')
      } else if (result.is_new) {
        toast.success(`Added ${result.company.name} to your targets`)
      }
      return { id: result.company.id, label: result.company.name }
    } catch (error) {
      const message = getErrorMessage(error, 'Failed to verify company')
      setCompanyError(message)
      throw error
    } finally {
      setIsResolvingCompany(false)
    }
  }, [setValue])

  const handleCompanyChange = useCallback(
    async (option: SearchSelectOption | null) => {
      if (!option) {
        setCompanyId('')
        setCompanyName('')
        setCompanyResearch(null)
        setValue('target_company', '')
        return
      }
      if (option.id.startsWith('research:')) {
        const raw = option.id.slice('research:'.length)
        try {
          await resolveCompanyByName(raw)
        } catch {
          // error already surfaced
        }
        return
      }
      setCompanyId(option.id)
      setCompanyName(option.label)
      setValue('target_company', option.id, { shouldValidate: true })
      setRoleId('')
      setRoleName('')
      setValue('target_role', '')
      // Fetch research details in background for the summary step
      void api
        .resolveCompany(option.label)
        .then((result) => setCompanyResearch(result.research))
        .catch(() => setCompanyResearch(null))
    },
    [resolveCompanyByName, setValue]
  )

  const fetchRoleSuggestions = useCallback(
    async (query: string): Promise<SearchSelectOption[]> => {
      // Role search works like company search: free-text + full catalog for the company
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
        const message = getErrorMessage(error, 'Failed to save role')
        setRoleError(message)
        toast.error(message)
      } finally {
        setIsResolvingRole(false)
      }
    },
    [companyId, setValue]
  )

  const onSubmit = async (data: OnboardingForm) => {
    if (currentStep === 1) {
      if (!companyId) {
        setCompanyError('Search and select a company')
        return
      }
      if (!roleId) {
        setRoleError('Search and select a role')
        return
      }
    }
    setIsLoading(true)
    try {
      const payload: ProfileUpdate = {
        ...data,
        target_company: companyId || null,
        target_role: roleId || null,
      }
      await updateProfile(payload)
      toast.success('Profile saved')
      if (currentStep < 3) setCurrentStep(currentStep + 1)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to update profile'))
    } finally {
      setIsLoading(false)
    }
  }

  const generateProgram = async () => {
    setIsGenerating(true)
    try {
      const program = await api.generatePrepProgram({
        company_id: companyId || undefined,
        role_id: roleId || undefined,
        company_name: companyName || undefined,
        role_title: roleName || undefined,
        total_weeks: 8,
      })
      setSelectedProgramId(program.id)
      toast.success('Your personalized prep program is ready!')
      navigate('/program')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to generate program'))
    } finally {
      setIsGenerating(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="nav">
        <div className="max-w-3xl mx-auto px-4 py-4">
          <div className="flex justify-between items-center pb-3"><span className="study-label">Plan builder · Step {currentStep} of 3</span><ThemeToggle /></div>
          <div className="flex items-center justify-between">
            {steps.map((step, index) => (
              <div key={step.number} className="flex flex-col items-center flex-1 relative">
                <div
                  className={`w-10 h-10 rounded-full flex items-center justify-center font-medium transition-all z-10 ${
                    index + 1 < currentStep
                      ? 'bg-primary-600 text-white'
                      : index + 1 === currentStep
                      ? 'bg-primary-600 text-white ring-4 ring-primary-100'
                      : 'bg-gray-100 text-gray-400'
                  }`}
                >
                  {index + 1 < currentStep ? <CheckCircle className="w-5 h-5" /> : step.number}
                </div>
                <div className="text-center mt-1 hidden sm:block">
                  <p
                    className={`text-sm font-medium ${
                      index + 1 <= currentStep ? 'text-gray-900' : 'text-gray-300'
                    }`}
                  >
                    {step.title}
                  </p>
                  <p
                    className={`text-xs ${
                      index + 1 <= currentStep ? 'text-gray-500' : 'text-gray-300'
                    }`}
                  >
                    {step.desc}
                  </p>
                </div>
                {index < steps.length - 1 && (
                  <div
                    className={`absolute top-5 left-1/2 w-full h-0.5 ${
                      index + 1 < currentStep ? 'bg-primary-600' : 'bg-gray-200'
                    }`}
                  />
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="mx-auto my-6 max-w-3xl rounded-card bg-elevated border border-line px-5 py-7 sm:p-10 shadow-soft">
        {currentStep === 1 && (
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900">Where do you want to work?</h1>
              <p className="text-gray-600 mt-2">
                Search any real-world company and role — we verify them live from the internet
              </p>
            </div>

            <div className="card p-6 space-y-6">
              <SearchSelect
                label="Target Company"
                required
                value={companyId}
                valueLabel={companyName}
                placeholder="Search any company (e.g. Stripe, Zerodha, Goldman Sachs)"
                onChange={(option) => void handleCompanyChange(option)}
                fetchSuggestions={fetchCompanySuggestions}
                disabled={isLoading || isResolvingCompany}
                loading={isResolvingCompany}
                error={companyError || errors.target_company?.message}
                icon={Target}
              />

              {companyResearch && companyResearch.is_real && (
                <div className="rounded-lg bg-primary-50 border border-primary-100 p-4 space-y-1">
                  <p className="flex items-center gap-2 text-sm font-medium text-primary-800">
                    <BadgeCheck className="w-4 h-4" />
                    Verified real company · {Math.round(companyResearch.confidence * 100)}% confidence
                  </p>
                  {companyResearch.industry && (
                    <p className="text-sm text-primary-700">
                      Industry: {companyResearch.industry}
                      {companyResearch.hq ? ` · HQ: ${companyResearch.hq}` : ''}
                    </p>
                  )}
                  {companyResearch.known_topics.length > 0 && (
                    <p className="text-xs text-primary-700">
                      Known interview topics: {companyResearch.known_topics.join(', ')}
                    </p>
                  )}
                </div>
              )}

              <SearchSelect
                label="Target Role"
                required
                value={roleId}
                valueLabel={roleName}
                placeholder={
                  companyId
                    ? 'Search all roles at this company...'
                    : 'Search roles (select company to save)...'
                }
                onChange={(option) => void handleRoleChange(option)}
                fetchSuggestions={fetchRoleSuggestions}
                disabled={isLoading || isResolvingRole}
                loading={isResolvingRole}
                error={roleError || errors.target_role?.message}
                icon={Briefcase}
              />

              <div>
                <label htmlFor="experience_level" className="label">
                  Experience Level
                </label>
                <select
                  {...register('experience_level', { required: 'Please select experience level' })}
                  id="experience_level"
                  className="input"
                >
                  {experienceLevels.map((level) => (
                    <option key={level.value} value={level.value}>
                      {level.label}
                    </option>
                  ))}
                </select>
                <p className="mt-1 text-sm text-gray-500">
                  Sets question difficulty for your plan
                </p>
                {errors.experience_level && (
                  <p className="mt-1 text-sm text-red-600">{errors.experience_level.message}</p>
                )}
              </div>
            </div>

            <div className="flex justify-end">
              <button type="submit" className="btn-primary px-8" disabled={isLoading}>
                {isLoading ? (
                  <span className="flex items-center gap-2">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Saving...
                  </span>
                ) : (
                  <>
                    Next
                    <ArrowRight className="w-5 h-5 ml-2" />
                  </>
                )}
              </button>
            </div>
          </form>
        )}

        {currentStep === 2 && (
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900">Tell us about yourself</h1>
              <p className="text-gray-600 mt-2">
                Paste your resume and the job description for a sharper preparation plan
              </p>
            </div>

            <div className="card p-6 space-y-6">
              <div>
                <label className="label flex items-center gap-2">
                  <FileText className="w-5 h-5" />
                  Resume / CV
                </label>
                <textarea
                  {...register('resume_text')}
                  rows={8}
                  className="input font-mono text-sm"
                  placeholder="Paste your resume text here... (skills, experience, projects, education)"
                />
                <p className="mt-1 text-sm text-gray-500">
                  Include: technical skills, work experience, projects, education, certifications
                </p>
              </div>

              <div>
                <label className="label flex items-center gap-2">
                  <Briefcase className="w-5 h-5" />
                  Job Description
                </label>
                <textarea
                  {...register('jd_text')}
                  rows={8}
                  className="input font-mono text-sm"
                  placeholder="Paste the job description here... (requirements, responsibilities, qualifications)"
                />
                <p className="mt-1 text-sm text-gray-500">
                  Include: required skills, preferred qualifications, responsibilities, tech stack
                </p>
              </div>
            </div>

            <div className="flex justify-between">
              <button type="button" onClick={() => setCurrentStep(1)} className="btn-secondary">
                <ArrowLeft className="w-5 h-5 mr-2" />
                Back
              </button>
              <button type="submit" className="btn-primary px-8" disabled={isLoading}>
                {isLoading ? (
                  <span className="flex items-center gap-2">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Saving...
                  </span>
                ) : (
                  <>
                    Next
                    <ArrowRight className="w-5 h-5 ml-2" />
                  </>
                )}
              </button>
            </div>
          </form>
        )}

        {currentStep === 3 && (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-primary-100 mb-6">
                <Sparkles className="w-10 h-10 text-primary-600" />
              </div>
              <h1 className="text-3xl font-bold text-gray-900">Ready to generate your plan</h1>
              <p className="text-gray-600 mt-2">
                We&apos;ll create an 8-week personalized preparation program with real-world
                interview questions matched to your experience level.
              </p>
            </div>

            <div className="card p-6">
              <div className="space-y-4">
                {[
                  {
                    icon: Target,
                    label: 'Target Company',
                    value: companyName || 'Not selected',
                  },
                  {
                    icon: Briefcase,
                    label: 'Target Role',
                    value: roleName || 'Not selected',
                  },
                  {
                    icon: BadgeCheck,
                    label: 'Company Verification',
                    value: companyResearch?.is_real
                      ? `Real · ${companyResearch.industry || 'verified online'}`
                      : 'Pending verification',
                  },
                  {
                    icon: FileText,
                    label: 'Resume Provided',
                    value: watch('resume_text') ? 'Yes' : 'No (optional)',
                  },
                  {
                    icon: Briefcase,
                    label: 'Job Description',
                    value: watch('jd_text') ? 'Yes' : 'No (optional)',
                  },
                ].map((row) => (
                  <div
                    key={row.label}
                    className="flex items-center justify-between p-4 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                        <row.icon className="w-5 h-5 text-primary-600" />
                      </div>
                      <div>
                        <p className="font-medium text-gray-900">{row.label}</p>
                        <p className="text-sm text-gray-500">{row.value}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-between">
              <button onClick={() => setCurrentStep(2)} className="btn-secondary">
                <ArrowLeft className="w-5 h-5 mr-2" />
                Back
              </button>
              <button onClick={generateProgram} className="btn-primary px-8" disabled={isGenerating}>
                {isGenerating ? (
                  <span className="flex items-center gap-2">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Generating Plan...
                  </span>
                ) : (
                  <>
                    <Sparkles className="w-5 h-5 mr-2" />
                    Generate My Plan
                  </>
                )}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
