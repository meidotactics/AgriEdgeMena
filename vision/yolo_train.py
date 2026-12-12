"""YOLO26 classification adapter for the existing AgriEdge PyTorch pipeline."""
import torch
from torch import nn
from ultralytics import YOLO
from ultralytics.nn.modules import Classify

from vision.dataset import CLASS_NAMES, build_dataloaders, build_transforms


class YOLOClassifier(nn.Module):
    """Return raw logits in both train and eval mode (for CrossEntropyLoss)."""
    def __init__(self, pretrained=True, freeze_backbone=False):
        super().__init__()
        self.network = YOLO('yolo26n-cls.pt' if pretrained else 'yolo26n-cls.yaml').model.float()
        head = self.network.model[-1]
        if not isinstance(head, Classify) or not isinstance(head.linear, nn.Linear):
            raise TypeError('Unexpected YOLO classification head; check Ultralytics version.')
        head.linear = nn.Linear(head.linear.in_features, len(CLASS_NAMES))
        head.export = False
        self.network.names = dict(enumerate(CLASS_NAMES))
        self.network.yaml['nc'] = len(CLASS_NAMES)
        # Ultralytics checkpoints may have requires_grad=False on loaded weights.
        self.network.requires_grad_(True)
        if freeze_backbone:
            self.network.requires_grad_(False)
            head.requires_grad_(True)

    def forward(self, images):
        output = self.network(images)
        if isinstance(output, tuple):
            # Ultralytics eval returns (softmax probabilities, raw logits).
            output = output[1]
        elif not self.training:
            raise RuntimeError('Expected (probabilities, logits) in YOLO eval mode.')
        if not isinstance(output, torch.Tensor) or output.ndim != 2 or output.shape[1] != len(CLASS_NAMES):
            raise RuntimeError('Unexpected YOLO classifier output.')
        return output


def build_yolo_dataloaders(processed_dir, batch_size=32, num_workers=2, seed=42):
    """Reuse the audited splits and sampler; use YOLO's [0, 1] input scale."""
    train_loader, val_loader = build_dataloaders(
        processed_dir=processed_dir,
        use_imagenet_normalization=True,
        batch_size=batch_size, num_workers=num_workers, seed=seed,
    )
    # No workers have started yet. Preserve augmentation, change only normalization.
    train_transform, val_transform = build_transforms((0., 0., 0.), (1., 1., 1.))
    train_loader.dataset.transform = train_transform
    val_loader.dataset.transform = val_transform
    return train_loader, val_loader
