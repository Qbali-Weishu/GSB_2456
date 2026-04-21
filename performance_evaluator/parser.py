import pandas as pd
import os
from typing import Dict, List, Any, Tuple, Optional
from .config import Config


class RatingSheetParser:
    """评分表解析器，用于读取和解析绩效考核评分表"""
    
    def __init__(self, file_path: str, config: Optional[Config] = None):
        """
        初始化评分表解析器
        
        Args:
            file_path: 评分表文件路径
            config: 配置对象，如果为 None 则使用默认配置
        """
        self.file_path = file_path
        self.config = config if config else Config()
        self.df: Optional[pd.DataFrame] = None
        self.name_column: Optional[str] = None
        self.department_column: Optional[str] = None
        self.dimension_columns: Dict[str, str] = {}  # 标准化维度名 -> 实际列名
        self.file_name = os.path.basename(file_path)
        
        # 从配置获取关键词
        self.name_keywords = self.config.get_name_column_keywords()
        self.department_keywords = self.config.get_department_column_keywords()
        self.dimension_mapping = self.config.get_dimension_column_mapping()
        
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
        self.name_column = self._find_column_by_keywords(columns, self.name_keywords)
        if not self.name_column:
            # 如果没有找到明确的姓名列，尝试猜测（第一列可能是姓名列）
            self.name_column = columns[0] if columns else None
        
        # 识别部门列
        self.department_column = self._find_column_by_keywords(columns, self.department_keywords)
        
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
            
            # 检查是否是评分维度列（使用用户定义的映射）
            for std_name, variants in self.dimension_mapping.items():
                for variant_idx, variant in enumerate(variants):
                    variant_lower = variant.lower()
                    
                    # 检查是否匹配
                    if variant_lower in col_lower:
                        # 计算匹配准确度分数
                        # 1. 完全匹配（变体等于列名）得最高分数
                        # 2. 变体长度越长，分数越高
                        # 3. 变体在映射中的顺序越靠前，分数越高
                        is_exact_match = (variant_lower == col_lower)
                        match_score = (
                            (1000 if is_exact_match else 0) +
                            len(variant_lower) * 10 +
                            (100 - variant_idx)
                        )
                        
                        # 如果该维度还没有匹配的列，或者新匹配更准确，则更新
                        if std_name not in self.dimension_columns:
                            self.dimension_columns[std_name] = col
                            # 记录匹配信息，用于后续比较
                            if not hasattr(self, '_dimension_match_scores'):
                                self._dimension_match_scores = {}
                            self._dimension_match_scores[std_name] = match_score
                        else:
                            # 比较当前匹配和已有的匹配，选择更准确的
                            current_score = self._dimension_match_scores.get(std_name, 0)
                            if match_score > current_score:
                                self.dimension_columns[std_name] = col
                                self._dimension_match_scores[std_name] = match_score
                        # 找到匹配后，继续检查其他维度（其他列可能匹配其他维度）
                        # 不 break，继续检查下一个维度
                        break  # 跳出变体循环，检查下一个维度
    
    def _clean_data(self):
        """清理数据，处理缺失值、异常值和脏数据"""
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
        
        # 删除空行和没名字的脏数据
        self._remove_dirty_data()
    
    def _remove_dirty_data(self):
        """删除空行和没名字的脏数据"""
        if self.df is None or self.name_column is None:
            return
        
        initial_count = len(self.df)
        
        # 定义有效姓名的条件：
        # 1. 不是空字符串
        # 2. 不是 "nan" 或 "NaN"
        # 3. 不是只包含空格
        def is_valid_name(name):
            if pd.isna(name):
                return False
            name_str = str(name).strip()
            if not name_str:
                return False
            if name_str.lower() == 'nan':
                return False
            if name_str.lower() == 'none':
                return False
            return True
        
        # 过滤掉无效姓名的行
        self.df = self.df[self.df[self.name_column].apply(is_valid_name)]
        
        # 重置索引
        self.df = self.df.reset_index(drop=True)
        
        removed_count = initial_count - len(self.df)
        if removed_count > 0:
            print(f"   已删除 {removed_count} 条无效记录（空行或无姓名）")
    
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


def parse_all_sheets(directory: str, config: Optional[Config] = None) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    解析目录中的所有评分表文件
    
    Args:
        directory: 包含评分表文件的目录路径
        config: 配置对象，如果为 None 则使用默认配置
    
    Returns:
        元组，包含：
        - 所有员工数据列表
        - 各文件的识别结果列表
    """
    if config is None:
        config = Config()
    
    all_employees = []
    parsing_results = []
    
    # 支持的文件扩展名
    supported_extensions = ['.xlsx', '.xls', '.csv']
    
    # 获取忽略文件的关键词
    ignore_keywords = config.get_ignore_file_keywords()
    
    # 遍历目录中的所有文件
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        
        # 跳过目录和不支持的文件格式
        if not os.path.isfile(file_path):
            continue
        
        # 检查是否应该忽略此文件
        should_ignore = False
        for keyword in ignore_keywords:
            if keyword in filename:
                should_ignore = True
                print(f"   忽略文件: {filename} (包含关键词: {keyword})")
                break
        
        if should_ignore:
            continue
        
        ext = os.path.splitext(filename)[1].lower()
        if ext not in supported_extensions:
            continue
        
        try:
            # 解析文件
            parser = RatingSheetParser(file_path, config)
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
