"""Offline training. Never upload source CSV, patient data or personal identifiers."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, f1_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from signal_baseline import DIMS, LABELS, features, predict

def matrix(texts, kind):
    data, indices, indptr = [], [], [0]
    for text in texts:
        for i, v in features(text, kind).items():
            indices.append(i); data.append(v)
        indptr.append(len(indices))
    return csr_matrix((data,indices,indptr),shape=(len(texts),DIMS))

def main():
    parser=argparse.ArgumentParser();parser.add_argument("dataset",type=Path);args=parser.parse_args()
    df=pd.read_csv(args.dataset)
    assert df.is_synthetic.eq(True).all() and df.language.eq("en").all()
    assert set(df.label)==set(LABELS) and not df[["clean_text","label","template_family","synthetic_person_id"]].isna().any().any()
    assert df.groupby("clean_text").template_family.nunique().max()==1
    assert df.groupby("synthetic_person_id").template_family.nunique().max()==1
    assert df.groupby("clean_text").label.nunique().max()==1
    starting=len(df);df=df.drop_duplicates("clean_text").reset_index(drop=True)
    groups=df[["template_family","label"]].drop_duplicates()
    assert groups.template_family.is_unique
    tr, remain=train_test_split(groups,test_size=.4,random_state=42,stratify=groups.label)
    va,te=train_test_split(remain,test_size=.5,random_state=42,stratify=remain.label)
    parts=[df[df.template_family.isin(g.template_family)] for g in (tr,va,te)]
    for i in range(3):
        for j in range(i): assert not set(parts[i].clean_text)&set(parts[j].clean_text)
    train,val,test=parts
    experts=[]; val_scores=[]; test_scores=[]
    for kind in ("word","char"):
        model=LogisticRegression(max_iter=300,C=2.0,random_state=42)
        model.fit(matrix(train.clean_text.tolist(),kind),train.label)
        assert list(model.classes_)==LABELS
        val_scores.append(model.predict_proba(matrix(val.clean_text.tolist(),kind)))
        test_scores.append(model.predict_proba(matrix(test.clean_text.tolist(),kind)))
        experts.append({"kind":kind,"coef":model.coef_.round(7).tolist(),"intercept":model.intercept_.round(7).tolist()})
    weights=max(range(11),key=lambda i:f1_score(val.label,np.array(LABELS)[(i/10*val_scores[0]+(1-i/10)*val_scores[1]).argmax(axis=1)],average="macro"))
    w=weights/10; scores=w*test_scores[0]+(1-w)*test_scores[1]; preds=np.array(LABELS)[scores.argmax(axis=1)]
    p,r,f,_=precision_recall_fscore_support(test.label,preds,average="macro",zero_division=0)
    accept=scores.max(axis=1)>=.6
    artifact={"model_id":"synthetic-hashed-ensemble-v1","labels":LABELS,"dimensions":DIMS,"experts":experts,"weights":[w,1-w],"abstention_threshold":.6,"evaluation":{"dataset":"synthetic English psychosis-related signals","dataset_sha256":hashlib.sha256(args.dataset.read_bytes()).hexdigest(),"raw_rows":starting,"deduplicated_rows":len(df),"train_rows":len(train),"validation_rows":len(val),"test_rows":len(test),"train_families":len(tr),"validation_families":len(va),"test_families":len(te),"accuracy":float(accuracy_score(test.label,preds)),"macro_precision":float(p),"macro_recall":float(r),"macro_f1":float(f),"coverage_at_threshold":float(accept.mean()),"selective_accuracy":float(accuracy_score(test.label[accept],preds[accept])) if accept.any() else None,"evaluation_scope":"Synthetic held-out template families only; not clinical validation"}}
    # Verify serving implementation matches evaluation on a held-out subset.
    for i,sample in enumerate(test.clean_text.iloc[:25]):
        served=predict(sample,artifact)["scores"]
        assert np.allclose(list(served.values()),scores[i],atol=2e-6)
    (ROOT/"backend"/"signal_baseline.json").write_text(json.dumps(artifact,separators=(",",":"))+"\n")
    print(json.dumps(artifact["evaluation"],indent=2))
if __name__=="__main__": main()
