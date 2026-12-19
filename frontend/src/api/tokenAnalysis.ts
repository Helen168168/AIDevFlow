import request from '@/infrastructure/request'

import { normalizeTokenAnalysis, type TokenAnalysisResponse } from './tokenAnalysisTransform'

export { normalizeTokenAnalysis } from './tokenAnalysisTransform'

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

export async function getTokenAnalysis(): Promise<TokenAnalysisData> {
  // The first request may import the complete local Codex history before returning.
  const data = await request<TokenAnalysisResponse>({
    url: 'token-analysis',
    method: 'get',
    timeout: 60_000,
  })
  return normalizeTokenAnalysis(data)
}
