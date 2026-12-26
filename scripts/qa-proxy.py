"""Loopback-only immutable static QA frontend and same-origin HTTP forwarding."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client, mimetypes, pathlib, sys, urllib.parse
root=pathlib.Path(sys.argv[1]).resolve()
api=int(sys.argv[2]); port=int(sys.argv[3])
hop={'connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade'}
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def do_GET(self):self.handle_()
    def do_HEAD(self):self.handle_()
    def do_POST(self):self.handle_()
    def do_PATCH(self):self.handle_()
    def do_PUT(self):self.handle_()
    def do_DELETE(self):self.handle_()
    def do_OPTIONS(self):self.handle_()
    def handle_(self):
        route=urllib.parse.urlsplit(self.path)
        if route.path.startswith('/api/') or route.path in ('/readyz','/healthz'):
            try:length=int(self.headers.get('Content-Length','0'))
            except ValueError:self.send_error(400);return
            limit=4*1024*1024 if route.path=='/api/v1/admin/editorial-media' else 256*1024
            if length<0 or length>limit:self.send_error(413);return
            body=self.rfile.read(length) if length else None
            conn=http.client.HTTPConnection('127.0.0.1',api,timeout=45)
            try:
                conn.request(self.command,self.path,body=body,headers={k:v for k,v in self.headers.items() if k.lower() not in hop})
                res=conn.getresponse();data=res.read()
                self.send_response(res.status)
                for k,v in res.getheaders():
                    if k.lower() not in hop|{'content-length','date','server'}:self.send_header(k,v)
                self.send_header('Content-Length',str(len(data)));self.end_headers()
                if self.command!='HEAD':self.wfile.write(data)
            except (OSError,http.client.HTTPException):self.send_error(502)
            finally:conn.close()
            return
        if self.command not in ('GET','HEAD'):self.send_error(405);return
        path=(root/urllib.parse.unquote(route.path).lstrip('/')).resolve()
        if not path.is_relative_to(root):self.send_error(403);return
        if not path.is_file():
            if route.path.startswith('/assets/'):self.send_error(404);return
            path=root/'index.html'
        data=path.read_bytes();self.send_response(200)
        self.send_header('Content-Type',mimetypes.guess_type(path)[0] or 'application/octet-stream')
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(data)));self.end_headers()
        if self.command!='HEAD':self.wfile.write(data)
    def log_message(self,*_):pass
ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
