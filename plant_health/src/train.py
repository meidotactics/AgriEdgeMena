from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn import metrics as m
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

root = Path(__file__).resolve().parents[1]
out = root / "results"
features = "Temperature_C Humidity_% Soil_Moisture_% Soil_pH Nutrient_Level Light_Intensity_lux".split()
df = pd.read_csv(root / "datasets_for_the_text_input/Raw_Dataset/archive/plant_moniter_health_data.csv")
assert df.Plant_ID.is_unique and not df.isna().any().any()
assert set(df.Health_Status) == {0,1}
X = df[features].copy()
assert np.isfinite(X).all().all() and not X.duplicated().any()
bad = ~X["Soil_Moisture_%"].between(0,100)
print("Invalid moisture", df.Plant_ID[bad].tolist())
X.loc[bad,"Soil_Moisture_%"] = np.nan
y = 1 - df.Health_Status  # internal positive event is unhealthy
train, test = train_test_split(df.index, test_size=.2, stratify=y, random_state=42)
pd.DataFrame(dict(id=df.Plant_ID, split=np.where(df.index.isin(test),"test","train"))).to_csv(out/"split.csv", index=False)
a,b = X.loc[train],y.loc[train].to_numpy()
cv = StratifiedKFold(5,shuffle=True,random_state=42)
rows, curves = [], []
best = -1
for weight in [None,"balanced"]:
    opts = dict(class_weight=weight,random_state=42)
    for name, clf in [
        ("logistic", LogisticRegression(**opts)),
        ("tree", DecisionTreeClassifier(max_depth=4,min_samples_leaf=10,**opts)),
        ("forest", RandomForestClassifier(n_estimators=300,min_samples_leaf=4,n_jobs=-1,**opts))]:
        label = name + "_" + str(weight)
        pipe = make_pipeline(SimpleImputer(strategy="mean"), StandardScaler() if name=="logistic" else "passthrough", clf)
        p = np.zeros(len(b))
        scores = []
        for i,j in cv.split(a,b):
            pipe.fit(a.iloc[i],b[i])
            p[j] = pipe.predict_proba(a.iloc[j])[:,1]
            scores.append(m.average_precision_score(b[j],p[j]))
        precision, recall, thresholds = m.precision_recall_curve(b,p)
        f2 = 5*precision*recall/(4*precision+recall+1e-15)
        k = f2[:-1].argmax()
        for t in [.1,.25,.5,thresholds[k]]:
            pred = p>=t
            curves.append([label,t,pred.mean(),m.precision_score(b,pred,zero_division=0),m.recall_score(b,pred)])
        rows.append([label,np.mean(scores),np.std(scores),m.roc_auc_score(b,p),thresholds[k],precision[k], recall[k],f2[k]])
        if np.mean(scores)>best:
            best, model, threshold, winner = np.mean(scores), pipe, thresholds[k], label
table = pd.DataFrame(rows,columns="model mean_AP std_AP pooled_AUC threshold precision recall F2".split())
print(table.round(4).to_string(index=False))
table.to_csv(out/"model_comparison.csv",index=False)
pd.DataFrame(curves,columns="model threshold alert_rate precision recall".split()).to_csv(out/"thresholds.csv",index=False)
model.fit(a,b)
joblib.dump(dict(model=model,features=features,threshold=float(threshold),positive_event="unhealthy",name=winner),root/"models/plant_health_model.joblib")
truth = y.loc[test].to_numpy()
prob = model.predict_proba(X.loc[test])[:,1]
pred = prob>=threshold
tn,fp,fn,tp = m.confusion_matrix(truth,pred).ravel()
from scipy.stats import binomtest
ci = binomtest(int(tp),int(tp+fn)).proportion_ci()
report = f"""Selected by mean validation average precision: {winner}
Provisional validation F2 threshold: {threshold:.6f}
Test: TN={tn}, FP={fp}, FN={fn}, TP={tp}
Unhealthy recall 95% exact interval: {ci.low:.3f} to {ci.high:.3f}
ROC AUC {m.roc_auc_score(truth,prob):.4f}, average precision {m.average_precision_score(truth,prob):.4f}
Constant score AP {truth.mean():.4f}, AUC 0.5
Always healthy accuracy {1-truth.mean():.4f}, recall 0
Always unhealthy precision {truth.mean():.4f}, recall 1
""" + m.classification_report(truth,pred,target_names=["healthy","unhealthy"],digits=4,zero_division=0)
print(report)
(out/"evaluation.txt").write_text(report)
m.ConfusionMatrixDisplay.from_predictions(truth,pred,display_labels=["Healthy","Unhealthy"],cmap="Blues")
plt.title(winner+" | held-out plants")
plt.savefig(out/"confusion_matrix.png",bbox_inches="tight")
est = model[-1]
values = abs(est.coef_[0]) if hasattr(est,"coef_") else est.feature_importances_
plt.figure()
pd.Series(values,index=features).sort_values().plot.barh()
plt.title(winner+" | training data")
plt.xlabel("Absolute standardized coefficient" if hasattr(est,"coef_") else "Impurity importance")
plt.savefig(out/"feature_importance.png",bbox_inches="tight")
