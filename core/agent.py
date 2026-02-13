"""
数据库智能问答Agent主类
集成所有模块，实现完整的问答流程
"""

import sys
from typing import Dict, Any, Optional
from pydantic import BaseModel

sys.path.insert(0, '/home/fengchen/projects/agent')

from config.settings import settings
from config.prompts import DATE_INCOMPLETE_PROMPT
from modules.preprocessor.text_standardizer import TextPreprocessor, StandardizationResult
from modules.entity.extractor import EntityExtractor, EntityExtractionResult, DateEntity, DateValidator
from modules.intent.classifier import IntentClassifier, IntentType, IntentResult
from modules.query.generator import QueryGenerator, SQLQuery
from modules.executor.executor import QueryExecutor, QueryResult
from modules.formatter.formatter import ResultFormatter, FormattedResult
from utils.logger import StructuredLogger, get_logger


class AgentResponse(BaseModel):
    """Agent响应"""
    success: bool
    message: str
    formatted_result: Optional[FormattedResult] = None
    metadata: Dict[str, Any] = {}
    preprocessing: Optional[Dict[str, Any]] = None


class DatabaseQAAgent:
    """数据库智能问答Agent"""
    
    def __init__(self, enable_preprocessing: bool = True, logger: StructuredLogger = None):
        self.logger = logger or get_logger("database_qa_agent")
        self.enable_preprocessing = enable_preprocessing
        self.preprocessor = TextPreprocessor() if enable_preprocessing else None
        
        self.entity_extractor = EntityExtractor()
        self.intent_classifier = IntentClassifier()
        self.query_generator = QueryGenerator()
        self.query_executor = QueryExecutor()
        self.result_formatter = ResultFormatter()
        
        self.stats = {
            'total_queries': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'preprocessing_used': 0
        }
    
    def query(self, user_input: str) -> AgentResponse:
        """处理用户查询"""
        self.logger.start_step("agent_query", {"input": user_input})
        self.stats['total_queries'] += 1
        
        preprocessing_result = None
        processed_input = user_input
        
        if self.enable_preprocessing and self.preprocessor:
            try:
                preprocessing_result = self.preprocessor.preprocess(user_input)
                processed_input = preprocessing_result.standardized_text
                self.stats['preprocessing_used'] += 1
            except Exception as e:
                self.logger.log_step("preprocessing_error", {"error": str(e)}, {}, "failed", str(e))
                processed_input = user_input
        
        try:
            entities = self.entity_extractor.extract(processed_input)
            
            if preprocessing_result and preprocessing_result.entities_hint:
                entities = self._merge_entities_from_preprocessing(entities, preprocessing_result.entities_hint)
            
            date_check = self._check_date_validity(entities)
            if date_check['needs_prompt']:
                response = self._handle_incomplete_date_dict(date_check)
                self.logger.end_step({"status": "incomplete_date"}, "failed", "日期不完整")
                return response
            
            intent = self.intent_classifier.classify(processed_input)
            
            entities_dict = self._entities_to_dict(entities)
            
            sql_query = self.query_generator.generate(
                intent.intent_type,
                entities_dict
            )
            
            query_result = self.query_executor.execute_query(
                sql_query.sql,
                sql_query.params
            )
            
            formatted_result = self.result_formatter.format(
                query_result,
                intent.intent_type,
                entities_dict
            )
            
            self.stats['successful_queries'] += 1
            
            preprocessing_info = None
            if preprocessing_result:
                preprocessing_info = {
                    'original_text': preprocessing_result.original_text,
                    'standardized_text': preprocessing_result.standardized_text,
                    'intent_hint': preprocessing_result.intent_hint,
                    'confidence': preprocessing_result.confidence
                }
            
            self.logger.end_step({
                "status": "success",
                "intent": intent.intent_type.value,
                "row_count": query_result.row_count
            }, "success")
            
            return AgentResponse(
                success=True,
                message=formatted_result.text,
                formatted_result=formatted_result,
                metadata={
                    'intent': intent.dict(),
                    'entities': entities_dict,
                    'sql': sql_query.dict(),
                    'query_result': {
                        'success': query_result.success,
                        'row_count': query_result.row_count,
                        'execution_time': query_result.execution_time
                    }
                },
                preprocessing=preprocessing_info
            )
        
        except Exception as e:
            self.stats['failed_queries'] += 1
            self.logger.end_step({}, "failed", str(e))
            
            return AgentResponse(
                success=False,
                message=f"处理查询时出现错误: {str(e)}",
                metadata={'error': str(e)}
            )
    
    def _entities_to_dict(self, entities: EntityExtractionResult) -> Dict[str, Any]:
        """将实体对象转换为字典"""
        result = {
            'date': None,
            'persons': entities.persons or [],
            'departments': entities.departments or [],
            'projects': entities.projects or [],
            'status': entities.status,
            'sort_by': entities.sort_by,
            'sort_order': entities.sort_order,
            'limit': entities.limit
        }
        
        if entities.date:
            result['date'] = {
                'year': entities.date.year,
                'month': entities.date.month,
                'day': entities.date.day,
                'is_complete': entities.date.is_complete,
                'is_range': entities.date.is_range,
                'formatted_date': entities.date.formatted_date,
                'missing_parts': entities.date.missing_parts or [],
                'validation_message': entities.date.validation_message
            }
        
        return result
    
    def _check_date_validity(self, entities: EntityExtractionResult) -> Dict[str, Any]:
        """检查日期有效性"""
        result = {
            'needs_prompt': False,
            'year': None,
            'month': None,
            'day': None,
            'is_complete': True,
            'is_range': False,
            'missing_parts': [],
            'validation_message': ''
        }
        
        if not entities.date:
            return result
        
        result['year'] = entities.date.year
        result['month'] = entities.date.month
        result['day'] = entities.date.day
        result['is_complete'] = entities.date.is_complete
        result['is_range'] = entities.date.is_range
        result['missing_parts'] = entities.date.missing_parts or []
        result['validation_message'] = entities.date.validation_message or ''
        
        has_any_date_part = (
            entities.date.year is not None or 
            entities.date.month is not None or 
            entities.date.day is not None
        )
        
        if has_any_date_part and not entities.date.is_complete and not entities.date.is_range:
            result['needs_prompt'] = True
        
        return result
    
    def _merge_entities_from_preprocessing(self, entities: EntityExtractionResult, entities_hint: Dict[str, Any]) -> EntityExtractionResult:
        """从预处理结果合并实体信息"""
        if not entities_hint:
            return entities
        
        date_hint = entities_hint.get('date')
        if date_hint and isinstance(date_hint, dict):
            year = date_hint.get('year')
            month = date_hint.get('month')
            day = date_hint.get('day')
            
            if year is not None or month is not None or day is not None:
                if entities.date is None:
                    entities.date = DateEntity()
                
                if year is not None:
                    entities.date.year = year
                if month is not None:
                    entities.date.month = month
                if day is not None:
                    entities.date.day = day
                
                is_valid, is_complete, is_range, missing_parts, message = DateValidator(
                    self.logger
                )._validate_date_rules(
                    entities.date.year,
                    entities.date.month,
                    entities.date.day
                )
                
                entities.date.is_complete = is_complete
                entities.date.is_range = is_range
                entities.date.missing_parts = missing_parts
                entities.date.validation_message = message
                
                if is_complete or is_range:
                    entities.date.formatted_date = self._format_date(
                        entities.date.year,
                        entities.date.month,
                        entities.date.day
                    )
        
        persons_hint = entities_hint.get('persons')
        if persons_hint and isinstance(persons_hint, list):
            for person in persons_hint:
                if person and isinstance(person, str) and person not in entities.persons:
                    entities.persons.append(person)
        
        departments_hint = entities_hint.get('departments')
        if departments_hint and isinstance(departments_hint, list):
            for dept in departments_hint:
                if dept and isinstance(dept, str) and dept not in entities.departments:
                    entities.departments.append(dept)
        
        projects_hint = entities_hint.get('projects')
        if projects_hint and isinstance(projects_hint, list):
            for project in projects_hint:
                if project and isinstance(project, str) and project not in entities.projects:
                    entities.projects.append(project)
        
        return entities
    
    def _format_date(self, year: Optional[int], month: Optional[int], day: Optional[int]) -> str:
        """格式化日期"""
        parts = []
        if year:
            parts.append(f"{year:04d}")
        if month:
            parts.append(f"{month:02d}")
        if day:
            parts.append(f"{day:02d}")
        return "-".join(parts) if parts else ""
    
    def _handle_incomplete_date_dict(self, date_info: Dict[str, Any]) -> AgentResponse:
        """处理日期不完整的情况"""
        year = date_info['year'] if date_info['year'] else "缺失"
        month = f"{date_info['month']}月" if date_info['month'] else "缺失"
        day = f"{date_info['day']}日" if date_info['day'] else "缺失"
        
        missing_parts = "、".join(date_info['missing_parts'])
        
        message = DATE_INCOMPLETE_PROMPT.format(
            year=year,
            month=month,
            day=day,
            missing_parts=missing_parts
        )
        
        return AgentResponse(
            success=False,
            message=message,
            metadata={
                'reason': 'incomplete_date',
                'missing_parts': date_info['missing_parts']
            }
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self.stats.copy()
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        return self.query_executor.connector.test_connection()


def interactive_mode():
    """交互式模式"""
    agent = DatabaseQAAgent()
    
    print("\n" + "="*70)
    print("  全链路数据库智能问答Agent")
    print("="*70)
    print("\n欢迎使用数据库智能问答系统！")
    print("输入 'quit' 或 'exit' 退出系统。\n")
    
    if not agent.test_connection():
        print("❌ 数据库连接失败！")
        return
    
    print("✅ 数据库连接成功\n")
    
    while True:
        try:
            user_input = input("请输入您的问题: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n再见！")
                break
            
            if not user_input:
                continue
            
            print("\n处理中...\n")
            
            response = agent.query(user_input)
            
            print(response.message)
            print()
        
        except KeyboardInterrupt:
            print("\n\n再见！")
            break


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='数据库智能问答Agent')
    parser.add_argument('--interactive', '-i', action='store_true', help='交互式模式')
    parser.add_argument('--query', '-q', type=str, help='单次查询')
    
    args = parser.parse_args()
    
    if args.interactive:
        interactive_mode()
    elif args.query:
        agent = DatabaseQAAgent()
        response = agent.query(args.query)
        print(response.message)


if __name__ == "__main__":
    main()
