"""Offline evaluation of curated source phrases, held out before augmentation."""
import json, random
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.model_selection import train_test_split
from ai.engine import _make_pipeline, _augment, hybrid_probs, lexicon_scores
from ai.training_data import CATEGORIES

def evaluate():
    rows=[(p,c,l) for c,langs in CATEGORIES.items() for l,ps in langs.items() for p in ps]
    train,test=train_test_split(rows,test_size=.2,random_state=7,stratify=[r[1] for r in rows])
    model=_make_pipeline();model.fit(*_augment(train,random.Random(7)))
    y=[r[1] for r in test];x=[r[0] for r in test];labels=list(model.classes_)
    ml=list(model.predict(x));hybrid=[];lex=[]
    for text,probs in zip(x,model.predict_proba(x)):
        hp=hybrid_probs(probs,labels,text);hybrid.append(labels[max(range(len(hp)),key=hp.__getitem__)])
        scores=lexicon_scores(text);best=max(scores.values(),default=0);winners=[k for k,v in scores.items() if v==best];lex.append(winners[0] if best and len(winners)==1 else 'Other / Review')
    all_labels=sorted(set(labels)|{'Other / Review'})
    return {'dataset':'curated prototype source phrases; not field data','train_original':len(train),'test_original':len(test),'labels':all_labels,'accuracy':{k:accuracy_score(y,p) for k,p in [('ml',ml),('lexicon',lex),('hybrid',hybrid)]},'hybrid_report':classification_report(y,hybrid,labels=all_labels,zero_division=0,output_dict=True),'hybrid_confusion_matrix':confusion_matrix(y,hybrid,labels=all_labels).tolist(),'per_language':{l:accuracy_score([y[i] for i,r in enumerate(test) if r[2]==l],[hybrid[i] for i,r in enumerate(test) if r[2]==l]) for l in sorted(set(r[2] for r in test))}}
if __name__=='__main__': print(json.dumps(evaluate(),ensure_ascii=False,indent=2))
