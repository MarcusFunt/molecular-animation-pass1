from playwright.sync_api import sync_playwright
from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1280,'height':800})
 p.goto('https://simularium.allencell.org/viewer',wait_until='domcontentloaded',timeout=90000)
 p.get_by_role('button',name='Load model').click(timeout=60000)
 el=p.get_by_text('Simularium file',exact=True)
 print('ELEMENT',el.evaluate('(e)=>e.outerHTML'),flush=True)
 el.click();p.wait_for_timeout(3000)
 print('BODY',p.locator('body').inner_text()[:4000],flush=True)
 print('INPUTS',p.locator('input').evaluate_all("(es)=>es.map(e=>e.outerHTML.slice(0,400))"),flush=True)
 p.screenshot(path=str(P/'reports'/'simularium-after-menu.png'));b.close()
