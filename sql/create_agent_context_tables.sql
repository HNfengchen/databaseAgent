-- PostgreSQL 应用场景配置表
-- 用于存储Agent业务上下文信息，便于大模型理解业务场景

-- 1. Agent基本信息表
DROP TABLE IF EXISTS agent_config CASCADE;
CREATE TABLE agent_config (
    id SERIAL PRIMARY KEY,
    config_key VARCHAR(100) NOT NULL UNIQUE,
    config_value JSONB NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE agent_config IS 'Agent基本信息配置表';
COMMENT ON COLUMN agent_config.config_key IS '配置项键名';
COMMENT ON COLUMN agent_config.config_value IS '配置项值（JSON格式）';

-- 2. 支持的意图类型表
DROP TABLE IF EXISTS agent_intents CASCADE;
CREATE TABLE agent_intents (
    id SERIAL PRIMARY KEY,
    intent_name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) NOT NULL,
    keywords JSONB NOT NULL,
    example_queries JSONB NOT NULL,
    related_tables JSONB NOT NULL,
    sql_template TEXT,
    output_format TEXT,
    priority INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE agent_intents IS '支持的意图类型配置表';
COMMENT ON COLUMN agent_intents.intent_name IS '意图类型名称';
COMMENT ON COLUMN agent_intents.description IS '意图描述';
COMMENT ON COLUMN agent_intents.keywords IS '触发关键词列表';
COMMENT ON COLUMN agent_intents.example_queries IS '示例查询';
COMMENT ON COLUMN agent_intents.related_tables IS '相关数据表';
COMMENT ON COLUMN agent_intents.sql_template IS 'SQL查询模板说明';
COMMENT ON COLUMN agent_intents.output_format IS '输出格式说明';

-- 3. 数据库表结构配置表
DROP TABLE IF EXISTS agent_tables_schema CASCADE;
CREATE TABLE agent_tables_schema (
    id SERIAL PRIMARY KEY,
    table_name VARCHAR(100) NOT NULL UNIQUE,
    table_type VARCHAR(50) DEFAULT 'table',
    description TEXT NOT NULL,
    key_fields JSONB NOT NULL,
    common_queries JSONB,
    business_rules TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE agent_tables_schema IS '数据库表结构配置表';
COMMENT ON COLUMN agent_tables_schema.table_name IS '表名';
COMMENT ON COLUMN agent_tables_schema.table_type IS '表类型(table/view)';
COMMENT ON COLUMN agent_tables_schema.description IS '表描述';
COMMENT ON COLUMN agent_tables_schema.key_fields IS '关键字段列表';
COMMENT ON COLUMN agent_tables_schema.common_queries IS '常用查询场景';
COMMENT ON COLUMN agent_tables_schema.business_rules IS '业务规则说明';

-- 4. 标准化规则表
DROP TABLE IF EXISTS agent_standardization_rules CASCADE;
CREATE TABLE agent_standardization_rules (
    id SERIAL PRIMARY KEY,
    rule_type VARCHAR(50) NOT NULL,
    pattern VARCHAR(255) NOT NULL,
    standard_expression VARCHAR(255),
    description TEXT,
    examples JSONB,
    priority INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE agent_standardization_rules IS '文本标准化规则表';
COMMENT ON COLUMN agent_standardization_rules.rule_type IS '规则类型';
COMMENT ON COLUMN agent_standardization_rules.pattern IS '匹配模式';
COMMENT ON COLUMN agent_standardization_rules.standard_expression IS '标准化表达式';
COMMENT ON COLUMN agent_standardization_rules.examples IS '示例';

-- 5. 输出格式配置表
DROP TABLE IF EXISTS agent_output_formats CASCADE;
CREATE TABLE agent_output_formats (
    id SERIAL PRIMARY KEY,
    format_name VARCHAR(50) NOT NULL UNIQUE,
    intent_type VARCHAR(50) NOT NULL,
    template TEXT NOT NULL,
    field_mappings JSONB NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE agent_output_formats IS '输出格式配置表';

-- 6. 约束条件配置表
DROP TABLE IF EXISTS agent_constraints CASCADE;
CREATE TABLE agent_constraints (
    id SERIAL PRIMARY KEY,
    constraint_name VARCHAR(100) NOT NULL UNIQUE,
    constraint_type VARCHAR(50) NOT NULL,
    constraint_value JSONB NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE agent_constraints IS '约束条件配置表';

-- ============================================
-- 插入Agent基本信息
-- ============================================
INSERT INTO agent_config (config_key, config_value, description) VALUES
('agent_info', '{
    "name": "企业数据库智能问答Agent",
    "version": "1.0.0",
    "description": "面向企业内部的数据库智能问答系统，支持考勤、员工、项目、部门、培训等业务查询",
    "capabilities": [
        "考勤记录查询与统计",
        "员工信息查询与管理",
        "项目进度跟踪与查询",
        "部门信息查询与统计",
        "培训记录查询",
        "绩效数据查询"
    ],
    "limitations": [
        "仅支持查询操作，不支持增删改",
        "日期查询需要完整年份信息",
        "敏感信息会自动脱敏"
    ]
}', 'Agent基本信息'),

('current_context', '{
    "timezone": "Asia/Shanghai",
    "language": "zh-CN",
    "date_format": "YYYY-MM-DD",
    "time_format": "HH:MM:SS",
    "currency": "CNY",
    "working_hours": {
        "start": "09:00:00",
        "end": "18:00:00",
        "late_threshold": "09:15:00",
        "early_leave_threshold": "17:45:00"
    }
}', '当前上下文配置'),

('query_limits', '{
    "max_results": 100,
    "max_offset": 10000,
    "query_timeout_seconds": 30,
    "max_join_tables": 5
}', '查询限制配置');

-- ============================================
-- 插入支持的意图类型
-- ============================================
INSERT INTO agent_intents (intent_name, description, keywords, example_queries, related_tables, sql_template, output_format, priority) VALUES

('attendance_query', '考勤记录查询', 
'["考勤", "签到", "签退", "打卡", "出勤", "缺勤", "迟到", "早退", "请假", "加班", "工时", "谁来了", "旷工", "病假", "年假", "出差"]',
'["查询2025年1月21日的考勤记录", "张伟在2025年1月的出勤情况", "昨天有哪些人迟到", "本月谁请假了", "技术部今天的考勤情况"]',
'["attendance", "employees", "departments"]',
'按日期、员工、部门筛选考勤记录，支持状态筛选（正常/迟到/早退/缺勤/请假）',
'列表格式：员工姓名、部门、签到时间、签退时间、工时、状态', 1),

('employee_query', '员工信息查询',
'["员工", "同事", "人员", "姓名", "职位", "薪资", "入职", "离职", "部门成员", "基本信息", "联系方式", "电话", "邮箱", "经理", "下属"]',
'["查询张伟的员工信息", "技术部有哪些员工", "李娜的联系方式是什么", "谁是技术部的经理", "2025年入职的新员工有哪些"]',
'["employees", "departments", "v_employee_details"]',
'按姓名、部门、职位、状态筛选员工信息，支持模糊匹配',
'列表格式：员工姓名、职位、部门、邮箱、电话、入职日期、状态', 3),

('project_query', '项目信息查询',
'["项目", "工程", "任务", "进度", "状态", "预算", "团队成员", "项目经理", "完成", "开发", "实施", "交付", "做得怎么样", "进展"]',
'["查询智能客服系统的项目进度", "技术部有哪些项目", "张伟参与了哪些项目", "正在进行的项目有哪些", "智能客服系统做得怎么样了"]',
'["projects", "employee_projects", "employees", "departments", "v_project_overview"]',
'按项目名称、部门、状态筛选项目信息，支持进度查询',
'列表格式：项目名称、状态、进度、负责人、部门、开始日期、结束日期', 4),

('department_query', '部门信息查询',
'["部门", "团队", "小组", "科室", "处室", "组织", "经理", "人数", "预算", "地点"]',
'["查询技术部的部门信息", "技术部有多少人", "各部门的经理是谁", "哪个部门预算最高", "各部门的平均薪资"]',
'["departments", "employees", "v_department_stats"]',
'按部门名称筛选部门信息，支持统计查询',
'列表格式：部门名称、经理、人数、地点、预算', 5),

('statistics_query', '统计类查询',
'["统计", "有多少", "总共", "平均", "总计", "数量", "最多", "最少", "排名", "排行", "对比", "趋势", "一共", "总共有", "共有"]',
'["统计技术部的员工数量", "公司总共有多少人", "各部门的平均薪资", "本月迟到人数统计", "哪个部门人数最多"]',
'["employees", "departments", "attendance", "v_department_stats"]',
'聚合统计查询，支持COUNT、AVG、SUM、MAX、MIN等',
'统计格式：统计项、数值、单位、说明', 2),

('training_query', '培训记录查询',
'["培训", "学习", "课程", "证书", "培训记录", "培训时长", "培训费用"]',
'["张伟参加了哪些培训", "技术部最近的培训", "培训费用统计", "哪些员工有管理培训证书"]',
'["training_records", "employees", "departments"]',
'按员工、培训类型、状态筛选培训记录',
'列表格式：培训名称、类型、员工、状态、时长、费用', 6),

('performance_query', '绩效数据查询',
'["绩效", "评分", "考核", "评价", "绩效评估", "KPI", "能力评估"]',
'["张伟的绩效评分", "技术部平均绩效", "最近一次绩效考核结果", "哪些员工绩效优秀"]',
'["performance_reviews", "employees", "departments"]',
'按员工、部门、考核周期筛选绩效数据',
'列表格式：员工姓名、考核周期、总分、各项评分', 7);

-- ============================================
-- 插入数据库表结构配置
-- ============================================
INSERT INTO agent_tables_schema (table_name, table_type, description, key_fields, common_queries, business_rules) VALUES

('employees', 'table', '员工信息表，存储所有员工的基本信息',
'[{"name": "id", "type": "INT", "description": "员工ID，主键"}, {"name": "name", "type": "VARCHAR(100)", "description": "员工姓名，用于查询匹配"}, {"name": "email", "type": "VARCHAR(150)", "description": "邮箱地址，唯一"}, {"name": "phone", "type": "VARCHAR(20)", "description": "联系电话"}, {"name": "department_id", "type": "INT", "description": "所属部门ID，关联departments表"}, {"name": "position", "type": "VARCHAR(100)", "description": "职位名称"}, {"name": "hire_date", "type": "DATE", "description": "入职日期"}, {"name": "salary", "type": "DECIMAL(10,2)", "description": "月薪，敏感字段"}, {"name": "status", "type": "ENUM", "description": "员工状态：active(在职)/inactive(离职)/on_leave(休假)/terminated(终止)"}]',
'["按姓名查询员工", "按部门查询员工列表", "按入职日期筛选", "统计部门人数"]',
'1. 薪资字段为敏感信息，查询时需脱敏\n2. 离职员工状态为inactive或terminated\n3. manager_id指向该员工的直接上级'),

('departments', 'table', '部门信息表，存储组织架构中的部门信息',
'[{"name": "id", "type": "INT", "description": "部门ID，主键"}, {"name": "name", "type": "VARCHAR(100)", "description": "部门名称，用于查询匹配"}, {"name": "manager_id", "type": "INT", "description": "部门经理ID，关联employees表"}, {"name": "location", "type": "VARCHAR(200)", "description": "办公地点"}, {"name": "budget", "type": "DECIMAL(15,2)", "description": "部门预算"}, {"name": "established_date", "type": "DATE", "description": "成立日期"}]',
'["查询部门信息", "查询部门经理", "统计部门人数", "按地点筛选部门"]',
'1. 每个部门有一个经理\n2. 部门预算为年度预算'),

('attendance', 'table', '考勤记录表，存储员工每日考勤数据',
'[{"name": "id", "type": "INT", "description": "记录ID，主键"}, {"name": "employee_id", "type": "INT", "description": "员工ID，关联employees表"}, {"name": "date", "type": "DATE", "description": "考勤日期"}, {"name": "check_in_time", "type": "TIME", "description": "签到时间"}, {"name": "check_out_time", "type": "TIME", "description": "签退时间"}, {"name": "work_hours", "type": "DECIMAL(4,2)", "description": "工作时长（小时）"}, {"name": "status", "type": "ENUM", "description": "考勤状态：present(正常)/absent(缺勤)/late(迟到)/early_leave(早退)/sick_leave(病假)/vacation(年假)/business_trip(出差)"}]',
'["按日期查询考勤", "按员工查询考勤历史", "统计迟到/缺勤人数", "按部门统计考勤"]',
'1. 迟到判定：签到时间 > 09:15:00\n2. 早退判定：签退时间 < 17:45:00\n3. 工作时长 = 签退时间 - 签到时间'),

('projects', 'table', '项目信息表，存储公司项目的基本信息',
'[{"name": "id", "type": "INT", "description": "项目ID，主键"}, {"name": "name", "type": "VARCHAR(200)", "description": "项目名称，支持模糊匹配"}, {"name": "description", "type": "TEXT", "description": "项目描述"}, {"name": "start_date", "type": "DATE", "description": "开始日期"}, {"name": "end_date", "type": "DATE", "description": "计划结束日期"}, {"name": "department_id", "type": "INT", "description": "负责部门ID"}, {"name": "project_manager_id", "type": "INT", "description": "项目经理ID"}, {"name": "budget", "type": "DECIMAL(15,2)", "description": "项目预算"}, {"name": "status", "type": "ENUM", "description": "项目状态：planning(计划中)/active(进行中)/completed(已完成)/on_hold(暂停)/cancelled(已取消)"}, {"name": "priority", "type": "ENUM", "description": "优先级：low/medium/high/critical"}, {"name": "progress", "type": "INT", "description": "完成进度(0-100)"}]',
'["按项目名称查询", "查询部门项目", "按状态筛选项目", "查询项目进度"]',
'1. 进度为百分比，0-100\n2. 已完成项目状态为completed'),

('employee_projects', 'table', '员工项目关联表，记录员工参与的项目',
'[{"name": "id", "type": "INT", "description": "记录ID，主键"}, {"name": "employee_id", "type": "INT", "description": "员工ID"}, {"name": "project_id", "type": "INT", "description": "项目ID"}, {"name": "role", "type": "VARCHAR(100)", "description": "项目角色：开发人员/测试人员/项目经理等"}, {"name": "join_date", "type": "DATE", "description": "加入项目日期"}, {"name": "leave_date", "type": "DATE", "description": "离开项目日期"}, {"name": "contribution_hours", "type": "INT", "description": "贡献工时"}, {"name": "performance_rating", "type": "DECIMAL(3,2)", "description": "项目绩效评分(0-5)"}]',
'["查询员工参与的项目", "查询项目团队成员", "统计项目人力投入"]',
'1. leave_date为空表示仍在项目中\n2. performance_rating为项目结束时评分'),

('training_records', 'table', '培训记录表，存储员工培训信息',
'[{"name": "id", "type": "INT", "description": "记录ID，主键"}, {"name": "employee_id", "type": "INT", "description": "员工ID"}, {"name": "training_name", "type": "VARCHAR(200)", "description": "培训名称"}, {"name": "training_type", "type": "ENUM", "description": "培训类型：technical(技术)/soft_skills(软技能)/management(管理)/compliance(合规)/other(其他)"}, {"name": "provider", "type": "VARCHAR(200)", "description": "培训提供商"}, {"name": "start_date", "type": "DATE", "description": "开始日期"}, {"name": "end_date", "type": "DATE", "description": "结束日期"}, {"name": "duration_hours", "type": "INT", "description": "培训时长（小时）"}, {"name": "cost", "type": "DECIMAL(10,2)", "description": "培训费用"}, {"name": "status", "type": "ENUM", "description": "状态：enrolled(已报名)/in_progress(进行中)/completed(已完成)/cancelled(已取消)"}, {"name": "score", "type": "DECIMAL(5,2)", "description": "培训成绩"}]',
'["查询员工培训记录", "按培训类型筛选", "统计培训费用", "查询培训证书"]',
'1. completed状态表示培训已完成\n2. score为培训考核成绩'),

('performance_reviews', 'table', '绩效评估表，存储员工绩效考核数据',
'[{"name": "id", "type": "INT", "description": "记录ID，主键"}, {"name": "employee_id", "type": "INT", "description": "被考核员工ID"}, {"name": "reviewer_id", "type": "INT", "description": "考核人ID"}, {"name": "review_period", "type": "VARCHAR(50)", "description": "考核周期，如2024Q4"}, {"name": "review_date", "type": "DATE", "description": "考核日期"}, {"name": "overall_score", "type": "DECIMAL(3,2)", "description": "综合评分(0-5)"}, {"name": "technical_skills", "type": "DECIMAL(3,2)", "description": "技术能力评分"}, {"name": "communication", "type": "DECIMAL(3,2)", "description": "沟通能力评分"}, {"name": "teamwork", "type": "DECIMAL(3,2)", "description": "团队协作评分"}, {"name": "leadership", "type": "DECIMAL(3,2)", "description": "领导力评分"}]',
'["查询员工绩效", "统计部门平均绩效", "查询考核历史", "绩效排名"]',
'1. 评分范围为0-5分\n2. overall_score为综合评分'),

('v_department_stats', 'view', '部门统计视图，聚合部门相关统计数据',
'[{"name": "department_name", "type": "VARCHAR(100)", "description": "部门名称"}, {"name": "location", "type": "VARCHAR(200)", "description": "办公地点"}, {"name": "employee_count", "type": "BIGINT", "description": "员工数量"}, {"name": "avg_salary", "type": "DECIMAL(14,6)", "description": "平均薪资"}, {"name": "project_count", "type": "BIGINT", "description": "项目数量"}, {"name": "active_projects", "type": "DECIMAL(23,0)", "description": "进行中项目数"}]',
'["部门人数统计", "部门薪资统计", "部门项目统计"]',
'此视图已聚合常用统计数据'),

('v_employee_details', 'view', '员工详情视图，关联部门和经理信息',
'[{"name": "name", "type": "VARCHAR(100)", "description": "员工姓名"}, {"name": "email", "type": "VARCHAR(150)", "description": "邮箱"}, {"name": "phone", "type": "VARCHAR(20)", "description": "电话"}, {"name": "position", "type": "VARCHAR(100)", "description": "职位"}, {"name": "hire_date", "type": "DATE", "description": "入职日期"}, {"name": "salary", "type": "DECIMAL(10,2)", "description": "薪资"}, {"name": "status", "type": "ENUM", "description": "状态"}, {"name": "department_name", "type": "VARCHAR(100)", "description": "部门名称"}, {"name": "department_location", "type": "VARCHAR(200)", "description": "部门地点"}, {"name": "manager_name", "type": "VARCHAR(100)", "description": "直属经理姓名"}]',
'["员工完整信息查询", "按部门筛选员工"]',
'此视图已关联部门和经理信息'),

('v_project_overview', 'view', '项目概览视图，聚合项目团队信息',
'[{"name": "project_name", "type": "VARCHAR(200)", "description": "项目名称"}, {"name": "start_date", "type": "DATE", "description": "开始日期"}, {"name": "end_date", "type": "DATE", "description": "结束日期"}, {"name": "status", "type": "ENUM", "description": "项目状态"}, {"name": "priority", "type": "ENUM", "description": "优先级"}, {"name": "progress", "type": "INT", "description": "进度百分比"}, {"name": "department_name", "type": "VARCHAR(100)", "description": "负责部门"}, {"name": "project_manager_name", "type": "VARCHAR(100)", "description": "项目经理"}, {"name": "team_size", "type": "BIGINT", "description": "团队人数"}, {"name": "total_hours", "type": "DECIMAL(32,0)", "description": "总工时"}]',
'["项目概览查询", "项目进度统计", "团队规模统计"]',
'此视图已聚合团队和工时信息');

-- ============================================
-- 插入标准化规则
-- ============================================
INSERT INTO agent_standardization_rules (rule_type, pattern, standard_expression, description, examples, priority) VALUES

('date_conversion', '今天', '', '将"今天"转换为当前日期', '[{"input": "今天的考勤", "output": "当前日期的考勤记录"}]', 1),

('date_conversion', '昨天', '', '将"昨天"转换为前一天日期', '[{"input": "昨天的考勤", "output": "前一天日期的考勤记录"}]', 2),

('date_conversion', '明天', '', '将"明天"转换为后一天日期', '[{"input": "明天的会议", "output": "后一天日期的会议安排"}]', 3),

('date_conversion', '本月', '', '将"本月"转换为当前月份', '[{"input": "本月的考勤", "output": "当前月份的考勤记录"}]', 4),

('date_conversion', '上月', '', '将"上月"转换为上一个月', '[{"input": "上月的绩效", "output": "上一个月的绩效数据"}]', 5),

('date_conversion', '今年', '', '将"今年"转换为当前年份', '[{"input": "今年的培训", "output": "当前年份的培训记录"}]', 6),

('expression_conversion', '谁来了|谁打卡了|谁签到', '查询考勤记录', '将口语化考勤查询转换为标准查询', '[{"input": "今天谁来了", "output": "查询当前日期的考勤记录"}]', 1),

('expression_conversion', '做得怎么样|进度如何|进展', '查询项目进度', '将口语化项目查询转换为标准查询', '[{"input": "某项目做得怎么样", "output": "查询该项目的进度和状态"}]', 2),

('expression_conversion', '有多少人|一共多少人|总人数', '统计人数', '将口语化统计查询转换为标准查询', '[{"input": "某部门有多少人", "output": "统计该部门的员工数量"}]', 3),

('expression_conversion', '给我看看|查一下|告诉我|我想知道|帮我查', '查询', '移除口语化前缀', '[{"input": "给我看看某员工的信息", "output": "查询该员工的员工信息"}]', 4),

('expression_conversion', '谁的.*最高|谁的.*最多', '排名查询', '将排名类查询转换为标准查询', '[{"input": "谁的某属性最高", "output": "查询该属性最高的员工"}]', 5),

('expression_conversion', '怎么样|好不好|行不行', '状态查询', '将状态类查询转换为标准查询', '[{"input": "某项目怎么样", "output": "查询该项目的状态和进度"}]', 6);

-- ============================================
-- 插入输出格式配置
-- ============================================
INSERT INTO agent_output_formats (format_name, intent_type, template, field_mappings, description) VALUES

('attendance_list', 'attendance_query', 
'查询结果：{date}共有{count}人考勤\n\n详细记录：\n{records}',
'{"date": "考勤日期", "count": "考勤人数", "records": "考勤记录列表"}',
'考勤记录输出格式'),

('employee_list', 'employee_query',
'查询结果：共查询到{count}名员工\n\n员工信息：\n{records}',
'{"count": "员工数量", "records": "员工信息列表"}',
'员工信息输出格式'),

('project_list', 'project_query',
'查询结果：共查询到{count}个项目\n\n项目信息：\n{records}',
'{"count": "项目数量", "records": "项目信息列表"}',
'项目信息输出格式'),

('statistics_result', 'statistics_query',
'统计结果：\n\n{records}\n\n总计：{total}',
'{"records": "统计记录列表", "total": "汇总信息"}',
'统计结果输出格式'),

('department_stats', 'department_query',
'查询结果：\n\n{records}',
'{"records": "部门信息列表"}',
'部门信息输出格式');

-- ============================================
-- 插入约束条件
-- ============================================
INSERT INTO agent_constraints (constraint_name, constraint_type, constraint_value, description) VALUES

('date_completeness', 'validation', 
'{"rule": "有月或日时必须包含年份", "incomplete_message": "日期不完整，请补充年份信息"}',
'日期完整性校验规则'),

('result_limit', 'query',
'{"max_rows": 100, "message": "结果已限制为前100条"}',
'查询结果数量限制'),

('sensitive_fields', 'security',
'{"fields": ["salary", "phone", "email", "address", "emergency_contact", "emergency_phone"], "action": "mask"}',
'敏感字段脱敏规则'),

('sql_safety', 'security',
'{"forbidden_keywords": ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE"], "allowed_operations": ["SELECT"]}',
'SQL安全限制'),

('working_hours', 'business',
'{"start": "09:00:00", "end": "18:00:00", "late_threshold": "09:15:00", "early_leave_threshold": "17:45:00"}',
'工作时间定义');

-- ============================================
-- 创建更新时间触发器
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_agent_config_updated_at BEFORE UPDATE ON agent_config
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agent_intents_updated_at BEFORE UPDATE ON agent_intents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agent_tables_schema_updated_at BEFORE UPDATE ON agent_tables_schema
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agent_rules_updated_at BEFORE UPDATE ON agent_standardization_rules
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agent_output_formats_updated_at BEFORE UPDATE ON agent_output_formats
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agent_constraints_updated_at BEFORE UPDATE ON agent_constraints
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
