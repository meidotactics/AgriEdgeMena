import torch.nn as nn
from torchvision.models import (
    mobilenet_v3_small,
    MobileNet_V3_Small_Weights
)


def build_mobilenet(num_classes=3, pretrained=True):
    weights = (
        MobileNet_V3_Small_Weights.DEFAULT
        if pretrained else None
    )

    model = mobilenet_v3_small(weights=weights)

    for param in model.features.parameters():
        param.requires_grad = False

    in_features = model.classifier[-1].in_features

    model.classifier[-1] = nn.Linear(
        in_features, num_classes
    )

    return model