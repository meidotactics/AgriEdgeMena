from pathlib import Path
import tkinter as tk
from tkinter import ttk
import joblib
import pandas as pd
import numpy as np

root=Path(__file__).resolve().parents[1]
bundle=joblib.load(root/"models/experimental.joblib")
model=bundle["model"]
features=bundle["features"]
data=pd.read_csv(next((root/"datasets_for_the_text_input").rglob("*.csv")))
oof=pd.read_csv(root/"results/out_of_fold.csv")
oof=oof[oof.model==bundle["name"]].set_index("Plant_ID")
labels=["Unhealthy","Healthy"]

def predict(values):
    v=np.asarray(values,float)
    if not np.isfinite(v).all() or not 0<=v[2]<=100:
        raise ValueError
    row=pd.DataFrame([v],columns=features)
    s=model.decision_function(row)[0] if hasattr(model,"decision_function") else model.predict_proba(row)[0,1]
    return labels[int(s<bundle["threshold"])],s

def main():
    win=tk.Tk()
    win.title("Plant health | Experiment")
    f=ttk.Frame(win,padding=24)
    f.pack()
    def line(text,row,**kw):
        w=ttk.Label(f,text=text,**kw)
        w.grid(row=row,column=0,columnspan=2,sticky="w",pady=6)
        return w
    line("Plant health   /   "+bundle["name"],0,font=("Segoe UI",16,"bold"))
    line("Research only. Performance was close to chance.",1,foreground="#a53818")
    fields=[]
    for i,(key,val) in enumerate(zip(features,[25,60,45,6.5,40,18000]),2):
        ttk.Label(f,text=key.replace("_"," ")).grid(row=i,column=0,sticky="w",pady=4)
        e=ttk.Entry(f,width=22)
        e.insert(0,str(val))
        e.grid(row=i,column=1)
        fields.append(e)
    result=line("Enter six values and select Predict.",9)
    def check():
        try:
            label,s=predict([e.get() for e in fields])
            result.config(text=f"{label}   |   Score {s:.3f}   |   Cutoff {bundle['threshold']:.3f}")
        except ValueError:
            result.config(text="Use six numbers and soil moisture from 0 to 100.")
    ttk.Button(f,text="Predict",command=check).grid(row=8,columnspan=2,sticky="ew",pady=8)
    line("Check a recorded plant",10,font=("Segoe UI",12,"bold"))
    line("Uses a model trained without the selected row.",11)
    box=ttk.Combobox(f,values=list(data.Plant_ID),state="readonly")
    box.grid(row=12,columnspan=2,sticky="ew")
    actual=line("",13)
    def show(event=None):
        row=oof.loc[box.get()]
        actual.config(text=f"Predicted {labels[int(row.predicted_status)]}   |   Actual {labels[int(row.actual_status)]}")
    box.current(0)
    box.bind("<<ComboboxSelected>>",show)
    show()
    win.mainloop()

if __name__=="__main__":
    main()
