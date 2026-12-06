"""Modular PyTorch CNN architecture for AgriSmart AI crop disease detection."""
from typing import List, Optional

try:
    import torch
    import torch.nn as nn
    from torchvision import models, transforms
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch = None
    nn = None
    models = None
    transforms = None


DEFAULT_CLASS_NAMES: List[str] = [
    "Maize___Common_Rust",
    "Maize___Healthy",
    "Maize___Northern_Leaf_Blight",
    "Potato___Early_Blight",
    "Potato___Healthy",
    "Potato___Late_Blight",
    "Tomato___Early_Blight",
    "Tomato___Healthy",
    "Tomato___Late_Blight",
]


if TORCH_AVAILABLE:
    class CropDiseaseClassifier(nn.Module):
        """Lightweight MobileNetV2 transfer-learning classifier for PlantVillage leaf classes."""

        def __init__(self, num_classes: int = len(DEFAULT_CLASS_NAMES), pretrained: bool = False):
            super().__init__()
            weights = models.MobileNet_V2_Weights.DEFAULT if pretrained else None
            self.backbone = models.mobilenet_v2(weights=weights)
            in_features = self.backbone.classifier[1].in_features
            self.backbone.classifier = nn.Sequential(
                nn.Dropout(p=0.25),
                nn.Linear(in_features, num_classes),
            )

        def forward(self, x):
            return self.backbone(x)

    def get_inference_transform(image_size: int = 224):
        return transforms.Compose([
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])
else:
    class CropDiseaseClassifier:  # pragma: no cover
        def __init__(self, *args, **kwargs):
            raise RuntimeError("PyTorch is not installed in this Python environment.")

    def get_inference_transform(image_size: int = 224):  # pragma: no cover
        return None


def load_trained_pytorch_model(checkpoint_path: str, num_classes: Optional[int] = None):
    """Load a trained PyTorch checkpoint (.pth) containing state_dict and optional class_names."""
    if not TORCH_AVAILABLE:
        raise RuntimeError("PyTorch/torchvision not installed.")
    checkpoint = torch.load(checkpoint_path, map_location="cpu")
    class_names = checkpoint.get("class_names", DEFAULT_CLASS_NAMES)
    model = CropDiseaseClassifier(num_classes=num_classes or len(class_names), pretrained=False)
    state_dict = checkpoint.get("model_state_dict", checkpoint)
    model.load_state_dict(state_dict)
    model.eval()
    return model, class_names
