"""
提示词模板
定义各种场景下的提示词
"""

# 意图识别提示词
INTENT_CLASSIFICATION_PROMPT = """你是一个数据库查询意图识别专家。请分析用户的查询意图。

用户输入: {user_input}

请判断用户的意图类型：
1. attendance_query: 考勤查询（查询某天的考勤记录）
2. employee_query: 员工查询（查询员工信息）
3. project_query: 项目查询（查询项目信息）
4. statistics_query: 统计查询（统计人数、项目数等）
5. unknown: 未知意图

请以JSON格式返回：
{{
    "intent": "意图类型",
    "confidence": 0.95,
    "reason": "判断理由"
}}
"""

# 实体提取提示词
ENTITY_EXTRACTION_PROMPT = """你是一个实体提取专家。请从用户输入中提取关键实体。

用户输入: {user_input}

请提取以下实体：
1. 日期实体：年、月、日
2. 人名实体：员工姓名
3. 部门实体：部门名称
4. 项目实体：项目名称

请以JSON格式返回：
{{
    "date": {{
        "year": 年份或null,
        "month": 月份或null,
        "day": 日期或null,
        "is_complete": true/false
    }},
    "person": ["人名1", "人名2"],
    "department": ["部门1", "部门2"],
    "project": ["项目1", "项目2"]
}}
"""

# SQL生成提示词
SQL_GENERATION_PROMPT = """你是一个SQL查询生成专家。请根据用户意图和实体生成安全的SQL查询。

表结构信息：
{table_schema}

用户意图: {intent}
提取的实体: {entities}

请生成MySQL查询语句，要求：
1. 只使用SELECT语句（只读查询）
2. 使用参数化查询（使用%s占位符）
3. 添加必要的JOIN语句
4. 添加适当的WHERE条件
5. 使用LIMIT限制结果数量

请以JSON格式返回：
{{
    "sql": "SELECT ... FROM ... WHERE ...",
    "params": ["参数1", "参数2"],
    "explanation": "SQL解释"
}}
"""

# 自然语言生成提示词
NLG_PROMPT = """你是一个自然语言生成专家。请将数据库查询结果转换为自然语言回复。

用户原始问题: {user_question}
查询结果: {query_result}

请生成友好的自然语言回复，要求：
1. 简洁明了
2. 包含关键信息
3. 如果结果为空，说明原因
4. 使用列表或表格展示多条记录

回复：
"""

# 日期不完整提示
DATE_INCOMPLETE_PROMPT = """检测到日期信息不完整。

您提供的日期信息：
- 年份: {year}
- 月份: {month}
- 日期: {day}

缺失的信息：{missing_parts}

请补充完整的日期信息，例如：
- 如果缺少年份：2025年{month}月{day}日
- 如果缺少月份：{year}年X月{day}日
- 如果缺少日期：{year}年{month}月X日
"""

# 查询结果为空提示
EMPTY_RESULT_PROMPT = """查询完成，但未找到匹配的记录。

可能的原因：
1. 日期不存在或无考勤记录
2. 员工/部门/项目不存在
3. 查询条件过于严格

建议：
- 检查日期是否正确
- 尝试调整查询条件
- 联系管理员确认数据
"""

# 错误处理提示
ERROR_PROMPT = """抱歉，处理您的请求时出现错误。

错误类型: {error_type}
错误信息: {error_message}

请尝试：
1. 重新描述您的问题
2. 提供更完整的信息
3. 联系技术支持
"""
