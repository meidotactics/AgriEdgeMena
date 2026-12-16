"""Pass six measurements in the feature order shown by --help."""
import argparse
from pathlib import Path
import joblib
import pandas as pd
import numpy as np

bundle = joblib.load(Path(__file__).resolve().parents[1]/"models/plant_health_model.joblib")
parser = argparse.ArgumentParser(description="Experimental only. Input order: " + ", ".join(bundle["features"]))
parser.add_argument("values", type=float, nargs=6)
args = parser.parse_args()
if not np.isfinite(args.values).all() or not 0 <= args.values[2] <= 100:
    parser.error("Use finite measurements and soil moisture between 0 and 100.")
row = pd.DataFrame([args.values],columns=bundle["features"])
score = bundle["model"].predict_proba(row)[0,1]
print("Experimental only. Unhealthy score:",round(score,4))
print("0 - Unhealthy" if score >= bundle["threshold"] else "1 - Healthy")
