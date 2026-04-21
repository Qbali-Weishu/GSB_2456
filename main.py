#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import os
import sys
from typing import Dict, Any, List

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from performance_evaluator.config import Config, create_default_config
from performance_evaluator.parser import parse_all_sheets
from performance_evaluator.matcher import NameMatcher, consolidate_employee_data
from performance_evaluator.calculator import PerformanceCalculator
from performance_evaluator.exporter import DataExporter, prepare_export_data
from performance_evaluator.stats import RatingStatistics, analyze_ratings
from performance_evaluator.generator import generate_test_data


def ask_missing_score_strategy(missing_info: List[Dict[str, Any]]) -> str:
    """
    询问用户如何处理缺失的分数
    
    Args:
        missing_info: 缺失分数的员工信息列表
    
    Returns:
        用户选择的策略
    """
    print()
    print("=" * 60)
    print("发现缺失分数的员工记录")
    print("=" * 60)
    print()
    
    # 显示缺失分数的员工信息
    for info in missing_info[:10]:  # 最多显示 10 条
        print(f"  姓名: {info['姓名']}")
        print(f"  来源文件: {info['来源文件']}")
        print(f"  缺失维度: {', '.join(info['缺失维度'])}")
        print()
    
    if len(missing_info) > 10:
        print(f"  ... 还有 {len(missing_info) - 10} 条记录")
        print()
    
    print("请选择处理策略:")
    print("  1. 使用默认分数 (default_score)")
    print("  2. 跳过缺失维度，按实际维度计算权重 (权重归一化)")
    print("  3. 全部使用 0 分")
    print("  4. 取消处理")
    print()
    
    while True:
        choice = input("请输入选项 (1-4): ").strip()
        
        if choice == '1':
            return 'default'
        elif choice == '2':
            return 'skip'
        elif choice == '3':
            return 'zero'
        elif choice == '4':
            return 'cancel'
        else:
            print("无效的选项，请重新输入。")


def process_command(args):
    """处理评分表命令"""
    print("=" * 60)
    print("开始处理绩效考核评分表")
    print("=" * 60)
    print()
    
    # 1. 加载配置
    print("1. 加载配置...")
    config = Config(args.config)
    print(f"   维度权重: {config.get_dimensions()}")
    print(f"   评级阈值: {config.get_rating_thresholds()}")
    print(f"   最低评级: {config.get_lowest_rating()}")
    print(f"   评级顺序: {config.get_rating_order()}")
    print(f"   默认分数: {config.get_default_score()}")
    print()
    
    # 如果命令行指定了 missing-strategy，覆盖配置中的设置
    if args.missing_strategy:
        config.set_missing_score_strategy(args.missing_strategy)
        print(f"   使用命令行指定的缺失分数策略: {args.missing_strategy}")
    else:
        print(f"   缺失分数策略: {config.get_missing_score_strategy()}")
    print()
    
    # 2. 解析所有评分表
    print("2. 解析评分表文件...")
    input_dir = args.input_dir
    if not os.path.exists(input_dir):
        print(f"错误: 输入目录不存在: {input_dir}")
        return
    
    all_employees, parsing_results = parse_all_sheets(input_dir, config)
    print(f"   共解析到 {len(all_employees)} 条有效员工记录")
    print()
    
    if len(all_employees) == 0:
        print("警告: 没有解析到任何有效员工记录！")
        return
    
    # 3. 姓名模糊匹配和合并
    print("3. 姓名模糊匹配和数据合并...")
    matcher = NameMatcher(threshold=config.get_matching_threshold())
    merged = matcher.merge_employees_by_name(all_employees)
    consolidated = consolidate_employee_data(merged)
    print(f"   合并后共有 {len(consolidated)} 名唯一员工")
    print()
    
    # 4. 计算加权总分和评级
    print("4. 计算加权总分和评级...")
    calculator = PerformanceCalculator(config)
    
    # 第一次计算，收集缺失分数信息
    calculated_employees = prepare_export_data(consolidated, calculator)
    missing_info = calculator.get_missing_scores_info()
    
    # 如果有缺失分数，并且策略是 "ask"，询问用户
    if missing_info and config.get_missing_score_strategy() == 'ask':
        strategy = ask_missing_score_strategy(missing_info)
        
        if strategy == 'cancel':
            print("用户取消处理。")
            return
        
        # 根据用户选择更新策略
        if strategy == 'zero':
            # 修改配置，使用 0 分作为默认分数
            config.config['default_score'] = 0
            config.config['missing_score_strategy'] = 'default'
        else:
            config.config['missing_score_strategy'] = strategy
        
        # 重新计算
        print(f"\n使用策略: {strategy} 重新计算...")
        calculator = PerformanceCalculator(config)
        calculated_employees = prepare_export_data(consolidated, calculator)
    
    print(f"   已完成 {len(calculated_employees)} 名员工的绩效计算")
    print()
    
    # 5. 统计评级分布
    print("5. 统计评级分布...")
    stats = analyze_ratings(calculated_employees, config)
    print(stats['summary_report'])
    print()
    
    # 6. 导出结果
    print("6. 导出结果...")
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)
    
    exporter = DataExporter(config)
    
    # 导出汇总评分表
    summary_path = os.path.join(output_dir, '汇总评分表.xlsx')
    exporter.export_summary(calculated_employees, summary_path)
    
    # 导出评级分布统计
    distribution_path = os.path.join(output_dir, '评级分布统计.xlsx')
    exporter.export_rating_distribution(stats['distribution'], distribution_path)
    
    # 导出柱状图数据
    chart_data_path = os.path.join(output_dir, '评级分布统计.json')
    stats_obj = RatingStatistics(config)
    stats_obj.export_chart_data_json(stats['chart_data'], chart_data_path)
    
    # 导出解析结果（用于调试）
    if args.verbose:
        parsing_results_path = os.path.join(output_dir, '解析结果.xlsx')
        exporter.export_parsing_results(parsing_results, parsing_results_path)
    
    print()
    print("=" * 60)
    print("处理完成！")
    print("=" * 60)
    print(f"输出目录: {os.path.abspath(output_dir)}")
    print(f"生成的文件:")
    print(f"  - 汇总评分表.xlsx")
    print(f"  - 评级分布统计.xlsx")
    print(f"  - 评级分布统计.json")
    if args.verbose:
        print(f"  - 解析结果.xlsx")


def generate_command(args):
    """生成模拟评分表命令"""
    print("=" * 60)
    print("开始生成模拟评分表")
    print("=" * 60)
    print()
    
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"输出目录: {os.path.abspath(output_dir)}")
    print(f"文件数量: {args.num_files}")
    print(f"每个文件员工数: {args.num_employees}")
    print(f"添加变体: {'是' if args.add_variations else '否'}")
    print()
    
    # 生成测试数据
    result = generate_test_data(
        output_dir=output_dir,
        num_files=args.num_files,
        num_employees=args.num_employees,
        seed=args.seed,
        add_variations=args.add_variations
    )
    
    print()
    print("=" * 60)
    print("生成完成！")
    print("=" * 60)
    print(f"生成文件数: {len(result['generated_files'])}")
    print(f"总员工数: {result['total_employees']}")
    print(f"真实数据文件: {result['ground_truth_path']}")
    print()
    print("提示: 真实数据文件包含所有员工的原始数据，可用于验证处理结果的正确性。")


def config_command(args):
    """创建默认配置文件命令"""
    print("=" * 60)
    print("创建默认配置文件")
    print("=" * 60)
    print()
    
    config_path = args.output
    create_default_config(config_path)
    
    print()
    print("=" * 60)
    print("创建完成！")
    print("=" * 60)
    print(f"配置文件路径: {os.path.abspath(config_path)}")
    print()
    print("提示: 请编辑此文件以自定义维度权重和评级阈值。")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='绩效考核评分表处理工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 生成模拟评分表
  python main.py generate --output_dir ./test_data --num_files 5 --num_employees 10
  
  # 处理评分表（使用默认策略）
  python main.py process --input_dir ./test_data --output_dir ./output --config ./config.json
  
  # 处理评分表（指定缺失分数策略，跳过交互式询问）
  python main.py process --input_dir ./test_data --output_dir ./output --config ./config.json --missing-strategy default
  
  # 处理评分表（跳过缺失维度，权重归一化）
  python main.py process --input_dir ./test_data --output_dir ./output --config ./config.json --missing-strategy skip
  
  # 创建默认配置文件
  python main.py config --output ./config.json

配置文件说明:
{
  "dimensions": {
    "工作业绩": 0.4,
    "工作能力": 0.3,
    "工作态度": 0.2,
    "团队协作": 0.1
  },
  "rating_thresholds": {
    "S": 90,
    "A": 80,
    "B": 70,
    "C": 60
  },
  "lowest_rating": "D",
  "matching_threshold": 80,
  "missing_score_strategy": "ask",
  "default_score": 0,
  "ignore_file_keywords": [
    "真实数据",
    "验证",
    "测试",
    "备份",
    "~$"
  ],
  "dimension_column_mapping": {
    "工作业绩": ["工作业绩", "业绩", "绩效", "工作绩效"],
    "工作能力": ["工作能力", "能力", "专业能力", "业务能力"],
    "工作态度": ["工作态度", "态度", "责任心", "主动性"],
    "团队协作": ["团队协作", "协作", "团队", "合作"]
  },
  "name_column_keywords": ["姓名", "员工姓名", "员工", "名字", "职工姓名", "职工"],
  "department_column_keywords": ["部门", "所属部门", "单位", "科室", "部门名称"]
}

missing_score_strategy 可选值:
  - "ask": 发现缺失分数时询问用户
  - "default": 使用 default_score 作为缺失分数
  - "skip": 跳过缺失的维度，按实际存在的维度权重计算（权重归一化）
  - "average": 使用其他维度的平均分作为缺失分数（暂未实现）
        '''
    )
    
    # 创建子命令解析器
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # process 子命令
    process_parser = subparsers.add_parser('process', help='处理评分表')
    process_parser.add_argument('--input_dir', required=True, help='包含评分表文件的目录')
    process_parser.add_argument('--output_dir', default='./output', help='输出目录 (默认: ./output)')
    process_parser.add_argument('--config', default='./config.json', help='配置文件路径 (默认: ./config.json)')
    process_parser.add_argument('--verbose', '-v', action='store_true', help='详细输出模式')
    process_parser.add_argument(
        '--missing-strategy', 
        choices=['ask', 'default', 'skip', 'average'],
        help='缺失分数处理策略，覆盖配置文件中的设置 (可选: ask, default, skip, average)'
    )
    process_parser.set_defaults(func=process_command)
    
    # generate 子命令
    generate_parser = subparsers.add_parser('generate', help='生成模拟评分表')
    generate_parser.add_argument('--output_dir', default='./test_data', help='输出目录 (默认: ./test_data)')
    generate_parser.add_argument('--num_files', type=int, default=5, help='生成的评分表数量 (默认: 5)')
    generate_parser.add_argument('--num_employees', type=int, default=10, help='每个评分表中的员工数量 (默认: 10)')
    generate_parser.add_argument('--seed', type=int, default=None, help='随机种子 (用于生成可重复的数据)')
    generate_parser.add_argument('--no-variations', dest='add_variations', action='store_false', 
                                  help='不添加列名和姓名变体 (默认: 添加)')
    generate_parser.set_defaults(func=generate_command)
    
    # config 子命令
    config_parser = subparsers.add_parser('config', help='创建默认配置文件')
    config_parser.add_argument('--output', default='./config.json', help='配置文件输出路径 (默认: ./config.json)')
    config_parser.set_defaults(func=config_command)
    
    # 解析参数
    args = parser.parse_args()
    
    # 如果没有指定命令，显示帮助
    if not args.command:
        parser.print_help()
        sys.exit(0)
    
    # 执行对应的命令
    args.func(args)


if __name__ == '__main__':
    main()
