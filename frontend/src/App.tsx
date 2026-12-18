import { useState } from 'react'
import type { FormEvent } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import type { UserRole } from './api/auth'
import { MentorDashboardPage } from './pages/MentorDashboardPage'
import { ProgramManagementPage } from './pages/ProgramManagementPage'
import { CreateProgramPage } from './pages/CreateProgramPage'
import { ProgramDetailsPage } from './pages/ProgramDetailsPage'
import { LearnerProgressPage } from './pages/LearnerProgressPage'
import { LearnerHomePage } from './pages/learner/LearnerHomePage'
import { JoinProgramPage } from './pages/learner/JoinProgramPage'
import { MyActivitiesPage } from './pages/learner/MyActivitiesPage'
import { ActivityWorkspacePage } from './pages/learner/ActivityWorkspacePage'
import { AIFeedbackPage } from './pages/learner/AIFeedbackPage'
import { MyProgressPage } from './pages/learner/MyProgressPage'

function AuthScreen() {
  const { login, register } = useAuth()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<UserRole>('mentor')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      if (mode === 'login') {
        await login({ email, password })
      } else {
        await register({ name, email, password, role })
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed')
    } finally {
      setSubmitting(false)
    }
  }

  const fillDemoAccount = (demoEmail: string, demoPassword: string) => {
    setMode('login')
    setEmail(demoEmail)
    setPassword(demoPassword)
    setError(null)
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
        <div className="flex items-center gap-2.5 mb-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 font-bold text-white">
            TB
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">ThinkBridge</h1>
            <p className="text-xs text-slate-500">AI-Powered Coaching Platform</p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1 mb-5">
          <button
            type="button"
            onClick={() => {
              setMode('login')
              setError(null)
            }}
            className={`rounded-lg py-1.5 text-sm font-medium transition-colors cursor-pointer ${
              mode === 'login' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register')
              setError(null)
            }}
            className={`rounded-lg py-1.5 text-sm font-medium transition-colors cursor-pointer ${
              mode === 'register' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
            }`}
          >
            Register
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === 'register' && (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Full Name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as UserRole)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                >
                  <option value="mentor">Mentor</option>
                  <option value="learner">Learner</option>
                </select>
              </div>
            </>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
          >
            {submitting ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div className="mt-5 border-t border-slate-200 pt-4">
          <p className="text-xs text-slate-500 mb-2">Development-only demo credentials:</p>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => fillDemoAccount('mentor@thinkbridge.demo', 'Mentor@123')}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Demo Mentor
            </button>
            <button
              type="button"
              onClick={() => fillDemoAccount('learner@thinkbridge.demo', 'Learner@123')}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Demo Learner
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

function AppRoutes() {
  const { user, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center text-sm text-slate-500">
        Restoring session...
      </div>
    )
  }

  if (!user) {
    return <AuthScreen />
  }

  if (user.role === 'learner') {
    return (
      <Routes>
        <Route path="/learner/home" element={<LearnerHomePage />} />
        <Route path="/learner/join" element={<JoinProgramPage />} />
        <Route path="/learner/activities" element={<MyActivitiesPage />} />
        <Route path="/learner/activities/:activityId" element={<ActivityWorkspacePage />} />
        <Route path="/learner/feedback/:evaluationId" element={<AIFeedbackPage />} />
        <Route path="/learner/progress" element={<MyProgressPage />} />
        <Route path="*" element={<Navigate to="/learner/home" replace />} />
      </Routes>
    )
  }

  return (
    <Routes>
      <Route path="/mentor/dashboard" element={<MentorDashboardPage />} />
      <Route path="/mentor/programs" element={<ProgramManagementPage />} />
      <Route path="/mentor/programs/new" element={<CreateProgramPage />} />
      <Route path="/mentor/programs/:programId" element={<ProgramDetailsPage />} />
      <Route path="/mentor/progress" element={<LearnerProgressPage />} />
      <Route path="*" element={<Navigate to="/mentor/dashboard" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  )
}
