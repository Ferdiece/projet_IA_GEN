"""Génère un MP4 commenté à l'écran à partir des réponses réelles."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from assistant.config import ROOT
from benchmark.protocol import cases
from run_eval import load
from eval import summarize
W,H=1280,720
NAVY="#102A36"; TEAL="#187C70"; LIGHT="#EDF3F1"; SOFT="#C6DCD6"; DARK="#18313D"; WHITE="#FFFFFF"
def font(size,bold=False):
    candidates=["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
                "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf"]
    for p in candidates:
        try: return ImageFont.truetype(p,size)
        except OSError: continue
    return ImageFont.load_default(size=size)
def wrap(draw,txt,f,width):
    result=[]
    for paragraph in txt.splitlines():
        current=""
        for word in paragraph.split():
            tryword=(current+" "+word).strip()
            if draw.textlength(tryword,font=f)>width and current:
                result.append(current); current=word
            else: current=tryword
        if current: result.append(current)
    return result
def slide(title,subtitle,body,foot,index,total,theme="dark"):
    img=Image.new("RGB",(W,H),NAVY if theme=="dark" else LIGHT)
    d=ImageDraw.Draw(img)
    foreground=WHITE if theme=="dark" else DARK
    muted=SOFT if theme=="dark" else "#46646A"
    accent="#69D3B7" if theme=="dark" else TEAL
    d.rectangle((0,0,W,9),fill=accent)
    d.text((62,38),"CODEATLAS  /  IA GÉNÉRATIVE",font=font(19,True),fill=accent)
    d.text((62,91),title,font=font(43,True),fill=foreground)
    y=155
    for line in wrap(d,subtitle,font(25),1150):
        d.text((62,y),line,font=font(25),fill=muted); y+=34
    y+=18
    lines=wrap(d,body,font(27),1150)
    if len(lines)>11:
        lines=wrap(d,body,font(23),1150); fs=23; step=31
    else: fs=27; step=36
    max_lines=max(1,(612-y)//step)
    if len(lines)>max_lines: lines=lines[:max_lines-1]+["… (réponse intégrale dans results.csv)"]
    for line in lines:
        d.text((62,y),line,font=font(fs),fill=foreground); y+=step
    d.line((62,638,W-62,638),fill=muted,width=1)
    footer=wrap(d,foot,font(18),1050)
    for j,line in enumerate(footer[:2]): d.text((62,653+j*22),line,font=font(18),fill=muted)
    d.text((W-136,656),f"{index}/{total}",font=font(20,True),fill=accent)
    return img
def slides(results):
    s=summarize(results)
    if not s["complete"]:
        raise RuntimeError("Évaluation réelle incomplète. Aucun MP4 final généré.")
    data={c["id"]:c for c in cases()[0]}
    rows={(int(r["level"]),r["case_id"]):r for r in load(results) if r["trial"]=="1"}
    sequence=[("Comprendre le code","Ferdinand Deloison · Mathis Cauchie · Paul Chevalier",
               "Un développeur découvre Taskboard. CodeAtlas l'aide à suivre le code, retrouver les fonctions et leurs lignes, sans modifier le dépôt.",
               "Objectif : mesurer ce que chaque niveau apporte.", "dark"),
              ("Un protocole commun","40 questions gelées avant le RAG, 320 essais.",
               "20 questions directes · 10 multi-étapes · 5 sans réponse · 5 ambiguës. N0 et N1 : un essai; N2 et N3 : trois essais chacun. Le même modèle, le même prompt système et les mêmes paramètres.", "Les réponses attendues ne sont jamais fournies à l'assistant.", "light")]
    labels=["LLM seul","RAG sémantique","Agent outillé","Agent hybride"]
    for qid in ["Q21","Q22"]:
        for l in range(4):
            row=rows[l,qid]
            citations=json.loads(row["citations"])
            trace=json.loads(row["trace"])
            cite=" ; ".join(f"{p['path']}:{p['start']}-{p['end']}" for p in citations[:2]) or "Aucune citation"
            tools=", ".join(t["tool"] for t in trace) or "aucun outil"
            body=row["answer"].replace("\n"," ")[:950]
            sequence.append((f"Niveau {l} · {labels[l]}",data[qid]["question"],
                             body,f"{'Réussi' if row['success']=='1' else 'Échec'} · {tools} · {cite}","light" if l%2 else "dark"))
    lines=[]
    for l,m in s["levels"].items():
        lines.append(f"N{l} : {m['first_success_count']}/40 réussites | exactitude {m['exact']*100:.0f} % | recall@5 "+(f"{m['recall_at_5']*100:.0f} %" if m['recall_at_5'] is not None else "N/A"))
    sequence.append(("Tableau des résultats","Premier essai : mêmes 40 questions","\n".join(lines),
                     "Les résultats complets, la latence et les tokens sont dans le rapport.", "dark"))
    lines=[]
    for comp in s["comparisons"]:
        lines.append(f"N{comp['from']} → N{comp['to']} : {len(comp['improved'])} améliorés, {len(comp['degraded'])} dégradés, {len(comp['unchanged'])} inchangés.")
    for l in ["2","3"]:
        lines.append(f"N{l} : pass³ {s['levels'][l]['pass3']*100:.0f} %")
    sequence.append(("Que change chaque niveau ?","Comparer les cas, pas seulement les moyennes","\n".join(lines),
                     "Pass³ : un cas doit réussir lors des trois essais.", "light"))
    e=next((m["errors"][0] for m in s["levels"].values() if m["errors"]),None)
    error=f"Exemple d'erreur {e['case']}, essai {e['trial']} : {e['note']}" if e else "Aucune erreur n'a été notée."
    sequence.append(("Limites et conclusion","Objectif N3 : "+("atteint" if s["objective_reached"] else "non atteint"),
                     error+"\nCorpus synthétique limité; le juge LLM doit être relu. Les résultats se recalculent avec eval.py.",
                     "Usage de ChatGPT déclaré dans le rapport.", "dark"))
    return sequence
def render(results,output):
    seq=slides(results)
    if not shutil.which("ffmpeg"): raise RuntimeError("Installer FFmpeg et l'ajouter au PATH.")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        for i,(title,sub,body,foot,theme) in enumerate(seq,1):
            slide(title,sub,body,foot,i,len(seq),theme).save(temp/f"{i:02}.png")
        listfile=temp/"slides.txt"
        listfile.write_text("".join(f"file '{i:02}.png'\nduration 17\n" for i in range(1,len(seq)+1))+f"file '{len(seq):02}.png'\n",encoding="utf-8")
        subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",str(listfile),
                        "-t",str(17*len(seq)),"-r","15","-c:v","libx264","-preset","fast","-crf","23","-pix_fmt","yuv420p","-movflags","+faststart",str(output)],check=True)
    return output
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,default=ROOT/"results.csv")
    p.add_argument("--output",type=Path,default=ROOT/"artifacts"/"Demo_CodeAtlas.mp4")
    p.add_argument("--preview",type=Path,help="Génère uniquement une image de vérification, sans métriques")
    a=p.parse_args()
    if a.preview:
        a.preview.parent.mkdir(parents=True,exist_ok=True)
        slide("Comprendre le code","CodeAtlas · démonstration préparatoire",
              "La vidéo finale sera produite à partir de réponses réellement générées et notées.",
              "Aucun score simulé.",1,1).save(a.preview)
    else: print(render(a.results,a.output))
if __name__=="__main__": main()
