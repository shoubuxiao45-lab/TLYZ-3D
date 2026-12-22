import sys,os,threading,functools,json
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
http=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-webgl','--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
    page=browser.new_page(viewport={'width':1920,'height':1080},device_scale_factor=1)
    page.on('console',lambda msg: print('console',msg.type,msg.text[:2000]) if msg.type in ['warning','error'] else None)
    page.on('pageerror',lambda msg: print('error',msg))
    page.goto('http://127.0.0.1:%s/viewer/'%http.server_port)
    page.wait_for_function("window.campusQA && campusQA.ready",timeout=85000)
    def q(js):return page.evaluate('async()=>{const c=campusQA;return '+js+'}')
    def shot(name,cmd=None):
        if cmd:q(cmd)
        page.wait_for_timeout(480)
        folder=root/'review'
        page.screenshot(path=str(folder/(name+'.jpg')),quality=94)
        state=q('c.info()')
        assert not state['missing'] and state['triangles']>0
        print(name,state,flush=True)
    print(browser.version,q('c.info()'),flush=True)
    if 'library' in sys.argv or 'library4k' in sys.argv:
        import fureng
        from import_gis import uvpoint
        cfg=fureng.config()
        site=json.loads((root/'data/gis/campus.json').read_text('utf8'))
        def pos(v):return uvpoint(site,fureng.uv_point(cfg,v))
        (root/'review/fureng').mkdir(exist_ok=True)
        if 'library4k' in sys.argv:page.set_viewport_size({'width':3840,'height':2160})
        q('c.quality("detail")');q('c.ui(false)')
        shot('fureng/entrance',"c.focus('TL015')")
        for name,eye,target,fov in [
            ('arcade',[-23,-27,3.32],[-10,-3.5,6.5],51),
            ('inscription',[.5,-23,4.81],[0,-2.15,8.07],49),
            ('balcony',[-34,-32,16],[-14,-4.5,5],54),
            ('courts',[-20,-31,13.1],[-24,-14,1.5],59),
            ('aerial',[-48,-66,53],[-6,-5,3],47)]:
            shot('fureng/'+name,"c.view(%r,%r,%r)"%(pos(eye),pos(target),fov))
        shot('fureng/isolated',"c.focus('TL015',true)")
        q('c.home()');q('c.ui(true)');page.set_viewport_size({'width':1920,'height':1080})
    if 'trial' in sys.argv:
        for name in ('detail','fast'):
            q("c.quality('%s')"%name)
            print('Trial',name,q('c.benchmark(6)'))
    if 'uhd' in sys.argv or 'facades' in sys.argv:
        from math import sin,cos,radians
        axis=radians(json.loads((root/'data/gis/campus.json').read_text('utf8'))['axis_angle_deg'])
        def frame(p,t,fov):
            def enu(u,v,z):return [cos(axis)*u-sin(axis)*v,sin(axis)*u+cos(axis)*v,z]
            return "c.view(%r,%r,%r)"%(enu(*p),enu(*t),fov)
        page.set_viewport_size({'width':3840,'height':2160})
        q('c.quality("detail")');q('c.ui(false)')
        # Use independent still cameras to keep the near sculpture and flagpole out of the facade.
        for name,cmd in [('17_正门','c.home()'),
                         ('18_科技楼',frame([52,0,13.6],[115,0,14.5],35)),
                         ('19_逸夫楼',"c.focus('TL003')"),
                         ('20_体育馆',"c.focus('TL004')"),
                         ('21_一中广场',frame([19,-5,23],[92,0,9.8],40))]:
            if 'uhd' not in sys.argv and name[:2] not in ('18','21'):continue
            q('c.home()');shot(name+'_4K',cmd)
        page.set_viewport_size({'width':1920,'height':1080});q('c.ui(true)')
    for task,setting,report in [('bench','detail','performance.json'),('fast','fast','performance_fast.json')]:
        if task not in sys.argv:continue
        q('c.quality("'+setting+'")')
        data=q('c.benchmark(60)')
        assert data['quality']==setting and (data['width'],data['height'])==(1920,1080)
        data['browser']='Chrome '+browser.version+' headless'
        (root/'review'/report).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        print(data,flush=True)
    if 'shots' in sys.argv:
        q('c.quality("detail")')
        shot('02_viewer','c.home()')
        shot('03_master','c.overview()')
        shot('04_white','c.white(true)')
        q('c.white(false)');q('c.ui(false)')
        shot('05_gate','c.home()')
        for name,k in [('06_main',2),('07_yifu',3),('08_hall',4),('09_field',102),('10_square',101),('11_sculpture',103),('12_north',104),('13_garden',105)]:shot(name,"c.focus('TL%03d')"%k)
        shot('14_isolated',"c.focus('TL002',true)")
        shot('15_walk','c.walk()')
    browser.close()
http.shutdown()
