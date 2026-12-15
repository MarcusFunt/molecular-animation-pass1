from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import quote
import json
P=Path(r'D:\projects\molecular-animation\pass1')
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
  args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1280,'height':800})
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 url='http://127.0.0.1:3035/builder?preview=1&session-url='+quote('http://127.0.0.1:3036/pass1-ubiquitin.mvstory',safe='')
 p.goto(url,wait_until='domcontentloaded',timeout=180000)
 p.locator('iframe').wait_for(timeout=90000);p.wait_for_timeout(12000)
 frame=next(f for f in p.frames if f!=p.main_frame and f.url.startswith('blob:'))
 print('FRAME',frame.url,'TEXT',frame.locator('body').inner_text()[:2500],flush=True)
 print('CONTROLS',frame.locator('button').evaluate_all("(es)=>es.map(e=>({text:e.innerText,title:e.title,outer:e.outerHTML.slice(0,200)}))")[:25],flush=True)
 assert 'Experimental structure 1UBQ' in frame.locator('body').inner_text()
 p.screenshot(path=str(P/'reports'/'molstories-first.png'))
 out=P/'renders'/'molstories_viewer';out.mkdir(exist_ok=True)
 p.screenshot(path=str(out/'frame_0001.png'))
 frame.get_by_text('Next',exact=True).click(timeout=15000)
 for i in range(2,25):
  p.wait_for_timeout(70);p.screenshot(path=str(out/f'frame_{i:04d}.png'))
 frame.get_by_text('A closer view of the same deposited structure.',exact=True).wait_for(timeout=20000)
 p.screenshot(path=str(P/'reports'/'molstories-second.png'))
 (P/'reports'/'molstories-viewer-result.json').write_text(json.dumps({'scenes':2,'advanced':True,'errors':errors},indent=2))
 print('PASS: advanced to second scene',flush=True)
 b.close()
