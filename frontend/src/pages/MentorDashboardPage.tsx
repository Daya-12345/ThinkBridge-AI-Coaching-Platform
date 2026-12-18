import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity as ActivityIcon,
  Award,
  BookOpen,
  CheckCircle2,
  PlusCircle,
  TrendingUp,
  UserPlus,
  Users,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { fetchMentorAnalytics, fetchMentorDashboard } from '../api/mentor'
import type { MentorAnalyticsData, MentorDashboardData } from '../api/mentor'
import { getApiErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { DashboardLayout } from '../components/layout/DashboardLayout'
import { DashboardSkeleton } from '../components/ui/Skeleton'
import { EmptyState } from '../components/ui/EmptyState'

export function MentorDashboardPage() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const [data, setData] = useState<MentorDashboardData | null>(null)
  const [analytics, setAnalytics] = useState<MentorAnalyticsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    Promise.all([fetchMentorDashboard(), fetchMentorAnalytics()])
      .then(([dashRes, analyticsRes]) => {
        if (!active) return
        setData(dashRes)
        setAnalytics(analyticsRes)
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
    <DashboardLayout
      title="Mentor Dashboard"
      subtitle="Monitor coaching programs, learner progress, and AI-mediated activity."
    >
      {loading ? (
        <DashboardSkeleton />
      ) : error ? (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
          <p className="font-semibold">Unable to load dashboard metrics</p>
          <p className="mt-1 text-sm">{error}</p>
        </div>
      ) : !data ? null : (
        <div className="space-y-6">
          {/* Welcome Banner */}
          <section className="rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 p-6 text-white shadow-sm">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-100">
                  Welcome back
                </p>
                <h2 className="mt-1 text-2xl font-bold tracking-tight">
                  {user?.name ?? 'Mentor'}
                </h2>
                <p className="mt-1 max-w-2xl text-sm text-indigo-100">
                  You have {data.active_programs} active coaching{' '}
                  {data.active_programs === 1 ? 'program' : 'programs'} and{' '}
                  {data.total_enrolled_learners} enrolled{' '}
                  {data.total_enrolled_learners === 1 ? 'learner' : 'learners'}.
                </p>
              </div>
              <Link
                to="/mentor/programs/new"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-indigo-700 shadow-sm hover:bg-indigo-50 transition-colors shrink-0"
              >
                <PlusCircle className="h-4 w-4" />
                <span>Create Program</span>
              </Link>
            </div>
          </section>

          {/* Summary Cards */}
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Total Coaching Programs</span>
                <span className="rounded-lg bg-indigo-50 p-2 text-indigo-600">
                  <BookOpen className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">{data.total_programs}</p>
              <p className="mt-1 text-xs text-slate-500">{data.active_programs} currently active</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Total Enrolled Learners</span>
                <span className="rounded-lg bg-emerald-50 p-2 text-emerald-600">
                  <Users className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {data.total_enrolled_learners}
              </p>
              <p className="mt-1 text-xs text-slate-500">Across your coaching programs</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Average Learner Progress</span>
                <span className="rounded-lg bg-amber-50 p-2 text-amber-600">
                  <TrendingUp className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {(analytics?.activity_completion_rate ?? data.average_learner_progress).toFixed(1)}%
              </p>
              <div className="mt-2 h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                <div
                  className="h-full rounded-full bg-amber-500"
                  style={{
                    width: `${Math.min(
                      analytics?.activity_completion_rate ?? data.average_learner_progress,
                      100,
                    )}%`,
                  }}
                />
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Average Evaluation Score</span>
                <span className="rounded-lg bg-violet-50 p-2 text-violet-600">
                  <Award className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {(analytics?.average_evaluation_score ?? data.average_score) !== null
                  ? `${(analytics?.average_evaluation_score ?? data.average_score)?.toFixed(1)} / 10`
                  : '—'}
              </p>
              <p className="mt-1 text-xs text-slate-500">AI-evaluated performance</p>
            </div>
          </section>

          {/* Analytics Charts: Line Chart (Score Progression) & Bar Chart (Evaluation Criteria) */}
          {analytics && (
            <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-base font-semibold text-slate-900">
                  Score Progression Over Time
                </h3>
                <p className="mb-4 text-xs text-slate-500">
                  Chronological evaluation scores across your enrolled learners
                </p>
                {analytics.score_progression.length === 0 ? (
                  <EmptyState
                    icon={TrendingUp}
                    title="No evaluation scores yet"
                    description="Scores will appear here once learners submit activities and receive AI evaluations."
                  />
                ) : (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={analytics.score_progression}
                        margin={{ top: 8, right: 16, left: -12, bottom: 8 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="activity_title" tick={{ fontSize: 11, fill: '#64748b' }} />
                        <YAxis domain={[0, 10]} tick={{ fontSize: 11, fill: '#64748b' }} />
                        <Tooltip />
                        <Line
                          type="monotone"
                          dataKey="score"
                          name="Score"
                          stroke="#4f46e5"
                          strokeWidth={2.5}
                          dot={{ r: 4 }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-base font-semibold text-slate-900">
                  Performance by Evaluation Criteria
                </h3>
                <p className="mb-4 text-xs text-slate-500">
                  Average scores across Logical Reasoning, Clarity, and Creativity
                </p>
                {analytics.criteria_breakdown.length === 0 ? (
                  <EmptyState
                    icon={Award}
                    title="No criteria data yet"
                    description="Evaluation criteria averages will appear once learner responses are evaluated."
                  />
                ) : (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={analytics.criteria_breakdown}
                        margin={{ top: 8, right: 16, left: -12, bottom: 8 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="criterion" tick={{ fontSize: 12, fill: '#64748b' }} />
                        <YAxis domain={[0, 10]} tick={{ fontSize: 12, fill: '#64748b' }} />
                        <Tooltip />
                        <Bar
                          dataKey="average_score"
                          name="Average Score"
                          fill="#10b981"
                          radius={[6, 6, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </section>
          )}

          {/* Chart & Recent Activity */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">
                    Progress Overview by Program
                  </h3>
                  <p className="text-xs text-slate-500">
                    Completion percentage and average evaluation score per program
                  </p>
                </div>
                <Link
                  to="/mentor/progress"
                  className="text-xs font-medium text-indigo-600 hover:text-indigo-700"
                >
                  View learner reports →
                </Link>
              </div>

              {data.progress_overview.length === 0 ? (
                <EmptyState
                  icon={BookOpen}
                  title="No programs to chart yet"
                  description="Create your first coaching program to track learner completion and evaluation scores."
                  action={
                    <Link
                      to="/mentor/programs/new"
                      className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                    >
                      Create Coaching Program
                    </Link>
                  }
                />
              ) : (
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.progress_overview.map((item) => ({
                        name:
                          item.program_title.length > 18
                            ? `${item.program_title.slice(0, 18)}…`
                            : item.program_title,
                        Completion: item.completion_percentage,
                        AvgScore: item.average_score ?? 0,
                      }))}
                      margin={{ top: 8, right: 16, left: -12, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748b' }} />
                      <YAxis yAxisId="pct" domain={[0, 100]} tick={{ fontSize: 12, fill: '#64748b' }} />
                      <YAxis yAxisId="score" orientation="right" domain={[0, 10]} tick={{ fontSize: 12, fill: '#10b981' }} />
                      <Tooltip />
                      <Legend />
                      <Bar yAxisId="pct" dataKey="Completion" name="Completion (%)" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                      <Bar yAxisId="score" dataKey="AvgScore" name="Avg Score (/10)" fill="#10b981" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Recent Activity */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-900">Recent Activity</h3>
                <ActivityIcon className="h-4 w-4 text-slate-400" />
              </div>

              {data.recent_activity.length === 0 ? (
                <EmptyState
                  icon={ActivityIcon}
                  title="No recent activity"
                  description="Enrollments and learner submissions will appear here once learners engage with your programs."
                />
              ) : (
                <ul className="space-y-3">
                  {data.recent_activity.map((item, idx) => {
                    const Icon =
                      item.event_type === 'enrollment'
                        ? UserPlus
                        : item.event_type === 'evaluation'
                          ? CheckCircle2
                          : ActivityIcon
                    const badgeClass =
                      item.event_type === 'enrollment'
                        ? 'bg-emerald-50 text-emerald-600'
                        : item.event_type === 'evaluation'
                          ? 'bg-indigo-50 text-indigo-600'
                          : 'bg-amber-50 text-amber-600'

                    return (
                      <li
                        key={`${item.event_type}-${item.program_id}-${idx}`}
                        className="flex items-start gap-3 rounded-xl border border-slate-100 p-3 hover:bg-slate-50 transition-colors"
                      >
                        <span className={`rounded-lg p-2 shrink-0 ${badgeClass}`}>
                          <Icon className="h-4 w-4" />
                        </span>
                        <div className="min-w-0 flex-1">
                          <Link
                            to={`/mentor/programs/${item.program_id}`}
                            className="block truncate text-sm font-medium text-slate-900 hover:text-indigo-600"
                          >
                            {item.title}
                          </Link>
                          <p className="truncate text-xs text-slate-500">{item.subtitle}</p>
                          <p className="mt-1 text-[11px] text-slate-400">
                            {new Date(item.timestamp).toLocaleString()}
                          </p>
                        </div>
                      </li>
                    )
                  })}
                </ul>
              )}
            </div>
          </section>
        </div>
      )}
    </DashboardLayout>
  )
}
