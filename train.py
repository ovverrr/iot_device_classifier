import os
import sys
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from classifier import DeviceClassifier, AVAILABLE_MODELS
from config import MODEL_FOLDER, DATA_FOLDER


def train_model(data_file: str, model_type: str = 'random_forest'):
    """训练模型"""
    if model_type not in AVAILABLE_MODELS:
        print(f"错误: 不支持的模型类型 '{model_type}'")
        print(f"支持的模型类型: {', '.join(AVAILABLE_MODELS.keys())}")
        return None
    
    model_name = AVAILABLE_MODELS[model_type]['name']
    print(f"开始训练模型...")
    print(f"训练数据: {data_file}")
    print(f"模型类型: {model_name}")
    
    # 创建分类器
    classifier = DeviceClassifier()
    
    # 训练模型
    result = classifier.train(data_file, model_type=model_type)
    
    print(f"\n训练结果:")
    print(f"算法名称: {result['model_name']}")
    print(f"准确率: {result['accuracy'] * 100:.2f}%")
    print(f"训练集大小: {result['train_size']}")
    print(f"测试集大小: {result['test_size']}")
    print(f"训练耗时: {result['train_time']} 秒")
    
    # 保存模型
    model_path = os.path.join(MODEL_FOLDER, 'iot_classifier.joblib')
    classifier.save_model(model_path)
    
    # 打印详细分类报告
    print(f"\n分类报告:")
    report = result['report']
    for class_name, metrics in report.items():
        if isinstance(metrics, dict):
            print(f"  {class_name}:")
            print(f"    Precision: {metrics['precision']:.4f}")
            print(f"    Recall: {metrics['recall']:.4f}")
            print(f"    F1-score: {metrics['f1-score']:.4f}")
    
    return classifier


def list_models():
    """列出所有可用的模型"""
    print("可用的机器学习算法:")
    print("-" * 60)
    for key, config in AVAILABLE_MODELS.items():
        print(f"  {key}")
        print(f"    名称: {config['name']}")
        print(f"    描述: {config['description']}")
        print()


def main():
    parser = argparse.ArgumentParser(description='训练物联网设备分类模型')
    parser.add_argument('--data', type=str, default=None,
                        help='训练数据文件路径')
    parser.add_argument('--model-type', type=str, default='random_forest',
                        choices=list(AVAILABLE_MODELS.keys()),
                        help='模型类型')
    parser.add_argument('--list-models', action='store_true',
                        help='列出所有可用的模型')
    
    args = parser.parse_args()
    
    if args.list_models:
        list_models()
        return
    
    # 如果未指定数据文件，使用默认的train.csv
    if args.data is None:
        default_data = os.path.join(DATA_FOLDER, 'train.csv')
        if os.path.exists(default_data):
            args.data = default_data
            print(f"使用默认训练数据: {default_data}")
        else:
            print(f"错误: 未找到训练数据文件，请指定--data参数")
            print(f"默认路径: {default_data}")
            sys.exit(1)
    
    if not os.path.exists(args.data):
        print(f"错误: 数据文件不存在: {args.data}")
        sys.exit(1)
    
    train_model(args.data, args.model_type)


if __name__ == '__main__':
    main()
