"""Render Blender look tests for the mountain, wishes, and orchard reveal."""
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

CLIP = Path(__file__).resolve().parent
REPO = CLIP.parents[2]
ASSETS = REPO / "assets"
sys.path[:0] = [str(REPO / "blender"), str(REPO / "bounce/render")]
import rbx_import
import sets
from proplib import Kit


def material(color):
    return sets.mat(color, color, rough=0.8)


def box(name, position, size, color, bevel=0.06):
    return sets.box(name, position, size, material(color), bevel=bevel)


def pose(name, position, yaw=0, size=1, face="happy", arms=(0, 0), seated=False):
    rig = rbx_import.import_avatar(str(ASSETS / "avatars_classic" / name), name)
    rig["root"].location = position
    rig["root"].rotation_euler.z = math.radians(yaw)
    rig["root"].scale = (size,) * 3
    for side, arm in zip(("Left", "Right"), arms):
        rig["joints"][f"{side} Arm"].rotation_euler.x = math.radians(arm)
        if seated:
            rig["joints"][f"{side} Leg"].rotation_euler.x = math.radians(83)
    head = rig["parts"]["Head"]
    for node in head.active_material.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = bpy.data.images.load(
                str(ASSETS / "generated/faces_classic" / f"{face}.png"), check_existing=True
            )
    return rig


def sky(scene, look):
    settings = sets.look_for("baseplate", look)
    sets.sky(scene, "day", settings)
    sets.sun(**settings["sun"])
    sets.sun(energy=0.62, az=45, elev=28, color="#d0daff", shadow=False)


def camera(scene, at, eye, vertical_span):
    data = bpy.data.cameras.new("Portrait camera")
    data.type = "ORTHO"
    data.ortho_scale = vertical_span
    data.clip_end = 450
    cam = bpy.data.objects.new("Portrait camera", data)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(at) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def rock(position, radius, striped=True):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=position)
    ob = bpy.context.object
    ob.name = "Kit's marked boulder" if striped else "Weathered boulder"
    dark = sets._noise_mat("boulder", "#616c80", "#424852", scale=112, bump=0.23, detail=3)
    ob.data.materials.append(dark)
    ob.data.materials.append(material("#ded8be"))
    rng = random.Random(803)
    for vertex in ob.data.vertices:
        vertex.co *= rng.uniform(0.91, 1.07)
    for polygon in ob.data.polygons:
        center = sum((ob.data.vertices[index].co for index in polygon.vertices), Vector()) / len(polygon.vertices)
        if striped and abs(center.z - center.x * .23) < radius * .19:
            polygon.material_index = 1
        polygon.use_smooth = True
    return ob


def mountain(scene):
    sky(scene, "day")
    trail = sets.box("Sloped sandstone trail", (0, 0, -2.5), (80, 35, 5),
                     sets._noise_mat("sandstone", "#a68b74", "#8a7168", scale=140, bump=.22, detail=3))
    trail.rotation_euler.y = math.radians(12.4)
    strata = sets.Batch("Fractured sandstone banks")
    rng = random.Random(16)
    for j in range(30):
        x = -27 + 1.9 * j
        height = rng.uniform(1.8, 4.0)
        strata.box((x, -5.1, -.22*x + height/2 - .65),
                   (rng.uniform(1.5, 3.0), rng.uniform(1.7, 3.0), height),
                   material(rng.choice(("#8e7b76", "#9f8c83", "#a48b7e"))), rng.uniform(-15, 15))
    strata.build()
    for x, y, z, radius in [(-31, -23, 7, 19), (-9, -46, 10, 26), (26, -33, 15, 18)]:
        peak = rock((x, y, z), radius, False)
        peak.scale.z = 1.55
        peak.data.materials[0] = material("#a0adbf")
    for x, y in [(-5.5, 3.8), (-3, 2.9), (-.4, 3.5), (4, 3.8), (5.6, 3.6)]:
        rock((-x,y,.22*x+.16), .25, False)
    pose("remy", (2.65, .5, -.55), yaw=59, size=.76, face="worried", arms=(76, 76))
    rock((.1,.7,1.78),1.76)
    pose("mom", (-2.0,-2.9,.43), yaw=59, face="worried", arms=(79, 82))
    rock((-5,-1.9,3.45),2.31,False)
    camera(scene, (-.32,0,2.73), (4,25,9.5), 18.0)


def cake(scene):
    sky(scene, "room")
    stand = Kit("Cake pedestal")
    stand.cyl(1.9,.18,(0,0,.8),"#f9ebd2")
    stand.cyl(.48,.62,(0,0,.39),"#f9ebd2")
    cake_kit = Kit("Kit's imagined layer cake")
    for tier, (radius, base) in enumerate(((1.5,.9),(1.17,1.85),(.81,2.8))):
        for z, color, depth in [(base+.19,"#ba673d",.38),(base+.39,"#fff2c9",.12),
                                (base+.62,"#df9953",.39),(base+.86,"#ffd4ab",.18)]:
            cake_kit.cyl(radius,depth,(0,0,z),color,sides=40,bevel=.035)
        for i in range(12-2*tier):
            angle=math.tau*i/(12-2*tier)
            cake_kit.sphere(.15,(radius*.93*math.cos(angle),radius*.93*math.sin(angle),base+.96),"#ffebe5")
    cake_kit.sphere(.26,(0,0,3.97),"#bd2843")
    cake_kit.cyl(.036,.28,(.045,0,4.18),"#604126",rot=(0,23,0))
    sets.plane("Pastel cloud floor",-100,-100,100,100,-.03,material("#dce5ff"))
    cloud=Kit("Backdrop clouds")
    for x,y,z,r in [(-3,-3,.4,1.4),(3,-4,.6,1.7),(-1,-7,1.7,2.2),(5,-8,3.4,2.5)]:
        cloud.sphere(r,(x,y,z),"#eff3ff",scale=(1.6,1,.67))
    kit = pose("remy",(-2.55,0,0),yaw=-28,size=.71,face="neutral")
    kit["joints"]["Head"].rotation_euler.x = math.radians(9)
    camera(scene,(-.85,0,2.45),(4.25,30,7.15),11)


def supper(scene):
    settings=sets.look_for("dining_room","room")
    sets.build("dining_room",scene,settings)
    pose("grandma",(-1.65,-9.9,1.35),yaw=-38,face="grin",arms=(37,53),seated=True)
    pose("mom",(2.05,-9.85,1.35),yaw=39,face="grin",arms=(27,38),seated=True)
    cam=camera(scene,(.10,-7.5,4.35),(.65,19,8.6),11.8)
    sets.update_cutaways(cam.location)
    for ob in scene.objects:
        if ob.name.startswith(("dr_ceiling","dr_front")):
            ob.hide_render=True


def lawn_chair(x,y,name):
    k=Kit("Wood and canvas lounger")
    for dx in (-.85,.85):
        for dy in (-.75,.59):
            k.box((.14,.15,.9),(x+dx,y+dy,.45),"#a36d44")
        k.box((.14,1.85,.17),(x+dx,y,.88),"#a36d44")
        k.box((.12,1.52,.14),(x+dx,y-.93,1.52),"#a36d44",rot=(-52,0,0))
    k.box((1.44,1.55,.12),(x,y,.87),"#e8c28e")
    k.box((1.44,.11,1.5),(x,y-.84,1.48),"#e8c28e",rot=(32,0,0))
    rig=pose(name,(x,y-.12,-.27),size=.64,face="neutral",arms=(22,22),seated=True)
    rig["joints"]["Torso"].rotation_euler.x=math.radians(19)
    for side in ("Left", "Right"):
        rig["joints"][f"{side} Leg"].rotation_euler.x=math.radians(64)


def orchard(scene):
    sky(scene,"day")
    grass=sets.tex_mat("Orchard lawn","grass",tile=10,tint="#72b641",tint_mix=.76,bright=1.36,normal=.23)
    sets.plane("Orchard lawn",-80,-80,80,80,0,grass)
    trees=Kit("Apple trees")
    rng=random.Random(203)
    for x,y in [(-5.8,-2.5),(5.5,-3.5),(-3,-11),(8,-12),(-11,-13),(3,-19)]:
        h=rng.uniform(3.2,4.4)
        trees.cyl(.37,h,(x,y,h/2),"#745136",r2=.24,sides=9)
        for dx,dy,dz,r in [(-1,0,.1,1.47),(1,-.6,.4,1.51),(0,.5,1.23,1.72)]:
            trees.sphere(r,(x+dx,y+dy,h+dz),rng.choice(("#568841","#719e42","#88a94c")),scale=(1.05,1.03,.87))
        for dx,dz in [(-1.45,.51),(.8,1),(-.4,1.8),(.31,.2)]:
            trees.sphere(.19,(x+dx,y+1.43,h+dz),"#ce382e")
    for x,y,name in [(-4,-3.8,"fogg"),(4,-4.2,"dad_rain"),(-5.7,-8,"theo"),(.25,-9.3,"nora"),(5.4,-8.1,"gary")]:
        lawn_chair(x,y,name)
    pose("remy",(-1.3,.45,0),yaw=-37,size=.74,face="shock",arms=(35,51))
    pose("grandma",(1.22,-.37,0),yaw=41,size=.91,face="grin",arms=(37,64))
    a=Kit("Grandma's apple")
    a.sphere(.29,(-.87,1.28,2.66),"#cf282a",scale=(1,1,.9),rough=.29)
    a.cyl(.034,.24,(-.86,1.28,2.94),"#645131",rot=(0,18,0))
    a.sphere(.15,(-.74,1.28,2.99),"#79963a",scale=(1,.5,.21))
    for x,y,z,r in [(-15,-25,0,7),(9,-30,-1,9),(22,-38,1,11)]:
        hill=rock((x,y,z),r,False)
        hill.data.materials[0]=material("#7b9b79")
    camera(scene,(.2,-2.2,3.3),(3.2,70.4,12.9),18.6)


SCENES={"mountain": mountain, "cake": cake, "supper": supper, "orchard": orchard}

if __name__ == "__main__":
    name=sys.argv[sys.argv.index("--")+1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE"
    scene.eevee.taa_render_samples=16
    scene.view_settings.view_transform="Standard"
    scene.render.resolution_x=450
    scene.render.resolution_y=800
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    SCENES[name](scene)
    for light in bpy.data.lights:
        if hasattr(light,"use_shadow_jitter"):
            light.use_shadow_jitter=False
    scene.render.filepath=str(CLIP/f"look_{name}.png")
    bpy.ops.render.render(write_still=True)
