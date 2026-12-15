"""Additional independent Pass 1 cases. No shared animation framework."""
import json, os, shutil, socket, subprocess, time, urllib.request
from pathlib import Path
from contextlib import contextmanager

def blender_executable():
    return Path(os.environ.get("PASS1_BLENDER", shutil.which("blender") or "blender"))

@contextmanager
def viewer_services(root, run, science):
    owned=[]
    env=os.environ.copy()
    env.update(NEXT_PUBLIC_OIDC_AUTHORITY="https://login.aai.lifescience-ri.eu/oidc",
        NEXT_PUBLIC_OIDC_CLIENT_ID="3963b643-f862-4578-868e-3ba3de08dd2d",
        NEXT_PUBLIC_API_BASE_URL="http://127.0.0.1:5000")
    def listening(port):
        with socket.socket() as s:
            s.settimeout(.5)
            return s.connect_ex(("127.0.0.1",port))==0
    try:
        app=root/"repositories"/"mol-view-stories"/"@mol-view-stories"/"webapp"
        services=[(3036,[science,"-u",root/"tests"/"fixture_server.py"],root),
            (3035,[shutil.which("node") or "node",app/"node_modules"/"next"/"dist"/"bin"/"next",
                   "dev","--hostname","127.0.0.1","--port","3035"],app)]
        for port,cmd,cwd in services:
            if listening(port):
                continue
            log=(run/"logs"/f"viewer-service-{port}.log").open("wb")
            p=subprocess.Popen([str(x) for x in cmd],cwd=str(cwd),env=env,stdout=log,
                stderr=subprocess.STDOUT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            owned.append((p,log))
            deadline=time.monotonic()+120
            while not listening(port):
                if p.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError(f"Viewer service {port} did not start; inspect its log")
                time.sleep(1)
        with urllib.request.urlopen("http://127.0.0.1:3036/1UBQ.pdb",timeout=10) as r:
            if r.read()!=(root/"assets"/"1UBQ.pdb").read_bytes():
                raise RuntimeError("Port 3036 is serving a different fixture")
        yield
    finally:
        for p,log in reversed(owned):
            if p.poll() is None:
                subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            log.close()

def profile_environment(root,profile):
    e=os.environ.copy();base=Path(os.environ.get("PASS1_PROFILE_ROOT",root/"software"/"profiles"))/profile
    for key,sub in [("BLENDER_USER_RESOURCES",""),("BLENDER_USER_CONFIG","config"),
        ("BLENDER_USER_SCRIPTS","scripts"),("BLENDER_USER_EXTENSIONS","extensions"),
        ("BLENDER_USER_DATAFILES","datafiles")]:
        e[key]=str(base/sub) if sub else str(base)
    return e

def run_extended(root, run, step, blender, python, images, encode):
    tests=root/"tests"; envs=Path(os.environ.get("PASS1_ENV_ROOT",root/"environments"))
    science=envs/"science"/"Scripts"/"python.exe"
    def animation(name, script, folder, count=24, profile="molecularnodes", outputs=(), timeout=300):
        r=blender(name,script,profile,outputs=outputs,timeout=timeout)
        if r["status"]=="passed":
            try:
                r["validation"]=images(root/"renders"/folder,count)
                encode(name,root/"renders"/folder,count)
            except Exception as e:
                r.update(status="failed",error=str(e))
        return r
    python("fixture_inventory","science","fixture_inventory.py",[root/"reports"/"fixture-inventory.json"])
    python("f03_prepare","science","prepare_f03.py",[root/"assets"/"f03_24.dcd",root/"reports"/"f03-mapping.json"])
    python("chignolin_probe","science","folding_probe.py",[root/"reports"/"chignolin-probe.json"],timeout=600)
    python("chignolin_segment","science","folding_segment.py",[root/"reports"/"chignolin-segment.json"])
    python("folding_geometry_check","science","folding_geometry_check.py",
        [root/"reports"/"folding-geometry-check.json"])
    python("trajectory_csv","science","trajectory_csv.py",
        [root/"reports"/"trajectory-analysis.csv",root/"reports"/"trajectory-csv-check.json"])
    python("adk_covalent_screen","science","adk_covalent_screen.py",
        [root/"reports"/"adk-covalent-screen.json"])
    python("lossless_encode","science","lossless_encode.py",
        [root/"reports"/"lossless-encode.json",root/"renders"/"workbench_lossless.mkv"])
    python("adk_geometry_screen","science","adk_full_metrics.py",[root/"reports"/"adk-full-metrics.json"])
    r=python("adk_relaxed_prepare","science","adk_relaxed_morph.py",
        [root/"assets"/"adk_relaxed_ca.pdb",root/"assets"/"adk_relaxed_heavy.npz",
         root/"reports"/"adk-relaxed-metrics.json"],timeout=1800)
    python("adk_relaxed_validate","science","adk_relaxed_validate.py",
        [root/"reports"/"adk-relaxed-validation.json"])
    if r["status"]=="passed":
        animation("adk_relaxed_motion","adk_relaxed_render.py","adk_relaxed",
            outputs=[tests/"adk_relaxed_mn.blend"])
    animation("adk_deposited_md","f03_trajectory_mn.py","f03_trajectory",
        outputs=[tests/"f03_trajectory.blend"])
    animation("chignolin_folding","folding_render.py","chignolin_folding",
        outputs=[tests/"chignolin_folding.blend"])
    r=blender("fixture_scale","fixture_render.py",outputs=[tests/"F04.blend",tests/"F05.blend",
        root/"reports"/"F04-render.json",root/"reports"/"F05-render.json"])
    if r["status"]=="passed":
        try:
            r["validation"]=images(root/"renders"/"F04",24)
            encode("F04_illustrative",root/"renders"/"F04",24)
        except Exception as e: r.update(status="failed",error=str(e))
    blender("gala_annotated","gala_annotation.py","gala",
        outputs=[root/"renders"/"gala_annotated.png",tests/"gala_annotated.blend"])
    blender("gala_membrane","gala_membrane.py","gala",
        outputs=[root/"renders"/"gala_membrane.png",root/"tests"/"gala_membrane.blend",
                 root/"reports"/"gala-membrane.json"],timeout=600)
    python("simularium_conversion","simularium","simularium_generate.py",
        [root/"assets"/"simularium_synthetic.simularium"])
    r=python("simularium_viewer","webcheck","simularium_viewer.py",
        [root/"reports"/"simularium-viewer-status.json"],timeout=360)
    if r["status"]=="passed":
        try:
            r["validation"]=images(root/"renders"/"simularium_viewer",24)
            encode("simularium_viewer",root/"renders"/"simularium_viewer",24)
        except Exception as e:r.update(status="failed",error=str(e))
    r=step("molstories_author",[shutil.which("node") or "node",tests/"make_story.cjs"],
        outputs=[root/"assets"/"pass1-ubiquitin.mvstory"])
    if r["status"]=="passed":
        try:
            with viewer_services(root,run,science):
                r=python("molstories_viewer","webcheck","molstories_viewer.py",
                    [root/"reports"/"molstories-viewer-result.json"],timeout=360)
            if r["status"]=="passed":
                r["validation"]=images(root/"renders"/"molstories_viewer",24)
                encode("molstories_viewer",root/"renders"/"molstories_viewer",24)
        except Exception as e:r.update(status="failed",error=str(e))
    chx=list((root/"software"/"chimerax").rglob("ChimeraX.exe"))
    if chx:
        step("chimerax_alignment",[chx[0],"--nogui","--exit","--script",tests/"chimerax_alignment.py"],
            outputs=[root/"reports"/"chimerax-alignment.json",tests/"chimerax-aligned.cxs"],timeout=240)
        python("chimerax_comparison_image","science","chimerax_comparison_image.py",
            [root/"renders"/"chimerax-aligned.png"])
    else:
        step("chimerax_alignment",[root/"software"/"chimerax"/"ChimeraX.exe"],timeout=30)
    e=os.environ.copy();e.update(BLENDER=str(root.parent.parent/"not-used"),PYTHONUTF8="1")
    e["BLENDER"]=str(blender_executable())
    repo=root/"repositories"/"Molecular_Animation"; pipe=[science,repo/"pipeline.py"]
    step("amadeus_doctor",pipe+["doctor"],cwd=repo,env=e,timeout=180)
    step("amadeus_smoke",pipe+["smoke","channelrhodopsin"],cwd=repo,env=e,timeout=600)
    step("amadeus_lint",pipe+["lint","examples/channelrhodopsin"],cwd=repo,env=e,timeout=120)
    r=step("amadeus_build",pipe+["build","channelrhodopsin"],cwd=repo,env=e,timeout=600,
        outputs=[repo/"renders"/"channelrhodopsin"/"build-result.json"])
    if r["status"]=="passed":
        base=repo/"renders"/"channelrhodopsin"
        previous=set(base.glob("preview-*"))
        r=step("amadeus_preview",pipe+["preview","channelrhodopsin","--frames","1-24",
            "--step","1","--percent","25","--samples","16"],cwd=repo,env=e,
            inputs=[base/"build-result.json"],timeout=600)
        new=[p for p in base.glob("preview-*") if p.is_dir() and p not in previous]
        if not new and r["status"]=="passed":
            import re
            match=re.search(r"preview-\d{2}",Path(r["log"]).read_text(encoding="utf-8",errors="replace"))
            if match: new=[base/match.group()]
        if r["status"]=="passed" and len(new)==1 and new[0].is_dir():
            folder=new[0]
            step("amadeus_motion",pipe+["motion",folder],cwd=repo,env=e,inputs=[folder],timeout=120)
            take=next((f"take-{i:02d}" for i in range(99,-1,-1) if not (base/f"take-{i:02d}").exists()),None)
            if take:
                step("amadeus_render",pipe+["render","channelrhodopsin","--take",take,"--frames","1-24",
                    "--step","1","--percent","25","--samples","16"],cwd=repo,env=e,
                    inputs=[base/"build-result.json"],timeout=600)
            seq=run/"amadeus-frames";seq.mkdir(exist_ok=True)
            files=sorted(folder.glob("*.png"))
            if len(files)!=24: raise ValueError(f"Expected 24 Amadeus frames, found {len(files)}")
            for i,f in enumerate(files,1):shutil.copy2(f,seq/f"frame_{i:04d}.png")
            images(seq,24);encode("amadeus_channelrhodopsin",seq,24)
        else:
            r.update(status="failed",error="Preview directory missing or ambiguous")
    pack=envs/"cellpack"/"Scripts"/"pack.exe"; repo=root/"repositories"/"cellpack"
    step("cellpack_spheres",[pack,"-r","examples/recipes/v2/spheres_in_a_box.json"],cwd=repo,
        outputs=[repo/"out"/"spheres_in_a_box"/"spheresSST"/"results_spheres_in_a_box_default_1.0.0_seed_0.simularium"],timeout=240)
    python("cellpack_geometry_check","science","cellpack_geometry_check.py",
        [root/"reports"/"cellpack-geometry.json"])
    blender("cycles_exr_review","exr_review.py",outputs=[
        root/"renders"/"molecular_benchmark"/"CYCLES_review"/"frame_0001.png",
        root/"renders"/"molecular_benchmark"/"CYCLES_review"/"frame_0002.png",
        root/"renders"/"molecular_benchmark"/"CYCLES_review"/"frame_0003.png"])
    for mode,profile in [("inventory","molecularnodes"),("rotation","molecularnodes"),("domains","proteinblender")]:
        out=root/"reports"/f"saved-scene-{mode}.json"
        step("saved_scene_"+mode,[blender_executable(),
             "-b","--python-exit-code","1","--python",tests/"verify_saved_scene.py","--",mode],
             env=profile_environment(root,profile),
             outputs=[out],timeout=180)
    blender("databpy_reopen","databpy_reopen.py",outputs=[
        root/"renders"/"databpy_diagnostic.png",root/"reports"/"databpy-reopen.json"])
    r=blender("production_segment","production_segment.py",
        outputs=[root/"benchmarks"/"molecular-production-segment.json",
                 root/"renders"/"molecular_production_segment"/"CYCLES"/"frame_0024.exr"],timeout=1200)
    if r["status"]=="passed":
        q=blender("production_segment_review","production_segment_review.py",outputs=[
            root/"renders"/"molecular_production_segment"/"CYCLES_review"/"frame_0024.png"],timeout=600)
        if q["status"]=="passed":
            try:
                folder=root/"renders"/"molecular_production_segment"/"CYCLES_review"
                images(folder,24);encode("benchmark_cycles",folder,24)
            except Exception as e:q.update(status="failed",error=str(e))
    blender("large_molecular_benchmark","large_molecular_benchmark.py",
        outputs=[root/"benchmarks"/"large-molecular-benchmark.json"],timeout=1200)
    step("pytest_utilities",[science,"-m","pytest","-q",tests/"test_pass1_utilities.py",
        "--junitxml="+str(root/"reports"/"pytest-pass1.xml")],
        outputs=[root/"reports"/"pytest-pass1.xml"],timeout=180)
    # ProteinMotion-specific challenge tests use its independent renderer.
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
    # Exercise the upstream Amadeus math and Blender mesh helpers independently.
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
    step("video_audit",[science,tests/"video_audit.py",run],
        outputs=[root/"reports"/"video-audit.json"],timeout=900)
    # Preserve pinned installation and license records. Update them only in a separate review.
    python("visual_review_montage","science","review_montage.py",
        [root/"reports"/"visual_review"/"folding.png"],timeout=300)
    python("visual_contact_sheets","science","review_sheets.py",
        [root/"reports"/"frame-review-metrics.json"],timeout=300)
