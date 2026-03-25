"""
数据集转换工具
支持将多种公开IoT数据集转换为系统可用的格式
"""

import os
import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any
import json


class DatasetConverter:
    """数据集转换器"""
    
    # 已知的公开数据集格式映射
    KNOWN_DATASETS = {
        'n-baiot': {
            'name': 'N-BaIoT',
            'description': '物联网僵尸网络攻击数据集',
            'url': 'https://archive.ics.uci.edu/ml/datasets/N-BaIoT',
            'label_column': 'label',
            'skip_columns': [],
            'label_mapping': None
        },
        'cicids': {
            'name': 'CICIDS',
            'description': '入侵检测数据集',
            'url': 'https://www.unb.ca/cic/datasets/',
            'label_column': 'Label',
            'skip_columns': [],
            'label_mapping': None
        },
        'iot_intrusion': {
            'name': 'IoT-23',
            'description': 'IoT网络流量恶意软件数据集',
            'url': 'https://www.stratosphereips.org/datasets-iot23',
            'label_column': 'label',
            'skip_columns': [],
            'label_mapping': None
        },
        'custom': {
            'name': '自定义格式',
            'description': '用户自定义的数据集格式',
            'label_column': None,
            'skip_columns': [],
            'label_mapping': None
        }
    }
    
    def __init__(self, output_dir: str = './data'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def convert_csv(self, 
                    input_file: str,
                    output_file: str = None,
                    label_column: str = None,
                    skip_columns: List[str] = None,
                    label_mapping: Dict[str, int] = None,
                    class_names: Dict[int, str] = None) -> str:
        """
        转换CSV格式的数据集
        
        Args:
            input_file: 输入文件路径
            output_file: 输出文件路径（默认自动生成）
            label_column: 标签列名（默认使用最后一列）
            skip_columns: 需要跳过的列名
            label_mapping: 标签到数字的映射（如 {'malware': 1, 'benign': 0}）
            class_names: 类别ID到名称的映射（如 {0: '良性', 1: '恶意'}）
        
        Returns:
            输出文件路径
        """
        print(f"正在读取文件: {input_file}")
        df = pd.read_csv(input_file)
        
        print(f"数据集形状: {df.shape}")
        print(f"列名: {list(df.columns)}")
        
        # 处理跳过列
        if skip_columns:
            df = df.drop(columns=[col for col in skip_columns if col in df.columns])
            print(f"跳过列后形状: {df.shape}")
        
        # 确定标签列
        if label_column is None:
            label_column = df.columns[-1]
            print(f"自动选择最后一列作为标签: {label_column}")
        
        # 分离标签和特征
        if label_column in df.columns:
            labels = df[label_column]
            features = df.drop(columns=[label_column])
        else:
            raise ValueError(f"标签列 '{label_column}' 不存在于数据集中")
        
        # 处理非数值特征
        features = self._process_features(features)
        
        # 处理标签
        labels = self._process_labels(labels, label_mapping)
        
        # 合并：第一列为标签，其余为特征
        result = pd.concat([labels, features], axis=1)
        
        # 移除包含NaN的行
        result = result.dropna()
        
        # 生成输出文件路径
        if output_file is None:
            base_name = os.path.splitext(os.path.basename(input_file))[0]
            output_file = os.path.join(self.output_dir, f'{base_name}_converted.csv')
        
        # 保存
        result.to_csv(output_file, header=False, index=False)
        print(f"转换完成，保存到: {output_file}")
        print(f"转换后数据集形状: {result.shape}")
        
        # 保存类别名称映射
        if class_names:
            class_names_file = output_file.replace('.csv', '_class_names.json')
            with open(class_names_file, 'w', encoding='utf-8') as f:
                json.dump(class_names, f, ensure_ascii=False, indent=2)
            print(f"类别名称映射保存到: {class_names_file}")
        
        # 打印类别统计
        print("\n类别分布:")
        print(labels.value_counts())
        
        return output_file
    
    def _process_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理特征列，将非数值特征转换为数值"""
        result = df.copy()
        
        for col in result.columns:
            if result[col].dtype == 'object':
                # 尝试转换为数值
                try:
                    result[col] = pd.to_numeric(result[col], errors='coerce')
                except:
                    # 如果失败，使用标签编码
                    result[col] = pd.Categorical(result[col]).codes
                    print(f"列 '{col}' 使用标签编码")
        
        # 填充NaN
        result = result.fillna(0)
        
        return result
    
    def _process_labels(self, labels: pd.Series, 
                        label_mapping: Dict[str, int] = None) -> pd.Series:
        """处理标签列"""
        if labels.dtype == 'object' or labels.dtype.name == 'category':
            if label_mapping:
                # 使用提供的映射
                result = labels.map(label_mapping)
                if result.isna().any():
                    unmapped = labels[result.isna()].unique()
                    print(f"警告: 以下标签未在映射中找到: {unmapped}")
            else:
                # 自动创建映射
                unique_labels = labels.unique()
                label_mapping = {label: idx for idx, label in enumerate(unique_labels)}
                result = labels.map(label_mapping)
                print(f"自动创建标签映射: {label_mapping}")
        else:
            result = labels
        
        return result.astype(int)
    
    def convert_from_known_dataset(self,
                                   input_file: str,
                                   dataset_type: str,
                                   output_file: str = None,
                                   custom_label_mapping: Dict[str, int] = None) -> str:
        """
        转换已知格式的数据集
        
        Args:
            input_file: 输入文件路径
            dataset_type: 数据集类型（如 'n-baiot', 'cicids', 'iot_intrusion'）
            output_file: 输出文件路径
            custom_label_mapping: 自定义标签映射（覆盖默认映射）
        """
        if dataset_type not in self.KNOWN_DATASETS:
            raise ValueError(f"未知的数据集类型: {dataset_type}，支持的类型: {list(self.KNOWN_DATASETS.keys())}")
        
        config = self.KNOWN_DATASETS[dataset_type]
        print(f"使用 {config['name']} 格式进行转换")
        
        label_mapping = custom_label_mapping or config.get('label_mapping')
        
        return self.convert_csv(
            input_file=input_file,
            output_file=output_file,
            label_column=config['label_column'],
            skip_columns=config['skip_columns'],
            label_mapping=label_mapping
        )
    
    def preview_dataset(self, file_path: str, num_rows: int = 5):
        """预览数据集"""
        print(f"\n{'='*60}")
        print(f"数据集预览: {file_path}")
        print(f"{'='*60}")
        
        df = pd.read_csv(file_path, nrows=num_rows)
        
        print(f"\n形状: {df.shape}")
        print(f"\n列名和数据类型:")
        for col in df.columns:
            print(f"  {col}: {df[col].dtype}")
        
        print(f"\n前 {num_rows} 行数据:")
        print(df.to_string())
        
        # 统计信息
        print(f"\n数值列统计:")
        print(df.describe())
        
        # 如果有非数值列，显示其唯一值
        for col in df.columns:
            if df[col].dtype == 'object':
                unique_vals = df[col].unique()
                if len(unique_vals) <= 20:
                    print(f"\n列 '{col}' 的唯一值: {unique_vals}")
                else:
                    print(f"\n列 '{col}' 有 {len(unique_vals)} 个唯一值")
    
    def create_iot_device_mapping(self, devices: List[str]) -> Dict[str, int]:
        """
        创建IoT设备类别映射
        
        Args:
            devices: 设备名称列表
        
        Returns:
            设备名称到类别ID的映射
        """
        # 常见IoT设备分类
        device_categories = {
            '摄像头': ['camera', 'cam', 'ipcam', 'webcam', '监控'],
            '智能音箱': ['speaker', 'alexa', 'echo', 'google_home', '音箱'],
            '智能灯泡': ['light', 'bulb', 'lamp', '灯'],
            '智能插座': ['plug', 'outlet', 'socket', '插座'],
            '传感器': ['sensor', 'thermometer', '湿度', '温度'],
            '路由器': ['router', 'gateway', 'ap', '路由'],
            '电视': ['tv', 'television', '电视'],
            '冰箱': ['fridge', 'refrigerator', '冰箱'],
            '洗衣机': ['washer', 'washing', '洗衣机'],
            '空调': ['ac', 'air', 'conditioner', '空调'],
            '门锁': ['lock', 'door', '门锁'],
            '扫地机器人': ['robot', 'vacuum', '扫地'],
        }
        
        mapping = {}
        for device in devices:
            device_lower = device.lower()
            category_id = None
            
            for cat_id, (cat_name, keywords) in enumerate(device_categories.items()):
                if any(keyword in device_lower for keyword in keywords):
                    category_id = cat_id
                    break
            
            if category_id is None:
                category_id = len(device_categories)
            
            mapping[device] = category_id
        
        return mapping


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='数据集转换工具')
    parser.add_argument('input', type=str, help='输入文件路径')
    parser.add_argument('--output', type=str, default=None, help='输出文件路径')
    parser.add_argument('--dataset-type', type=str, default='custom',
                        choices=list(DatasetConverter.KNOWN_DATASETS.keys()),
                        help='数据集类型')
    parser.add_argument('--label-column', type=str, default=None,
                        help='标签列名称')
    parser.add_argument('--skip-columns', type=str, nargs='+', default=[],
                        help='需要跳过的列')
    parser.add_argument('--label-mapping', type=str, default=None,
                        help='标签映射JSON字符串，如 \'{"malware": 1, "benign": 0}\'')
    parser.add_argument('--preview', action='store_true',
                        help='仅预览数据集，不进行转换')
    
    args = parser.parse_args()
    
    converter = DatasetConverter()
    
    if args.preview:
        converter.preview_dataset(args.input)
        return
    
    # 解析标签映射
    label_mapping = None
    if args.label_mapping:
        label_mapping = json.loads(args.label_mapping)
    
    if args.dataset_type != 'custom':
        converter.convert_from_known_dataset(
            input_file=args.input,
            dataset_type=args.dataset_type,
            output_file=args.output,
            custom_label_mapping=label_mapping
        )
    else:
        converter.convert_csv(
            input_file=args.input,
            output_file=args.output,
            label_column=args.label_column,
            skip_columns=args.skip_columns,
            label_mapping=label_mapping
        )


if __name__ == '__main__':
    main()
