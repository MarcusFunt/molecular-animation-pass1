from pathlib import Path
import numpy as np,json
from simulariumio.data_objects import AgentData,DisplayData,MetaData,TrajectoryData,UnitData
from simulariumio.constants import DISPLAY_TYPE
from simulariumio.writers import JsonWriter
P=Path(r'D:\projects\molecular-animation\pass1')
n=24;pos=np.zeros((n,3,3))
for f in range(n):
    pos[f,0]=[-10+20*f/(n-1),0,0]
    pos[f,1]=[0,4,0];pos[f,2]=[0,-4,0]
a=AgentData(times=np.arange(n,dtype=float),n_agents=np.full(n,3),
 viz_types=np.full((n,3),1000.),unique_ids=np.tile(np.arange(3),(n,1)),
 types=[['moving','fixed','fixed'] for _ in range(n)],positions=pos,radii=np.ones((n,3))*1.5,
 display_data={'moving':DisplayData('moving',DISPLAY_TYPE.SPHERE,color='#00ccff'),
               'fixed':DisplayData('fixed',DISPLAY_TYPE.SPHERE,color='#ff9955')})
t=TrajectoryData(MetaData(box_size=np.array([40.,40.,40.]),trajectory_title='Pass 1 synthetic motion'),
                 a,time_units=UnitData('s'),spatial_units=UnitData('nm'))
target=P/'assets'/'simularium_synthetic'
JsonWriter.save(t,str(target),True)
data=json.loads(target.with_suffix('.simularium').read_text())
assert len(data['spatialData']['bundleData'])==24
print('PASS: 24-step synthetic trajectory')
