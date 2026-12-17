
import pandas as pd
from sklearn.metrics import accuracy_score, log_loss
from vision.train import source_aware_validation_metrics    
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

from vision.dataset import (
    CLASS_NAMES,
    calculate_sample_weights,
)


def build_classical_models(seed=42):
    """Build classical ML classifiers."""

    return {
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(
                max_iter=1000,
                random_state=seed,
            )),
        ]),
        "random_forest": RandomForestClassifier(
            n_estimators=150,
            random_state=seed,
            n_jobs=-1,
        ),
    }


def build_classical_weights(y, sources):
    """Balance sources and classes using shared weights."""

    train_df = pd.DataFrame({
        "label": [CLASS_NAMES[i] for i in y],
        "source": sources,
    })

    weights = calculate_sample_weights(train_df).numpy()

    return weights / weights.mean()


def fit_classical_models(X, y, sources, seed=42):
    """Train classical classifiers on frozen features."""

    models = build_classical_models(seed)
    weights = build_classical_weights(y, sources)

    for name, model in models.items():
        print(f"Training {name}...")

        if isinstance(model, Pipeline):
            model.fit(
                X, y,
                scaler__sample_weight=weights,
                classifier__sample_weight=weights,
            )
        else:
            model.fit(X, y, sample_weight=weights)

    return models
def evaluate_classical_models(models, X_val, y_val, sources):
    """Evaluate classical models on the validation set."""

    results = {}

    for name, model in models.items():
        predictions = model.predict(X_val)
        probabilities = model.predict_proba(X_val)

        metrics = source_aware_validation_metrics(
            y_val, predictions, sources
        )

        results[name] = {
            "val_loss": float(log_loss(
                y_val, probabilities, labels=model.classes_
            )),
            "val_accuracy": float(accuracy_score(
                y_val, predictions
            )),
            "val_macro_f1": metrics["macro_f1"],
            "val_source_macro_f1": metrics["source_macro_f1"],
            "val_field_aware_macro_f1": metrics["field_aware_macro_f1"],
        }

    return results