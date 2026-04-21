import pandas as pd
import os
from typing import Dict, Any, List, Optional
from .config import Config
from .calculator import PerformanceCalculator


class DataExporter:
    """数据导出器，用于将处理后的数据导出为 Excel 等格式"""
    
    def __init__(self, config: Config):
        """
        初始化数据导出器
        
        Args:
            config: 配置对象
        """
        self.config = config
        self.dimensions = config.get_dimensions()
    
    def export_summary(self, employees: List[Dict[str, Any]], output_path: str) -> None:
        """
        导出汇总评分表
        
        Args:
            employees: 员工数据列表（已计算绩效）
            output_path: 输出文件路径
        """
        if not employees:
            print("没有员工数据可导出")
            return
        
        # 准备数据
        rows = []
        for emp in employees:
            row = {
                '姓名': emp.get('姓名', ''),
                '部门': emp.get('部门', ''),
                '加权总分': emp.get('加权总分', 0),
                '评级': emp.get('评级', ''),
                '来源文件': emp.get('来源文件', ''),
                '记录数量': emp.get('_记录数量', 1)
            }
            
            # 添加各维度评分
            for dim_name in self.dimensions.keys():
                row[f'{dim_name}评分'] = emp.get(f'{dim_name}评分', None)
            
            rows.append(row)
        
        # 创建数据框
        df = pd.DataFrame(rows)
        
        # 按评级和总分排序（评级高的在前，总分高的在前）
        rating_order = ['S', 'A', 'B', 'C', 'D']
        df['评级排序'] = df['评级'].apply(lambda x: rating_order.index(x) if x in rating_order else 999)
        df = df.sort_values(by=['评级排序', '加权总分'], ascending=[True, False])
        df = df.drop(columns=['评级排序'])
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 导出到 Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='汇总评分表', index=False)
            
            # 添加权重说明工作表
            weights_df = pd.DataFrame({
                '维度': list(self.dimensions.keys()),
                '权重': list(self.dimensions.values())
            })
            weights_df.to_excel(writer, sheet_name='权重配置', index=False)
            
            # 添加评级标准工作表
            thresholds = self.config.get_rating_thresholds()
            thresholds_df = pd.DataFrame({
                '评级': list(thresholds.keys()),
                '最低分数': list(thresholds.values())
            })
            thresholds_df.to_excel(writer, sheet_name='评级标准', index=False)
        
        print(f"汇总评分表已导出到: {output_path}")
    
    def export_rating_distribution(self, distribution_data: Dict[str, Any], output_path: str) -> None:
        """
        导出评级分布统计
        
        Args:
            distribution_data: 评级分布数据
            output_path: 输出文件路径
        """
        if not distribution_data:
            print("没有评级分布数据可导出")
            return
        
        # 准备数据
        rows = []
        for dept, dept_data in distribution_data.items():
            if dept == '总计':
                continue
            
            row = {'部门': dept}
            
            # 添加各评级的人数
            for rating, count in dept_data.get('分布', {}).items():
                row[rating] = count
            
            # 添加总人数
            row['总人数'] = dept_data.get('总人数', 0)
            
            rows.append(row)
        
        # 创建数据框
        df = pd.DataFrame(rows)
        
        # 添加总计行
        if '总计' in distribution_data:
            total_row = {'部门': '总计'}
            for rating, count in distribution_data['总计'].get('分布', {}).items():
                total_row[rating] = count
            total_row['总人数'] = distribution_data['总计'].get('总人数', 0)
            
            df = pd.concat([df, pd.DataFrame([total_row])], ignore_index=True)
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 导出到 Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='评级分布统计', index=False)
            
            # 添加百分比工作表
            percent_rows = []
            for dept, dept_data in distribution_data.items():
                if dept == '总计':
                    continue
                
                row = {'部门': dept}
                total = dept_data.get('总人数', 0)
                
                # 添加各评级的百分比
                for rating, count in dept_data.get('分布', {}).items():
                    if total > 0:
                        row[rating] = f"{(count / total) * 100:.1f}%"
                    else:
                        row[rating] = "0.0%"
                
                row['总人数'] = total
                percent_rows.append(row)
            
            if percent_rows:
                percent_df = pd.DataFrame(percent_rows)
                
                # 添加总计行的百分比
                if '总计' in distribution_data:
                    total_percent_row = {'部门': '总计'}
                    total = distribution_data['总计'].get('总人数', 0)
                    
                    for rating, count in distribution_data['总计'].get('分布', {}).items():
                        if total > 0:
                            total_percent_row[rating] = f"{(count / total) * 100:.1f}%"
                        else:
                            total_percent_row[rating] = "0.0%"
                    
                    total_percent_row['总人数'] = total
                    percent_df = pd.concat([percent_df, pd.DataFrame([total_percent_row])], ignore_index=True)
                
                percent_df.to_excel(writer, sheet_name='评级分布百分比', index=False)
        
        print(f"评级分布统计已导出到: {output_path}")
    
    def export_parsing_results(self, parsing_results: List[Dict[str, Any]], output_path: str) -> None:
        """
        导出解析结果（用于调试和验证）
        
        Args:
            parsing_results: 解析结果列表
            output_path: 输出文件路径
        """
        if not parsing_results:
            print("没有解析结果可导出")
            return
        
        # 准备数据
        rows = []
        for result in parsing_results:
            row = {
                '文件名': result.get('文件名', ''),
                '员工数量': result.get('员工数量', 0)
            }
            
            # 添加识别结果
            identified = result.get('识别结果', {})
            row['姓名列'] = identified.get('姓名列', '')
            row['部门列'] = identified.get('部门列', '')
            
            # 添加维度列
            dimension_cols = identified.get('维度列', {})
            for std_name, actual_name in dimension_cols.items():
                row[f'{std_name}列'] = actual_name
            
            # 添加错误信息（如果有）
            if '错误' in result:
                row['错误'] = result.get('错误', '')
            
            rows.append(row)
        
        # 创建数据框
        df = pd.DataFrame(rows)
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 导出到 Excel
        df.to_excel(output_path, sheet_name='解析结果', index=False)
        
        print(f"解析结果已导出到: {output_path}")


def prepare_export_data(employees: List[Dict[str, Any]], calculator: PerformanceCalculator) -> List[Dict[str, Any]]:
    """
    准备导出数据（计算绩效后）
    
    Args:
        employees: 员工数据列表
        calculator: 绩效计算器
    
    Returns:
        准备好的员工数据列表
    """
    return calculator.calculate_all_employees(employees)
