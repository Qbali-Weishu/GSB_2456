import random
import os
import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import datetime


class TestDataGenerator:
    """测试数据生成器，用于生成模拟评分表"""
    
    SURNAMES = [
        '王', '李', '张', '刘', '陈', '杨', '黄', '赵', '周', '吴',
        '徐', '孙', '胡', '朱', '高', '林', '何', '郭', '马', '罗',
        '梁', '宋', '郑', '谢', '韩', '唐', '冯', '于', '董', '萧',
        '程', '曹', '袁', '邓', '许', '傅', '沈', '曾', '彭', '吕'
    ]
    
    GIVEN_NAMES = [
        '伟', '芳', '娜', '秀英', '敏', '静', '丽', '强', '磊', '军',
        '洋', '勇', '艳', '杰', '涛', '明', '超', '秀兰', '霞', '平',
        '刚', '桂英', '文', '华', '玲', '辉', '鑫', '斌', '波', '宇',
        '浩', '凯', '健', '俊', '帅', '晨', '博', '婷', '雪', '倩'
    ]
    
    DEPARTMENTS = [
        '技术部', '产品部', '市场部', '销售部', '人力资源部',
        '财务部', '行政部', '客服部', '研发部', '测试部',
        '设计部', '运营部', '采购部', '物流部', '质量部'
    ]
    
    NAME_COLUMN_VARIANTS = [
        '姓名', '员工姓名', '员工', '名字', '职工姓名', '职工'
    ]
    
    DEPARTMENT_COLUMN_VARIANTS = [
        '部门', '所属部门', '单位', '科室', '部门名称'
    ]
    
    DIMENSION_COLUMN_VARIANTS = {
        '工作业绩': ['工作业绩', '业绩', '绩效', '工作绩效'],
        '工作能力': ['工作能力', '能力', '专业能力', '业务能力'],
        '工作态度': ['工作态度', '态度', '责任心', '主动性'],
        '团队协作': ['团队协作', '协作', '团队', '合作']
    }
    
    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)
        else:
            random.seed(int(datetime.now().timestamp()))
        
        self.generated_employees: List[Dict[str, Any]] = []
    
    def generate_employee_name(self, add_variation: bool = False) -> str:
        surname = random.choice(self.SURNAMES)
        given_name = random.choice(self.GIVEN_NAMES)
        
        name = surname + given_name
        
        if add_variation:
            def add_middle_space(n):
                return ' '.join(list(n))
            
            variations = [
                lambda n: n,
                lambda n: n + ' ',
                lambda n: ' ' + n,
                lambda n: n + '(在职)',
                lambda n: n + '(离职)',
                add_middle_space,
            ]
            variation = random.choice(variations)
            name = variation(name)
        
        return name
    
    def generate_employees(self, count: int) -> List[Dict[str, Any]]:
        employees = []
        used_names = set()
        
        for _ in range(count):
            while True:
                name = self.generate_employee_name()
                if name not in used_names:
                    used_names.add(name)
                    break
            
            department = random.choice(self.DEPARTMENTS)
            
            scores = {
                '工作业绩': round(random.uniform(60, 100), 1),
                '工作能力': round(random.uniform(60, 100), 1),
                '工作态度': round(random.uniform(60, 100), 1),
                '团队协作': round(random.uniform(60, 100), 1)
            }
            
            employee = {
                '姓名': name,
                '部门': department,
                '维度评分': scores
            }
            
            employees.append(employee)
        
        self.generated_employees = employees
        return employees
    
    def generate_rating_sheet(
        self,
        employees: List[Dict[str, Any]],
        file_path: str,
        add_variations: bool = True
    ) -> None:
        rows = []
        
        if add_variations:
            name_col = random.choice(self.NAME_COLUMN_VARIANTS)
            dept_col = random.choice(self.DEPARTMENT_COLUMN_VARIANTS)
            
            dimension_cols = {}
            for std_name, variants in self.DIMENSION_COLUMN_VARIANTS.items():
                dimension_cols[std_name] = random.choice(variants)
        else:
            name_col = '姓名'
            dept_col = '部门'
            dimension_cols = {
                '工作业绩': '工作业绩',
                '工作能力': '工作能力',
                '工作态度': '工作态度',
                '团队协作': '团队协作'
            }
        
        for emp in employees:
            row = {
                name_col: emp['姓名'],
                dept_col: emp['部门']
            }
            
            for std_name, col_name in dimension_cols.items():
                row[col_name] = emp['维度评分'][std_name]
            
            rows.append(row)
        
        df = pd.DataFrame(rows)
        
        if add_variations:
            cols = df.columns.tolist()
            random.shuffle(cols)
            df = df[cols]
        
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext == '.xlsx':
            df.to_excel(file_path, index=False, engine='openpyxl')
        elif ext == '.csv':
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
        
        print(f"已生成评分表: {file_path}")
        print(f"  员工数量: {len(employees)}")
        print(f"  列名: {list(df.columns)}")
    
    def generate_multiple_sheets(
        self,
        output_dir: str,
        num_files: int = 5,
        num_employees: int = 10,
        add_variations: bool = True
    ) -> List[str]:
        all_employees = self.generate_employees(num_files * num_employees)
        
        generated_files = []
        
        for i in range(num_files):
            start_idx = i * num_employees
            end_idx = start_idx + num_employees
            file_employees = all_employees[start_idx:end_idx]
            
            if add_variations:
                for emp in file_employees:
                    if random.random() < 0.3:
                        original_name = emp['姓名']
                        
                        def add_middle_space(n):
                            return ' '.join(list(n))
                        
                        variations = [
                            lambda n: n + ' ',
                            lambda n: ' ' + n,
                            lambda n: n + '(在职)',
                            add_middle_space
                        ]
                        emp['姓名'] = random.choice(variations)(original_name)
            
            timestamp = datetime.now().strftime('%Y%m%d')
            dept_name = random.choice(self.DEPARTMENTS)
            
            file_format = random.choice(['.xlsx', '.csv'])
            file_name = f"绩效考核评分表_{dept_name}_{timestamp}{file_format}"
            file_path = os.path.join(output_dir, file_name)
            
            self.generate_rating_sheet(
                file_employees,
                file_path,
                add_variations=add_variations
            )
            
            generated_files.append(file_path)
        
        return generated_files
    
    def generate_ground_truth(self, output_path: str) -> None:
        if not self.generated_employees:
            print("没有生成的员工数据，无法生成真实数据")
            return
        
        rows = []
        for emp in self.generated_employees:
            row = {
                '姓名': emp['姓名'],
                '部门': emp['部门']
            }
            
            for dim_name, score in emp['维度评分'].items():
                row[dim_name] = score
            
            rows.append(row)
        
        df = pd.DataFrame(rows)
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        df.to_excel(output_path, index=False, engine='openpyxl')
        
        print(f"已生成真实数据文件: {output_path}")


def generate_test_data(
    output_dir: str,
    num_files: int = 5,
    num_employees: int = 10,
    seed: Optional[int] = None,
    add_variations: bool = True
) -> Dict[str, Any]:
    generator = TestDataGenerator(seed=seed)
    
    generated_files = generator.generate_multiple_sheets(
        output_dir=output_dir,
        num_files=num_files,
        num_employees=num_employees,
        add_variations=add_variations
    )
    
    ground_truth_path = os.path.join(output_dir, '真实数据_验证用.xlsx')
    generator.generate_ground_truth(ground_truth_path)
    
    return {
        'generated_files': generated_files,
        'ground_truth_path': ground_truth_path,
        'total_employees': num_files * num_employees,
        'num_files': num_files
    }
