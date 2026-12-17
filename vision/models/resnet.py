import torch.nn as nn
from torchvision.models import (
    resnet18,
    ResNet18_Weights
)


def build_resnet(num_classes=3, pretrained=True):

    weights = (
        ResNet18_Weights.DEFAULT
        if pretrained else None
    )

    model = resnet18(weights=weights)

    if pretrained:
        for param in model.parameters():
            param.requires_grad = False

    in_features = model.fc.in_features

    model.fc = nn.Linear(
        in_features, num_classes
    )

    return model