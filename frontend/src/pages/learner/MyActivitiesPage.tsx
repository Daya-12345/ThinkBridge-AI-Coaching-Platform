import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Calendar, CheckCircle2, Circle, ClipboardList, Sparkles } from 'lucide-react'
import { fetchLearnerActivities } from '../../api/learner'
import type { LearnerActivityItem } from '../../api/learner'
import { getApiErrorMessage } from '../../api/client'
import { useToast } from '../../context/ToastContext'
import { LearnerLayout } from '../../components/layout/LearnerLayout'
import { Skeleton } from '../../components/ui/Skeleton'
import { EmptyState } from '../../components/ui/EmptyState'

export function MyActivitiesPage() {
  const { showToast } = useToast()
  const [activities, setActivities] = useState<LearnerActivityItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    setLoading(true)
    fetchLearnerActivities()
      .then((res) => {
        if (!active) return
        setActivities(res)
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
      title="My Activities"
      subtitle="Complete your assigned activities in sequence to build your thinking skills."
    >
      {loading ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full rounded-2xl" />
          <Skeleton className="h-24 w-full rounded-2xl" />
          <Skeleton className="h-24 w-full rounded-2xl" />
        </div>
      ) : activities.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No assigned activities yet"
          description="Join an active coaching program with an invitation code to see your sequenced activities."
          action={
            <Link
              to="/learner/join"
              className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
            >
              Join Program
            </Link>
          }
        />
      ) : (
        <div className="space-y-4">
          {activities.map((act) => (
            <article
              key={act.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-emerald-50 text-xs font-bold text-emerald-700">
                    {act.sequence_number}
                  </span>
                  <h2 className="text-base font-semibold text-slate-900">{act.title}</h2>
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs capitalize text-slate-700">
                    {act.difficulty}
                  </span>
                  {act.is_completed ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Completed{act.score !== null ? ` (${act.score.toFixed(1)}/10)` : ''}
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-700">
                      <Circle className="h-3 w-3" />
                      Pending
                    </span>
                  )}
                </div>

                <p className="text-xs font-medium text-slate-500">{act.program_title}</p>
                <p className="text-sm text-slate-700">{act.instructions}</p>

                {act.due_date && (
                  <p className="inline-flex items-center gap-1 text-xs text-slate-500 pt-1">
                    <Calendar className="h-3.5 w-3.5" />
                    <span>Due: {new Date(act.due_date).toLocaleDateString()}</span>
                  </p>
                )}
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {act.is_completed && act.evaluation_id ? (
                  <Link
                    to={`/learner/feedback/${act.evaluation_id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>View AI Feedback</span>
                  </Link>
                ) : (
                  <Link
                    to={`/learner/activities/${act.id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    <span>Open Workspace</span>
                  </Link>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </LearnerLayout>
  )
}
