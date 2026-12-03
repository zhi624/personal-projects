from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import os,json,base64,re
os.chdir(Path(__file__).resolve().parent);Path('results').mkdir(exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        n=int(self.headers.get('Content-Length','0'))
        if n>10000000:self.send_error(413);return
        b=self.rfile.read(n)
        if self.path=='/capture':Path('results/browser.json').write_text(json.dumps(json.loads(b),indent=2),encoding='utf8')
        elif re.fullmatch('/shot/[a-z0-9_]{1,40}',self.path):Path('results/'+self.path[6:]+'.png').write_bytes(base64.b64decode(b.split(b',',1)[1]))
        else:self.send_error(404);return
        self.send_response(200);self.end_headers()
print('PathLab http://127.0.0.1:8942',flush=True)
ThreadingHTTPServer(('127.0.0.1',8942),Handler).serve_forever()
