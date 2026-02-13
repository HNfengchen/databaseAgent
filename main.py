#!/usr/bin/env python3
"""
全链路数据库智能问答Agent
主入口文件
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from core.agent import DatabaseQAAgent, interactive_mode


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='全链路数据库智能问答Agent',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 交互式模式
  python main.py --interactive
  
  # 单次查询
  python main.py --query "在2025年1月21日有哪些人考勤"
  
  # 运行测试
  python main.py --test
        """
    )
    
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='启动交互式模式'
    )
    
    parser.add_argument(
        '--query', '-q',
        type=str,
        help='执行单次查询'
    )
    
    parser.add_argument(
        '--test', '-t',
        action='store_true',
        help='运行测试用例'
    )
    
    args = parser.parse_args()
    
    if args.interactive:
        interactive_mode()
    elif args.query:
        agent = DatabaseQAAgent()
        response = agent.query(args.query)
        print("\n" + "="*70)
        print("查询结果")
        print("="*70)
        print(response.message)
        print()
    elif args.test:
        from core.agent import run_tests
        run_tests()
    else:
        # 默认显示帮助信息
        parser.print_help()
        print("\n快速开始:")
        print("  python main.py --interactive    # 启动交互式模式")
        print("  python main.py --test           # 运行测试用例")


if __name__ == "__main__":
    main()
