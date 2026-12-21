"""Client Responses et embeddings, sans dépendance externe."""
from dataclasses import dataclass
import json
import re
import urllib.request
import urllib.error
from .config import MODEL, EMBED_MODEL, OUTPUT_TOKENS, RATE_IN, RATE_OUT, RATE_EMBED, secret

class APIError(RuntimeError): pass
class BudgetExceeded(APIError): pass
class InvalidJSON(APIError): pass

@dataclass
class Usage:
    input: int = 0
    output: int = 0
    embedding: int = 0

    @property
    def cost(self):
        # Montant standard pessimiste: aucun rabais cache.
        return (self.input*RATE_IN + self.output*RATE_OUT + self.embedding*RATE_EMBED)/1_000_000

    def snapshot(self):
        return Usage(self.input,self.output,self.embedding)

    def difference(self, previous):
        return Usage(self.input-previous.input,self.output-previous.output,self.embedding-previous.embedding)

class OpenAI:
    def __init__(self, budget):
        if not 0 < budget <= 100:
            raise ValueError("Budget explicite requis, en USD (0 < budget <= 100).")
        self.key = secret()
        self.budget = budget
        self.usage = Usage()
        self.actual_models = set()
        self.uncertain = False

    def _post(self, endpoint, payload, reserve):
        if self.uncertain:
            raise APIError("Bilan d'un appel précédent incertain; contrôler la facturation avant de reprendre.")
        if self.usage.cost + reserve > self.budget:
            raise BudgetExceeded("Budget estimé atteint : aucun nouvel appel effectué.")
        req = urllib.request.Request(
            "https://api.openai.com/v1/" + endpoint,
            data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
            headers={"Authorization":"Bearer "+self.key, "Content-Type":"application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req,timeout=90) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code >= 500:
                self.uncertain = True
            raise APIError(f"OpenAI HTTP {error.code} (vérifier clé, quota, modèle ou connexion).") from None
        except (OSError,ValueError) as error:
            # Aucun retry automatique : un appel interrompu peut avoir été facturé.
            self.uncertain = True
            raise APIError(f"Connexion ou réponse API incertaine ({type(error).__name__}).") from None

    def complete(self, messages):
        for attempt in range(3):
            try:
                return self._complete_once(messages)
            except InvalidJSON:
                if attempt == 2:
                    raise
                print(f"JSON invalide : nouvelle tentative {attempt + 2}/3.", flush=True)

    def _complete_once(self, messages):
        payload = {"model":MODEL, "input":messages, "store":False,
                   "reasoning":{"effort":"low"}, "max_output_tokens":OUTPUT_TOKENS,
                   "text":{"format":{"type":"json_object"}}}
        reserve = ((len(json.dumps(payload).encode())+200)*RATE_IN+OUTPUT_TOKENS*RATE_OUT)/1_000_000
        result = self._post("responses",payload,reserve)
        usage = result.get("usage")
        if not usage:
            self.uncertain = True
            raise APIError("Usage absent de la réponse; arrêter pour vérifier le coût.")
        self.usage.input += usage.get("input_tokens",0)
        self.usage.output += usage.get("output_tokens",0)
        self.actual_models.add(result.get("model", MODEL))
        if result.get("status") != "completed":
            raise APIError("Réponse incomplète du modèle.")
        texts = [c["text"] for item in result.get("output",[]) if item.get("type")=="message"
                 for c in item.get("content",[]) if c.get("type")=="output_text"]
        # Une action par tour : le premier objet complet est la décision de l'agent.
        # Les messages suivants ne disposent pas encore du résultat de cette action.
        raw = "\n".join(texts).strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
        try:
            parsed, end = json.JSONDecoder().raw_decode(raw)
        except (ValueError, TypeError):
            raise InvalidJSON("Sortie JSON invalide.") from None
        if not isinstance(parsed, dict):
            raise InvalidJSON("Sortie JSON non objet.")
        if "tool" in parsed:
            if not isinstance(parsed.get("tool"), str) or not isinstance(parsed.get("args"), dict):
                raise InvalidJSON("Action outil invalide.")
        elif raw[end:].strip() not in ("", "```"):
            # Ne pas sélectionner arbitrairement une réponse finale ou une note du juge.
            raise InvalidJSON("Plusieurs sorties finales ou texte supplémentaire.")
        return parsed

    def embed(self, texts):
        vectors = []
        for start in range(0,len(texts),64):
            batch = texts[start:start+64]
            payload = {"model":EMBED_MODEL, "input":batch}
            reserve = (sum(len(t.encode()) for t in batch)+200)*RATE_EMBED/1_000_000
            result = self._post("embeddings",payload,reserve)
            usage = result.get("usage")
            if not usage:
                self.uncertain = True
                raise APIError("Usage embeddings absent.")
            self.usage.embedding += usage.get("total_tokens",0)
            rows = sorted(result.get("data",[]),key=lambda x:x["index"])
            if len(rows)!=len(batch): raise APIError("Nombre de vecteurs incohérent.")
            vectors.extend(row["embedding"] for row in rows)
        return vectors
