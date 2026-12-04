"""Prepare and assemble the full preview using the approved Fish Audio take."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

CLIP = Path(__file__).resolve().parent
ASSETS = CLIP.parents[2] / "assets"
OUT = CLIP / os.environ.get("TOWN_PREVIEW_DIR","full_preview")
FPS = 24
RATE = 24000
SCENES = [
    "hook", "boot", "growth", "clouds", "cake", "dinner", "slip", "catch",
    "chase", "arrival", "orchard", "point", "chair", "return", "mom",
    "relay", "park", "supper",
]


def normalized(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())


def prepare():
    OUT.mkdir(exist_ok=True)
    script_file = CLIP.parents[2] / "scripts/dont_let_go_apple.md"
    paragraphs = script_file.read_text().split("## Recording copy")[1].split("## Animation plan")[0].strip().split("\n\n")
    cake, separator, dinner = paragraphs[4].partition("Mom wanted")
    assert separator
    paragraphs[4:5] = [cake.strip(), separator + dinner]
    assert len(paragraphs) == len(SCENES)
    all_words = " ".join(paragraphs).split()
    assert all_words == (CLIP / "script.txt").read_text().split()
    segments = json.loads((CLIP / "audio/segments.json").read_text())
    assert [normalized(word) for word in all_words] == [normalized(s["text"]) for s in segments]
    raw, source_rate = sf.read(CLIP / "audio/vo_raw.wav", dtype="float32")
    if raw.ndim > 1:
        raw=raw.mean(axis=1)
    voice=resample_poly(raw,RATE,source_rate)
    cursor=0
    clips=[]
    timeline=[]
    for name, paragraph in zip(SCENES,paragraphs):
        words=paragraph.split()
        current=segments[cursor:cursor+len(words)]
        start=current[0]["start"]
        next_start=segments[cursor+len(words)]["start"] if cursor+len(words)<len(segments) else len(voice)/RATE
        end=max(start+.3,min(next_start,current[-1]["end"]+.14))
        speech=voice[round(start*RATE):round(end*RATE)].copy()
        fade=min(round(.012*RATE),len(speech)//2)
        speech[:fade]*=np.linspace(0,1,fade)
        speech[-fade:]*=np.linspace(1,0,fade)
        # Reserve a little time for the reaction and avoid silent five-second holds.
        frames=max(54,math.ceil((len(speech)/RATE+(.68 if name in ("arrival","chair","supper") else .42))*FPS))
        if name=="supper":
            frames+=12
        mix=np.zeros(frames*RATE//FPS,dtype="float32")
        mix[:len(speech)]=speech*.83
        for frame,cue,level in {
            "hook":[(4,"wood_knock_1",.28)],"slip":[(15,"step_concrete_2",.22)],
            "catch":[(18,"cloth_0",.20)],"chase":[(9,"whoosh_2",.16)],
            "arrival":[(18,"wood_knock_0",.43)],"chair":[(30,"wood_knock_2",.46),(32,"bodyfall_0",.22)],
            "park":[(24,"wood_knock_4",.19)],"supper":[(28,"plate_0",.12)],
        }.get(name,[]):
            wave,rate=sf.read(ASSETS/"sfx"/(cue+".wav"),dtype="float32")
            if wave.ndim>1:
                wave=wave.mean(axis=1)
            wave=resample_poly(wave,RATE,rate)*level
            offset=(frame-1)*RATE//FPS
            length=min(len(mix)-offset,len(wave))
            mix[offset:offset+length]+=wave[:length]
        captions=[[max(0,s["start"]-start),max(0,s["end"]-start),w.strip(".,!?").lower()] for s,w in zip(current,words)]
        timeline.append({"name":name,"text":paragraph,"frames":frames,"captions":captions})
        clips.append(mix)
        cursor+=len(words)
    wave=np.concatenate(clips)
    wave/=max(1,float(abs(wave).max())/.96)
    sf.write(OUT/"audio.wav",wave,RATE)
    (OUT/"timeline.json").write_text(json.dumps(timeline,indent=2)+"\n")
    print(f"{len(timeline)} shots | {len(all_words)} words | {len(wave)/RATE:.2f}s",flush=True)


def seconds(value):
    centiseconds=round(value*100)
    hour,remaining=divmod(centiseconds,360000)
    minute,remaining=divmod(remaining,6000)
    second,frac=divmod(remaining,100)
    return f"{hour}:{minute:02}:{second:02}.{frac:02}"


def mux():
    timeline=json.loads((OUT/"timeline.json").read_text())
    offset=0
    caption_file=OUT/"captions.ass"
    caption_lines=[
        "[Script Info]","ScriptType: v4.00+","PlayResX: 360","PlayResY: 640",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Narration,Fredoka,36,&H00FFFFFF,&H00FFFFFF,&H00301F16,&H80301F16,-1,0,0,0,100,100,0,0,1,2.2,1.3,2,25,25,140,1",
        "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    frames_root=OUT/"assembled_frames"
    frames_root.mkdir(exist_ok=True)
    count=0
    for shot in timeline:
        image_dir=OUT/shot["name"]
        expected=shot["frames"]
        frames=sorted(image_dir.glob("[0-9][0-9][0-9][0-9].png"))
        assert [frame.name for frame in frames]==[f"{i:04}.png" for i in range(1,expected+1)],shot["name"]
        for source in frames:
            count+=1
            destination=frames_root/f"{count:06d}.png"
            if destination.exists() and os.path.samefile(destination,source):
                continue
            staged=destination.with_suffix(".link")
            if not staged.exists() or not os.path.samefile(staged,source):
                if staged.exists():
                    staged.unlink()
                staged.hardlink_to(source)
            staged.replace(destination)
        caps=shot["captions"]
        for i,(start,stop,label) in enumerate(caps):
            end=caps[i+1][0] if i+1<len(caps) else min(expected/FPS,max(stop,start+.13))
            if end>start:
                caption_lines.append(f"Dialogue: 0,{seconds(offset+start)},{seconds(offset+end)},Narration,,0,0,0,,{label}")
        offset+=expected/FPS
    caption_file.write_text("\n".join(caption_lines)+"\n")
    film=OUT/"Dont_Let_Go_Full_Preview.mp4"
    encoding=OUT/"full_encoding.mp4"
    resolution=tuple(map(int,os.environ.get("TOWN_RENDER_RESOLUTION","360x640").split("x")))
    subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-framerate",str(FPS),"-i","assembled_frames/%06d.png",
                    "-i","audio.wav","-vf",f"ass=captions.ass:fontsdir={ASSETS/'fonts'}","-frames:v",str(count),
                    "-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
                    "-c:a","aac","-b:a","192k","-movflags","+faststart",str(encoding)],cwd=OUT,check=True)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(encoding),"-f","null","-"],check=True)
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(encoding)]))
    assert int(info["streams"][0]["nb_frames"])==sum(shot["frames"] for shot in timeline)
    assert (info["streams"][0]["width"],info["streams"][0]["height"])==resolution
    assert info["streams"][0]["r_frame_rate"]=="24/1"
    assert info["streams"][1]["codec_name"]=="aac"
    audio_duration=float(info["streams"][1]["duration"])
    assert abs(audio_duration-count/FPS)<.04,audio_duration
    encoding.replace(film)
    print(film,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("prepare","mux"))
    args=parser.parse_args()
    {"prepare":prepare,"mux":mux}[args.action]()
