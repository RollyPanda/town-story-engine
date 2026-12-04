"""Blender production sets and action tests for Don't Let Go.

Usage: blender-headless -b --python production.py -- SHOT [--stills]
Render output is isolated from the blocking cut and the original references.
"""
import argparse
import math
from pathlib import Path
import random
import shutil
import sys

import bpy
from mathutils import Vector

CLIP = Path(__file__).resolve().parent
sys.path.insert(0, str(CLIP))
from look_test import ASSETS, Kit, camera, lawn_chair, material, pose, rock, sets, sky
from scenery import TREE_VARIANTS, orchard_model, sky_panel

FPS = 24
WOOD = "#925835"
END = "#be8955"
HARDWARE = "#454655"


def linear_keys():
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for slot in action.slots:
                    bag = strip.channelbag(slot)
                    if bag:
                        for curve in bag.fcurves:
                            for point in curve.keyframe_points:
                                point.interpolation = "LINEAR"


def key(obj, frame, **state):
    for field, value in state.items():
        setattr(obj, field, value)
        obj.keyframe_insert(field, frame=frame)


def arm(rig, side, frame, pitch, twist=0):
    key(rig["joints"][f"{side} Arm"], frame,
        rotation_euler=(math.radians(pitch), 0, math.radians(twist)))


def held_apple(rig, side, name):
    apple = Kit(name)
    apple.sphere(.27, (0, 0, 0), "#d22221", scale=(1, 1, .94), rough=.25)
    apple.sphere(.19, (-.065, .026, .115), "#ea3c26", scale=(1, 1, .87), rough=.32)
    apple.cyl(.029, .19, (0, .015, .26), "#684427", rot=(11, 18, 0))
    apple.sphere(.135, (.09, .018, .30), "#589e37", scale=(1, .46, .18))
    apple.root.parent = rig["parts"][f"{side} Arm"]
    # The imported R6 arm is a two-stud block centered at its part origin.
    # Bring the fruit to the end of that block, where the hand is drawn.
    apple.root.location = (0, .10, -1.20)
    return apple.root


def face_at(rig, name, frame, scene):
    texture = bpy.data.images.load(
        str(ASSETS / "generated/faces_classic" / f"{name}.png"), check_existing=True
    )
    image_node = next(n for n in rig["parts"]["Head"].active_material.node_tree.nodes
                      if n.type == "TEX_IMAGE")
    return frame, image_node, texture


def focus(cam, at, eye, frame):
    eye=Vector(eye)
    target=Vector(at)
    rotation=(target-eye).to_track_quat("-Z","Y")
    if cam.rotation_mode!="QUATERNION":
        cam.rotation_mode="QUATERNION"
    elif rotation.dot(cam.rotation_quaternion)<0:
        rotation.negate()
    # Orthographic cameras can start below the ground at the bottom of
    # the portrait frame. Back away on the same sightline.
    safe_eye=target+2*(eye-target)
    key(cam,frame,location=safe_eye,rotation_quaternion=rotation)


def branch(kit, start, end, width, color):
    start, end = Vector(start), Vector(end)
    delta = end - start
    rot = tuple(math.degrees(a) for a in delta.to_track_quat("Z", "Y").to_euler())
    return kit.cyl(width, delta.length, (start+end)/2, color, rot=rot, r2=width*.58, sides=8)


def orchard_tree(kit, x, y, height, seed):
    rng = random.Random(seed)
    bark = "#745035"
    branch(kit, (x,y,-.07), (x+.17,y,height), height*.098, bark)
    for i in range(5):
        angle = i*math.tau/5+.4
        offset = Vector((math.cos(angle), math.sin(angle), 0))
        tip=Vector((x,y,height*.84)) + offset * height*.39
        branch(kit,(x,y,height*.56),tip,height*.043,bark)
        for _ in range(5):
            p=tip+Vector((rng.uniform(-.56,.56),rng.uniform(-.56,.56),rng.uniform(-.12,.85)))
            kit.sphere(rng.uniform(.53,.92),p,rng.choice(("#508443","#6d9c3f","#89b44f","#608b34")),
                       scale=(1.02,.94,.76),rough=.95)
        apple_position=tip+offset*.21+Vector((0,0,-.40))
        kit.sphere(.17,apple_position,"#c73226",rough=.39)
    for angle in (0.2,1.4,2.9,4.6):
        branch(kit,(x+math.cos(angle)*.62,y+math.sin(angle)*.62,-.02),(x,y,.51),.10,bark)


def green_bank(scene,dusk=False):
    sky(scene,"day")
    sky_panel(dusk)
    grass=sets._noise_mat("Orchard grass","#538a2a","#93bc53",scale=175,bump=.14,detail=3)
    sets.plane("Orchard floor",-170,-27,170,170,0,grass)
    fruit=Kit("Apples under the orchard canopies")
    for i,(x,y,h) in enumerate([(-5,-5,5.5),(4.5,-7,5.9),(-9,-11,5.1),(9,-13,5.4),
                                (-1,-13,6.4),(-5,-22,6),(4,-24,5.4),(-14,-21,6.1)]):
        orchard_model(TREE_VARIANTS[i%len(TREE_VARIANTS)],(x,y,0),h,24+i*55)
        # Apples keep the location readable as an orchard. The trunks,
        # branches and entire leaf canopy come from the imported model.
        for dx,dy,height in [(-.84,.90,.55),(.62,1.06,.61),(.30,.45,.72)]:
            fruit.sphere(.15,(x+dx,y+dy,h*height),"#d94731",rough=.45)
    shrubs=sets.Batch("Dry stone orchard boundary")
    rng=random.Random(18)
    for x in range(-16,17):
        for row in range(2):
            shrubs.box((x+.4*row,-17, .27+.42*row),(rng.uniform(.8,1.12),.59,.44),
                       material(rng.choice(("#7c8072","#858779","#a2a397"))),rng.uniform(-10,10))
    shrubs.build()
    for x,y,z,r in [(-28,-31,-6.3,22),(-2,-34,-8.3,20),(22,-33,-7.3,24)]:
        mound=rock((x,y,z),r,False)
        mound.data.materials[0]=material("#7fae84")
        mound.scale.z=.40
    flowers=sets.Batch("Sunlit meadow details")
    for i in range(85):
        x,y=rng.uniform(-12,12),rng.uniform(-15,5)
        if abs(x)<3 and y>0:
            continue
        height=rng.uniform(.11,.3)
        flowers.box((x,y,height/2),(.035,.038,height),material("#54863c"),rng.uniform(0,80))
        flowers.box((x,y,height),(.13,.12,.055),material(rng.choice(("#edd36a","#f8e2a3","#ead7e8"))))
    flowers.build()


def catch_wall():
    # Boulder lane is at y=0. Outboard walking route is around the end at y=4.2.
    kit=Kit("Braced timber catch wall")
    for y in (-3,-1.5,0,1.5,3):
        kit.box((.56,.54,4.02),(0,y,1.99),WOOD,bevel=.09)
        kit.box((.76,.72,.48),(0,y,.23),"#777b78")
        branch(kit,(1.65,y,.13),(.19,y,2.75),.19,WOOD)
        for height in (.86,1.75,2.66,3.46):
            kit.cyl(.08,.15,(-.39,y,height),HARDWARE,rot=(0,90,0),sides=8)
    for i in range(5):
        color=WOOD if i%2 else END
        kit.box((.43,6.35,.66),(-.19,0,.43+i*.69),color,bevel=.06)
        for y in (-2.1,-.6,.9,2.2):
            kit.box((.016,.51,.035),(-.412,y,.55+i*.69),"#714321",bevel=.008)


def orchard_impact(scene):
    green_bank(scene)
    catch_wall()
    radius=1.34
    distance=4.1
    stone=rock((-5.85,0,radius),radius)
    # Keep the whole rotated mesh clear of the wall and supported by the ground.
    extent=max((v.co.length for v in stone.data.vertices))
    stop=-.405-extent
    for frame in range(1,19):
        fraction=(frame-1)/17
        stone.rotation_euler=(0,distance*fraction/radius,0)
        z=-min((stone.rotation_euler.to_matrix()@v.co).z for v in stone.data.vertices)
        key(stone,frame,location=(stop-distance*(1-fraction),0,z),rotation_euler=stone.rotation_euler.copy())
    grandma=pose("grandma",(1.43,3.1,0),yaw=14,size=.89,face="neutral")
    fruit=held_apple(grandma,"Right","Apple Grandma brings around the wall")
    arm(grandma,"Right",1,43)
    arm(grandma,"Right",44,43)
    arm(grandma,"Right",55,75)
    arm(grandma,"Right",100,75)
    # Quick steps around the end, then a planted stop. No motion before frame 21.
    for frame,x,y,angle in [(1,2.25,3.1,0),(20,2.25,3.1,0),(24,2.22,3.65,22),
                             (28,1.93,4.17,-24),(32,1.21,4.58,21),(36,.38,4.6,0)]:
        key(grandma["root"],frame,location=(x,y,.045 if angle else 0))
        for side,sign in (("Left",1),("Right",-1)):
            key(grandma["joints"][f"{side} Leg"],frame,
                rotation_euler=(math.radians(sign*angle),0,0))
    kit=pose("remy",(-2.55,4.52,0),yaw=-58,size=.72,face="worried")
    arm(kit,"Left",1,10)
    arm(kit,"Left",55,10)
    arm(kit,"Left",65,54)
    arm(kit,"Left",100,54)
    face_events=[
        face_at(kit,"shock",18,scene),face_at(kit,"worried",29,scene),
        face_at(kit,"shock",39,scene),face_at(kit,"neutral",65,scene),
        face_at(grandma,"neutral",23,scene),face_at(grandma,"grin",65,scene),
    ]
    cam=camera(scene,(-1.8,.7,2.15),(-10.2,16,6.0),13)
    for f,target,eye,span in [(1,(-2.1,.45,2.3),(-10.2,16,6.0),13),
                             (18,(-1.65,.45,2.25),(-10.2,16,6.0),13),
                             (31,(-1.45,3.65,2.35),(-3.5,23,6.0),11.5),
                             (54,(-1.21,4.22,2.45),(1.25,24,5.5),10.7),
                             (100,(-1.21,4.22,2.45),(1.25,24,5.5),10.7)]:
        focus(cam,target,eye,f)
        key(cam.data,f,ortho_scale=span)
    return 72, face_events, (grandma,kit,fruit,stone,stop)


def dining(scene):
    settings=sets.look_for("dining_room","room")
    sets.build("dining_room",scene,settings)
    # Keep the set's wall treatment, windows, cabinet lights and cutaways.
    # Replace the ambiguous dinner props with plated, recognizable food.
    for ob in scene.objects:
        if ob.name.startswith(("table", "dr_ceiling","dr_front")):
            ob.hide_render=True
    wood=Kit("Dinner table and patterned runner")
    wood.box((10,4.2,.35),(0,-6.4,2.81),"#6c412a")
    for x in (-4.45,4.45):
        for y in (-8.12,-4.62):wood.box((.43,.43,2.7),(x,y,1.38),"#74452b")
    wood.box((9.88,1.24,.03),(0,-6.4,3),"#ab253f")
    for x in range(-4,5):
        wood.box((.067,1.24,.034),(x,-6.4,3.025),"#e9bd83")
    meal=Kit("Plates, roast chicken, bread rolls, peas and water")
    for x in (-2.32,2.32):
        meal.cyl(.88,.12,(x,-7.58,3.075),"#edebdc",sides=32)
        meal.torus(.80,.045,(x,-7.58,3.14),"#45716e",seg=32)
        meal.cyl(.18,.47,(x+.77,-6.88,3.29),"#89b5bf",r2=.208)
        meal.box((.73,.07,.047),(x+1.05,-7.58,3.067),"#aab0a9")
    meal.cyl(1.02,.11,(0,-6.25,3.09),"#edebdc",sides=36)
    meal.sphere(.70,(0,-6.25,3.52),"#c47331",scale=(1.05,.78,.66))
    for x in (-.58,.58):
        meal.sphere(.27,(x,-6.11,3.47),"#ac5827",scale=(.93,1.4,.8))
        meal.cyl(.06,.23,(x,-5.76,3.45),"#ffeed4",rot=(90,0,0))
    for x,col in [(-2.05,"#c88747"),(2.05,"#86ad41")]:
        meal.cyl(.58,.14,(x,-5.83,3.107),"#acced0",sides=24)
        for i in range(7):
            angle=i*math.tau/7
            meal.sphere(.093 if x>0 else .165,(x+.31*math.cos(angle),-5.83+.31*math.sin(angle),3.25),col)
    decor=Kit("Curtains, window crossbars and framed botanical prints")
    for x in (-3.55,3.55):
        for j in range(5):
            decor.box((.33,.25,5.1),(x+j*.29-.58,-12.2,6.1),"#b15748")
    decor.box((5.2,.15,.15),(0,-12.4,6.0),"#fff2d9")
    for x in (-6.6,6.6):
        decor.box((1.52,.18,1.92),(x,-12.1,5.95),"#714b31")
        decor.box((1.28,.06,1.64),(x,-11.98,5.95),"#eae7cf")
        branch(decor,(x-.22,-11.93,5.38),(x+.21,-11.93,6.55),.044,"#6f8a55")
    grandma=pose("grandma",(-2.2,-9.69,.72),yaw=-29,face="grin",arms=(26,47),seated=True)
    mom=pose("mom",(2.23,-9.70,.72),yaw=31,face="grin",arms=(22,31),seated=True)
    for rig in (mom,grandma):
        for side in ("Left","Right"):
            rig["joints"][f"{side} Leg"].rotation_euler.x=math.radians(66)
    chair=Kit("Dining chair backs")
    for x in (-2.2,2.23):
        chair.box((1.8,1.5,.21),(x,-9.7,2.60),"#795031")
        chair.box((1.97,.18,2.6),(x,-10.34,2.35),"#795031")
    arm(grandma,"Right",1,36)
    arm(grandma,"Right",14,53)
    arm(grandma,"Right",61,53)
    key(mom["joints"]["Head"],1,rotation_euler=(0,0,0))
    key(mom["joints"]["Head"],13,rotation_euler=(.13,0,.12))
    key(mom["joints"]["Head"],24,rotation_euler=(0,0,.12))
    cam=camera(scene,(.1,-7.1,4.05),(1,22,10.9),12.2)
    sets.update_cutaways(cam.location)
    for ob in scene.objects:
        if ob.name.startswith(("dr_ceiling","dr_front","table")):
            ob.hide_render=True
    return 42, [], ()


def orchard_reveal(scene):
    green_bank(scene)
    for x,y,avatar in [(-3.9,-2.9,"fogg"),(3.9,-3.1,"dad_rain"),
                       (-5.1,-7.6,"theo"),(.1,-9.4,"nora"),(5.13,-8,"gary")]:
        lawn_chair(x,y,avatar)
    grandma=pose("grandma",(-1.2,.2,0),yaw=-51,size=.89,face="grin")
    kit=pose("remy",(1.12,-.05,0),yaw=48,size=.72,face="neutral")
    fruit=held_apple(kit,"Left","Kit's apple after the handoff")
    arm(kit,"Left",1,52)
    arm(grandma,"Left",1,43)
    arm(grandma,"Left",13,64)
    arm(grandma,"Left",18,58)
    arm(grandma,"Left",72,58)
    cam=camera(scene,(0,-1.3,2.83),(1.1,23.5,7.8),15.8)
    focus(cam,(0,-1.3,2.83),(1.1,23.5,8.5),1)
    focus(cam,(0,-1.65,2.98),(1.4,33.5,8.7),18)
    key(cam.data,1,ortho_scale=15.6)
    key(cam.data,18,ortho_scale=19.4)
    return 72,[],()


def mountain_terrain(scene):
    sky(scene,"day")
    sky_panel()
    trail=sets._noise_mat("Granular trail","#756963","#a28a78",scale=110,
                          speck="#a29b8e",speck_scale=120,bump=.38,detail=4)
    y_max=13
    sweep=sets.box("Mountain bedrock",(0,0,-3),(88,36,6),trail,bevel=.03)
    slope=math.radians(17)
    sweep.rotation_euler.y=slope
    intercept=3/math.cos(slope)-3
    def surface(x):
        return intercept-math.tan(slope)*x
    rng=random.Random(27)
    for idx in range(10):
        x=-14+idx*3.3
        flank=rock((x,-5.9,surface(x)-.22),rng.uniform(2.3,3.9),False)
        flank.scale=(1.02,1.1,rng.uniform(.71,1.3))
    grit=sets.Batch("Scree on the shoulder")
    for i in range(160):
        x,y=rng.uniform(-25,25),rng.choice((-1,1))*rng.uniform(2.6,y_max)
        r=rng.uniform(.08,.32)
        grit.box((x,y,surface(x)+r*.44),(r*1.9,r*1.2,r*.92),
                 material(rng.choice(("#8d7d6e","#b9a991","#716867"))),rng.uniform(0,75))
    grit.build()
    for x,y,z,r in [(-29,-25,-13,16),(-17,-38,-22,20),(8,-51,-30,24),(26,-47,-23,15)]:
        mass=rock((x,y,z),r,False)
        mass.scale=(.93,.73,.84)
        mass.data.materials[0]=material("#8eaac4")
    return surface


def scree(scene):
    surface=mountain_terrain(scene)
    stone=rock((0,0,0),1.53)
    # Every spin has a new support point. Lift by exactly that amount on the sloping trail.
    for frame in range(1,61):
        t=max(0,(frame-8)/52)
        x=-4+14*t**1.55
        # +X is downhill (screen left from the camera on +Y). About +Y,
        # a positive spin moves the top downhill and the contact point back.
        r=(x+4)/1.48
        stone.rotation_euler=(0,r,0)
        rotated=[stone.rotation_euler.to_matrix()@v.co for v in stone.data.vertices]
        height=max(surface(x+v.x)-v.z for v in rotated)
        key(stone,frame,location=(x,0,height),rotation_euler=stone.rotation_euler.copy())
    cam=camera(scene,(-3,0,1.8),(0,22,7.9),13.1)
    focus(cam,(-3,0,1.8),(0,22,7.9),1)
    focus(cam,(5.1,0,.36),(5.8,22,7.1),46)
    focus(cam,(9.5,0,-.63),(10.1,22,6.16),60)
    return 60,[],(stone,surface)


SHOTS = {"wall": orchard_impact, "dinner": dining, "orchard": orchard_reveal, "roll": scree}
STATIC_FROM={"dinner":24,"orchard":18}


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE"
    scene.render.fps=FPS
    scene.render.resolution_x, scene.render.resolution_y = (360,640)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.eevee.taa_render_samples=4
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    return scene


def check_wall(scene, actors):
    grandma,kit,apple,stone,stop=actors
    for frame in range(1,scene.frame_end+1):
        scene.frame_set(frame)
        assert apple.parent == grandma["parts"]["Right Arm"]
        hand=grandma["parts"]["Right Arm"]
        assert (apple.matrix_world.translation-hand.matrix_world@Vector((0,.10,-1))).length < .23
        assert (stone.matrix_world.translation.x <= stop+1e-4), frame
        assert min((stone.matrix_world@v.co).z for v in stone.data.vertices) > -.0002, frame
        for rig in (grandma,kit):
            for side in ("Left","Right"):
                leg=rig["parts"][f"{side} Leg"]
                floor=min((leg.matrix_world@Vector(v)).z for v in leg.bound_box)
                assert floor > -.075, (frame,leg.name,floor)


def check_slope(scene, rolling):
    rock_object,surface=rolling
    previous=None
    for frame in range(1,scene.frame_end+1):
        scene.frame_set(frame)
        vertices=(rock_object.matrix_world@v.co for v in rock_object.data.vertices)
        clearance=min(point.z-surface(point.x) for point in vertices)
        assert abs(clearance)<.0004,(frame,clearance)
        current=(rock_object.location.x,rock_object.rotation_euler.y)
        if previous is not None and abs(current[0]-previous[0])>1e-5:
            assert (current[0]-previous[0])*(current[1]-previous[1])>0,frame
        previous=current


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("shot",choices=SHOTS)
    parser.add_argument("--stills",action="store_true")
    parser.add_argument("--last",type=int)
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--check-only",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene=setup()
    scene.frame_start=1
    scene.frame_end,faces,actors=SHOTS[args.shot](scene)
    for light in bpy.data.lights:
        if hasattr(light,"use_shadow_jitter"):
            light.use_shadow_jitter=False
    linear_keys()
    if args.shot=="wall":
        check_wall(scene,actors)
        print("QC: all wall frames passed foot height, apple attachment and boulder clearance checks",flush=True)
    elif args.shot=="roll":
        check_slope(scene,actors)
        print("QC: every rolling frame maintains boulder contact with the slope",flush=True)
    if args.check_only:
        sys.exit(0)
    if args.last:
        scene.frame_end=min(scene.frame_end,args.last)

    def switch_faces(scn, *_):
        for start,node,image in faces:
            if scn.frame_current>=start:
                node.image=image
    bpy.app.handlers.frame_change_pre.append(switch_faces)
    output=CLIP/"production"/args.shot
    output.mkdir(parents=True,exist_ok=True)
    if args.stills:
        for frame in (8,20,min(53,scene.frame_end-1),scene.frame_end):
            scene.frame_set(frame)
            scene.render.filepath=str(output/f"check_{frame:03}.png")
            bpy.ops.render.render(write_still=True)
    else:
        planned_end=scene.frame_end
        scene.frame_end=min(planned_end,STATIC_FROM.get(args.shot,planned_end))
        if args.resume:
            while scene.frame_start <= scene.frame_end:
                image=output/f"{scene.frame_start:04d}.png"
                if not image.is_file() or image.stat().st_size<4096:
                    break
                scene.frame_start+=1
        scene.render.filepath=str(output)+"/"
        if scene.frame_start<=scene.frame_end:
            bpy.ops.render.render(animation=True)
        if planned_end>scene.frame_end:
            held_image=output/f"{scene.frame_end:04d}.png"
            for frame in range(scene.frame_end+1,planned_end+1):
                shutil.copyfile(held_image,output/f"{frame:04d}.png")
