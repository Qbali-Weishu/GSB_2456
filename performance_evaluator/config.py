import json
import os
from typing import Dict, Any, Optional


class Config:
    """配置管理类，用于加载和管理绩效考核的配置"""
    
    # 默认配置
    DEFAULT_CONFIG = {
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
        "default_score": None,
        "ignore_file_keywords": [
            "真实数据",
            "验证",
            "测试",
            "备份",
            "~$",
            "~"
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
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径，如果为 None 则使用默认配置
        """
        self.config: Dict[str, Any] = self.DEFAULT_CONFIG.copy()
        
        if config_path and os.path.exists(config_path):
            self.load_config(config_path)
        elif config_path:
            print(f"未找到配置文件，使用默认配置: {config_path}")
        else:
            print("使用默认配置")
    
    def load_config(self, config_path: str) -> None:
        """
        从文件加载配置
        
        Args:
            config_path: 配置文件路径
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
            
            # 合并配置（使用加载的配置覆盖默认配置）
            self._merge_config(loaded_config)
            
            # 验证配置
            self._validate_config()
            
            print(f"成功加载配置文件: {config_path}")
            
        except Exception as e:
            print(f"加载配置文件失败: {str(e)}，使用默认配置")
    
    def _merge_config(self, loaded_config: Dict[str, Any]) -> None:
        """
        合并加载的配置到当前配置
        
        Args:
            loaded_config: 加载的配置字典
        """
        for key, value in loaded_config.items():
            if key in self.config:
                if isinstance(value, dict) and isinstance(self.config[key], dict):
                    # 深度合并字典
                    self.config[key].update(value)
                else:
                    self.config[key] = value
            else:
                # 添加新的配置项
                self.config[key] = value
    
    def _validate_config(self) -> None:
        """验证配置的有效性"""
        # 验证维度权重
        dimensions = self.config.get("dimensions", {})
        if not dimensions:
            raise ValueError("维度配置不能为空")
        
        # 检查权重之和是否为 1（允许一定的误差）
        total_weight = sum(dimensions.values())
        if abs(total_weight - 1.0) > 0.01:
            print(f"警告: 维度权重之和不为 1，当前值: {total_weight}")
        
        # 验证评级阈值
        thresholds = self.config.get("rating_thresholds", {})
        if not thresholds:
            raise ValueError("评级阈值配置不能为空")
        
        # 检查阈值是否按降序排列
        sorted_thresholds = sorted(thresholds.items(), key=lambda x: x[1], reverse=True)
        for i in range(1, len(sorted_thresholds)):
            if sorted_thresholds[i][1] >= sorted_thresholds[i-1][1]:
                print(f"警告: 评级阈值应按降序排列，当前顺序: {sorted_thresholds}")
                break
        
        # 验证默认分数（只有当策略不是 skip 时才需要）
        strategy = self.config.get("missing_score_strategy", "ask")
        default_score = self.config.get("default_score")
        
        if strategy != "skip" and default_score is None:
            raise ValueError(
                "错误: default_score 未配置！\n"
                f"当前缺失分数策略: {strategy}\n"
                "请在配置文件中设置 default_score（例如：0 或 60），\n"
                "或者使用 --missing-strategy skip 跳过缺失维度。"
            )
        
        # 验证缺失分数处理策略
        valid_strategies = ["ask", "default", "skip", "average"]
        strategy = self.config.get("missing_score_strategy", "ask")
        if strategy not in valid_strategies:
            print(f"警告: 未知的缺失分数处理策略: {strategy}，将使用 'ask'")
            self.config["missing_score_strategy"] = "ask"
    
    def get_dimensions(self) -> Dict[str, float]:
        """
        获取维度权重配置
        
        Returns:
            维度权重字典，键为维度名称，值为权重
        """
        return self.config.get("dimensions", {}).copy()
    
    def get_rating_thresholds(self) -> Dict[str, float]:
        """
        获取评级阈值配置
        
        Returns:
            评级阈值字典，键为评级，值为最低分数
        """
        return self.config.get("rating_thresholds", {}).copy()
    
    def get_rating_order(self) -> list:
        """
        获取评级顺序（从高到低）
        
        Returns:
            评级顺序列表，例如 ["S", "A", "B", "C", "D"]
        """
        thresholds = self.get_rating_thresholds()
        sorted_ratings = sorted(thresholds.items(), key=lambda x: x[1], reverse=True)
        rating_order = [rating for rating, _ in sorted_ratings]
        rating_order.append(self.get_lowest_rating())
        return rating_order
    
    def get_lowest_rating(self) -> str:
        """
        获取最低评级
        
        Returns:
            最低评级字符串
        """
        return self.config.get("lowest_rating", "D")
    
    def get_matching_threshold(self) -> int:
        """
        获取姓名匹配阈值
        
        Returns:
            匹配阈值（0-100）
        """
        return self.config.get("matching_threshold", 80)
    
    def get_missing_score_strategy(self) -> str:
        """
        获取缺失分数处理策略
        
        Returns:
            处理策略字符串
        """
        return self.config.get("missing_score_strategy", "ask")
    
    def set_missing_score_strategy(self, strategy: str) -> None:
        """
        设置缺失分数处理策略
        
        Args:
            strategy: 处理策略字符串
        """
        valid_strategies = ["ask", "default", "skip", "average"]
        if strategy in valid_strategies:
            self.config["missing_score_strategy"] = strategy
        else:
            print(f"警告: 未知的缺失分数处理策略: {strategy}，保持不变")
    
    def get_default_score(self) -> Optional[float]:
        """
        获取默认分数（当某维度没有评分时使用）
        
        Returns:
            默认分数，如果未配置则返回 None
        """
        return self.config.get("default_score")
    
    def get_ignore_file_keywords(self) -> list:
        """
        获取忽略文件的关键词列表
        
        Returns:
            关键词列表
        """
        return self.config.get("ignore_file_keywords", []).copy()
    
    def get_dimension_column_mapping(self) -> Dict[str, list]:
        """
        获取维度列名映射
        
        Returns:
            维度列名映射字典，键为标准化维度名，值为可能的列名列表
        """
        return self.config.get("dimension_column_mapping", {}).copy()
    
    def get_name_column_keywords(self) -> list:
        """
        获取姓名列名关键词列表
        
        Returns:
            关键词列表
        """
        return self.config.get("name_column_keywords", []).copy()
    
    def get_department_column_keywords(self) -> list:
        """
        获取部门列名关键词列表
        
        Returns:
            关键词列表
        """
        return self.config.get("department_column_keywords", []).copy()
    
    def get_config(self) -> Dict[str, Any]:
        """
        获取完整配置
        
        Returns:
            完整配置字典
        """
        return self.config.copy()
    
    def save_config(self, config_path: str) -> None:
        """
        保存配置到文件
        
        Args:
            config_path: 配置文件路径
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(config_path), exist_ok=True)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            
            print(f"配置文件已保存: {config_path}")
            
        except Exception as e:
            print(f"保存配置文件失败: {str(e)}")


def create_default_config(config_path: str) -> None:
    """
    创建默认配置文件
    
    Args:
        config_path: 配置文件路径
    """
    config = Config()
    config.save_config(config_path)
