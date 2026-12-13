from playwright.sync_api import sync_playwright
from pathlib import Path
import json, shutil,sys,hashlib
root=Path(__file__).resolve().parents[1]
import tempfile
_tmp=tempfile.TemporaryDirectory()
out=Path(_tmp.name)
isolated=out/'单文件 测试'
isolated.mkdir(exist_ok=True)
src=root/'Tongling.html'
path=isolated/'校园浏览.html'
shutil.copy2(src,path)
manifest=json.loads((root/'data/metadata/viewer.json').read_text('utf-8-sig'))
results=[]
errors=[]
external=[]
warnings=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-webgl'])
    print(browser.version,flush=True)
    page=browser.new_page(viewport=dict(width=1260,height=800),offline=True,reduced_motion='reduce')
    page.on("console",lambda e:errors.append(e.text[:450]) if e.type=='error' else (warnings.append(e.text[:360]) if e.type=='warning' else None))
    page.on("pageerror",lambda e:errors.append(str(e)[:360]))
    page.on("request",lambda e:external.append(e.url[:260]) if e.url.startswith(('http:', 'https:','ws:','wss:')) else None)
    try:
        page.goto(path.resolve().as_uri(),wait_until="domcontentloaded",timeout=90000)
        for i,s in enumerate(manifest['scenes']):
            if i:
                page.select_option("#scenes",value=s['id'],timeout=5000)
            page.wait_for_function("id=>window.campusQA?.ready && campusQA.info().scene===id",arg=s['id'],timeout=65000)
            page.wait_for_timeout(175)
            result=page.evaluate("campusQA.info()")
            print(result['scene'],result['triangles'],result['calls'],result['missing'],flush=True)
            assert result['triangles']>0 and result['calls']>0 and result['assets']==len(s['assets'])
            results.append(result)
            page.screenshot(path=str(out/(str(i)+s['id']+'.png')))
            if i<4:
                page.click('#index')
                page.locator('#placeList button').first.click()
                assert page.locator('#assetTitle').inner_text()==s['assets'][0]['name']
                page.click('#close')
                page.click('#walk')
                assert page.evaluate('campusQA.info().mode')=='walk'
                page.click('#sky')
                assert page.evaluate('campusQA.info().mode')=='sky'
                page.click('#clay')
                assert page.evaluate('campusQA.info().white')
                page.click('#pbr')
                page.click('#home')
                for quality in ['soft','fast','detail']:
                    if not page.locator('#quality').is_disabled():
                        page.select_option('#quality',value=quality)
                        assert page.evaluate('campusQA.info().quality')==quality
    finally:
        print('ip',page.evaluate('location.protocol'),'status',page.locator('#loadText').inner_text(),page.locator('#loadHint').inner_text()[:350])
        print('Errors:',errors[:5],'warnings',warnings[:4],'external',external)
        report={'file':src.name,'size_bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'browser':'Chrome '+browser.version,'offline':True,'protocol':'file:','errors':errors,'warnings':warnings[:3],'external_requests':external,'scenes':results}
        (root/'review/offline.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        browser.close()
    assert len(results)==len(manifest["scenes"]) and not errors and not external
