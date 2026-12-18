import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Award,
  CheckCircle2,
  Lightbulb,
  ThumbsUp,
} from 'lucide-react'
import { fetchLearnerEvaluation } from '../../api/learner'
import type { LearnerFeedbackDetail } from '../../api/learner'
import { getApiErrorMessage } from '../../api/client'
import { useToast } from '../../context/ToastContext'
import { LearnerLayout } from '../../components/layout/LearnerLayout'
import { DashboardSkeleton } from '../../components/ui/Skeleton'

export function AIFeedbackPage() {
  const { evaluationId } = useParams<{ evaluationId: string }>()
  const numericId = Number(evaluationId)
  const { showToast } = useToast()

  const [feedback, setFeedback] = useState<LearnerFeedbackDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!Number.isInteger(numericId) || numericId <= 0) {
      setError('Invalid evaluation ID.')
      setLoading(false)
      return
    }
    let active = true
    setLoading(true)
    fetchLearnerEvaluation(numericId)
      .then((res) => {
        if (!active) return
        setFeedback(res)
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
  }, [numericId, showToast])

  return (
    <LearnerLayout
      title="AI Feedback"
      subtitle="Structured evaluation and actionable next steps from ThinkBridge AI."
    >
      {loading ? (
        <DashboardSkeleton />
      ) : error || !feedback ? (
        <div className="space-y-4">
          <Link
            to="/learner/activities"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to My Activities</span>
          </Link>
          <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
            <p className="font-semibold">Unable to load AI feedback</p>
            <p className="mt-1 text-sm">{error ?? 'Evaluation not found.'}</p>
          </div>
        </div>
      ) : (
        <div className="max-w-4xl space-y-6">
          <Link
            to="/learner/activities"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to My Activities</span>
          </Link>

          {/* Header */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-600">
                {feedback.program_title}
              </p>
              {feedback.is_demo && (
                <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                  {feedback.demo_label ?? 'Demo AI Response'}
                </span>
              )}
            </div>
            <h2 className="mt-1 text-xl font-bold text-slate-900">{feedback.activity_title}</h2>
            <p className="mt-1 text-xs text-slate-500">
              Evaluated on {new Date(feedback.created_at).toLocaleString()}
            </p>
          </section>

          {/* 4 Score Cards */}
          <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <span className="text-xs font-medium text-slate-500">Reasoning Score</span>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {feedback.reasoning_score.toFixed(1)} / 10
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <span className="text-xs font-medium text-slate-500">Clarity Score</span>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {feedback.clarity_score.toFixed(1)} / 10
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <span className="text-xs font-medium text-slate-500">Creativity Score</span>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {feedback.creativity_score.toFixed(1)} / 10
              </p>
            </div>
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-emerald-800">Overall Score</span>
                <Award className="h-4 w-4 text-emerald-700" />
              </div>
              <p className="mt-2 text-2xl font-bold text-emerald-900">
                {feedback.total_score.toFixed(1)} / 10
              </p>
            </div>
          </section>

          {/* Observed Evidence */}
          {feedback.evidence && feedback.evidence.length > 0 && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-2">
              <h3 className="text-sm font-semibold text-slate-900">Observed Evidence</h3>
              <ul className="space-y-1.5 text-sm text-slate-700 list-disc list-inside">
                {feedback.evidence.map((evItem, idx) => (
                  <li key={idx}>{evItem}</li>
                ))}
              </ul>
            </section>
          )}

          {/* What you did well / What can be improved */}
          <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-700">
                <ThumbsUp className="h-4 w-4" />
                <span>What You Did Well</span>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{feedback.strengths}</p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-700">
                <AlertTriangle className="h-4 w-4" />
                <span>What Can Be Improved</span>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">
                {feedback.improvement_areas}
              </p>
            </div>
          </section>

          {/* Actionable Suggestions & Suggested Next Step */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <Lightbulb className="h-4 w-4 text-indigo-600" />
              <span>Actionable Suggestions</span>
            </div>
            <ul className="space-y-2">
              {feedback.actionable_suggestions.map((suggestion, idx) => (
                <li key={idx} className="flex items-start gap-2 text-sm text-slate-700">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
                  <span>{suggestion}</span>
                </li>
              ))}
            </ul>

            <div className="rounded-xl border border-indigo-100 bg-indigo-50/70 p-4 mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-700">
                  Suggested Next Step
                </p>
                <p className="mt-1 text-sm text-indigo-950">{feedback.suggested_next_step}</p>
              </div>
              <Link
                to="/learner/activities"
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 shrink-0"
              >
                <span>My Activities</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </section>
        </div>
      )}
    </LearnerLayout>
  )
}
