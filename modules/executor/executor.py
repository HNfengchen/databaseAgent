"""
查询执行模块
执行SQL查询并返回结果
"""

import sys
import time
import mysql.connector
from mysql.connector import Error as MySQLError
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from contextlib import contextmanager

sys.path.insert(0, '/home/fengchen/projects/agent')

from config.settings import settings
from utils.logger import StructuredLogger, get_logger


class QueryResult(BaseModel):
    """查询结果"""
    success: bool
    data: List[Dict[str, Any]] = []
    row_count: int = 0
    columns: List[str] = []
    error_message: Optional[str] = None
    execution_time: float = 0.0


class DatabaseConnector:
    """数据库连接器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("database_connector")
        self.config = {
            'host': settings.database.host,
            'port': settings.database.port,
            'user': settings.database.user,
            'password': settings.database.password,
            'database': settings.database.database
        }
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接（上下文管理器）"""
        self.logger.start_step("get_db_connection", {
            "host": self.config['host'],
            "database": self.config['database']
        })
        
        conn = None
        try:
            conn = mysql.connector.connect(**self.config)
            self.logger.end_step({
                "connected": conn.is_connected()
            }, "success")
            yield conn
        except MySQLError as e:
            self.logger.end_step({}, "failed", str(e))
            raise e
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        self.logger.start_step("test_db_connection", {})
        
        try:
            with self.get_connection() as conn:
                result = conn.is_connected()
                self.logger.end_step({"connected": result}, "success")
                return result
        except Exception as e:
            self.logger.end_step({}, "failed", str(e))
            return False


class QueryExecutor:
    """查询执行器"""
    
    def __init__(self, logger: StructuredLogger = None):
        self.logger = logger or get_logger("query_executor")
        self.connector = DatabaseConnector(self.logger)
    
    def execute_query(self, sql: str, params: List = None) -> QueryResult:
        """
        执行SQL查询
        
        Args:
            sql: SQL查询语句
            params: 查询参数
            
        Returns:
            QueryResult: 查询结果
        """
        self.logger.start_step("execute_query", {
            "sql": sql[:200] + "..." if len(sql) > 200 else sql,
            "params": params,
            "param_count": len(params) if params else 0
        })
        
        start_time = time.time()
        
        try:
            if not self.validate_sql(sql):
                raise ValueError("SQL安全验证失败：不允许的SQL语句")
            
            with self.connector.get_connection() as conn:
                cursor = conn.cursor(dictionary=True)
                
                if params:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
                
                results = cursor.fetchall()
                
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                
                cursor.close()
                
                execution_time = time.time() - start_time
                
                self.logger.end_step({
                    "success": True,
                    "row_count": len(results),
                    "columns": columns,
                    "execution_time_ms": execution_time * 1000
                }, "success")
                
                return QueryResult(
                    success=True,
                    data=results,
                    row_count=len(results),
                    columns=columns,
                    execution_time=execution_time
                )
        
        except MySQLError as e:
            execution_time = time.time() - start_time
            error_msg = f"数据库错误: {str(e)}"
            
            self.logger.end_step({
                "success": False,
                "execution_time_ms": execution_time * 1000
            }, "failed", error_msg)
            
            return QueryResult(
                success=False,
                error_message=error_msg,
                execution_time=execution_time
            )
        
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"执行错误: {str(e)}"
            
            self.logger.end_step({
                "success": False,
                "execution_time_ms": execution_time * 1000
            }, "failed", error_msg)
            
            return QueryResult(
                success=False,
                error_message=error_msg,
                execution_time=execution_time
            )
    
    def validate_sql(self, sql: str) -> bool:
        """
        验证SQL安全性
        
        Args:
            sql: SQL语句
            
        Returns:
            bool: 是否安全
        """
        sql_upper = sql.strip().upper()
        if not sql_upper.startswith('SELECT'):
            return False
        
        forbidden_keywords = [
            'INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER',
            'TRUNCATE', 'REPLACE', 'GRANT', 'REVOKE'
        ]
        
        for keyword in forbidden_keywords:
            if keyword in sql_upper:
                return False
        
        return True


def main():
    """测试查询执行功能"""
    executor = QueryExecutor()
    
    print("="*60)
    print("数据库连接测试")
    print("="*60)
    
    if executor.connector.test_connection():
        print("✅ 数据库连接成功")
    else:
        print("❌ 数据库连接失败")
        return
    
    print("\n" + "="*60)
    print("查询执行测试")
    print("="*60)
    
    test_queries = [
        {
            "sql": "SELECT COUNT(*) as count FROM employees",
            "params": [],
            "description": "查询员工总数"
        },
        {
            "sql": "SELECT name, position FROM employees LIMIT 5",
            "params": [],
            "description": "查询前5名员工"
        },
        {
            "sql": "SELECT COUNT(*) as count FROM attendance WHERE date = %s",
            "params": ['2025-01-21'],
            "description": "查询2025-01-21的考勤记录数"
        }
    ]
    
    for query in test_queries:
        print(f"\n{query['description']}:")
        print(f"SQL: {query['sql']}")
        print(f"参数: {query['params']}")
        
        result = executor.execute_query(query['sql'], query['params'])
        
        if result.success:
            print(f"✅ 查询成功")
            print(f"   行数: {result.row_count}")
            print(f"   耗时: {result.execution_time:.3f}秒")
            if result.data:
                print(f"   数据: {result.data[:3]}")
        else:
            print(f"❌ 查询失败: {result.error_message}")


if __name__ == "__main__":
    main()
