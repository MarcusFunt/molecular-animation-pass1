from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')/'assets'
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  name=self.path.split('?')[0].lstrip('/')
  if name not in ('1UBQ.pdb','pass1-ubiquitin.mvstory'):
   self.send_error(404);return
  data=(P/name).read_bytes();self.send_response(200)
  self.send_header('Content-Type','application/octet-stream')
  self.send_header('Access-Control-Allow-Origin','http://127.0.0.1:3035')
  self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
HTTPServer(('127.0.0.1',3036),Handler).serve_forever()
