import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import type { Plugin } from 'vite'

import { deduplicateModelCalls } from '../../src/views/tokenAnalysis/tokenAnalysis'

const virtualId = 'virtual:token-analysis-data'
const resolvedVirtualId = `\0${virtualId}`

interface Usage {
  input_tokens?: number
  output_tokens?: number
  cached_input_tokens?: number
}

interface ModelCallRecord {
  id: string
  providerCallId: string
  projectId: string
  projectName: string
  taskId: string | null
  taskName: string | null
  memberId: null
  memberName: null
  model: string
  inputTokens: number | null
  outputTokens: number | null
  cachedInputTokens: number | null
  cacheIncludedInInput: true
  strategy: null
  experimentId: null
  retryOf: null
  durationSeconds: null
  createdAt: string
}

const walk = (directory: string, result: string[] = []): string[] => {
  if (!fs.existsSync(directory)) return result
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const target = path.join(directory, entry.name)
    if (entry.isDirectory()) walk(target, result)
    else if (target.endsWith('.jsonl')) result.push(target)
  }
  return result
}

const readThreadNames = (codexHome: string) => {
  const names = new Map<string, string>()
  const indexPath = path.join(codexHome, 'session_index.jsonl')
  if (!fs.existsSync(indexPath)) return names

  for (const line of fs.readFileSync(indexPath, 'utf8').split(/\r?\n/)) {
    if (!line) continue
    try {
      const item = JSON.parse(line) as { id?: string; thread_name?: string }
      if (item.id && item.thread_name) names.set(item.id, item.thread_name)
    } catch {
      // Ignore a trailing incomplete line while Codex is writing the index.
    }
  }
  return names
}

const collectData = (workspaceRoot: string) => {
  const codexHome = process.env.CODEX_HOME ?? path.join(os.homedir(), '.codex')
  const sessionsRoot = path.join(codexHome, 'sessions')
  const threadNames = readThreadNames(codexHome)
  const importedCalls: ModelCallRecord[] = []

  for (const sessionPath of walk(sessionsRoot)) {
    const records: Array<{ timestamp?: string; type?: string; payload?: Record<string, unknown> }> =
      []
    let cwd = ''

    for (const line of fs.readFileSync(sessionPath, 'utf8').split(/\r?\n/)) {
      if (!line) continue
      try {
        const record = JSON.parse(line) as (typeof records)[number]
        records.push(record)
        if (record.type === 'session_meta') cwd = String(record.payload?.cwd ?? '')
      } catch {
        // Ignore a trailing incomplete line while Codex is writing the log.
      }
    }

    if (path.resolve(cwd).toLowerCase() !== path.resolve(workspaceRoot).toLowerCase()) continue

    for (const record of records) {
      if (record.type !== 'token_usage_record') continue
      const payload = record.payload as {
        response_id?: string
        turn_id?: string
        thread_id?: string
        session_id?: string
        model?: string
        usage?: Usage
      }
      if (!payload.response_id || !payload.usage) continue

      importedCalls.push({
        id: payload.response_id,
        providerCallId: payload.response_id,
        projectId: path.basename(workspaceRoot),
        projectName: path.basename(workspaceRoot),
        taskId: payload.turn_id ?? null,
        taskName:
          threadNames.get(payload.thread_id ?? '') ??
          threadNames.get(payload.session_id ?? '') ??
          null,
        memberId: null,
        memberName: null,
        model: payload.model ?? '未知',
        inputTokens: payload.usage.input_tokens ?? null,
        outputTokens: payload.usage.output_tokens ?? null,
        cachedInputTokens: payload.usage.cached_input_tokens ?? null,
        cacheIncludedInInput: true,
        strategy: null,
        experimentId: null,
        retryOf: null,
        durationSeconds: null,
        createdAt: record.timestamp ?? '',
      })
    }
  }

  const calls = deduplicateModelCalls(importedCalls).sort((left, right) =>
    right.createdAt.localeCompare(left.createdAt),
  )

  return {
    generatedAt: new Date().toISOString(),
    source: 'Codex 真实调用日志',
    importedCount: importedCalls.length,
    duplicateCount: importedCalls.length - calls.length,
    calls,
    files: [],
  }
}

export const tokenAnalysisPlugin = (): Plugin => ({
  name: 'token-analysis-real-usage',
  resolveId(id) {
    return id === virtualId ? resolvedVirtualId : undefined
  },
  load(id) {
    if (id !== resolvedVirtualId) return undefined
    return `export default ${JSON.stringify(collectData(process.cwd()))}`
  },
})
