from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from torchvision import transforms as T

CLASS_NAMES = ["Healthy", "Late Blight", "Leaf Mold"]
CLASS_TO_IDX = {label: i for i, label in enumerate(CLASS_NAMES)}
SOURCE_SHARES = {"PlantVillage": 0.70, "Pakistan": 0.30}
NORMALIZATION_BY_MODEL = {"custom_cnn": "dataset", "mobilenet": "imagenet", "resnet": "imagenet", "yolo": "none"}
FIXED_NORMALIZATION = {
    "imagenet": ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
    "none": ((0., 0., 0.), (1., 1., 1.)),
}


class AgriEdgeDataset(Dataset):
    def __init__(self, dataframe, root_dir, transform=None):
        self.df = dataframe.reset_index(drop=True)
        self.root_dir = Path(root_dir)
        self.transform = transform

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):
        row = self.df.iloc[index]
        with Image.open(self.root_dir / row["filepath"]) as img:
            image = img.convert("RGB")
        if self.transform is not None:
            image = self.transform(image)
        return image, CLASS_TO_IDX[row["label"]], row["source"]


class AddGaussianNoise:
    def __init__(self, std=0.02):
        self.std = std

    def __call__(self, tensor):
        return (tensor + torch.randn_like(tensor) * self.std).clamp(0, 1)


def calculate_train_statistics(train_df, root_dir):
    channel_sum = np.zeros(3, dtype=np.float64)
    channel_squared_sum = np.zeros(3, dtype=np.float64)
    total_pixels = 0
    for filepath in train_df["filepath"]:
        with Image.open(Path(root_dir) / filepath) as img:
            array = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
        channel_sum += array.sum(axis=(0, 1), dtype=np.float64)
        channel_squared_sum += (array ** 2).sum(axis=(0, 1), dtype=np.float64)
        total_pixels += array.shape[0] * array.shape[1]
    mean = channel_sum / total_pixels
    std = np.sqrt(np.maximum(channel_squared_sum / total_pixels - mean ** 2, 1e-12))
    return tuple(mean.tolist()), tuple(std.tolist())


def build_transforms(mean, std):
    train_transform = T.Compose([
        T.Resize((224, 224), interpolation=T.InterpolationMode.BICUBIC, antialias=True),
        T.RandomHorizontalFlip(p=0.5),
        T.RandomVerticalFlip(p=0.5),
        T.RandomAffine(degrees=10, translate=(0.05, 0.05), scale=(0.85, 1.05),
                       interpolation=T.InterpolationMode.BILINEAR, fill=(114, 114, 114)),
        T.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.02),
        T.RandomApply([T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.0))], p=0.15),
        T.ToTensor(),
        T.RandomApply([AddGaussianNoise(std=0.02)], p=0.15),
        T.Normalize(mean=mean, std=std),
        T.RandomErasing(p=0.10, scale=(0.02, 0.08), ratio=(0.3, 3.3), value=0.0),
    ])
    eval_transform = T.Compose([
        T.Resize((224, 224), interpolation=T.InterpolationMode.BICUBIC, antialias=True),
        T.ToTensor(),
        T.Normalize(mean=mean, std=std),
    ])
    return train_transform, eval_transform


def load_manifest_splits(processed_dir):
    """Validate the manifest and return the original train/validation rows."""
    root = Path(processed_dir)
    manifest = pd.read_csv(root / "manifest_preprocessed.csv")
    required = {"filepath", "label", "source", "final_split", "split_group_id", "processed_sha256"}
    if missing := required - set(manifest.columns):
        raise ValueError(f"Missing manifest columns: {missing}")
    if manifest[list(required)].isna().any().any():
        raise ValueError("Missing required manifest values")
    if manifest["filepath"].duplicated().any():
        raise ValueError("Duplicate manifest paths")
    if set(manifest["final_split"]) != {"train", "val", "test"}:
        raise ValueError("Expected train, val and test splits")
    for column in ("split_group_id", "processed_sha256"):
        if manifest.groupby(column)["final_split"].nunique().gt(1).any():
            raise ValueError(f"Cross-split leakage: {column}")
    if set(manifest["label"]) != set(CLASS_NAMES) or set(manifest["source"]) != set(SOURCE_SHARES):
        raise ValueError("Unexpected class or source names")

    train_df = manifest[manifest["final_split"] == "train"].reset_index(drop=True)
    val_df = manifest[manifest["final_split"] == "val"].reset_index(drop=True)
    expected_cells = {(source, label) for source in SOURCE_SHARES for label in CLASS_NAMES}
    for split, df in (("train", train_df), ("val", val_df)):
        cells = set(zip(df["source"], df["label"]))
        if cells != expected_cells:
            raise ValueError(f"Missing source/class cells in {split}: {expected_cells - cells}")
        missing_files = [p for p in df["filepath"] if not (root / p).is_file()]
        if missing_files:
            raise FileNotFoundError(f"Missing {split} images: {missing_files[:5]}")

    return train_df, val_df


def resolve_normalization(mode, train_df, root):
    if mode == "dataset":
        mean, std = calculate_train_statistics(train_df, root)
    elif mode in FIXED_NORMALIZATION:
        mean, std = FIXED_NORMALIZATION[mode]
    else:
        raise ValueError(f"Unknown normalization: {mode}")
    return {"mode": mode, "mean": list(mean), "std": list(std)}

def calculate_sample_weights(train_df):
    cell_counts = train_df.groupby(["source", "label"]).size()

    return torch.as_tensor([
        SOURCE_SHARES[row.source] / len(CLASS_NAMES)
        / cell_counts.loc[(row.source, row.label)]
        for row in train_df.itertuples(index=False)
    ], dtype=torch.double)


def build_dataloaders(processed_dir, *, normalization=None,
                      use_imagenet_normalization=None, batch_size=32,
                      num_workers=2, seed=42):
    """Build shared loaders. Legacy boolean supported for older notebooks."""
    if normalization is None:
        if use_imagenet_normalization is None:
            raise ValueError("Specify normalization explicitly")
        normalization = "imagenet" if use_imagenet_normalization else "dataset"
    elif use_imagenet_normalization is not None:
        raise ValueError("Specify only one normalization option")
    root = Path(processed_dir)
    train_df, val_df = load_manifest_splits(root)
    stats = resolve_normalization(normalization, train_df, root)
    train_transform, eval_transform = build_transforms(stats["mean"], stats["std"])
    train_dataset = AgriEdgeDataset(train_df, root, train_transform)
    val_dataset = AgriEdgeDataset(val_df, root, eval_transform)
    train_dataset.normalization = stats
    val_dataset.normalization = stats

    sample_weights = calculate_sample_weights(train_df)
    sampler = WeightedRandomSampler(sample_weights, num_samples=len(train_dataset),
                                    replacement=True, generator=torch.Generator().manual_seed(seed))
    loader_kwargs = dict(batch_size=batch_size, num_workers=num_workers,
                         pin_memory=torch.cuda.is_available(), persistent_workers=num_workers > 0)
    train_loader = DataLoader(train_dataset, sampler=sampler, **loader_kwargs)
    val_loader = DataLoader(val_dataset, shuffle=False, **loader_kwargs)
    return train_loader, val_loader
