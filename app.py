import os
import sys
import uuid
import numpy as np
from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename
import pandas as pd

# 添加当前目录到path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import UPLOAD_FOLDER, MODEL_FOLDER, DATA_FOLDER, DEVICE_CLASSES, TSHARK_PATH
from feature_extractor import FeatureExtractor
from classifier import DeviceClassifier, AVAILABLE_MODELS

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# 初始化组件
feature_extractor = FeatureExtractor(tshark_path=TSHARK_PATH)
classifier = DeviceClassifier()

# 存储已训练的模型
trained_models = {}

# 加载预训练模型
MODEL_PATH = os.path.join(MODEL_FOLDER, 'iot_classifier.joblib')
if os.path.exists(MODEL_PATH):
    classifier.load_model(MODEL_PATH)
    trained_models[classifier.model_type or 'default'] = classifier.model


def allowed_file(filename):
    """检查文件扩展名"""
    ALLOWED_EXTENSIONS = {'pcap', 'pcapng', 'cap'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """主页"""
    return render_template('index.html', device_classes=DEVICE_CLASSES)


@app.route('/api/models', methods=['GET'])
def get_models():
    """获取可用的模型列表"""
    models_list = []
    for key, config in AVAILABLE_MODELS.items():
        models_list.append({
            'id': key,
            'name': config['name'],
            'description': config['description']
        })
    
    # 获取当前已训练的模型
    current_model = None
    if classifier.model is not None:
        current_model = {
            'type': classifier.model_type,
            'name': AVAILABLE_MODELS.get(classifier.model_type, {}).get('name', 'Unknown')
        }
    
    return jsonify({
        'models': models_list,
        'current_model': current_model,
        'trained_models': list(trained_models.keys())
    })


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """上传pcap文件并进行设备识别"""
    if 'file' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的文件格式，请上传.pcap、.pcapng或.cap文件'}), 400
    
    # 获取请求的模型类型
    model_type = request.form.get('model_type', None)
    
    # 如果指定了模型类型且该模型已训练，则使用该模型
    if model_type and model_type in trained_models:
        classifier.model = trained_models[model_type]
        classifier.model_type = model_type
    elif classifier.model is None:
        return jsonify({'error': '模型未加载，请先训练模型'}), 500
    
    try:
        # 保存上传的文件
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        # 提取特征
        features_df = feature_extractor.extract_from_pcap(filepath)
        
        if features_df.empty:
            os.remove(filepath)
            return jsonify({'error': '无法从文件中提取特征，请检查文件是否为有效的pcap文件'}), 400
        
        # 聚合特征
        aggregated_features = feature_extractor.aggregate_features(features_df)
        
        # 预测
        prediction, probabilities = classifier.predict(aggregated_features)
        
        # 获取设备类别名称
        device_type = DEVICE_CLASSES.get(prediction, f"未知设备(类别{prediction})")
        
        # 计算所有类别的概率
        prob_dict = {}
        for i, prob in enumerate(probabilities):
            class_name = DEVICE_CLASSES.get(i, f"类别{i}")
            prob_dict[class_name] = round(float(prob) * 100, 2)
        
        # 清理临时文件
        os.remove(filepath)
        
        return jsonify({
            'success': True,
            'device_type': device_type,
            'device_class': prediction,
            'confidence': round(float(max(probabilities)) * 100, 2),
            'probabilities': prob_dict,
            'packet_count': len(features_df),
            'model_type': classifier.model_type,
            'model_name': AVAILABLE_MODELS.get(classifier.model_type, {}).get('name', 'Unknown')
        })
        
    except Exception as e:
        # 清理临时文件
        if os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'error': f'处理失败: {str(e)}'}), 500


@app.route('/api/train', methods=['POST'])
def train_model():
    """训练新模型"""
    if 'file' not in request.files:
        return jsonify({'error': '没有上传训练数据文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400
    
    try:
        # 保存训练数据
        filename = secure_filename(file.filename)
        filepath = os.path.join(DATA_FOLDER, filename)
        file.save(filepath)
        
        # 获取模型类型
        model_type = request.form.get('model_type', 'random_forest')
        
        if model_type not in AVAILABLE_MODELS:
            return jsonify({'error': f'不支持的模型类型: {model_type}'}), 400
        
        # 训练模型
        global classifier
        classifier = DeviceClassifier()
        result = classifier.train(filepath, model_type=model_type)
        
        # 保存模型到字典
        trained_models[model_type] = classifier.model
        
        # 保存模型到文件
        classifier.save_model(MODEL_PATH)
        
        # 获取模型名称
        model_name = AVAILABLE_MODELS[model_type]['name']
        
        return jsonify({
            'success': True,
            'model_type': model_type,
            'model_name': model_name,
            'accuracy': round(result['accuracy'] * 100, 2),
            'train_size': result['train_size'],
            'test_size': result['test_size'],
            'train_time': result['train_time'],
            'message': f'{model_name}模型训练完成并已保存'
        })
        
    except Exception as e:
        return jsonify({'error': f'训练失败: {str(e)}'}), 500


@app.route('/api/switch_model', methods=['POST'])
def switch_model():
    """切换当前使用的模型"""
    model_type = request.json.get('model_type')
    
    if not model_type:
        return jsonify({'error': '未指定模型类型'}), 400
    
    if model_type not in trained_models:
        return jsonify({'error': f'模型 {model_type} 尚未训练'}), 400
    
    classifier.model = trained_models[model_type]
    classifier.model_type = model_type
    
    return jsonify({
        'success': True,
        'model_type': model_type,
        'model_name': AVAILABLE_MODELS.get(model_type, {}).get('name', 'Unknown'),
        'message': f'已切换到 {AVAILABLE_MODELS.get(model_type, {}).get("name", "Unknown")} 模型'
    })


@app.route('/api/status', methods=['GET'])
def get_status():
    """获取系统状态"""
    model_info = classifier.get_model_info() if hasattr(classifier, 'get_model_info') else {
        'loaded': classifier.model is not None
    }
    
    return jsonify({
        'model_loaded': classifier.model is not None,
        'model_info': model_info,
        'device_classes': DEVICE_CLASSES,
        'trained_models': list(trained_models.keys())
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
