import importlib.util
import unittest

SCIENCE = bool(importlib.util.find_spec("numpy") and importlib.util.find_spec("scipy"))
if SCIENCE:
    from bioadk.shot_preparation import controller, dimer_linkage, transform
    from bioadk.shot_validation import mechanism_screens


@unittest.skipUnless(SCIENCE,"scientific Python dependencies are required")
class ScientificScreenTests(unittest.TestCase):
    def test_myosin_linkage_and_head_clearance(self):
        lead = {"id":"lead_motor", "coordinates_angstrom":[[0,0,60],[0,0,100]],
                "controller_id":None,"source_id":"pdb:test","source_sha256":"test",
                "label_asym_id":"A","author_asym_id":"A"}
        trail = {**lead,"id":"trail_motor","coordinates_angstrom":[[300,0,60],[300,0,100]]}
        track = {"id":"actin_track","coordinates_angstrom":[[0,0,0],[300,0,0]],"controller_id":None}
        spec = {"id":"myosin-v","frame_start":1,"frame_end":2,"controllers":{},
                "objects":[lead,trail,track]}
        linkage = dimer_linkage(spec)
        objects = {o["id"]:o for o in (*spec["objects"],linkage)}
        checks = mechanism_screens(spec,objects,{})
        self.assertTrue(checks["head_clearance"]["passed"])
        self.assertTrue(checks["dimer_linkage"]["passed"])
        linkage["states"][0]["coordinates_angstrom"][3][2] += 10
        self.assertFalse(mechanism_screens(spec,objects,{})["dimer_linkage"]["passed"])
        trail["coordinates_angstrom"] = lead["coordinates_angstrom"]
        self.assertFalse(mechanism_screens(spec,objects,{})["head_clearance"]["passed"])

    def test_swapped_rotor_is_rejected(self):
        rotation = controller("rotation",4,1,
            [(0,{"rotor":transform()},{"rotor":True},"start"),
             (1,{"rotor":transform(r=[0,0,360])},{"rotor":True},"end")],
            {"rotor":[0,0,0]},"membrane")
        protons = controller("protons",4,1,
            [(0,{"ion":transform()},{"ion":False},"start"),
             (1,{"ion":transform([0,0,55])},{"ion":False},"end")],
            {"ion":[0,0,0]},"membrane")
        objects = {"rotor":{"label_asym_id":"D,E,F,G,H,I,J,K,L,M,Y","controller_id":"rotation"},
                   "stator":{"label_asym_id":"A,B,C","controller_id":None}}
        checks = mechanism_screens({"id":"atp-synthase"},objects,{"rotation":rotation,"protons":protons})
        self.assertTrue(all(x["passed"] for x in checks.values()))
        objects["rotor"]["label_asym_id"] = "A,B,C"
        checks = mechanism_screens({"id":"atp-synthase"},objects,{"rotation":rotation,"protons":protons})
        self.assertFalse(checks["rotor_stator_roles"]["passed"])

    def test_stationary_wrong_trna_is_rejected(self):
        start = {k:transform() for k in ("fmet","pro","mrna")}
        end = {k:transform([10,0,0]) for k in start}
        contacts = {k:True for k in start}
        ctrl = controller("translocate",4,1,[(0,start,contacts,"pre"),(1,end,contacts,"post")],
                          {k:[0,0,0] for k in start},"ribosome")
        objects = {k:{"label_asym_id":v} for k,v in {"fmet":"E","pro":"D","mrna":"JA"}.items()}
        checks = mechanism_screens({"id":"translation"},objects,{"translocate":ctrl})
        self.assertFalse(checks["pre_site_identities"]["passed"])
        objects["fmet"]["label_asym_id"] = "KA"
        self.assertTrue(mechanism_screens({"id":"translation"},objects,{"translocate":ctrl})
                        ["pre_site_identities"]["passed"])
        ctrl["phases"][-1]["components"]["fmet"]["to"] = transform()
        self.assertFalse(mechanism_screens({"id":"translation"},objects,{"translocate":ctrl})
                         ["translocation"]["passed"])

    def test_hidden_mitochondrial_guides_are_rejected(self):
        start = {k:transform() for k in ("out","in")}
        end = {"out":transform([0,0,-76]),"in":transform([0,0,76])}
        contacts = {k:False for k in start}
        ctrl = controller("flow",4,1,[(0,start,contacts,"start"),(1,end,contacts,"end")],
                          {k:[0,0,0] for k in start},"membrane")
        context = [{"id":"membrane","role":"schematic membrane"}]
        for name,component,z,dz in (("pump_0","out",38,-76),("pump_1","out",38,-76),
                                     ("pump_2","out",38,-76),("return","in",-38,76)):
            pos = [0,-105,z]
            context.extend([{"id":name+"_marker","position_angstrom":pos,"controller_id":"flow","component":component},
                            {"id":name+"_shaft","coordinates_angstrom":[pos,[0,-105,z+dz]]}])
        spec = {"id":"mitochondria","context":context}
        objects = {"structure":{"coordinates_angstrom":[[0,-83,0]]}}
        self.assertTrue(mechanism_screens(spec,objects,{"flow":ctrl})["visible_flow_guides"]["passed"])
        context[1]["position_angstrom"][1] = -70
        self.assertFalse(mechanism_screens(spec,objects,{"flow":ctrl})["visible_flow_guides"]["passed"])


if __name__=="__main__":
    unittest.main()
