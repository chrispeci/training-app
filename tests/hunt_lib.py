import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
import json, subprocess, time, sys, os
from playwright.sync_api import sync_playwright
from PIL import Image
APP=ROOT
import re as _re
VER=int(_re.search(r'const VERSION = (\d+)',open(ROOT+'/app.js').read()).group(1))            # the build number, read from the app
CACHE_NAME=_re.search(r"training-v\d+",open(ROOT+'/sw.js').read()).group(0)   # the offline copy's name
class App:
    def __init__(s, when='2026-12-22T14:10:00+11:00', seed=None, w=390, h=844, port=8770, sw='block', dpr=2, theme=None, flow=False, root=None, cmd=None, mobile=True):
        s.srv=subprocess.Popen(cmd or [sys.executable,'-m','http.server',str(port),'--bind','127.0.0.1'],cwd=root or APP,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(0.8)
        s.pw=sync_playwright().start()
        s.b=s.pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        s.ctx=s.b.new_context(viewport={'width':w,'height':h},device_scale_factor=dpr,service_workers=sw,is_mobile=mobile,has_touch=mobile,color_scheme=theme or 'dark',permissions=['clipboard-read','clipboard-write'])   # mobile=False: a computer with a mouse
        s.pg=s.ctx.new_page(); s.errs=[]; s.url=f'http://127.0.0.1:{port}/'
        s.pg.on('console',lambda m: s.errs.append('console:'+m.text) if m.type in('error','warning') and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
        s.pg.on('pageerror',lambda e: s.errs.append('pageerror:'+str(e)))
        s.pg.on('response',lambda r: s.errs.append('http%d:%s'%(r.status,r.url)) if r.status>=400 and '127.0.0.1' in r.url else None)
        if when and flow: s.pg.clock.install(time=when)     # the date is set but time runs, so timers work
        elif when: s.pg.clock.set_fixed_time(when)
        if seed is not None:
            s.pg.add_init_script("if(!localStorage.getItem('__seeded')){for (const [k,v] of Object.entries(%s)) localStorage.setItem(k,v); localStorage.setItem('__seeded','1');}"%json.dumps(seed))
        s.pg.goto(s.url); s.pg.wait_for_selector('#view h1, #view .alert')
    def shot(s,name,full=True):
        p=os.path.join(OUT,f'{name}.png')
        if full:
            # the overlay and sheet are fixed and scroll inside; grow the viewport to their content so the whole thing is captured
            hh=s.pg.evaluate("()=>{const o=document.querySelector('#overlay.on'), sh=document.querySelector('#sheet.on .panel'); return Math.max(document.documentElement.scrollHeight, o?o.scrollHeight:0, sh?sh.scrollHeight+40:0)}")
            vp=s.pg.viewport_size
            if hh>vp['height']:
                s.pg.set_viewport_size({'width':vp['width'],'height':min(hh,6000)}); s.pg.screenshot(path=p,full_page=True); s.pg.set_viewport_size(vp)
            else: s.pg.screenshot(path=p,full_page=True)
        else: s.pg.screenshot(path=p)
        return p
    def text(s,sel='#view'): return s.pg.inner_text(sel)
    def ev(s,js,*a): return s.pg.evaluate(js,*a)
    def tap(s,sel,**k): s.pg.locator(sel).first.tap(**k) if not k.get('click') else s.pg.locator(sel).first.click()
    def swipe(s, x, y0, y1, steps=8):
        cdp=s.ctx.new_cdp_session(s.pg)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y0}]})
        for i in range(1,steps+1):
            cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y0+(y1-y0)*i/steps}]}); s.pg.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); s.pg.wait_for_timeout(300)
    def close(s):
        try: s.b.close(); s.pw.stop()
        finally: s.srv.terminate()
def sheet(names,out,cols=4,w=390):
    ims=[Image.open(os.path.join(OUT,f'{n}.png')).convert('RGB') for n in names]
    ims=[im.resize((w,int(im.height*w/im.width))) for im in ims]
    rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]
    H=sum(max(i.height for i in r)+26 for r in rows); W=w*cols+6*(cols-1)
    from PIL import ImageDraw
    sh=Image.new('RGB',(W,H),(255,0,255)); d=ImageDraw.Draw(sh); y=0
    k=0
    for r in rows:
        x=0
        for im in r:
            d.rectangle([x,y,x+w,y+24],fill=(0,0,0)); d.text((x+4,y+6),names[k],fill=(255,255,0)); sh.paste(im,(x,y+26)); x+=w+6; k+=1
        y+=max(i.height for i in r)+26
    sh.save(os.path.join(OUT,f'{out}.jpg'),quality=85); return sh.size

def columns(name,out=None,colh=1500,w=390,maxcols=4):
    """Split one tall screenshot into side-by-side columns so the whole page can be read in one image."""
    im=Image.open(os.path.join(OUT,f'{name}.png')).convert('RGB'); im=im.resize((w,int(im.height*w/im.width)))
    n=(im.height+colh-1)//colh; outs=[]
    for start in range(0,n,maxcols):
        cols=range(start,min(n,start+maxcols))
        sh=Image.new('RGB',(w*len(cols)+6*(len(cols)-1),min(colh,im.height)),(255,0,255))
        for j,c in enumerate(cols): sh.paste(im.crop((0,c*colh,w,min(im.height,(c+1)*colh))),(j*(w+6),0))
        p=os.path.join(OUT,f'{out or name}_c{start//maxcols}.jpg'); sh.save(p,quality=85); outs.append(p)
    return outs
