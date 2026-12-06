export interface ModelCallRecord {
  providerCallId: string
  inputTokens: number | null
  outputTokens: number | null
  cachedInputTokens: number | null
}

export function deduplicateModelCalls<T extends ModelCallRecord>(records: T[]): T[] {
  return [...new Map(records.map((record) => [record.providerCallId, record])).values()]
}

export function summarizeTokenUsage(records: ModelCallRecord[]) {
  const knownInputRecords = records.filter((record) => record.inputTokens !== null)
  const knownOutputRecords = records.filter((record) => record.outputTokens !== null)
  const knownTotalRecords = records.filter(
    (record) => record.inputTokens !== null && record.outputTokens !== null,
  )

  return {
    inputTokens: knownInputRecords.reduce((sum, record) => sum + (record.inputTokens ?? 0), 0),
    outputTokens: knownOutputRecords.reduce((sum, record) => sum + (record.outputTokens ?? 0), 0),
    cachedInputTokens: records.reduce((sum, record) => sum + (record.cachedInputTokens ?? 0), 0),
    actualTokens: knownTotalRecords.reduce(
      (sum, record) => sum + (record.inputTokens ?? 0) + (record.outputTokens ?? 0),
      0,
    ),
    knownInputCount: knownInputRecords.length,
    knownOutputCount: knownOutputRecords.length,
    knownTotalCount: knownTotalRecords.length,
  }
}
