"""Generic final-layer inference for a fixed, licensed synthetic gallery."""
import base64
import json
import math
import os
import struct
import zlib
from pathlib import Path
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/journals")
examples = json.loads(Path(__file__).with_name("journals.json").read_text())
names = ("Anxiety", "Low mood", "Stress")
keys = {"Adaptive fusion": "JOURNAL_A_V1", "Regularized fusion": "JOURNAL_B_V1"}


def infer(payload, index):
    data = json.loads(payload)
    if data["ids"] != [r["id"] for r in examples]:
        raise ValueError("Dataset version mismatch")
    width = 128
    stride = (len(examples) + 1) * width
    matrix = struct.unpack(f"<{3*stride}f", zlib.decompress(base64.b64decode(data["matrix"], validate=True)))
    outputs = []
    for i, name in enumerate(names):
        offset = i * stride
        row = offset + (index + 1) * width
        logit = data["bias"][i] + math.fsum(matrix[offset+j]*matrix[row+j] for j in range(width))
        threshold = data["thresholds"][i]
        if not math.isfinite(logit) or not 0 <= threshold <= 1:
            raise ValueError("Invalid classifier")
        score = 1 / (1 + math.exp(-max(-700, logit)))
        outputs.append(dict(name=name, score=score, threshold=threshold, detected=score>=threshold))
    return outputs


@router.get("")
def gallery():
    return [{"id": r["id"], "text": r["text"]} for r in examples]


@router.get("/{entry}")
def analyze(entry: str):
    index = next((i for i,r in enumerate(examples) if r["id"] == entry), None)
    if index is None:
        raise HTTPException(404, "Unknown synthetic example")
    try:
        results = {name: infer(os.environ[key], index) for name,key in keys.items()}
    except (KeyError, ValueError, TypeError, IndexError, struct.error, zlib.error, OverflowError):
        raise HTTPException(503, "Journal models unavailable") from None
    return dict(id=entry, models=results, labels=examples[index]["labels"], synthetic=True)
