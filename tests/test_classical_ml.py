from vision.classical_ml import evaluate_classical_models
import torch
from torch.utils.data import DataLoader
import numpy as np

from vision.classical_ml import (
    build_classical_weights,
    fit_classical_models,
)
from vision.feature_extraction import (
    build_feature_extractor,
    extract_features,
)


def test_feature_extraction():
    model = build_feature_extractor(pretrained=False)

    dataset = [
        (torch.rand(3, 224, 224), 0, "PlantVillage"),
        (torch.rand(3, 224, 224), 1, "Pakistan"),
    ]

    loader = DataLoader(dataset, batch_size=2)

    X, y, sources = extract_features(
        model, loader, device="cpu"
    )

    assert X.shape == (2, 576)
    assert y.tolist() == [0, 1]
    assert sources.tolist() == ["PlantVillage", "Pakistan"]
    assert not any(p.requires_grad for p in model.parameters())
    assert not model.training

def test_classical_weights():
    y = np.array([0, 0, 1, 2, 0, 1, 2])

    sources = np.array([
        "PlantVillage",
        "PlantVillage",
        "PlantVillage",
        "PlantVillage",
        "Pakistan",
        "Pakistan",
        "Pakistan",
    ])

    weights = build_classical_weights(y, sources)

    assert np.isclose(weights.mean(), 1)

    assert np.isclose(
        weights[sources == "PlantVillage"].sum()
        / weights.sum(), 0.70
    )

    assert np.isclose(
        weights[sources == "Pakistan"].sum()
        / weights.sum(), 0.30
    )

    for label in range(3):
        assert np.isclose(
            weights[y == label].sum()
            / weights.sum(), 1 / 3
        )


def test_classical_training():
    rng = np.random.default_rng(42)

    X = rng.random((12, 576))
    y = np.tile([0, 1, 2], 4)

    sources = np.array(
        ["PlantVillage"] * 6 + ["Pakistan"] * 6
    )

    models = fit_classical_models(X, y, sources)

    assert len(models) == 2

    for model in models.values():
        predictions = model.predict(X)

        assert predictions.shape == (12,)
        assert set(predictions).issubset({0, 1, 2})


def test_classical_evaluation():
    rng = np.random.default_rng(42)

    X_train = rng.random((12, 576))
    y_train = np.tile([0, 1, 2], 4)
    train_sources = np.array(
        ["PlantVillage"] * 6 + ["Pakistan"] * 6
    )

    X_val = rng.random((6, 576))
    y_val = np.tile([0, 1, 2], 2)
    val_sources = np.array(
        ["PlantVillage"] * 3 + ["Pakistan"] * 3
    )

    models = fit_classical_models(
        X_train, y_train, train_sources
    )

    results = evaluate_classical_models(
        models, X_val, y_val, val_sources
    )

    assert len(results) == 2

    for metrics in results.values():
        assert metrics["val_loss"] >= 0
        assert 0 <= metrics["val_accuracy"] <= 1
        assert 0 <= metrics["val_macro_f1"] <= 1
        assert 0 <= metrics["val_field_aware_macro_f1"] <= 1

        scores = metrics["val_source_macro_f1"]

        assert set(scores) == {"PlantVillage", "Pakistan"}

        assert np.isclose(
            metrics["val_field_aware_macro_f1"],
            np.mean(list(scores.values()))
        )