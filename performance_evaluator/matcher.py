import re
from typing import Dict, List, Any, Optional, Tuple
from fuzzywuzzy import fuzz


class NameMatcher:
    """姓名模糊匹配器，用于处理员工姓名写法的差异"""
    
    def __init__(self, threshold: int = 80):
        """
        初始化姓名匹配器
        
        Args:
            threshold: 匹配阈值，0-100 之间，默认为 80
        """
        self.threshold = threshold
        self.canonical_names: Dict[str, str] = {}  # 标准化姓名 -> 原始姓名
        self.name_mapping: Dict[str, str] = {}  # 原始姓名 -> 标准化姓名
    
    def normalize_name(self, name: str) -> str:
        """
        标准化姓名，处理常见的差异
        
        Args:
            name: 原始姓名
        
        Returns:
            标准化后的姓名
        """
        if not name or not isinstance(name, str):
            return ""
        
        # 转换为字符串并去除首尾空格
        name = str(name).strip()
        
        # 去除中间的多余空格
        name = re.sub(r'\s+', '', name)
        
        # 去除括号及括号内的内容（如 "张三(离职)" -> "张三"）
        name = re.sub(r'[\(（【「\[].*?[\)）】」\]]', '', name)
        
        # 去除特殊字符
        name = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', '', name)
        
        # 转换为小写（处理英文姓名）
        name = name.lower()
        
        return name
    
    def add_name(self, name: str) -> str:
        """
        添加姓名到匹配器中，并返回标准化后的姓名
        
        Args:
            name: 原始姓名
        
        Returns:
            标准化后的姓名
        """
        normalized = self.normalize_name(name)
        
        if not normalized:
            return ""
        
        # 如果这个标准化姓名已经存在，检查是否需要更新映射
        if normalized in self.canonical_names:
            # 检查原始姓名是否已经映射到这个标准化姓名
            if name not in self.name_mapping:
                self.name_mapping[name] = normalized
        else:
            # 这是一个新的标准化姓名
            self.canonical_names[normalized] = name
            self.name_mapping[name] = normalized
        
        return normalized
    
    def match_name(self, name: str) -> Tuple[Optional[str], int]:
        """
        匹配姓名，找到最相似的标准化姓名
        
        Args:
            name: 要匹配的姓名
        
        Returns:
            元组，包含：
            - 匹配到的标准化姓名（如果匹配成功），否则为 None
            - 匹配分数（0-100）
        """
        normalized = self.normalize_name(name)
        
        if not normalized:
            return None, 0
        
        # 首先尝试精确匹配
        if normalized in self.canonical_names:
            return normalized, 100
        
        # 尝试模糊匹配
        best_match = None
        best_score = 0
        
        for canonical in self.canonical_names.keys():
            # 计算相似度分数
            score = fuzz.ratio(normalized, canonical)
            
            # 如果分数更高，更新最佳匹配
            if score > best_score:
                best_score = score
                best_match = canonical
        
        # 检查是否达到阈值
        if best_score >= self.threshold:
            return best_match, best_score
        else:
            return None, best_score
    
    def get_original_name(self, normalized_name: str) -> Optional[str]:
        """
        根据标准化姓名获取原始姓名
        
        Args:
            normalized_name: 标准化后的姓名
        
        Returns:
            原始姓名，如果不存在则返回 None
        """
        return self.canonical_names.get(normalized_name)
    
    def get_all_names(self) -> Dict[str, str]:
        """
        获取所有标准化姓名和对应的原始姓名
        
        Returns:
            字典，键为标准化姓名，值为原始姓名
        """
        return self.canonical_names.copy()
    
    def merge_employees_by_name(self, employees: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        根据姓名合并员工数据
        
        Args:
            employees: 员工数据列表
        
        Returns:
            字典，键为标准化姓名，值为对应的员工数据列表
        """
        merged: Dict[str, List[Dict[str, Any]]] = {}
        
        # 第一遍：收集所有唯一的姓名
        for emp in employees:
            name = emp.get('姓名', '')
            if name:
                self.add_name(name)
        
        # 第二遍：匹配并合并
        for emp in employees:
            name = emp.get('姓名', '')
            if not name:
                continue
            
            matched_name, score = self.match_name(name)
            
            if matched_name:
                # 添加匹配分数到员工数据中
                emp['_匹配分数'] = score
                emp['_标准化姓名'] = matched_name
                
                if matched_name not in merged:
                    merged[matched_name] = []
                merged[matched_name].append(emp)
            else:
                # 没有匹配到，使用原始姓名
                normalized = self.normalize_name(name)
                if normalized:
                    emp['_匹配分数'] = 0
                    emp['_标准化姓名'] = normalized
                    if normalized not in merged:
                        merged[normalized] = []
                    merged[normalized].append(emp)
        
        return merged


def consolidate_employee_data(merged_employees: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """
    合并同一员工的多条数据
    
    Args:
        merged_employees: 按标准化姓名分组的员工数据
    
    Returns:
        合并后的员工数据列表
    """
    consolidated = []
    
    for normalized_name, emp_list in merged_employees.items():
        if not emp_list:
            continue
        
        # 使用第一个员工作为基础
        base_emp = emp_list[0].copy()
        
        # 收集所有来源文件
        source_files = [emp.get('来源文件', '') for emp in emp_list]
        base_emp['来源文件'] = '; '.join(filter(None, source_files))
        
        # 合并部门信息（取第一个非空的）
        departments = [emp.get('部门', '') for emp in emp_list]
        base_emp['部门'] = next((dept for dept in departments if dept), '')
        
        # 合并维度评分（如果有多个评分，取平均值）
        all_dimensions = set()
        for emp in emp_list:
            dim_scores = emp.get('维度评分', {})
            all_dimensions.update(dim_scores.keys())
        
        consolidated_scores = {}
        for dim in all_dimensions:
            scores = []
            for emp in emp_list:
                score = emp.get('维度评分', {}).get(dim)
                if score is not None and isinstance(score, (int, float)):
                    scores.append(score)
            
            if scores:
                # 计算平均值
                consolidated_scores[dim] = sum(scores) / len(scores)
            else:
                consolidated_scores[dim] = None
        
        base_emp['维度评分'] = consolidated_scores
        
        # 添加匹配信息
        base_emp['_标准化姓名'] = normalized_name
        base_emp['_原始姓名'] = base_emp.get('姓名', '')
        base_emp['_记录数量'] = len(emp_list)
        
        consolidated.append(base_emp)
    
    return consolidated
