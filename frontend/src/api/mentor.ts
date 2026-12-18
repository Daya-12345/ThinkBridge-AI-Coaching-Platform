import { apiClient } from './client'

export type ProgramStatus = 'draft' | 'active' | 'archived'
export type ProgramDifficulty = 'beginner' | 'intermediate' | 'advanced'
export type TrendLabel = 'improving' | 'steady' | 'needs_attention' | 'insufficient_data'

export interface CoachingProgram {
  id: number
  mentor_id: number
  title: string
  description: string
  learning_goal: string
  evaluation_criteria: string
  duration_days: number
  difficulty_level: ProgramDifficulty
  invitation_code: string
  status: ProgramStatus
  created_at: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  skip: number
  limit: number
}

export interface CreateProgramPayload {
  title: string
  description: string
  learning_goal: string
  evaluation_criteria: string
  duration_days: number
  difficulty_level: ProgramDifficulty
  status: ProgramStatus
}

export interface UpdateProgramPayload {
  title?: string
  description?: string
  learning_goal?: string
  evaluation_criteria?: string
  duration_days?: number
  difficulty_level?: ProgramDifficulty
  status?: ProgramStatus
}

export interface RecentActivityItem {
  event_type: 'submission' | 'enrollment' | 'evaluation'
  title: string
  subtitle: string
  program_id: number
  program_title: string
  learner_name: string
  score: number | null
  timestamp: string
}

export interface ProgramProgressOverviewItem {
  program_id: number
  program_title: string
  enrolled_learners: number
  completion_percentage: number
  average_score: number | null
}

export interface MentorDashboardData {
  total_programs: number
  active_programs: number
  total_enrolled_learners: number
  average_learner_progress: number
  average_score: number | null
  recent_activity: RecentActivityItem[]
  progress_overview: ProgramProgressOverviewItem[]
}

export interface Activity {
  id: number
  program_id: number
  title: string
  instructions: string
  activity_type: string
  difficulty: ProgramDifficulty
  sequence_number: number
  created_at: string
}

export interface ProgramLearnerPerformance {
  learner_id: number
  learner_name: string
  learner_email: string
  enrollment_status: string
  joined_at: string
  activities_completed: number
  total_activities: number
  completion_percentage: number
  average_score: number | null
}

export interface ProgramDetailsData {
  program: CoachingProgram
  activities: Activity[]
  enrolled_learners: ProgramLearnerPerformance[]
  overall_completion_percentage: number
  average_score: number | null
}

export interface ScoreHistoryPoint {
  activity_id: number
  activity_title: string
  score: number
  recorded_at: string
}

export interface LearnerProgressReport {
  learner_id: number
  learner_name: string
  learner_email: string
  program_id: number
  program_title: string
  activities_completed: number
  total_activities: number
  completion_percentage: number
  average_score: number | null
  improvement_trend: TrendLabel
  score_history: ScoreHistoryPoint[]
  strengths: string[]
  improvement_areas: string[]
  ai_summary: string
}

export interface CreateActivityPayload {
  program_id: number
  title: string
  instructions: string
  activity_type: string
  difficulty: ProgramDifficulty
  sequence_number: number
}

export async function fetchMentorDashboard(): Promise<MentorDashboardData> {
  const { data } = await apiClient.get<MentorDashboardData>('/mentor/dashboard')
  return data
}

export async function fetchMentorPrograms(
  skip = 0,
  limit = 50,
  status?: ProgramStatus,
): Promise<PaginatedResponse<CoachingProgram>> {
  const { data } = await apiClient.get<PaginatedResponse<CoachingProgram>>('/programs', {
    params: { skip, limit, ...(status ? { status } : {}) },
  })
  return data
}

export async function createCoachingProgram(
  payload: CreateProgramPayload,
): Promise<CoachingProgram> {
  const { data } = await apiClient.post<CoachingProgram>('/programs', payload)
  return data
}

export async function updateCoachingProgram(
  programId: number,
  payload: UpdateProgramPayload,
): Promise<CoachingProgram> {
  const { data } = await apiClient.patch<CoachingProgram>(`/programs/${programId}`, payload)
  return data
}

export async function deleteCoachingProgram(programId: number): Promise<void> {
  await apiClient.delete(`/programs/${programId}`)
}

export async function fetchProgramDetails(programId: number): Promise<ProgramDetailsData> {
  const { data } = await apiClient.get<ProgramDetailsData>(`/mentor/programs/${programId}/details`)
  return data
}

export async function createProgramActivity(payload: CreateActivityPayload): Promise<Activity> {
  const { data } = await apiClient.post<Activity>('/activities', payload)
  return data
}

export async function enrollLearnerByEmail(programId: number, email: string): Promise<void> {
  await apiClient.post(`/mentor/programs/${programId}/enroll`, { email })
}

export async function fetchLearnersProgress(programId?: number): Promise<LearnerProgressReport[]> {
  const { data } = await apiClient.get<LearnerProgressReport[]>('/mentor/learners/progress', {
    params: programId ? { program_id: programId } : undefined,
  })
  return data
}

export interface GeneratedActivityItem {
  title: string
  description: string
  problem_statement: string
  instructions: string
  expected_response_format: string
  difficulty: 'Beginner' | 'Intermediate' | 'Advanced'
  evaluation_criteria: string[]
}

export interface GenerateActivitiesPayload {
  program_title: string
  description: string
  learning_goal: string
  mentor_instructions: string
  evaluation_criteria: string
  difficulty_level: string
  duration_days: number
  num_activities: number
}

export interface GenerateActivitiesResponse {
  ai_mode: 'groq' | 'mock'
  is_demo: boolean
  demo_label: string | null
  activities: GeneratedActivityItem[]
}

export interface AIProgressSummaryResponse {
  learner_id: number
  program_id: number
  assessments_count: number
  overall_progress: string
  strengths: string[]
  improvement_areas: string[]
  improvement_trend: 'Improving' | 'Stable' | 'Declining' | 'Insufficient Data'
  recommended_focus: string[]
  mentor_summary: string
  ai_mode: 'groq' | 'mock'
  is_demo: boolean
  demo_label: string | null
}

export async function generateProgramActivities(
  programId: number,
  payload: GenerateActivitiesPayload,
): Promise<GenerateActivitiesResponse> {
  const { data } = await apiClient.post<GenerateActivitiesResponse>(
    `/mentor/programs/${programId}/activities/generate`,
    payload,
  )
  return data
}

export async function saveGeneratedActivities(
  programId: number,
  activities: GeneratedActivityItem[],
): Promise<Activity[]> {
  const { data } = await apiClient.post<Activity[]>(
    `/mentor/programs/${programId}/activities/save-generated`,
    { activities },
  )
  return data
}

export async function generateLearnerAISummary(
  programId: number,
  learnerId: number,
): Promise<AIProgressSummaryResponse> {
  const { data } = await apiClient.post<AIProgressSummaryResponse>(
    `/mentor/programs/${programId}/learners/${learnerId}/ai-summary`,
  )
  return data
}

export interface CriteriaAverageItem {
  criterion: string
  average_score: number
}

export interface MentorScorePoint {
  activity_title: string
  learner_name: string
  score: number
  recorded_at: string
}

export interface ProgramPerformanceSummary {
  program_id: number
  program_title: string
  enrolled_learners: number
  total_activities: number
  completion_rate: number
  average_score: number | null
}

export interface MentorAnalyticsData {
  total_enrolled_learners: number
  activity_completion_rate: number
  average_evaluation_score: number | null
  criteria_breakdown: CriteriaAverageItem[]
  score_progression: MentorScorePoint[]
  program_performance: ProgramPerformanceSummary[]
  learner_progress: LearnerProgressReport[]
}

export async function fetchMentorAnalytics(programId?: number): Promise<MentorAnalyticsData> {
  const { data } = await apiClient.get<MentorAnalyticsData>('/mentor/analytics', {
    params: programId ? { program_id: programId } : undefined,
  })
  return data
}

export interface LearnerSubmissionItem {
  id: number
  activity_id: number
  learner_id: number
  answer: string
  submitted_at: string
}

export async function fetchActivitySubmissions(
  activityId: number,
): Promise<LearnerSubmissionItem[]> {
  const { data } = await apiClient.get<PaginatedResponse<LearnerSubmissionItem>>('/responses', {
    params: { activity_id: activityId, skip: 0, limit: 50 },
  })
  return data.items
}
