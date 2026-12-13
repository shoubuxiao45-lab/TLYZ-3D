"""Build Tongling.html as an entirely local, self-contained desktop viewer.

Run Python 3.10+ scripts/standalone.py after the GLBs and viewer manifest exist.
Only the standard library is required. Browser requirements: WebGL 2 and
import maps. Modern Edge/Chrome support both. --raw avoids DecompressionStream.
No files in viewer/, export/ or data/ are changed.
"""
from __future__ import annotations
import argparse
import base64
import gzip
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / 'viewer'
ENTRY = VIEWER / 'main.js'
METADATA = ROOT / 'data/metadata/viewer.json'
OUT = ROOT / 'Tongling.html'

# Compress binary GLBs separately. Decoding only starts on first selection
# and each object URL is reused when returning to a previous scene.
RUNTIME = r"""
const offlineManifest = JSON.parse(document.getElementById('lh-config').textContent);
const offlineUrls = new Map();
async function offlineModel(file) {
  if(offlineUrls.has(file)) return offlineUrls.get(file);
  const idx=offlineManifest.scenes.findIndex(s=>s.file===file);
  const item=document.getElementById('lh-glb-'+idx);
  if(!item) throw Error('单文件中未包含所选场景。');
  const payload=item.textContent;
  const bytes=Uint8Array.fromBase64 ? Uint8Array.fromBase64(payload) : (()=>{
    const s=atob(payload), a=new Uint8Array(s.length);
    for(let i=0;i<s.length;i++) a[i]=s.charCodeAt(i);
    return a;
  })();
  let glb=new Blob([bytes], {type:'model/gltf-binary'});
  if(item.dataset.compression==='gzip') {
    if(!('DecompressionStream' in globalThis)) throw Error('请使用新版 Edge 或 Chrome 打开此文件。');
    const stream=glb.stream().pipeThrough(new DecompressionStream('gzip'));
    glb=new Blob([await new Response(stream).arrayBuffer()], {type:'model/gltf-binary'});
  }
  if(glb.size!==Number(item.dataset.bytes)) throw Error('内嵌模型文件不完整，请重新获取 HTML。');
  const url=URL.createObjectURL(glb);
  offlineUrls.set(file,url);
  item.remove();
  return url;
}
"""

# Prevent outbound resource fetches, even if a future asset contains a remote
# dependency. The UI's user-initiated attribution/reference links still work.
CSP = """<meta http-equiv="x-dns-prefetch-control" content="off">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' data:; style-src 'unsafe-inline'; connect-src blob: data:; img-src blob: data:; worker-src blob:; base-uri 'none'; form-action 'none'">"""


def txt(path):
    return path.read_text(encoding='utf-8-sig')


def compact(x):
    return json.dumps(x, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')


def b64(raw):
    return base64.b64encode(raw).decode('ascii')


def sub_one(source, pattern, replacement):
    changed,count=re.subn(pattern, lambda m:replacement, source, flags=re.S)
    if count!=1:
        raise ValueError(f'Viewer format changed (expected 1 substitution, found {count}): {pattern}')
    return changed


def web_entry(source):
    source=sub_one(source,r"""await\s+fetch\(\s*['"]\.\./data/metadata/viewer\.json['"]\s*(?:,\s*\{[^{}]*\}\s*)?\)""",
                   """new Response(JSON.stringify(offlineManifest))""")
    source=sub_one(source,r"""\.loadAsync\(\s*next\.file\s*,""",
                   """.loadAsync(await offlineModel(next.file),""")
    source=source.replace('请检查本地服务、模型文件及 WebGL 2 支持。','请检查文件完整性及浏览器 WebGL 2 支持。')
    return RUNTIME+source


def module_map():
    """Keep native ES modules. data: modules need bare imports, not relative ones."""
    alias={'three':'lh/vendor/three.module.min.js'}
    modules={}
    for path in sorted(VIEWER.rglob('*.js')):
        key='lh/'+path.relative_to(VIEWER).as_posix()
        js=txt(path)
        if path==ENTRY:js=web_entry(js)
        def rewrite(m):
            value=m.group(2)
            if value.startswith('.'):
                dependency=(path.parent/value).resolve()
                if not dependency.is_file():
                    raise FileNotFoundError(f'Missing module {path.name}: {value}')
                value='lh/'+dependency.relative_to(VIEWER).as_posix()
            elif value in alias:
                value=alias[value]
            return m.group(1)+value+m.group(3)
        # Rewrite static import/export paths, including the minified Three build.
        js=re.sub(r"""(\bfrom\s*['"])([^'"]+)(['"])""",rewrite,js)
        js=re.sub(r"""(\bimport\s*['"])(\.[^'"]+)(['"])""",rewrite,js)
        modules[key]='data:text/javascript;charset=utf-8;base64,'+b64(js.encode())
    for name in ['lh/main.js',*alias.values()]:
        if name not in modules:raise FileNotFoundError(name)
    return '<script type="importmap">'+compact({'imports':modules})+'</script>'


def payload(meta,raw):
    chunks=['<script type="application/json" id="lh-config">'+compact(meta)+'</script>']
    for i,s in enumerate(meta['scenes']):
        src=(VIEWER/s['file']).resolve()
        if not src.is_relative_to(ROOT/'export') or src.suffix.lower()!='.glb':
            raise ValueError(f'Unexpected model path {src}')
        binary=src.read_bytes()
        magic,version,total,n,tag=struct.unpack_from('<4sIII4s',binary)
        if magic!=b'glTF' or version!=2 or total!=len(binary) or tag!=b'JSON':
            raise ValueError(f'Invalid GLB: {src}')
        gltf=json.loads(binary[20:20+n])
        for item in gltf.get('buffers',[])+gltf.get('images',[]):
            if 'uri' in item and not item['uri'].startswith('data:'):
                raise ValueError(f'External dependency in {src.name}: {item["uri"]}')
        codec='none' if raw else 'gzip'
        packed=binary if raw else gzip.compress(binary,compresslevel=5,mtime=0)
        chunks.append(f'<script id="lh-glb-{i}" type="application/octet-stream" data-compression="{codec}" data-bytes="{len(binary)}">'+b64(packed)+'</script>')
        print(f'  {s["id"]}: {len(binary):,} bytes -> {len(packed):,} bytes ({codec})')
    return '\n'.join(chunks)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',action='store_true',help='Skip model compression')
    opts=parser.parse_args()
    html=txt(VIEWER/'index.html')
    css=txt(VIEWER/'style.css')
    if re.search(r'@import\b|url\s*\(',css):
        raise ValueError('New CSS dependency found. Embed it before generating offline HTML.')
    html=sub_one(html,r'<meta charset="utf-8">','<meta charset="utf-8">\n  '+CSP)
    html=sub_one(html,r'<link rel="stylesheet" href="\./style\.css"\s*>','<style>'+css+'</style>')
    html=sub_one(html,r'<script type="importmap">.*?</script>',module_map())
    html=sub_one(html,r"""<script>\s*if\s*\(location.protocol\s*===\s*['"]file:['"]\).*?</script>""",'')
    manifest=json.loads(txt(METADATA))
    parts=payload(manifest,opts.raw)
    parts += '<script type="application/octet-stream" id="lh-sky">'+b64((ROOT/'assets/textures/daylight.hdr').read_bytes())+'</script>'
    entry="""<script type="module">
  import('lh/main.js').catch(err=>{
    document.querySelector('#loadText').textContent='暂时无法启动三维校园';
    document.querySelector('#loadHint').textContent='请使用新版 Edge 或 Chrome 打开文件。'+String(err).slice(0,120);
    console.error(err);
  });
  </script>"""
    html=sub_one(html,r'<script type="module" src="\./main\.js"></script>',
                 '<!--\n'+txt(VIEWER/'vendor'/'LICENSE')+'\n-->\n'+parts+'\n'+entry)
    if re.search(r'<script\b[^>]*\bsrc\s*=|<link\b[^>]*href=["\'](?:\.|https?:)',html,re.I):
        raise ValueError('External dependency in HTML')
    tmp=OUT.with_suffix('.html.tmp')
    tmp.write_text(html,encoding='utf-8',newline='\n')
    tmp.replace(OUT)
    print(f'{OUT.name} ({OUT.stat().st_size:,} bytes, {len(manifest["scenes"])} scenes)')


if __name__=='__main__':
    main()
