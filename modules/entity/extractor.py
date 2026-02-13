"""
实体提取模块
从用户输入中提取日期、人员、部门、项目、状态等实体信息
"""

import re
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel
from datetime import datetime, timedelta
import sys

sys.path.insert(0, '/home/fengchen/projects/agent')

from utils.logger import StructuredLogger, get_logger


class DateEntity(BaseModel):
    """日期实体"""
    year: Optional[int] = None
    month: Optional[int] = None
    day: Optional[int] = None
    is_complete: bool = False
    is_range: bool = False
    formatted_date: str = ""
    missing_parts: List[str] = []
    validation_message: str = ""


class EntityExtractionResult(BaseModel):
    """实体提取结果"""
    date: Optional[DateEntity] = None
    persons: List[str] = []
    departments: List[str] = []
    projects: List[str] = []
    status: Optional[str] = None
    sort_by: Optional[str] = None
    sort_order: str = "DESC"
    limit: Optional[int] = None


class DateValidator:
    """日期验证器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("date_validator")
    
    def _validate_date_rules(
        self,
        year: Optional[int],
        month: Optional[int],
        day: Optional[int]
    ) -> Tuple[bool, bool, bool, List[str], str]:
        """验证日期规则"""
        has_month_or_day = month is not None or day is not None
        has_year = year is not None
        
        missing_parts = []
        
        if has_month_or_day and not has_year:
            missing_parts.append("年份")
            return False, False, False, missing_parts, "日期不完整：缺少年份信息"
        
        if year and month and day:
            return True, True, False, missing_parts, "完整日期"
        
        if year and month:
            return True, False, True, missing_parts, "月份范围查询"
        
        if year:
            return True, False, True, missing_parts, "年份范围查询"
        
        return True, False, False, missing_parts, "无日期信息"
    
    def check_completeness(
        self,
        year: Optional[int],
        month: Optional[int],
        day: Optional[int]
    ) -> Tuple[bool, List[str]]:
        """检查日期完整性"""
        has_month_or_day = month is not None or day is not None
        has_year = year is not None
        
        missing_parts = []
        
        if has_month_or_day and not has_year:
            if year is None:
                missing_parts.append("年份")
        
        is_complete = len(missing_parts) == 0 and (year is not None or month is not None or day is not None)
        
        return is_complete, missing_parts
    
    def format_date(self, year: Optional[int], month: Optional[int], day: Optional[int]) -> str:
        """格式化日期"""
        parts = []
        if year:
            parts.append(f"{year:04d}")
        if month:
            parts.append(f"{month:02d}")
        if day:
            parts.append(f"{day:02d}")
        return "-".join(parts) if parts else ""


class EntityExtractor:
    """实体提取器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("entity_extractor")
        self.date_validator = DateValidator(self.logger)
        
        self.status_keywords = {
            "active": ["进行中", "正在进行", "正在", "进行", "活跃", "运行中"],
            "in_progress": ["进行中", "正在进行", "正在", "处理中"],
            "completed": ["已完成", "完成", "结束", "完工", "完成度"],
            "planning": ["计划中", "计划", "规划", "筹备"],
            "on_hold": ["暂停", "挂起", "搁置"],
            "cancelled": ["取消", "终止", "作废"],
            "present": ["正常", "出勤", "在场"],
            "absent": ["缺勤", "缺席", "旷工"],
            "late": ["迟到"],
            "early_leave": ["早退"],
            "sick_leave": ["病假"],
            "vacation": ["年假", "休假", "请假"],
            "business_trip": ["出差"],
            "todo": ["待办", "待处理", "未开始"],
            "review": ["审核", "审查", "复核"]
        }
        
        self.sort_keywords = {
            "progress": ["进度最高", "完成度最高", "进度最好", "完成最多", "进度"],
            "salary": ["薪资最高", "工资最高", "薪水最高", "薪资"],
            "count": ["最多", "数量最多", "人数最多"],
            "date": ["最新", "最近", "最新日期", "最早"],
            "score": ["评分最高", "分数最高", "绩效最高", "成绩最好"]
        }
        
        self.limit_keywords = {
            1: ["哪一个", "哪个", "谁", "最高的是", "第一"],
            3: ["前三个", "前三名", "前三"],
            5: ["前五个", "前五名", "前五"],
            10: ["前十个", "前十名", "前十"]
        }
    
    def extract(self, text: str) -> EntityExtractionResult:
        """提取实体"""
        self.logger.start_step("extract_entities", {"text": text})
        
        result = EntityExtractionResult()
        
        date_entity = self._extract_date(text)
        result.date = date_entity
        
        result.status = self._extract_status(text)
        
        result.sort_by, result.sort_order = self._extract_sort(text)
        
        result.limit = self._extract_limit(text)
        
        result.persons = self._extract_persons(text)
        result.departments = self._extract_departments(text)
        result.projects = self._extract_projects(text)
        
        self.logger.end_step({
            "date": result.date.dict() if result.date else None,
            "status": result.status,
            "sort_by": result.sort_by,
            "sort_order": result.sort_order,
            "limit": result.limit,
            "persons": result.persons,
            "departments": result.departments,
            "projects": result.projects
        }, "success")
        
        return result
    
    def _extract_date(self, text: str) -> DateEntity:
        """提取日期（支持相对日期）"""
        self.logger.start_step("extract_date_components", {"text": text})
        
        year, month, day = None, None, None
        today = datetime.now()
        
        relative_date_patterns = [
            (r'(\d+)\s*天前', 'days_ago'),
            (r'(\d+)\s*天后', 'days_later'),
            (r'(\d+)\s*周前', 'weeks_ago'),
            (r'(\d+)\s*周后', 'weeks_later'),
            (r'(\d+)\s*个月前', 'months_ago'),
            (r'(\d+)\s*个月后', 'months_later'),
            (r'前天', 'day_before_yesterday'),
            (r'大前天', 'two_days_before_yesterday'),
            (r'昨天', 'yesterday'),
            (r'明天', 'tomorrow'),
            (r'后天', 'day_after_tomorrow'),
            (r'今天', 'today'),
            (r'上周', 'last_week'),
            (r'本周', 'this_week'),
            (r'下周', 'next_week'),
            (r'上月', 'last_month'),
            (r'本月', 'this_month'),
            (r'下月', 'next_month'),
            (r'去年', 'last_year'),
            (r'今年', 'this_year'),
            (r'明年', 'next_year'),
        ]
        
        relative_date_found = False
        
        for pattern, date_type in relative_date_patterns:
            match = re.search(pattern, text)
            if match:
                relative_date_found = True
                target_date = None
                
                if date_type == 'days_ago':
                    days = int(match.group(1))
                    target_date = today - timedelta(days=days)
                elif date_type == 'days_later':
                    days = int(match.group(1))
                    target_date = today + timedelta(days=days)
                elif date_type == 'weeks_ago':
                    weeks = int(match.group(1))
                    target_date = today - timedelta(weeks=weeks)
                elif date_type == 'weeks_later':
                    weeks = int(match.group(1))
                    target_date = today + timedelta(weeks=weeks)
                elif date_type == 'months_ago':
                    months = int(match.group(1))
                    target_date = self._subtract_months(today, months)
                elif date_type == 'months_later':
                    months = int(match.group(1))
                    target_date = self._add_months(today, months)
                elif date_type == 'day_before_yesterday':
                    target_date = today - timedelta(days=2)
                elif date_type == 'two_days_before_yesterday':
                    target_date = today - timedelta(days=3)
                elif date_type == 'yesterday':
                    target_date = today - timedelta(days=1)
                elif date_type == 'tomorrow':
                    target_date = today + timedelta(days=1)
                elif date_type == 'day_after_tomorrow':
                    target_date = today + timedelta(days=2)
                elif date_type == 'today':
                    target_date = today
                elif date_type == 'last_week':
                    start_of_last_week = today - timedelta(days=today.weekday() + 7)
                    target_date = start_of_last_week
                elif date_type == 'this_week':
                    start_of_this_week = today - timedelta(days=today.weekday())
                    target_date = start_of_this_week
                elif date_type == 'next_week':
                    start_of_next_week = today + timedelta(days=7 - today.weekday())
                    target_date = start_of_next_week
                elif date_type == 'last_month':
                    target_date = today.replace(day=1) - timedelta(days=1)
                    target_date = target_date.replace(day=1)
                elif date_type == 'this_month':
                    target_date = today.replace(day=1)
                elif date_type == 'next_month':
                    if today.month == 12:
                        target_date = today.replace(year=today.year + 1, month=1, day=1)
                    else:
                        target_date = today.replace(month=today.month + 1, day=1)
                elif date_type == 'last_year':
                    target_date = today.replace(year=today.year - 1, month=1, day=1)
                elif date_type == 'this_year':
                    target_date = today.replace(month=1, day=1)
                elif date_type == 'next_year':
                    target_date = today.replace(year=today.year + 1, month=1, day=1)
                
                if target_date:
                    year = target_date.year
                    month = target_date.month
                    day = target_date.day
                    break
        
        if not relative_date_found:
            year_match = re.search(r'(\d{4})\s*年', text)
            if year_match:
                year = int(year_match.group(1))
            
            month_match = re.search(r'(\d{1,2})\s*月', text)
            if month_match:
                month = int(month_match.group(1))
            
            day_match = re.search(r'(\d{1,2})\s*日', text)
            if day_match:
                day = int(day_match.group(1))
        
        is_valid, is_complete, is_range, missing_parts, message = self.date_validator._validate_date_rules(
            year, month, day
        )
        
        formatted_date = ""
        if is_complete or is_range:
            formatted_date = self.date_validator.format_date(year, month, day)
        
        result = DateEntity(
            year=year,
            month=month,
            day=day,
            is_complete=is_complete,
            is_range=is_range,
            formatted_date=formatted_date,
            missing_parts=missing_parts,
            validation_message=message
        )
        
        self.logger.end_step({
            "year": year,
            "month": month,
            "day": day,
            "is_complete": is_complete,
            "is_range": is_range,
            "missing_parts": missing_parts,
            "validation_message": message,
            "relative_date_found": relative_date_found
        }, "success")
        
        return result
    
    def _subtract_months(self, date: datetime, months: int) -> datetime:
        """减去月份"""
        month = date.month - months
        year = date.year
        while month <= 0:
            month += 12
            year -= 1
        day = min(date.day, self._days_in_month(year, month))
        return date.replace(year=year, month=month, day=day)
    
    def _add_months(self, date: datetime, months: int) -> datetime:
        """加上月份"""
        month = date.month + months
        year = date.year
        while month > 12:
            month -= 12
            year += 1
        day = min(date.day, self._days_in_month(year, month))
        return date.replace(year=year, month=month, day=day)
    
    def _days_in_month(self, year: int, month: int) -> int:
        """获取某月的天数"""
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        return (next_month - timedelta(days=1)).day
    
    def _extract_status(self, text: str) -> Optional[str]:
        """提取状态"""
        text_lower = text.lower()
        
        if "任务" in text or "待办" in text:
            for keyword in ["进行中", "正在进行", "正在", "处理中"]:
                if keyword in text_lower:
                    return "in_progress"
            for keyword in ["已完成", "完成"]:
                if keyword in text_lower:
                    return "completed"
        
        status_keywords_filtered = {
            "active": ["进行中", "正在进行", "正在", "进行", "活跃", "运行中"],
            "in_progress": ["进行中", "正在进行", "正在", "处理中"],
            "completed": ["已完成", "完成", "结束", "完工"],
            "planning": ["计划中", "计划", "规划", "筹备"],
            "on_hold": ["暂停", "挂起", "搁置"],
            "cancelled": ["取消", "终止", "作废"],
            "present": ["正常", "出勤", "在场"],
            "absent": ["缺勤", "缺席", "旷工"],
            "late": ["迟到"],
            "early_leave": ["早退"],
            "sick_leave": ["病假"],
            "vacation": ["年假", "休假", "请假"],
            "business_trip": ["出差"],
            "todo": ["待办", "待处理", "未开始"],
            "review": ["审核", "审查", "复核"]
        }
        
        for status, keywords in status_keywords_filtered.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return status
        
        return None
    
    def _extract_sort(self, text: str) -> Tuple[Optional[str], str]:
        """提取排序条件"""
        sort_by = None
        sort_order = "DESC"
        
        if "最低" in text or "最少" in text or "最早" in text:
            sort_order = "ASC"
        
        for field, keywords in self.sort_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    sort_by = field
                    break
            if sort_by:
                break
        
        return sort_by, sort_order
    
    def _extract_limit(self, text: str) -> Optional[int]:
        """提取结果数量限制"""
        for limit, keywords in self.limit_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return limit
        
        if "几个" in text or "多少" in text:
            return None
        
        return None
    
    def _extract_persons(self, text: str) -> List[str]:
        """提取人员姓名"""
        persons = []
        
        stop_words = ["项目", "部门", "任务", "查询", "统计", "进行", "正在", "完成", "进度", "状态", "的是", "哪个", "哪些", "几个", "最高", "最低", "最好", "上周", "本周", "下周", "上月", "本月", "下月", "去年", "今年", "明年", "今天", "昨天", "明天", "前天", "后天", "考勤", "情况", "签到", "签退", "打卡", "迟到", "早退", "请假", "出勤", "缺勤"]
        
        name_patterns = [
            r'([张王李赵刘陈杨黄周吴徐孙胡朱高林何郭马罗梁宋郑谢韩唐冯于董萧程曹袁邓许傅沈曾彭吕苏卢蒋蔡贾丁魏薛叶阎余潘杜戴夏钟汪田任姜范方石姚谭廖邹熊金陆郝孔白崔康毛邱秦江史顾侯邵孟龙万段漕钱汤尹黎易常武乔贺赖龚文][\u4e00-\u9fa5]{1,2})'
        ]
        
        for pattern in name_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if match and len(match) >= 2 and match not in persons:
                    has_stop_word = any(sw in match for sw in stop_words)
                    if not has_stop_word:
                        persons.append(match)
        
        return persons
    
    def _extract_departments(self, text: str) -> List[str]:
        """提取部门名称"""
        departments = []
        
        stop_words = ["上周", "本周", "下周", "上月", "本月", "下月", "去年", "今年", "明年", "今天", "昨天", "明天", "前天", "后天", "考勤", "情况", "统计", "查询"]
        
        dept_patterns = [
            r'([\u4e00-\u9fa5]{2,6}部)',
        ]
        
        for pattern in dept_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if match and match not in departments:
                    has_stop_word = any(sw in match for sw in stop_words)
                    if not has_stop_word:
                        departments.append(match)
        
        known_depts = ["技术部", "产品部", "运营部", "市场部", "销售部", "人力资源部", "财务部", "行政部", "研发部", "客服部", "国际业务部", "数据部", "安全部", "质量部", "研发中心"]
        for dept in known_depts:
            if dept in text and dept not in departments:
                departments.append(dept)
        
        return departments
    
    def _extract_projects(self, text: str) -> List[str]:
        """提取项目名称"""
        projects = []
        
        stop_words = ["现在", "目前", "哪些", "几个", "进行", "正在", "查询", "统计", "所有", "全部", "完成", "进度", "状态"]
        
        project_patterns = [
            r'([\u4e00-\u9fa5]{2,}系统)',
            r'([\u4e00-\u9fa5]{2,}平台)',
        ]
        
        for pattern in project_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if match and match not in projects:
                    has_stop_word = any(sw in match for sw in stop_words)
                    if not has_stop_word:
                        projects.append(match)
        
        return projects


def main():
    """测试实体提取功能"""
    extractor = EntityExtractor()
    
    test_cases = [
        "4天前有哪些人签到",
        "昨天谁迟到了",
        "上周的考勤情况",
        "3个月前有哪些人入职",
        "现在有几个项目正在进行",
        "目前正在进行的项目中完成度最高的是哪一个",
        "目前有哪些任务正在进行",
        "查询张伟在2025年1月的考勤",
        "技术部有多少人",
        "智能客服系统的进度如何"
    ]
    
    print("="*60)
    print("实体提取测试")
    print("="*60)
    
    for test_case in test_cases:
        print(f"\n输入: {test_case}")
        result = extractor.extract(test_case)
        if result.date:
            print(f"日期: {result.date.year}-{result.date.month}-{result.date.day} (完整:{result.date.is_complete})")
        print(f"状态: {result.status}")
        print(f"排序: {result.sort_by} {result.sort_order}")
        print(f"限制: {result.limit}")


if __name__ == "__main__":
    main()
