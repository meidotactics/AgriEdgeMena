# Agri-Edge MENA — Vision Training and Classical ML

**Author:** Abdallah Al Shammaa (Member 3)  
**Status:** Training and validation completed for six candidates.  
**Scope:** Four neural classifiers, two frozen-feature classical baselines, training configuration, reproducibility, and handoff.

## 1. Objective and scope

Screen tomato leaf images into Healthy, Late Blight, and Leaf Mold. Compare a randomly initialized CNN, three pretrained neural classifiers, and two classical classifiers using common data partitions and source-aware validation metrics.

The vision workstream implements the Final Action Plan through four neural candidates and two frozen-feature baselines, with shared data partitions, compatible preprocessing, common validation metrics and documented transfer-learning strategies. The implementation uses source-aware balancing, fixed and cosine learning-rate experiments, and traceable checkpoint selection.

### Results at a glance

- Six classifier candidates trained and evaluated on the common validation set.
- Ten neural training runs, each covering 20 epochs, and one classical ML experiment containing two classifiers.
- YOLO26n-cls leads validation field-aware macro-F1 at **96.08%**; Logistic Regression leads the classical baselines at **89.16%**.
- Identical YOLO cosine training histories across two runs demonstrate reproducibility of the recorded metrics.
- Shared preprocessing, training utilities, configuration records, local tests and model artifacts support team handoff.

## 2. Dataset and split integrity

The experiment configurations all record the same manifest SHA-256:

`7a6b2b6d14a7f6a5b399085b4cfe1066a7251e50ea545bb7dbf7a2c75bd60cc7`

| Split | Images | Use |
|---|---:|---|
| Train | 2,926 | Model fitting, training-only statistics |
| Validation | 749 | Checkpoint selection and model comparison |
| Test | 959 | Reserved for independent evaluation |
| Total | 4,634 | Final working dataset |

Split counts follow the manifest audit; the classical experiment configuration records the training and validation counts. The shared dataset loader verifies required fields, unique paths, expected splits and label/source names, separation of group IDs and recorded image hashes across splits, and train/validation file availability.

Class IDs: Healthy = 0, Late Blight = 1, Leaf Mold = 2. Sources: PlantVillage and Pakistan.

Validation composition, independently counted from the two saved classical prediction CSV files:

| Source | Healthy | Late Blight | Leaf Mold | Total |
|---|---:|---:|---:|---:|
| PlantVillage | 230 | 281 | 156 | 667 |
| Pakistan | 26 | 20 | 36 | 82 |
| Total | 256 | 301 | 192 | 749 |

Both prediction files contain the same 749 unique image paths, labels and sources in identical order, supporting consistent validation comparisons. Source-specific metrics are reported alongside overall metrics to reflect the different sample counts.

## 3. Shared preprocessing and training balance

All image inputs use RGB and a 224 × 224 resize with bicubic interpolation and antialiasing, as implemented in the shared dataset code. Neural training additionally uses stochastic augmentation; validation and frozen-feature extraction use deterministic preprocessing (resize, tensor conversion and normalization).

| Training-only augmentation | Setting |
|---|---|
| Horizontal / vertical flip | Each p = 0.5 |
| Random affine | ±10° rotation; translation up to 5% per axis; scale 0.85–1.05 |
| Color jitter | Brightness, contrast, saturation 0.2; hue 0.02 |
| Gaussian blur | p = 0.15; kernel 3; sigma 0.1–1.0 |
| Gaussian noise | p = 0.15; std 0.02; clamp to [0,1] |
| Random erasing | p = 0.10; area 0.02–0.08; aspect ratio 0.3–3.3; value 0 after normalization |

These transform settings are defined in the shared dataset implementation.

### Normalization

| Model | RGB mean | RGB standard deviation |
|---|---|---|
| Custom CNN | 0.4530938709, 0.4711334628, 0.4261670308 | 0.1848942422, 0.1735745466, 0.1981244815 |
| MobileNetV3 / ResNet18 / classical extractor | 0.485, 0.456, 0.406 | 0.229, 0.224, 0.225 |
| YOLO26n-cls | 0, 0, 0 | 1, 1, 1 |

Custom CNN statistics are computed from training images only. The recovered `custom_cnn/run_01/normalization.json` matches `run_02` exactly in mean and standard deviation. YOLO uses RGB tensors in [0,1], without ImageNet standardization. The legacy MobileNetV3 and ResNet18 configs identify ImageNet normalization by a boolean flag.

### Source and class balancing

For source s and class c, each training example in that cell receives a base weight:

`w_i = share(s) / (3 × N(s,c))`

where `share(PlantVillage) = 0.70`, `share(Pakistan) = 0.30` and `N(s,c)` is the training count in that source/class cell.

| Source | Healthy | Late Blight | Leaf Mold | Total target |
|---|---:|---:|---:|---:|
| PlantVillage | 23.33% | 23.33% | 23.33% | 70% |
| Pakistan | 10% | 10% | 10% | 30% |

Neural training uses `WeightedRandomSampler` with replacement, 2,926 draws per epoch and a seeded generator. The table represents expected sampling proportions, not exact counts in each epoch. Some original images can be repeated or omitted within an epoch.

Classical ML uses the same base weights, normalized to mean 1, as `sample_weight`. Each original image is represented once in the feature matrix. The scaler and Logistic Regression use these weights, as does Random Forest. No additional `class_weight` is applied. Random Forest's internal bootstrap still operates; the target weight proportions are not guaranteed inside every individual tree.

Validation uses the original sample distribution and unweighted metrics. The 70/30 training ratio is a fixed design choice that increases representation of Pakistan images while maintaining balanced class contributions.

## 4. Model architecture and freezing strategy

| Candidate | Initialization | Trainable component | Parameters (total / trainable) |
|---|---|---|---:|
| Custom CNN | Random | All layers | 389,667 / 389,667 |
| MobileNetV3-Small | Pretrained ImageNet | Full classifier, including replaced final linear layer | 1,520,931 / 593,923 |
| ResNet18 | Pretrained ImageNet | Replaced final fully connected layer | 11,178,051 / 1,539 |
| YOLO26n-cls | Pretrained classification weights | Classification head | Trainable: 334,083 (reported) |
| Logistic Regression | Frozen ImageNet MobileNetV3-Small | Weighted scaler and logistic classifier | See artifact sizes |
| Random Forest | Frozen ImageNet MobileNetV3-Small | Weighted tree ensemble | See artifact sizes |

Neural parameter counts refer to the model definitions and training outputs.

- **Custom CNN:** four Conv2d (3×3, padding 1, no bias) / BatchNorm / ReLU / MaxPool blocks, channels 3→32→64→128→256; adaptive average pooling, flatten, dropout 0.3 and a three-output linear layer.
- **MobileNetV3-Small:** freeze `model.features`; replace the final classifier linear layer with three outputs. Other classifier layers remain trainable.
- **ResNet18:** freeze pretrained layers, replace `fc` with Linear(512, 3).
- **YOLO26n-cls:** use the project classification adapter with pretrained weights, freeze the backbone and train the three-class head. Train through the common PyTorch loop rather than the standard Ultralytics trainer. Use logits for cross-entropy.
- **Classical baselines:** use only MobileNetV3 features, global average pooling and flattening; do not use the learned neural classification head.

The shared training loop places frozen BatchNorm2d modules in evaluation mode after `model.train()` to prevent changes to their running statistics. The classical extractor is fully frozen and evaluated in inference mode.

The adopted transfer-learning strategy is frozen-backbone head training. Custom CNN is trained end to end from random initialization; the pretrained feature extractors remain fixed.

## 5. Neural training configuration

| Setting | Value |
|---|---|
| Epochs | 20 completed per run |
| Batch size | 32 |
| Initial learning rate | 0.001 |
| Optimizer | Adam |
| Loss | CrossEntropyLoss on logits |
| Seed | 42 |
| DataLoader workers | 2 |
| Baseline schedule | Fixed learning rate |
| Cosine schedule | CosineAnnealingLR, T_max = 20, eta_min = 0 |
| Checkpoint criterion | Maximum validation field-aware macro-F1 |
| GPU | Tesla T4 (reported runtime) |
| PyTorch / torchvision | 2.14.1+cu130 / 0.29.1+cu130 |
| scikit-learn | 1.6.1 |
| Ultralytics (YOLO runs) | 8.4.235 |

All ten histories contain 20 sequential epochs. The six cosine histories record the learning rate used at each epoch and match the configured cosine formula within floating-point tolerance.

For epoch e = 1,…,20: `lr(e) = 0.001 × (1 + cos(π × (e − 1) / 20)) / 2`.

The scheduler steps after each epoch. Epoch 20 uses approximately 0.00000616; the rate reaches zero after that epoch's step.

`best.pt` stores the model state at the highest validation field-aware F1. `last.pt` stores the most recent training state, including optimizer and scheduler state where applicable, epoch, best score and history. `history.json` stores per-epoch training/validation metrics. Resume support restores the recorded training state; exact-history reproducibility is evaluated separately using uninterrupted runs.

## 6. Classical ML configuration

Extract a 576-dimensional vector per image using frozen torchvision MobileNetV3-Small (`IMAGENET1K_V1`), global average pooling and flattening. Use deterministic preprocessing for train and validation, no augmentation and no weighted resampling.

- Training matrix: 2,926 × 576; validation matrix: 749 × 576.
- Fit the weighted scaler and classifiers on training features only; predict on held-out validation features.
- Logistic Regression: weighted StandardScaler; L2 regularization, C = 1.0, solver = lbfgs, max_iter = 1000, tol = 0.0001, seed = 42.
- Random Forest: 150 trees, Gini criterion, max_features = sqrt, bootstrap enabled, unrestricted max_depth, min_samples_split = 2, min_samples_leaf = 1, n_jobs = -1, seed = 42.

Classical fitting does not use the neural training loop, an epoch-wise cosine schedule or Adam. Only final validation metrics are logged for each classifier. These are hybrid frozen deep-feature / classical classifier baselines, not raw-pixel classical models.

## 7. Evaluation protocol

Accuracy is the fraction of correct predictions. Macro-F1 is the arithmetic mean of F1 for the three fixed class IDs, with zero_division = 0. Compute the same macro-F1 independently for each source.

`Field-aware macro-F1 = (F1_PlantVillage + F1_Pakistan) / 2`

This gives the two validation sources equal importance, despite different sample counts. It is not the 70/30 training weighting and is not an independent field-test score. Neural checkpoints are selected by this metric, not by minimum validation loss or highest overall accuracy. The following tables use metrics at the selected checkpoint, not independent maxima from different epochs.

## 8. All neural experiment results

| Model / run | Schedule | Best epoch | Field-aware F1 | Macro-F1 | Accuracy | PlantVillage F1 | Pakistan F1 | Val loss | Last-epoch field F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Custom CNN / run_01 | Fixed | 20 | 86.92% | 94.28% | 94.39% | 96.32% | 77.53% | 0.1655 | 86.92% |
| Custom CNN / run_02 | Cosine | 16 | 90.38% | 95.90% | 95.99% | 97.36% | 83.40% | 0.1673 | 86.59% |
| MobileNetV3-Small / run_01 | Fixed | 13 | 92.61% | 97.39% | 97.46% | 98.57% | 86.64% | 0.0860 | 90.60% |
| MobileNetV3-Small / run_02 | Cosine | 8 | 92.92% | 97.77% | 97.86% | 99.05% | 86.79% | 0.0843 | 91.95% |
| ResNet18 / run_01 | Fixed | 14 | 87.68% | 94.04% | 94.26% | 95.70% | 79.66% | 0.1747 | 87.19% |
| ResNet18 / run_02 | Cosine | 14 | 87.48% | 94.32% | 94.53% | 96.19% | 78.77% | 0.1750 | 86.95% |
| YOLO26n-cls / run_01 | Fixed | 10 | 96.00% | 98.71% | 98.80% | 99.52% | 92.48% | 0.0409 | 94.20% |
| YOLO26n-cls / run_02 | Cosine | 7 | 96.08% | 99.01% | 99.07% | 99.83% | 92.33% | 0.0416 | 94.99% |
| YOLO26n-cls / run_03 | Cosine | 13 | 95.54% | 98.86% | 98.93% | 99.83% | 91.24% | 0.0423 | 94.90% |
| YOLO26n-cls / run_04 | Cosine | 7 | 96.08% | 99.01% | 99.07% | 99.83% | 92.33% | 0.0416 | 94.99% |

### Fixed versus cosine schedule

| Model | Fixed best field F1 | Cosine best field F1 (run_02) | Difference (percentage points) |
|---|---:|---:|---:|
| Custom CNN | 86.92% | 90.38% | +3.46 |
| MobileNetV3-Small | 92.61% | 92.92% | +0.31 |
| ResNet18 | 87.68% | 87.48% | -0.20 |
| YOLO26n-cls | 96.00% | 96.08% | +0.08 |

Custom CNN records the largest increase in selected-checkpoint field-aware F1 (+3.46 percentage points). The fixed-rate and cosine experiments provide complementary candidates for validation-based selection, with each model represented by its best recorded checkpoint.

The experiments share the manifest, seed, batch size and core configuration. The recorded differences compare single-seed runs across the documented code revisions; they are descriptive observations of the implemented pipelines rather than isolated estimates of the scheduler effect.

## 9. Classical ML results

| Classifier | Accuracy | Macro-F1 | PlantVillage F1 | Pakistan F1 | Field-aware F1 | Log loss |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 96.80% | 96.64% | 98.65% | 79.67% | 89.16% | 0.155444 |
| Random Forest | 96.13% | 96.05% | 98.31% | 77.75% | 88.03% | 0.277295 |

| Classifier | Healthy recall | Late Blight recall | Leaf Mold recall |
|---|---:|---:|---:|
| Logistic Regression | 98.44% | 96.68% | 94.79% |
| Random Forest | 96.88% | 98.67% | 91.15% |

Confusion matrices (rows = true class, columns = predicted class; order: Healthy, Late Blight, Leaf Mold):

| Classifier | True class | Healthy | Late Blight | Leaf Mold |
|---|---|---:|---:|---:|
| Logistic Regression | Healthy | 252 | 3 | 1 |
| Logistic Regression | Late Blight | 1 | 291 | 9 |
| Logistic Regression | Leaf Mold | 3 | 7 | 182 |
| Random Forest | Healthy | 248 | 8 | 0 |
| Random Forest | Late Blight | 2 | 297 | 2 |
| Random Forest | Leaf Mold | 2 | 15 | 175 |

The prediction CSVs independently reproduce the reported accuracy, macro-F1, recalls and log loss (within floating-point tolerance). Logistic Regression classifies 725/749 images correctly; Random Forest classifies 720/749 correctly.

### Artifact sizes and latency

| Classifier | Classifier bytes | Extractor bytes | Combined bytes | CPU median (ms) | CPU mean (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 27,449 | 3,828,923 | 3,856,372 | 8.75 | 9.16 |
| Random Forest | 1,903,507 | 3,828,923 | 5,732,430 | 52.93 | 53.31 |

Recorded execution times: 14.51 seconds for feature extraction and 8.96 seconds for combined classifier fitting.

CPU latency protocol: one preprocessed validation image, three warmups and 20 timed calls; includes extractor and `predict_proba`, excludes I/O and transforms. PyTorch CPU threads = 1; Random Forest uses n_jobs = -1. Combined sizes are sums of the serialized classifier and extractor files, not runtime RAM. The median RF latency is about 6.05 times LR latency in this protocol. These measurements describe the two classical pipelines under the recorded CPU benchmark protocol.

Logistic Regression combines strong overall validation performance with a compact serialized footprint and fast CPU inference. Random Forest achieves the highest Late Blight recall among the two classical classifiers. The source-wise scores characterize performance on both validation domains.

## 10. Comparison across six candidates

Best available validation run per architecture (for YOLO, run_02 and run_04 are identical in recorded history):

| Rank | Model | Run / selected epoch | Accuracy | Macro-F1 | PlantVillage F1 | Pakistan F1 | Field-aware F1 |
|---|---|---|---:|---:|---:|---:|---:|
| 1 | YOLO26n-cls | run_02 / run_04, epoch 7 | 99.07% | 99.01% | 99.83% | 92.33% | 96.08% |
| 2 | MobileNetV3-Small | run_02, epoch 8 | 97.86% | 97.77% | 99.05% | 86.79% | 92.92% |
| 3 | Custom CNN | run_02, epoch 16 | 95.99% | 95.90% | 97.36% | 83.40% | 90.38% |
| 4 | Logistic Regression | classical_ml/run_01 | 96.80% | 96.64% | 98.65% | 79.67% | 89.16% |
| 5 | Random Forest | classical_ml/run_01 | 96.13% | 96.05% | 98.31% | 77.75% | 88.03% |
| 6 | ResNet18 | run_01, epoch 14 | 94.26% | 94.04% | 95.70% | 79.66% | 87.68% |

YOLO leads the field-aware validation comparison, while Logistic Regression provides the strongest classical baseline. Both classical classifiers exceed the frozen ResNet18 candidate on this metric. The ranking compares complete training pipelines, including their respective feature representations, augmentation, balancing and classifier architectures. Checkpoint selection uses field-aware F1 consistently; source-specific scores are included for complementary analysis.

These validation results provide the evidence for candidate handoff and independent test evaluation.

## 11. Reproducibility and experiment traceability

| Run(s) | Git revision | Purpose |
|---|---|---|
| `classical_ml/run_01` | `6afe1effefe3521f9bd5af4e1ac06a26eb98160a` | Frozen-feature baselines |
| `custom_cnn/run_01` | `eccd25db5c2bc29a0508409b3368a07cc85f4025` | Fixed LR baseline |
| `custom_cnn/run_02` | `a6f2b0ed3d8afb0bdd17da255535611954cd49f3` | Cosine LR comparison |
| `mobilenet/run_01` | `eccd25db5c2bc29a0508409b3368a07cc85f4025` | Fixed LR baseline |
| `mobilenet/run_02` | `a6f2b0ed3d8afb0bdd17da255535611954cd49f3` | Cosine LR comparison |
| `resnet/run_01` | `eccd25db5c2bc29a0508409b3368a07cc85f4025` | Fixed LR baseline |
| `resnet/run_02` | `a6f2b0ed3d8afb0bdd17da255535611954cd49f3` | Cosine LR comparison |
| `yolo/run_01` | `71fd78451e6283754a72fe9a949e4117437222ef` | Fixed LR baseline |
| `yolo/run_02` | `8b0ece367acfc928ca5e9f73dd5199df67bc1441` | Cosine LR comparison |
| `yolo/run_03` | `09ab4d625da31dd4b8af119af9f2cafaaec3ea5b` | Interrupted/resumed cosine run (reported) |
| `yolo/run_04` | `09ab4d625da31dd4b8af119af9f2cafaaec3ea5b` | Uninterrupted repeat (reported) |

Experiment verification:

- All 11 configs contain the identical manifest hash, class mapping and source weights.
- All 10 neural histories contain 20 epochs; all six cosine schedules match the recorded settings.
- All 10 recorded baseline config/history SHA-256 references (five comparisons, two hashes each) match the corresponding archived files.
- `yolo/run_02/history.json` and `yolo/run_04/history.json` are byte-for-byte identical; their SHA-256 is `6ac2badc21190cae4251db206d4eb188538b589c1f2f774a45dbc350af5cbdfd`. The result demonstrates exact reproducibility of the recorded training and validation metrics for these two runs.
- YOLO run_03 records a completed 20-epoch resume experiment, with the first two epochs matching run_02. The full history is retained as a separate experiment for traceability.
- Both classical prediction CSVs use identical validation records. Their classification metrics were recomputed from the saved predictions; no training was rerun for this audit.

The project uses configuration guards to prevent accidental reuse of nonempty run directories and records allowed differences between baseline and comparison runs. The comparison metadata links each run to its baseline configuration and history.

## 12. Storage and runtime optimization

The dataset was cached on Colab local storage to reduce repeated small-file access to Google Drive. The cache workflow prepares train/validation images while retaining the manifest; persistent experiment outputs remain on Drive. The classical config confirms local caching was enabled.

During development, the observed YOLO epoch duration changed from approximately 60 seconds to 20 seconds after local caching (about 3× faster, excluding initial cache preparation). This is an observed runtime improvement rather than a controlled timing benchmark. Runs 02 and 04 retain identical recorded metrics across the accompanying workflow changes.

## 13. Re-running and handoff

Use branch `feature/vision-models` and the recorded revision for the particular experiment. Set up the recorded environment, mount the approved Drive dataset, and confirm the manifest hash before running. For a new experiment use an unused run ID. Resume only from the same run's compatible `last.pt` state.

| Notebook | Purpose |
|---|---|
| `06_model_training.ipynb` | Custom CNN, MobileNetV3, ResNet18 |
| `07_yolo_training.ipynb` | YOLO classification |
| `09_classical_ml.ipynb` | Frozen-feature baselines |

The neural workflow uses the corresponding model builder and shared dataset/training functions. Classical workflow uses `vision/feature_extraction.py`, `vision/classical_ml.py`, shared sample weights from `vision/dataset.py` and the common F1 function in `vision/train.py`. All local tests passed following integration of the classical baselines and shared evaluation metrics. Run the test suite with `python -m pytest tests/ -v` to validate the local implementation.

Results root: `MyDrive/AgriEdge_MENA/experiments/`

For neural runs, provide `config.json`, `history.json`, `best.pt`, `last.pt`, and normalization metadata where applicable. For classical runs, provide `config.json`, `feature_extractor.pt`, classifier `.joblib` files, prediction CSVs, `validation_results.json`, `validation_summary.csv`, and `report.json`. Only load trusted model and joblib artifacts.

Keep data and large weight files in the approved shared artifact store, rather than committing them to Git. Record the selected checkpoint, preprocessing, class mapping and manifest hash when transferring to the inference/evaluation team.

## 14. Evaluation scope and team handoff

The training workstream delivers six candidates, their configurations, validation metrics, and reproducible inference artifacts. The validation comparison uses a fixed class mapping and common data partitions.

The independent evaluation workstream covers final lab, Pakistan holdout and external-field testing, rejection-threshold selection, coverage, accepted accuracy, unsupported-image handling and visual explanations. The project targets macro-F1 above 0.90 on the PlantVillage lab test and above 0.70 on independent supported field images; these are evaluation targets for the reserved test datasets.

The classical artifact and CPU measurements in Section 9 use the recorded single-image benchmark protocol. For the final cross-model efficiency comparison, use a common hardware and timing protocol for all candidates. All performance scores in this document are validation results.

## 15. Evidence index

Primary numerical evidence: `experiments_logs.zip` (27 files), organized by model and run. The report's neural tables use maximum `val_field_aware_macro_f1` from each `history.json`; classical tables use `classical_ml/run_01/validation_results.json`, prediction CSVs and `report.json`. Configurations and baseline hash checks use the corresponding `config.json` files. The recovered custom CNN normalization file supplies the legacy training statistics.

Project scope: `Final Action Plan.docx`, pages 3, 5–7. Implementation reference: the shared vision code, training notebooks and recorded run configurations.

All scores are rounded for presentation; differences are calculated before rounding. Original JSON/CSV files remain the authoritative numerical evidence.
