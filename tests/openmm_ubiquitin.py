from openmm import app, unit, LangevinMiddleIntegrator, Platform
import json
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
pdb=app.PDBFile(str(p/'assets'/'1UBQ.pdb'))
mod=app.Modeller(pdb.topology,pdb.positions)
forcefield=app.ForceField('amber14-all.xml','implicit/gbn2.xml')
mod.deleteWater()
mod.addHydrogens(forcefield)
system=forcefield.createSystem(mod.topology,nonbondedMethod=app.NoCutoff,constraints=app.HBonds)
sim=app.Simulation(mod.topology,system,LangevinMiddleIntegrator(300*unit.kelvin,1/unit.picosecond,0.002*unit.picoseconds),Platform.getPlatformByName('CUDA'))
sim.context.setPositions(mod.positions)
sim.minimizeEnergy(maxIterations=50)
sim.reporters.append(app.DCDReporter(str(p/'assets'/'1ubq_openmm_short.dcd'),10))
sim.step(100)
energy=sim.context.getState(getEnergy=True).getPotentialEnergy().value_in_unit(unit.kilojoules_per_mole)
with open(p/'assets'/'1ubq_openmm_topology.pdb','w') as f: app.PDBFile.writeFile(mod.topology,sim.context.getState(getPositions=True).getPositions(),f)
d={'platform':sim.context.getPlatform().getName(),'steps':100,'timestep_ps':0.002,'energy_kJ_mol':energy,'frames':10,'forcefield':'amber14-all.xml + implicit/gbn2.xml','meaning':'short test; not folding'}
(p/'reports'/'openmm-ubiquitin.json').write_text(json.dumps(d,indent=2));print(json.dumps(d))
