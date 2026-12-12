import json
from pathlib import Path

import torch
import torch.nn as nn
from sklearn.metrics import f1_score


def freeze_bn_stats(model):
    for module in model.modules():
        if isinstance(module, nn.BatchNorm2d):
            if all(not p.requires_grad for p in module.parameters()):
                module.eval()


def train_one_epoch(model, train_loader, criterion, optimizer, device):
    model.train()
    freeze_bn_stats(model)
    running_loss = 0.0
    correct = 0
    total = 0

    for images, labels, sources in train_loader:
        images = images.to(device)
        labels = labels.to(device)
        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()
        running_loss += loss.item() * images.size(0)
        predictions = outputs.argmax(dim=1)
        correct += (predictions == labels).sum().item()
        total += labels.size(0)

    return running_loss / total, correct / total


def source_aware_validation_metrics(y_true, y_pred, sources):
    # Same class IDs and equal domain weights as Merna's notebook.
    class_ids = [0, 1, 2]
    expected_sources = ("PlantVillage", "Pakistan")
    if not (len(y_true) == len(y_pred) == len(sources)):
        raise ValueError("Labels, predictions and sources must have equal lengths")
    if set(sources) != set(expected_sources):
        raise ValueError(f"Expected both sources {expected_sources}, got {set(sources)}")

    source_macro_f1 = {}
    for source in expected_sources:
        indices = [i for i, s in enumerate(sources) if s == source]
        source_macro_f1[source] = float(f1_score(
            [y_true[i] for i in indices],
            [y_pred[i] for i in indices],
            labels=class_ids, average="macro", zero_division=0
        ))

    return {
        "macro_f1": float(f1_score(y_true, y_pred, labels=class_ids,
                                   average="macro", zero_division=0)),
        "source_macro_f1": source_macro_f1,
        "field_aware_macro_f1": sum(source_macro_f1.values()) / 2
    }


def validate_one_epoch(model, val_loader, criterion, device):
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0
    all_predictions = []
    all_labels = []
    all_sources = []

    with torch.no_grad():
        for images, labels, sources in val_loader:
            images = images.to(device)
            labels = labels.to(device)
            outputs = model(images)
            loss = criterion(outputs, labels)
            running_loss += loss.item() * images.size(0)
            predictions = outputs.argmax(dim=1)
            correct += (predictions == labels).sum().item()
            total += labels.size(0)
            all_predictions.extend(predictions.cpu().tolist())
            all_labels.extend(labels.cpu().tolist())
            all_sources.extend(sources)

    metrics = source_aware_validation_metrics(
        all_labels, all_predictions, all_sources
    )
    return running_loss / total, correct / total, metrics


def fit(model, train_loader, val_loader, criterion, optimizer, device,
        save_path, epochs=10, resume=False, scheduler=None):
    model.to(device)
    history = []
    best_f1 = -1.0
    start_epoch = 0
    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    history_path = save_path.parent / "history.json"
    last_path = save_path.parent / "last.pt"
    selection_metric = "field_aware_macro_f1"
    scheduler_type = type(scheduler).__name__ if scheduler is not None else None

    if scheduler is not None and scheduler.optimizer is not optimizer:
        raise ValueError("Scheduler must use the same optimizer as fit().")
    if isinstance(scheduler, torch.optim.lr_scheduler.CosineAnnealingLR):
        if epochs > scheduler.T_max:
            raise ValueError("epochs must not exceed CosineAnnealingLR T_max.")

    if resume:
        checkpoint = torch.load(last_path, map_location=device, weights_only=True)
        if checkpoint.get("selection_metric") != selection_metric:
            raise ValueError("Checkpoint uses a different selection metric. Start a new run.")
        scheduler_state = checkpoint.get("scheduler_state_dict")
        if (scheduler is None) != (scheduler_state is None):
            raise ValueError("Scheduler configuration mismatch. Start a new run.")
        if checkpoint.get("scheduler_type") != scheduler_type:
            raise ValueError("Scheduler type mismatch. Start a new run.")
        if isinstance(scheduler, torch.optim.lr_scheduler.CosineAnnealingLR):
            if (scheduler_state["T_max"] != scheduler.T_max or
                    scheduler_state["eta_min"] != scheduler.eta_min or
                    scheduler_state["base_lrs"] != scheduler.base_lrs):
                raise ValueError("Cosine scheduler settings mismatch. Start a new run.")
        model.load_state_dict(checkpoint["model_state_dict"])
        if scheduler is not None:
            scheduler.load_state_dict(scheduler_state)
        optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
        start_epoch = checkpoint["epoch"]
        best_f1 = checkpoint["best_f1"]
        history = checkpoint["history"]
        print(f"Resuming from Epoch {start_epoch + 1}")

    for epoch in range(start_epoch, epochs):
        # Record the LR actually used during this epoch, before stepping.
        learning_rate = float(optimizer.param_groups[0]["lr"])
        train_loss, train_acc = train_one_epoch(
            model, train_loader, criterion, optimizer, device
        )
        val_loss, val_acc, metrics = validate_one_epoch(
            model, val_loader, criterion, device
        )
        val_f1 = metrics[selection_metric]
        history.append({
            "epoch": epoch + 1,
            "learning_rate": learning_rate,
            "train_loss": train_loss,
            "train_accuracy": train_acc,
            "val_loss": val_loss,
            "val_accuracy": val_acc,
            "val_macro_f1": metrics["macro_f1"],
            "val_field_aware_macro_f1": val_f1,
            "val_source_macro_f1": metrics["source_macro_f1"]
        })

        if val_f1 > best_f1:
            best_f1 = val_f1
            torch.save(model.state_dict(), save_path)
            print(f"Best model saved: Field-Aware F1 = {best_f1:.4f}")

        # Update once per epoch, before saving the next epoch's LR/state.
        if scheduler is not None:
            scheduler.step()

        torch.save({
            "epoch": epoch + 1,
            "model_state_dict": model.state_dict(),
            "optimizer_state_dict": optimizer.state_dict(),
            "scheduler_type": scheduler_type,
            "scheduler_state_dict": (
                scheduler.state_dict() if scheduler is not None else None
            ),
            "best_f1": best_f1,
            "selection_metric": selection_metric,
            "history": history
        }, last_path)

        with open(history_path, "w", encoding="utf-8") as file:
            json.dump(history, file, indent=4)

        print(f"Epoch {epoch + 1}/{epochs}")
        print(f"Learning Rate: {learning_rate:.8f}")
        print(f"Train Loss: {train_loss:.4f}")
        print(f"Train Accuracy: {train_acc:.2%}")
        print(f"Val Loss: {val_loss:.4f}")
        print(f"Val Accuracy: {val_acc:.2%}")
        print(f"Val Macro-F1: {metrics['macro_f1']:.4f}")
        for source, score in metrics['source_macro_f1'].items():
            print(f"{source} Macro-F1: {score:.4f}")
        print(f"Field-Aware Macro-F1: {val_f1:.4f}")
        print(f"Training history saved: {history_path}")
        print(f"Last checkpoint saved: {last_path}")
        print("-" * 40)

    return history
