from anyio import Path
import torch
import torch.nn as nn
import torch.optim as optim
import torchvision
from torchvision import transforms
from PIL import Image
from typing import Dict
import os
import numpy as np
import ssl
import sys

from lib.base_serv import msg_bot
from lib.base_serv.log import LOG,  log_decorator

# 禁用 SSL 证书验证
ssl._create_default_https_context = ssl._create_unverified_context

# PyTorch预设环境变量
if getattr(sys, 'frozen', False):
    base_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(Path(__file__).parent.parent)
torch.hub.set_dir(
    f'{base_dir}/cache/torch_cache')  # 设置模型缓存目录
# 设置Torch主目录
os.environ['TORCH_HOME'] = f'{base_dir}/cache/torch_cache'
# 设置TorchVision缓存目录
os.environ['TORCHVISION_HOME'] = f'{base_dir}/cache/torch_cache'


class ImageRecognizer:
    """图像识别类"""

    def __init__(self, model_path: str = None, confidence_threshold: float = 0.5):
        """
        初始化图像识别器
        :param model_path: 预训练模型路径(可选)
        :param confidence_threshold: 预测置信度阈值(0-1)
        """
        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.classes = []
        self.confidence_threshold = confidence_threshold
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                 std=[0.229, 0.224, 0.225])
        ])

        if model_path and os.path.exists(model_path):
            self.load_model(model_path)

    @log_decorator("utils.image_recognition.ImageRecognizer")
    def create_model(self, num_classes: int) -> None:
        """创建新的分类模型"""
        # 使用预训练的ResNet18作为基础模型
        weights = torchvision.models.ResNet18_Weights.DEFAULT
        self.model = torchvision.models.resnet18(weights=weights)
        # 修改最后一层全连接层
        num_features = self.model.fc.in_features
        self.model.fc = nn.Linear(num_features, num_classes)
        self.model = self.model.to(self.device)

    @log_decorator("utils.image_recognition.ImageRecognizer")
    def train(self, dataset_path: str, epochs: int = 20,
              batch_size: int = 32, lr: float = 0.0005) -> None:
        """
        训练模型
        :param dataset_path: 训练数据集路径
        :param epochs: 训练轮数(默认增加到20)
        :param batch_size: 批量大小
        :param lr: 学习率(默认降低到0.0005)
        """
        if not self.model:
            raise ValueError("模型未初始化，请先调用create_model()")

        # 针对屏幕截图的预处理
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                 std=[0.229, 0.224, 0.225])
        ])

        # 准备数据集
        dataset = torchvision.datasets.ImageFolder(
            root=dataset_path,
            transform=self.transform
        )
        self.classes = dataset.classes

        # 划分训练集和验证集
        train_size = int(0.8 * len(dataset))
        val_size = len(dataset) - train_size
        train_dataset, val_dataset = torch.utils.data.random_split(
            dataset, [train_size, val_size]
        )

        # 创建数据加载器
        train_loader = torch.utils.data.DataLoader(
            train_dataset, batch_size=batch_size, shuffle=True
        )
        val_loader = torch.utils.data.DataLoader(
            val_dataset, batch_size=batch_size
        )

        # 定义损失函数和优化器(添加L2正则化)
        criterion = nn.CrossEntropyLoss()
        optimizer = optim.AdamW(self.model.parameters(),
                                lr=lr,
                                weight_decay=0.01)  # L2正则化

        # 添加学习率调度器
        scheduler = optim.lr_scheduler.ReduceLROnPlateau(
            optimizer,
            mode='min',
            factor=0.1,
            patience=3
        )

        # 初始化记录字典
        history = {'train_loss': [], 'val_loss': [], 'val_acc': []}

        # 训练循环
        for epoch in range(epochs):
            self.model.train()
            train_loss = 0.0
            for inputs, labels in train_loader:
                inputs, labels = inputs.to(self.device), labels.to(self.device)

                optimizer.zero_grad()
                outputs = self.model(inputs)
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()

                train_loss += loss.item() * inputs.size(0)

            # 验证阶段
            self.model.eval()
            val_loss = 0.0
            correct = 0
            total = 0
            with torch.no_grad():
                for inputs, labels in val_loader:
                    inputs, labels = inputs.to(
                        self.device), labels.to(self.device)
                    outputs = self.model(inputs)
                    loss = criterion(outputs, labels)
                    val_loss += loss.item() * inputs.size(0)

                    _, predicted = torch.max(outputs.data, 1)
                    total += labels.size(0)
                    correct += (predicted == labels).sum().item()

            # 打印训练进度并更新学习率
            train_loss = train_loss / len(train_loader.dataset)
            val_loss = val_loss / len(val_loader.dataset)
            val_acc = correct / total
            LOG.debug(f"Epoch {epoch+1}/{epochs} - "
                      f"Train Loss: {train_loss:.4f} - "
                      f"Val Loss: {val_loss:.4f} - "
                      f"Val Acc: {val_acc:.4f}")

            # 根据验证损失调整学习率
            scheduler.step(val_loss)

            # 记录训练指标
            history['train_loss'].append(train_loss)
            history['val_loss'].append(val_loss)
            history['val_acc'].append(val_acc)

            # 早停机制(如果验证损失连续5轮不下降)
            if len(history['val_loss']) > 5 and val_loss > max(history['val_loss'][-5:]):
                LOG.debug("Early stopping triggered")
                break

        # 训练完成后进行模型评估
        LOG.debug("\n=== 模型评估报告 ===")

        # 在完整训练集和验证集上评估
        for name, loader in [("训练集", train_loader), ("验证集", val_loader)]:
            self.model.eval()
            all_preds = []
            all_labels = []

            with torch.no_grad():
                for inputs, labels in loader:
                    inputs = inputs.to(self.device)
                    outputs = self.model(inputs)
                    _, preds = torch.max(outputs, 1)

                    all_preds.extend(preds.cpu().numpy())
                    all_labels.extend(labels.cpu().numpy())

            # 计算整体准确率
            accuracy = (np.array(all_preds) == np.array(all_labels)).mean()
            LOG.debug(f"\n{name}准确率: {accuracy:.4f}")

            # 计算每个类别的指标
            from sklearn.metrics import classification_report
            LOG.debug(f"\n{name}分类报告:")
            # 获取实际存在的类别标签
            present_labels = np.unique(np.concatenate([all_labels, all_preds]))
            present_classes = [self.classes[i]
                               for i in present_labels if i < len(self.classes)]
            LOG.debug(classification_report(
                all_labels,
                all_preds,
                labels=present_labels,
                target_names=present_classes,
                digits=4
            ))

            # 输出混淆矩阵
            from sklearn.metrics import confusion_matrix
            cm = confusion_matrix(all_labels, all_preds)
            LOG.debug(f"\n{name}混淆矩阵:")
            LOG.debug("\n"+np.array2string(cm))

    @log_decorator("utils.image_recognition.ImageRecognizer")
    def predict(self, image_input: str | Image.Image) -> Dict[str, float]:
        """
        预测图像类别
        :param image_input: 图像路径(str)或PIL.Image对象
        :return: 预测结果字典 {类别: 置信度}
                 当所有类别置信度低于阈值时返回{"未知": 1.0}
        """
        if not self.model:
            raise ValueError("模型未加载，请先调用create_model()或load_model()")

        # 处理不同类型的输入
        if isinstance(image_input, str):
            if not os.path.exists(image_input):
                raise FileNotFoundError(f"图像文件不存在: {image_input}")
            image = Image.open(image_input).convert('RGB')
        elif isinstance(image_input, Image.Image):
            image = image_input.convert('RGB')
        else:
            raise TypeError("输入必须是图像路径(str)或PIL.Image对象")

        # 预处理图像
        image = self.transform(image).unsqueeze(0).to(self.device)

        # 预测
        self.model.eval()
        with torch.no_grad():
            outputs = self.model(image)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)

        # 转换为类别和置信度字典
        results = {
            self.classes[i]: float(probabilities[i])
            for i in range(len(self.classes))
        }

        # 按置信度排序
        sorted_results = dict(sorted(
            results.items(),
            key=lambda item: item[1],
            reverse=True
        ))

        # 检查所有类别置信度是否都低于阈值
        all_low_confidence = all(conf < self.confidence_threshold
                                 for conf in sorted_results.values())
        if all_low_confidence:
            return {"unknown": 1.0}

        return sorted_results

    @log_decorator("utils.image_recognition.ImageRecognizer")
    def save_model(self, model_path: str) -> None:
        """保存模型"""
        if self.model:
            torch.save({
                'model_state_dict': self.model.state_dict(),
                'classes': self.classes
            }, model_path)

    @log_decorator("utils.image_recognition.ImageRecognizer")
    def load_model(self, model_path: str) -> None:
        """加载模型"""
        checkpoint = torch.load(model_path)
        self.classes = checkpoint['classes']
        self.create_model(len(self.classes))
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()
