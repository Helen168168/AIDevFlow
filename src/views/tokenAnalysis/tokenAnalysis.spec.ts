import { describe, expect, it } from 'vitest'

import { deduplicateModelCalls, summarizeTokenUsage } from './tokenAnalysis'

describe('token analysis', () => {
  it('deduplicates repeated imports by provider call id but keeps retries', () => {
    const records = [
      { providerCallId: 'call-1', inputTokens: 10, outputTokens: 2, cachedInputTokens: 6 },
      { providerCallId: 'call-1', inputTokens: 10, outputTokens: 2, cachedInputTokens: 6 },
      { providerCallId: 'call-2', inputTokens: 4, outputTokens: 1, cachedInputTokens: 0 },
    ]

    expect(deduplicateModelCalls(records).map((record) => record.providerCallId)).toEqual([
      'call-1',
      'call-2',
    ])
  })

  it('keeps unknown separate from zero and does not add cache twice', () => {
    const summary = summarizeTokenUsage([
      { providerCallId: 'call-1', inputTokens: 10, outputTokens: 0, cachedInputTokens: 6 },
      { providerCallId: 'call-2', inputTokens: null, outputTokens: null, cachedInputTokens: null },
    ])

    expect(summary).toEqual({
      inputTokens: 10,
      outputTokens: 0,
      cachedInputTokens: 6,
      actualTokens: 10,
      knownInputCount: 1,
      knownOutputCount: 1,
      knownTotalCount: 1,
    })
  })
})
