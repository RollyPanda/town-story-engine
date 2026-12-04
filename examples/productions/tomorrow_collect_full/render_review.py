"""Render the selected shots at the Fish Audio beat timings."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

clip=Path(__file__).resolve().parent
root=clip.parents[2]
runtime=Path(os.environ.get("TOWN_RUNTIME_DIR", root.parent/".town-story-runtime"))
sys.path.insert(0,str(root/"bounce/tools"))
import foley
import grade
import post

spec=importlib.util.spec_from_file_location("tomorrow_story",clip/"story.py")
story=importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
fps=story.FPS
timing=json.loads((clip/"timings.json").read_text())
plan=json.loads((clip/"plan.json").read_text())
cuts=[0]
index=0
for beat in plan["beats"][:-1]:
    index+=len(beat["text"].split())
    cuts.append(round(fps*timing["times"][index][0]))
cuts.append(round(fps*timing["duration"]))
assert all(end>start for start,end in zip(cuts,cuts[1:]))
renderer=root/"bounce/render/blender_render.py"
launcher=runtime/"blender-headless"


def bake_scene(i):
    sampling_rate=fps*8
    baked=story.build(i).bake(sampling_rate)
    source=baked["frames"]
    size=cuts[i+1]-cuts[i]
    factor=(size/fps)/(len(source)/sampling_rate)
    baked["fps"]=fps
    baked["frames"]=[
        dict(source[min(len(source)-1, round(j*len(source)/size))],t=j/fps) for j in range(size)
    ]
    for prop in baked["props"]:
        for key in ("path","vis"):
            if key in prop:
                prop[key]=[[t*factor,*values] for t,*values in prop[key]]
        if "show" in prop:
            prop["show"]*=factor
    for e in baked["effects"] + baked["events"]:
        e["t"]*=factor
        for duration in ("dur","dt"):
            if isinstance(e.get(duration),(int,float)):
                e[duration]*=factor
    baked["held"]={
        actor:[[name,start*factor,end*factor] for name,start,end in items]
        for actor,items in baked["held"].items()
    }
    baked["stable_background"]=True
    return baked


def render(i):
    target=clip/"segs"/str(i)
    frames=target/"frames"
    frames.mkdir(parents=True,exist_ok=True)
    config=target/"bake.json"
    for f in frames.glob("*.png"):
        f.unlink()
    data=bake_scene(i)
    config.write_text(json.dumps(data))
    cmd=[launcher,"-b","--python",renderer,"--",config,frames,"--res","1080x1920",
         "--samples","1","--blur","0","--dof","-1","--quality","full"]
    with (target/"render.log").open("w") as log:
        subprocess.run(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True,
                       env=dict(os.environ,LP_NUM_THREADS="2",OMP_NUM_THREADS="2"))
    count=len(list(frames.glob("*.png")))
    assert count==cuts[i+1]-cuts[i], (i,count,cuts[i+1]-cuts[i])
    print(f"Beat {i+1:02} rendered ({count} frames)",flush=True)


def assemble():
    if not (clip/"audio/vo.wav").is_file():
        raise FileNotFoundError("Add the aligned narration take at audio/vo.wav before assembly.")
    picture=clip/"frames"
    picture.mkdir(exist_ok=True)
    pairs=[]
    sounds=[]
    previous=None
    for i in range(len(plan["beats"])):
        target=clip/"segs"/str(i)
        data=json.loads((target/"bake.json").read_text())
        frames=sorted((target/"frames").glob("*.png"))
        start=cuts[i]
        assert len(frames)==cuts[i+1]-start
        pairs.extend((str(f),str(picture/f"{start+j+1:04d}.png")) for j,f in enumerate(frames))
        base=start/fps
        effects,_=foley.segment(data,base,data["set"],previous)
        sounds.extend(effects)
        previous=data["set"]
        sounds.extend([base+e["t"],e["name"],e.get("gain",1),e.get("dur")]
              for e in data["effects"] if e["kind"]=="sfx")
    grade.grade_files(pairs,"vivid")
    captions=[]
    for i,word in enumerate(timing["words"]):
        start=timing["times"][i][0]
        stop=timing["times"][i+1][0] if i+1<len(timing["times"]) else timing["duration"]
        label=word.strip('".,!?;:¿¡').lower()
        if label:
            captions.append((start,stop,label,"word"))
    post.captions(str(picture),dict(fps=fps,captions=captions,effects=[]))
    (clip/"sfx.json").write_text(json.dumps(sorted(e for e in sounds if e[0]<timing["duration"])))
    subprocess.run([sys.executable,root/"audio_tools/mix.py",str(timing["duration"])],cwd=clip,check=True,
                   env=dict(os.environ,MUSIC_DB="23"))
    post.encode(str(picture),str(clip/"silent.mp4"),fps)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",clip/"silent.mp4","-i",clip/"audio/final_audio.wav",
        "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",
        clip/"review.mp4"],check=True)
    print(f"Assembled {len(pairs)} preview frames",flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["--post"]:
        assemble()
    else:
        selected=[int(i) for i in sys.argv[1:]] or [4,13,0,5,6,7,8,1,2,3,9,10,11,12,14,15,16]
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(render,selected))
        if not sys.argv[1:]:
            assemble()
