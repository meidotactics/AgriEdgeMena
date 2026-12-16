from investigate import X,y,df,root,out,np,pd
import joblib,sys
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import average_precision_score as ap,roc_auc_score as auc,confusion_matrix
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import ExtraTreesClassifier
from threadpoolctl import threadpool_limits

models = {
 "Logistic":[LogisticRegression(alpha=1/c) for c in [.01,1]],
 "SVM":[SVC(C=c,class_weight="balanced") for c in [.1,1]],
 "MLP":[MLPClassifier(hidden_layer_sizes=h,alpha=.1,early_stopping=True) for h in [(12,),(32,12)]],
 "ExtraTrees":[ExtraTreesClassifier(n_estimators=120,min_samples_leaf=n) for n in [2,12]]}
if "base" not in sys.argv:
    from xgboost import XGBClassifier
    from catboost import CatBoostClassifier
    from lightgbm import LGBMClassifier
    models.update({
      "XGBoost":[XGBClassifier(max_depth=d,n_estimators=80,learning_rate=.05,n_jobs=2) for d in [2,5]],
      "CatBoost":[CatBoostClassifier(depth=d,iterations=80,learning_rate=.05,verbose=False,allow_writing_files=False,thread_count=2,random_seed=42) for d in [3,6]],
      "LightGBM":[LGBMClassifier(num_leaves=n,n_estimators=80,learning_rate=.05,verbosity=-1,n_jobs=2) for n in [4,15]]})

def fit(est,i):
    from sklearn.base import clone
    clf = clone(est)
    if "random_state" in clf.get_params():
        clf.set_params(random_state=42)
    return make_pipeline(SimpleImputer(strategy="mean"),StandardScaler(),clf).fit(X.iloc[i],y[i])

def score(model,i):
    if hasattr(model,"decision_function"):
        return model.decision_function(X.iloc[i])
    return model.predict_proba(X.iloc[i])[:,1]

def tune(grid,i):
    results=[]
    for k,est in enumerate(grid):
        s=np.zeros(len(i))
        for a,b in StratifiedKFold(3,shuffle=True,random_state=12).split(i,y[i]):
            s[b]=score(fit(est,i[a]),i[b])
        results.append((ap(y[i],s),k,np.quantile(s,.8)))
    return max(results)

def run():
    rows=[]
    records=[]
    for name,grid in models.items():
        folds=[]
        pred=np.zeros(len(y),int)
        for fold,(i,j) in enumerate(StratifiedKFold(5,shuffle=True,random_state=71).split(X,y)):
            _,k,t=tune(grid,i)
            s=score(fit(grid[k],i),j)
            pred[j]=s>=t
            folds.append([ap(y[j],s),auc(y[j],s)])
            records.extend(zip(df.Plant_ID.iloc[j],[name]*len(j),[fold]*len(j),1-y[j],1-pred[j],s,[t]*len(j),[k]*len(j)))
        tn,fp,fn,tp=confusion_matrix(y,pred).ravel()
        row=[name,*np.mean(folds,axis=0),np.std(folds,axis=0)[0],tp,fp,fn,tn,tp/max(tp+fp,1),tp/(tp+fn)]
        rows.append(row)
        print(row,flush=True)
    if "base" in sys.argv: return
    table=pd.DataFrame(rows,columns="model mean_AP mean_AUC sd_AP TP FP FN TN precision recall".split()).sort_values("mean_AP",ascending=False)
    table.to_csv(out/"advanced.csv",index=False)
    pd.DataFrame(records,columns="Plant_ID model fold actual_status predicted_status unhealthy_score threshold config_index".split()).to_csv(out/"out_of_fold.csv",index=False)
    name=table.iloc[0].model
    i=np.arange(len(y))
    _,k,t=tune(models[name],i)
    joblib.dump(dict(model=fit(models[name][k],i),features=list(X.columns),threshold=float(t),name=name,positive_event="unhealthy"),root/"models/experimental.joblib")
    print(name,k,t)
with threadpool_limits(2):
    run()
