-- 插入标准化规则数据（通用描述性内容，无具体信息）
TRUNCATE TABLE agent_standardization_rules;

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
