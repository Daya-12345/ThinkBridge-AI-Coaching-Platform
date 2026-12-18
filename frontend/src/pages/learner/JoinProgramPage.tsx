import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { CheckCircle2, KeyRound } from 'lucide-react'
import { joinProgramByCode } from '../../api/learner'
import type { LearnerProgramSummary } from '../../api/learner'
import { getApiErrorMessage } from '../../api/client'
import { useToast } from '../../context/ToastContext'
import { LearnerLayout } from '../../components/layout/LearnerLayout'

export function JoinProgramPage() {
  const navigate = useNavigate()
  const { showToast } = useToast()
  const [code, setCode] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [joinedProgram, setJoinedProgram] = useState<LearnerProgramSummary | null>(null)

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    const trimmed = code.trim()
    if (trimmed.length < 4) {
      setError('Please enter a valid invitation code (e.g., TB-A1B2C3).')
      return
    }

    setError(null)
    setSubmitting(true)
    try {
      const program = await joinProgramByCode(trimmed)
      setJoinedProgram(program)
      showToast(`Joined "${program.title}"!`, 'success')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <LearnerLayout
      title="Join Program"
      subtitle="Enter a coaching program invitation code to enroll."
    >
      <div className="max-w-xl space-y-5">
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
              <KeyRound className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">Program Invitation Code</h2>
              <p className="text-xs text-slate-500">
                Codes look like <code className="font-mono">TB-XXXXXX</code> and are validated
                against active programs.
              </p>
            </div>
          </div>

          <div>
            <label htmlFor="invite-code" className="block text-xs font-semibold text-slate-700">
              Invitation Code
            </label>
            <input
              id="invite-code"
              type="text"
              required
              value={code}
              onChange={(e) => setCode(e.target.value.toUpperCase())}
              placeholder="TB-A1B2C3"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm uppercase tracking-wider focus:border-emerald-500 focus:outline-none"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-xl bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-emerald-600 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60 cursor-pointer"
          >
            {submitting ? 'Validating code...' : 'Join Coaching Program'}
          </button>
        </form>

        {joinedProgram && (
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 space-y-3">
            <div className="flex items-center gap-2 text-emerald-800 font-semibold text-sm">
              <CheckCircle2 className="h-5 w-5" />
              <span>Successfully enrolled in {joinedProgram.title}</span>
            </div>
            <p className="text-xs text-emerald-900">{joinedProgram.learning_goal}</p>
            <button
              type="button"
              onClick={() => navigate('/learner/activities')}
              className="rounded-xl bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800 cursor-pointer"
            >
              Start My Activities →
            </button>
          </div>
        )}
      </div>
    </LearnerLayout>
  )
}
