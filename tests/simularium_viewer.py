from pathlib import Path
import json,time
from playwright.sync_api import sync_playwright
P=Path(r'D:\projects\molecular-animation\pass1')
file=P/'assets'/'simularium_synthetic.simularium'
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
   args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1280,'height':800})
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('https://simularium.allencell.org/viewer',wait_until='domcontentloaded',timeout=90000)
 p.get_by_role('button',name='Load model').click(timeout=60000)
 p.get_by_text('Simularium file',exact=True).click()
 p.locator('input[type=file]').set_input_files(str(file))
 p.get_by_role('button',name='Load',exact=True).click(timeout=30000)
 p.wait_for_timeout(12000)
 print('BODY',p.locator('body').inner_text()[:3500],flush=True)
 print('BUTTONS',p.locator('button').evaluate_all("(es)=>es.map(e=>({text:e.innerText,title:e.title,aria:e.getAttribute('aria-label'),html:e.outerHTML.slice(0,250)}))")[:40],flush=True)
 print('INPUTS',p.locator('input').evaluate_all("(es)=>es.map(e=>({type:e.type,value:e.value,aria:e.getAttribute('aria-label')}))"),flush=True)
 p.screenshot(path=str(P/'reports'/'simularium-first.png'))
 print('ICON LABELS',p.locator('button').evaluate_all("(es)=>es.map(e=>({label:e.querySelector('[aria-label]')?.getAttribute('aria-label'),html:e.innerHTML.slice(0,350)})).filter(x=>x.html.includes('step-f')||x.html.includes('play'))"),flush=True)
 step=p.locator('button').filter(has=p.locator('[class*="step-forward"]'))
 if not step.count(): raise RuntimeError('No step-forward control')
 out=P/'renders'/'simularium_viewer';out.mkdir(exist_ok=True)
 p.screenshot(path=str(out/'frame_0001.png'))
 for i in range(23):
  step.first.click(timeout=10000);p.wait_for_timeout(150)
  p.screenshot(path=str(out/f'frame_{i+2:04d}.png'))
 p.screenshot(path=str(P/'reports'/'simularium-last.png'))
 print('LAST INPUTS',p.locator('input').evaluate_all("(es)=>es.filter(e=>e.type==='text').map(e=>e.value)"),flush=True)
 (P/'reports'/'simularium-viewer-status.json').write_text(json.dumps({'body':p.locator('body').inner_text()[:3500],'errors':errors,'steps_requested':23},indent=2))
 b.close()
