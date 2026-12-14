"""No real LinkedIn or Ollama network calls. Fake Ollama HTTP contract for integration testing."""
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
import engine
import app

class FakeOllama(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send_json(self,obj):
        body=json.dumps(obj).encode(); self.send_response(200); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self): self.send_json({'models':[{'name':engine.MODEL+':latest'}]})
    def do_POST(self):
        assert self.path=='/api/embed'
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert data['model']==engine.MODEL
        anchors=list(engine.POSITIVE.values()); vectors=[]
        for t in data['input']:
            # Deterministic test doubles, not actual AI predictions.
            good=t in anchors or any(s in t.lower() for s in ('role: school','role: former principal','role: education entrepreneur'))
            vectors.append([1,0] if good else [0,1])
        self.send_json({'embeddings':vectors})

class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake=ThreadingHTTPServer(('127.0.0.1',0),FakeOllama)
        threading.Thread(target=cls.fake.serve_forever,daemon=True).start()
        cls.patch=patch.object(engine,'BASE',f'http://127.0.0.1:{cls.fake.server_port}'); cls.patch.start()
        cls.app=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        threading.Thread(target=cls.app.serve_forever,daemon=True).start()
        cls.base=f'http://127.0.0.1:{cls.app.server_port}'
    @classmethod
    def tearDownClass(cls):
        for server in (cls.app,cls.fake): server.shutdown(); server.server_close()
        cls.patch.stop()
    def post(self,body):
        with urlopen(Request(self.base+'/api/run',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})) as r: return json.load(r)
    def test_demo_end_to_end(self):
        r=self.post({'mode':'demo','phrase':' K12  B2B Sales '})
        self.assertEqual(r['stats']['posts'],5); self.assertEqual(r['stats']['commenter_rows'],15); self.assertEqual(r['stats']['unique_profiles'],9); self.assertEqual(r['stats']['assessed'],8)
        self.assertEqual(r['people'][-1]['relevance'],'Unassessed')
        self.assertEqual(r['people'][0]['relevance'],'High')
        self.assertTrue(all(p['profile_url'].startswith('https://example.invalid/') for p in r['people']))
        self.assertEqual(len(next(p for p in r['people'] if p['profile_url'].endswith('/1'))['post_urls']),3)
        self.assertEqual([p['date'] for p in r['posts']],sorted([p['date'] for p in r['posts']],reverse=True))
    def test_public_snapshot(self):
        with urlopen(Request(self.base+'/api/discover',data=json.dumps({'mode':'snapshot','phrase':'K12 B2B Sales'}).encode(),headers={'Content-Type':'application/json'})) as r: d=json.load(r)
        self.assertEqual(len(d['posts']),5)
        result=self.post({**d,'authorized':True})
        self.assertEqual(result['stats']['unique_profiles'],11)
        self.assertEqual(result['stats']['assessed'],4)
        self.assertTrue(result['warnings'])
    def test_comment_analysis_and_traceability(self):
        r=self.post({'mode':'demo','phrase':'K12 B2B Sales'})
        subject=next(p for p in r['people'] if p['profile_url'].endswith('/1'))
        self.assertEqual(subject['comment_count'],3)
        self.assertEqual(len({c['post_url'] for c in subject['comments']}),3)
        self.assertTrue(all(0<=c['topic_score']<=100 for c in subject['comments']))
        self.assertGreater(r['stats']['comments_analyzed'],0)
        unknown=r['people'][-1]
        self.assertIsNone(unknown['score']); self.assertIsNone(unknown['rank'])
        self.assertIsNotNone(unknown['comment_topic_score'])
    def test_comment_only_not_professional_evidence(self):
        raw='post_url,author,date,snippet,name,profile_url,comment_text\nhttps://www.linkedin.com/posts/test-a,A,2025-01-01,K12 B2B Sales,Test,https://www.linkedin.com/in/test,Interested\n'
        r=self.post({'mode':'import','phrase':'K12 B2B Sales','format':'csv','raw':raw,'authorized':True})
        self.assertEqual(r['stats']['comments_analyzed'],1)
        self.assertEqual(r['stats']['assessed'],0)
        self.assertIsNone(r['people'][0]['rank'])
        self.assertEqual(r['people'][0]['comments'][0]['text'],'Interested')
    def test_snapshot_comment_evidence(self):
        import public_search
        result=self.post({'mode':'snapshot','phrase':'K12 B2B Sales','posts':public_search.snapshot('K12 B2B Sales'),'authorized':True})
        self.assertEqual(result['stats']['comments_analyzed'],6)
        self.assertEqual(result['stats']['assessed'],4)
        self.assertTrue(all(c['text'].startswith('Paraphrased public comment:') for p in result['people'] for c in p['comments']))
    def test_live_search_keyless(self):
        import public_search
        from io import BytesIO
        response={'results':[{'url':'https://www.linkedin.com/posts/test-activity-7496229065411088391-abc','title':'Example | Author','content':'K12 B2B Sales'}, {'url':'https://www.linkedin.com/in/test','title':'Not a post'}, {'url':'https://www.linkedin.com/posts/test-activity-7496229065411088391-abc?trk=x','content':'Duplicate'}]}
        with patch.dict(os.environ,{'TAVILY_API_KEY':''}),patch.object(public_search,'urlopen',return_value=BytesIO(json.dumps(response).encode())) as call:
            rows=public_search.search('K12 B2B Sales')
            req=call.call_args.args[0]
            self.assertEqual(req.full_url,'https://api.tavily.com/search')
            self.assertEqual(req.get_header('X-tavily-access-mode'),'keyless')
            self.assertIsNone(req.get_header('Authorization'))
            self.assertEqual(json.loads(req.data)['query'],'site:linkedin.com/posts/ K12 B2B Sales')
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['commenters'],[])
        self.assertEqual(rows[0]['match_type'],'Exact phrase in indexed text')
    def test_optional_tavily_key(self):
        import public_search
        from io import BytesIO
        with patch.dict(os.environ,{'TAVILY_API_KEY':'mock-key'}),patch.object(public_search,'urlopen',return_value=BytesIO(b'{"results":[]}')) as call:
            self.assertEqual(public_search.search('school sales'),[])
            req=call.call_args.args[0]
            self.assertEqual(req.get_header('Authorization'),'Bearer mock-key')
            self.assertIsNone(req.get_header('X-tavily-access-mode'))
    def test_keyless_quota(self):
        import public_search
        with patch.object(public_search,'urlopen',side_effect=HTTPError('https://api.tavily.com/search',429,'rate limit',{},None)):
            with self.assertRaisesRegex(engine.InputError,'Browser search'):
                public_search.search('school sales')
    def test_manual_end_to_end(self):
        post={'post_url':'https://www.linkedin.com/posts/unit-test','author':'Not confirmed','date':'','snippet':'School sales','commenters':[{'name':'Test fixture','profile_url':'https://www.linkedin.com/in/unit-test','role':'School consultant'}]}
        r=self.post({'mode':'manual','phrase':'School sales','posts':[post],'authorized':True})
        self.assertEqual(r['stats']['assessed'],1)
        self.assertEqual(r['posts'][0]['date'],'')
        self.assertEqual(r['people'][0]['post_urls'],[post['post_url']])
    def test_search_provider_invalid_response(self):
        import public_search
        from io import BytesIO
        with patch.object(public_search,'urlopen',return_value=BytesIO(b'{"detail":"limit"}')):
            with self.assertRaisesRegex(engine.InputError,'did not return'):
                public_search.search('school sales')
    def test_live_discovery_route(self):
        import public_search
        with patch.object(public_search,'search',return_value=[]) as call:
            with urlopen(Request(self.base+'/api/discover',data=json.dumps({'mode':'live','phrase':'school sales'}).encode(),headers={'Content-Type':'application/json'})) as r:
                self.assertEqual(json.load(r)['posts'],[])
            call.assert_called_once_with('school sales')
    def test_discovery_matches_snapshot_only_by_post_url(self):
        import public_search
        known=public_search.snapshot('K12 B2B Sales')[0]
        rows=[{**known,'commenters':[]}, {**known,'post_url':'https://www.linkedin.com/posts/unmatched-test','commenters':[]}]
        with patch.object(public_search,'search',return_value=rows):
            with urlopen(Request(self.base+'/api/discover',data=json.dumps({'mode':'live','phrase':'school sales'}).encode(),headers={'Content-Type':'application/json'})) as r: d=json.load(r)
        self.assertEqual(d['posts'][0]['commenters'],known['commenters'])
        self.assertEqual(d['posts'][1]['commenters'],[])
        self.assertIn('partial',d['posts'][0]['coverage'])
    def test_discovery_attaches_authorized_import(self):
        import public_search
        post={'post_url':'https://www.linkedin.com/posts/unit-import','author':'Test','date':'2025-01-01','snippet':'School sales','commenters':[]}
        record={'name':'Unit test','profile_url':'https://www.linkedin.com/in/unit-import','role':'School consultant','organisation':'Test school','location':'Test location','bio':'Advises schools','comment_text':'Test comment'}
        payload={'mode':'live','phrase':'school sales','format':'json','raw':json.dumps({'posts':[{**post,'commenters':[record]}]}),'authorized':True}
        with patch.object(public_search,'search',return_value=[post]):
            with urlopen(Request(self.base+'/api/discover',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})) as r:d=json.load(r)
        self.assertEqual(d['posts'][0]['commenters'],[record])
        ranked=self.post({**d,'authorized':True})
        self.assertEqual(ranked['people'][0]['bio'],'Advises schools')
        self.assertEqual(ranked['people'][0]['comments'][0]['text'],'Test comment')
    def test_discovery_rejects_unauthorized_import(self):
        import public_search
        with patch.object(public_search,'search',return_value=[]):
            with self.assertRaises(HTTPError) as cm:
                urlopen(Request(self.base+'/api/discover',data=json.dumps({'mode':'live','phrase':'school sales','raw':'{}','format':'json'}).encode(),headers={'Content-Type':'application/json'}))
        self.assertEqual(cm.exception.code,400)
    def test_snapshot_requires_authorization(self):
        import public_search
        with self.assertRaises(HTTPError) as cm:self.post({'mode':'snapshot','phrase':'K12 B2B Sales','posts':public_search.snapshot('K12 B2B Sales')})
        self.assertEqual(cm.exception.code,400)
    def test_phrase_no_match(self):
        r=self.post({'mode':'demo','phrase':'not a match'}); self.assertEqual(r['stats']['posts'],0); self.assertTrue(r['warnings'])
    def test_alternate_phrase(self): self.assertEqual(self.post({'mode':'demo','phrase':'school technology'})['stats']['posts'],1)
    def test_import_csv_and_canonicalization(self):
        raw='post_url,author,date,snippet,name,profile_url,role\nhttps://www.linkedin.com/posts/test-a,A,2025-01-01,K12 B2B Sales,Test,https://linkedin.com/in/test/?trk=x,School consultant\nhttps://www.linkedin.com/posts/test-b,B,2025-01-02,K12 B2B Sales,Test,https://www.linkedin.com/in/test,School consultant\n'
        # Unit-only illustrative URLs: never shipped as usable real data.
        r=self.post({'mode':'import','phrase':'K12 B2B Sales','format':'csv','raw':raw,'authorized':True})
        self.assertEqual(r['stats']['unique_profiles'],1);self.assertEqual(len(r['people'][0]['post_urls']),2)
    def test_import_json(self):
        raw=json.dumps({'posts':[{'post_url':'https://www.linkedin.com/posts/unit-test','author':'Unit test','date':'2025-01-01','snippet':'K12 B2B Sales','commenters':[]}]})
        r=self.post({'mode':'import','phrase':'K12 B2B Sales','format':'json','raw':raw,'authorized':True});self.assertEqual(r['stats']['posts'],1); self.assertFalse(r['people'])
    def test_unauthorized_import(self):
        with self.assertRaises(HTTPError) as cm:self.post({'mode':'import','phrase':'test','authorized':False})
        self.assertEqual(cm.exception.code,400)
    def test_invalid_url(self):
        with self.assertRaises(engine.InputError): engine.canonical('https://linkedin.com.evil.test/in/person',profile=True)
    def test_ollama_unavailable(self):
        with patch.object(engine,'embed',side_effect=engine.AIError('Model unavailable')):
            with self.assertRaises(HTTPError) as cm:self.post({'mode':'demo','phrase':'K12 B2B Sales'})
            self.assertEqual(cm.exception.code,503)
    def test_status_and_assets(self):
        with urlopen(self.base+'/api/status') as r:self.assertTrue(json.load(r)['installed'])
        for path in ('/','/script.js','/style.css','/template.csv','/template.json'):
            with urlopen(self.base+path) as r:self.assertEqual(r.status,200);self.assertTrue(r.read())
    def test_bad_origin(self):
        with self.assertRaises(HTTPError) as cm:urlopen(Request(self.base+'/api/status',headers={'Origin':'https://other.example'}))
        self.assertEqual(cm.exception.code,403)
    def test_malformed_input(self):
        with self.assertRaises(HTTPError) as cm:self.post({'mode':'demo','phrase':''})
        self.assertEqual(cm.exception.code,400)

if __name__=='__main__':unittest.main()
