"""
文本标准化处理器
使用大模型将用户多样化的表达方式转换为统一的话语体系
从数据库读取业务上下文信息
"""

import json
import re
from typing import Dict, Optional, Any
from pydantic import BaseModel
from datetime import datetime
import sys

sys.path.insert(0, '/home/fengchen/projects/agent')

from modules.preprocessor.llm_client import OllamaClient, LLMResponse
from modules.context.business_context_db import BusinessContextDB
from utils.logger import StructuredLogger, get_logger


class StandardizationResult(BaseModel):
    """标准化结果"""
    original_text: str
    standardized_text: str
    intent_hint: Optional[str] = None
    entities_hint: Dict[str, Any] = {}
    confidence: float = 0.0
    success: bool = True
    error_message: Optional[str] = None


class TextStandardizer:
    """文本标准化器"""
    
    def __init__(
        self,
        llm_client: Optional[OllamaClient] = None,
        context_db: Optional[BusinessContextDB] = None,
        logger: StructuredLogger = None
    ):
        self.logger = logger or get_logger("text_standardizer")
        self.llm_client = llm_client or OllamaClient()
        self.context_db = context_db or BusinessContextDB(self.logger)
        self.current_date = datetime.now()
    
    def _get_current_time_info(self) -> Dict[str, Any]:
        """获取当前时间信息"""
        yesterday = self.current_date.replace(day=self.current_date.day - 1) if self.current_date.day > 1 else self.current_date
        tomorrow = self.current_date.replace(day=self.current_date.day + 1)
        
        return {
            "current_date": self.current_date.strftime('%Y年%m月%d日'),
            "current_year": self.current_date.year,
            "current_month": self.current_date.month,
            "current_day": self.current_date.day,
            "yesterday": yesterday.strftime('%Y年%m月%d日'),
            "tomorrow": tomorrow.strftime('%Y年%m月%d日'),
            "this_month": self.current_date.strftime('%Y年%m月'),
        }
    
    def _build_standardization_prompt(self, user_input: str) -> str:
        """构建标准化提示词"""
        time_info = self._get_current_time_info()
        
        try:
            context = self.context_db.get_full_context()
        except Exception as e:
            self.logger.log_step("load_context", {}, {}, "failed", str(e))
            context = {}
        
        agent_info = context.get("agent", {})
        intents = context.get("supported_intents", [])
        tables = context.get("database_schema", {}).get("tables", [])
        rules = context.get("standardization_rules", {})
        
        intent_list = []
        for intent in intents:
            keywords_str = ", ".join(intent.get("keywords", [])[:5])
            intent_list.append(f"- {intent['name']}: {intent['description']} (关键词: {keywords_str})")
        intent_text = "\n".join(intent_list) if intent_list else "- attendance_query: 考勤查询\n- employee_query: 员工查询\n- project_query: 项目查询\n- statistics_query: 统计查询"
        
        table_list = []
        for table in tables[:5]:
            fields = table.get("key_fields", [])
            field_names = ", ".join([f["name"] for f in fields[:3]]) if fields else ""
            table_list.append(f"表名: {table['name']} - {table['description']}\n  关键字段: {field_names}")
        table_text = "\n".join(table_list) if table_list else "表名: employees, departments, attendance, projects"
        
        date_rules = rules.get("date_conversion", [])
        expr_rules = rules.get("expression_conversion", [])
        
        prompt = f"""你是一个专业的企业数据库查询文本标准化助手。

【当前时间信息】
- 当前日期: {time_info['current_date']}
- 昨天: {time_info['yesterday']}
- 本月: {time_info['this_month']}

【Agent应用场景】
应用名称: {agent_info.get('name', '企业数据库智能问答Agent')}
应用描述: {agent_info.get('description', '')}

【支持的意图类型】
{intent_text}

【数据库表结构】
{table_text}

【标准化规则】
1. 日期转换: "今天"→"{time_info['current_date']}", "昨天"→"{time_info['yesterday']}"
2. 不完整日期保持原样，如"1月21日"保持不变
3. 表达转换: "谁来了"→"查询考勤记录", "做得怎么样"→"查询项目进度"

【用户输入】
{user_input}

请返回JSON格式:
{{
    "standardized_text": "标准化后的查询语句",
    "intent_hint": "意图类型",
    "entities_hint": {{"date": {{"year": null, "month": null, "day": null}}, "persons": [], "departments": [], "projects": []}},
    "confidence": 0.95
}}
"""
        return prompt
    
    def standardize(self, user_input: str) -> StandardizationResult:
        """标准化用户输入"""
        self.logger.start_step("standardize_text", {"input": user_input})
        
        prompt = self._build_standardization_prompt(user_input)
        
        try:
            response = self.llm_client.generate(
                prompt=prompt,
                temperature=0.3,
                max_tokens=500
            )
            
            if not response.success:
                self.logger.end_step({}, "failed", response.error_message)
                return StandardizationResult(
                    original_text=user_input,
                    standardized_text=user_input,
                    success=False,
                    error_message=response.error_message
                )
            
            content = response.content.strip()
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)
            else:
                data = json.loads(content)
            
            result = StandardizationResult(
                original_text=user_input,
                standardized_text=data.get('standardized_text', user_input),
                intent_hint=data.get('intent_hint'),
                entities_hint=data.get('entities_hint', {}),
                confidence=data.get('confidence', 0.5),
                success=True
            )
            
            self.logger.end_step({
                "standardized_text": result.standardized_text,
                "intent_hint": result.intent_hint,
                "entities_hint": result.entities_hint,
                "confidence": result.confidence
            }, "success")
            
            return result
        
        except json.JSONDecodeError as e:
            self.logger.end_step({}, "failed", str(e))
            return StandardizationResult(
                original_text=user_input,
                standardized_text=user_input,
                confidence=0.3,
                success=True,
                error_message=f"JSON解析失败: {str(e)}"
            )
        except Exception as e:
            self.logger.end_step({}, "failed", str(e))
            raise


class TextPreprocessor:
    """文本预处理器"""
    
    def __init__(
        self,
        llm_client: Optional[OllamaClient] = None,
        context_db: Optional[BusinessContextDB] = None,
        logger: StructuredLogger = None
    ):
        self.logger = logger or get_logger("text_preprocessor")
        self.standardizer = TextStandardizer(llm_client, context_db, self.logger)
    
    def preprocess(self, user_input: str) -> StandardizationResult:
        """预处理用户输入"""
        self.logger.start_step("preprocess", {"input": user_input})
        
        cleaned_text = self._clean_text(user_input)
        result = self.standardizer.standardize(cleaned_text)
        
        self.logger.end_step({
            "original": user_input,
            "cleaned": cleaned_text,
            "standardized": result.standardized_text
        }, "success" if result.success else "failed", result.error_message)
        
        return result
    
    def _clean_text(self, text: str) -> str:
        """清洗文本"""
        text = ' '.join(text.split())
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s\-\.\,\?\!，。？！、：；""''（）【】]', '', text)
        return text.strip()
