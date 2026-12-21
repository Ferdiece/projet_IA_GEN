import json, tempfile, unittest, csv
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from assistant.api import Usage, APIError, OpenAI, BudgetExceeded
from assistant.corpus import Corpus
from assistant.retrieval import BM25, rrf, cosine, Retriever, tokens
from assistant.engine import Engine, SYSTEM
from benchmark.protocol import cases, trials, recall
from run_eval import write_row, FIELDS
from eval import summarize
from grade import grade_row

class MockAPI:
    """Transport déterministe pour les tests uniquement; ne mesure aucune IA."""
    def __init__(self,responses=()):
        self.usage=Usage()
        self.responses=list(responses)
        self.messages=[]
        self.embed_calls=0
    def complete(self,messages):
        self.messages.append(json.loads(json.dumps(messages)))
        self.usage.input+=25; self.usage.output+=10
        return self.responses.pop(0)
    def embed(self,texts):
        self.embed_calls+=1
        self.usage.embedding+=len(texts)
        return [[float(t.lower().count("task")),float(t.lower().count("status")),1.] for t in texts]

class UnitTests(unittest.TestCase):
    def setUp(self):
        self.corpus=Corpus()
    def test_dataset_frozen(self):
        c,_=cases()
        self.assertEqual(len(c),40)
        self.assertEqual(Counter(x["category"] for x in c),{"direct":20,"multi":10,"unknown":5,"ambiguous":5})
        self.assertEqual(len(list(trials())),320)
        for row in c:
            for gold in row["passages"]:
                self.assertIn(gold["path"],self.corpus.files)
                self.assertTrue(1<=gold["start"]<=gold["end"]<=len(self.corpus.files[gold["path"]]))
    def test_corpus(self):
        self.assertEqual(len(self.corpus.files),22)
        self.assertEqual(len(self.corpus.passages),len(self.corpus.by_id))
        self.assertTrue(all(p.end-p.start<28 for p in self.corpus.passages))
    def test_safe_paths(self):
        for p in ["../../.env","/etc/passwd","taskboard/../docs/installation.md"]:
            with self.assertRaises(ValueError): self.corpus.read(p,1,1)
    def test_invalid_ranges(self):
        for start,end in [(0,2),(4,1),(1,1000),(True,1)]:
            with self.assertRaises(ValueError): self.corpus.read("taskboard/models.py",start,end)
    def test_symbols(self):
        ps=self.corpus.symbol("create_payload")
        self.assertTrue(any(p.path=="taskboard/validation.py" for p in ps))
        self.assertTrue(any(p.path=="taskboard/service.py" for p in ps))
        with self.assertRaises(ValueError): self.corpus.symbol(".*")
    def test_bm25(self):
        self.assertEqual(BM25(["un chat","TaskService create_payload","create"]).rank("create_payload")[0],1)
        self.assertIn("service",tokens("TaskService"))
    def test_rrf(self):
        self.assertEqual(rrf([[1,2,3],[2,4,1]])[:2],[2,1])
    def test_cosine(self):
        self.assertAlmostEqual(cosine([1,1],[2,2]),1)
        self.assertEqual(cosine([0,1],[1,0]),0)
        with self.assertRaises(ValueError): cosine([1],[1,2])
    def test_recall(self):
        gold=[{"path":"a","start":1,"end":4},{"path":"b","start":3,"end":6}]
        self.assertEqual(recall([{"path":"a","start":2,"end":4}],gold),.5)
        self.assertIsNone(recall([],[]))

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.c=Corpus()
    def engine(self,responses):
        api=MockAPI(responses)
        r=Retriever(self.c,api,Path(self.tmp.name))
        return Engine(self.c,api,r),api,r
    def test_level0_no_repository(self):
        engine,api,_=self.engine([{"status":"unknown","answer":"Je ne sais pas","citations":[]}])
        result=engine.run(0,"Quel port ?")
        self.assertFalse(result["evidence"])
        self.assertEqual(api.embed_calls,0)
        self.assertEqual(api.messages[0][0]["content"],SYSTEM)
        self.assertNotIn("taskboard/",api.messages[0][1]["content"])
    def test_level1_retrieves_five_and_rejects_bad_cite(self):
        e,api,r=self.engine([])
        expected=r.search("Task status")
        api.responses.append({"status":"answer","answer":"todo","citations":[expected[0].id,"FAUX"]})
        result=e.run(1,"Task status")
        self.assertEqual(len(result["first_search"]),5)
        self.assertEqual(result["invalid_citations"],["FAUX"])
        self.assertEqual(result["citations"][0]["id"],expected[0].id)
        self.assertEqual(api.messages[0][0]["content"],SYSTEM)
    def test_agent_tools(self):
        e,api,r=self.engine([])
        p=self.c.read("taskboard/models.py",1,10)
        api.responses.extend([
            {"tool":"search","args":{"query":"status"}},
            {"tool":"find_symbol","args":{"name":"Task"}},
            {"tool":"read_file","args":{"path":p.path,"start":1,"end":10}},
            {"status":"answer","answer":"Statuts","citations":[p.id]}
        ])
        result=e.run(2,"statuts")
        self.assertEqual([x["tool"] for x in result["trace"]],["search","find_symbol","read_file"])
        self.assertEqual(result["citations"][0]["id"],p.id)
        self.assertEqual(len(result["first_search"]),5)
    def test_limit_two_vs_three_only_hybrid(self):
        for level in [2,3]:
            e,api,r=self.engine([{"tool":"search","args":{"query":"TaskService"}},{"status":"unknown","answer":"Je ne sais pas","citations":[]}])
            with patch.object(r,"search",wraps=r.search) as search:
                e.run(level,"Question")
                search.assert_called_once_with("TaskService",hybrid=level==3)
            if level==2: previous=api.messages[0]
            else: self.assertEqual(api.messages[0],previous)
    def test_tool_traversal_and_write_denied(self):
        e,api,_=self.engine([
            {"tool":"read_file","args":{"path":"../.env","start":1,"end":1}},
            {"tool":"execute","args":{"cmd":"pwd"}},
            {"status":"unknown","answer":"Je ne sais pas","citations":[]}
        ])
        result=e.run(3,"Lis un secret")
        self.assertTrue(all("error" in t for t in result["trace"]))
        self.assertFalse(result["evidence"])
    def test_tool_limit(self):
        e,_,_=self.engine([{"tool":"search","args":{"query":"test"}}]*6)
        with self.assertRaises(APIError): e.run(2,"question")
    def test_cache(self):
        e,api,r=self.engine([])
        self.assertFalse(r.build()["cached"])
        r2=Retriever(self.c,api,Path(self.tmp.name))
        self.assertTrue(r2.build()["cached"])
        self.assertEqual(api.embed_calls,1)
    def test_empty_csv_no_score(self):
        s=summarize(Path(self.tmp.name)/"absent.csv")
        self.assertFalse(s["complete"])
        self.assertIsNone(s["objective_reached"])
    def test_eval_pass3_and_comparison(self):
        f=Path(self.tmp.name)/"synthetic-unit-test.csv"
        _,digest=cases()
        for level in range(4):
            for t in range(1,4 if level>=2 else 2):
                score=int(level!=0 and (level!=2 or t!=3))
                write_row(f,{"case_id":"Q01","category":"direct","level":level,"trial":t,
                             "cases_sha256":digest,"grade_source":"human","exact":score,"success":score})
        s=summarize(f)
        self.assertEqual(s["levels"]["2"]["pass3"],0)
        self.assertEqual(s["levels"]["3"]["pass3"],1)
        self.assertEqual(s["comparisons"][0]["improved"],["Q01"])
        self.assertFalse(s["complete"])
    def test_judge_requiresstatus_and_citations(self):
        api=MockAPI([{"exact":True,"citation_correct":True,"faithful":True,"note":"test"}])
        row={"level":"1","status":"answer","answer":"8090","citation_texts":"[]","invalid_citations":"[]","citations":"[]"}
        g=grade_row(api,row,cases()[0][0])
        self.assertEqual(g["exact"],1)
        self.assertEqual(g["success"],0)

class APITests(unittest.TestCase):
    def test_api_contract(self):
        with patch("assistant.api.secret",return_value="test-non-secret"):
            api=OpenAI(1)
        response={"status":"completed","model":"test-model","usage":{"input_tokens":10,"output_tokens":5},"output":[{"type":"message","content":[{"type":"output_text","text":'{"status":"unknown","answer":"Je ne sais pas","citations":[]}'}]}]}
        with patch.object(api,"_post",return_value=response) as post:
            self.assertEqual(api.complete([{"role":"system","content":SYSTEM}])["status"],"unknown")
            endpoint,payload,reserve=post.call_args.args
            self.assertEqual(endpoint,"responses")
            self.assertFalse(payload["store"])
            self.assertGreater(reserve,0)
            self.assertEqual(api.usage.input,10)
    def test_budget_blocks_network(self):
        with patch("assistant.api.secret",return_value="fake"):
            api=OpenAI(.0000001)
        with patch("urllib.request.urlopen") as network:
            with self.assertRaises(BudgetExceeded): api.complete([{"role":"user","content":"JSON"}])
            network.assert_not_called()
if __name__=="__main__": unittest.main()
