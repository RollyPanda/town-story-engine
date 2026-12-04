"""Blender staging for all narration beats in the full preview."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys

import bpy
from mathutils import Vector

CLIP=Path(__file__).resolve().parent
sys.path.insert(0,str(CLIP))
from production import (Kit, arm, branch, camera, catch_wall, check_slope, check_wall, dining,
                        face_at, focus, green_bank, held_apple, key, linear_keys, material,
                        mountain_terrain, orchard_impact, orchard_reveal, pose, rock, sets, setup)
from look_test import cake
from scenery import sky_panel

OUT=CLIP/os.environ.get("TOWN_PREVIEW_DIR","full_preview")
RESOLUTION=tuple(map(int,os.environ.get("TOWN_RENDER_RESOLUTION","360x640").split("x")))
KID=.74
PEBBLE_STOP=(-1.65,.65)


def view(scene,target,span,offset=(.8,21,4.2)):
    target=Vector(target)
    eye=target+Vector(offset)
    cam=camera(scene,target,eye,span)
    focus(cam,target,eye,1)
    return cam


def hillside_actor(avatar, x, y, z, **kwargs):
    return pose(avatar,(x,y,z(x)),**kwargs)


def smooth(value):
    value=max(0,min(value,1))
    return value*value*(3-2*value)


def at(x,y,z):
    return (x,y,z(x))


def walk(rig,start,end,initial,final,surface,amplitude=26,steps=4):
    initial,final=Vector(initial),Vector(final)
    for frame in range(start,end+1):
        t=(frame-start)/max(1,end-start)
        p=initial.lerp(final,smooth(t))
        angle=amplitude*math.sin(t*math.pi*steps)*min(1,t*12,(1-t)*12)
        key(rig["root"],frame,location=(p.x,p.y,surface(p.x)+abs(angle)*.002))
        for side,sign in (("Left",1),("Right",-1)):
            key(rig["joints"][f"{side} Leg"],frame,rotation_euler=(math.radians(sign*angle),0,0))


def plant(rig, surface, last):
    """Keep the planted sole on the rendered surface, including on the cross-slope."""
    scene=bpy.context.scene
    linear_keys()
    samples=[]
    for frame in range(1,last+1):
        scene.frame_set(frame)
        lower=[]
        for part in ("Left Leg","Right Leg"):
            ob=rig["parts"][part]
            points=(ob.matrix_world@Vector(v) for v in ob.bound_box)
            lower.extend(point.z-surface(point.x) for point in points)
        pos=rig["root"].location.copy()
        pos.z-=min(lower)
        samples.append(pos)
    for frame,pos in enumerate(samples,1):
        key(rig["root"],frame,location=pos)


def rock_path(stone,surface,first,last,start,end,radius,accelerating=False,angle_offset=0):
    """Positive spin for +X. Compute actual mesh support to avoid buried or floating rocks."""
    a,b=Vector(start),Vector(end)
    for frame in range(first,last+1):
        t=(frame-first)/max(1,last-first)
        p=a.lerp(b,t**1.55 if accelerating else smooth(t))
        ang=angle_offset+(p.x-a.x)/radius
        rotation=(0,ang,0)
        stone.rotation_euler=rotation
        basis=stone.rotation_euler.to_matrix()
        height=max(surface(p.x+(basis@v.co).x)-(basis@v.co).z for v in stone.data.vertices)
        key(stone,frame,location=(p.x,p.y,height),rotation_euler=rotation)


def face(rig,name,frame):
    return face_at(rig,name,frame,bpy.context.scene)


def show_window(objects,first,last):
    for ob in objects:
        if ob.type=="MESH":
            for frame in sorted({1,max(1,first-1),first,last,last+1}):
                key(ob,frame,hide_render=not first<=frame<=last)


def arm_aim(rig,side,frame,point):
    joint=rig["joints"][f"{side} Arm"]
    parent=joint.parent.matrix_world
    target=parent.inverted_safe()@Vector(point)
    direction=target-joint.location
    rotation=direction.to_track_quat("-Z","Y").to_euler()
    key(joint,frame,rotation_euler=rotation)


def push_hands(rig,stone,last,radius):
    scene=bpy.context.scene
    linear_keys()
    for frame in range(1,last+1):
        scene.frame_set(frame)
        for side,dy in (("Left",.49),("Right",-.49)):
            arm_aim(rig,side,frame,stone.location+Vector((radius*.91,dy,.30)))


def hook(scene):
    z=mountain_terrain(scene)
    kit=hillside_actor("remy",1.02,1.6,z,size=.30,yaw=16,face="worried",arms=(36,57))
    mom=hillside_actor("mom",-.48,-.02,z,yaw=-18,face="worried")
    stone=rock((0,0,0),.27)
    rock_path(stone,z,1,10,(-3.32,.65),PEBBLE_STOP,.27,True)
    planted=rock((-2.16,-.7,2.5),1.28,False)
    rock_path(planted,z,1,2,(-2.16,-.7),(-2.16,-.7),1.28)
    key(mom["joints"]["Left Leg"],1,rotation_euler=(0,0,-.13))
    key(mom["joints"]["Left Leg"],7,rotation_euler=(.36,0,-.13))
    key(mom["joints"]["Left Leg"],15,rotation_euler=(.34,0,-.13))
    plant(mom,z,16)
    plant(kit,z,1)
    cam=view(scene,(-.94,.5,.94),8.0,(.9,20,2.6))
    focus(cam,(.12,.35,1.45),(.94,20.35,4.7),24)
    key(cam.data,24,ortho_scale=8.2)
    return 27,[face(kit,"shock",9),face(kit,"neutral",22),face(mom,"neutral",20)]


def boot(scene):
    z=mountain_terrain(scene)
    kit=hillside_actor("remy",.98,1.6,z,size=.30,yaw=16,face="neutral",arms=(48,55))
    mom=hillside_actor("mom",-.48,-.02,z,yaw=-18,face="neutral",arms=(0,29))
    stone=rock((0,0,0),.27)
    rock_path(stone,z,1,9,PEBBLE_STOP,(-1.65,1.49),.27)
    rock_path(stone,z,9,22,(-1.65,1.49),(.68,1.51),.27)
    large=rock((-2.16,-.7,2.5),1.28,False)
    rock_path(large,z,1,2,(-2.16,-.7),(-2.16,-.7),1.28)
    grandma=hillside_actor("grandma",-4.5,-.9,z,size=.86,yaw=-7,face="neutral")
    child=hillside_actor("kai",-4.4,1,z,size=.32,yaw=18,face="neutral",arms=(50,53))
    small=rock((-4.9,.92,z(-4.9)+.23),.23)
    for actor in (mom,kit,grandma,child):
        plant(actor,z,1)
    arm(kit,"Right",4,35)
    arm(kit,"Right",14,66)
    view(scene,(-1.8,.1,2.28),13.6)
    return 23,[]


def uphill(scene,growth=False):
    z=mountain_terrain(scene)
    start_frame=13 if growth else 1
    kit=hillside_actor("remy",1.4,0,z,yaw=64,size=KID,face="worried",arms=(69,72))
    stone=rock((0,0,0),1.54)
    walk(kit,start_frame,27,at(1.4,0,z),at(.0,0,z),z,21,4)
    rock_path(stone,z,start_frame,27,(-1.02,0),(-2.42,0),1.54)
    plant(kit,z,29)
    push_hands(kit,stone,29,1.54)
    mom=hillside_actor("mom",-3.8,-2.66,z,yaw=61,face="worried",arms=(74,70))
    mom_rock=rock((0,0,0),1.62,False)
    rock_path(mom_rock,z,1,2,(-6.9,-2.66),(-6.9,-2.66),1.62)
    plant(mom,z,1)
    for i,avatar in enumerate(("jax","red","ivy")):
        x=-9-4.4*i
        actor=hillside_actor(avatar,x,1.5,z,yaw=75,size=.73,face="worried",arms=(64,65))
        placed=rock((0,0,0),1.16,False)
        rock_path(placed,z,1,2,(x-2.1,1.34),(x-2.1,1.34),1.16)
        plant(actor,z,1)
    cam=view(scene,(-1.17,-.25,2.8),13.5)
    if growth:
        # Match on the stripe as the child and their rock grow.
        little=hillside_actor("remy",2.03,.04,z,yaw=56,size=.37,face="neutral",arms=(42,49))
        plant(little,z,1)
        pebble=rock((.90,.04,z(.9)+.53),.52)
        rock_path(pebble,z,1,12,(.90,.04),(.72,.04),.52)
        show_window([*little["collection"].objects,pebble],1,12)
        show_window([*kit["collection"].objects,stone],13,1000)
        focus(cam,(1.24,.04,1.18),(1.94,21,6),1)
        focus(cam,(1.24,.04,1.18),(1.94,21,6),12)
        focus(cam,(-.42,.15,2.66),(.59,21,6.9),13)
        key(cam.data,1,ortho_scale=7.86)
        key(cam.data,12,ortho_scale=7.86)
        key(cam.data,13,ortho_scale=12.3)
        focus(cam,(-.42,.15,2.66),(.59,21,6.9),28)
        arm(kit,"Right",31,47)
        key(kit["root"],31,location=at(.0,0,z))
        key(kit["root"],37,location=(.0,0,z(0)+.64))
        key(kit["root"],43,location=at(.0,0,z))
        return 46,[face(kit,"neutral",36),face(kit,"worried",43)]
    clouds=Kit("High clouds and gold on the ridge")
    for x,y,h,r in [(-11,-15,11,4),(-18,-17,12,4.8),(-25,-22,14.8,5.7),
                    (-22,-16,16.9,4.8),(-30,-20,13.1,4.8)]:
        clouds.sphere(r,(x,y,h),"#f0f4f9",scale=(1.54,.83,.46))
    glint=clouds.sphere(.62,(-13.5,-8.1,12.45),"#ffdb82",emit=.46)
    focus(cam,(-5.0,-.9,5.35),(-4.1,27.6,10.3),40)
    key(cam.data,40,ortho_scale=23.0)
    return 43,[face(kit,"neutral",30),face(mom,"neutral",36)]


def cake_wish(scene):
    cake(scene)
    sky_panel(dusk=True)
    # A quick push in the imagined space, followed by a hold on the wish.
    cam=scene.camera
    initial=cam.data.ortho_scale
    key(cam.data,1,ortho_scale=initial)
    key(cam.data,13,ortho_scale=initial*.94)
    return 13,[]


def fork(scene):
    z=mountain_terrain(scene)
    shelf=Kit("Natural parking pockets at the fork")
    for x,y in [(-2.0,-2.85),(-5.4,-2.85),(-9.0,-2.85),(-12.6,-2.85),(-16.0,-2.85)]:
        for dx in (-1.03,1.06):
            shelf.box((.53,1.21,.84),(x+dx,y,z(x+dx)+.30),"#776c64",rot=(4,8,12),bevel=.12)
    for dx in (-1.07,1.08):
        shelf.box((.50,1.29,.80),(-3.8+dx,3.08,z(-3.8+dx)+.29),"#776c64",bevel=.10)
    return z


def check_rolling_lane(scene,stone,people,first,last):
    for frame in range(first,last+1):
        scene.frame_set(frame)
        center=stone.matrix_world.translation
        radius=max(v.co.length for v in stone.data.vertices)
        for rig in people:
            for part,ob in rig["parts"].items():
                corners=[ob.matrix_world@Vector(v) for v in ob.bound_box]
                separation=Vector([
                    max(0,min(point[axis] for point in corners)-center[axis],
                        center[axis]-max(point[axis] for point in corners))
                    for axis in range(3)
                ]).length-radius
                assert separation>.035,(frame,ob.name,part,round(separation,3),
                                        tuple(round(v,2) for v in center),
                                        [(round(min(p[i] for p in corners),2),round(max(p[i] for p in corners),2)) for i in range(3)])


def skid(scene,catch=False):
    z=fork(scene)
    start=(2.31,.62) if catch else (1.91,.47)
    kit=hillside_actor("remy",*start,z,yaw=67,size=KID,face="worried",arms=(62,70))
    mom=hillside_actor("mom",-.65,4.52,z,yaw=-78,face="worried",arms=(43,54))
    her_rock=rock((0,0,0),1.22,False)
    rock_path(her_rock,z,1,12,(-3.57,2.65) if not catch else (-3.8,3.10),(-3.8,3.10),1.22)
    stone=rock((0,0,0),1.51)
    rock_path(stone,z,1,2,(-.74,.4),(-.74,.4),1.51)
    if catch:
        walk(kit,4,18,at(*start,z),at(2.23,4.17,z),z,26,4)
        arm(kit,"Right",1,70)
        arm(kit,"Right",13,7)
        arm(kit,"Right",21,5)
        rock_path(stone,z,21,47,(-.74,.4),(7.5,.40),1.51,True)
    else:
        walk(kit,6,18,at(*start,z),at(2.31,.62,z),z,22,1)
    plant(mom,z,29)
    plant(kit,z,29)
    linear_keys()
    motion_frames=range(1,43) if catch else (1,12,18,24,29,42)
    for frame in motion_frames:
        scene.frame_set(frame)
        handoff=Vector((.65,2.85+1.65*smooth((frame-8)/10),2.08))
        if not catch:
            handoff.y=3.12
        arm_aim(mom,"Right",frame,handoff)
        arm_aim(kit,"Left",frame,handoff)
    if catch:
        arm(mom,"Left",1,25)
        arm(mom,"Left",17,4)
    cam=view(scene,(.34,1.83,2.65),14.5,(.64,20,10.5))
    if catch:
        key(cam.data,1,ortho_scale=15.2)
        key(cam.data,20,ortho_scale=15.2)
        key(cam.data,21,ortho_scale=17.6)
        focus(cam,(.34,1.83,2.65),(.98,21.83,13.15),20)
        # Cut to a steeper angle just before the boulder leaves Kit's hands.
        # The ledge and chute occupy separate strips of the frame.
        focus(cam,(.92,1.50,2.16),(1.65,15,19.50),21)
        focus(cam,(1.60,1.20,1.97),(2.35,14.7,19.31),43)
        linear_keys()
        check_rolling_lane(scene,stone,(kit,mom),21,47)
        print("Released boulder clears both characters on every rolling frame",flush=True)
    if catch:
        return 47,[face(kit,"shock",8),face(kit,"worried",20),face(kit,"sad",42)]
    return 47,[face(kit,"shock",9),face(kit,"worried",27),face(mom,"shock",13),face(mom,"worried",24)]


def chase(scene):
    z=mountain_terrain(scene)
    radius=1.51
    stone=rock((0,0,0),radius)
    rock_path(stone,z,1,60,(-4.5,-.1),(11.7,-.1),radius,True)
    kit=hillside_actor("remy",-4,3.70,z,yaw=-65,size=KID,face="worried")
    walk(kit,1,60,at(-4,3.70,z),at(7,3.70,z),z,37,12)
    plant(kit,z,60)
    for frame in range(1,61,4):
        swing=31 if (frame//4)%2 else -28
        arm(kit,"Left",frame,swing)
        arm(kit,"Right",frame,-swing)
    cam=view(scene,(-4,.65,3.1),13.0)
    for frame,x in [(20,-2.55),(40,2.75),(60,8.65)]:
        focus(cam,(x,.65,z(x)+2.36),(x+1,21.5,z(x)+6.55),frame)
    linear_keys()
    check_rolling_lane(scene,stone,(kit,),1,60)
    return 60,[]


def arrival(scene):
    _,faces,actors=orchard_impact(scene)
    grandma,kit,apple,stone,stop=actors
    # Reuse the braced wall and tested blocking. A single apple changes
    # attachment at release and catch; animate the same mesh through the arc.
    linear_keys()
    scene.frame_set(48)
    throw_start=apple.matrix_world.translation.copy()
    scene.frame_set(64)
    end_hand=kit["parts"]["Left Arm"]
    throw_end=end_hand.matrix_world@Vector((0,.1,-1.2))
    thrown=held_apple(grandma,"Right","Apple in flight")
    thrown.parent=None
    received=held_apple(kit,"Left","Apple held by Kit")
    for frame in range(48,65):
        t=(frame-48)/16
        p=throw_start.lerp(throw_end,t)
        p.z+=1.85*4*t*(1-t)
        key(thrown,frame,location=p,rotation_euler=(0,t*math.tau*.55,0))
    for obj,start,end in [(apple,1,47),(thrown,48,63),(received,64,1000)]:
        for mesh in obj.children:
            for frame in (1,47,48,63,64):
                key(mesh,frame,hide_render=not start<=frame<=end)
    return 73,faces


def valley_point(scene):
    green_bank(scene)
    grandma=pose("grandma",(-1.3,.2,0),yaw=-19,size=.89,face="neutral",arms=(10,24))
    kit=pose("remy",(1.45,.38,0),yaw=22,size=KID,face="neutral")
    held_apple(kit,"Left","Kit keeps Grandma's apple")
    arm(kit,"Left",1,52)
    ledge=Kit("Switchback across the ravine")
    ledge.box((32,3,1),(1,-25,6.35),"#917b6c",rot=(0,12,0))
    for i,avatar in enumerate(("ivy","red","jax")):
        x=-4+3.6*i
        pose(avatar,(x,-24.5,6.83-x*.21),yaw=73,size=.38,face="worried",arms=(60,60))
        stone=rock((x-.85,-24.4,7.46-x*.21),.63,False)
    arm(grandma,"Right",1,22)
    arm(grandma,"Right",12,119,-32)
    arm(grandma,"Right",39,119,-32)
    arm(grandma,"Right",54,20)
    cam=view(scene,(0,-.6,2.8),14.8)
    focus(cam,(-1.4,-7,4.5),(-.68,28,10.7),29)
    key(cam.data,29,ortho_scale=21.8)
    return 55,[face(grandma,"sad",13),face(grandma,"neutral",48),face(kit,"worried",29)]


def chair_gag(scene):
    green_bank(scene)
    catch_wall()
    grandma=pose("grandma",(1.65,4.79,0),yaw=21,size=.88,face="neutral")
    kit=pose("remy",(3.58,4.2,0),yaw=35,size=KID,face="neutral")
    chair=Kit("Empty chair just beyond the end of the wall")
    chair.box((1.57,1.2,.19),(0,0,.8),"#ac7848")
    back=chair.box((1.55,.18,1.15),(0,-.5,1.42),"#c79962")
    legs=[]
    for x in (-.62,.62):
        for y in (-.45,.45):
            legs.append(chair.box((.13,.15,.79),(x,y,.395),"#825437"))
    chair.root.location=(-.46,3.95,0)
    rock_obj=rock((-4,4,0),.71,False)
    rock_path(rock_obj,lambda x:0,1,30,(-5.7,3.93),(-1.9,3.93),.71,True)
    rock_path(rock_obj,lambda x:0,30,42,(-1.9,3.93),(-.45,3.93),.71,angle_offset=3.8/.71)
    for idx,obj in enumerate([back,*legs]):
        pos=obj.location.copy()
        key(obj,30,location=pos,rotation_euler=obj.rotation_euler.copy())
        key(obj,41,location=(pos.x+(idx-2)*.35,pos.y+.43*(idx%2),.15+idx*.009),
            rotation_euler=(math.radians(68+idx*12),0,.44*idx))
    arm(grandma,"Right",1,30)
    arm(grandma,"Right",27,30)
    arm(grandma,"Right",32,73)
    arm(grandma,"Right",40,67)
    view(scene,(-.3,3.74,2.27),14.2,(.5,24,5.5))
    return 44,[face(kit,"worried",17),face(kit,"shock",30),face(kit,"worried",41),
               face(grandma,"shock",30),face(grandma,"neutral",37)]


def return_apples(scene):
    green_bank(scene)
    catch_wall()
    stopped=rock((-1.82,.3,1.38),1.34)
    kit=pose("remy",(2.22,4.51,0),yaw=59,size=KID,face="worried")
    held_apple(kit,"Right","Apple for Mom")
    grandma=pose("grandma",(4.1,4.8,0),yaw=41,size=.89,face="neutral")
    arm(kit,"Right",1,43)
    arm(kit,"Right",24,43)
    walk(kit,22,55,(2.22,4.51,0),(-4.5,4.51,0),lambda x:0,33,8)
    plant(kit,lambda x:0,55)
    arm(grandma,"Left",1,15)
    arm(grandma,"Left",32,128,11)
    arm(grandma,"Left",54,120,11)
    cam=view(scene,(-.60,3.6,2.35),14.5)
    focus(cam,(-2.08,3.6,2.4),(-1.3,25.1,7.0),55)
    return 56,[face(kit,"neutral",24)]


def meet_mom(scene):
    z=fork(scene)
    kit=hillside_actor("remy",3.05,3.75,z,yaw=64,size=KID,face="neutral")
    mom=hillside_actor("mom",-.65,4.52,z,yaw=-28,face="worried")
    r=rock((0,0,0),1.22,False)
    rock_path(r,z,1,2,(-3.8,3.10),(-3.8,3.10),1.22)
    walk(kit,1,21,at(3.05,3.75,z),at(1.69,3.75,z),z,27,4)
    plant(kit,z,24)
    plant(mom,z,1)
    fruit=held_apple(kit,"Right","Apple Kit carries back")
    other=held_apple(mom,"Left","Apple after Mom takes it")
    linear_keys()
    for frame in (22,28,36,43):
        scene.frame_set(frame)
        arm_aim(kit,"Right",frame,(.7,3.94,2.12))
        arm_aim(mom,"Left",frame,(.7,3.94,2.12))
    for obj,prior in [(fruit,True),(other,False)]:
        for child in obj.children:
            key(child,1,hide_render=not prior)
            key(child,42,hide_render=prior)
    arm(kit,"Right",54,24)
    arm(mom,"Left",54,57)
    view(scene,(.64,3.30,2.62),11.1)
    return 55,[face(mom,"shock",27),face(mom,"neutral",44)]


def row(scene,park=False):
    z=fork(scene)
    mom=hillside_actor("mom",-.13,-.64,z,yaw=30,face="neutral")
    held_apple(mom,"Left","Mom's apple")
    arm(mom,"Left",1,51)
    kit=hillside_actor("remy",1.3,.7,z,yaw=61,size=KID,face="worried" if park else "neutral")
    plant(mom,z,1)
    plant(kit,z,1)
    faces=[]
    for index,name in enumerate(("jax","red","ivy","gary")):
        x=-2.1-3.59*index
        actor=hillside_actor(name,x,-.12,z,yaw=54,size=.74,face="worried",arms=(64,69))
        stone=rock((0,0,0),1.03,False)
        target=(x-1.45,-2.72 if park else -.46)
        rock_path(stone,z,1,2,(x-1.45,-.46),(x-1.45,-.46),1.03)
        reaction=14+index*8
        if park:
            walk(actor,reaction,reaction+13,at(x,-.12,z),at(x-.1,-1.56,z),z,28,2)
            rock_path(stone,z,reaction,reaction+13,(x-1.45,-.46),target,1.03)
            plant(actor,z,reaction+15)
            arm(actor,"Right",reaction+10,60)
            arm(actor,"Right",reaction+18,13)
            arm(actor,"Left",reaction+19,21)
        else:
            plant(actor,z,1)
            arm(actor,"Right",reaction-3,69)
            arm(actor,"Right",reaction,137)
            arm(actor,"Right",reaction+5,125)
        if park:
            faces.extend((face(actor,"worried",reaction),face(actor,"neutral",reaction+17)))
        else:
            faces.extend((face(actor,"shock",reaction),face(actor,"neutral",reaction+6)))
    if park:
        walk(kit,1,17,at(1.3,.7,z),at(-.92,.65,z),z,31,4)
        plant(kit,z,20)
        arm(kit,"Right",17,79)
        arm(kit,"Right",31,12)
        faces.append(face(kit,"neutral",42))
    else:
        arm(mom,"Right",1,25)
        arm(mom,"Right",11,131,14)
        arm(mom,"Right",17,114,9)
    cam=view(scene,(-2.8,-.36,3.45),15.7)
    focus(cam,(-6.43,-.71,4.62),(-5.59,23.4,9.4),58)
    return 60,faces


def supper(scene):
    green_bank(scene,dusk=True)
    table=Kit("Family dinner under the apple trees")
    table.box((9.7,3,.24),(0,-1.5,2.52),"#976842")
    table.box((9.6,1.12,.028),(0,-1.5,2.657),"#973b41")
    for x in (-4.1,4.1):
        for y in (-2.53,-.50):
            table.box((.36,.36,2.48),(x,y,1.24),"#775537")
    table.box((8.55,.91,.23),(0,-3.65,1.61),"#ac7950")
    for x in (-3.72,3.70):
        table.box((.23,.49,1.58),(x,-3.65,.79),"#775537")
    for x in (-3.1,0,3.12):
        table.cyl(.66,.10,(x,-1.9,2.707),"#fff0d6",sides=28)
        table.sphere(.23,(x,-1.9,2.87),"#df3c24")
        table.cyl(.14,.39,(x+.58,-1.2,2.85),"#86aeb2")
    for x in (-5,5):
        table.box((.12,.12,5.4),(x,-2.75,2.7),"#714521")
        table.box((.36,.36,.48),(x,-2.75,5.1),"#ffcc7f",emit=.8)
        sets.point((x,-2.75,4.94),"#ffc37e",65,.35)
    for avatar,x in [("jax",-6),("ivy",5),("red",7.4),("gary",-7.8)]:
        pose(avatar,(x,-4.9,0),size=.63,yaw=12,face="neutral")
    kit=pose("remy",(-2.82,-3.67,.11),size=KID,yaw=-3,face="grin",seated=True)
    mom=pose("mom",(.5,-3.67,-.30),yaw=8,face="neutral",seated=True)
    grandma=pose("grandma",(4.8,-3.68,0),size=.87,yaw=24,face="neutral")
    walk(grandma,1,17,(4.8,-3.68,0),(3.20,-3.68,0),lambda x:0,22,4)
    plant(grandma,lambda x:0,17)
    key(mom["root"],22,location=(.5,-3.67,-.30))
    key(mom["root"],35,location=(-.22,-3.67,-.30))
    arm(mom,"Left",21,0)
    arm(mom,"Left",33,64,24)
    arm(mom,"Left",45,55,20)
    key(grandma["root"],41,location=(3.20,-3.68,0))
    key(grandma["root"],50,location=(3.10,-3.68,-.02))
    for side in ("Left","Right"):
        key(grandma["joints"][f"{side} Leg"],41,rotation_euler=(0,0,0))
        key(grandma["joints"][f"{side} Leg"],50,rotation_euler=(math.radians(77),0,0))
    cam=view(scene,(0,-1.48,3.75),19.5,(.83,25,6.2))
    key(cam.data,53,ortho_scale=18.9)
    return 55,[face(grandma,"worried",17),face(mom,"grin",40),face(grandma,"grin",46)]


BUILDERS={
    "hook":hook,"boot":boot,"growth":lambda scene:uphill(scene,True),
    "clouds":uphill,"cake":cake_wish,"dinner":dining,
    "slip":skid,"catch":lambda scene:skid(scene,True),
    "chase":chase,"arrival":arrival,"orchard":orchard_reveal,
    "point":valley_point,"chair":chair_gag,"return":return_apples,"mom":meet_mom,
    "relay":row,"park":lambda scene:row(scene,True),"supper":supper,
}


def run(label,stills=False,check_only=False):
    shots={shot["name"]:shot for shot in json.loads((OUT/"timeline.json").read_text())}
    scene=setup()
    scene.render.resolution_x,scene.render.resolution_y=RESOLUTION
    scene.frame_start=1
    animated,faces,*_=BUILDERS[label](scene)
    animated={"dinner":24,"orchard":18}.get(label,animated)
    full=shots[label]["frames"]
    scene.frame_end=min(full,animated)
    for light in bpy.data.lights:
        if hasattr(light,"use_shadow_jitter"):
            light.use_shadow_jitter=False
    linear_keys()
    if check_only:
        for frame in {1,max(1,scene.frame_end//2),scene.frame_end}:
            scene.frame_set(frame)
            assert scene.camera and all(math.isfinite(x) for x in scene.camera.location)
        print(label,"loaded and evaluated",flush=True)
        return

    tracks={}
    for frame,node,image in faces:
        tracks.setdefault(node,[(0,node.image)]).append((frame,image))
    for track in tracks.values():
        track.sort(key=lambda event:event[0])

    def apply_faces(scn,*_):
        for node,track in tracks.items():
            node.image=next(image for start,image in reversed(track) if scn.frame_current>=start)

    bpy.app.handlers.frame_change_pre.append(apply_faces)
    destination=OUT/label
    destination.mkdir(exist_ok=True)
    if stills:
        frames={1,max(1,scene.frame_end//2),scene.frame_end}
        if label=="catch":
            frames.update((17,29,36))
        for frame in sorted(frames):
            scene.frame_set(frame)
            scene.render.filepath=str(destination/f"qc_{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
        return
    for frame in range(1,scene.frame_end+1):
        if not complete_frame(destination/f"{frame:04}.png"):
            scene.frame_start=frame
            break
    else:
        scene.frame_start=scene.frame_end+1
    if scene.frame_start<=scene.frame_end:
        scene.render.filepath=str(destination)+"/"
        bpy.ops.render.render(animation=True)
    hold=destination/f"{scene.frame_end:04}.png"
    for frame in range(scene.frame_end+1,full+1):
        filename=destination/f"{frame:04}.png"
        if not complete_frame(filename):
            if filename.exists():
                temp=filename.with_suffix(".tmp")
                shutil.copyfile(hold,temp)
                temp.replace(filename)
            else:
                os.link(hold,filename)
    print(f"{label}: {full} frames",flush=True)


def complete_frame(path):
    try:
        with path.open("rb") as stream:
            header=stream.read(24)
            if len(header)<24 or header[:8]!=b"\x89PNG\r\n\x1a\n":
                return False
            if struct.unpack(">II",header[16:24])!=RESOLUTION:
                return False
            stream.seek(-12,os.SEEK_END)
            return stream.read()==bytes.fromhex("0000000049454e44ae426082")
    except (FileNotFoundError,OSError):
        return False


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("label",choices=BUILDERS)
    parser.add_argument("--stills",action="store_true")
    parser.add_argument("--check-only",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    run(args.label,args.stills,args.check_only)
