"""Exécute le protocole réel. Aucune réponse simulée n'est enregistrée ici."""
import argparse, csv, hashlib, json, time, sys
from pathlib import Path
from datetime import datetime, timezone
from assistant.api import OpenAI, APIError
from assistant.config import ROOT, MODEL, EMBED_MODEL, OUTPUT_TOKENS
from assistant.corpus import Corpus
from assistant.retrieval import Retriever
from assistant.engine import Engine, SYSTEM
from benchmark.protocol import cases, trials, recall

FIELDS=["case_id","category","level","trial","timestamp_utc","cases_sha256","corpus_digest","model","actual_models","embedding_model","system_sha256","max_output_tokens","reasoning_effort","status","answer","citations","invalid_citations","citation_texts","first_search","evidence","trace","recall_at_5","evidence_recall","input_tokens","output_tokens","embedding_tokens","latency_s","estimated_cost_usd","exact","citation_correct","faithful","success","judge_note","judge_input_tokens","judge_output_tokens","judge_cost_usd","grade_source"]
JSON_FIELDS={"citations","invalid_citations","citation_texts","first_search","evidence","trace"}
def write_row(path,row):
    new=not path.exists() or path.stat().st_size==0
    with path.open("a",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=FIELDS)
        if new: writer.writeheader()
        writer.writerow({k:json.dumps(v,ensure_ascii=False) if k in JSON_FIELDS else v for k,v in row.items()})
        stream.flush()

def load(path):
    if not path.exists(): return []
    with path.open(encoding="utf-8",newline="") as stream: return list(csv.DictReader(stream))

def run(api,path,trial_limit=0):
    dataset,digest=cases()
    corpus=Corpus()
    system_hash=hashlib.sha256(SYSTEM.encode()).hexdigest()
    old=load(path)
    for row in old:
        if (row["cases_sha256"],row["corpus_digest"],row["model"],row["system_sha256"],row["embedding_model"],row["max_output_tokens"],row["reasoning_effort"])!=(digest,corpus.digest,MODEL,system_hash,EMBED_MODEL,str(OUTPUT_TOKENS),"low"):
            raise RuntimeError("CSV incompatible avec le protocole actuel.")
    done={(int(r["level"]),int(r["trial"]),r["case_id"]) for r in old}
    if len(done)!=len(old): raise RuntimeError("Essais dupliqués.")
    ret=Retriever(corpus,api)
    engine=Engine(corpus,api,ret)
    index_info=None
    n=0
    path.parent.mkdir(parents=True,exist_ok=True)
    for level,trial,c in trials():
        if (level,trial,c["id"]) in done: continue
        if trial_limit and n>=trial_limit: break
        if level and index_info is None:
            start=time.perf_counter()
            index_info=ret.build()
            index_info["seconds"]=round(time.perf_counter()-start,4)
            with path.with_suffix(".index.jsonl").open("a",encoding="utf-8") as f:
                f.write(json.dumps(index_info)+"\n")
        result=engine.run(level,c["question"])
        row={"case_id":c["id"],"category":c["category"],"level":level,"trial":trial,
             "timestamp_utc":datetime.now(timezone.utc).isoformat(),"cases_sha256":digest,"corpus_digest":corpus.digest,
             "model":MODEL,"actual_models":";".join(sorted(api.actual_models)),"embedding_model":EMBED_MODEL,
             "system_sha256":system_hash,"max_output_tokens":OUTPUT_TOKENS,"reasoning_effort":"low",
             **result}
        row["recall_at_5"]=recall(result["first_search"],c["passages"]) if level else None
        row["evidence_recall"]=recall(result["evidence"],c["passages"]) if level else None
        write_row(path,row)
        n+=1
        print(f"L{level} essai {trial} {c['id']} | {result['status']} | {result['latency_s']:.2f}s | budget session: ${api.usage.cost:.5f}",flush=True)
    return n

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget",type=float,required=True,help="plafond estimé de la session en USD")
    parser.add_argument("--live",action="store_true",required=True,help="autoriser les appels facturables")
    parser.add_argument("--results",type=Path,default=ROOT/"results.csv")
    parser.add_argument("--limit",type=int,default=0,help="essais supplémentaires maximum (0: tous)")
    args=parser.parse_args()
    if args.limit<0: parser.error("limit doit être positif")
    try:
        known=sum(float(r.get("estimated_cost_usd") or 0)+float(r.get("judge_cost_usd") or 0) for r in load(args.results))
        print(f"Coût déjà enregistré : ${known:.5f}. Le plafond saisi concerne cette session.")
        api=OpenAI(args.budget)
        print(f"{run(api,args.results,args.limit)} nouveaux essais; coût session estimé ${api.usage.cost:.6f}.")
    except (APIError,RuntimeError,ValueError) as e:
        print("Arrêt :",e,file=sys.stderr)
        return 2
if __name__=="__main__": raise SystemExit(main())
