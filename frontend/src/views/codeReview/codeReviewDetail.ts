import type {
  CodeReviewBatchExecution,
  CodeReviewReport,
  CodeReviewSuggestion,
} from '@/api/codeReview'

export type FileReviewStatus = 'completed' | 'partial' | 'failed' | 'unreviewed' | 'unknown'

export interface FileReviewResult {
  path: string
  status: FileReviewStatus
  ranges: string[]
  reasons: string[]
  suggestions: CodeReviewSuggestion[]
}

export interface FileExecutionResult {
  path: string
  batches: Array<{
    batchNumber: number
    side: CodeReviewBatchExecution['side']
    status: CodeReviewBatchExecution['status']
    durationMs: number | null
    estimatedInputTokens: number
    range: string
    error: string | null
  }>
}

export function hasIncompleteReview(
  report: CodeReviewReport | null | undefined,
  batches: CodeReviewBatchExecution[] | null | undefined,
): boolean {
  return (
    (report?.unreviewed_files?.length ?? 0) > 0 ||
    (batches ?? []).some((batch) => batch.status === 'failed' || batch.status === 'skipped')
  )
}

function suggestionPath(suggestion: CodeReviewSuggestion): string {
  const firstLocation = suggestion.code_location.split(/[,;，；\n]|\band\b/i, 1)[0]?.trim() ?? ''
  return firstLocation
    .replace(/\s+(?:\([^\r\n()]{1,80}\)|\[[^\r\n[\]]{1,80}\])\s*$/, '')
    .replace(/(?::L?\d+(?:-L?\d+)?|#L\d+(?:-L?\d+)?)$/, '')
    .replace(/^[ab]\//, '')
    .replace(/^`|`$/g, '')
    .trim()
}

function addUnique(values: string[], value: string | null | undefined): void {
  if (value && !values.includes(value)) {
    values.push(value)
  }
}

export function formatChangedLines(oldLines?: string, newLines?: string): string {
  const parts: string[] = []
  if (oldLines?.trim()) {
    parts.push(`删除第 ${oldLines.trim()} 行`)
  }
  if (newLines?.trim()) {
    parts.push(`新增第 ${newLines.trim()} 行`)
  }
  return parts.join('，') || '无行号信息'
}

export function buildFileReviewResults(
  report: CodeReviewReport | null | undefined,
  batches: CodeReviewBatchExecution[] | null | undefined,
): FileReviewResult[] {
  const files = new Map<
    string,
    FileReviewResult & {
      completed: boolean
      failed: boolean
      notStarted: boolean
      indeterminate: boolean
    }
  >()
  const ensure = (path: string) => {
    let file = files.get(path)
    if (!file) {
      file = {
        path,
        status: 'unknown',
        ranges: [],
        reasons: [],
        suggestions: [],
        completed: false,
        failed: false,
        notStarted: false,
        indeterminate: false,
      }
      files.set(path, file)
    }
    return file
  }

  for (const batch of batches ?? []) {
    for (const batchFile of batch.files ?? []) {
      const file = ensure(batchFile.path)
      addUnique(file.ranges, formatChangedLines(batchFile.old_lines, batchFile.new_lines))
      if (batch.status === 'completed') {
        file.completed = true
      } else if (batch.status === 'failed') {
        file.failed = true
      } else if (batch.status === 'not_started') {
        file.notStarted = true
      } else {
        file.indeterminate = true
      }
      addUnique(file.reasons, batch.error)
    }
  }

  for (const item of report?.reviewed_files ?? []) {
    ensure(item.path).completed = true
  }
  for (const item of report?.unreviewed_files ?? []) {
    const file = ensure(item.path)
    file.notStarted = true
    addUnique(file.reasons, item.reason)
  }
  for (const item of report?.skipped_files ?? []) {
    const file = ensure(item.path)
    addUnique(file.reasons, item.reason)
  }
  for (const suggestion of report?.suggestions ?? []) {
    const path = suggestionPath(suggestion)
    if (path) {
      ensure(path).suggestions.push(suggestion)
    }
  }

  return Array.from(files.values()).map((file) => {
    if (file.completed && (file.failed || file.notStarted || file.indeterminate)) {
      file.status = 'partial'
    } else if (file.completed) {
      file.status = 'completed'
    } else if (file.failed) {
      file.status = 'failed'
    } else if (file.notStarted && !file.indeterminate) {
      file.status = 'unreviewed'
    } else {
      file.status = 'unknown'
    }
    return {
      path: file.path,
      status: file.status,
      ranges: file.ranges,
      reasons: file.reasons,
      suggestions: file.suggestions,
    }
  })
}

export function buildFileExecutionResults(
  batches: CodeReviewBatchExecution[] | null | undefined,
): FileExecutionResult[] {
  const files = new Map<string, FileExecutionResult>()
  for (const batch of batches ?? []) {
    for (const file of batch.files ?? []) {
      let result = files.get(file.path)
      if (!result) {
        result = { path: file.path, batches: [] }
        files.set(file.path, result)
      }
      result.batches.push({
        batchNumber: batch.batch_number,
        side: batch.side,
        status: batch.status,
        durationMs: batch.duration_ms,
        estimatedInputTokens: batch.estimated_input_tokens,
        range: formatChangedLines(file.old_lines, file.new_lines),
        error: batch.error,
      })
    }
  }
  return Array.from(files.values())
}

export function prioritizeFilesWithSuggestions<T extends { suggestions: CodeReviewSuggestion[] }>(
  files: T[],
): T[] {
  return files
    .map((file, index) => ({ file, index }))
    .sort(
      (left, right) =>
        Number(right.file.suggestions.length > 0) - Number(left.file.suggestions.length > 0) ||
        left.index - right.index,
    )
    .map(({ file }) => file)
}
