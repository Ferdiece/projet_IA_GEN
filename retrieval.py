"""Recherche sémantique et extension hybride BM25 + RRF, écrites à la main."""
from collections import Counter
import math, json, re, unicodedata
from .config import ROOT, EMBED_MODEL, TOP_K

def tokens(text):
    # Scinder les noms snake_case et camelCase pour les termes exacts.
    text = re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",text)
    text = unicodedata.normalize("NFKD",text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+",text)

def cosine(a,b):
    if len(a)!=len(b) or not a: raise ValueError("Dimensions incompatibles")
    denom=math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    return sum(x*y for x,y in zip(a,b))/denom if denom else 0.0

class BM25:
    def __init__(self, texts, k1=1.5, b=.75):
        self.docs=[Counter(tokens(t)) for t in texts]
        self.lengths=[sum(d.values()) for d in self.docs]
        self.avg=sum(self.lengths)/max(1,len(self.docs)) or 1
        self.df=Counter(word for doc in self.docs for word in doc)
        self.k1,self.b=k1,b

    def score(self, query, i):
        N=len(self.docs)
        doc=self.docs[i]
        value=0.
        for term in set(tokens(query)):
            freq=doc.get(term,0)
            if not freq: continue
            idf=math.log(1+(N-self.df[term]+.5)/(self.df[term]+.5))
            denom=freq+self.k1*(1-self.b+self.b*self.lengths[i]/self.avg)
            value+=idf*freq*(self.k1+1)/denom
        return value

    def rank(self,query):
        pairs=[(self.score(query,i),i) for i in range(len(self.docs))]
        return [i for score,i in sorted(pairs,key=lambda p:(-p[0],p[1])) if score>0]

def rrf(rankings, constant=60):
    """Reciprocal Rank Fusion : somme de 1/(60+rang), rang commence à 1."""
    scores=Counter()
    for ranking in rankings:
        for rank,identifier in enumerate(dict.fromkeys(ranking),1):
            scores[identifier]+=1/(constant+rank)
    return sorted(scores,key=lambda i:(-scores[i],i))

class Retriever:
    def __init__(self, corpus, api, index_dir=None):
        self.corpus,self.api=corpus,api
        self.index_dir=index_dir or ROOT/"artifacts"
        self.index_dir.mkdir(parents=True,exist_ok=True)
        self.path=self.index_dir/f"embeddings-{EMBED_MODEL}-{corpus.digest[:16]}.json"
        self.vectors=None
        self.bm25=BM25([p.path+"\n"+p.text for p in corpus.passages])

    def build(self):
        before=self.api.usage.snapshot()
        cached=False
        if self.vectors is not None: return {"cached":True,"embedding_tokens":0,"cost_usd":0}
        if self.path.exists():
            data=json.loads(self.path.read_text())
            if data.get("digest")==self.corpus.digest and data.get("model")==EMBED_MODEL:
                self.vectors=data["vectors"]
                cached=True
        if self.vectors is None:
            self.vectors=self.api.embed([p.path+"\n"+p.text for p in self.corpus.passages])
            temp=self.path.with_suffix(".tmp")
            temp.write_text(json.dumps({"digest":self.corpus.digest,"model":EMBED_MODEL,"vectors":self.vectors}))
            temp.replace(self.path)
        if len(self.vectors)!=len(self.corpus.passages) or not self.vectors or any(len(v)!=len(self.vectors[0]) for v in self.vectors):
            raise ValueError("Index invalide : vérifier le cache.")
        usage=self.api.usage.difference(before)
        return {"cached":cached,"embedding_tokens":usage.embedding,"cost_usd":usage.cost}

    def search(self, query, hybrid=False):
        if not isinstance(query,str) or not query.strip() or len(query)>1000: raise ValueError("Requête invalide.")
        self.build()
        q=self.api.embed([query])[0]
        semantic=sorted(range(len(self.vectors)),key=lambda i:(-cosine(q,self.vectors[i]),i))
        ranking=rrf([semantic[:30],self.bm25.rank(query)[:30]]) if hybrid else semantic
        return [self.corpus.passages[i] for i in ranking[:TOP_K]]
