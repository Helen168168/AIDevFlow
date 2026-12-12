import request from '@/infrastructure/request'

export interface TokenAnalysisCall {
  id: string
  providerCallId: string
  projectId: string
  projectName: string
  taskId: string | null
  taskName: string | null
  memberId: string | null
  memberName: string | null
  model: string
  inputTokens: number | null
  outputTokens: number | null
  cachedInputTokens: number | null
  cacheIncludedInInput: boolean | null
  strategy: 'full' | 'on-demand' | null
  experimentId: string | null
  retryOf: string | null
  durationSeconds: number | null
  createdAt: string
}

export interface TokenAnalysisData {
  generatedAt: string
  source: string
  importedCount: number
  duplicateCount: number
  calls: TokenAnalysisCall[]
  files: Array<{
    name: string
    path: string
    type: string
    tokens: number | null
    loaded: boolean
    reason: string
    reads: number
    range: string | null
  }>
}

export function getTokenAnalysis(): Promise<TokenAnalysisData> {
  return request({ url: 'token-analysis', method: 'get' })
}
