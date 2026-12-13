from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys,hashlib
# Perform an offline search / select / isolate / restore test for each asset.
import tempfile
tmp=tempfile.TemporaryDirectory()
tl=True
stem='Tongling'
base=Path(__file__).resolve().parents[1]
file=base/(stem+'.html')
out=Path(tmp.name)
a=json.loads((base/'data/metadata/viewer.json').read_text('utf8'))['scenes'][0]['assets']
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-webgl'])
    errors=[]
    p=b.new_page(offline=True,reduced_motion="reduce",viewport={'width':960,'height':630})
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda e:errors.append(e.url) if e.url.startswith(('http:','https:')) else None)
    p.goto(file.absolute().as_uri(),wait_until='domcontentloaded')
    p.wait_for_function('()=>window.campusQA?.ready',timeout=90000)
    p.locator("#index").click()
    ids=p.locator('#placeList code').all_text_contents()
    assert len(ids)==len(a)==len(set(ids))
    assert set(ids)==set(i['id'] for i in a)
    p.locator('#closePlaces').click()
    actions=p.evaluate("""async rows=>{
      const c=window.campusQA;
      const el=x=>document.getElementById(x);
      return rows.map(([id,name])=>{
        el('index').click();el('search').value=id;el('search').dispatchEvent(new Event('input'));
        const elems=[...el('placeList').querySelectorAll('button')];
        const btn=elems.find(v=>v.querySelector('code')?.innerText===id);
        if(!btn)throw Error('search failed '+id);
        btn.click();
        const title=el('assetTitle').innerText,sel=c.info().selected;
        if(title!==name||id!==sel||el('details').hidden)throw Error('mismatch '+id+' '+title+' '+name);
        el('isolate').click();
        if(c.info().isolated!==id)throw Error('isolate failed '+id);
        el('isolate').click();
        if(c.info().isolated) throw Error('revert failed '+id);
        el('close').click();
        return {id,title};
      })
    }""",[[i['id'],i['name']] for i in a])
    print('Checked',len(actions),'entries')
    main='TL002'
    p.evaluate("id=>{campusQA.focus(id);document.querySelector('#close').click()}",main)
    p.wait_for_timeout(380)
    p.mouse.click(487,312)
    p.wait_for_timeout(150)
    actual=p.evaluate("campusQA.info().selected")
    assert actual==main,actual
    print('Ray',actual,'expected',main)
    p.evaluate('campusQA.home()')
    for w,h in [(390,844),(320,640),(1440,900)]:
        p.set_viewport_size(dict(width=w,height=h))
        p.evaluate('campusQA.home()')
        p.wait_for_timeout(360)
        p.screenshot(path=str(out/f'ui-{w}.jpg'),quality=89)
        print('sizing', w,p.evaluate("""['header','.brand','.toptools','#license','#dock','#sources'].map(a=>{let r=document.querySelector(a).getBoundingClientRect();return [a,r.x,r.y,r.right,r.bottom]})"""))
    assert not errors,errors
    report=dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),browser=b.version,offline=True,matched_entry_count=len(actions),tested='Search by ID, click matching entry, check title and selection, toggle isolation on/off, close details, repeat. Full-scene ray pick on central landmark.',ray_pick=dict(wanted=main,actual=actual),errors=errors,objects=actions)
    (base/'review/interaction_check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    b.close()

