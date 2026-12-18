import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  AlertTriangle,
  Minus,
  Sparkles,
  ThumbsUp,
  TrendingDown,
  TrendingUp,
  Users,
} from 'lucide-react'
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  fetchLearnersProgress,
  fetchMentorPrograms,
  generateLearnerAISummary,
} from '../api/mentor'
import type {
  AIProgressSummaryResponse,
  CoachingProgram,
  LearnerProgressReport,
  TrendLabel,
} from '../api/mentor'
import { getApiErrorMessage } from '../api/client'
import { useToast } from '../context/ToastContext'
import { DashboardLayout } from '../components/layout/DashboardLayout'
import { DashboardSkeleton } from '../components/ui/Skeleton'
import { EmptyState } from '../components/ui/EmptyState'

function TrendBadge({ trend }: { trend: TrendLabel }) {
  const config = {
    improving: {
      label: 'Improving',
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      Icon: TrendingUp,
    },
    steady: {
      label: 'Steady',
      cls: 'bg-indigo-50 text-indigo-700 border-indigo-200',
      Icon: Minus,
    },
    needs_attention: {
      label: 'Needs Attention',
      cls: 'bg-rose-50 text-rose-700 border-rose-200',
      Icon: TrendingDown,
    },
    insufficient_data: {
      label: 'Building Baseline',
      cls: 'bg-slate-100 text-slate-600 border-slate-200',
      Icon: Minus,
    },
  }[trend]

  const Icon = config.Icon
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${config.cls}`}
    >
      <Icon className="h-3.5 w-3.5" />
      <span>{config.label}</span>
    </span>
  )
}

export function LearnerProgressPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const initialProgramId = searchParams.get('programId') ?? ''
  const [selectedProgramId, setSelectedProgramId] = useState<string>(initialProgramId)
  const [programs, setPrograms] = useState<CoachingProgram[]>([])
  const [reports, setReports] = useState<LearnerProgressReport[]>([])
  const [loading, setLoading] = useState(true)
  const [aiSummaries, setAiSummaries] = useState<Record<string, AIProgressSummaryResponse>>({})
  const [loadingSummaryKey, setLoadingSummaryKey] = useState<string | null>(null)
  const { showToast } = useToast()

  const handleGenerateAISummary = async (programId: number, learnerId: number) => {
    const key = `${programId}-${learnerId}`
    setLoadingSummaryKey(key)
    try {
      const summary = await generateLearnerAISummary(programId, learnerId)
      setAiSummaries((prev) => ({ ...prev, [key]: summary }))
      showToast(
        summary.is_demo ? 'Generated Demo AI summary.' : 'Generated Groq AI progress summary!',
        'success',
      )
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setLoadingSummaryKey(null)
    }
  }

  useEffect(() => {
    let active = true
    setLoading(true)
    const numericProgramId = selectedProgramId ? Number(selectedProgramId) : undefined

    Promise.all([
      fetchMentorPrograms(0, 50),
      fetchLearnersProgress(numericProgramId),
    ])
      .then(([progRes, progressRes]) => {
        if (!active) return
        setPrograms(progRes.items)
        setReports(progressRes)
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
  }, [selectedProgramId, showToast])

  const handleFilterChange = (value: string) => {
    setSelectedProgramId(value)
    if (value) {
      setSearchParams({ programId: value })
    } else {
      setSearchParams({})
    }
  }

  return (
    <DashboardLayout
      title="Learner Progress"
      subtitle="AI-synthesized progress reports, strengths, and improvement trends."
    >
      <div className="space-y-6">
        {/* Filter Bar */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-sm font-medium text-slate-700">
            Showing {reports.length} learner {reports.length === 1 ? 'report' : 'reports'}
          </div>
          <div className="flex items-center gap-2">
            <label htmlFor="program-filter" className="text-xs font-semibold text-slate-500">
              Program:
            </label>
            <select
              id="program-filter"
              value={selectedProgramId}
              onChange={(e) => handleFilterChange(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All Programs</option>
              {programs.map((p) => (
                <option key={p.id} value={String(p.id)}>
                  {p.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        {loading ? (
          <DashboardSkeleton />
        ) : reports.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No learner progress reports yet"
            description="Enroll learners in your coaching programs and have them complete activities to see AI-generated progress reports."
          />
        ) : (
          <div className="space-y-5">
            {reports.map((report) => (
              <article
                key={`${report.program_id}-${report.learner_id}`}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-5"
              >
                {/* Header */}
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-slate-100 pb-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2.5">
                      <h2 className="text-lg font-bold text-slate-900">{report.learner_name}</h2>
                      <TrendBadge trend={report.improvement_trend} />
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {report.learner_email} • Program: <strong>{report.program_title}</strong>
                    </p>
                  </div>

                  <div className="flex items-center gap-6">
                    <div>
                      <p className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                        Completed
                      </p>
                      <p className="text-lg font-bold text-slate-900">
                        {report.activities_completed} / {report.total_activities}
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                        Avg Score
                      </p>
                      <p className="text-lg font-bold text-indigo-600">
                        {report.average_score !== null ? `${report.average_score.toFixed(1)} / 10` : '—'}
                      </p>
                    </div>
                  </div>
                </div>

                {/* AI Summary */}
                {(() => {
                  const key = `${report.program_id}-${report.learner_id}`
                  const liveSummary = aiSummaries[key]
                  const isGenerating = loadingSummaryKey === key

                  return (
                    <div className="rounded-xl border border-indigo-100 bg-indigo-50/60 p-4 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2 text-xs font-semibold text-indigo-800">
                          <Sparkles className="h-4 w-4" />
                          <span>AI-Generated Summary</span>
                          {liveSummary?.is_demo && (
                            <span className="rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                              {liveSummary.demo_label ?? 'Demo AI Response'}
                            </span>
                          )}
                        </div>
                        <button
                          type="button"
                          disabled={isGenerating}
                          onClick={() =>
                            void handleGenerateAISummary(report.program_id, report.learner_id)
                          }
                          className="rounded-lg bg-indigo-600 px-3 py-1 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                        >
                          {isGenerating ? 'Analyzing...' : 'Generate AI Summary'}
                        </button>
                      </div>
                      <p className="text-sm text-slate-800 leading-relaxed">
                        {liveSummary ? liveSummary.mentor_summary : report.ai_summary}
                      </p>
                      {liveSummary && liveSummary.recommended_focus.length > 0 && (
                        <p className="text-xs text-indigo-900">
                          <strong>Recommended focus:</strong>{' '}
                          {liveSummary.recommended_focus.join('; ')}
                        </p>
                      )}
                    </div>
                  )
                })()}

                {/* Strengths, Improvement Areas, and Trend Chart */}
                <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                  <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-4">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                      <ThumbsUp className="h-3.5 w-3.5" />
                      <span>Strengths</span>
                    </div>
                    {report.strengths.length === 0 ? (
                      <p className="mt-2 text-xs text-slate-500">No evaluated strengths yet.</p>
                    ) : (
                      <ul className="mt-2 space-y-1.5 text-xs text-slate-700 list-disc list-inside">
                        {report.strengths.map((s, idx) => (
                          <li key={idx}>{s}</li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-4">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-700">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      <span>Areas Needing Improvement</span>
                    </div>
                    {report.improvement_areas.length === 0 ? (
                      <p className="mt-2 text-xs text-slate-500">
                        No improvement areas recorded yet.
                      </p>
                    ) : (
                      <ul className="mt-2 space-y-1.5 text-xs text-slate-700 list-disc list-inside">
                        {report.improvement_areas.map((area, idx) => (
                          <li key={idx}>{area}</li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-4">
                    <p className="text-xs font-semibold text-slate-700 mb-2">Score Trend</p>
                    {report.score_history.length === 0 ? (
                      <p className="text-xs text-slate-500">No score history yet.</p>
                    ) : (
                      <div className="h-28 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={report.score_history}>
                            <XAxis dataKey="activity_title" hide />
                            <YAxis domain={[0, 10]} hide />
                            <Tooltip />
                            <Line
                              type="monotone"
                              dataKey="score"
                              stroke="#4f46e5"
                              strokeWidth={2}
                              dot={{ r: 3 }}
                            />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  )
}
