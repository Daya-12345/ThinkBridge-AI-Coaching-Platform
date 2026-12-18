import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, Sparkles } from 'lucide-react'
import { createCoachingProgram } from '../api/mentor'
import type { ProgramDifficulty, ProgramStatus } from '../api/mentor'
import { getApiErrorMessage } from '../api/client'
import { useToast } from '../context/ToastContext'
import { DashboardLayout } from '../components/layout/DashboardLayout'

interface FormErrors {
  title?: string
  description?: string
  learningGoal?: string
  evaluationCriteria?: string
  durationDays?: string
}

export function CreateProgramPage() {
  const navigate = useNavigate()
  const { showToast } = useToast()

  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [learningGoal, setLearningGoal] = useState('')
  const [evaluationCriteria, setEvaluationCriteria] = useState('')
  const [durationDays, setDurationDays] = useState('14')
  const [difficultyLevel, setDifficultyLevel] = useState<ProgramDifficulty>('intermediate')
  const [status, setStatus] = useState<ProgramStatus>('active')
  const [errors, setErrors] = useState<FormErrors>({})
  const [submitting, setSubmitting] = useState(false)

  const validate = (): boolean => {
    const nextErrors: FormErrors = {}
    if (title.trim().length < 3) {
      nextErrors.title = 'Program title must be at least 3 characters.'
    }
    if (description.trim().length < 10) {
      nextErrors.description = 'Description must be at least 10 characters.'
    }
    if (learningGoal.trim().length < 10) {
      nextErrors.learningGoal = 'Learning goal must be at least 10 characters.'
    }
    if (evaluationCriteria.trim().length < 10) {
      nextErrors.evaluationCriteria = 'Evaluation criteria must be at least 10 characters.'
    }
    const parsedDuration = Number(durationDays)
    if (!Number.isInteger(parsedDuration) || parsedDuration < 1 || parsedDuration > 3650) {
      nextErrors.durationDays = 'Duration must be a whole number between 1 and 3650 days.'
    }
    setErrors(nextErrors)
    return Object.keys(nextErrors).length === 0
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!validate()) return

    setSubmitting(true)
    try {
      const created = await createCoachingProgram({
        title: title.trim(),
        description: description.trim(),
        learning_goal: learningGoal.trim(),
        evaluation_criteria: evaluationCriteria.trim(),
        duration_days: Number(durationDays),
        difficulty_level: difficultyLevel,
        status,
      })
      showToast(`Created coaching program "${created.title}".`, 'success')
      navigate(`/mentor/programs/${created.id}`)
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <DashboardLayout
      title="Create Coaching Program"
      subtitle="Define goals, duration, difficulty, and AI evaluation criteria."
    >
      <div className="max-w-3xl space-y-5">
        <button
          type="button"
          onClick={() => navigate('/mentor/programs')}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900 cursor-pointer"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Programs</span>
        </button>

        <form
          onSubmit={handleSubmit}
          noValidate
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-5"
        >
          <div className="flex items-start gap-3 rounded-xl bg-indigo-50/70 p-4 border border-indigo-100">
            <Sparkles className="h-5 w-5 text-indigo-600 shrink-0 mt-0.5" />
            <p className="text-xs text-indigo-900 leading-relaxed">
              Your learning goal and evaluation criteria guide the AI intermediary when generating
              structured feedback for learners—with zero direct mentor–learner messaging.
            </p>
          </div>

          <div>
            <label htmlFor="program-title" className="block text-sm font-semibold text-slate-800">
              Program Title
            </label>
            <input
              id="program-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., First-Principles Systems Thinking"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
            {errors.title && <p className="mt-1 text-xs text-rose-600">{errors.title}</p>}
          </div>

          <div>
            <label
              htmlFor="program-description"
              className="block text-sm font-semibold text-slate-800"
            >
              Description
            </label>
            <textarea
              id="program-description"
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Summarize what this coaching program covers and who it is for."
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
            {errors.description && (
              <p className="mt-1 text-xs text-rose-600">{errors.description}</p>
            )}
          </div>

          <div>
            <label htmlFor="learning-goal" className="block text-sm font-semibold text-slate-800">
              Learning Goal
            </label>
            <textarea
              id="learning-goal"
              rows={2}
              value={learningGoal}
              onChange={(e) => setLearningGoal(e.target.value)}
              placeholder="What measurable thinking capability should learners build?"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
            {errors.learningGoal && (
              <p className="mt-1 text-xs text-rose-600">{errors.learningGoal}</p>
            )}
          </div>

          <div>
            <label
              htmlFor="evaluation-criteria"
              className="block text-sm font-semibold text-slate-800"
            >
              Evaluation Criteria
            </label>
            <textarea
              id="evaluation-criteria"
              rows={3}
              value={evaluationCriteria}
              onChange={(e) => setEvaluationCriteria(e.target.value)}
              placeholder="Define how the AI should score reasoning, clarity, and creativity."
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
            {errors.evaluationCriteria && (
              <p className="mt-1 text-xs text-rose-600">{errors.evaluationCriteria}</p>
            )}
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label
                htmlFor="duration-days"
                className="block text-sm font-semibold text-slate-800"
              >
                Duration (Days)
              </label>
              <input
                id="duration-days"
                type="number"
                min={1}
                max={3650}
                value={durationDays}
                onChange={(e) => setDurationDays(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
              />
              {errors.durationDays && (
                <p className="mt-1 text-xs text-rose-600">{errors.durationDays}</p>
              )}
            </div>

            <div>
              <label
                htmlFor="difficulty-level"
                className="block text-sm font-semibold text-slate-800"
              >
                Difficulty Level
              </label>
              <select
                id="difficulty-level"
                value={difficultyLevel}
                onChange={(e) => setDifficultyLevel(e.target.value as ProgramDifficulty)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>

            <div>
              <label htmlFor="program-status" className="block text-sm font-semibold text-slate-800">
                Initial Status
              </label>
              <select
                id="program-status"
                value={status}
                onChange={(e) => setStatus(e.target.value as ProgramStatus)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
              >
                <option value="active">Active</option>
                <option value="draft">Draft</option>
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-4 border-t border-slate-200">
            <button
              type="button"
              onClick={() => navigate('/mentor/programs')}
              className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
            >
              {submitting ? 'Creating...' : 'Create Program'}
            </button>
          </div>
        </form>
      </div>
    </DashboardLayout>
  )
}
