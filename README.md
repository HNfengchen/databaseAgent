# 全链路数据库智能问答Agent

## 📋 项目概述

这是一个基于模块化设计的数据库智能问答系统，能够理解自然语言查询并从MySQL数据库中检索数据。系统支持相对日期解析、多种意图识别、智能SQL生成和结构化日志功能。

## ✨ 核心功能

### 1. 自然语言理解
- 中文分词和词性标注
- 实体识别（日期、人名、部门、项目）
- 意图分类

### 2. 相对日期支持 ⭐
- 支持绝对日期：2025年1月21日
- 支持相对日期：4天前、上周、本月、去年等
- 自动转换为绝对日期进行查询

### 3. 日期完整性校验 ⭐
- 自动检测日期信息是否完整
- 缺失年份/月份/日期时提示用户补充
- 支持多种日期格式

### 4. 智能查询生成
- 根据意图自动生成SQL查询
- 参数化查询防止SQL注入
- 支持多表JOIN查询
- 支持排序（ORDER BY）和数量限制（LIMIT）

### 5. 结果格式化
- 自然语言回复
- 表格展示
- 多种输出格式

## 🏗️ 系统架构

```
用户输入
    ↓
[文本预处理模块] → 文本标准化、敏感词过滤
    ↓
[实体提取模块] → 日期提取（含相对日期）⭐
    ↓
[意图识别模块] → 意图分类、置信度评估
    ↓
[查询生成模块] → SQL模板选择、参数绑定
    ↓
[查询执行模块] → 数据库连接、安全验证
    ↓
[结果格式化模块] → 自然语言生成、表格展示
    ↓
返回结果
```

## 📁 项目结构

```
databaseAgent/
├── config/                  # 配置文件
│   ├── settings.py         # 数据库和LLM配置
│   └── prompts.py          # 提示词模板
├── modules/                 # 核心模块
│   ├── preprocessor/      # 文本预处理模块
│   │   ├── text_standardizer.py
│   │   └── llm_client.py
│   ├── entity/            # 实体提取模块
│   │   └── extractor.py  # 日期提取（含相对日期）⭐
│   ├── intent/            # 意图识别模块
│   │   └── classifier.py  # 意图分类器
│   ├── query/             # 查询生成模块
│   │   └── generator.py   # SQL生成器
│   ├── executor/          # 查询执行模块
│   │   └── executor.py    # 数据库执行器
│   ├── formatter/         # 结果格式化模块
│   │   └── formatter.py   # 结果格式化器
│   └── context/           # 业务上下文模块
│       └── business_context_db.py  # PostgreSQL元数据
├── core/                   # 核心类
│   └── agent.py           # Agent主类
├── utils/                 # 工具模块
│   └── logger.py         # 结构化日志
├── sql/                  # SQL脚本
│   └── create_agent_context_tables.sql
├── tests/                # 测试用例
│   ├── test_log_based.py
│   └── test_context_config.py
├── main.py               # 主入口
└── requirements.txt       # 依赖包
```

## 🚀 快速开始

### 1. 安装依赖

```bash
cd /home/fengchen/projects/databaseAgent
pip install -r requirements.txt
```

### 2. 运行测试

```bash
python tests/test_log_based.py
python tests/test_context_config.py
```

### 3. 交互式模式

```bash
python main.py --interactive
```

### 4. 单次查询

```bash
python main.py --query "在2025年1月21日有哪些人考勤"
python main.py --query "4天前有哪些人签到"
python main.py --query "现在有几个项目正在进行"
```

## 💡 使用示例

### 示例1: 相对日期查询

**输入**:
```
4天前有哪些人签到
```

**输出**:
```
2026-02-08共有49人考勤

详细记录：
1. 张三 - 签到: 09:00, 签退: 18:00, 工时: 9.0小时, 状态: 正常
2. 李四 - 签到: 09:10, 签退: 18:00, 工时: 8.83小时, 状态: 正常
...
```

### 示例2: 项目状态查询

**输入**:
```
现在有几个项目正在进行
```

**输出**:
```
查询结果：共查询到9个进行中的项目

项目信息：
1. 智能客服系统 - 状态: 进行中, 进度: 75%, 部门: 技术部
2. 数据分析平台 - 状态: 进行中, 进度: 60%, 部门: 技术部
...
```

### 示例3: 进度排序查询

**输入**:
```
目前正在进行的项目中完成度最高的是哪一个
```

**输出**:
```
查询结果：共查询到1条记录

项目信息：
1. 品牌推广计划 - 状态: 进行中, 进度: 80%, 部门: 市场部
```

### 示例4: 任务查询

**输入**:
```
目前有哪些任务正在进行
```

**输出**:
```
查询结果：共查询到4个进行中的任务

任务信息：
1. 完成API文档编写 - 状态: 进行中, 截止日期: 2026-02-15
2. 用户反馈处理 - 状态: 进行中, 截止日期: 2026-02-20
...
```

### 示例5: 日期不完整查询

**输入**:
```
1月21日有哪些人考勤
```

**输出**:
```
检测到日期信息不完整。

您提供的日期信息：
- 年份: 缺失
- 月份: 1月
- 日期: 21日

缺失的信息：年份

请补充完整的日期信息，例如：
2025年1月21日
```

## 🔧 配置说明

### 数据库配置

编辑 `config/settings.py`:

```python
class DatabaseConfig(BaseModel):
    host: str = "localhost"
    port: int = 3306
    user: str = "agent_readonly"
    password: str = "AgentRead0nly!@#$"
    database: str = "enterprise_data"
```

### PostgreSQL元数据配置

```python
class MetadataConfig(BaseModel):
    metadata_host: str = "localhost"
    metadata_port: int = 5432
    metadata_user: str = "agent_readonly"
    metadata_password: str = "PostgresRead0nly!@#$"
    metadata_database: str = "database_metadata"
```

### LLM配置（可选）

如果要使用Ollama:

```python
class LLMConfig(BaseModel):
    provider: str = "ollama"
    model: str = "qwen2.5:7b-instruct"
    base_url: str = "http://localhost:11434"
```

## 🎯 核心功能详解

### 相对日期支持

系统支持多种相对日期格式：

| 格式 | 示例 | 解析结果 |
|------|------|---------|
| N天前/后 | 4天前、3天后 | 具体日期 |
| N周前/后 | 上周、下周 | 周起始日期 |
| N个月前/后 | 3个月前、上月 | 月起始日期 |
| 昨天/今天/明天 | 昨天、前天、大前天 | 具体日期 |
| 上/本/下年 | 今年、去年、明年 | 年起始日期 |
| 上/本/下月 | 本月、上月、下月 | 月起始日期 |

### 日期完整性校验

系统会自动检测日期信息的完整性：

1. **完整日期**: 2025年1月21日 → 直接查询
2. **缺少年份**: 1月21日 → 提示补充年份
3. **缺少月份**: 2025年 → 提示补充月份和日期
4. **缺少日期**: 2025年1月 → 提示补充日期

### 意图识别

支持以下意图类型：

- `attendance_query`: 考勤查询
- `employee_query`: 员工查询
- `project_query`: 项目查询
- `task_query`: 任务查询 ⭐
- `department_query`: 部门查询
- `statistics_query`: 统计查询
- `training_query`: 培训查询 ⭐
- `performance_query`: 绩效查询 ⭐

### SQL安全

- 只允许SELECT查询
- 参数化查询防止SQL注入
- 自动添加LIMIT限制

## 📊 性能指标

- 查询响应时间: < 1秒
- 意图识别准确率: > 90%
- 日期提取准确率: > 95%
- 相对日期识别准确率: > 95%

## 🔍 调试模式

### 查看日志摘要

```bash
cd /home/fengchen/projects/databaseAgent
python -c "from utils.logger import print_log_summary; print_log_summary()"
```

日志格式示例：

```
======================================================================
日志文件: 20260213_101530_agent_flow.jsonl
======================================================================

序号   步骤                    模块                 状态       耗时(ms)
--------------------------------------------------------------------------------
1      agent_query            database_qa_agent    ✅ success  11.85     
2      extract_date           entity_extractor    ✅ success  0.08      
3      extract_status         entity_extractor    ✅ success  0.01      
4      classify_intent        intent_classifier   ✅ success  0.32      
```

## 📝 开发指南

### 添加新的意图类型

1. 在 `modules/intent/classifier.py` 中添加意图枚举
2. 在 `modules/query/generator.py` 中添加SQL模板
3. 在 `modules/formatter/formatter.py` 中添加格式化方法

### 扩展实体类型

1. 在 `modules/entity/extractor.py` 中添加提取逻辑
2. 更新 `EntityExtractionResult` 模型

## 🐛 故障排除

### 数据库连接失败

检查以下配置：
- MySQL服务是否运行
- 用户名密码是否正确
- 数据库是否存在

### 查询无结果

可能原因：
- 日期不存在（检查数据库中的实际数据日期）
- 数据表中无数据
- 查询条件过于严格

### 日志查看

```bash
# 查看最新的日志文件
ls -lt /home/fengchen/projects/databaseAgent/logs/

# 打印日志摘要
python -c "from utils.logger import print_log_summary; print_log_summary()"
```

## 📚 相关文档

- [技术方案评估](TECHNICAL_ASSESSMENT.md)
- [开发总结](AGENT_DEVELOPMENT_SUMMARY.md)
- [SQL配置脚本](sql/create_agent_context_tables.sql)

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

---