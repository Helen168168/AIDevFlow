import type { TokenAnalysisData } from './tokenAnalysis'

interface TokenAnalysisCallResponse {
  id: string
  provider_call_id: string
  project_id: string
  project_name: string
  task_id: string | null
  task_name: string | null
  member_id: string | null
  member_name: string | null
  model: string
  input_tokens: number | null
  output_tokens: number | null
  cached_input_tokens: number | null
  cache_included_in_input: boolean | null
  strategy: 'full' | 'on-demand' | null
  experiment_id: string | null
  retry_of: string | null
  duration_seconds: number | null
  created_at: string
}

export interface TokenAnalysisResponse {
  generated_at: string
  source: string
  imported_count: number
  duplicate_count: number
  calls: TokenAnalysisCallResponse[]
  files: TokenAnalysisData['files']
}

export function normalizeTokenAnalysis(data: TokenAnalysisResponse): TokenAnalysisData {
  return {
    generatedAt: data.generated_at,
    source: data.source,
    importedCount: data.imported_count,
    duplicateCount: data.duplicate_count,
    calls: data.calls.map((call) => ({
      id: call.id,
      providerCallId: call.provider_call_id,
      projectId: call.project_id,
      projectName: call.project_name,
      taskId: call.task_id,
      taskName: call.task_name,
      memberId: call.member_id,
      memberName: call.member_name,
      model: call.model,
      inputTokens: call.input_tokens,
      outputTokens: call.output_tokens,
      cachedInputTokens: call.cached_input_tokens,
      cacheIncludedInInput: call.cache_included_in_input,
      strategy: call.strategy,
      experimentId: call.experiment_id,
      retryOf: call.retry_of,
      durationSeconds: call.duration_seconds,
      createdAt: call.created_at,
    })),
    files: data.files,
  }
}
