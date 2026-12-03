from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import os,json,base64
os.chdir(Path(__file__).resolve().parent)
class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        n=int(self.headers.get('Content-Length','0'))
        if n>10_000_000:self.send_error(413);return
        body=self.rfile.read(n)
        if self.path=='/capture':Path('results/browser.json').write_text(json.dumps(json.loads(body),indent=2),encoding='utf8')
        elif self.path in ['/shot/'+x for x in ['wide','close','no_bloom','no_dispersion','floor','tilted']]:Path('results/'+self.path.split('/')[-1]+'.png').write_bytes(base64.b64decode(body.split(b',',1)[1]))
        else:self.send_error(404);return
        self.send_response(200);self.end_headers();self.wfile.write(b'ok')
print('FireLab http://127.0.0.1:8941/',flush=True)
ThreadingHTTPServer(('127.0.0.1',8941),Handler).serve_forever()
