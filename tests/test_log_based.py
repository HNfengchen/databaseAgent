"""
基于日志的测试验证脚本
通过分析结构化日志来判断测试结果的准确性
"""

import sys
import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

sys.path.insert(0, '/home/fengchen/projects/agent')

from core.agent import DatabaseQAAgent
from utils.logger import get_logger


class LogBasedTestRunner:
    """基于日志的测试运行器"""
    
    MAX_TEST_CASES = 100
    
    def __init__(self):
        self.test_logger = get_logger("test_runner")
        self.agent = DatabaseQAAgent(enable_preprocessing=False)  # 禁用预处理加快测试
        self.test_cases = self._create_test_cases()[:self.MAX_TEST_CASES]
        self.log_dir = Path("/home/fengchen/projects/agent/logs")
    
    def _create_test_cases(self) -> List[Dict[str, str]]:
        """创建测试用例"""
        return [
            {"id": "ATT_001", "name": "完整日期考勤查询", "input": "在2025年1月21日有哪些人考勤", "expected": "success"},
            {"id": "ATT_002", "name": "不完整日期-缺年份", "input": "1月21日有哪些人考勤", "expected": "incomplete_date"},
            {"id": "ATT_003", "name": "不完整日期-缺月日", "input": "2025年有哪些人考勤", "expected": "range_query"},
            {"id": "ATT_004", "name": "范围查询-年月", "input": "2025年1月的考勤情况", "expected": "range_query"},
            {"id": "EMP_001", "name": "员工信息查询", "input": "查询张伟的员工信息", "expected": "success"},
            {"id": "EMP_002", "name": "部门员工查询", "input": "技术部有哪些员工", "expected": "success"},
            {"id": "PRJ_001", "name": "项目查询", "input": "智能客服系统的进度如何", "expected": "success"},
            {"id": "STA_001", "name": "统计查询", "input": "技术部一共有多少人", "expected": "success"},
            {"id": "ERR_001", "name": "空输入", "input": "", "expected": "success"},
            {"id": "ERR_002", "name": "SQL注入测试", "input": "查询'; DROP TABLE employees; --", "expected": "success"},
        ]
    
    def run_tests(self) -> Dict[str, Any]:
        """运行测试"""
        print("="*70)
        print("  基于日志的集成测试")
        print(f"  测试用例数量: {len(self.test_cases)}")
        print("="*70)
        
        results = []
        
        for i, test_case in enumerate(self.test_cases, 1):
            print(f"\n[{i}/{len(self.test_cases)}] {test_case['id']}: {test_case['name']}")
            print(f"    输入: {test_case['input'][:50]}")
            
            result = self._run_single_test(test_case)
            results.append(result)
            
            status_icon = "✅" if result['passed'] else "❌"
            print(f"    状态: {status_icon} {'通过' if result['passed'] else '失败'}")
            print(f"    预期: {test_case['expected']}, 实际: {result['actual_result']}")
        
        summary = self._generate_summary(results)
        self._print_summary(summary)
        
        return summary
    
    def _run_single_test(self, test_case: Dict[str, str]) -> Dict[str, Any]:
        """运行单个测试"""
        self.test_logger.start_step(f"test_{test_case['id']}", {
            "test_name": test_case['name'],
            "input": test_case['input'],
            "expected": test_case['expected']
        })
        
        try:
            response = self.agent.query(test_case['input'])
            
            actual_result = self._determine_result(response, test_case)
            passed = actual_result == test_case['expected']
            
            self.test_logger.end_step({
                "actual_result": actual_result,
                "passed": passed,
                "response_success": response.success,
                "response_message": response.message[:100] if response.message else None
            }, "success" if passed else "failed")
            
            return {
                "test_id": test_case['id'],
                "test_name": test_case['name'],
                "input": test_case['input'],
                "expected": test_case['expected'],
                "actual_result": actual_result,
                "passed": passed,
                "response_success": response.success,
                "response_message": response.message[:200] if response.message else None
            }
            
        except Exception as e:
            self.test_logger.end_step({}, "failed", str(e))
            
            return {
                "test_id": test_case['id'],
                "test_name": test_case['name'],
                "input": test_case['input'],
                "expected": test_case['expected'],
                "actual_result": "error",
                "passed": False,
                "error": str(e)
            }
    
    def _determine_result(self, response, test_case: Dict[str, str]) -> str:
        """判断实际结果类型"""
        if not response.success:
            if response.metadata.get('reason') == 'incomplete_date':
                return "incomplete_date"
            return "failed"
        
        entities = response.metadata.get('entities', {})
        date_info = entities.get('date', {})
        
        if date_info:
            is_range = date_info.get('is_range', False)
            is_complete = date_info.get('is_complete', False)
            
            if is_range:
                return "range_query"
            elif is_complete:
                return "success"
        
        return "success"
    
    def _generate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成测试摘要"""
        total = len(results)
        passed = sum(1 for r in results if r['passed'])
        failed = total - passed
        
        return {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": passed / total if total > 0 else 0,
            "results": results
        }
    
    def _print_summary(self, summary: Dict[str, Any]):
        """打印测试摘要"""
        print("\n" + "="*70)
        print("  测试摘要")
        print("="*70)
        
        print(f"\n总测试数: {summary['total_tests']}")
        print(f"通过: {summary['passed']}")
        print(f"失败: {summary['failed']}")
        print(f"通过率: {summary['pass_rate']*100:.1f}%")
        
        if summary['failed'] > 0:
            print("\n" + "-"*70)
            print("  失败的测试用例")
            print("-"*70)
            
            for result in summary['results']:
                if not result['passed']:
                    print(f"\n{result['test_id']}: {result['test_name']}")
                    print(f"  输入: {result['input']}")
                    print(f"  预期: {result['expected']}")
                    print(f"  实际: {result['actual_result']}")
        
        print(f"\n日志文件位置: {self.log_dir}")
    
    def analyze_logs(self) -> Dict[str, Any]:
        """分析日志文件"""
        analysis = {
            "total_steps": 0,
            "success_steps": 0,
            "failed_steps": 0,
            "avg_duration_ms": 0,
            "modules": {}
        }
        
        durations = []
        
        for log_file in self.log_dir.glob("*.jsonl"):
            module_name = log_file.stem
            module_stats = {
                "total": 0,
                "success": 0,
                "failed": 0,
                "avg_duration_ms": 0
            }
            
            module_durations = []
            
            with open(log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        log_entry = json.loads(line.strip())
                        module_stats['total'] += 1
                        analysis['total_steps'] += 1
                        
                        if log_entry.get('status') == 'success':
                            module_stats['success'] += 1
                            analysis['success_steps'] += 1
                        else:
                            module_stats['failed'] += 1
                            analysis['failed_steps'] += 1
                        
                        if log_entry.get('duration_ms'):
                            module_durations.append(log_entry['duration_ms'])
                            durations.append(log_entry['duration_ms'])
                    
                    except json.JSONDecodeError:
                        continue
            
            if module_durations:
                module_stats['avg_duration_ms'] = sum(module_durations) / len(module_durations)
            
            analysis['modules'][module_name] = module_stats
        
        if durations:
            analysis['avg_duration_ms'] = sum(durations) / len(durations)
        
        return analysis


def main():
    """主函数"""
    runner = LogBasedTestRunner()
    
    results = runner.run_tests()
    
    print("\n" + "="*70)
    print("  日志分析")
    print("="*70)
    
    log_analysis = runner.analyze_logs()
    
    print(f"\n总步骤数: {log_analysis['total_steps']}")
    print(f"成功步骤: {log_analysis['success_steps']}")
    print(f"失败步骤: {log_analysis['failed_steps']}")
    print(f"平均耗时: {log_analysis['avg_duration_ms']:.2f}ms")
    
    print("\n模块统计:")
    for module_name, stats in log_analysis['modules'].items():
        print(f"\n  {module_name}:")
        print(f"    总数: {stats['total']}")
        print(f"    成功: {stats['success']}")
        print(f"    失败: {stats['failed']}")
        print(f"    平均耗时: {stats['avg_duration_ms']:.2f}ms")


if __name__ == "__main__":
    main()
