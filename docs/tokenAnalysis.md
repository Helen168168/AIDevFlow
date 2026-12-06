# Token 统计与去重规则

## 数据粒度

- 一条记录对应一次实际模型调用。
- 数据只读取 Codex 会话日志中的 `token_usage_record.payload.usage`，不生成示例用量。
- `turn_token_usage` 和 `thread_token_usage` 是累计值，不参与逐次调用求和。
- `providerCallId` 是供应商返回的调用唯一标识，也是重复导入判断依据。
- 重试如果实际发起了新的模型调用，会产生新的 `providerCallId`，因此作为独立记录统计。

## Token 统计逻辑

### 输入 Token

只汇总 `inputTokens !== null` 的记录：

```text
输入 Token = Σ 已知的 inputTokens
```

### 输出 Token

只汇总 `outputTokens !== null` 的记录：

```text
输出 Token = Σ 已知的 outputTokens
```

### 实际总 Token

只有输入和输出均已知的调用才计入实际总 Token：

```text
实际总 Token = Σ (inputTokens + outputTokens)
```

这样可以避免将未知值按零处理，导致总量偏低。

### 缓存输入 Token

只汇总已知的 `cachedInputTokens`，并单独展示：

```text
缓存输入 Token = Σ 已知的 cachedInputTokens
```

Codex 日志中的缓存输入量已包含在输入 Token 中，因此不会再次加入实际总 Token。

## 未知值与零值

- `null` 表示供应商没有返回用量，页面显示为“未知”。
- `0` 表示用量已知且确实为零，应参与统计。
- 汇总时不能使用零值替代未知值。
- 页面同时展示输入、输出及总量已知的调用数量，说明统计覆盖范围。

## 未归因调用

- `taskId === null` 的调用标记为“未归因”。
- 未归因调用仍计入能够确认的项目、成员、模型和时间维度统计。
- 未归因不代表用量未知，也不会从项目总量中排除。

## 成员展示

- 成员名使用当前系统登录用户的 `display_name`，没有显示名时使用 `username`。
- 登录用户信息不可用时显示“未知”。
- 成员名仅用于前端当前会话展示，不修改 Codex 日志中的真实 Token 用量记录。

## 任务名称

- 任务名称读取 Codex `session_index.jsonl` 中真实保存的 `thread_name`。
- 模型调用优先按 `thread_id` 关联任务名称，关联不到时再按 `session_id` 关联。
- 没有真实任务名称时显示“未归因”，不使用 UUID 充当任务名称，也不生成虚拟中文名称。

## 对照实验

- 全量上下文与按需加载策略分别保存实际调用记录。
- 实际用量差 = 全量上下文实际总 Token − 按需加载实际总 Token。
- 实际节省率 = 实际用量差 ÷ 全量上下文实际总 Token × 100%。
- 理论上下文节省量单独计算，不与两组实际模型调用的用量差混合。

对应实现位于 `src/views/tokenAnalysis/tokenAnalysis.ts`。
