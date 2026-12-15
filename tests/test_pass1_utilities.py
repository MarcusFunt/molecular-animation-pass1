"""Independent acceptance tests for Pass 1 configuration and numeric checks."""
from pathlib import Path
import numpy as np
import pytest,yaml
from pydantic import BaseModel,Field,ValidationError
from PIL import Image
P=Path(__file__).resolve().parents[1]
class RenderConfig(BaseModel):
    fps:int=Field(ge=1,le=120)
    frames:int=Field(ge=2)
    width:int=Field(ge=2,multiple_of=2)
    height:int=Field(ge=2,multiple_of=2)
@pytest.mark.parametrize('bad',[{'fps':0},{'frames':1},{'width':3},{'height':0}])
def test_invalid_config(bad):
    args=dict(fps=24,frames=24,width=640,height=360);args.update(bad)
    with pytest.raises(ValidationError):RenderConfig(**args)
def test_valid_yaml_config():
    obj=yaml.safe_load('fps: 24\nframes: 24\nwidth: 640\nheight: 360')
    assert RenderConfig(**obj).frames==24
def test_rigid_alignment():
    x=np.array([[0.,0.,0.],[1,0,0],[0,2,0],[0,0,3]])
    R=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
    y=x@R+[4,5,6];a=x-x.mean(0);b=y-y.mean(0)
    u,_,v=np.linalg.svd(a.T@b);d=np.eye(3);d[-1,-1]=np.linalg.det(u@v)
    assert np.max(abs(a@u@d@v-b))<1e-5
def test_image_sequence():
    files=[P/'renders/workbench'/f'frame_{i:04d}.png' for i in range(1,25)]
    for f in files:
        with Image.open(f) as im:assert im.size==(640,360);im.verify()
def test_fixture_checksums():
    import csv,hashlib
    with (P/'manifests/fixture-sha256.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    assert rows
    for row in rows:
        assert row['Algorithm']=='SHA256'
        assert hashlib.sha256((P / row['Path']).read_bytes()).hexdigest().upper()==row['Hash']
