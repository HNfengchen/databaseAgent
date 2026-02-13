"""
意图识别模块
识别用户查询意图类型
"""

import re
from typing import Dict, Optional, List
from enum import Enum
from pydantic import BaseModel
import sys

sys.path.insert(0, '/home/fengchen/projects/agent')

from utils.logger import StructuredLogger, get_logger


class IntentType(str, Enum):
    """意图类型枚举"""
    ATTENDANCE_QUERY = "attendance_query"
    EMPLOYEE_QUERY = "employee_query"
    PROJECT_QUERY = "project_query"
    TASK_QUERY = "task_query"
    DEPARTMENT_QUERY = "department_query"
    STATISTICS_QUERY = "statistics_query"
    TRAINING_QUERY = "training_query"
    PERFORMANCE_QUERY = "performance_query"
    UNKNOWN = "unknown"


class IntentResult(BaseModel):
    """意图识别结果"""
    intent_type: IntentType
    confidence: float
    reason: str
    keywords: List[str] = []
    keywords_matched: List[str] = []


class IntentClassifier:
    """意图分类器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("intent_classifier")
        
        self.intent_keywords = {
            IntentType.ATTENDANCE_QUERY: [
                "考勤", "签到", "签退", "打卡", "出勤", "缺勤",
                "迟到", "早退", "请假", "加班", "工时", "谁来了"
            ],
            IntentType.EMPLOYEE_QUERY: [
                "员工", "同事", "人员", "姓名", "职位", "薪资",
                "入职", "离职", "部门成员", "基本信息", "联系方式"
            ],
            IntentType.PROJECT_QUERY: [
                "项目", "工程", "进度", "完成", "开发",
                "实施", "交付", "做得怎么样", "进展"
            ],
            IntentType.TASK_QUERY: [
                "任务", "待办", "工作项", "事项", "指派", "分配"
            ],
            IntentType.DEPARTMENT_QUERY: [
                "部门", "团队", "小组", "科室", "处室", "组织"
            ],
            IntentType.STATISTICS_QUERY: [
                "统计", "数量", "多少", "总计", "平均", "排名",
                "排行", "对比", "趋势", "一共", "总共有", "共有", "几个"
            ],
            IntentType.TRAINING_QUERY: [
                "培训", "学习", "课程", "证书", "培训记录"
            ],
            IntentType.PERFORMANCE_QUERY: [
                "绩效", "评分", "考核", "评价", "KPI"
            ]
        }
        
        self.intent_patterns = {
            IntentType.ATTENDANCE_QUERY: [
                r'.*考勤.*',
                r'.*签到.*',
                r'.*签退.*',
                r'.*打卡.*',
                r'.*出勤.*',
                r'.*迟到.*',
                r'.*早退.*',
                r'.*谁来了.*',
                r'.*请假.*'
            ],
            IntentType.EMPLOYEE_QUERY: [
                r'.*员工.*信息.*',
                r'.*查询.*员工.*',
                r'.*员工.*列表.*',
                r'.*有哪些人.*',
                r'.*基本信息.*',
                r'.*联系方式.*'
            ],
            IntentType.PROJECT_QUERY: [
                r'.*项目.*进度.*',
                r'.*项目.*状态.*',
                r'.*项目.*完成.*',
                r'.*做得怎么样.*',
                r'.*进展.*',
                r'.*几个项目.*',
                r'.*哪些项目.*',
                r'.*项目.*进行.*',
                r'.*项目.*'
            ],
            IntentType.TASK_QUERY: [
                r'.*任务.*',
                r'.*待办.*',
                r'.*工作项.*',
                r'.*事项.*'
            ],
            IntentType.STATISTICS_QUERY: [
                r'.*有多少.*人.*',
                r'.*一共有.*人.*',
                r'.*共有.*人.*',
                r'.*总共有.*人.*',
                r'.*多少人.*',
                r'.*统计.*',
                r'.*数量.*',
                r'.*几个.*'
            ]
        }
        
        self.priority_order = [
            IntentType.ATTENDANCE_QUERY,
            IntentType.TASK_QUERY,
            IntentType.PROJECT_QUERY,
            IntentType.STATISTICS_QUERY,
            IntentType.EMPLOYEE_QUERY,
            IntentType.DEPARTMENT_QUERY,
            IntentType.TRAINING_QUERY,
            IntentType.PERFORMANCE_QUERY
        ]
    
    def classify(self, text: str) -> IntentResult:
        """分类用户意图"""
        self.logger.start_step("classify_intent", {"text": text})
        
        try:
            intent_scores = self._calculate_scores(text)
            
            pattern_intent = self._pattern_matching(text)
            
            if pattern_intent and intent_scores.get(pattern_intent, 0) > 0:
                final_intent = pattern_intent
                confidence = min(0.95, intent_scores[pattern_intent] + 0.2)
            elif intent_scores:
                final_intent = max(intent_scores, key=intent_scores.get)
                confidence = intent_scores[final_intent]
            else:
                final_intent = IntentType.UNKNOWN
                confidence = 0.0
            
            matched_keywords = self._get_matched_keywords(text, final_intent)
            
            result = IntentResult(
                intent_type=final_intent,
                confidence=confidence,
                reason=self._generate_reason(final_intent, matched_keywords),
                keywords=matched_keywords,
                keywords_matched=matched_keywords
            )
            
            self.logger.end_step({
                "intent_type": result.intent_type.value,
                "confidence": result.confidence,
                "reason": result.reason,
                "keywords_matched": result.keywords_matched
            }, "success")
            
            return result
            
        except Exception as e:
            self.logger.end_step({}, "failed", str(e))
            raise
    
    def _calculate_scores(self, text: str) -> Dict[IntentType, float]:
        """计算各意图得分"""
        scores = {}
        
        for intent_type in self.priority_order:
            keywords = self.intent_keywords.get(intent_type, [])
            score = 0.0
            
            for keyword in keywords:
                if keyword in text:
                    score += 0.3
            
            if score > 0:
                scores[intent_type] = min(0.9, score)
        
        return scores
    
    def _pattern_matching(self, text: str) -> Optional[IntentType]:
        """模式匹配"""
        for intent_type in self.priority_order:
            patterns = self.intent_patterns.get(intent_type, [])
            for pattern in patterns:
                if re.search(pattern, text):
                    return intent_type
        
        return None
    
    def _get_matched_keywords(self, text: str, intent_type: IntentType) -> List[str]:
        """获取匹配的关键词"""
        matched = []
        keywords = self.intent_keywords.get(intent_type, [])
        
        for keyword in keywords:
            if keyword in text:
                matched.append(keyword)
        
        return matched
    
    def _generate_reason(self, intent_type: IntentType, keywords: List[str]) -> str:
        """生成判断理由"""
        intent_names = {
            IntentType.ATTENDANCE_QUERY: "考勤查询",
            IntentType.EMPLOYEE_QUERY: "员工查询",
            IntentType.PROJECT_QUERY: "项目查询",
            IntentType.TASK_QUERY: "任务查询",
            IntentType.DEPARTMENT_QUERY: "部门查询",
            IntentType.STATISTICS_QUERY: "统计查询",
            IntentType.TRAINING_QUERY: "培训查询",
            IntentType.PERFORMANCE_QUERY: "绩效查询",
            IntentType.UNKNOWN: "未知意图"
        }
        
        if keywords:
            return f"检测到关键词: {', '.join(keywords)}，判断为{intent_names[intent_type]}"
        else:
            return f"未检测到明确关键词，判断为{intent_names[intent_type]}"


def main():
    """测试意图识别功能"""
    classifier = IntentClassifier()
    
    test_cases = [
        "现在有几个项目正在进行",
        "目前正在进行的项目中完成度最高的是哪一个",
        "目前有哪些任务正在进行",
        "查询张伟在2025年1月的考勤",
        "技术部有多少人",
        "智能客服系统的进度如何"
    ]
    
    print("="*60)
    print("意图识别测试")
    print("="*60)
    
    for test_case in test_cases:
        print(f"\n输入: {test_case}")
        result = classifier.classify(test_case)
        print(f"意图类型: {result.intent_type.value}")
        print(f"置信度: {result.confidence:.2f}")
        print(f"理由: {result.reason}")


if __name__ == "__main__":
    main()
