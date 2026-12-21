"""Lance les vrais essais, la notation et les livrables avec un plafond partagé."""
import argparse,json,sys
from assistant.config import ROOT
from assistant.api import OpenAI
from run_eval import run as generate
from grade import grade
from eval import summarize
from make_report import render
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live",action="store_true",required=True)
    p.add_argument("--budget",type=float,required=True,help="plafond estimé USD pour cette exécution")
    p.add_argument("--no-video",action="store_true")
    a=p.parse_args()
    results=ROOT/"results.csv"
    try:
        api=OpenAI(a.budget)
        generate(api,results)
        grade(api,results)
        print(f"Coût session (génération, indexation et juge) : ${api.usage.cost:.5f}")
    except (RuntimeError,ValueError) as e:
        print(f"Arrêt : {e}. Essais terminés et notes conservés dans le CSV.",file=sys.stderr)
        s=summarize(results)
        (ROOT/"artifacts"/"metrics.json").write_text(json.dumps(s,ensure_ascii=False,indent=2), encoding="utf-8")
        render(ROOT/"artifacts"/"Rapport_CodeAtlas.pdf",results)
        return 2
    s=summarize(results)
    (ROOT/"artifacts"/"metrics.json").write_text(json.dumps(s,ensure_ascii=False,indent=2), encoding="utf-8")
    render(ROOT/"artifacts"/"Rapport_CodeAtlas.pdf",results)
    if not s["complete"]:
        print("Évaluation incomplète; rapport préparatoire seulement.",file=sys.stderr)
        return 2
    if not a.no_video:
        from make_video import render as video
        try: video(results, ROOT/"artifacts"/"Demo_CodeAtlas.mp4")
        except Exception as e:
            print(f"Rapport prêt, vidéo non générée : {e}",file=sys.stderr)
            return 3
    return 0
if __name__=="__main__": raise SystemExit(main())
