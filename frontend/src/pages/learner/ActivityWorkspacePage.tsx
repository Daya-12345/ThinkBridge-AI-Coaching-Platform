import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, CheckCircle2, Lock, Send, Sparkles } from 'lucide-react'
import {
  fetchLearnerWorkspace,
  submitLearnerActivity,
} from '../../api/learner'
import type { LearnerActivityWorkspaceData } from '../../api/learner'
import { getApiErrorMessage } from '../../api/client'
import { useToast } from '../../context/ToastContext'
import { LearnerLayout } from '../../components/layout/LearnerLayout'
import { DashboardSkeleton } from '../../components/ui/Skeleton'

export function ActivityWorkspacePage() {
  const { activityId } = useParams<{ activityId: string }>()
  const numericId = Number(activityId)
  const { showToast } = useToast()

  const [workspace, setWorkspace] = useState<LearnerActivityWorkspaceData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [answer, setAnswer] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [confirmation, setConfirmation] = useState<string | null>(null)

  const loadWorkspace = useCallback(async () => {
    if (!Number.isInteger(numericId) || numericId <= 0) {
      setError('Invalid activity ID.')
      setLoading(false)
      return
    }
    setLoading(true)
    try {
      const data = await fetchLearnerWorkspace(numericId)
      setWorkspace(data)
      if (data.response) {
        setAnswer(data.response.answer)
      }
      setError(null)
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setLoading(false)
    }
  }, [numericId, showToast])

  useEffect(() => {
    void loadWorkspace()
  }, [loadWorkspace])

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (submitting || workspace?.response) return

    if (answer.trim().length < 10) {
      showToast('Please write a thoughtful answer (at least 10 characters).', 'error')
      return
    }

    setSubmitting(true)
    try {
      const result = await submitLearnerActivity(numericId, answer.trim())
      setConfirmation(result.message)
      setWorkspace((prev) =>
        prev
          ? {
              ...prev,
              activity: {
                ...prev.activity,
                is_completed: true,
                response_id: result.response.id,
                evaluation_id: result.evaluation.evaluation_id,
                score: result.evaluation.total_score,
              },
              response: result.response,
              evaluation: result.evaluation,
            }
          : prev,
      )
      showToast('Answer submitted and evaluated!', 'success')
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <LearnerLayout
      title={workspace?.activity.title ?? 'Activity Workspace'}
      subtitle="Read the prompt carefully and submit your structured response."
    >
      {loading ? (
        <DashboardSkeleton />
      ) : error || !workspace ? (
        <div className="space-y-4">
          <Link
            to="/learner/activities"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to My Activities</span>
          </Link>
          <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
            <p className="font-semibold">Unable to open activity workspace</p>
            <p className="mt-1 text-sm">{error ?? 'Activity not found.'}</p>
          </div>
        </div>
      ) : (
        <div className="max-w-3xl space-y-5">
          <Link
            to="/learner/activities"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to My Activities</span>
          </Link>

          {/* Question & Instructions */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                Activity {workspace.activity.sequence_number}
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs capitalize text-slate-700">
                {workspace.activity.difficulty}
              </span>
              <span className="text-xs text-slate-500">{workspace.activity.program_title}</span>
            </div>
            <h2 className="text-xl font-bold text-slate-900">{workspace.activity.title}</h2>
            <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
              {workspace.activity.instructions}
            </p>
          </section>

          {/* Confirmation Banner */}
          {(confirmation || workspace.response) && (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-2.5 text-emerald-900">
                <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
                <div>
                  <p className="text-sm font-semibold">
                    {confirmation ?? 'Response already submitted'}
                  </p>
                  <p className="text-xs text-emerald-800">
                    Duplicate submissions are locked. Your AI feedback is ready.
                  </p>
                </div>
              </div>
              {workspace.evaluation && (
                <Link
                  to={`/learner/feedback/${workspace.evaluation.evaluation_id}`}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800 shrink-0"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>View AI Feedback</span>
                </Link>
              )}
            </div>
          )}

          {/* Answer Form */}
          <form
            onSubmit={handleSubmit}
            className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4"
          >
            <div className="flex items-center justify-between">
              <label htmlFor="learner-answer" className="text-sm font-semibold text-slate-800">
                Your Answer
              </label>
              {workspace.response && (
                <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                  <Lock className="h-3.5 w-3.5" />
                  Submitted
                </span>
              )}
            </div>

            <textarea
              id="learner-answer"
              rows={8}
              disabled={Boolean(workspace.response) || submitting}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Explain your reasoning clearly, state your assumptions, and include concrete examples..."
              className="w-full rounded-xl border border-slate-300 px-3.5 py-3 text-sm leading-relaxed focus:border-emerald-500 focus:outline-none disabled:bg-slate-50 disabled:text-slate-600"
            />

            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-slate-500">
                Your answer and AI evaluation score are shared with your mentor to track progress.
              </p>
              {!workspace.response && (
                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60 cursor-pointer shrink-0"
                >
                  <Send className="h-4 w-4" />
                  <span>{submitting ? 'Evaluating...' : 'Submit Answer'}</span>
                </button>
              )}
            </div>
          </form>
        </div>
      )}
    </LearnerLayout>
  )
}
