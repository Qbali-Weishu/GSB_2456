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
        self.default_score = config.get_default_score()
    
    def calculate_weighted_score(self, dimension_scores: Dict[str, Optional[float]]) -> float:
        """
        计算加权总分
        
        Args:
            dimension_scores: 各维度的评分字典，键为维度名称，值为评分（可能为 None）
        
        Returns:
            加权总分
        """
        total_score = 0.0
        total_weight = 0.0
        
        for dim_name, weight in self.dimensions.items():
            # 获取该维度的评分，如果没有则使用默认分数
            score = dimension_scores.get(dim_name, self.default_score)
            
            # 如果评分是 None，使用默认分数
            if score is None:
                score = self.default_score
            
            # 累加加权分数
            total_score += score * weight
            total_weight += weight
        
        # 如果有权重，返回加权总分；否则返回 0
        if total_weight > 0:
            return total_score
        else:
            return 0.0
    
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
        
        # 如果都不满足，返回最低评级或默认评级
        return "D"  # 默认最低评级
    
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
        
        # 计算加权总分
        weighted_score = self.calculate_weighted_score(dimension_scores)
        result['加权总分'] = round(weighted_score, 2)  # 保留两位小数
        
        # 确定评级
        rating = self.determine_rating(weighted_score)
        result['评级'] = rating
        
        # 添加各维度的详细评分（用于输出）
        for dim_name in self.dimensions.keys():
            score = dimension_scores.get(dim_name, self.default_score)
            if score is None:
                score = self.default_score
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
