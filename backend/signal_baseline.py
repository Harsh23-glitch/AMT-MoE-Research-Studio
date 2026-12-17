"""Compact synthetic-text baseline; not a diagnostic or transformer model."""
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

DIMS = 1024
LABELS = ["ambiguous_needs_context", "no_explicit_psychosis_signal", "psychosis_related_signal"]
EXAMPLES = {
    "context": "A fictional character says they feel uneasy and are unsure what to make of an unusual experience.",
    "ordinary": "A fictional character describes their ordinary afternoon studying, shopping and meeting a friend.",
    "unusual": "In a fictional story, a character reports hearing a voice when nobody else is present.",
}

def features(text, expert):
    words = re.findall(r"[a-z0-9]+", text.lower())
    if expert == "word":
        tokens = words + [" ".join(words[i:i+2]) for i in range(len(words)-1)]
    else:
        normalized = " ".join(words)
        tokens = [normalized[i:i+n] for n in (3,4,5) for i in range(len(normalized)-n+1)]
    counts = Counter(int.from_bytes(hashlib.blake2b(t.encode(), digest_size=8).digest(), "little") % DIMS for t in tokens)
    values = {i: 1 + math.log(v) for i,v in counts.items()}
    norm = math.sqrt(sum(v*v for v in values.values())) or 1
    return {i:v/norm for i,v in values.items()}

def softmax(values):
    m = max(values)
    e = [math.exp(v-m) for v in values]
    return [v/sum(e) for v in e]

def predict(text, artifact):
    scores = []
    for expert in artifact["experts"]:
        f = features(text, expert["kind"])
        logits = [bias + sum(row[index]*value for index,value in f.items()) for row,bias in zip(expert["coef"],expert["intercept"])]
        scores.append(softmax(logits))
    weights = artifact["weights"]
    result = [sum(weight*score[i] for weight,score in zip(weights,scores)) for i in range(len(LABELS))]
    best = max(range(len(result)),key=result.__getitem__)
    return {"label": LABELS[best] if max(result)>=artifact["abstention_threshold"] else "abstained", "scores":dict(zip(LABELS,result)), "interpretation":"Synthetic text pattern only; not a probability of illness, diagnosis or clinical assessment."}

def load_artifact():
    try:
        data = json.loads(Path(__file__).with_name("signal_baseline.json").read_text())
        assert data["labels"] == LABELS and data["dimensions"] == DIMS
        assert len(data["experts"]) == len(data["weights"]) == 2
        assert all(len(e["coef"]) == len(LABELS) and all(len(row)==DIMS for row in e["coef"]) and len(e["intercept"])==len(LABELS) for e in data["experts"])
        assert all(math.isfinite(w) and w>=0 for w in data["weights"]) and abs(sum(data["weights"])-1)<1e-6
        return data
    except (OSError, ValueError, TypeError, KeyError, AssertionError):
        return None
