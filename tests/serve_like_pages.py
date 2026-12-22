"""Static server that answers like GitHub Pages: files may be reused for 10 minutes without asking again."""
import http.server, sys, functools
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control','max-age=600'); super().end_headers()
    def log_message(self, fmt, *a):
        with open(sys.argv[3],'a') as f: f.write(self.requestline.split(' ')[1]+' -> '+str(a[1] if len(a)>1 else '')+'\n')
http.server.ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1])), functools.partial(H, directory=sys.argv[2])).serve_forever()
