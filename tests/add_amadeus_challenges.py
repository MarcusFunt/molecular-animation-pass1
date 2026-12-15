from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')
f=P/'tests/pass1_extended.py'
s=f.read_text(encoding='utf-8')
marker='    step("video_audit",'
assert s.count(marker)==1 and 'amadeus_challenges_prepare' not in s
addition='''    # Exercise the upstream Amadeus math and Blender mesh helpers independently.
    r=python("amadeus_challenges_prepare","science","amadeus_challenges_prepare.py",
        [root/"reports"/"amadeus-challenges.json"]+
        [root/"assets"/("amadeus_"+k+".npz") for k in ("hinge","morph","f03","cycle")],timeout=600)
    if r["status"]=="passed":
        r=blender("amadeus_challenges_render","amadeus_challenges_render.py",
            outputs=[tests/("amadeus_"+k+".blend") for k in ("hinge","morph","f03","cycle")],timeout=900)
        if r["status"]=="passed":
            for k,n in [("hinge",24),("morph",24),("f03",24),("cycle",96)]:
                try:
                    r["validation_"+k]=images(root/"renders"/("amadeus_"+k),n)
                    encode("amadeus_"+k,root/"renders"/("amadeus_"+k),n)
                except Exception as exc:
                    r.update(status="failed",error=str(exc))
'''
f.write_text(s.replace(marker,addition+marker),encoding='utf-8')
print('Added upstream Amadeus challenge tests')
