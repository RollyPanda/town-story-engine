"""Build the Bloxorii mascot with the bundled R6 rig. Run with headless Blender."""
from pathlib import Path
import json
import math
import shutil
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"blender"),str(ROOT/"bounce/render")]
import rbx_import
import sets
from proplib import Kit
from rbx.outfit import paint_atlas

NAME="bloxorii"
ASSETS=ROOT/"assets"
SPEC=ROOT/"avatars_classic"/f"{NAME}.json"


def rgb(code):
    return [int(code[index:index+2],16)/255 for index in (1,3,5)]


def organic_tube(kit, points, radii, color):
    """A rounded, tapered limb with consistent rings through a tentacle curl."""
    samples=[Vector(point) for point in points]
    rings=12
    vertices=[]
    faces=[]
    for i,point in enumerate(samples):
        direction=(samples[min(i+1,len(samples)-1)]-samples[max(0,i-1)]).normalized()
        side=direction.cross(Vector((0,1,0))).normalized()
        front=direction.cross(side).normalized()
        for j in range(rings):
            angle=math.tau*j/rings
            vertices.append(point+radii[i]*(math.cos(angle)*side+math.sin(angle)*front))
        if i:
            for j in range(rings):
                faces.append([(i-1)*rings+j,(i-1)*rings+(j+1)%rings,i*rings+(j+1)%rings,i*rings+j])
    faces.extend([list(reversed(range(rings))),list(range(len(vertices)-rings,len(vertices)))])
    mesh=bpy.data.meshes.new("Octopus curl")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth=True
    mesh.materials.append(sets.mat("Octopus turquoise",color,.43))
    obj=bpy.data.objects.new("Octopus curl",mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=kit.root
    return obj


def topper():
    octo=Kit("Pip the octopus")
    components=[]

    def oval(color,r,loc,scale):
        components.append((octo.sphere(r,loc,color,scale=scale,rough=.43),color))

    turquoise="#159B95"
    oval(turquoise,.59,(0,.02,1.42),(1.13,.90,.91))
    for sign in (-1,1):
        points=[(sign*x,y,z) for x,y,z in (
            (.38,.07,1.15),(.57,.19,1.01),(.78,.23,1.04),(.94,.25,1.18),
            (.96,.22,1.35),(1.05,.20,1.47),(1.17,.19,1.47),(1.23,.19,1.40),
        )]
        components.append((organic_tube(octo,points,[.22,.205,.185,.16,.13,.10,.074,.043],turquoise),turquoise))
        front=[(sign*x,y,z) for x,y,z in (
            (.25,.30,1.20),(.32,.43,1.07),(.42,.49,.94),(.54,.48,.92),(.61,.46,1.00),
        )]
        components.append((organic_tube(octo,front,[.131,.115,.099,.086,.044],turquoise),turquoise))
        for x,y,z,r in [(.60,.36,1.025,.075),(.79,.395,1.066,.067),(.94,.37,1.24,.050)]:
            oval("#BEE9A0",r,(sign*x,y,z),(1,.49,1))
        oval("#FFF6DC",.181,(sign*.242,.478,1.52),(1,.32,1.13))
        oval("#17303B",.089,(sign*.20,.538,1.54),(1,.38,1))
        oval("#FFFFFF",.024,(sign*.20-.026,.574,1.573),(1,.42,1))
        oval("#238884",.059,(sign*.18,.279,1.848),(1,.72,.46))
    oval("#14343B",.151,(.02,.490,1.279),(1.2,.33,.63))
    oval("#EF8477",.080,(.015,.535,1.239),(1.37,.29,.46))
    oval("#FFF6DC",.051,(.090,.538,1.322),(.91,.34,.61))
    oval("#167E7A",.083,(-.06,.090,1.945),(1.31,.74,.29))

    accessories=[]
    for i,(obj,color) in enumerate(components):
        mesh=obj.data
        mesh.calc_loop_triangles()
        rotation=obj.matrix_basis.to_3x3().inverted_safe().transposed()
        positions=[obj.matrix_basis@v.co for v in mesh.vertices]
        normals=[(rotation@v.normal).normalized() for v in mesh.vertices]

        def to_roblox(v):
            return [round(v.x,6),round(v.z,6),round(-v.y,6)]

        accessories.append({
            "id":f"bloxorii_mascot_{i:02d}","name":obj.name,"part":"Head",
            "texture":None,"tint":rgb(color),"verts":[to_roblox(v) for v in positions],
            "normals":[to_roblox(n) for n in normals],"uvs":[[0,0]]*len(positions),
            "faces":[list(tri.vertices) for tri in mesh.loop_triangles],
        })
    for obj in octo.root.children_recursive:
        bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.objects.remove(octo.root,do_unlink=True)
    return accessories


def build():
    spec=json.loads(SPEC.read_text())
    avatars=ASSETS/"avatars_classic"
    base=avatars/spec["base"]
    target=avatars/NAME
    target.mkdir(exist_ok=True)
    rig=json.loads((base/"avatar.json").read_text())
    rig["name"]=NAME
    rig["height"]=spec["height"]
    rig["parts"]["Head"]["color"]=rgb(spec["skin"])
    names={"torso":"Torso","left_arm":"Left Arm","right_arm":"Right Arm",
           "left_leg":"Left Leg","right_leg":"Right Leg"}
    paint_atlas(spec,meshes={name:rig["parts"][part] for name,part in names.items()}).save(target/"body.png")
    shutil.copyfile(ASSETS/"generated/faces_classic/grin.png",target/"face.png")
    for hair in rig["accessories"]:
        hair["tint"]=[.54,.32,.18]
        if hair["texture"]:
            shutil.copyfile(base/hair["texture"],target/hair["texture"])
    rig["accessories"].extend(topper())
    (target/"avatar.json").write_text(json.dumps(rig)+"\n")
    print("Saved render-ready mascot:",target,flush=True)
    return target


def render(target):
    scene=bpy.context.scene
    rig=rbx_import.import_avatar(str(target),NAME)
    rig["root"].rotation_euler.z=math.radians(12)
    rig["joints"]["Right Arm"].rotation_euler.x=math.radians(23)
    rig["joints"]["Right Arm"].rotation_euler.y=math.radians(-13)
    look=sets.look_for("baseplate","day")
    sets.sky(scene,"day",look)
    sets.sun(energy=2.55,az=-25,elev=56,color="#FFF0CF",angle=12)
    sets.sun(energy=1.35,az=142,elev=38,color="#72F8E9",angle=26,shadow=False)
    sets.plane("Amber floor",-40,-40,40,40,-.035,sets.mat("Warm gold","#FFBF3D",.78))
    sets.box("Backdrop",(0,-5,5),(25,.24,18),sets.mat("Midnight teal","#095467",.83),bevel=0)
    sets.box("Studio color stripe",(0,-4.8,2),(17,.24,.22),sets.mat("Gold edge","#EDA836",.6),bevel=.02)
    data=bpy.data.cameras.new("Cast portrait")
    cam=bpy.data.objects.new("Cast portrait",data)
    scene.collection.objects.link(cam)
    cam.location=(-3.5,12.2,6.8)
    cam.rotation_euler=(Vector((0,0,3.39))-cam.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    data.ortho_scale=7.55
    scene.camera=cam
    scene.render.engine="BLENDER_EEVEE"
    scene.eevee.taa_render_samples=8
    scene.render.resolution_x=720
    scene.render.resolution_y=960
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    output=Path("/workspace/shared/downloads/Bloxorii_Character_Preview.png")
    scene.render.filepath=str(output)
    bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    render(build())
