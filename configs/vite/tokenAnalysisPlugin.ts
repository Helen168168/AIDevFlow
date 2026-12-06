import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import type { Plugin } from 'vite'

const virtualId = 'virtual:token-analysis-data'
const resolvedVirtualId = `\0${virtualId}`

interface Usage {
  input_tokens?: number
  output_tokens?: number
  cached_input_tokens?: number
  total_tokens?: number
}

interface SessionTask {
  id: number
  name: string
  type: string
  model: string
  input: number
  output: number
  cache: number | null
  duration: number
  tools: number
  rework: null
  quality: '未知'
  acceptance: '未知'
  startedAt: string
}

const walk = (directory: string, extension: string, result: string[] = []): string[] => {
  if (!fs.existsSync(directory)) return result
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const target = path.join(directory, entry.name)
    if (entry.isDirectory()) walk(target, extension, result)
    else if (target.endsWith(extension)) result.push(target)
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
      // Skip incomplete log lines while Codex is writing.
    }
  }
  return names
}

const collectData = (workspaceRoot: string) => {
  const codexHome = process.env.CODEX_HOME ?? path.join(os.homedir(), '.codex')
  const sessionsRoot = path.join(codexHome, 'sessions')
  const threadNames = readThreadNames(codexHome)
  const tasks: SessionTask[] = []
  const observedToolInput: string[] = []

  for (const sessionPath of walk(sessionsRoot, '.jsonl')) {
    let cwd = ''
    let threadId = ''
    let startedAt = ''
    let endedAt = ''
    let model = '未知'
    let usage: Usage | undefined
    let tools = 0

    for (const line of fs.readFileSync(sessionPath, 'utf8').split(/\r?\n/)) {
      if (!line) continue
      try {
        const record = JSON.parse(line) as {
          timestamp?: string
          type?: string
          payload?: Record<string, unknown>
        }
        startedAt ||= record.timestamp ?? ''
        endedAt = record.timestamp ?? endedAt
        if (record.type === 'session_meta') {
          cwd = String(record.payload?.cwd ?? '')
          threadId = String(record.payload?.parent_thread_id ?? record.payload?.id ?? '')
        }
        if (record.type === 'token_usage_record') {
          const payload = record.payload as { model?: string; thread_token_usage?: Usage }
          model = payload.model ?? model
          usage = payload.thread_token_usage ?? usage
        }
        if (record.type === 'response_item') {
          const payload = record.payload as { type?: string; input?: string }
          if (payload.type?.includes('tool_call')) {
            tools += 1
            if (payload.input) observedToolInput.push(payload.input)
          }
        }
      } catch {
        // Skip incomplete log lines while Codex is writing.
      }
    }

    if (path.resolve(cwd).toLowerCase() !== path.resolve(workspaceRoot).toLowerCase() || !usage) {
      continue
    }
    const durationMs = Math.max(0, Date.parse(endedAt) - Date.parse(startedAt))
    const fallbackName = `Codex 会话 ${path.basename(sessionPath).slice(-18, -6)}`
    tasks.push({
      id: tasks.length + 1,
      name: threadNames.get(threadId) ?? fallbackName,
      type: 'Codex 会话',
      model,
      input: usage.input_tokens ?? 0,
      output: usage.output_tokens ?? 0,
      cache: usage.cached_input_tokens ?? null,
      duration: Math.round(durationMs / 60000),
      tools,
      rework: null,
      quality: '未知',
      acceptance: '未知',
      startedAt,
    })
  }

  tasks.sort((left, right) => right.startedAt.localeCompare(left.startedAt))
  tasks.forEach((task, index) => (task.id = index + 1))

  const projectFiles = ['src', 'docs', 'configs']
    .flatMap((directory) => walk(path.join(workspaceRoot, directory), ''))
    .filter((file) => !file.includes(`${path.sep}dist${path.sep}`))
  const observed = observedToolInput.join('\n').replaceAll('\\', '/').toLowerCase()
  const files = projectFiles.map((file) => {
    const relative = path.relative(workspaceRoot, file).replaceAll('\\', '/')
    const matches = observed.split(relative.toLowerCase()).length - 1
    return {
      name: path.basename(file),
      path: `/${relative}`,
      type: path.extname(file).slice(1).toUpperCase() || '文件',
      tokens: null,
      loaded: matches > 0,
      reason: matches > 0 ? 'Codex 工具调用记录' : '日志中未发现读取记录',
      reads: matches,
      range: '未知',
      task: 'Codex 实际会话',
    }
  })

  const daily = new Map<string, { label: string; full: number; demand: number }>()
  for (const task of tasks) {
    const label = task.startedAt.slice(5, 10).replace('-', '/') || '未知'
    const item = daily.get(label) ?? { label, full: 0, demand: 0 }
    item.demand += task.input + task.output
    item.full += task.input + task.output
    daily.set(label, item)
  }

  return {
    generatedAt: new Date().toISOString(),
    source: sessionsRoot,
    tasks,
    files,
    trend: [...daily.values()].slice(-30),
  }
}

export const tokenAnalysisPlugin = (): Plugin => ({
  name: 'token-analysis-real-data',
  resolveId(id) {
    return id === virtualId ? resolvedVirtualId : undefined
  },
  load(id) {
    if (id !== resolvedVirtualId) return undefined
    return `export default ${JSON.stringify(collectData(process.cwd()))}`
  },
})
