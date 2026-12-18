# Python 命名规范

统一遵循 PEP 8 命名规范，结合 FastAPI、LangGraph 后端工程制定以下约定。

## 1. 基础命名规范

| 命名对象 | 命名方式 | 示例 |
| --- | --- | --- |
| 文件 | snake_case | `code_review.py` |
| 目录及包 | 小写，必要时使用下划线 | `code_review/` |
| 变量 | snake_case | `user_name` |
| 函数 | snake_case | `get_user_info()` |
| 方法 | snake_case | `create_task()` |
| 函数参数 | snake_case | `task_id` |
| 类 | PascalCase | `CodeReviewService` |
| 常量 | UPPER_CASE | `MAX_RETRY_COUNT` |
| 异常类 | PascalCase，以 Error 结尾 | `ValidationError` |
| 非公开属性及方法 | 单下划线前缀 | `_request_api()` |
| 特殊方法 | 双下划线命名 | `__init__()` |
| 类型变量 | PascalCase 或简短大写字母 | `T`、`ResponseT` |

## 2. 语义命名规范

- 命名应具有明确的业务含义，避免无意义的缩写。
- 变量优先使用名词，函数及方法优先使用动词或动宾短语。
- 布尔变量优先使用 `is_`、`has_`、`can_`、`should_` 等前缀。
- 集合变量优先使用复数形式。
- 同一业务概念在不同模块中保持命名一致。

## 4. API 命名规范

- URL 路径统一使用小写字母，多个单词使用连字符连接。
- 请求参数及响应字段统一使用 snake_case。
- API 路径优先使用资源名词，操作语义通过 HTTP Method 表达。
- 对接第三方接口时，遵循第三方接口的字段命名约定。

## 5. 禁止事项

- 禁止普通 Python 文件、变量及函数使用 camelCase 命名。
- 禁止使用连字符命名需要作为 Python 模块导入的文件及目录。
- 禁止使用 `list`、`dict`、`type`、`id` 等内置名称作为普通变量名称。
- 禁止自行定义未被 Python 规范支持的双下划线特殊方法。
- 禁止同类命名对象混用不同命名风格。

## 6. 执行规范

- 新增代码必须遵循本规范。
- 优先通过自动化工具检查命名规范。
- 无法通过静态工具检查的语义命名由人工审查完成。
- 第三方库及框架接口遵循其原有命名约定。
- 避免因命名规范引入不必要的重构。