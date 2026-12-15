"""Generate and round-trip a synthetic 24-step trajectory, then exercise the viewer."""
from pathlib import Path
import numpy as np, json, base64, time
from simulariumio.data_objects import AgentData,DisplayData,MetaData,TrajectoryData,UnitData
from simulariumio.constants import DISPLAY_TYPE
from simulariumio.writers import JsonWriter
from playwright.sync_api import sync_playwright
P=Path(r'D:\projects\molecular-animation\pass1')
n=24
pos=np.zeros((n,3,3))
for f in range(n):
    pos[f,0]=[-10+20*f/(n-1),0,0]
    pos[f,1]=[0,4,0]
    pos[f,2]=[0,-4,0]
a=AgentData(times=np.arange(n,dtype=float),n_agents=np.full(n,3),
 viz_types=np.full((n,3),1000.),unique_ids=np.tile(np.arange(3),(n,1)),
 types=[['moving','fixed','fixed'] for _ in range(n)],positions=pos,radii=np.ones((n,3))*1.5,
 display_data={'moving':DisplayData('moving',DISPLAY_TYPE.SPHERE,color='#00ccff'),
               'fixed':DisplayData('fixed',DISPLAY_TYPE.SPHERE,color='#ff9955')})
t=TrajectoryData(MetaData(box_size=np.array([40.,40.,40.]),trajectory_title='Pass 1 synthetic motion'),
                 a,time_units=UnitData('s'),spatial_units=UnitData('nm'))
target=P/'assets'/'simularium_synthetic'
JsonWriter.save(t,str(target),True)
file=target.with_suffix('.simularium')
data=json.loads(file.read_text())
assert len(data['spatialData']['bundleData'])==24
report={'frames':24,'first_position':pos[0,0].tolist(),'last_position':pos[-1,0].tolist(),
        'conversion':'passed','viewer':'not verified'}
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
      args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    page=browser.new_page(viewport={'width':1280,'height':800})
    page.goto('https://simularium.allencell.org/viewer',wait_until='domcontentloaded',timeout=90000)
    page.wait_for_timeout(12000)
    got=page.get_by_text('GOT IT',exact=True)
    if got.count(): got.first.click()
    b64=base64.b64encode(file.read_bytes()).decode()
    page.evaluate("""b64 => {
      const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
      const dt=new DataTransfer();dt.items.add(new File([bytes],'simularium_synthetic.simularium',{type:'application/json'}));
      for(const type of ['dragenter','dragover','drop'])
        document.body.dispatchEvent(new DragEvent(type,{bubbles:true,cancelable:true,dataTransfer:dt}));
    }""",b64)
    page.wait_for_timeout(15000)
    print('BODY',page.locator('body').inner_text()[:6000],flush=True)
    print('BUTTONS',page.locator('button').evaluate_all("(els)=>els.map(e=>({text:e.innerText,title:e.title,aria:e.getAttribute('aria-label')}))"),flush=True)
    print('INPUTS',page.locator('input').evaluate_all("(els)=>els.map(e=>({type:e.type,value:e.value,aria:e.getAttribute('aria-label')}))"),flush=True)
    page.screenshot(path=str(P/'reports'/'simularium-loaded.png'))
    (P/'reports'/'simularium-viewer-probe.json').write_text(json.dumps(report,indent=2))
    browser.close()
