import os
import json

# 基础路径配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
MODEL_FOLDER = os.path.join(BASE_DIR, 'models')
DATA_FOLDER = os.path.join(BASE_DIR, 'data')

# 确保目录存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(MODEL_FOLDER, exist_ok=True)
os.makedirs(DATA_FOLDER, exist_ok=True)

# 默认设备类别映射（IoT设备识别）
DEFAULT_DEVICE_CLASSES = {
    0: "智能加湿器/环境设备",
    1: "智能灯具/照明设备",
    2: "智能门铃/安防设备",
    3: "智能插座/电源设备",
    4: "智能音箱/语音助手",
    5: "智能摄像头/监控设备"
}

# 当前使用的设备类别（可动态更新）
DEVICE_CLASSES = DEFAULT_DEVICE_CLASSES.copy()


def load_class_names(class_names_file: str):
    """从文件加载类别名称"""
    global DEVICE_CLASSES
    if os.path.exists(class_names_file):
        with open(class_names_file, 'r', encoding='utf-8') as f:
            loaded = json.load(f)
            # 将字符串键转换为整数
            DEVICE_CLASSES = {int(k): v for k, v in loaded.items()}
        print(f"已加载类别名称: {class_names_file}")
        return True
    return False


def save_class_names(class_names_file: str, class_names: dict):
    """保存类别名称到文件"""
    with open(class_names_file, 'w', encoding='utf-8') as f:
        json.dump(class_names, f, ensure_ascii=False, indent=2)
    print(f"类别名称已保存: {class_names_file}")


def get_class_name(class_id: int) -> str:
    """获取类别名称"""
    return DEVICE_CLASSES.get(class_id, f"类别{class_id}")


def set_class_names(class_names: dict):
    """设置类别名称"""
    global DEVICE_CLASSES
    DEVICE_CLASSES = class_names.copy()


def reset_to_default():
    """重置为默认类别"""
    global DEVICE_CLASSES
    DEVICE_CLASSES = DEFAULT_DEVICE_CLASSES.copy()


# 尝试加载已保存的类别名称
_class_names_file = os.path.join(DATA_FOLDER, 'class_names.json')
load_class_names(_class_names_file)

# tshark路径（根据实际安装位置修改）
TSHARK_PATH = None  # 如果在系统PATH中可以设为None，否则指定完整路径
