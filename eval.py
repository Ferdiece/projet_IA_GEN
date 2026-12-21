"""Recalcule tous les chiffres à partir du CSV, sans API."""
import argparse,json,statistics,csv
from collections import defaultdict
from pathlib import Path
from assistant.config import ROOT
from benchmark.protocol import cases
from run_eval import load
def mean(rows,key):
    vals=[float(r[key]) for r in rows if r.get(key) not in ("",None)]
    return statistics.fmean(vals) if vals else None
def summarize(path):
    dataset,digest=cases()
    rows=load(path)
    ids={c["id"]:c for c in dataset}
    grouped=defaultdict(list)
    seen=set()
    for r in rows:
        key=(int(r["level"]),int(r["trial"]),r["case_id"])
        if key in seen or r["cases_sha256"]!=digest or r["case_id"] not in ids or r["category"]!=ids[r["case_id"]]["category"] or key[0] not in range(4) or key[1] not in range(1,4 if key[0]>=2 else 2):
            raise ValueError(f"Essai incompatible ou dupliqué: {key}")
        seen.add(key)
        grouped[key[0]].append(r)
    result={"complete":len(rows)==320 and all(r["grade_source"] in {"llm","human"} for r in rows),"trials":len(rows),"levels":{},"comparisons":[]}
    by_first={}
    for level in range(4):
        group=grouped[level]
        first=[r for r in group if r["trial"]=="1"]
        graded=[r for r in group if r["grade_source"] in {"llm","human"}]
        graded_first=[r for r in first if r["grade_source"] in {"llm","human"}]
        by_first[level]={r["case_id"]:int(r["success"]) for r in graded_first}
        by_case=defaultdict(list)
        for r in graded: by_case[r["case_id"]].append(int(r["success"]))
        all_three=[all(x) for x in by_case.values() if len(x)==3] if level>=2 else []
        metrics={k:mean(group,k) for k in ["recall_at_5","evidence_recall","input_tokens","output_tokens","embedding_tokens","latency_s","estimated_cost_usd"]}
        metrics.update({k:mean(graded_first,k) for k in ["exact","citation_correct","faithful","success"]})
        metrics["trials"]=len(group); metrics["graded_first"]=len(graded_first)
        metrics["first_success_count"]=sum(int(r["success"]) for r in graded_first)
        metrics["first_unknown_success"]=sum(int(r["success"]) for r in graded_first if r["category"]=="unknown")
        metrics["first_clarify_success"]=sum(int(r["success"]) for r in graded_first if r["category"]=="ambiguous")
        metrics["unknown_n"]=sum(r["category"]=="unknown" for r in graded_first)
        metrics["clarify_n"]=sum(r["category"]=="ambiguous" for r in graded_first)
        metrics["abstention_correct"]=mean([r for r in graded_first if r["category"]=="unknown"],"exact")
        metrics["clarification_correct"]=mean([r for r in graded_first if r["category"]=="ambiguous"],"exact")
        metrics["pass3"]=statistics.fmean(all_three) if all_three else None
        metrics["pass3_n"]=len(all_three)
        metrics["per_trial_pass"]=[mean([r for r in graded if r["trial"]==str(t)],"success") for t in (1,2,3) if level>=2 or t==1]
        metrics["generation_cost_usd"]=sum(float(r["estimated_cost_usd"] or 0) for r in group)
        metrics["judge_cost_usd"]=sum(float(r["judge_cost_usd"] or 0) for r in group)
        metrics["errors"]=[{"case":r["case_id"],"trial":r["trial"],"answer":r["answer"],"note":r["judge_note"]} for r in graded if r["success"]=="0"][:5]
        result["levels"][str(level)]=metrics
        if level:
            shared=by_first[level-1].keys() & by_first[level].keys()
            changes={c:by_first[level][c]-by_first[level-1][c] for c in sorted(shared)}
            result["comparisons"].append({"from":level-1,"to":level,"common":len(shared),
                "improved":[c for c,v in changes.items() if v==1],"degraded":[c for c,v in changes.items() if v==-1],
                "unchanged":[c for c,v in changes.items() if v==0]})
    index_path=path.with_suffix(".index.jsonl")
    index_data=[json.loads(line) for line in index_path.read_text().splitlines() if line] if index_path.exists() else []
    result["indexing_cost_usd"]=sum(x["cost_usd"] for x in index_data)
    result["indexing_tokens"]=sum(x["embedding_tokens"] for x in index_data)
    result["indexing_seconds"]=sum(x["seconds"] for x in index_data)
    m=result["levels"]["3"]
    result["objective_reached"]=(m["first_success_count"]>=32 and m["first_unknown_success"]>=4 and m["first_clarify_success"]>=4) if m["graded_first"]==40 else None
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,default=ROOT/"results.csv")
    p.add_argument("--output",type=Path,default=ROOT/"artifacts"/"metrics.json")
    a=p.parse_args()
    s=summarize(a.results)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n")
    print(f"Essais : {s['trials']}/320 | évaluation complète : {s['complete']}")
    for level,m in s["levels"].items():
        print(f"L{level}: réussite essai 1 {m['first_success_count']}/{m['graded_first']} | recall@5 {m['recall_at_5']} | pass^3 {m['pass3']}")
    print("Objectif L3:", "non mesuré" if s["objective_reached"] is None else s["objective_reached"])
if __name__=="__main__": main()
