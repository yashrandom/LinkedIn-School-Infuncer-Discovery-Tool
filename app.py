"""Loopback-only HTTP application; Python standard library, no pip installs."""
import json
import os
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Timer
from urllib.parse import urlsplit
import engine
import public_search

ROOT=Path(__file__).resolve().parent
MAX=8*1024*1024
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind='application/json; charset=utf-8'):
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)
    def js(self,status,obj): self.reply(status,json.dumps(obj,ensure_ascii=False,allow_nan=False).encode())
    def trusted(self):
        port=self.server.server_port
        return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}') and self.headers.get('Origin') in (None,f'http://127.0.0.1:{port}',f'http://localhost:{port}')
    def do_GET(self):
        if not self.trusted(): return self.js(403,{'error':'Local requests only.'})
        path=urlsplit(self.path).path
        if path=='/api/status': return self.js(200,engine.status())
        assets={'/':('static/index.html','text/html; charset=utf-8'),'/style.css':('static/style.css','text/css; charset=utf-8'),'/script.js':('static/script.js','application/javascript; charset=utf-8'),'/template.csv':('data/import_template.csv','text/csv; charset=utf-8'),'/template.json':('data/import_template.json','application/json; charset=utf-8')}
        if path not in assets: return self.js(404,{'error':'Not found'})
        file,kind=assets[path]; self.reply(200,(ROOT/file).read_bytes(),kind)
    def do_POST(self):
        if not self.trusted(): return self.js(403,{'error':'Local requests only.'})
        if self.path not in ('/api/run','/api/discover'): return self.js(404,{'error':'Not found'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length<1 or length>MAX: return self.js(413,{'error':'Request must be between 1 byte and 8 MB.'})
            if self.headers.get_content_type()!='application/json': return self.js(415,{'error':'Use application/json.'})
            payload=json.loads(self.rfile.read(length))
            if self.path=='/api/discover':
                phrase=engine.clean(payload.get('phrase'),200)
                mode=payload.get('mode')
                if mode not in ('snapshot','live'): raise engine.InputError('Choose a discovery source.')
                posts=public_search.snapshot(phrase) if mode=='snapshot' else public_search.search(phrase)
                posts=public_search.attach_commenters(posts,payload)
                self.js(200,{'posts':posts,'mode':mode,'phrase':phrase})
            else: self.js(200,engine.run(payload))
        except (engine.InputError, ValueError) as e: self.js(400,{'error':str(e)})
        except engine.AIError as e: self.js(503,{'error':str(e)})
        except Exception:
            traceback.print_exc(); self.js(500,{'error':'Unexpected local error. See the terminal.'})

def main():
    port=int(os.getenv('PORT','8000')); server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{server.server_port}'
    print(f'EDXSO discovery dashboard: {url}\nModel: {engine.MODEL}\nPress Ctrl+C to stop.',flush=True)
    if os.getenv('NO_BROWSER')!='1': Timer(0.5,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()
