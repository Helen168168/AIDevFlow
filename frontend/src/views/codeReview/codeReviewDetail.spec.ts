import { describe, expect, it } from 'vitest'

import type { CodeReviewBatchExecution, CodeReviewReport } from '@/api/codeReview'
import {
  buildFileExecutionResults,
  buildFileReviewResults,
  formatChangedLines,
} from './codeReviewDetail'

const emptyReport: CodeReviewReport = {
  commit_sha: 'a',
  suggestions: [],
  reviewed_files: [],
  skipped_files: [],
  unreviewed_files: [],
}

function batch(
  status: CodeReviewBatchExecution['status'],
  path: string,
  newLines: string,
  error: string | null = null,
): CodeReviewBatchExecution {
  return {
    batch_number: 1,
    side: 'frontend',
    files: [{ path, old_lines: '', new_lines: newLines }],
    estimated_input_tokens: 10,
    status,
    duration_ms: null,
    error,
  }
}

describe('code review detail file aggregation', () => {
  it('merges all ranges and statuses for a file split across batches', () => {
    const result = buildFileReviewResults(emptyReport, [
      batch('completed', 'src/a.ts', '1–120'),
      batch('failed', 'src/a.ts', '121–326', '模型超时'),
    ])

    expect(result).toEqual([
      expect.objectContaining({
        path: 'src/a.ts',
        status: 'partial',
        ranges: ['新增第 1–120 行', '新增第 121–326 行'],
        reasons: ['模型超时'],
      }),
    ])
  })

  it('treats a budget-exhausted batch that never started as unreviewed', () => {
    const result = buildFileReviewResults(emptyReport, [
      batch('not_started', 'src/b.ts', '', '任务输入预算已用尽'),
    ])

    expect(result[0]).toEqual(
      expect.objectContaining({
        status: 'unreviewed',
        ranges: ['无行号信息'],
        reasons: ['任务输入预算已用尽'],
      }),
    )
  })

  it('keeps saved batch results when report generation failed', () => {
    const result = buildFileReviewResults(null, [batch('completed', 'src/saved.ts', '8')])

    expect(result[0]).toEqual(
      expect.objectContaining({ path: 'src/saved.ts', status: 'completed' }),
    )
  })

  it('marks an in-progress file as impossible to confirm yet', () => {
    const result = buildFileReviewResults(emptyReport, [batch('running', 'src/live.ts', '3')])

    expect(result[0]?.status).toBe('unknown')
  })

  it('falls back to report coverage for old tasks without batch records', () => {
    const result = buildFileReviewResults(
      {
        ...emptyReport,
        reviewed_files: [{ path: 'src/old.ts' }],
        skipped_files: [{ path: 'dist/out.js', reason: '生成文件' }],
      },
      undefined,
    )

    expect(result.map(({ path, status }) => ({ path, status }))).toEqual([
      { path: 'src/old.ts', status: 'completed' },
      { path: 'dist/out.js', status: 'unknown' },
    ])
  })

  it('formats both old and new ranges with readable copy', () => {
    expect(formatChangedLines('7–9', '1–326')).toBe('删除第 7–9 行，新增第 1–326 行')
  })

  it('merges duplicate files in execution records while retaining every batch', () => {
    const result = buildFileExecutionResults([
      batch('completed', 'src/a.ts', '1–20'),
      { ...batch('failed', 'src/a.ts', '21–30', '模型超时'), batch_number: 2 },
    ])

    expect(result).toHaveLength(1)
    expect(result[0]).toEqual(
      expect.objectContaining({
        path: 'src/a.ts',
        batches: [
          expect.objectContaining({ batchNumber: 1, range: '新增第 1–20 行' }),
          expect.objectContaining({ batchNumber: 2, range: '新增第 21–30 行', error: '模型超时' }),
        ],
      }),
    )
  })
})
