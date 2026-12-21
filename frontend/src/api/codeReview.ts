import request from '@/infrastructure/request'

export interface CodeReviewCiResult {
  name: string
  status: 'queued' | 'in_progress' | 'completed'
  conclusion: string | null
  details_url: string | null
}

export interface CodeReviewTask extends Record<string, unknown> {
  id: number
  task_id: string
  repository: string
  pull_request_number: number
  commit_sha: string
  commit_message: string
  ci_results: CodeReviewCiResult[]
  status: string
  created_time: string
}

export interface CodeReviewSuggestion {
  rule: string
  problem_and_impact: string
  code_location: string
  evidence: string
  recommendation: string
  handling_level: 'blocking' | 'advisory'
  conclusion: 'supported' | 'needs_human_verification'
  dimension?: CodeReviewDimension | null
}

export type CodeReviewDimension =
  'frontend_code' | 'backend_code' | 'frontend_security' | 'backend_security'

export interface CodeReviewReport {
  commit_sha: string
  suggestions?: CodeReviewSuggestion[]
  reviewed_files?: Array<{ path: string; line_ranges?: Array<Record<string, string>> }>
  skipped_files?: Array<{ path: string; reason: string }>
  unreviewed_files?: Array<{
    path: string
    reason: string
    line_ranges?: Array<Record<string, string>>
  }>
}

export interface CodeReviewToolCall {
  tool?: string
  query?: string
  matched_paths?: string[]
  succeeded?: boolean
  result?: string
  duration_ms?: number
  [key: string]: unknown
}

export interface CodeReviewBatchFile {
  path: string
  old_lines: string
  new_lines: string
}

export interface CodeReviewBatchExecution {
  batch_number: number
  dimension?: CodeReviewDimension | null
  side: 'frontend' | 'backend' | 'mixed'
  files: CodeReviewBatchFile[]
  estimated_input_tokens: number
  status: 'not_started' | 'running' | 'completed' | 'failed' | 'skipped'
  duration_ms: number | null
  error: string | null
}

export interface CodeReviewAttempt {
  attempt_number: number
  status: string
  model: string
  instruction_version: string
  tool_calls: CodeReviewToolCall[]
  batch_executions?: CodeReviewBatchExecution[]
  failure_reason: string | null
  started_time: string
  finished_time: string | null
  duration_ms: number | null
}

export interface CodeReviewUsage {
  input_tokens: number | null
  output_tokens: number | null
  cache_read_tokens: number | null
  cache_write_tokens: number | null
  model_duration_ms: number | null
}

export interface CodeReviewTaskDetail extends CodeReviewTask {
  report: CodeReviewReport | null
  failure_reason: string | null
  started_time: string | null
  finished_time: string | null
  duration_ms: number | null
  attempts: CodeReviewAttempt[]
  usage: CodeReviewUsage
}

export interface CodeReviewTaskPage {
  items: CodeReviewTask[]
  total: number
  page: number
  size: number
  total_pages: number
}

export interface DispatchCodeReviewTaskResult {
  task_id: string
  dispatched: boolean
}

export interface LocalStagedReviewPreview {
  files: string[]
  snapshot: string | null
}

export function getLocalStagedReview(): Promise<LocalStagedReviewPreview> {
  return request({ url: 'code-review/tasks/local/staged', method: 'get' })
}

export function createLocalStagedReview(): Promise<{ task_id: string }> {
  return request({ url: 'code-review/tasks/local/staged', method: 'post', timeout: 60_000 })
}

export function getCodeReviewTasks(page: number, size: number): Promise<CodeReviewTaskPage> {
  return request({
    url: 'code-review/tasks',
    method: 'get',
    params: { page, size },
  })
}

export function getCodeReviewTaskDetail(taskId: string): Promise<CodeReviewTaskDetail> {
  return request({
    url: `code-review/tasks/${taskId}`,
    method: 'get',
  })
}

export function dispatchCodeReviewTask(taskId: string): Promise<DispatchCodeReviewTaskResult> {
  return request({
    url: `code-review/tasks/${taskId}/dispatch`,
    method: 'post',
  })
}

export function retryCodeReviewTask(taskId: string): Promise<DispatchCodeReviewTaskResult> {
  return request({
    url: `code-review/tasks/${taskId}/retry`,
    method: 'post',
  })
}
