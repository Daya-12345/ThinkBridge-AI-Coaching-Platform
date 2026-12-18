import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  ClipboardList,
  Lightbulb,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { fetchLearnerAnalytics } from '../../api/learner'
import type { LearnerAnalyticsData } from '../../api/learner'
import { getApiErrorMessage } from '../../api/client'
import { useToast } from '../../context/ToastContext'
import { LearnerLayout } from '../../components/layout/LearnerLayout'
import { DashboardSkeleton } from '../../components/ui/Skeleton'
import { EmptyState } from '../../components/ui/EmptyState'

export function MyProgressPage() {
  const { showToast } = useToast()
  const [analytics, setAnalytics] = useState<LearnerAnalyticsData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    setLoading(true)
    fetchLearnerAnalytics()
      .then((res) => {
        if (!active) return
        setAnalytics(res)
      })
      .catch((err) => {
        if (!active) return
        showToast(getApiErrorMessage(err), 'error')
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
      title="My Progress & Analytics"
      subtitle="Track your score progression, evaluation criteria performance, and personal learning recommendations."
    >
      {loading ? (
        <DashboardSkeleton />
      ) : !analytics ? null : !analytics.has_submissions ? (
        <div className="space-y-6">
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <span className="text-xs font-medium text-slate-500">Activities Completed</span>
              <p className="mt-2 text-3xl font-bold text-slate-900">0</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <span className="text-xs font-medium text-slate-500">Activities Remaining</span>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {analytics.activities_remaining}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <span className="text-xs font-medium text-slate-500">Average Score</span>
              <p className="mt-2 text-3xl font-bold text-slate-900">—</p>
            </div>
          </section>

          <EmptyState
            icon={ClipboardList}
            title="You have not submitted any activities yet"
            description="Complete your first assigned activity to unlock your score progression chart, evaluation criteria breakdown, and personalized learning recommendations."
            action={
              <Link
                to="/learner/activities"
                className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                Go to My Activities
              </Link>
            }
          />
        </div>
      ) : (
        <div className="space-y-6">
          {/* 4 Summary Cards */}
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Activities Completed</span>
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {analytics.activities_completed}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                of {analytics.total_activities} assigned
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Activities Remaining</span>
                <ClipboardList className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {analytics.activities_remaining}
              </p>
              <p className="mt-1 text-xs text-slate-500">Ready in My Activities</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Average Score</span>
                <Award className="h-4 w-4 text-indigo-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {analytics.average_score !== null ? `${analytics.average_score.toFixed(1)} / 10` : '—'}
              </p>
              <p className="mt-1 text-xs text-slate-500">Across evaluated submissions</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">Improvement Over Time</span>
                <TrendingUp className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-xl font-bold text-slate-900">
                {analytics.improvement_over_time}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {analytics.score_delta !== null
                  ? `${analytics.score_delta >= 0 ? '+' : ''}${analytics.score_delta.toFixed(1)} pts since first activity`
                  : 'Complete 2+ activities for trend'}
              </p>
            </div>
          </section>

          {/* Progress Indicator */}
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between text-sm font-semibold text-slate-800">
              <span>Activity Completion Progress</span>
              <span>{analytics.completion_rate.toFixed(1)}%</span>
            </div>
            <div className="mt-2.5 h-3 w-full rounded-full bg-slate-100 overflow-hidden">
              <div
                className="h-full rounded-full bg-emerald-600 transition-all"
                style={{ width: `${Math.min(analytics.completion_rate, 100)}%` }}
              />
            </div>
          </section>

          {/* Charts: Line Chart (Score Progression) & Bar Chart (Evaluation Criteria) */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900 mb-1">Score Progression</h2>
              <p className="text-xs text-slate-500 mb-4">Your personal score history over time</p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={analytics.score_history}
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
                      stroke="#059669"
                      strokeWidth={2.5}
                      dot={{ r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900 mb-1">
                Performance by Evaluation Criteria
              </h2>
              <p className="text-xs text-slate-500 mb-4">
                Your average scores across Logical Reasoning, Clarity, and Creativity
              </p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={analytics.criteria_performance}
                    margin={{ top: 8, right: 16, left: -12, bottom: 8 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="criterion" tick={{ fontSize: 12, fill: '#64748b' }} />
                    <YAxis domain={[0, 10]} tick={{ fontSize: 12, fill: '#64748b' }} />
                    <Tooltip />
                    <Bar
                      dataKey="average_score"
                      name="Average Score"
                      fill="#4f46e5"
                      radius={[6, 6, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>

          {/* Recommendations, Improvement Areas & Completed Activities */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-indigo-700">
                <Lightbulb className="h-4 w-4" />
                <span>Personal Learning Recommendations</span>
              </div>
              {analytics.personal_recommendations.length === 0 ? (
                <p className="text-sm text-slate-500">
                  Recommendations will appear after your next evaluated activity.
                </p>
              ) : (
                <ul className="space-y-2 text-sm text-slate-700 list-disc list-inside">
                  {analytics.personal_recommendations.map((rec, idx) => (
                    <li key={idx}>{rec}</li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-700">
                <AlertTriangle className="h-4 w-4" />
                <span>Improvement Areas</span>
              </div>
              {analytics.improvement_areas.length === 0 ? (
                <p className="text-sm text-slate-500">No improvement areas recorded yet.</p>
              ) : (
                <ul className="space-y-2 text-sm text-slate-700 list-disc list-inside">
                  {analytics.improvement_areas.map((area, idx) => (
                    <li key={idx}>{area}</li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-3">
              <h2 className="text-sm font-semibold text-slate-900">Completed Activities</h2>
              <ul className="divide-y divide-slate-100">
                {analytics.completed_activities.map((act) => (
                  <li key={act.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium text-slate-900">{act.title}</p>
                      <p className="text-xs text-slate-500">{act.program_title}</p>
                    </div>
                    {act.evaluation_id && (
                      <Link
                        to={`/learner/feedback/${act.evaluation_id}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                      >
                        <Sparkles className="h-3 w-3" />
                        <span>{act.score !== null ? `${act.score.toFixed(1)}` : 'Feedback'}</span>
                      </Link>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          </section>
        </div>
      )}
    </LearnerLayout>
  )
}
