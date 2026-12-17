
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from vision.dataset import (
    AgriEdgeDataset,
    FIXED_NORMALIZATION,
    build_transforms,
    load_manifest_splits,
)
from vision.models.mobilenet import build_mobilenet


def build_feature_loaders(
    processed_dir, *, batch_size=32, num_workers=2
):
    """Build deterministic train and validation loaders."""

    train_df, val_df = load_manifest_splits(processed_dir)

    mean, std = FIXED_NORMALIZATION["imagenet"]
    _, transform = build_transforms(mean, std)

    kwargs = dict(
        batch_size=batch_size,
        num_workers=num_workers,
        shuffle=False,
        pin_memory=torch.cuda.is_available(),
    )

    train_dataset = AgriEdgeDataset(
        train_df, processed_dir, transform
    )
    val_dataset = AgriEdgeDataset(
        val_df, processed_dir, transform
    )

    return (
        DataLoader(train_dataset, **kwargs),
        DataLoader(val_dataset, **kwargs),
    )


def build_feature_extractor(pretrained=True):
    """Extract pooled MobileNetV3 features."""

    model = build_mobilenet(pretrained=pretrained)

    extractor = nn.Sequential(
        model.features,
        model.avgpool,
        nn.Flatten(1),
    )

    extractor.requires_grad_(False)

    return extractor.eval()


@torch.inference_mode()
def extract_features(model, loader, device):
    """Return features, labels and sources."""

    model = model.to(device).eval()

    features = []
    labels = []
    sources = []

    for images, targets, batch_sources in loader:
        embeddings = model(images.to(device))

        features.append(embeddings.cpu().numpy())
        labels.append(targets.cpu().numpy())
        sources.extend(batch_sources)

    return (
        np.concatenate(features),
        np.concatenate(labels),
        np.asarray(sources),
    )
