import json
import os
from typing import Dict, Any, List, Optional
from collections import defaultdict
from .config import Config


class RatingStatistics:
    """评级统计类，用于统计和分析员工评级分布"""
    
    def __init__(self, config: Config):
        """
        初始化评级统计类
        
        Args:
            config: 配置对象
        """
        self.config = config
        self.rating_thresholds = config.get_rating_thresholds()
        self.lowest_rating = config.get_lowest_rating()
        
        # 按分数从高到低排序评级
        self.sorted_ratings = sorted(
            self.rating_thresholds.keys(),
            key=lambda x: self.rating_thresholds[x],
            reverse=True
        )
        # 添加最低评级（如果还没有）
        if self.lowest_rating not in self.sorted_ratings:
            self.sorted_ratings.append(self.lowest_rating)
    
    def calculate_distribution(self, employees: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算评级分布
        
        Args:
            employees: 员工数据列表（已计算绩效）
        
        Returns:
            评级分布数据，按部门分组
        """
        # 初始化分布数据
        distribution: Dict[str, Any] = defaultdict(lambda: {
            '分布': defaultdict(int),
            '总人数': 0
        })
        
        # 统计每个员工
        for emp in employees:
            dept = emp.get('部门', '未知部门')
            if not dept:
                dept = '未知部门'
            
            rating = emp.get('评级', self.lowest_rating)
            
            # 更新部门统计
            distribution[dept]['分布'][rating] += 1
            distribution[dept]['总人数'] += 1
            
            # 更新总计统计
            distribution['总计']['分布'][rating] += 1
            distribution['总计']['总人数'] += 1
        
        # 转换为普通字典
        result = {}
        for dept, data in distribution.items():
            result[dept] = {
                '分布': dict(data['分布']),
                '总人数': data['总人数']
            }
        
        return result
    
    def calculate_percentages(self, distribution: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算各评级的百分比
        
        Args:
            distribution: 评级分布数据
        
        Returns:
            包含百分比的评级分布数据
        """
        result = {}
        
        for dept, data in distribution.items():
            total = data['总人数']
            percentages = {}
            
            for rating, count in data['分布'].items():
                if total > 0:
                    percentages[rating] = round((count / total) * 100, 2)
                else:
                    percentages[rating] = 0.0
            
            result[dept] = {
                '分布': data['分布'],
                '百分比': percentages,
                '总人数': total
            }
        
        return result
    
    def prepare_chart_data(self, distribution: Dict[str, Any]) -> Dict[str, Any]:
        """
        准备柱状图数据
        
        Args:
            distribution: 评级分布数据
        
        Returns:
            适合生成柱状图的数据格式
        """
        # 获取所有部门（排除总计）
        departments = [dept for dept in distribution.keys() if dept != '总计']
        
        # 准备数据
        chart_data = {
            'title': '各部门评级分布统计',
            'x_axis': {
                'categories': departments,
                'label': '部门'
            },
            'y_axis': {
                'label': '人数'
            },
            'series': []
        }
        
        # 为每个评级创建一个数据系列
        for rating in self.sorted_ratings:
            series_data = []
            for dept in departments:
                count = distribution[dept]['分布'].get(rating, 0)
                series_data.append(count)
            
            chart_data['series'].append({
                'name': rating,
                'data': series_data
            })
        
        # 添加总计信息
        if '总计' in distribution:
            chart_data['summary'] = {
                'total_employees': distribution['总计']['总人数'],
                'distribution': distribution['总计']['分布']
            }
        
        return chart_data
    
    def export_chart_data_json(self, chart_data: Dict[str, Any], output_path: str) -> None:
        """
        导出柱状图数据为 JSON 格式
        
        Args:
            chart_data: 柱状图数据
            output_path: 输出文件路径
        """
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 导出为 JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(chart_data, f, ensure_ascii=False, indent=2)
        
        print(f"柱状图数据已导出到: {output_path}")
    
    def get_rating_order(self) -> List[str]:
        """
        获取评级顺序（从高到低）
        
        Returns:
            评级列表
        """
        return self.sorted_ratings.copy()
    
    def generate_summary_report(self, distribution: Dict[str, Any]) -> str:
        """
        生成摘要报告文本
        
        Args:
            distribution: 评级分布数据
        
        Returns:
            摘要报告文本
        """
        lines = []
        lines.append("=" * 60)
        lines.append("绩效考核评级分布统计报告")
        lines.append("=" * 60)
        lines.append("")
        
        # 先显示总计
        if '总计' in distribution:
            total_data = distribution['总计']
            lines.append(f"【总计】")
            lines.append(f"  员工总数: {total_data['总人数']}")
            lines.append(f"  评级分布:")
            
            # 按评级顺序显示
            for rating in self.sorted_ratings:
                count = total_data['分布'].get(rating, 0)
                if total_data['总人数'] > 0:
                    percentage = (count / total_data['总人数']) * 100
                    lines.append(f"    {rating}: {count} 人 ({percentage:.1f}%)")
                else:
                    lines.append(f"    {rating}: {count} 人 (0.0%)")
            
            lines.append("")
        
        # 显示各部门
        lines.append("【各部门分布】")
        lines.append("-" * 60)
        
        for dept, data in distribution.items():
            if dept == '总计':
                continue
            
            lines.append("")
            lines.append(f"部门: {dept}")
            lines.append(f"  员工数: {data['总人数']}")
            lines.append(f"  分布:")
            
            for rating in self.sorted_ratings:
                count = data['分布'].get(rating, 0)
                if data['总人数'] > 0:
                    percentage = (count / data['总人数']) * 100
                    lines.append(f"    {rating}: {count} 人 ({percentage:.1f}%)")
                else:
                    lines.append(f"    {rating}: {count} 人 (0.0%)")
        
        lines.append("")
        lines.append("=" * 60)
        
        return "\n".join(lines)


def analyze_ratings(employees: List[Dict[str, Any]], config: Config) -> Dict[str, Any]:
    """
    分析员工评级数据
    
    Args:
        employees: 员工数据列表（已计算绩效）
        config: 配置对象
    
    Returns:
        包含分布、百分比和图表数据的字典
    """
    stats = RatingStatistics(config)
    
    # 计算分布
    distribution = stats.calculate_distribution(employees)
    
    # 计算百分比
    distribution_with_percent = stats.calculate_percentages(distribution)
    
    # 准备图表数据
    chart_data = stats.prepare_chart_data(distribution)
    
    # 生成摘要报告
    summary_report = stats.generate_summary_report(distribution)
    
    return {
        'distribution': distribution,
        'distribution_with_percent': distribution_with_percent,
        'chart_data': chart_data,
        'summary_report': summary_report
    }
