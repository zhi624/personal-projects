"""Local-only HTTP harness; writes browser evidence only to fixed result paths."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import json,base64,os
os.chdir(Path(__file__).resolve().parent)
class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        length=int(self.headers.get('Content-Length','0'))
        if length>10_000_000: self.send_error(413); return
        body=self.rfile.read(length)
        Path('results').mkdir(exist_ok=True)
        if self.path=='/capture':
            Path('results/browser.json').write_text(json.dumps(json.loads(body),indent=2),encoding='utf8')
        elif self.path=='/screenshot':
            Path('results/browser.png').write_bytes(base64.b64decode(body.split(b',',1)[1]))
        else: self.send_error(404);return
        self.send_response(200);self.end_headers();self.wfile.write(b'ok')
print('GemOptics: http://127.0.0.1:8937',flush=True)
ThreadingHTTPServer(('127.0.0.1',8937),Handler).serve_forever()
