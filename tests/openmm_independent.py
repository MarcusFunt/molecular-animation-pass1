from openmm import app, unit, VerletIntegrator, Platform
import openmm as mm
import json, math
from pathlib import Path
out=Path(str(Path(__file__).resolve().parents[1] / 'reports/openmm-test.json'))
system=mm.System()
for _ in range(2): system.addParticle(12.0)
bond=mm.HarmonicBondForce(); bond.addBond(0,1,0.15,1000); system.addForce(bond)
integrator=VerletIntegrator(0.001)
available=[Platform.getPlatform(i).getName() for i in range(Platform.getNumPlatforms())]
platform=Platform.getPlatformByName('CPU' if 'CPU' in available else 'Reference')
ctx=mm.Context(system,integrator,platform)
ctx.setPositions([[0,0,0],[0.2,0,0]]*unit.nanometer)
a=ctx.getState(getPositions=True,getEnergy=True)
integrator.step(100)
b=ctx.getState(getPositions=True,getEnergy=True)
p=b.getPositions(asNumpy=True).value_in_unit(unit.nanometer).tolist()
e=b.getPotentialEnergy().value_in_unit(unit.kilojoules_per_mole)
assert math.isfinite(e)
report={'available_platforms':available,'selected_platform':ctx.getPlatform().getName(),'steps':100,'potential_energy_kj_mol':e,'initial_positions_nm':a.getPositions(asNumpy=True).value_in_unit(unit.nanometer).tolist(),'final_positions_nm':p,'limitation':'synthetic harmonic bond, not force-field validation or molecular folding'}
out.write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
