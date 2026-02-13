"""
应用场景配置表测试用例
验证数据表创建的正确性、数据插入的完整性以及数据格式对大模型的友好性
"""

import sys
import json
from typing import Dict, Any, List

sys.path.insert(0, '/home/fengchen/projects/agent')

from modules.context.business_context_db import BusinessContextDB
from utils.logger import get_logger


class ContextConfigTester:
    """配置表测试器"""
    
    def __init__(self):
        self.db = BusinessContextDB()
        self.test_results = []
    
    def run_all_tests(self):
        """运行所有测试"""
        print("="*70)
        print("  应用场景配置表测试")
        print("="*70)
        
        self.test_table_structure()
        self.test_agent_config()
        self.test_intents()
        self.test_tables_schema()
        self.test_standardization_rules()
        self.test_output_formats()
        self.test_constraints()
        self.test_llm_friendly_format()
        
        self.print_summary()
    
    def test_table_structure(self):
        """测试表结构"""
        print("\n[测试1] 表结构验证")
        
        try:
            context = self.db.get_full_context(force_refresh=True)
            
            checks = [
                ("agent配置存在", "agent" in context),
                ("current_context存在", "current_context" in context),
                ("supported_intents存在", "supported_intents" in context),
                ("database_schema存在", "database_schema" in context),
                ("standardization_rules存在", "standardization_rules" in context),
            ]
            
            for name, result in checks:
                status = "✅" if result else "❌"
                print(f"  {status} {name}")
                self.test_results.append({"test": name, "passed": result})
            
        except Exception as e:
            print(f"  ❌ 表结构测试失败: {e}")
            self.test_results.append({"test": "表结构验证", "passed": False, "error": str(e)})
    
    def test_agent_config(self):
        """测试Agent配置"""
        print("\n[测试2] Agent配置数据")
        
        try:
            context = self.db.get_full_context()
            agent = context.get("agent", {})
            
            checks = [
                ("Agent名称存在", "name" in agent),
                ("Agent版本存在", "version" in agent),
                ("Agent描述存在", "description" in agent),
                ("Agent能力列表存在", "capabilities" in agent and len(agent.get("capabilities", [])) > 0),
                ("Agent限制列表存在", "limitations" in agent and len(agent.get("limitations", [])) > 0),
            ]
            
            for name, result in checks:
                status = "✅" if result else "❌"
                print(f"  {status} {name}")
                self.test_results.append({"test": name, "passed": result})
            
            print(f"\n  Agent名称: {agent.get('name', 'N/A')}")
            print(f"  能力数量: {len(agent.get('capabilities', []))}")
            print(f"  限制数量: {len(agent.get('limitations', []))}")
            
        except Exception as e:
            print(f"  ❌ Agent配置测试失败: {e}")
            self.test_results.append({"test": "Agent配置", "passed": False, "error": str(e)})
    
    def test_intents(self):
        """测试意图配置"""
        print("\n[测试3] 意图类型数据")
        
        try:
            context = self.db.get_full_context()
            intents = context.get("supported_intents", [])
            
            print(f"  意图数量: {len(intents)}")
            
            required_intents = ["attendance_query", "employee_query", "project_query", 
                               "department_query", "statistics_query"]
            
            intent_names = [i.get("name") for i in intents]
            
            for intent_name in required_intents:
                exists = intent_name in intent_names
                status = "✅" if exists else "❌"
                print(f"  {status} 意图 '{intent_name}' 存在")
                self.test_results.append({"test": f"意图{intent_name}", "passed": exists})
            
            for intent in intents[:3]:
                print(f"\n  意图: {intent.get('name')}")
                print(f"    描述: {intent.get('description')}")
                print(f"    关键词数量: {len(intent.get('keywords', []))}")
                print(f"    示例数量: {len(intent.get('example_queries', []))}")
                print(f"    相关表: {intent.get('related_tables', [])}")
            
        except Exception as e:
            print(f"  ❌ 意图配置测试失败: {e}")
            self.test_results.append({"test": "意图配置", "passed": False, "error": str(e)})
    
    def test_tables_schema(self):
        """测试表结构配置"""
        print("\n[测试4] 数据库表结构数据")
        
        try:
            context = self.db.get_full_context()
            tables = context.get("database_schema", {}).get("tables", [])
            
            print(f"  表数量: {len(tables)}")
            
            required_tables = ["employees", "departments", "attendance", "projects"]
            table_names = [t.get("name") for t in tables]
            
            for table_name in required_tables:
                exists = table_name in table_names
                status = "✅" if exists else "❌"
                print(f"  {status} 表 '{table_name}' 存在")
                self.test_results.append({"test": f"表{table_name}", "passed": exists})
            
            for table in tables[:2]:
                print(f"\n  表: {table.get('name')}")
                print(f"    描述: {table.get('description', '')[:50]}...")
                print(f"    字段数量: {len(table.get('key_fields', []))}")
            
        except Exception as e:
            print(f"  ❌ 表结构配置测试失败: {e}")
            self.test_results.append({"test": "表结构配置", "passed": False, "error": str(e)})
    
    def test_standardization_rules(self):
        """测试标准化规则"""
        print("\n[测试5] 标准化规则数据")
        
        try:
            context = self.db.get_full_context()
            rules = context.get("standardization_rules", {})
            
            date_rules = rules.get("date_conversion", [])
            expr_rules = rules.get("expression_conversion", [])
            
            print(f"  日期转换规则数量: {len(date_rules)}")
            print(f"  表达转换规则数量: {len(expr_rules)}")
            
            checks = [
                ("日期转换规则存在", len(date_rules) > 0),
                ("表达转换规则存在", len(expr_rules) > 0),
                ("今天规则存在", any("今天" in r.get("pattern", "") for r in date_rules)),
                ("昨天规则存在", any("昨天" in r.get("pattern", "") for r in date_rules)),
                ("考勤查询转换存在", any("考勤" in r.get("standard", "") for r in expr_rules)),
            ]
            
            for name, result in checks:
                status = "✅" if result else "❌"
                print(f"  {status} {name}")
                self.test_results.append({"test": name, "passed": result})
            
            print("\n  日期转换规则示例:")
            for rule in date_rules[:3]:
                print(f"    - {rule.get('pattern')}: {rule.get('description')}")
            
            print("\n  表达转换规则示例:")
            for rule in expr_rules[:3]:
                print(f"    - {rule.get('pattern')} → {rule.get('standard', '')}")
            
        except Exception as e:
            print(f"  ❌ 标准化规则测试失败: {e}")
            self.test_results.append({"test": "标准化规则", "passed": False, "error": str(e)})
    
    def test_output_formats(self):
        """测试输出格式配置"""
        print("\n[测试6] 输出格式配置")
        
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            from config.settings import settings
            
            config = {
                'host': settings.database.metadata_host,
                'port': settings.database.metadata_port,
                'user': settings.database.metadata_user,
                'password': settings.database.metadata_password,
                'database': settings.database.metadata_database
            }
            
            with psycopg2.connect(**config) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT COUNT(*) as count FROM agent_output_formats")
                    result = cursor.fetchone()
                    count = result["count"]
                    
                    print(f"  输出格式数量: {count}")
                    
                    cursor.execute("SELECT format_name, intent_type, description FROM agent_output_formats")
                    formats = cursor.fetchall()
                    
                    for fmt in formats:
                        print(f"    - {fmt['format_name']} ({fmt['intent_type']}): {fmt['description']}")
                    
                    self.test_results.append({"test": "输出格式配置", "passed": count > 0})
            
        except Exception as e:
            print(f"  ❌ 输出格式测试失败: {e}")
            self.test_results.append({"test": "输出格式配置", "passed": False, "error": str(e)})
    
    def test_constraints(self):
        """测试约束条件"""
        print("\n[测试7] 约束条件配置")
        
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            from config.settings import settings
            
            config = {
                'host': settings.database.metadata_host,
                'port': settings.database.metadata_port,
                'user': settings.database.metadata_user,
                'password': settings.database.metadata_password,
                'database': settings.database.metadata_database
            }
            
            with psycopg2.connect(**config) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT COUNT(*) as count FROM agent_constraints")
                    result = cursor.fetchone()
                    count = result["count"]
                    
                    print(f"  约束条件数量: {count}")
                    
                    cursor.execute("SELECT constraint_name, constraint_type FROM agent_constraints")
                    constraints = cursor.fetchall()
                    
                    for c in constraints:
                        print(f"    - {c['constraint_name']} ({c['constraint_type']})")
                    
                    self.test_results.append({"test": "约束条件配置", "passed": count > 0})
            
        except Exception as e:
            print(f"  ❌ 约束条件测试失败: {e}")
            self.test_results.append({"test": "约束条件配置", "passed": False, "error": str(e)})
    
    def test_llm_friendly_format(self):
        """测试大模型友好性"""
        print("\n[测试8] 大模型友好性验证")
        
        try:
            context = self.db.get_full_context()
            
            checks = []
            
            json_str = json.dumps(context, ensure_ascii=False, indent=2)
            json_valid = True
            try:
                json.loads(json_str)
            except:
                json_valid = False
            checks.append(("JSON格式有效", json_valid))
            
            has_chinese = any(ord(c) > 127 for c in json_str)
            checks.append(("包含中文描述", has_chinese))
            
            intent_has_keywords = all(
                len(i.get("keywords", [])) > 0 
                for i in context.get("supported_intents", [])
            )
            checks.append(("意图有关键词", intent_has_keywords))
            
            intent_has_examples = all(
                len(i.get("example_queries", [])) > 0 
                for i in context.get("supported_intents", [])
            )
            checks.append(("意图有示例", intent_has_examples))
            
            table_has_fields = all(
                len(t.get("key_fields", [])) > 0 
                for t in context.get("database_schema", {}).get("tables", [])
            )
            checks.append(("表有字段描述", table_has_fields))
            
            for name, result in checks:
                status = "✅" if result else "❌"
                print(f"  {status} {name}")
                self.test_results.append({"test": name, "passed": result})
            
            print(f"\n  上下文JSON大小: {len(json_str)} 字符")
            
        except Exception as e:
            print(f"  ❌ 大模型友好性测试失败: {e}")
            self.test_results.append({"test": "大模型友好性", "passed": False, "error": str(e)})
    
    def print_summary(self):
        """打印测试摘要"""
        print("\n" + "="*70)
        print("  测试摘要")
        print("="*70)
        
        total = len(self.test_results)
        passed = sum(1 for r in self.test_results if r["passed"])
        failed = total - passed
        
        print(f"\n总测试数: {total}")
        print(f"通过: {passed}")
        print(f"失败: {failed}")
        print(f"通过率: {passed/total*100:.1f}%" if total > 0 else "N/A")
        
        if failed > 0:
            print("\n失败的测试:")
            for r in self.test_results:
                if not r["passed"]:
                    print(f"  - {r['test']}: {r.get('error', '未知错误')}")


def main():
    tester = ContextConfigTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()
