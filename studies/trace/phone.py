"""Make a contact sheet of actual 390×844 browser frames at the join."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, shutil
base=Path(__file__).resolve().parent
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'),args=['--disable-gpu','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':1234,'height':938})
    page.goto((base/'Trace.html').as_uri()+'?frame=120')
    page.wait_for_function('window.trace')
    page.evaluate("""() => {
      const proofs=[[72,'Drawing'],[90,'Hold · 90–95'],[120,'Interactive']]
      const plate=document.createElement('div')
      plate.style='position:fixed;inset:0;padding:16px;background:#15191d;display:flex;gap:16px;z-index:4'
      document.body.appendChild(plate)
      for(const [n,txt] of proofs){
        const block=document.createElement('div')
        const caption=document.createElement('div')
        caption.textContent='F'+String(n).padStart(3,'0')+'   /   '+txt
        caption.style='font:450 15px/28px Mono;color:#ddedff;padding:10px 0 18px;white-space:pre;letter-spacing:.015em;'
        block.appendChild(caption)
        const frame=document.createElement('iframe')
        frame.width='390';frame.height='844';frame.style='display:block;border:0';frame.src='Trace.html?frame='+n
        block.appendChild(frame);plate.appendChild(block)
      }
    }""")
    for frame in page.frames[1:]:
        frame.wait_for_function("window.trace")
    page.screenshot(path=str(base/'Trace-join.png'))
    b.close()
