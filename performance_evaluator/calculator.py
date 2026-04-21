from typing import Dict, Any, Optional, List
from .config import Config


class PerformanceCalculator:
    """绩效考核计算器，用于计算加权总分和确定评级"""
    
    def __init__(self, config: Config):
        """
        初始化绩效考核计算器
        
        Args:
            config: 配置对象
        """
        self.config = config
        self.dimensions = config.get_dimensions()
        self.rating_thresholds = config.get_rating_thresholds()
        self.lowest_rating = config.get_lowest_rating()
        self.rating_order = config.get_rating_order()
        self.missing_score_strategy = config.get_missing_score_strategy()
        self.default_score = config.get_default_score()
        
        # 用于存储缺失分数的员工信息
        self.missing_scores_info: List[Dict[str, Any]] = []
    
    def calculate_weighted_score(
        self, 
        dimension_scores: Dict[str, Optional[float]],
        employee_name: str = "",
        source_file: str = ""
    ) -> float:
        """
        计算加权总分
        
        Args:
            dimension_scores: 各维度的评分字典，键为维度名称，值为评分（可能为 None）
            employee_name: 员工姓名（用于记录缺失分数信息）
            source_file: 来源文件（用于记录缺失分数信息）
        
        Returns:
            加权总分
        """
        missing_dimensions = []
        
        # 首先检查哪些维度缺失
        for dim_name in self.dimensions.keys():
            score = dimension_scores.get(dim_name)
            if score is None:
                missing_dimensions.append(dim_name)
        
        # 记录缺失分数信息
        if missing_dimensions and employee_name:
            self.missing_scores_info.append({
                '姓名': employee_name,
                '来源文件': source_file,
                '缺失维度': missing_dimensions
            })
        
        # 根据策略计算总分
        if self.missing_score_strategy == "skip":
            return self._calculate_with_skip_strategy(dimension_scores)
        else:
            return self._calculate_with_default_strategy(dimension_scores)
    
    def _calculate_with_skip_strategy(
        self, 
        dimension_scores: Dict[str, Optional[float]]
    ) -> float:
        """
        使用 skip 策略计算加权总分
        跳过缺失的维度，并将剩余权重重新归一化到 1
        
        Args:
            dimension_scores: 各维度的评分字典
        
        Returns:
            加权总分
        """
        total_score = 0.0
        total_weight = 0.0
        
        # 第一遍：计算存在的维度的总权重
        for dim_name, weight in self.dimensions.items():
            score = dimension_scores.get(dim_name)
            if score is not None:
                total_weight += weight
        
        # 如果没有任何有效分数，返回 0
        if total_weight == 0:
            return 0.0
        
        # 第二遍：使用归一化后的权重计算总分
        for dim_name, weight in self.dimensions.items():
            score = dimension_scores.get(dim_name)
            if score is not None:
                # 归一化权重
                normalized_weight = weight / total_weight
                total_score += score * normalized_weight
        
        return total_score
    
    def _calculate_with_default_strategy(
        self, 
        dimension_scores: Dict[str, Optional[float]]
    ) -> float:
        """
        使用默认策略计算加权总分（使用 default_score 填充缺失分数）
        
        Args:
            dimension_scores: 各维度的评分字典
        
        Returns:
            加权总分
        """
        total_score = 0.0
        
        for dim_name, weight in self.dimensions.items():
            score = dimension_scores.get(dim_name)
            
            # 如果分数缺失，使用默认分数
            if score is None:
                score = self.default_score
            
            total_score += score * weight
        
        return total_score
    
    def determine_rating(self, total_score: float) -> str:
        """
        根据总分确定评级
        
        Args:
            total_score: 加权总分
        
        Returns:
            评级字符串（如 "S", "A", "B", "C", "D" 等）
        """
        # 将评级阈值按分数从高到低排序
        sorted_ratings = sorted(
            self.rating_thresholds.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # 检查每个评级阈值
        for rating, threshold in sorted_ratings:
            if total_score >= threshold:
                return rating
        
        # 如果都不满足，返回配置中的最低评级
        return self.lowest_rating
    
    def calculate_employee_performance(self, employee_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算单个员工的绩效
        
        Args:
            employee_data: 员工数据字典，必须包含 '维度评分' 字段
        
        Returns:
            更新后的员工数据字典，添加了 '加权总分' 和 '评级' 字段
        """
        # 复制原始数据，避免修改原数据
        result = employee_data.copy()
        
        # 获取维度评分
        dimension_scores = result.get('维度评分', {})
        
        # 获取员工姓名和来源文件（用于记录缺失分数）
        employee_name = result.get('姓名', '')
        source_file = result.get('来源文件', '')
        
        # 计算加权总分
        weighted_score = self.calculate_weighted_score(
            dimension_scores, 
            employee_name, 
            source_file
        )
        result['加权总分'] = round(weighted_score, 2)  # 保留两位小数
        
        # 确定评级
        rating = self.determine_rating(weighted_score)
        result['评级'] = rating
        
        # 添加各维度的详细评分（用于输出）
        for dim_name in self.dimensions.keys():
            score = dimension_scores.get(dim_name)
            # 记录原始分数（可能为 None）
            result[f'{dim_name}评分'] = round(score, 2) if score is not None else None
        
        return result
    
    def calculate_all_employees(self, employees: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        计算所有员工的绩效
        
        Args:
            employees: 员工数据列表
        
        Returns:
            更新后的员工数据列表，每个员工都添加了 '加权总分' 和 '评级' 字段
        """
        results = []
        
        for emp in employees:
            calculated = self.calculate_employee_performance(emp)
            results.append(calculated)
        
        return results
    
    def get_missing_scores_info(self) -> List[Dict[str, Any]]:
        """
        获取缺失分数的员工信息
        
        Returns:
            缺失分数的员工信息列表
        """
        return self.missing_scores_info.copy()
    
    def clear_missing_scores_info(self) -> None:
        """清除缺失分数的员工信息"""
        self.missing_scores_info = []
    
    def get_rating_description(self, rating: str) -> str:
        """
        获取评级的描述
        
        Args:
            rating: 评级字符串
        
        Returns:
            评级描述
        """
        descriptions = {
            'S': '卓越（超出预期）',
            'A': '优秀（完全符合预期）',
            'B': '良好（基本符合预期）',
            'C': '合格（部分符合预期）',
            'D': '待改进（未达预期）'
        }
        
        return descriptions.get(rating, '未知评级')
    
    def get_dimension_weights(self) -> Dict[str, float]:
        """
        获取维度权重
        
        Returns:
            维度权重字典
        """
        return self.dimensions.copy()
    
    def get_rating_thresholds(self) -> Dict[str, float]:
        """
        获取评级阈值
        
        Returns:
            评级阈值字典
        """
        return self.rating_thresholds.copy()
    
    def get_all_ratings(self) -> List[str]:
        """
        获取所有评级（从高到低排序）
        
        Returns:
            评级列表
        """
        return self.rating_order.copy()


def validate_employee_data(employee_data: Dict[str, Any]) -> bool:
    """
    验证员工数据的有效性
    
    Args:
        employee_data: 员工数据字典
    
    Returns:
        是否有效
    """
    # 检查是否有姓名字段
    if '姓名' not in employee_data or not employee_data.get('姓名'):
        return False
    
    # 检查是否有维度评分字段
    if '维度评分' not in employee_data:
        return False
    
    return True
