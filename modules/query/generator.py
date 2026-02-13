"""
数据库查询生成模块
根据意图和实体生成SQL查询语句
"""

import sys
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel
from enum import Enum

sys.path.insert(0, '/home/fengchen/projects/agent')

from modules.intent.classifier import IntentType
from utils.logger import StructuredLogger, get_logger


class SQLQuery(BaseModel):
    """SQL查询对象"""
    sql: str
    params: List = []
    explanation: str = ""
    target_tables: List[str] = []


class QueryGenerator:
    """查询生成器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("query_generator")
        
        self.templates = {
            IntentType.ATTENDANCE_QUERY: self._attendance_query_template,
            IntentType.EMPLOYEE_QUERY: self._employee_query_template,
            IntentType.PROJECT_QUERY: self._project_query_template,
            IntentType.TASK_QUERY: self._task_query_template,
            IntentType.DEPARTMENT_QUERY: self._department_query_template,
            IntentType.STATISTICS_QUERY: self._statistics_query_template,
            IntentType.TRAINING_QUERY: self._training_query_template,
            IntentType.PERFORMANCE_QUERY: self._performance_query_template,
            IntentType.UNKNOWN: self._unknown_query_template
        }
        
        self.status_mapping = {
            "active": "active",
            "completed": "completed",
            "planning": "planning",
            "on_hold": "on_hold",
            "cancelled": "cancelled",
            "present": "present",
            "absent": "absent",
            "late": "late",
            "early_leave": "early_leave",
            "sick_leave": "sick_leave",
            "vacation": "vacation",
            "business_trip": "business_trip",
            "todo": "todo",
            "in_progress": "in_progress",
            "review": "review"
        }
    
    def generate(
        self,
        intent_type: IntentType,
        entities: Dict,
        metadata: Optional[Dict] = None
    ) -> SQLQuery:
        """生成SQL查询"""
        intent_value = intent_type.value if hasattr(intent_type, 'value') else str(intent_type)
        
        self.logger.start_step("generate_sql", {
            "intent_type": intent_value,
            "entities": entities
        })
        
        try:
            generator = self.templates.get(intent_type, self._unknown_query_template)
            result = generator(entities, metadata)
            
            self.logger.end_step({
                "sql": result.sql[:200] + "..." if len(result.sql) > 200 else result.sql,
                "params": result.params,
                "explanation": result.explanation,
                "target_tables": result.target_tables
            }, "success")
            
            return result
            
        except Exception as e:
            self.logger.end_step({}, "failed", str(e))
            raise
    
    def _attendance_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """考勤查询模板"""
        date_entity = entities.get('date')
        persons = entities.get('persons', [])
        departments = entities.get('departments', [])
        status = entities.get('status')
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            e.name AS employee_name,
            e.position,
            d.name AS department_name,
            a.date,
            a.check_in_time,
            a.check_out_time,
            a.work_hours,
            a.status,
            a.notes
        FROM attendance a
        JOIN employees e ON a.employee_id = e.id
        LEFT JOIN departments d ON e.department_id = d.id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        if date_entity and isinstance(date_entity, dict):
            is_complete = date_entity.get('is_complete', False)
            is_range = date_entity.get('is_range', False)
            year = date_entity.get('year')
            month = date_entity.get('month')
            day = date_entity.get('day')
            
            if is_complete and year and month and day:
                where_conditions.append("a.date = %s")
                params.append(f"{year:04d}-{month:02d}-{day:02d}")
            elif is_range:
                if year and month:
                    where_conditions.append("YEAR(a.date) = %s AND MONTH(a.date) = %s")
                    params.extend([year, month])
                elif year:
                    where_conditions.append("YEAR(a.date) = %s")
                    params.append(year)
        
        if status and status in self.status_mapping:
            where_conditions.append("a.status = %s")
            params.append(self.status_mapping[status])
        
        if persons:
            placeholders = ', '.join(['%s'] * len(persons))
            where_conditions.append(f"e.name IN ({placeholders})")
            params.extend(persons)
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            where_conditions.append(f"d.name IN ({placeholders})")
            params.extend(departments)
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        sql_parts.append("ORDER BY a.date DESC, e.name")
        sql_parts.append("LIMIT 100")
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询考勤记录",
            target_tables=["attendance", "employees", "departments"]
        )
    
    def _employee_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """员工查询模板"""
        persons = entities.get('persons', [])
        departments = entities.get('departments', [])
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            e.id,
            e.name,
            e.email,
            e.phone,
            e.position,
            e.hire_date,
            e.salary,
            e.status,
            d.name AS department_name,
            d.location AS department_location
        FROM employees e
        LEFT JOIN departments d ON e.department_id = d.id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        if persons:
            placeholders = ', '.join(['%s'] * len(persons))
            where_conditions.append(f"e.name IN ({placeholders})")
            params.extend(persons)
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            where_conditions.append(f"d.name IN ({placeholders})")
            params.extend(departments)
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        sql_parts.append("ORDER BY e.name")
        sql_parts.append("LIMIT 100")
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询员工信息",
            target_tables=["employees", "departments"]
        )
    
    def _project_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """项目查询模板"""
        projects = entities.get('projects', [])
        departments = entities.get('departments', [])
        status = entities.get('status')
        sort_by = entities.get('sort_by')
        sort_order = entities.get('sort_order', 'DESC')
        limit = entities.get('limit') or 100
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            p.id,
            p.name AS project_name,
            p.description,
            p.start_date,
            p.end_date,
            p.status,
            p.priority,
            p.progress,
            d.name AS department_name,
            e.name AS project_manager_name,
            COUNT(DISTINCT ep.employee_id) AS team_size
        FROM projects p
        LEFT JOIN departments d ON p.department_id = d.id
        LEFT JOIN employees e ON p.project_manager_id = e.id
        LEFT JOIN employee_projects ep ON p.id = ep.project_id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        if status and status in self.status_mapping:
            where_conditions.append("p.status = %s")
            params.append(self.status_mapping[status])
        
        if projects:
            like_conditions = []
            for project in projects:
                like_conditions.append("p.name LIKE CONCAT('%', %s, '%')")
                params.append(project)
            where_conditions.append(f"({' OR '.join(like_conditions)})")
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            where_conditions.append(f"d.name IN ({placeholders})")
            params.extend(departments)
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        sql_parts.append("GROUP BY p.id")
        
        order_field = "p.start_date"
        if sort_by == "progress":
            order_field = "p.progress"
        elif sort_by == "date":
            order_field = "p.start_date"
        
        sql_parts.append(f"ORDER BY {order_field} {sort_order}")
        sql_parts.append(f"LIMIT %s")
        params.append(limit)
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询项目信息",
            target_tables=["projects", "departments", "employees", "employee_projects"]
        )
    
    def _task_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """任务查询模板"""
        status = entities.get('status')
        persons = entities.get('persons', [])
        sort_by = entities.get('sort_by')
        sort_order = entities.get('sort_order', 'DESC')
        limit = entities.get('limit') or 100
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            t.id,
            t.title,
            t.description,
            t.status,
            t.priority,
            t.due_date,
            t.estimated_hours,
            t.actual_hours,
            p.name AS project_name,
            e.name AS assigned_to_name
        FROM tasks t
        LEFT JOIN projects p ON t.project_id = p.id
        LEFT JOIN employees e ON t.assigned_to = e.id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        if status and status in self.status_mapping:
            where_conditions.append("t.status = %s")
            params.append(self.status_mapping[status])
        
        if persons:
            placeholders = ', '.join(['%s'] * len(persons))
            where_conditions.append(f"e.name IN ({placeholders})")
            params.extend(persons)
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        order_field = "t.due_date"
        if sort_by:
            order_field = "t.due_date"
        
        sql_parts.append(f"ORDER BY {order_field} {sort_order}")
        sql_parts.append(f"LIMIT %s")
        params.append(limit)
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询任务信息",
            target_tables=["tasks", "projects", "employees"]
        )
    
    def _department_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """部门查询模板"""
        departments = entities.get('departments', [])
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            d.id,
            d.name AS department_name,
            d.location,
            d.description,
            COUNT(e.id) AS employee_count
        FROM departments d
        LEFT JOIN employees e ON d.id = e.department_id
        """
        
        sql_parts.append(base_sql)
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            sql_parts.append(f"WHERE d.name IN ({placeholders})")
            params.extend(departments)
        
        sql_parts.append("GROUP BY d.id")
        sql_parts.append("ORDER BY d.name")
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询部门信息",
            target_tables=["departments", "employees"]
        )
    
    def _statistics_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """统计查询模板"""
        date_entity = entities.get('date')
        departments = entities.get('departments', [])
        status = entities.get('status')
        
        has_date = date_entity and (date_entity.get('is_complete') or date_entity.get('is_range'))
        
        if has_date:
            return self._attendance_statistics_template(date_entity, departments, status)
        else:
            return self._employee_statistics_template(departments)
    
    def _attendance_statistics_template(self, date_entity: Dict, departments: List[str], status: Optional[str]) -> SQLQuery:
        """考勤统计模板"""
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            d.name AS department_name,
            COUNT(DISTINCT e.id) AS total_employees,
            SUM(CASE WHEN a.status = 'present' THEN 1 ELSE 0 END) AS present_count,
            SUM(CASE WHEN a.status = 'late' THEN 1 ELSE 0 END) AS late_count,
            SUM(CASE WHEN a.status = 'absent' THEN 1 ELSE 0 END) AS absent_count,
            SUM(CASE WHEN a.status = 'vacation' THEN 1 ELSE 0 END) AS vacation_count
        FROM attendance a
        JOIN employees e ON a.employee_id = e.id
        LEFT JOIN departments d ON e.department_id = d.id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        is_complete = date_entity.get('is_complete', False)
        is_range = date_entity.get('is_range', False)
        year = date_entity.get('year')
        month = date_entity.get('month')
        day = date_entity.get('day')
        
        if is_complete and year and month and day:
            where_conditions.append("a.date = %s")
            params.append(f"{year:04d}-{month:02d}-{day:02d}")
        elif is_range:
            if year and month:
                where_conditions.append("YEAR(a.date) = %s AND MONTH(a.date) = %s")
                params.extend([year, month])
            elif year:
                where_conditions.append("YEAR(a.date) = %s")
                params.append(year)
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            where_conditions.append(f"d.name IN ({placeholders})")
            params.extend(departments)
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        sql_parts.append("GROUP BY d.id")
        sql_parts.append("ORDER BY d.name")
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="统计考勤情况",
            target_tables=["attendance", "employees", "departments"]
        )
    
    def _employee_statistics_template(self, departments: List[str]) -> SQLQuery:
        """员工统计模板"""
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            d.name AS department_name,
            COUNT(e.id) AS employee_count,
            AVG(e.salary) AS avg_salary,
            MIN(e.salary) AS min_salary,
            MAX(e.salary) AS max_salary
        FROM employees e
        RIGHT JOIN departments d ON e.department_id = d.id
        """
        
        sql_parts.append(base_sql)
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            sql_parts.append(f"WHERE d.name IN ({placeholders})")
            params.extend(departments)
        
        sql_parts.append("GROUP BY d.id")
        sql_parts.append("ORDER BY d.name")
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="统计各部门员工情况",
            target_tables=["employees", "departments"]
        )
    
    def _training_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """培训查询模板"""
        persons = entities.get('persons', [])
        status = entities.get('status')
        limit = entities.get('limit') or 100
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            tr.id,
            tr.training_name,
            tr.training_type,
            tr.provider,
            tr.start_date,
            tr.end_date,
            tr.duration_hours,
            tr.cost,
            tr.status,
            tr.score,
            e.name AS employee_name
        FROM training_records tr
        JOIN employees e ON tr.employee_id = e.id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        if persons:
            placeholders = ', '.join(['%s'] * len(persons))
            where_conditions.append(f"e.name IN ({placeholders})")
            params.extend(persons)
        
        if status and status in self.status_mapping:
            where_conditions.append("tr.status = %s")
            params.append(self.status_mapping[status])
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        sql_parts.append("ORDER BY tr.start_date DESC")
        sql_parts.append(f"LIMIT %s")
        params.append(limit)
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询培训记录",
            target_tables=["training_records", "employees"]
        )
    
    def _performance_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """绩效查询模板"""
        persons = entities.get('persons', [])
        departments = entities.get('departments', [])
        sort_by = entities.get('sort_by')
        sort_order = entities.get('sort_order', 'DESC')
        limit = entities.get('limit') or 100
        
        sql_parts = []
        params = []
        
        base_sql = """
        SELECT 
            pr.id,
            pr.review_period,
            pr.review_date,
            pr.overall_score,
            pr.technical_skills,
            pr.communication,
            pr.teamwork,
            pr.leadership,
            e.name AS employee_name,
            d.name AS department_name
        FROM performance_reviews pr
        JOIN employees e ON pr.employee_id = e.id
        LEFT JOIN departments d ON e.department_id = d.id
        """
        
        sql_parts.append(base_sql)
        
        where_conditions = []
        
        if persons:
            placeholders = ', '.join(['%s'] * len(persons))
            where_conditions.append(f"e.name IN ({placeholders})")
            params.extend(persons)
        
        if departments:
            placeholders = ', '.join(['%s'] * len(departments))
            where_conditions.append(f"d.name IN ({placeholders})")
            params.extend(departments)
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        order_field = "pr.review_date"
        if sort_by == "score":
            order_field = "pr.overall_score"
        
        sql_parts.append(f"ORDER BY {order_field} {sort_order}")
        sql_parts.append(f"LIMIT %s")
        params.append(limit)
        
        final_sql = "\n".join(sql_parts)
        
        return SQLQuery(
            sql=final_sql,
            params=params,
            explanation="查询绩效数据",
            target_tables=["performance_reviews", "employees", "departments"]
        )
    
    def _unknown_query_template(self, entities: Dict, metadata: Optional[Dict]) -> SQLQuery:
        """未知意图模板"""
        return SQLQuery(
            sql="SELECT '无法生成查询' AS message",
            params=[],
            explanation="未识别的意图类型，无法生成SQL查询",
            target_tables=[]
        )


def main():
    """测试查询生成功能"""
    generator = QueryGenerator()
    
    test_cases = [
        {
            "intent": IntentType.PROJECT_QUERY,
            "entities": {
                "date": None,
                "persons": [],
                "departments": [],
                "projects": [],
                "status": "active",
                "sort_by": "progress",
                "sort_order": "DESC",
                "limit": 1
            }
        },
        {
            "intent": IntentType.TASK_QUERY,
            "entities": {
                "date": None,
                "persons": [],
                "departments": [],
                "projects": [],
                "status": "in_progress",
                "sort_by": None,
                "sort_order": "DESC",
                "limit": 100
            }
        }
    ]
    
    print("="*60)
    print("SQL生成测试")
    print("="*60)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}:")
        print(f"意图: {test_case['intent'].value}")
        
        query = generator.generate(test_case['intent'], test_case['entities'])
        
        print(f"\n生成的SQL:")
        print(query.sql)
        print(f"\n参数: {query.params}")


if __name__ == "__main__":
    main()
