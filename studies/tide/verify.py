from playwright.sync_api import sync_playwright
from pathlib import Path
import os, json,shutil,hashlib
root=Path(__file__).parent.resolve()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("chromium"),args=['--disable-gpu','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':1280,'height':720},reduced_motion='reduce')
 url=(root/'Tide.html').as_uri()
 page.goto(url)
 page.wait_for_function("window.trace")
 assert page.locator('h1').inner_text()=='Tide'
 page.screenshot(path=str(root/'Tide-wide.jpg'),quality=94)
 result={}
 for w,h in [(1280,720),(390,844),(320,568)]:
  page.set_viewport_size({'width':w,'height':h})
  x=page.evaluate("""()=>{resize();const s=trace.seek(120,3);let bs=[...document.querySelectorAll('footer button,header button')].map(e=>e.getBoundingClientRect().toJSON());return {bs,s,overflow:document.documentElement.scrollWidth-innerWidth,count:document.querySelector('#count').innerText}}""")
  assert x['count']=='04 / 04' and not x['overflow']
  for btn in x['bs']:
   assert btn['width']>=44 and btn['height']>=44 and btn['x']>=0 and btn['right']<=w
  assert x['bs'][3]['right']<=x['bs'][4]['x']
  result[w]=x
  if w<720:page.screenshot(path=str(root/f'Tide-{w}.jpg'),quality=95)
  print(w,flush=True)
 page.locator('nav button').last.focus()
 for key,expected in [('ArrowRight','Phase'),('ArrowLeft','Tide'),('ArrowLeft','Drift'),('ArrowLeft','Fold')]:
  page.keyboard.press(key)
  assert page.locator('h1').inner_text()==expected
 page.goto(url+'?record=1&frame=120')
 page.wait_for_function('window.trace')
 assert page.locator('h1').inner_text()=='Fold'
 page.evaluate("document.activeElement.blur()")
 hashes={}
 for f in range(89,97):
  state=page.evaluate('f=>trace.seek(f,3)',f)
  assert state['study']=='Tide' and state['hold']==(90<=f<=95)
  if state['hold']:assert [state['x'],state['y']]==state['baseline']
  hashes[f]=hashlib.sha256(page.screenshot()).hexdigest()
 assert len(set(hashes[i] for i in range(90,96)))==1 and hashes[89]!=hashes[90]!=hashes[96]
 result.update(held_320px=hashes,keyboard=True,query=True)
 (root/'verification.json').write_text(json.dumps(result,indent=2))
 print('pass',hashes[90])
 b.close()
