import { describe, expect, it } from 'vitest'

import { normalizeTokenAnalysis } from './tokenAnalysisTransform'

describe('token analysis API', () => {
  it('normalizes backend snake-case fields for the view', () => {
    const result = normalizeTokenAnalysis({
      generated_at: '2026-12-19T16:00:00+08:00',
      source: 'Codex logs persisted in database',
      imported_count: 1,
      duplicate_count: 0,
      calls: [
        {
          id: 'call-1',
          provider_call_id: 'call-1',
          project_id: 'AIDevFlow',
          project_name: 'AIDevFlow',
          task_id: null,
          task_name: null,
          member_id: null,
          member_name: null,
          model: 'gpt-5',
          input_tokens: 100,
          output_tokens: 20,
          cached_input_tokens: 50,
          cache_included_in_input: true,
          strategy: null,
          experiment_id: null,
          retry_of: null,
          duration_seconds: null,
          created_at: '2026-12-19T15:00:00+08:00',
        },
      ],
      files: [],
    })

    expect(result.generatedAt).toBe('2026-12-19T16:00:00+08:00')
    expect(result.importedCount).toBe(1)
    expect(result.calls[0]).toMatchObject({
      providerCallId: 'call-1',
      inputTokens: 100,
      outputTokens: 20,
      cachedInputTokens: 50,
      createdAt: '2026-12-19T15:00:00+08:00',
    })
  })
})
