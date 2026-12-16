# Plant health classification

Experimental classifier for six environmental measurements. The data are simulated.
The SVM achieved ROC-AUC 0.517 and average precision 0.217 in nested cross-validation.
At the provisional threshold it identified 48 of 174 unhealthy records.

From this directory on Windows, use Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python src/investigate.py
.\.venv\Scripts\python src/train.py
.\.venv\Scripts\python src/advanced.py
.\Test_Plant.cmd
```

The desktop tool accepts six numeric readings and displays saved out-of-fold predictions for recorded plants.
The saved models and results are intended for experimentation.

## FastAPI

From the repository root install the root requirements and run
`python -m uvicorn backend.main:app`. Open /docs and try
`POST /assessments/plant-health` with this JSON body:

```json
{"answers":{"temperature_c":22.9,"humidity_percent":57.91,"soil_moisture_percent":52.23,"soil_ph":6.58,"nutrient_level":58.43,"light_intensity_lux":23270.55}}
```

This example returns Healthy (1). A decision score at or above the threshold
returns Unhealthy (0). The score is an SVM margin. The simulated dataset
has no deficiency cause labels, so nutrient_deficiency_cause is always null.
The nutrient reading uses the training dataset scale, whose unit is unspecified.
Missing or invalid readings return HTTP 422.
