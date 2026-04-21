# 绩效考核评分表处理工具
__version__ = '1.0.0'
__author__ = 'Performance Evaluator Team'

# 导出主要类和函数，方便用户使用
from .config import Config, create_default_config
from .parser import RatingSheetParser, parse_all_sheets
from .matcher import NameMatcher, consolidate_employee_data
from .calculator import PerformanceCalculator, validate_employee_data
from .exporter import DataExporter, prepare_export_data
from .stats import RatingStatistics, analyze_ratings
from .generator import TestDataGenerator, generate_test_data

__all__ = [
    'Config',
    'create_default_config',
    'RatingSheetParser',
    'parse_all_sheets',
    'NameMatcher',
    'consolidate_employee_data',
    'PerformanceCalculator',
    'validate_employee_data',
    'DataExporter',
    'prepare_export_data',
    'RatingStatistics',
    'analyze_ratings',
    'TestDataGenerator',
    'generate_test_data'
]
