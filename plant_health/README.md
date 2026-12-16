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
