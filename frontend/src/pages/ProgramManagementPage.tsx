import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { BookOpen, Edit3, Eye, PlusCircle, Power, Trash2, X } from 'lucide-react'
import {
  deleteCoachingProgram,
  fetchMentorPrograms,
  updateCoachingProgram,
} from '../api/mentor'
import type {
  CoachingProgram,
  ProgramDifficulty,
  ProgramStatus,
} from '../api/mentor'
import { getApiErrorMessage } from '../api/client'
import { useToast } from '../context/ToastContext'
import { DashboardLayout } from '../components/layout/DashboardLayout'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { EmptyState } from '../components/ui/EmptyState'
import { Skeleton } from '../components/ui/Skeleton'

export function ProgramManagementPage() {
  const { showToast } = useToast()
  const [programs, setPrograms] = useState<CoachingProgram[]>([])
  const [statusFilter, setStatusFilter] = useState<ProgramStatus | 'all'>('all')
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState<CoachingProgram | null>(null)
  const [saving, setSaving] = useState(false)
  const [deletingTarget, setDeletingTarget] = useState<CoachingProgram | null>(null)
  const [deleting, setDeleting] = useState(false)

  // Edit form state
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [learningGoal, setLearningGoal] = useState('')
  const [evaluationCriteria, setEvaluationCriteria] = useState('')
  const [durationDays, setDurationDays] = useState(14)
  const [difficultyLevel, setDifficultyLevel] = useState<ProgramDifficulty>('intermediate')
  const [status, setStatus] = useState<ProgramStatus>('draft')

  const loadPrograms = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetchMentorPrograms(
        0,
        50,
        statusFilter === 'all' ? undefined : statusFilter,
      )
      setPrograms(res.items)
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }, [statusFilter, showToast])

  useEffect(() => {
    void loadPrograms()
  }, [loadPrograms])

  const openEditModal = (program: CoachingProgram) => {
    setEditing(program)
    setTitle(program.title)
    setDescription(program.description)
    setLearningGoal(program.learning_goal)
    setEvaluationCriteria(program.evaluation_criteria)
    setDurationDays(program.duration_days)
    setDifficultyLevel(program.difficulty_level)
    setStatus(program.status)
  }

  const handleToggleActive = async (program: CoachingProgram) => {
    const nextStatus: ProgramStatus = program.status === 'active' ? 'draft' : 'active'
    try {
      const updated = await updateCoachingProgram(program.id, { status: nextStatus })
      setPrograms((prev) => prev.map((p) => (p.id === program.id ? updated : p)))
      showToast(
        `Program "${updated.title}" is now ${updated.status}.`,
        'success',
      )
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    }
  }

  const handleSaveEdit = async (event: FormEvent) => {
    event.preventDefault()
    if (!editing) return
    if (!title.trim() || !description.trim() || !learningGoal.trim() || !evaluationCriteria.trim()) {
      showToast('All text fields are required.', 'error')
      return
    }
    if (durationDays < 1) {
      showToast('Duration must be at least 1 day.', 'error')
      return
    }

    setSaving(true)
    try {
      const updated = await updateCoachingProgram(editing.id, {
        title: title.trim(),
        description: description.trim(),
        learning_goal: learningGoal.trim(),
        evaluation_criteria: evaluationCriteria.trim(),
        duration_days: Number(durationDays),
        difficulty_level: difficultyLevel,
        status,
      })
      setPrograms((prev) => prev.map((p) => (p.id === editing.id ? updated : p)))
      setEditing(null)
      showToast('Coaching program updated successfully.', 'success')
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleConfirmDelete = async () => {
    if (!deletingTarget) return
    setDeleting(true)
    try {
      await deleteCoachingProgram(deletingTarget.id)
      setPrograms((prev) => prev.filter((p) => p.id !== deletingTarget.id))
      showToast(`Deleted "${deletingTarget.title}".`, 'success')
      setDeletingTarget(null)
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <DashboardLayout
      title="Program Management"
      subtitle="Edit coaching programs, toggle active status, and inspect learner performance."
    >
      <div className="space-y-5">
        {/* Toolbar */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2 flex-wrap">
            {(['all', 'active', 'draft', 'archived'] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setStatusFilter(tab)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-medium capitalize transition-colors cursor-pointer ${
                  statusFilter === tab
                    ? 'bg-slate-900 text-white'
                    : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          <Link
            to="/mentor/programs/new"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 transition-colors"
          >
            <PlusCircle className="h-4 w-4" />
            <span>New Program</span>
          </Link>
        </div>

        {/* Table */}
        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-14 w-full rounded-xl" />
            <Skeleton className="h-14 w-full rounded-xl" />
            <Skeleton className="h-14 w-full rounded-xl" />
          </div>
        ) : programs.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title="No coaching programs found"
            description="Create a coaching program to define learning goals, evaluation criteria, and activities."
            action={
              <Link
                to="/mentor/programs/new"
                className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Create Coaching Program
              </Link>
            }
          />
        ) : (
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-5 py-3.5">Program</th>
                    <th className="px-5 py-3.5">Difficulty</th>
                    <th className="px-5 py-3.5">Duration</th>
                    <th className="px-5 py-3.5">Status</th>
                    <th className="px-5 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {programs.map((program) => {
                    const statusBadge = {
                      active: 'bg-emerald-50 text-emerald-700 border-emerald-200',
                      draft: 'bg-amber-50 text-amber-700 border-amber-200',
                      archived: 'bg-slate-100 text-slate-600 border-slate-200',
                    }[program.status]

                    return (
                      <tr key={program.id} className="hover:bg-slate-50/70">
                        <td className="px-5 py-4">
                          <Link
                            to={`/mentor/programs/${program.id}`}
                            className="font-semibold text-slate-900 hover:text-indigo-600"
                          >
                            {program.title}
                          </Link>
                          <p className="mt-0.5 line-clamp-1 max-w-md text-xs text-slate-500">
                            {program.learning_goal}
                          </p>
                        </td>
                        <td className="px-5 py-4 capitalize text-slate-600">
                          {program.difficulty_level}
                        </td>
                        <td className="px-5 py-4 text-slate-600">
                          {program.duration_days} days
                        </td>
                        <td className="px-5 py-4">
                          <span
                            className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${statusBadge}`}
                          >
                            {program.status}
                          </span>
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex items-center justify-end gap-2">
                            <Link
                              to={`/mentor/programs/${program.id}`}
                              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                            >
                              <Eye className="h-3.5 w-3.5" />
                              <span>Details</span>
                            </Link>
                            <button
                              type="button"
                              onClick={() => openEditModal(program)}
                              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
                            >
                              <Edit3 className="h-3.5 w-3.5" />
                              <span>Edit</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => void handleToggleActive(program)}
                              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium cursor-pointer ${
                                program.status === 'active'
                                  ? 'border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100'
                                  : 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                              }`}
                            >
                              <Power className="h-3.5 w-3.5" />
                              <span>
                                {program.status === 'active' ? 'Deactivate' : 'Activate'}
                              </span>
                            </button>
                            <button
                              type="button"
                              onClick={() => setDeletingTarget(program)}
                              className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 cursor-pointer"
                              aria-label={`Delete ${program.title}`}
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* Edit Modal */}
      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <div className="w-full max-w-xl rounded-2xl bg-white p-6 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h2 className="text-lg font-semibold text-slate-900">Edit Coaching Program</h2>
              <button
                type="button"
                onClick={() => setEditing(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                aria-label="Close modal"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Program Title</label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Description</label>
                <textarea
                  required
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Learning Goal</label>
                <textarea
                  required
                  rows={2}
                  value={learningGoal}
                  onChange={(e) => setLearningGoal(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Evaluation Criteria
                </label>
                <textarea
                  required
                  rows={2}
                  value={evaluationCriteria}
                  onChange={(e) => setEvaluationCriteria(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Duration (Days)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={3650}
                    required
                    value={durationDays}
                    onChange={(e) => setDurationDays(Number(e.target.value))}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Difficulty Level
                  </label>
                  <select
                    value={difficultyLevel}
                    onChange={(e) => setDifficultyLevel(e.target.value as ProgramDifficulty)}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="beginner">Beginner</option>
                    <option value="intermediate">Intermediate</option>
                    <option value="advanced">Advanced</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Status</label>
                  <select
                    value={status}
                    onChange={(e) => setStatus(e.target.value as ProgramStatus)}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="draft">Draft</option>
                    <option value="active">Active</option>
                    <option value="archived">Archived</option>
                  </select>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => setEditing(null)}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                >
                  {saving ? 'Saving...' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deletingTarget)}
        title="Delete Coaching Program"
        description={`Are you sure you want to permanently delete "${deletingTarget?.title ?? ''}"? All associated activities, enrollments, and progress records will be removed.`}
        confirmLabel="Delete Program"
        loading={deleting}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setDeletingTarget(null)}
      />
    </DashboardLayout>
  )
}
