from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')
f=P/'tests/pass1_extended.py'
s=f.read_text(encoding='utf-8')
marker='    step("video_audit",'
assert s.count(marker)==1 and 'proteinmotion_f03_prepare' not in s
addition='''    # ProteinMotion-specific challenge tests use its independent renderer.
    prep=python("proteinmotion_f03_prepare","science","prepare_proteinmotion_f03.py",
        [root/"assets"/"f03_proteinmotion.pdb",root/"reports"/"proteinmotion-f03-source.json"])
    for label,script,ready in [
        ("proteinmotion_f03","proteinmotion_f03.py",prep["status"]=="passed"),
        ("proteinmotion_hinge","proteinmotion_hinge.py",True),
        ("proteinmotion_cycle","proteinmotion_cycle.py",True)]:
        if not ready:
            continue
        r=python(label,"proteinmotion",script,[root/"renders"/(label+".mp4")],
                 timeout=600,utf8=True)
        if r["status"]=="passed":
            shutil.copy2(root/"renders"/(label+".mp4"),run/"videos"/(label+".mp4"))
            step(label+"_decode",[shutil.which("ffmpeg") or "ffmpeg","-v","error","-i",
                run/"videos"/(label+".mp4"),"-f","null","-"],timeout=120)
'''
f.with_suffix('.py.pre-motion-challenges').write_text(s,encoding='utf-8')
f.write_text(s.replace(marker,addition+marker),encoding='utf-8')
print('Added independent ProteinMotion motion challenges')
