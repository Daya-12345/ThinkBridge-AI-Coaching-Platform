import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Award,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  KeyRound,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { fetchLearnerHome } from '../../api/learner'
import type { LearnerHomeData } from '../../api/learner'
import { getApiErrorMessage } from '../../api/client'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { LearnerLayout } from '../../components/layout/LearnerLayout'
import { DashboardSkeleton } from '../../components/ui/Skeleton'
import { EmptyState } from '../../components/ui/EmptyState'

export function LearnerHomePage() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const [data, setData] = useState<LearnerHomeData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    fetchLearnerHome()
      .then((res) => {
        if (!active) return
        setData(res)
        setError(null)
      })
      .catch((err) => {
        if (!active) return
        const msg = getApiErrorMessage(err)
        setError(msg)
        showToast(msg, 'error')
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [showToast])

  return (
    <LearnerLayout
      title="Learner Home"
      subtitle="Track your active coaching program, activities, and AI feedback."
    >
      {loading ? (
        <DashboardSkeleton />
      ) : error ? (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
          <p className="font-semibold">Unable to load learner dashboard</p>
          <p className="mt-1 text-sm">{error}</p>
        </div>
      ) : !data ? null : (
        <div className="space-y-6">
          {/* Welcome Banner */}
          <section className="rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 p-6 text-white shadow-sm">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-emerald-100">
                  Welcome back
                </p>
                <h2 className="mt-1 text-2xl font-bold tracking-tight">
                  {user?.name ?? 'Learner'}
                </h2>
                <p className="mt-1 max-w-2xl text-sm text-emerald-50">
                  {data.active_program
                    ? `Active Program: ${data.active_program.title} — ${data.completed_activities_count} of ${data.assigned_activities_count} activities completed.`
                    : 'Join a coaching program with an invitation code to begin your learning activities.'}
                </p>
              </div>
              <Link
                to={data.active_program ? '/learner/activities' : '/learner/join'}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-emerald-700 shadow-sm hover:bg-emerald-50 transition-colors shrink-0"
              >
                {data.active_program ? (
                  <>
                    <ClipboardList className="h-4 w-4" />
                    <span>Go to My Activities</span>
                  </>
                ) : (
                  <>
                    <KeyRound className="h-4 w-4" />
                    <span>Join Program</span>
                  </>
                )}
              </Link>
            </div>
          </section>

          {/* Active Program Card */}
          {data.active_program && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <BookOpen className="h-4 w-4 text-emerald-600" />
                  <h3 className="text-sm font-semibold text-slate-900">
                    Active Coaching Program: {data.active_program.title}
                  </h3>
                </div>
                <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium capitalize text-emerald-700">
                  {data.active_program.difficulty_level} • {data.active_program.duration_days} days
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">{data.active_program.learning_goal}</p>
            </section>
          )}

          {/* Summary Cards */}
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Assigned Activities</span>
                <span className="rounded-lg bg-slate-100 p-2 text-slate-600">
                  <ClipboardList className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {data.assigned_activities_count}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Across {data.enrolled_programs_count} enrolled{' '}
                {data.enrolled_programs_count === 1 ? 'program' : 'programs'}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Completed Activities</span>
                <span className="rounded-lg bg-emerald-50 p-2 text-emerald-600">
                  <CheckCircle2 className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {data.completed_activities_count}
              </p>
              <p className="mt-1 text-xs text-slate-500">Submitted & AI-evaluated</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">
                  Average Performance Score
                </span>
                <span className="rounded-lg bg-indigo-50 p-2 text-indigo-600">
                  <Award className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {data.average_score !== null ? `${data.average_score.toFixed(1)} / 10` : '—'}
              </p>
              <p className="mt-1 text-xs text-slate-500">Mean AI rubric score</p>
            </div>
          </section>

          {/* Progress Chart & Recent Feedback */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">Progress Chart</h3>
                  <p className="text-xs text-slate-500">
                    Your AI evaluation scores across completed activities
                  </p>
                </div>
                <Link
                  to="/learner/progress"
                  className="text-xs font-medium text-emerald-600 hover:text-emerald-700"
                >
                  Full progress →
                </Link>
              </div>

              {data.progress_chart.length === 0 ? (
                <EmptyState
                  icon={TrendingUp}
                  title="No scores charted yet"
                  description="Complete your first activity to see your performance trend."
                />
              ) : (
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={data.progress_chart}
                      margin={{ top: 8, right: 16, left: -12, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="activity_title" tick={{ fontSize: 12, fill: '#64748b' }} />
                      <YAxis domain={[0, 10]} tick={{ fontSize: 12, fill: '#64748b' }} />
                      <Tooltip />
                      <Line
                        type="monotone"
                        dataKey="score"
                        name="Score (/10)"
                        stroke="#059669"
                        strokeWidth={2.5}
                        dot={{ r: 4 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-900">Recent Feedback</h3>
                <Sparkles className="h-4 w-4 text-emerald-600" />
              </div>

              {data.recent_feedback.length === 0 ? (
                <EmptyState
                  icon={Sparkles}
                  title="No AI feedback yet"
                  description="Submit an activity answer to receive instant, structured AI feedback."
                />
              ) : (
                <ul className="space-y-3">
                  {data.recent_feedback.map((item) => (
                    <li
                      key={item.evaluation_id}
                      className="rounded-xl border border-slate-100 p-3 hover:bg-slate-50 transition-colors"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <Link
                          to={`/learner/feedback/${item.evaluation_id}`}
                          className="truncate text-sm font-semibold text-slate-900 hover:text-emerald-600"
                        >
                          {item.activity_title}
                        </Link>
                        <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 shrink-0">
                          {item.total_score.toFixed(1)} / 10
                        </span>
                      </div>
                      <p className="mt-1 line-clamp-2 text-xs text-slate-600">{item.feedback}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </div>
      )}
    </LearnerLayout>
  )
}
