"""Lecture et vérification du protocole gelé."""
import json, hashlib
from collections import Counter
from pathlib import Path
from assistant.config import ROOT, CORPUS
def cases():
    source=ROOT/"benchmark"/"cases.json"
    manifest=json.loads((ROOT/"benchmark"/"manifest.json").read_text())
    if hashlib.sha256(source.read_bytes()).hexdigest()!=manifest["cases_sha256"]:
        raise RuntimeError("Jeu de test modifié.")
    corpus={p.relative_to(CORPUS).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(CORPUS.rglob("*")) if p.is_file() and p.suffix in {".py",".md"}}
    if corpus != manifest["corpus_sha256"]:
        raise RuntimeError("Corpus modifié.")
    values=json.loads(source.read_text())
    if Counter(c["category"] for c in values)!={"direct":20,"multi":10,"unknown":5,"ambiguous":5}:
        raise RuntimeError("Répartition non conforme.")
    return values,manifest["cases_sha256"]

def trials():
    for level in range(4):
        for trial in range(1,4 if level>=2 else 2):
            for c in cases()[0]:
                yield level,trial,c

def overlaps(p,g):
    if p["path"]!=g["path"]: return False
    overlap=max(0,min(p["end"],g["end"])-max(p["start"],g["start"])+1)
    return overlap >= (g["end"]-g["start"]+1)/2

def recall(passages,gold):
    if not gold: return None
    return sum(any(overlaps(p,g) for p in passages) for g in gold)/len(gold)
