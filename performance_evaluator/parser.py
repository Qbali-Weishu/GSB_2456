import pandas as pd
import os
from typing import Dict, List, Any, Tuple, Optional


class RatingSheetParser:
    """评分表解析器，用于读取和解析绩效考核评分表"""
    
    # 常见的姓名列名关键词
    NAME_KEYWORDS = ['姓名', '员工姓名', '员工', '名字', '职工姓名', '职工', '姓名_', '员工名']
    
    # 常见的部门列名关键词
    DEPARTMENT_KEYWORDS = ['部门', '所属部门', '单位', '科室', '部门名称']
    
    # 常见的评分维度关键词
    DIMENSION_KEYWORDS = [
        '工作业绩', '业绩', '绩效', '工作绩效',
        '工作能力', '能力', '专业能力', '业务能力',
        '工作态度', '态度', '责任心', '主动性',
        '团队协作', '协作', '团队', '合作',
        '创新能力', '创新', '学习能力', '学习',
        '沟通能力', '沟通', '执行力', '执行'
    ]
    
    def __init__(self, file_path: str):
        """
        初始化评分表解析器
        
        Args:
            file_path: 评分表文件路径
        """
        self.file_path = file_path
        self.df: Optional[pd.DataFrame] = None
        self.name_column: Optional[str] = None
        self.department_column: Optional[str] = None
        self.dimension_columns: Dict[str, str] = {}  # 标准化维度名 -> 实际列名
        self.file_name = os.path.basename(file_path)
        
    def parse(self) -> pd.DataFrame:
        """
        解析评分表文件
        
        Returns:
            解析后的数据框
        """
        # 根据文件扩展名选择读取方式
        ext = os.path.splitext(self.file_path)[1].lower()
        
        if ext in ['.xlsx', '.xls']:
            self.df = pd.read_excel(self.file_path)
        elif ext == '.csv':
            self.df = pd.read_csv(self.file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
        
        # 识别关键列
        self._identify_columns()
        
        # 清理数据
        self._clean_data()
        
        return self.df
    
    def _identify_columns(self):
        """识别数据框中的关键列（姓名列、部门列、各维度评分列）"""
        if self.df is None:
            raise ValueError("数据框未初始化，请先调用 parse() 方法")
        
        columns = self.df.columns.tolist()
        
        # 识别姓名列
        self.name_column = self._find_column_by_keywords(columns, self.NAME_KEYWORDS)
        if not self.name_column:
            # 如果没有找到明确的姓名列，尝试猜测（第一列可能是姓名列）
            self.name_column = columns[0] if columns else None
        
        # 识别部门列
        self.department_column = self._find_column_by_keywords(columns, self.DEPARTMENT_KEYWORDS)
        
        # 识别各维度评分列
        self._identify_dimension_columns(columns)
    
    def _find_column_by_keywords(self, columns: List[str], keywords: List[str]) -> Optional[str]:
        """
        根据关键词列表查找匹配的列名
        
        Args:
            columns: 数据框的列名列表
            keywords: 关键词列表
        
        Returns:
            匹配的列名，如果没有找到则返回 None
        """
        for col in columns:
            col_lower = str(col).lower()
            for keyword in keywords:
                if keyword.lower() in col_lower:
                    return col
        return None
    
    def _identify_dimension_columns(self, columns: List[str]):
        """
        识别各维度评分列
        
        Args:
            columns: 数据框的列名列表
        """
        for col in columns:
            # 跳过姓名列和部门列
            if col == self.name_column or col == self.department_column:
                continue
            
            col_str = str(col)
            col_lower = col_str.lower()
            
            # 检查是否是评分维度列
            for keyword in self.DIMENSION_KEYWORDS:
                if keyword.lower() in col_lower:
                    # 标准化维度名
                    standardized_name = self._standardize_dimension_name(keyword)
                    self.dimension_columns[standardized_name] = col
                    break
    
    def _standardize_dimension_name(self, keyword: str) -> str:
        """
        标准化维度名
        
        Args:
            keyword: 原始关键词
        
        Returns:
            标准化后的维度名
        """
        # 映射到标准维度名
        standard_mapping = {
            '工作业绩': '工作业绩',
            '业绩': '工作业绩',
            '绩效': '工作业绩',
            '工作绩效': '工作业绩',
            '工作能力': '工作能力',
            '能力': '工作能力',
            '专业能力': '工作能力',
            '业务能力': '工作能力',
            '工作态度': '工作态度',
            '态度': '工作态度',
            '责任心': '工作态度',
            '主动性': '工作态度',
            '团队协作': '团队协作',
            '协作': '团队协作',
            '团队': '团队协作',
            '合作': '团队协作',
            '创新能力': '创新能力',
            '创新': '创新能力',
            '学习能力': '学习能力',
            '学习': '学习能力',
            '沟通能力': '沟通能力',
            '沟通': '沟通能力',
            '执行力': '执行力',
            '执行': '执行力'
        }
        
        return standard_mapping.get(keyword, keyword)
    
    def _clean_data(self):
        """清理数据，处理缺失值和异常值"""
        if self.df is None:
            return
        
        # 去除姓名列中的空格
        if self.name_column and self.name_column in self.df.columns:
            self.df[self.name_column] = self.df[self.name_column].astype(str).str.strip()
        
        # 将评分列转换为数值类型
        for std_name, actual_name in self.dimension_columns.items():
            if actual_name in self.df.columns:
                # 尝试转换为数值，无法转换的设为 NaN
                self.df[actual_name] = pd.to_numeric(self.df[actual_name], errors='coerce')
    
    def get_employees(self) -> List[Dict[str, Any]]:
        """
        获取所有员工的评分数据
        
        Returns:
            员工数据列表，每个元素是一个字典，包含姓名、部门和各维度评分
        """
        if self.df is None or self.name_column is None:
            return []
        
        employees = []
        
        for _, row in self.df.iterrows():
            employee_data = {
                '姓名': row.get(self.name_column, ''),
                '部门': row.get(self.department_column, '') if self.department_column else '',
                '来源文件': self.file_name,
                '维度评分': {}
            }
            
            # 获取各维度评分
            for std_name, actual_name in self.dimension_columns.items():
                if actual_name in row.index:
                    score = row.get(actual_name)
                    # 转换为 float，如果是 NaN 则设为 None
                    if pd.notna(score):
                        try:
                            employee_data['维度评分'][std_name] = float(score)
                        except (ValueError, TypeError):
                            employee_data['维度评分'][std_name] = None
                    else:
                        employee_data['维度评分'][std_name] = None
            
            employees.append(employee_data)
        
        return employees
    
    def get_identified_columns(self) -> Dict[str, Any]:
        """
        获取识别到的列信息
        
        Returns:
            包含识别到的列信息的字典
        """
        return {
            '姓名列': self.name_column,
            '部门列': self.department_column,
            '维度列': self.dimension_columns
        }


def parse_all_sheets(directory: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    解析目录中的所有评分表文件
    
    Args:
        directory: 包含评分表文件的目录路径
    
    Returns:
        元组，包含：
        - 所有员工数据列表
        - 各文件的识别结果列表
    """
    all_employees = []
    parsing_results = []
    
    # 支持的文件扩展名
    supported_extensions = ['.xlsx', '.xls', '.csv']
    
    # 遍历目录中的所有文件
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        
        # 跳过目录和不支持的文件格式
        if not os.path.isfile(file_path):
            continue
        
        ext = os.path.splitext(filename)[1].lower()
        if ext not in supported_extensions:
            continue
        
        try:
            # 解析文件
            parser = RatingSheetParser(file_path)
            parser.parse()
            
            # 获取员工数据
            employees = parser.get_employees()
            all_employees.extend(employees)
            
            # 记录解析结果
            parsing_results.append({
                '文件名': filename,
                '识别结果': parser.get_identified_columns(),
                '员工数量': len(employees)
            })
            
            print(f"成功解析文件: {filename}, 识别到 {len(employees)} 名员工")
            
        except Exception as e:
            print(f"解析文件失败: {filename}, 错误: {str(e)}")
            parsing_results.append({
                '文件名': filename,
                '错误': str(e)
            })
    
    return all_employees, parsing_results
