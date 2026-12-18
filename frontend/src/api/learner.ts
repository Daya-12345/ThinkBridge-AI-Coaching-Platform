import { apiClient } from './client'
import type { CriteriaAverageItem, ProgramDifficulty, ScoreHistoryPoint } from './mentor'

export interface LearnerProgramSummary {
  id: number
  title: string
  description: string
  learning_goal: string
  duration_days: number
  difficulty_level: ProgramDifficulty
}

export interface LearnerActivityItem {
  id: number
  program_id: number
  program_title: string
  title: string
  instructions: string
  activity_type: string
  difficulty: ProgramDifficulty
  sequence_number: number
  due_date: string | null
  is_completed: boolean
  response_id: number | null
  evaluation_id: number | null
  score: number | null
}

export interface RecentFeedbackItem {
  evaluation_id: number
  activity_id: number
  activity_title: string
  program_title: string
  total_score: number
  feedback: string
  created_at: string
}

export interface LearnerHomeData {
  active_program: LearnerProgramSummary | null
  enrolled_programs_count: number
  assigned_activities_count: number
  completed_activities_count: number
  average_score: number | null
  recent_feedback: RecentFeedbackItem[]
  progress_chart: ScoreHistoryPoint[]
}

export interface LearnerFeedbackDetail {
  evaluation_id: number
  response_id: number
  activity_id: number
  activity_title: string
  program_title: string
  reasoning_score: number
  clarity_score: number
  creativity_score: number
  total_score: number
  strengths: string
  improvement_areas: string
  evidence: string[]
  actionable_suggestions: string[]
  suggested_next_step: string
  feedback: string
  submitted_answer: string
  ai_mode: 'groq' | 'mock'
  is_demo: boolean
  demo_label: string | null
  created_at: string
}

export interface LearnerResponseRecord {
  id: number
  activity_id: number
  learner_id: number
  answer: string
  submitted_at: string
}

export interface LearnerActivityWorkspaceData {
  activity: LearnerActivityItem
  response: LearnerResponseRecord | null
  evaluation: LearnerFeedbackDetail | null
}

export interface SubmitActivityResult {
  message: string
  response: LearnerResponseRecord
  evaluation: LearnerFeedbackDetail
}

export interface LearnerProgressData {
  completed_activities_count: number
  total_activities_count: number
  average_score: number | null
  score_history: ScoreHistoryPoint[]
  improvement_areas: string[]
  completed_activities: LearnerActivityItem[]
}

export async function fetchLearnerHome(): Promise<LearnerHomeData> {
  const { data } = await apiClient.get<LearnerHomeData>('/learner/home')
  return data
}

export async function joinProgramByCode(invitationCode: string): Promise<LearnerProgramSummary> {
  const { data } = await apiClient.post<LearnerProgramSummary>('/learner/programs/join', {
    invitation_code: invitationCode,
  })
  return data
}

export async function fetchLearnerActivities(): Promise<LearnerActivityItem[]> {
  const { data } = await apiClient.get<LearnerActivityItem[]>('/learner/activities')
  return data
}

export async function fetchLearnerWorkspace(
  activityId: number,
): Promise<LearnerActivityWorkspaceData> {
  const { data } = await apiClient.get<LearnerActivityWorkspaceData>(
    `/learner/activities/${activityId}`,
  )
  return data
}

export async function submitLearnerActivity(
  activityId: number,
  answer: string,
): Promise<SubmitActivityResult> {
  const { data } = await apiClient.post<SubmitActivityResult>(
    `/learner/activities/${activityId}/submit`,
    { answer },
  )
  return data
}

export async function fetchLearnerEvaluation(
  evaluationId: number,
): Promise<LearnerFeedbackDetail> {
  const { data } = await apiClient.get<LearnerFeedbackDetail>(
    `/learner/evaluations/${evaluationId}`,
  )
  return data
}

export async function fetchLearnerProgress(): Promise<LearnerProgressData> {
  const { data } = await apiClient.get<LearnerProgressData>('/learner/progress')
  return data
}

export interface LearnerAnalyticsData {
  has_submissions: boolean
  activities_completed: number
  activities_remaining: number
  total_activities: number
  completion_rate: number
  average_score: number | null
  improvement_over_time: string
  score_delta: number | null
  score_history: ScoreHistoryPoint[]
  criteria_performance: CriteriaAverageItem[]
  improvement_areas: string[]
  personal_recommendations: string[]
  completed_activities: LearnerActivityItem[]
}

export async function fetchLearnerAnalytics(): Promise<LearnerAnalyticsData> {
  const { data } = await apiClient.get<LearnerAnalyticsData>('/learner/analytics')
  return data
}
