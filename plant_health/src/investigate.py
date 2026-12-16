from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
out = root / "results"
df = pd.read_csv(next((root/"datasets_for_the_text_input").rglob("*.csv")))
X = df.iloc[:,1:7].copy()
assert list(X)== "Temperature_C Humidity_% Soil_Moisture_% Soil_pH Nutrient_Level Light_Intensity_lux".split()
X.loc[~X["Soil_Moisture_%"].between(0,100),"Soil_Moisture_%"]=np.nan
y = 1-df.Health_Status.to_numpy()

if __name__=="__main__":
    from scipy.stats import spearmanr
    from sklearn.metrics.pairwise import rbf_kernel
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits
    z = StandardScaler().fit_transform(X.fillna(X.mean()))
    rng = np.random.default_rng(42)
    report = [f"Score >=70 matches status in {sum((df.Health_Score>=70)==df.Health_Status)}/1000 rows."]
    for name,v in [('unhealthy',y),('score',df.Health_Score.to_numpy())]:
        v = (v-v.mean())/v.std()
        rho = [spearmanr(col,v).statistic for col in z.T]
        report.append(f"{name} Spearman correlations: "+str(dict(zip(X.columns,np.round(rho,4).tolist()))))
        # Centered response makes kernel centering implicit in v.T @ K @ v.
        V = np.column_stack([v]+[rng.permutation(v) for _ in range(1999)])
        with threadpool_limits(2):
            for gamma in [1/12,1/3]:
                K = rbf_kernel(z,gamma=gamma)
                stat = (V*(K@V)).sum(axis=0)
                p = (stat>=stat[0]).mean()
                report.append(f"{name} RBF dependence gamma={gamma:.4f}, permutation p={p:.4f}, Bonferroni p={min(1,4*p):.4f}")
    print(*report,sep="\n")
    (out/"dependence.txt").write_text("\n".join(report))
