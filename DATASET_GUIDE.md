# 数据集转换使用说明

## 支持的数据集格式

系统期望的训练数据格式：
```
CSV文件，第一列为类别标签（整数），其余列为特征值
```

## 使用数据集转换工具

### 1. 基本用法

```bash
# 预览数据集
python data_converter.py your_dataset.csv --preview

# 转换数据集（自动检测标签列）
python data_converter.py your_dataset.csv --output ./data/train.csv

# 指定标签列
python data_converter.py your_dataset.csv --label-column "label" --output ./data/train.csv
```

### 2. 使用已知数据集格式

```bash
# N-BaIoT 数据集
python data_converter.py nbaiot.csv --dataset-type n-baiot --output ./data/train.csv

# CICIDS 数据集
python data_converter.py cicids.csv --dataset-type cicids --output ./data/train.csv

# IoT-23 数据集
python data_converter.py iot23.csv --dataset-type iot_intrusion --output ./data/train.csv
```

### 3. 自定义标签映射

如果你的标签是字符串（如 "malware", "benign"），需要映射为数字：

```bash
python data_converter.py your_dataset.csv \
    --label-column "attack_type" \
    --label-mapping '{"malware": 1, "benign": 0, "mirai": 2, "gafgyt": 3}' \
    --output ./data/train.csv
```

### 4. 跳过某些列

```bash
python data_converter.py your_dataset.csv \
    --skip-columns timestamp source_ip destination_ip \
    --label-column "label" \
    --output ./data/train.csv
```

### 5. 使用Python代码

```python
from data_converter import DatasetConverter

converter = DatasetConverter(output_dir='./data')

# 预览数据集
converter.preview_dataset('your_dataset.csv')

# 转换数据集
output_file = converter.convert_csv(
    input_file='your_dataset.csv',
    label_column='label',  # 标签列名
    skip_columns=['timestamp', 'ip'],  # 跳过的列
    label_mapping={'malware': 1, 'benign': 0}  # 标签映射
)

# 使用已知数据集格式
output_file = converter.convert_from_known_dataset(
    input_file='nbaiot.csv',
    dataset_type='n-baiot'
)

# 训练模型
from classifier import DeviceClassifier
classifier = DeviceClassifier()
result = classifier.train(output_file, model_type='random_forest')
print(f"准确率: {result['accuracy']*100:.2f}%")
```

## 常见公开IoT数据集

### 1. N-BaIoT
- 链接: https://archive.ics.uci.edu/ml/datasets/N-BaIoT
- 特点: 包含多种IoT设备的僵尸网络攻击流量
- 格式: 每行一条流量记录，包含94个特征

```bash
python data_converter.py dataset.csv --dataset-type n-baiot --output ./data/nbaiot_train.csv
```

### 2. CICIDS
- 链接: https://www.unb.ca/cic/datasets/
- 特点: 包含多种网络攻击类型
- 格式: CSV格式，包含流量特征

```bash
python data_converter.py dataset.csv --dataset-type cicids --output ./data/cicids_train.csv
```

### 3. IoT-23
- 链接: https://www.stratosphereips.org/datasets-iot23
- 特点: IoT网络流量恶意软件数据集
- 格式: CSV格式

```bash
python data_converter.py dataset.csv --dataset-type iot_intrusion --output ./data/iot23_train.csv
```

### 4. Bot-IoT
- 链接: https://research.unsw.edu.au/projects/bot-iot-dataset
- 特点: 包含正常流量和多种僵尸网络攻击

### 5. UNSW-NB15
- 链接: https://research.unsw.edu.au/projects/unsw-nb15-dataset
- 特点: 现代网络攻击和正常流量混合数据集

## 转换后的完整流程

```bash
# 1. 转换数据集
python data_converter.py public_dataset.csv --dataset-type n-baiot --output ./data/train.csv

# 2. 训练模型
python train.py --data ./data/train.csv --model-type random_forest

# 3. 启动Web服务
python app.py
```

## 注意事项

1. **特征维度**: 转换后的数据特征数量可能与原有模型不同，需要重新训练
2. **类别数量**: 不同数据集的类别数量不同，需要相应调整 `config.py` 中的 `DEVICE_CLASSES`
3. **数据质量**: 建议先用 `--preview` 查看数据集，确认标签和特征正确
4. **大数据集**: 如果数据集很大，训练时间会较长，建议使用 `random_forest` 或 `gradient_boosting`
