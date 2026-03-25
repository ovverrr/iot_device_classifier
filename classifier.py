import numpy as np
import pandas as pd
import joblib
import os
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier, ExtraTreesClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from typing import Optional, Tuple, Dict, Any


# 可用的模型配置
AVAILABLE_MODELS = {
    'random_forest': {
        'name': '随机森林',
        'description': '集成学习方法，通过多棵决策树投票进行分类',
        'params': {
            'n_estimators': 100,
            'max_depth': 64,
            'random_state': 42,
            'n_jobs': -1
        }
    },
    'gradient_boosting': {
        'name': '梯度提升',
        'description': '通过迭代训练弱分类器来提升模型性能',
        'params': {
            'n_estimators': 100,
            'max_depth': 5,
            'random_state': 42
        }
    },
    'extra_trees': {
        'name': '极端随机树',
        'description': '比随机森林更快的集成方法，随机性更强',
        'params': {
            'n_estimators': 100,
            'max_depth': 64,
            'random_state': 42,
            'n_jobs': -1
        }
    },
    'adaboost': {
        'name': 'AdaBoost',
        'description': '自适应提升算法，关注错误分类的样本',
        'params': {
            'n_estimators': 100,
            'random_state': 42
        }
    },
    'svm_rbf': {
        'name': 'SVM(RBF核)',
        'description': '支持向量机，使用RBF核函数处理非线性分类',
        'params': {
            'kernel': 'rbf',
            'probability': True,
            'random_state': 42
        }
    },
    'svm_poly': {
        'name': 'SVM(多项式核)',
        'description': '支持向量机，使用多项式核函数',
        'params': {
            'kernel': 'poly',
            'degree': 3,
            'probability': True,
            'random_state': 42
        }
    },
    'knn': {
        'name': 'K近邻',
        'description': '基于距离的分类方法，根据最近的K个邻居投票',
        'params': {
            'n_neighbors': 5,
            'weights': 'distance',
            'n_jobs': -1
        }
    },
    'decision_tree': {
        'name': '决策树',
        'description': '基于特征划分的树形分类器，可解释性强',
        'params': {
            'max_depth': 20,
            'random_state': 42
        }
    },
    'logistic_regression': {
        'name': '逻辑回归',
        'description': '线性分类器，适合处理线性可分问题',
        'params': {
            'max_iter': 1000,
            'random_state': 42,
            'n_jobs': -1
        }
    },
    'mlp': {
        'name': '多层感知机',
        'description': '神经网络分类器，适合处理复杂非线性关系',
        'params': {
            'hidden_layer_sizes': (100, 50),
            'max_iter': 500,
            'random_state': 42
        }
    }
}


def create_classifier(model_type: str):
    """根据模型类型创建分类器"""
    if model_type not in AVAILABLE_MODELS:
        raise ValueError(f"Unknown model type: {model_type}")
    
    config = AVAILABLE_MODELS[model_type]
    params = config['params'].copy()
    
    if model_type == 'random_forest':
        return RandomForestClassifier(**params)
    elif model_type == 'gradient_boosting':
        return GradientBoostingClassifier(**params)
    elif model_type == 'extra_trees':
        return ExtraTreesClassifier(**params)
    elif model_type == 'adaboost':
        return AdaBoostClassifier(**params)
    elif model_type in ['svm_rbf', 'svm_poly']:
        return SVC(**params)
    elif model_type == 'knn':
        return KNeighborsClassifier(**params)
    elif model_type == 'decision_tree':
        return DecisionTreeClassifier(**params)
    elif model_type == 'logistic_regression':
        return LogisticRegression(**params)
    elif model_type == 'mlp':
        return MLPClassifier(**params)
    else:
        raise ValueError(f"Unknown model type: {model_type}")


class DeviceClassifier:
    """物联网设备分类器"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model: Optional[Pipeline] = None
        self.model_type: Optional[str] = None
        self.model_path = model_path
        self.feature_columns = [
            'ip_len', 'ip_chk', 'ip_version', 'ip_ttl',
            'ip_df', 'ip_mf', 'ip_rb', 'ip_dscp', 'ip_ecn',
            'tcp_srcport', 'tcp_dstport', 'tcp_len', 'tcp_chk',
            'tcp_winsize', 'tcp_load', 'tcp_time_delta', 'tcp_time_relative',
            'udp_srcport', 'udp_dstport', 'udp_len', 'udp_chk',
            'udp_load', 'udp_time_delta', 'udp_time_relative',
            'tls_len'
        ]
        
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
    
    def train(self, data_file: str, model_type: str = 'random_forest') -> Dict[str, Any]:
        """训练模型"""
        self.model_type = model_type
        
        # 加载数据
        df = pd.read_csv(data_file, header=None).fillna(0)
        
        # 第一列是类别标签，其余列是特征
        y = df.iloc[:, 0].values
        X = df.iloc[:, 1:].values
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # 创建分类器
        classifier = create_classifier(model_type)
        
        # 创建pipeline
        self.model = Pipeline([
            ('scaler', StandardScaler()),
            ('classifier', classifier)
        ])
        
        # 训练
        import time
        start_time = time.time()
        self.model.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        # 评估
        y_pred = self.model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        report = classification_report(y_test, y_pred, output_dict=True)
        
        # 获取模型名称
        model_name = AVAILABLE_MODELS[model_type]['name']
        
        return {
            'model_type': model_type,
            'model_name': model_name,
            'accuracy': accuracy,
            'report': report,
            'train_size': len(X_train),
            'test_size': len(X_test),
            'train_time': round(train_time, 2)
        }
    
    def predict(self, features: np.ndarray) -> Tuple[int, np.ndarray]:
        """预测设备类别"""
        if self.model is None:
            raise ValueError("Model not loaded. Please train or load a model first.")
        
        # 确保特征是2D数组
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        # 预测
        prediction = self.model.predict(features)[0]
        probabilities = self.model.predict_proba(features)[0]
        
        return int(prediction), probabilities
    
    def predict_from_dataframe(self, df: pd.DataFrame) -> Tuple[int, np.ndarray]:
        """从DataFrame预测"""
        features = df.values.flatten()
        return self.predict(features)
    
    def save_model(self, path: str):
        """保存模型"""
        if self.model is None:
            raise ValueError("No model to save")
        joblib.dump({
            'model': self.model,
            'model_type': self.model_type
        }, path)
        print(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """加载模型"""
        data = joblib.load(path)
        if isinstance(data, dict):
            self.model = data['model']
            self.model_type = data.get('model_type', 'unknown')
        else:
            self.model = data
            self.model_type = 'unknown'
        print(f"Model loaded from {path}")
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """获取特征重要性（仅适用于树模型）"""
        if self.model is None:
            return None
        
        classifier = self.model.named_steps['classifier']
        if hasattr(classifier, 'feature_importances_'):
            importances = classifier.feature_importances_
            return dict(zip(self.feature_columns, importances))
        return None
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息"""
        if self.model is None:
            return {'loaded': False}
        
        info = {
            'loaded': True,
            'model_type': self.model_type,
            'model_name': AVAILABLE_MODELS.get(self.model_type, {}).get('name', 'Unknown')
        }
        
        # 获取特征重要性（如果有）
        importance = self.get_feature_importance()
        if importance:
            info['has_feature_importance'] = True
        
        return info
