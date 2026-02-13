"""
业务上下文数据库模块
从PostgreSQL数据库读取业务上下文信息
"""

import sys
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

sys.path.insert(0, '/home/fengchen/projects/agent')

import psycopg2
from psycopg2.extras import RealDictCursor

from config.settings import settings
from utils.logger import StructuredLogger, get_logger


class BusinessContextDB:
    """业务上下文数据库管理器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("business_context_db")
        self.config = {
            'host': settings.database.metadata_host,
            'port': settings.database.metadata_port,
            'user': settings.database.metadata_user,
            'password': settings.database.metadata_password,
            'database': settings.database.metadata_database
        }
        self._context_cache: Optional[Dict[str, Any]] = None
        self._cache_time: Optional[datetime] = None
        self._cache_ttl = 300
    
    def _get_connection(self):
        """获取PostgreSQL数据库连接"""
        return psycopg2.connect(**self.config)
    
    def get_full_context(self, force_refresh: bool = False) -> Dict[str, Any]:
        """获取完整的业务上下文"""
        now = datetime.now()
        
        if not force_refresh and self._context_cache and self._cache_time:
            if (now - self._cache_time).total_seconds() < self._cache_ttl:
                return self._context_cache
        
        self.logger.start_step("get_full_context", {"force_refresh": force_refresh})
        
        try:
            context = {
                "agent": {},
                "current_context": {},
                "supported_intents": [],
                "database_schema": {"tables": []},
                "standardization_rules": {
                    "date_conversion": [],
                    "expression_conversion": []
                }
            }
            
            with self._get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    
                    cursor.execute("SELECT config_key, config_value FROM agent_config")
                    for row in cursor.fetchall():
                        if row["config_key"] == "agent_info":
                            context["agent"] = row["config_value"]
                        elif row["config_key"] == "current_context":
                            context["current_context"] = row["config_value"]
                    
                    cursor.execute("""
                        SELECT intent_name, description, keywords, example_queries, related_tables, priority
                        FROM agent_intents 
                        WHERE is_active = TRUE 
                        ORDER BY priority
                    """)
                    for row in cursor.fetchall():
                        keywords = row["keywords"] if row["keywords"] else []
                        if isinstance(keywords, str):
                            keywords = json.loads(keywords)
                        
                        example_queries = row["example_queries"] if row["example_queries"] else []
                        if isinstance(example_queries, str):
                            example_queries = json.loads(example_queries)
                        
                        related_tables = row["related_tables"] if row["related_tables"] else []
                        if isinstance(related_tables, str):
                            related_tables = json.loads(related_tables)
                        
                        context["supported_intents"].append({
                            "name": row["intent_name"],
                            "description": row["description"],
                            "keywords": keywords,
                            "example_queries": example_queries,
                            "related_tables": related_tables
                        })
                    
                    cursor.execute("""
                        SELECT table_name, table_type, description, key_fields, common_queries, business_rules
                        FROM agent_tables_schema
                    """)
                    for row in cursor.fetchall():
                        key_fields = row["key_fields"] if row["key_fields"] else []
                        if isinstance(key_fields, str):
                            key_fields = json.loads(key_fields)
                        
                        common_queries = row["common_queries"] if row["common_queries"] else []
                        if isinstance(common_queries, str):
                            common_queries = json.loads(common_queries)
                        
                        context["database_schema"]["tables"].append({
                            "name": row["table_name"],
                            "table_type": row.get("table_type", "table"),
                            "description": row["description"],
                            "key_fields": key_fields,
                            "common_queries": common_queries,
                            "business_rules": row.get("business_rules", "")
                        })
                    
                    cursor.execute("""
                        SELECT rule_type, pattern, standard_expression, description, examples
                        FROM agent_standardization_rules
                        WHERE is_active = TRUE
                        ORDER BY priority
                    """)
                    for row in cursor.fetchall():
                        rule_data = {
                            "pattern": row["pattern"],
                            "description": row["description"] or ""
                        }
                        if row["standard_expression"]:
                            rule_data["standard"] = row["standard_expression"]
                        if row["examples"]:
                            examples = row["examples"]
                            if isinstance(examples, str):
                                examples = json.loads(examples)
                            rule_data["examples"] = examples
                        
                        if row["rule_type"] == "date_conversion":
                            context["standardization_rules"]["date_conversion"].append(rule_data)
                        elif row["rule_type"] == "expression_conversion":
                            context["standardization_rules"]["expression_conversion"].append(rule_data)
            
            self._context_cache = context
            self._cache_time = now
            
            self.logger.end_step({
                "intents_count": len(context["supported_intents"]),
                "tables_count": len(context["database_schema"]["tables"]),
                "rules_count": len(context["standardization_rules"]["date_conversion"]) + len(context["standardization_rules"]["expression_conversion"])
            }, "success")
            
            return context
            
        except Exception as e:
            self.logger.end_step({}, "failed", str(e))
            return self._get_default_context()

    def get_intents(self) -> List[Dict[str, Any]]:
        """获取支持的意图列表"""
        context = self.get_full_context()
        return context.get("supported_intents", [])
    
    def get_tables_schema(self) -> List[Dict[str, Any]]:
        """获取数据库表结构"""
        context = self.get_full_context()
        return context.get("database_schema", {}).get("tables", [])
    
    def get_standardization_rules(self) -> Dict[str, List]:
        """获取标准化规则"""
        context = self.get_full_context()
        return context.get("standardization_rules", {})


if __name__ == "__main__":
    test_connection()
