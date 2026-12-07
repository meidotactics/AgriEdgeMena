import torch
import torch.nn as nn
from sklearn.metrics import f1_score
from pathlib import Path

def freeze_bn_stats(model):

    for module in model.modules():

        if isinstance(module, nn.BatchNorm2d):

            if all(not p.requires_grad
                   for p in module.parameters()):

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

    epoch_loss = running_loss / total

    epoch_accuracy = correct / total

    return epoch_loss, epoch_accuracy

def validate_one_epoch(model, val_loader, criterion, device):

    model.eval()

    running_loss = 0.0
    correct = 0
    total = 0

    all_predictions = []
    all_labels = []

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

    epoch_loss = running_loss / total
    epoch_accuracy = correct / total

    macro_f1 = f1_score(
        all_labels,
        all_predictions,
        labels=[0, 1, 2],
        average="macro",
        zero_division=0
    )

    return epoch_loss, epoch_accuracy, macro_f1


def fit(model, train_loader, val_loader,
        criterion, optimizer, device,
        save_path, epochs=10):

    model.to(device)

    history = []
    best_f1 = -1.0

    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(epochs):

        train_loss, train_acc = train_one_epoch(
            model, train_loader, criterion,
            optimizer, device
        )

        val_loss, val_acc, val_f1 = validate_one_epoch(
            model, val_loader, criterion, device
        )

        history.append({
            "epoch": epoch + 1,
            "train_loss": train_loss,
            "train_accuracy": train_acc,
            "val_loss": val_loss,
            "val_accuracy": val_acc,
            "val_macro_f1": val_f1
        })

        if val_f1 > best_f1:
            best_f1 = val_f1

            torch.save(model.state_dict(), save_path)

            print(f"Best model saved: F1 = {best_f1:.4f}")

        print(f"Epoch {epoch + 1}/{epochs}")
        print(f"Train Loss: {train_loss:.4f}")
        print(f"Train Accuracy: {train_acc:.2%}")
        print(f"Val Loss: {val_loss:.4f}")
        print(f"Val Accuracy: {val_acc:.2%}")
        print(f"Val Macro-F1: {val_f1:.4f}")
        print("-" * 40)

    return history