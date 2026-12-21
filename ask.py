"""Démonstration CLI : vraie interrogation de l'assistant, en lecture seule."""
import argparse,json,sys
from assistant.api import OpenAI,APIError
from assistant.corpus import Corpus
from assistant.retrieval import Retriever
from assistant.engine import Engine
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("question")
    p.add_argument("--level",type=int,choices=range(4),default=3)
    p.add_argument("--compare",action="store_true",help="même question sur les 4 niveaux")
    p.add_argument("--live",action="store_true",required=True)
    p.add_argument("--budget",type=float,required=True)
    args=p.parse_args()
    try:
        api=OpenAI(args.budget); corpus=Corpus(); ret=Retriever(corpus,api)
        engine=Engine(corpus,api,ret)
        for level in range(4) if args.compare else [args.level]:
            r=engine.run(level,args.question)
            print(f"\n=== NIVEAU {level} | {r['status']} ===\n{r['answer']}")
            for cite in r["citations"]: print(f"  [{cite['id']}] {cite['path']}:{cite['start']}-{cite['end']}")
            for trace in r["trace"]: print("  outil:",trace["tool"],json.dumps(trace["args"],ensure_ascii=False))
            print(f"  {r['latency_s']} s | {r['input_tokens']} in / {r['output_tokens']} out / {r['embedding_tokens']} emb | ${r['estimated_cost_usd']:.6f}")
        print(f"Total session (index inclus): ${api.usage.cost:.6f}")
    except (RuntimeError,ValueError) as error:
        print("Arrêt :",error,file=sys.stderr)
        return 2
if __name__=="__main__": raise SystemExit(main())
