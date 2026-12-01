import { lazy, Suspense, useEffect } from 'react'
import type { ReactNode } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import { useAuthStore } from './stores/authStore'
import Layout from './components/Layout'
import LoadingScreen from './components/LoadingScreen'
import { navPages } from './lib/navPages'

const Landing = lazy(() => import('./pages/Landing'))
const Login = lazy(() => import('./pages/Login'))
const Register = lazy(() => import('./pages/Register'))
const ForgotPassword = lazy(() => import('./pages/ForgotPassword'))
const ResetPassword = lazy(() => import('./pages/ResetPassword'))
const Onboarding = lazy(() => import('./pages/Onboarding'))
const Dashboard = lazy(navPages['/dashboard'])
const PrepProgram = lazy(navPages['/program'])
const ModuleDetail = lazy(() => import('./pages/ModuleDetail'))
const PracticeList = lazy(navPages['/practice'])
const PracticeEditor = lazy(() => import('./pages/PracticeEditor'))
const Exams = lazy(navPages['/exams'])
const ExamInterface = lazy(() => import('./pages/ExamInterface'))
const ExamResults = lazy(() => import('./pages/ExamResults'))
const ProgressDashboard = lazy(navPages['/progress'])
const Settings = lazy(navPages['/settings'])
const Admin = lazy(navPages['/admin'])
const NotFound = lazy(() => import('./pages/NotFound'))

function ProtectedRoute({ children }: { children: ReactNode }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const isLoading = useAuthStore((state) => state.isLoading)
  // Auth resolves in the background. Never bounce a signed-in user to
  // /login before it settles — but do hold the route briefly.
  if (isLoading) {
    return <LoadingScreen />
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

function PublicRoute({ children }: { children: ReactNode }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const isLoading = useAuthStore((state) => state.isLoading)
  // Render public pages straight away: first paint must not wait on a
  // backend round trip (Render free cold-starts take tens of seconds).
  if (!isLoading && isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }
  return <>{children}</>
}

function App() {
  const isAdmin = useAuthStore(state => state.profile?.is_admin)
  const initialize = useAuthStore((state) => state.initialize)

  useEffect(() => {
    void initialize()
  }, [initialize])

  return (
    <Routes>
          <Route
        path="/"
        element={
          <PublicRoute>
            <Suspense fallback={<LoadingScreen />}>
              <Landing />
            </Suspense>
          </PublicRoute>
        }
      />
      <Route
        path="/landing"
        element={
          <Suspense fallback={<LoadingScreen />}>
            <Landing />
          </Suspense>
        }
      />
      <Route
        path="/login"
        element={
          <PublicRoute>
            <Suspense fallback={<LoadingScreen />}>
              <Login />
            </Suspense>
          </PublicRoute>
        }
      />
      <Route
        path="/register"
        element={
          <PublicRoute>
            <Suspense fallback={<LoadingScreen />}>
              <Register />
            </Suspense>
          </PublicRoute>
        }
      />
      <Route
        path="/forgot-password"
        element={
          <PublicRoute>
            <Suspense fallback={<LoadingScreen />}>
              <ForgotPassword />
            </Suspense>
          </PublicRoute>
        }
      />
      <Route
        path="/reset-password"
        element={
          <Suspense fallback={<LoadingScreen />}>
            <ResetPassword />
          </Suspense>
        }
      />

      <Route
        path="/onboarding"
        element={
          <ProtectedRoute>
            <Suspense fallback={<LoadingScreen />}>
              <Onboarding />
            </Suspense>
          </ProtectedRoute>
        }
      />

      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route
          path="/dashboard"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <Dashboard />
            </Suspense>
          }
        />
        <Route
          path="/program"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <PrepProgram />
            </Suspense>
          }
        />
        <Route
          path="/program/:week"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <ModuleDetail />
            </Suspense>
          }
        />
        <Route
          path="/practice"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <PracticeList />
            </Suspense>
          }
        />
        <Route
          path="/practice/:questionId"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <PracticeEditor />
            </Suspense>
          }
        />
        <Route
          path="/exams"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <Exams />
            </Suspense>
          }
        />
        <Route
          path="/exam/:examId"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <ExamInterface />
            </Suspense>
          }
        />
        <Route
          path="/exam/:examId/results"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <ExamResults />
            </Suspense>
          }
        />
        <Route
          path="/progress"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <ProgressDashboard />
            </Suspense>
          }
        />
        <Route path="/admin" element={isAdmin ? <Suspense fallback={<p role="status">Loading admin workspace…</p>}><Admin /></Suspense> : <Navigate to="/dashboard" replace />} />
        <Route
          path="/settings"
          element={
            <Suspense fallback={<div className="h-32 flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary-500" /></div>}>
              <Settings />
            </Suspense>
          }
        />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}

export default App
