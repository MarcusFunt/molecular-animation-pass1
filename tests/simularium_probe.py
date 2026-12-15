from playwright.sync_api import sync_playwright
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 page=browser.new_page(viewport={'width':1280,'height':800})
 page.goto('https://simularium.allencell.org/viewer',wait_until='domcontentloaded',timeout=90000)
 page.wait_for_timeout(15000)
 print('URL',page.url)
 print('TITLE',page.title())
 print('TEXT',page.locator('body').inner_text()[:10000])
 print('FILE INPUTS',page.locator('input[type=file]').count())
 page.screenshot(path=str(p/'reports'/'simularium-initial.png'))
 browser.close()
