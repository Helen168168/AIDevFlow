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

export interface CodeReviewTaskPage {
  items: CodeReviewTask[]
  total: number
  page: number
  size: number
  total_pages: number
}

export function getCodeReviewTasks(page: number, size: number): Promise<CodeReviewTaskPage> {
  return request({
    url: 'code-review/tasks',
    method: 'get',
    params: { page, size },
  })
}
