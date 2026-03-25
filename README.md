# 物联网设备智能识别系统

基于机器学习的物联网设备流量分析与分类系统。

## 功能特性

- 支持上传 pcap/pcapng/cap 格式的网络报文文件
- 自动提取网络流量特征
- **支持10种机器学习算法供用户选择**
- 使用机器学习模型进行设备分类识别
- 支持6类物联网设备识别
- 提供可视化的Web界面
- 支持在线训练新模型

## 支持的机器学习算法

| 算法ID | 算法名称 | 描述 |
|--------|----------|------|
| random_forest | 随机森林 | 集成学习方法，通过多棵决策树投票进行分类 |
| gradient_boosting | 梯度提升 | 通过迭代训练弱分类器来提升模型性能 |
| extra_trees | 极端随机树 | 比随机森林更快的集成方法，随机性更强 |
| adaboost | AdaBoost | 自适应提升算法，关注错误分类的样本 |
| svm_rbf | SVM(RBF核) | 支持向量机，使用RBF核函数处理非线性分类 |
| svm_poly | SVM(多项式核) | 支持向量机，使用多项式核函数 |
| knn | K近邻 | 基于距离的分类方法，根据最近的K个邻居投票 |
| decision_tree | 决策树 | 基于特征划分的树形分类器，可解释性强 |
| logistic_regression | 逻辑回归 | 线性分类器，适合处理线性可分问题 |
| mlp | 多层感知机 | 神经网络分类器，适合处理复杂非线性关系 |

## 支持的设备类型

| 类别ID | 设备类型 |
|--------|----------|
| 0 | 智能加湿器/环境设备 |
| 1 | 智能灯具/照明设备 |
| 2 | 智能门铃/安防设备 |
| 3 | 智能插座/电源设备 |
| 4 | 智能音箱/语音助手 |
| 5 | 智能摄像头/监控设备 |

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 1. 查看可用算法

```bash
python train.py --list-models
```

### 2. 训练模型

使用现有数据训练模型（默认使用随机森林）：

```bash
python train.py --data ./data/train.csv --model-type random_forest
```

使用其他算法训练：

```bash
# 使用梯度提升
python train.py --data ./data/train.csv --model-type gradient_boosting

# 使用K近邻
python train.py --data ./data/train.csv --model-type knn

# 使用SVM
python train.py --data ./data/train.csv --model-type svm_rbf
```

### 3. 启动Web服务

```bash
python app.py
```

启动后访问 http://localhost:5000 即可使用Web界面。

### 4. 使用Web界面

1. 打开浏览器访问 http://localhost:5000
2. 点击上传区域或拖拽pcap文件
3. **选择识别算法**（可从10种算法中选择）
4. 点击"开始识别"按钮
5. 查看识别结果和各类别概率分布

### 5. 在线训练新模型

在Web界面中，可以上传训练数据CSV文件，选择算法后点击"选择训练数据并训练"按钮，即可在线训练新模型。

## API接口

### 获取可用模型列表

```
GET /api/models

返回:
{
  "models": [
    {"id": "random_forest", "name": "随机森林", "description": "..."},
    ...
  ],
  "current_model": {"type": "random_forest", "name": "随机森林"},
  "trained_models": ["random_forest", "knn"]
}
```

### 上传文件进行识别

```
POST /api/upload
Content-Type: multipart/form-data

参数:
- file: pcap文件
- model_type: 可选，指定使用的模型类型

返回:
{
  "success": true,
  "device_type": "智能摄像头/监控设备",
  "device_class": 5,
  "confidence": 95.5,
  "probabilities": {...},
  "packet_count": 1234,
  "model_type": "random_forest",
  "model_name": "随机森林"
}
```

### 训练新模型

```
POST /api/train
Content-Type: multipart/form-data

参数:
- file: 训练数据CSV文件
- model_type: 模型类型

返回:
{
  "success": true,
  "model_type": "random_forest",
  "model_name": "随机森林",
  "accuracy": 98.5,
  "train_size": 1000,
  "test_size": 250,
  "train_time": 2.5,
  "message": "随机森林模型训练完成并已保存"
}
```

### 获取系统状态

```
GET /api/status

返回:
{
  "model_loaded": true,
  "model_info": {...},
  "device_classes": {...},
  "trained_models": ["random_forest", "knn"]
}
```

## 项目结构

```
iot_device_classifier/
├── app.py              # Flask主应用
├── config.py           # 配置文件
├── feature_extractor.py # 特征提取模块
├── classifier.py       # 机器学习分类器（支持10种算法）
├── train.py            # 训练脚本
├── requirements.txt    # 依赖列表
├── templates/
│   └── index.html      # Web界面模板（含算法选择）
├── models/             # 保存训练好的模型
├── uploads/            # 临时上传文件
└── data/               # 训练数据
```

## 特征说明

系统从pcap文件中提取以下特征：

- IP层特征：长度、校验和、版本、TTL、标志位、DSCP、ECN
- TCP层特征：源端口、目的端口、长度、校验和、窗口大小、负载、时间差
- UDP层特征：源端口、目的端口、长度、校验和、负载、时间差
- TLS层特征：记录长度

特征聚合方式：对每个特征计算均值、标准差、最小值、最大值、中位数。

## 算法选择建议

- **随机森林**（默认）：通用性强，适合大多数场景
- **梯度提升**：准确率高，但训练时间较长
- **K近邻**：简单直观，适合小数据集
- **SVM**：适合高维特征空间
- **决策树**：可解释性强，适合需要理解模型决策过程的场景
- **多层感知机**：适合复杂非线性关系

## 注意事项

1. 需要安装Wireshark/tshark用于解析pcap文件
2. 首次使用需要先训练模型
3. 建议使用Python 3.8+
4. 大数据集训练可能需要较长时间
