"""Offline responsive, keyboard and timing checks. Use CHROME to select a local browser."""
from pathlib import Path
import os, time, json, shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME") or shutil.which('chromium'),args=['--disable-gpu','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':390,'height':844},reduced_motion="reduce")
    issues=[]
    page.on('pageerror',lambda e: issues.append(str(e)))
    page.goto((ROOT/'Trace.html').as_uri())
    page.wait_for_function("window.trace")
    assert page.locator('#pause').get_attribute('aria-pressed')=='true'
    page.locator('nav button').first.focus()
    page.keyboard.press("ArrowRight")
    assert page.locator('h1').inner_text()=='Fold'
    page.keyboard.press("ArrowLeft")
    page.locator('#info').click()
    assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape')
    assert not page.locator('dialog').is_visible()
    results={}
    for w,h in [(390,844),(568,320),(320,568),(1280,720)]:
        page.set_viewport_size({'width':w,'height':h})
        out=page.evaluate("""() => {
            resize()
            const t=performance.now()
            const frames=[89,90,95,96,120].map(f=>trace.seek(f))
            const rect = e => {let {x,y,width,height}=e.getBoundingClientRect();return {x,y,width,height}}
            return {frames, buttons:[...document.querySelectorAll('header button,footer button')].map(rect),
                title:rect(document.querySelector('h1')),smallType:getComputedStyle(document.querySelector('aside')).fontSize,ms:(performance.now()-t)/5}
        }""")
        assert out['frames'][1]['hold'] and out['frames'][2]['hold']
        assert out['frames'][1]['baseline']==out['frames'][4]['baseline']
        assert all(t['width']>=44 and t['height']>=44 and t['x']>=0 and t['x']+t['width']<=w+0.01 and t['y']+t['height']<=h for t in out['buttons']),out
        assert out['title']['x']>=0 and out['title']['x']+out['title']['width']<=w
        assert float(out['smallType'].strip('px'))>=12
        if w in (390,568):
            page.screenshot(path=str(ROOT/f'Trace-{w}.png'))
        results[f'{w}x{h}']=out
        print(w,out['ms'],flush=True)
    assert not issues,issues
    (ROOT/'responsive.json').write_text(json.dumps(dict(keyboard=True,dialog=True,reduced_motion=True,viewports=results),indent=2))
    b.close()
