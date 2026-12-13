"""Record deterministic shots in Chrome via WebCodecs and mux an original score."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import argparse,functools,threading,time,sys,re,os,shutil,subprocess
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
cli=argparse.ArgumentParser()
cli.add_argument('temp',type=Path,help='Temporary folder for the encoded streams and music')
cli.add_argument('--output',type=Path,default=base.parent)
cli.add_argument('--proof',action='store_true')
cli.add_argument('--mux',action='store_true')
cli.add_argument('--only',choices=('v','h'))
args=cli.parse_args()
out=args.temp.resolve()
out.mkdir(exist_ok=True,parents=True)
start=time.time()
class Local(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        if self.path=='/viewer/main.js':
            data=(base/'viewer/main.js').read_bytes()+b'\n'+(base/'scripts/film.js').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/javascript; charset=utf-8')
            self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        else:super().do_GET()
    def do_POST(self):
        if not re.fullmatch(r'/frames/[hv]\d+(_\d+)?\.(jpg|h264)',self.path):
            self.send_error(404);return
        size=int(self.headers['Content-Length'])
        if size>85000000:self.send_error(413);return
        (out/self.path.split('/')[-1]).write_bytes(self.rfile.read(size))
        self.send_response(200);self.end_headers()
def render():
    http=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Local,directory=str(base)))
    threading.Thread(target=http.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-webgl','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
        for v in args.only or 'hv':
            vertical=v=='v'
            w,h=(2160,3840) if vertical else (3840,2160)
            p=browser.new_page(viewport=dict(width=w,height=h),device_scale_factor=1)
            p.on('console',lambda m:print(round(time.time()-start,2),v,m.text[:210],flush=True))
            p.on('pageerror',lambda m:print('Error',m,flush=True))
            p.goto('http://127.0.0.1:%d/viewer/'%http.server_port)
            p.wait_for_function('window.campusQA?.ready && window.lhFilm!==undefined',timeout=75000)
            print(p.evaluate('([v,proof])=>window.lhFilm(v,proof)',[vertical,args.proof]),flush=True)
            p.close()
        browser.close()
    http.shutdown()
def mux():
    args.output.mkdir(exist_ok=True,parents=True)
    for v in args.only or 'hv':
        n=6 if v=='v' else 10
        dest=args.output/('铜陵一中_竖屏36秒_4K.mp4' if n==6 else '铜陵一中_横屏60秒_4K.mp4')
        audio=out/('score%d.wav'%(n*6))
        with (out/(v+'.h264')).open('wb') as f:
            for i in range(n):
                with (out/(v+str(i)+'.h264')).open('rb') as chunk:shutil.copyfileobj(chunk,f)
        subprocess.run(['ffmpeg','-y','-loglevel','error','-fflags','+genpts','-r','30','-i',str(out/(v+'.h264')),
                     '-i',str(audio),'-c:v','copy','-c:a','aac','-b:a','224k','-ar','48000','-movflags','+faststart',
                     '-metadata','title=铜陵市第一中学本部 · 三维复原演示',
                     '-metadata','comment=地图数据 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright · Overture Maps Foundation · Shi et al. 2023 (CC BY 4.0) · Contains modified Copernicus Sentinel data 2026',
                     '-t',str(n*6),str(dest)],check=True)
        print('Saved',dest)
if __name__=='__main__':
    if not args.mux:render()
    if not args.proof:mux()

