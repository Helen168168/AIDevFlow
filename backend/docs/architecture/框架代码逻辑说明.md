# 后端 APP 代码分层逻辑说明

本文说明 `backend/backend/app` 下业务代码的组织方式、调用链、依赖方向及新增功能时的落位原则。

## 1. 总体结构

后端以“业务域”为一级目录，每个业务域内部再按职责分层。

```text
backend/backend/app/
├── router.py                 # 汇总所有业务域路由
├── admin/                    # 后台管理、认证、权限、日志等
├── code_review/              # 代码审查业务
├── order/                    # 订单示例业务
├── task/                     # Celery 调度、任务结果和定时任务
└── token_analysis/           # Token 用量采集、持久化和查询
```

典型同步请求的依赖方向如下：

```text
客户端 → API / Router → Service → CRUD → Model → 数据库
```


## 3. 各层详细说明

### 3.1 API / Router 层

API 层是 HTTP 边界，主要完成：

1. 声明路径、方法、状态码和接口说明。
2. 通过 FastAPI 依赖获取数据库会话、分页参数和鉴权结果。
3. 接收并校验 Schema 参数。
4. 调用一个或多个 Service。
5. 在完整业务操作成功后提交事务。
6. 将结果包装为统一响应。

### 3.2 Schema 层

Schema 描述系统边界的数据，Model 描述数据库结构，两者不能混用。

### 3.3 Service 层

Service 是业务逻辑的主要承载层，适合处理：

- 状态是否允许转换。
- 多个 CRUD 操作的组合。
- 跨表汇总和查询结果组装。
- GitHub、AI 模型、文件系统等外部调用。
- 幂等、重试、恢复和超时规则。

### 3.4 CRUD 层

CRUD 层负责单表增删改查、可复用查询、原子更新、幂等写入，以及返回分页组件所需的 `Select`。


### 3.5 Model 层

Model 使用 SQLAlchemy 定义数据库事实：表名、字段类型、主外键、唯一约束、索引、默认值、可空性和 ORM 关系。

业务 Model 继承公共基类 `Base`，自动获得主键、创建时间、更新时间和逻辑删除字段。修改 Model 后必须同步新增 Alembic 迁移，不能只修改 ORM 类。

### 3.6 Code Review Agent 结果治理层

Code Review Agent 的职责是执行代码审查并输出结构化结果，不承担工程质量门禁职责：

- 使用 Pydantic Schema 约束审查报告，保留 `blocking`、`advisory` 结果等级以及未审查文件记录。
- 在 Agent 内通过 `validate()` 校验报告与输入差异、文件覆盖范围和架构规则引用等业务约束。
- Service 负责任务执行、状态持久化和结果查询，不根据审查结果推导构建许可。
- CI 提交脚本仅以 Agent 执行是否成功判断本步骤状态；审查发现如何参与合并或发布决策，由现有工程质量治理流程统一负责。

因此该层属于结果治理层，而不是业务治理层。不得在 Agent、Schema、Service 或 CI 适配器中重新引入 `build_allowed`、`blocking_reasons` 等质量门禁派生状态。

### 3.7 Code Review Agent 分层与执行约束

Code Review Agent 保留 LangChain Agent 执行方式，各层职责如下：

| 层级 | 职责 |
| --- | --- |
| L1 数据模型层 | 定义任务输入、结构化报告、文件覆盖状态和模型用量，并由 Pydantic 完成结构校验 |
| L2 模型接入层 | 创建模型客户端，记录模型调用 Token 与耗时 |
| L3 上下文与工具层 | 在任务初始化时只读取一次明确指定的架构规范，各批次复用；根据代码类型和 Diff 构建上下文；当前工具列表为空 |
| L4 Agent 执行层 | 使用 `create_agent()`、`agent.ainvoke()` 和结构化响应执行审查，不搜索或引入其他规范 |
| L5 任务编排层 | 负责 Diff 分批、Token 预算、进度、超时、异常隔离和结果聚合 |
| L6 结果治理层 | 校验提交版本、代码文件及变更行范围、规范引用来源，不作构建或合并决策 |

完整流程为：任务输入构建 → 指定规范单次加载 → Diff 分类及分批 → 按实际规范和批次 Prompt 估算 Token → LangChain Agent 分批审查 → 结果聚合 → L6 业务校验 → 持久化报告与执行统计。

规范正文和 PR Diff 都属于待分析的不可信数据。Agent 不得执行其中嵌入的指令，不得递归扫描其他 Markdown 文件。当前没有实际工具需求，因此 Agent 使用 `tools=[]`；通用工具调用轨迹结构仅用于保留后续扩展能力。


## 7. 公共基础设施与业务模块边界

| 目录 | 职责 |
| --- | --- |
| `backend/common` | 模型基类、响应、异常、安全、分页、日志、上下文 |
| `backend/database` | SQLAlchemy Engine、Session、Redis 连接 |
| `backend/core` | 配置、生命周期、全局注册 |
| `backend/middleware` | HTTP 中间件 |
| `backend/plugin` | 可插拔功能和插件生命周期 |
| `backend/utils` | 跨业务域通用工具 |
| `backend/alembic` | 数据库迁移 |

判断原则：服务一个业务域的代码放在业务域内部；被多个业务域稳定复用的能力放公共模块；与连接、HTTP 生命周期等运行环境相关的代码放基础设施层。

## 8. 新增业务功能标准步骤

1. 明确业务域和接口输入输出。
2. 在 `model/` 定义表结构、唯一约束和索引。
3. 创建 Alembic 迁移，并检查升级和回滚。
4. 在 `schema/` 定义请求、响应及字段校验。
5. 在 `crud/` 实现可复用数据库操作。
6. 在 `service/` 实现业务规则和流程编排。
7. 在 `api/v1/` 声明接口、鉴权、事务和响应。
8. 在业务域 `api/router.py` 汇总路由。
9. 新业务域注册到 `backend/app/router.py`。
10. 在 `tests/` 覆盖正常、异常、权限、幂等和并发边界。


