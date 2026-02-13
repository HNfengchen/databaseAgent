"""
结果格式化模块
将查询结果格式化为自然语言回复
"""

import sys
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

sys.path.insert(0, '/home/fengchen/projects/agent')

from utils.logger import StructuredLogger, get_logger


class FormattedResult(BaseModel):
    """格式化结果"""
    text: str
    table: Optional[str] = None
    summary: Optional[str] = None
    metadata: Dict[str, Any] = {}


class ResultFormatter:
    """结果格式化器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("result_formatter")
    
    def format(self, query_result: Any, intent_type: Any, entities: Dict) -> FormattedResult:
        """
        格式化查询结果
        
        Args:
            query_result: 查询结果对象
            intent_type: 意图类型
            entities: 实体字典
            
        Returns:
            FormattedResult: 格式化结果
        """
        self.logger.start_step("format_result", {
            "query_success": query_result.success if hasattr(query_result, 'success') else False,
            "row_count": query_result.row_count if hasattr(query_result, 'row_count') else 0
        })
        
        try:
            if not query_result.success:
                result = self._format_error(query_result.error_message)
                self.logger.end_step({"status": "error"}, "success")
                return result
            
            if query_result.row_count == 0:
                result = self._format_empty_result(entities)
                self.logger.end_step({"status": "empty"}, "success")
                return result
            
            formatter_map = {
                "attendance_query": self._format_attendance_result,
                "employee_query": self._format_employee_result,
                "project_query": self._format_project_result,
                "department_query": self._format_department_result,
                "statistics_query": self._format_statistics_result
            }
            
            intent_value = intent_type.value if hasattr(intent_type, 'value') else str(intent_type)
            formatter = formatter_map.get(intent_value, self._format_default_result)
            
            result = formatter(query_result, entities)
            
            self.logger.end_step({
                "status": "success",
                "text_length": len(result.text)
            }, "success")
            
            return result
            
        except Exception as e:
            self.logger.end_step({}, "failed", str(e))
            return self._format_error(str(e))
    
    def _format_attendance_result(self, query_result: Any, entities: Dict) -> FormattedResult:
        """格式化考勤查询结果"""
        data = query_result.data
        date_entity = entities.get('date')
        
        if date_entity and isinstance(date_entity, dict):
            is_complete = date_entity.get('is_complete', False)
            formatted_date = date_entity.get('formatted_date', '')
            date_str = formatted_date if is_complete else "指定日期"
        else:
            date_str = "指定日期"
        
        summary = f"{date_str}共有{len(data)}人考勤"
        
        text_lines = [f"查询结果：{summary}\n"]
        text_lines.append("详细记录：")
        
        for i, record in enumerate(data, 1):
            name = record.get('employee_name', '未知')
            check_in = record.get('check_in_time', '--:--')
            check_out = record.get('check_out_time', '--:--')
            status = record.get('status', '未知')
            work_hours = record.get('work_hours', 0)
            
            text_lines.append(
                f"{i}. {name} - 签到: {check_in}, 签退: {check_out}, "
                f"工时: {work_hours}小时, 状态: {self._translate_status(status)}"
            )
        
        text = "\n".join(text_lines)
        
        table = self._generate_table(data, [
            ('employee_name', '姓名'),
            ('department_name', '部门'),
            ('check_in_time', '签到时间'),
            ('check_out_time', '签退时间'),
            ('work_hours', '工时'),
            ('status', '状态')
        ])
        
        return FormattedResult(
            text=text,
            table=table,
            summary=summary,
            metadata={'row_count': len(data)}
        )
    
    def _format_employee_result(self, query_result: Any, entities: Dict) -> FormattedResult:
        """格式化员工查询结果"""
        data = query_result.data
        
        summary = f"共查询到{len(data)}名员工"
        
        text_lines = [f"查询结果：{summary}\n"]
        text_lines.append("员工信息：")
        
        for i, record in enumerate(data, 1):
            name = record.get('name', '未知')
            position = record.get('position', '未知')
            dept = record.get('department_name', '未知')
            status = record.get('status', 'active')
            
            text_lines.append(
                f"{i}. {name} - 职位: {position}, 部门: {dept}, 状态: {self._translate_status(status)}"
            )
        
        text = "\n".join(text_lines)
        
        table = self._generate_table(data, [
            ('name', '姓名'),
            ('position', '职位'),
            ('department_name', '部门'),
            ('email', '邮箱'),
            ('status', '状态')
        ])
        
        return FormattedResult(
            text=text,
            table=table,
            summary=summary,
            metadata={'row_count': len(data)}
        )
    
    def _format_project_result(self, query_result: Any, entities: Dict) -> FormattedResult:
        """格式化项目查询结果"""
        data = query_result.data
        
        summary = f"共查询到{len(data)}个项目"
        
        text_lines = [f"查询结果：{summary}\n"]
        text_lines.append("项目信息：")
        
        for i, record in enumerate(data, 1):
            name = record.get('project_name', '未知')
            status = record.get('status', '未知')
            progress = record.get('progress', 0)
            dept = record.get('department_name', '未知')
            
            text_lines.append(
                f"{i}. {name} - 状态: {self._translate_status(status)}, "
                f"进度: {progress}%, 部门: {dept}"
            )
        
        text = "\n".join(text_lines)
        
        table = self._generate_table(data, [
            ('project_name', '项目名称'),
            ('status', '状态'),
            ('priority', '优先级'),
            ('progress', '进度'),
            ('department_name', '负责部门')
        ])
        
        return FormattedResult(
            text=text,
            table=table,
            summary=summary,
            metadata={'row_count': len(data)}
        )
    
    def _format_department_result(self, query_result: Any, entities: Dict) -> FormattedResult:
        """格式化部门查询结果"""
        data = query_result.data
        
        summary = f"共查询到{len(data)}个部门"
        
        text_lines = [f"查询结果：{summary}\n"]
        text_lines.append("部门信息：")
        
        for i, record in enumerate(data, 1):
            name = record.get('department_name', '未知')
            location = record.get('location', '未知')
            employee_count = record.get('employee_count', 0)
            
            text_lines.append(
                f"{i}. {name} - 地点: {location}, 员工数: {employee_count}"
            )
        
        text = "\n".join(text_lines)
        
        return FormattedResult(
            text=text,
            summary=summary,
            metadata={'row_count': len(data)}
        )
    
    def _format_statistics_result(self, query_result: Any, entities: Dict) -> FormattedResult:
        """格式化统计查询结果"""
        data = query_result.data
        
        if not data:
            return self._format_empty_result(entities)
        
        first_record = data[0]
        
        if 'employee_count' in first_record:
            return self._format_employee_statistics(data, entities)
        elif 'present_count' in first_record:
            return self._format_attendance_statistics(data, entities)
        else:
            return self._format_default_result(query_result, entities)
    
    def _format_employee_statistics(self, data: List[Dict], entities: Dict) -> FormattedResult:
        """格式化员工统计结果"""
        departments = entities.get('departments', [])
        
        if departments:
            summary = f"{', '.join(departments)}的员工统计"
        else:
            summary = "各部门员工统计"
        
        text_lines = [f"查询结果：{summary}\n"]
        text_lines.append("统计信息：\n")
        
        total_employees = 0
        for i, record in enumerate(data, 1):
            dept = record.get('department_name', '未知')
            count = record.get('employee_count', 0)
            avg_salary = record.get('avg_salary', 0) or 0
            total_employees += count
            
            text_lines.append(
                f"{i}. {dept}: {count}人, 平均薪资: {avg_salary:.0f}元"
            )
        
        text_lines.append(f"\n总计: {total_employees}人")
        
        text = "\n".join(text_lines)
        
        return FormattedResult(
            text=text,
            summary=summary,
            metadata={'row_count': len(data), 'total_employees': total_employees}
        )
    
    def _format_attendance_statistics(self, data: List[Dict], entities: Dict) -> FormattedResult:
        """格式化考勤统计结果"""
        date_entity = entities.get('date')
        
        if date_entity and isinstance(date_entity, dict):
            formatted_date = date_entity.get('formatted_date', '')
            is_range = date_entity.get('is_range', False)
            if is_range:
                year = date_entity.get('year')
                month = date_entity.get('month')
                if year and month:
                    date_str = f"{year}年{month}月"
                elif year:
                    date_str = f"{year}年"
                else:
                    date_str = "指定时间"
            else:
                date_str = formatted_date or "指定日期"
        else:
            date_str = "指定日期"
        
        summary = f"{date_str}的考勤统计"
        
        text_lines = [f"查询结果：{summary}\n"]
        text_lines.append("统计信息：\n")
        
        total_present = 0
        total_late = 0
        total_absent = 0
        
        for i, record in enumerate(data, 1):
            dept = record.get('department_name', '全部')
            present = record.get('present_count', 0) or 0
            late = record.get('late_count', 0) or 0
            absent = record.get('absent_count', 0) or 0
            vacation = record.get('vacation_count', 0) or 0
            
            total_present += present
            total_late += late
            total_absent += absent
            
            text_lines.append(
                f"{i}. {dept}: 出勤{present}人, 迟到{late}人, 缺勤{absent}人, 请假{vacation}人"
            )
        
        text_lines.append(f"\n汇总: 出勤{total_present}人, 迟到{total_late}人, 缺勤{total_absent}人")
        
        text = "\n".join(text_lines)
        
        return FormattedResult(
            text=text,
            summary=summary,
            metadata={'row_count': len(data)}
        )
    
    def _format_default_result(self, query_result: Any, entities: Dict) -> FormattedResult:
        """默认格式化"""
        data = query_result.data
        
        summary = f"查询到{len(data)}条记录"
        
        text_lines = [f"查询结果：{summary}"]
        
        for i, record in enumerate(data[:10], 1):
            text_lines.append(f"{i}. {record}")
        
        if len(data) > 10:
            text_lines.append(f"... 还有{len(data) - 10}条记录")
        
        text = "\n".join(text_lines)
        
        return FormattedResult(
            text=text,
            summary=summary,
            metadata={'row_count': len(data)}
        )
    
    def _format_error(self, error_message: str) -> FormattedResult:
        """格式化错误信息"""
        text = f"查询失败：{error_message}\n\n请检查您的查询条件或联系管理员。"
        
        return FormattedResult(
            text=text,
            metadata={'error': error_message}
        )
    
    def _format_empty_result(self, entities: Dict) -> FormattedResult:
        """格式化空结果"""
        text = "查询完成，但未找到匹配的记录。\n\n"
        text += "可能的原因：\n"
        text += "1. 日期不存在或无考勤记录\n"
        text += "2. 员工/部门/项目不存在\n"
        text += "3. 查询条件过于严格\n\n"
        text += "建议：\n"
        text += "- 检查日期是否正确\n"
        text += "- 尝试调整查询条件\n"
        text += "- 联系管理员确认数据"
        
        return FormattedResult(
            text=text,
            metadata={'empty': True}
        )
    
    def _generate_table(self, data: List[Dict], columns: List[tuple]) -> str:
        """生成表格"""
        if not data:
            return ""
        
        col_widths = {}
        for col_key, col_name in columns:
            max_width = len(col_name)
            for row in data:
                value = str(row.get(col_key, ''))
                max_width = max(max_width, len(value))
            col_widths[col_key] = max_width + 2
        
        header = "|"
        separator = "|"
        for col_key, col_name in columns:
            width = col_widths[col_key]
            header += f" {col_name:<{width-2}} |"
            separator += f"{'-' * (width-1)}|"
        
        rows = []
        for row in data:
            row_str = "|"
            for col_key, _ in columns:
                width = col_widths[col_key]
                value = str(row.get(col_key, ''))
                row_str += f" {value:<{width-2}} |"
            rows.append(row_str)
        
        table = f"{header}\n{separator}\n" + "\n".join(rows)
        
        return table
    
    def _translate_status(self, status: str) -> str:
        """翻译状态"""
        status_map = {
            'active': '在职',
            'inactive': '离职',
            'on_leave': '休假',
            'terminated': '已终止',
            'present': '正常',
            'absent': '缺勤',
            'late': '迟到',
            'early_leave': '早退',
            'sick_leave': '病假',
            'vacation': '年假',
            'business_trip': '出差',
            'planning': '计划中',
            'completed': '已完成',
            'on_hold': '暂停',
            'cancelled': '已取消'
        }
        
        return status_map.get(status, status)


def main():
    """测试结果格式化功能"""
    from modules.executor.executor import QueryResult
    from modules.intent.classifier import IntentType
    
    formatter = ResultFormatter()
    
    mock_result = QueryResult(
        success=True,
        data=[
            {
                'employee_name': '张伟',
                'department_name': '技术部',
                'check_in_time': '09:00:00',
                'check_out_time': '18:00:00',
                'work_hours': 9.0,
                'status': 'present'
            },
            {
                'employee_name': '李娜',
                'department_name': '技术部',
                'check_in_time': '09:15:00',
                'check_out_time': '18:30:00',
                'work_hours': 9.25,
                'status': 'late'
            }
        ],
        row_count=2,
        columns=['employee_name', 'department_name', 'check_in_time', 'check_out_time', 'work_hours', 'status']
    )
    
    entities = {
        'date': {'year': 2025, 'month': 1, 'day': 21, 'is_complete': True, 'formatted_date': '2025-01-21'},
        'persons': [],
        'departments': [],
        'projects': []
    }
    
    result = formatter.format(mock_result, IntentType.ATTENDANCE_QUERY, entities)
    
    print("="*60)
    print("结果格式化测试")
    print("="*60)
    print("\n文本回复:")
    print(result.text)
    print("\n摘要:")
    print(result.summary)


if __name__ == "__main__":
    main()
