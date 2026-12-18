import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  Award,
  CheckCircle2,
  ClipboardList,
  Copy,
  FileText,
  Plus,
  Sparkles,
  Trash2,
  UserPlus,
  Users,
} from 'lucide-react'
import {
  createProgramActivity,
  enrollLearnerByEmail,
  fetchActivitySubmissions,
  fetchProgramDetails,
  generateProgramActivities,
  saveGeneratedActivities,
} from '../api/mentor'
import type {
  GeneratedActivityItem,
  LearnerSubmissionItem,
  ProgramDetailsData,
  ProgramDifficulty,
} from '../api/mentor'
import { getApiErrorMessage } from '../api/client'
import { useToast } from '../context/ToastContext'
import { DashboardLayout } from '../components/layout/DashboardLayout'
import { DashboardSkeleton } from '../components/ui/Skeleton'
import { EmptyState } from '../components/ui/EmptyState'

export function ProgramDetailsPage() {
  const { programId } = useParams<{ programId: string }>()
  const numericId = Number(programId)
  const { showToast } = useToast()

  const [details, setDetails] = useState<ProgramDetailsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Enroll learner state
  const [learnerEmail, setLearnerEmail] = useState('')
  const [enrolling, setEnrolling] = useState(false)

  // Add activity state
  const [showActivityForm, setShowActivityForm] = useState(false)
  const [actTitle, setActTitle] = useState('')
  const [actInstructions, setActInstructions] = useState('')
  const [actType, setActType] = useState('reflection')
  const [actDifficulty, setActDifficulty] = useState<ProgramDifficulty>('intermediate')
  const [addingActivity, setAddingActivity] = useState(false)

  // AI Activity Generation state
  const [numToGenerate, setNumToGenerate] = useState(3)
  const [generatingAI, setGeneratingAI] = useState(false)
  const [savingGenerated, setSavingGenerated] = useState(false)
  const [generatedPreview, setGeneratedPreview] = useState<GeneratedActivityItem[]>([])
  const [generatedIsDemo, setGeneratedIsDemo] = useState(false)
  const [generatedDemoLabel, setGeneratedDemoLabel] = useState<string | null>(null)

  // Activity submissions viewer state
  const [submissionsMap, setSubmissionsMap] = useState<Record<number, LearnerSubmissionItem[]>>({})
  const [openSubmissionsId, setOpenSubmissionsId] = useState<number | null>(null)
  const [loadingSubsId, setLoadingSubsId] = useState<number | null>(null)

  const loadDetails = useCallback(async () => {
    if (!Number.isInteger(numericId) || numericId <= 0) {
      setError('Invalid program ID.')
      setLoading(false)
      return
    }
    setLoading(true)
    try {
      const res = await fetchProgramDetails(numericId)
      setDetails(res)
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
    void loadDetails()
  }, [loadDetails])

  const handleEnroll = async (event: FormEvent) => {
    event.preventDefault()
    if (!learnerEmail.trim()) {
      showToast('Please enter a learner email address.', 'error')
      return
    }
    setEnrolling(true)
    try {
      await enrollLearnerByEmail(numericId, learnerEmail.trim())
      setLearnerEmail('')
      showToast('Learner enrolled successfully.', 'success')
      await loadDetails()
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setEnrolling(false)
    }
  }

  const handleAddActivity = async (event: FormEvent) => {
    event.preventDefault()
    if (!details) return
    if (!actTitle.trim() || !actInstructions.trim()) {
      showToast('Activity title and instructions are required.', 'error')
      return
    }
    const nextSequence =
      details.activities.length > 0
        ? Math.max(...details.activities.map((a) => a.sequence_number)) + 1
        : 1

    setAddingActivity(true)
    try {
      await createProgramActivity({
        program_id: numericId,
        title: actTitle.trim(),
        instructions: actInstructions.trim(),
        activity_type: actType,
        difficulty: actDifficulty,
        sequence_number: nextSequence,
      })
      setActTitle('')
      setActInstructions('')
      setShowActivityForm(false)
      showToast('Activity added to program.', 'success')
      await loadDetails()
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setAddingActivity(false)
    }
  }

  const handleGenerateAI = async () => {
    if (!details) return
    setGeneratingAI(true)
    try {
      const res = await generateProgramActivities(numericId, {
        program_title: details.program.title,
        description: details.program.description,
        learning_goal: details.program.learning_goal,
        mentor_instructions: details.program.description,
        evaluation_criteria: details.program.evaluation_criteria,
        difficulty_level: details.program.difficulty_level,
        duration_days: details.program.duration_days,
        num_activities: numToGenerate,
      })
      setGeneratedPreview(res.activities)
      setGeneratedIsDemo(res.is_demo)
      setGeneratedDemoLabel(res.demo_label)
      showToast(
        res.is_demo
          ? 'Generated demo activities for review.'
          : 'Generated coaching activities with Groq AI!',
        'success',
      )
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setGeneratingAI(false)
    }
  }

  const handleSaveGenerated = async () => {
    if (generatedPreview.length === 0) return
    setSavingGenerated(true)
    try {
      await saveGeneratedActivities(numericId, generatedPreview)
      setGeneratedPreview([])
      showToast('Saved AI-generated activities to program.', 'success')
      await loadDetails()
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setSavingGenerated(false)
    }
  }

  const handleCopyInvite = async (code: string) => {
    try {
      await navigator.clipboard.writeText(code)
      showToast(`Copied invitation code ${code}`, 'success')
    } catch {
      showToast(`Invitation code: ${code}`, 'info')
    }
  }

  const handleToggleSubmissions = async (activityId: number) => {
    if (openSubmissionsId === activityId) {
      setOpenSubmissionsId(null)
      return
    }
    setOpenSubmissionsId(activityId)
    if (submissionsMap[activityId]) return
    setLoadingSubsId(activityId)
    try {
      const items = await fetchActivitySubmissions(activityId)
      setSubmissionsMap((prev) => ({ ...prev, [activityId]: items }))
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error')
    } finally {
      setLoadingSubsId(null)
    }
  }

  return (
    <DashboardLayout
      title={details?.program.title ?? 'Program Details'}
      subtitle="Program overview, assigned activities, and learner performance."
    >
      {loading ? (
        <DashboardSkeleton />
      ) : error || !details ? (
        <div className="space-y-4">
          <Link
            to="/mentor/programs"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Programs</span>
          </Link>
          <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
            <p className="font-semibold">Unable to load program details</p>
            <p className="mt-1 text-sm">{error ?? 'Program not found.'}</p>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Link
              to="/mentor/programs"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Programs</span>
            </Link>
            <Link
              to={`/mentor/progress?programId=${details.program.id}`}
              className="text-sm font-semibold text-indigo-600 hover:text-indigo-700"
            >
              View AI Progress Summaries →
            </Link>
          </div>

          {/* Program Header & Stats */}
          <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2 space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-indigo-700">
                  {details.program.difficulty_level}
                </span>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                  {details.program.duration_days} days
                </span>
                <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-emerald-700">
                  {details.program.status}
                </span>
                <button
                  type="button"
                  onClick={() => void handleCopyInvite(details.program.invitation_code)}
                  className="inline-flex items-center gap-1.5 rounded-full bg-slate-900 px-3 py-0.5 font-mono text-xs font-semibold text-white hover:bg-slate-700 cursor-pointer"
                  title="Copy invitation code"
                >
                  <span>Invite: {details.program.invitation_code}</span>
                  <Copy className="h-3 w-3" />
                </button>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">
                {details.program.description}
              </p>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 pt-2 border-t border-slate-100">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Learning Goal
                  </h3>
                  <p className="mt-1 text-sm text-slate-800">{details.program.learning_goal}</p>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Evaluation Criteria
                  </h3>
                  <p className="mt-1 text-sm text-slate-800">
                    {details.program.evaluation_criteria}
                  </p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4">
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-500">
                    Program Completion
                  </span>
                  <CheckCircle2 className="h-4 w-4 text-indigo-600" />
                </div>
                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {details.overall_completion_percentage.toFixed(1)}%
                </p>
                <div className="mt-3 h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-indigo-600"
                    style={{ width: `${Math.min(details.overall_completion_percentage, 100)}%` }}
                  />
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-500">
                    Average Learner Score
                  </span>
                  <Award className="h-4 w-4 text-emerald-600" />
                </div>
                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {details.average_score !== null ? `${details.average_score.toFixed(1)} / 10` : '—'}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {details.enrolled_learners.length} enrolled{' '}
                  {details.enrolled_learners.length === 1 ? 'learner' : 'learners'}
                </p>
              </div>
            </div>
          </section>

          {/* Assigned Activities */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Assigned Activities</h2>
                <p className="text-xs text-slate-500">
                  Structured activities completed by enrolled learners
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Number of activities to generate"
                  value={numToGenerate}
                  onChange={(e) => setNumToGenerate(Number(e.target.value))}
                  className="rounded-xl border border-slate-300 px-2.5 py-2 text-xs font-medium"
                >
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n} value={n}>
                      {n} {n === 1 ? 'Activity' : 'Activities'}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={generatingAI}
                  onClick={() => void handleGenerateAI()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>{generatingAI ? 'Generating...' : 'Generate Activities'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setShowActivityForm((prev) => !prev)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span>{showActivityForm ? 'Cancel' : 'Add Activity'}</span>
                </button>
              </div>
            </div>

            {generatedPreview.length > 0 && (
              <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-indigo-600" />
                    <h3 className="text-sm font-semibold text-indigo-950">
                      Review Generated Activities ({generatedPreview.length})
                    </h3>
                    {generatedIsDemo && (
                      <span className="rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                        {generatedDemoLabel ?? 'Demo AI Response'}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setGeneratedPreview([])}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
                    >
                      Discard
                    </button>
                    <button
                      type="button"
                      disabled={savingGenerated}
                      onClick={() => void handleSaveGenerated()}
                      className="rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                    >
                      {savingGenerated ? 'Saving...' : 'Save Activities'}
                    </button>
                  </div>
                </div>

                <div className="space-y-2.5">
                  {generatedPreview.map((item, idx) => (
                    <div
                      key={`${item.title}-${idx}`}
                      className="rounded-xl border border-indigo-100 bg-white p-3.5 flex items-start justify-between gap-3"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-indigo-700">#{idx + 1}</span>
                          <span className="text-sm font-semibold text-slate-900">{item.title}</span>
                          <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700">
                            {item.difficulty}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600">{item.problem_statement}</p>
                        <p className="text-[11px] text-slate-500">
                          Format: {item.expected_response_format}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() =>
                          setGeneratedPreview((prev) => prev.filter((_, i) => i !== idx))
                        }
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                        aria-label="Remove generated activity"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {showActivityForm && (
              <form
                onSubmit={handleAddActivity}
                className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3"
              >
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-semibold text-slate-700">
                      Activity Title
                    </label>
                    <input
                      type="text"
                      required
                      value={actTitle}
                      onChange={(e) => setActTitle(e.target.value)}
                      placeholder="e.g., Assumption Mapping"
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">
                      Difficulty
                    </label>
                    <select
                      value={actDifficulty}
                      onChange={(e) => setActDifficulty(e.target.value as ProgramDifficulty)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                    >
                      <option value="beginner">Beginner</option>
                      <option value="intermediate">Intermediate</option>
                      <option value="advanced">Advanced</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Type</label>
                  <input
                    type="text"
                    required
                    value={actType}
                    onChange={(e) => setActType(e.target.value)}
                    placeholder="reflection, case_study, exercise"
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Instructions
                  </label>
                  <textarea
                    required
                    rows={2}
                    value={actInstructions}
                    onChange={(e) => setActInstructions(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={addingActivity}
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                  >
                    {addingActivity ? 'Adding...' : 'Save Activity'}
                  </button>
                </div>
              </form>
            )}

            {details.activities.length === 0 ? (
              <EmptyState
                icon={ClipboardList}
                title="No activities assigned yet"
                description="Add structured learning activities for enrolled learners to complete."
              />
            ) : (
              <div className="divide-y divide-slate-100">
                {details.activities.map((act) => {
                  const isSubsOpen = openSubmissionsId === act.id
                  const subs = submissionsMap[act.id] ?? []
                  return (
                    <div key={act.id} className="py-3.5 space-y-2.5">
                      <div className="flex items-start justify-between gap-4">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-indigo-50 text-xs font-bold text-indigo-700">
                              {act.sequence_number}
                            </span>
                            <h3 className="text-sm font-semibold text-slate-900">{act.title}</h3>
                          </div>
                          <p className="mt-1 text-xs text-slate-600">{act.instructions}</p>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                            {act.activity_type}
                          </span>
                          <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-xs capitalize text-indigo-700">
                            {act.difficulty}
                          </span>
                          <button
                            type="button"
                            onClick={() => void handleToggleSubmissions(act.id)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
                          >
                            <FileText className="h-3.5 w-3.5" />
                            <span>{isSubsOpen ? 'Hide Submissions' : 'Submissions'}</span>
                          </button>
                        </div>
                      </div>

                      {isSubsOpen && (
                        <div className="ml-8 rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2">
                          {loadingSubsId === act.id ? (
                            <p className="text-xs text-slate-500">Loading learner submissions...</p>
                          ) : subs.length === 0 ? (
                            <p className="text-xs text-slate-500">
                              No learner submissions for this activity yet.
                            </p>
                          ) : (
                            subs.map((sub) => {
                              const learnerInfo = details.enrolled_learners.find(
                                (l) => l.learner_id === sub.learner_id,
                              )
                              return (
                                <div
                                  key={sub.id}
                                  className="rounded-lg border border-slate-200 bg-white p-3 text-xs space-y-1"
                                >
                                  <div className="flex items-center justify-between text-slate-500">
                                    <span className="font-semibold text-slate-800">
                                      {learnerInfo?.learner_name ?? `Learner #${sub.learner_id}`}
                                    </span>
                                    <span>{new Date(sub.submitted_at).toLocaleString()}</span>
                                  </div>
                                  <p className="text-slate-700 whitespace-pre-line">{sub.answer}</p>
                                </div>
                              )
                            })
                          )}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </section>

          {/* Enrolled Learners & Performance */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Enrolled Learners & Performance
                </h2>
                <p className="text-xs text-slate-500">
                  Completion and AI-evaluated scores per enrolled learner
                </p>
              </div>

              <form onSubmit={handleEnroll} className="flex items-center gap-2">
                <input
                  type="email"
                  required
                  value={learnerEmail}
                  onChange={(e) => setLearnerEmail(e.target.value)}
                  placeholder="learner@thinkbridge.demo"
                  className="rounded-xl border border-slate-300 px-3 py-1.5 text-xs focus:border-indigo-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={enrolling}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
                >
                  <UserPlus className="h-3.5 w-3.5" />
                  <span>{enrolling ? 'Enrolling...' : 'Enroll'}</span>
                </button>
              </form>
            </div>

            {details.enrolled_learners.length === 0 ? (
              <EmptyState
                icon={Users}
                title="No learners enrolled yet"
                description="Enroll a learner by email above to begin tracking their progress."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Learner</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Activities</th>
                      <th className="px-4 py-3">Completion</th>
                      <th className="px-4 py-3">Avg Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {details.enrolled_learners.map((learner) => (
                      <tr key={learner.learner_id}>
                        <td className="px-4 py-3">
                          <p className="font-semibold text-slate-900">{learner.learner_name}</p>
                          <p className="text-xs text-slate-500">{learner.learner_email}</p>
                        </td>
                        <td className="px-4 py-3 capitalize text-slate-600">
                          {learner.enrollment_status}
                        </td>
                        <td className="px-4 py-3 text-slate-700">
                          {learner.activities_completed} / {learner.total_activities}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-2">
                            <div className="h-2 w-24 rounded-full bg-slate-100 overflow-hidden">
                              <div
                                className="h-full rounded-full bg-indigo-600"
                                style={{
                                  width: `${Math.min(learner.completion_percentage, 100)}%`,
                                }}
                              />
                            </div>
                            <span className="text-xs font-medium text-slate-700">
                              {learner.completion_percentage.toFixed(1)}%
                            </span>
                          </div>
                        </td>
                        <td className="px-4 py-3 font-semibold text-slate-900">
                          {learner.average_score !== null
                            ? `${learner.average_score.toFixed(1)} / 10`
                            : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </DashboardLayout>
  )
}
