"""Rapport PDF de quatre pages, recalculé à partir du CSV réel."""
import argparse, textwrap
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from assistant.config import ROOT,MODEL,EMBED_MODEL
from eval import summarize

INK="#142B37"; MUTED="#4F626B"; ACCENT="#167568"; PAPER="#F4F7F6"; RULE="#D2E0DD"
W,H=A4; M=45; WIDTH=W-2*M
def text(c,s,x,y,size=10,color=INK,font="Helvetica"):
    c.setFillColor(HexColor(color)); c.setFont(font,size); c.drawString(x,y,str(s))
def block(c,s,x,y,width=WIDTH,size=10.4,leading=14,color=INK,font="Helvetica"):
    for paragraph in str(s).split("\n"):
        for line in simpleSplit(paragraph,font,size,width):
            text(c,line,x,y,size,color,font); y-=leading
        if not paragraph: y-=leading/2
    return y
def heading(c,s,y):
    text(c,s,M,y,13,ACCENT,"Helvetica-Bold"); return y-21
def page(c,num,title,complete):
    c.setFillColor(HexColor(ACCENT)); c.rect(0,H-8,W,8,fill=1,stroke=0)
    text(c,"ECE PARIS  /  DATA & IA APP",M,H-40,9,ACCENT,"Helvetica-Bold")
    text(c,"CODEATLAS",W-M-65,H-40,9,MUTED,"Helvetica-Bold")
    text(c,title,M,H-83,24,INK,"Helvetica-Bold")
    if not complete:
        text(c,"VERSION PRÉPARATOIRE - MESURES API NON COMPLÈTES",M,H-105,9,"#A24D16","Helvetica-Bold")
    c.setStrokeColor(HexColor(RULE)); c.line(M,52,W-M,52)
    text(c,"F. Deloison  ·  M. Cauchie  ·  P. Chevalier",M,35,8.5,MUTED)
    text(c,f"{num} / 4",W-M-25,35,8.5,MUTED)
    return H-132
def pct(v): return "N/M" if v is None else f"{100*v:.1f} %"
def num(v,dec=2): return "N/M" if v is None else f"{v:.{dec}f}"
def table(c,y,headers,rows,widths,size=9):
    x=M
    c.setFillColor(HexColor(ACCENT)); c.rect(x,y-20,sum(widths),20,fill=1,stroke=0)
    for h,w in zip(headers,widths): text(c,h,x+6,y-13,size,"#FFFFFF","Helvetica-Bold"); x+=w
    y-=20
    for i,row in enumerate(rows):
        if i%2==0:
            c.setFillColor(HexColor(PAPER)); c.rect(M,y-18,sum(widths),18,fill=1,stroke=0)
        x=M
        for cell,w in zip(row,widths): text(c,str(cell),x+6,y-12,size); x+=w
        y-=18
    return y-14

def render(path,results):
    s=summarize(results); final=s["complete"]
    path.parent.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(path),pagesize=A4)
    c.setTitle("CodeAtlas - Rapport IA générative")
    c.setAuthor("Ferdinand Deloison, Mathis Cauchie, Paul Chevalier")
    y=page(c,1,"Comprendre un dépôt de code",final)
    y=heading(c,"Problème et utilisateur",y)
    y=block(c,"Un développeur qui découvre une application doit comprendre les fichiers, les appels entre fonctions et les tests avant de modifier le code. CodeAtlas répond en français, cite des plages de lignes et doit reconnaître lorsqu'il manque une information.",M,y)-13
    y=heading(c,"Corpus original : Taskboard",y)
    y=block(c,"Un exemple autonome de gestion de tâches : 19 fichiers Python, 815 lignes, trois documents (installation, architecture, utilisation). Les données sont fictives et produites pour ce projet, sans dépôt d'entreprise ni données personnelles. Licence : droits réservés avec autorisation d'évaluation pédagogique (LICENSE).",M,y)-13
    y=heading(c,"Architecture comparée",y)
    for label,desc in [
        ("N0  Référence","LLM seul, sans document ni outil; même consigne système et mêmes paramètres."),
        ("N1  RAG","Passages de 28 lignes, chevauchement de 8; embeddings, cosinus, top 5, citations."),
        ("N2  Agent","Recherche sémantique, lecture de fichier et recherche de symbole; boucle bornée à 5 appels."),
        ("N3  Extension","Même agent, recherche hybride: BM25 et embeddings, fusion RRF avec k=60.")]:
        c.setFillColor(HexColor(PAPER)); c.roundRect(M,y-60,WIDTH,60,8,fill=1,stroke=0)
        text(c,label,M+12,y-17,11,ACCENT,"Helvetica-Bold")
        block(c,desc,M+12,y-32,WIDTH-24,9.5,12)
        y-=69
    y=block(c,"Le seul changement N2→N3 est le classement de search. Les outils sont en lecture seule et bornés au corpus; aucune exécution ou écriture de code.",M,y,WIDTH,9.5,13,MUTED)
    c.showPage()
    y=page(c,2,"Protocole avant mesure",final)
    y=heading(c,"40 questions gelées avant le RAG",y)
    y=table(c,y,["Type","Nombre","Attendu"],[["Direct","20","Fait vérifiable"],["Multi-étapes","10","Enchaînement ou plusieurs sources"],["Sans réponse","5","Abstention correcte"],["Ambigu","5","Demande de précision"]],[145,70,WIDTH-215])
    y=block(c,"Chaque cas possède un identifiant, des critères attendus et les plages utiles quand elles existent. Le manifeste SHA-256 fige questions et corpus. N0/N1 : 40 essais chacun; N2/N3 : 120 chacun (3 essais indépendants), soit 320 essais de génération. Aucune réponse attendue n'est transmise à l'assistant.",M,y)-13
    y=heading(c,"Réglages et notation",y)
    y=block(c,f"Modèle : {MODEL} ; effort low, 1 800 tokens de sortie max, même prompt système. Embeddings : {EMBED_MODEL}. Juge indépendant de la génération (appel séparé, grille fixe), avec possibilité de revue humaine. Exactitude : tous les critères sémantiques et statut attendus. Réussite N1–N3 : exactitude ET citations correctes ET fidélité. Pour N0, réussite = exactitude.",M,y)-10
    y=heading(c,"Mesures",y)
    y=block(c,"Recall@5 = proportion des plages attendues recouvertes à 50 % ou plus dans les cinq premiers résultats de la première recherche (0 si aucune recherche). Les cas sans passage attendu ne sont pas inclus. Couverture de tous les outils mesurée séparément. Exactitude, citations et fidélité sur le premier essai, comparaison appariée sur les mêmes 40 questions.",M,y)-8
    y=block(c,"Pass³ : fraction des cas réussissant les trois essais, en plus du taux de chaque essai. Latence murale et tokens mesurés par demande; indexation et juge comptabilisés séparément. Objectif N3 : 32/40 réussites, 4/5 abstentions et 4/5 clarifications.",M,y)-10
    block(c,"Le coût est estimé au tarif standard, sans remise de cache: 0,10 USD/M tokens d'entrée et 0,50 USD/M sortie; embeddings 0,02 USD/M. Tarifs retenus dans le protocole initial, à vérifier avant exécution. Vérifier ensuite la facture réelle.",M,y,WIDTH,9.5,12,MUTED)
    c.showPage()
    y=page(c,3,"Résultats et comparaison",final)
    y=heading(c,f"Essais enregistrés : {s['trials']} / 320",y)
    ls=[s["levels"][str(i)] for i in range(4)]
    def series(key,formatter=pct): return [formatter(m[key]) for m in ls]
    def successes(m): return f"{m['first_success_count']}/{m['graded_first']}" if m['graded_first'] else "N/M"
    def count(m,key,n): return f"{m[key]}/{m[n]}" if m[n] else "N/M"
    rows=[
        ["Réussites (essai 1)",*[successes(m) for m in ls]],
        ["Exactitude",*series("exact")],
        ["Recall@5",*series("recall_at_5")],
        ["Couverture outils",*series("evidence_recall")],
        ["Citations correctes",*series("citation_correct")],
        ["Fidélité",*series("faithful")],
        ["Abstentions exactes",*series("abstention_correct")],
        ["Clarifications exactes",*series("clarification_correct")],
        ["Pass³",*series("pass3")],
        ["Tokens entrée / dem.",*series("input_tokens",lambda v:num(v,0))],
        ["Tokens sortie / dem.",*series("output_tokens",lambda v:num(v,0))],
        ["Tokens embeddings / dem.",*series("embedding_tokens",lambda v:num(v,0))],
        ["Latence moy. (s)",*series("latency_s",num)],
        ["Coût génération (USD)",*[num(m["generation_cost_usd"],4) if m["trials"] else "N/M" for m in ls]],
        ["Coût juge (USD)",*[num(m["judge_cost_usd"],4) if m["graded_first"] else "N/M" for m in ls]],
    ]
    y=table(c,y,["Indicateur","N0","N1","N2","N3"],rows,[185,*[(WIDTH-185)/4]*4],8.3)
    y=block(c,"N/M : non mesuré ou non applicable. Les coûts et mesures d'usage incluent tous les essais disponibles. Indexation : "+(f"{s['indexing_tokens']} tokens / {s['indexing_cost_usd']:.5f} USD / {s['indexing_seconds']:.2f} s." if s["trials"] else "non effectuée."),M,y,WIDTH,9,12,MUTED)-9
    y=heading(c,"Comparaisons appariées (essai 1)",y)
    y=table(c,y,["Transition","Cas communs","Améliorés","Dégradés","Identiques"],[[f"N{x['from']} → N{x['to']}",x["common"],len(x["improved"]),len(x["degraded"]),len(x["unchanged"])] for x in s["comparisons"]],[105,100,100,100,WIDTH-405],8.5)
    score="non mesuré" if s["objective_reached"] is None else ("atteint" if s["objective_reached"] else "non atteint")
    y=block(c,f"Objectif N3 : {score}. Pass par essai N2: {', '.join(pct(v) for v in ls[2]['per_trial_pass'])}; N3: {', '.join(pct(v) for v in ls[3]['per_trial_pass'])}.",M,y,WIDTH,9.5,12)
    c.showPage()
    y=page(c,4,"Erreurs, limites et transparence",final)
    y=heading(c,"Analyse de cinq erreurs par niveau",y)
    if final:
        for i,m in enumerate(ls):
            text(c,f"N{i}",M,y,11,ACCENT,"Helvetica-Bold"); y-=13
            if not m["errors"]: y=block(c,"Aucune erreur observée.",M+20,y,WIDTH-20,8.5,11)
            for e in m["errors"]:
                note=e["note"].replace("\n"," ")
                if len(note)>150: note=note[:147]+"..."
                y=block(c,f"{e['case']} E{e['trial']} : {note}",M+20,y,WIDTH-20,8.2,10.3)
            y-=6
    else:
        y=block(c,"Aucune erreur LLM n'a encore été mesurée. Ne pas confondre l'exécution des tests logiciels avec le benchmark des réponses. Après exécution, cette section reprend jusqu'à cinq erreurs réelles par niveau (et toutes si moins de cinq), avec l'identifiant et le commentaire du juge. Le CSV conserve les réponses intégrales.",M,y)-14
        for st in ["N0 : absence de connaissance du dépôt / hallucination potentielle.",
                   "N1 : passage pertinent absent du top 5 / réponse incomplète.",
                   "N2 : mauvaise décision d'outil / arrêt prématuré.",
                   "N3 : mots-clés trompeurs / fusion de classement défavorable."]:
            y=block(c,st,M+10,y,WIDTH-10,9.5,13)-5
    y-=8
    y=heading(c,"Limites",y)
    y=block(c,"Corpus petit et synthétique : généralisation non prouvée. Le juge LLM est imparfait et partage le modèle de génération; relire manuellement les erreurs et corriger la notation si besoin. Pass³ sur trois essais seulement. Alias modèle susceptible d'évoluer; version retournée et dates sont journalisées. Coût estimé, pas facture.",M,y,WIDTH,9.1,12)-10
    y=heading(c,"Usage des assistants IA",y)
    block(c,"ChatGPT a contribué à la création du corpus synthétique, du jeu de questions avant RAG, du code des quatre niveaux, des tests, de ce générateur de rapport et du support de vidéo. L'équipe doit relire le code, valider les notes et présenter les vrais résultats; les mesures API ne sont jamais inventées.",M,y,WIDTH,9.1,12)
    c.showPage(); c.save()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,default=ROOT/"results.csv")
    p.add_argument("--output",type=Path,default=ROOT/"artifacts"/"Rapport_CodeAtlas.pdf")
    a=p.parse_args(); render(a.output,a.results); print(a.output)
if __name__=="__main__": main()
