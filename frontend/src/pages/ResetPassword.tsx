import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { ArrowLeft, Loader2, Lock, Target } from 'lucide-react'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import AuthShell from '../components/AuthShell'
import toast from 'react-hot-toast'

interface ResetPasswordForm {
  password: string
  confirmPassword: string
}

function readRecoveryToken(): string | null {
  const hash = window.location.hash.startsWith('#')
    ? window.location.hash.slice(1)
    : window.location.hash
  const hashParams = new URLSearchParams(hash)
  const queryParams = new URLSearchParams(window.location.search)
  return hashParams.get('access_token') || queryParams.get('access_token')
}

export default function ResetPassword() {
  const navigate = useNavigate()
  const [isLoading, setIsLoading] = useState(false)
  const token = useMemo(readRecoveryToken, [])
  const { register, handleSubmit, watch, formState: { errors } } = useForm<ResetPasswordForm>()

  const onSubmit = async (data: ResetPasswordForm) => {
    if (!token) return
    setIsLoading(true)
    try {
      await api.resetPassword(token, data.password)
      window.history.replaceState(null, '', '/reset-password')
      toast.success('Password reset. Sign in with your new password.')
      navigate('/login')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to reset password'))
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthShell title="A fresh start." note="Set a new password, then sign in to return to your study plan.">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-10 h-10 rounded-lg bg-primary-600 flex items-center justify-center">
              <Target className="w-6 h-6 text-white" />
            </div>
            <span className="font-bold text-2xl text-gray-900">PlacePrep</span>
          </Link>
          <h1 className="text-3xl font-bold text-gray-900">Choose a new password</h1>
        </div>

        <div className="card p-6 sm:p-8">
          {!token ? (
            <div className="text-center space-y-5">
              <p className="text-gray-600">
                This reset link is missing its recovery token or has expired.
              </p>
              <Link to="/forgot-password" className="btn-primary w-full py-3">
                Request a new link
              </Link>
            </div>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
              <div>
                <label htmlFor="password" className="label">New Password</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    {...register('password', {
                      required: 'Password is required',
                      minLength: {
                        value: 6,
                        message: 'Password must be at least 6 characters',
                      },
                    })}
                    id="password"
                    type="password"
                    className="input pl-10"
                    placeholder="••••••••"
                    disabled={isLoading}
                  />
                </div>
                {errors.password && (
                  <p className="mt-1 text-sm text-red-600">{errors.password.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="confirmPassword" className="label">Confirm Password</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    {...register('confirmPassword', {
                      required: 'Please confirm your password',
                      validate: (value) => value === watch('password') || 'Passwords do not match',
                    })}
                    id="confirmPassword"
                    type="password"
                    className="input pl-10"
                    placeholder="••••••••"
                    disabled={isLoading}
                  />
                </div>
                {errors.confirmPassword && (
                  <p className="mt-1 text-sm text-red-600">{errors.confirmPassword.message}</p>
                )}
              </div>

              <button type="submit" className="btn-primary w-full py-3" disabled={isLoading}>
                {isLoading ? (
                  <span className="flex items-center justify-center gap-2">
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Saving...
                  </span>
                ) : (
                  'Reset password'
                )}
              </button>
            </form>
          )}

          <div className="mt-6 text-center">
            <Link
              to="/login"
              className="inline-flex items-center gap-2 text-sm text-primary-600 hover:text-primary-700"
            >
              <ArrowLeft className="w-4 h-4" />
              Back to sign in
            </Link>
          </div>
        </div>
      </div>
    </AuthShell>
  )
}
