"""Reused canopy assets and a world-space sky for orthographic shots."""
from pathlib import Path
import math

import bpy
from mathutils import Matrix, Vector

from look_test import sets

TREE_ASSETS = Path(__file__).resolve().parent / "tree_assets"
TREE_VARIANTS = (1, 2, 4)
_tree_meshes = {}


def tree_material(name, texture, leaves=False):
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    nodes=material.node_tree.nodes
    links=material.node_tree.links
    shader=nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value=.88
    image=nodes.new("ShaderNodeTexImage")
    image.image=bpy.data.images.load(str(TREE_ASSETS/texture),check_existing=True)
    links.new(image.outputs["Color"],shader.inputs["Base Color"])
    if leaves:
        cut=nodes.new("ShaderNodeMath")
        cut.operation="GREATER_THAN"
        cut.inputs[1].default_value=.48
        links.new(image.outputs["Alpha"],cut.inputs[0])
        links.new(cut.outputs[0],shader.inputs["Alpha"])
        material.surface_render_method="DITHERED"
        material.use_transparency_overlap=False
    return material


def tree_meshes(variant):
    if variant in _tree_meshes:
        return _tree_meshes[variant]
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(TREE_ASSETS/f"NormalTree_{variant}.fbx"))
    bpy.context.view_layer.update()
    imported=[ob for ob in bpy.data.objects if ob not in before]
    models=[]
    for ob in imported:
        if ob.type!="MESH":
            continue
        mesh=ob.data.copy()
        # The mirrored FBX models bake their trunk along -Y.
        mesh.transform(Matrix.Rotation(-math.pi/2,4,"X") @ ob.matrix_world)
        models.append(mesh)
    if not models:
        raise RuntimeError(f"Tree variant {variant} imported without meshes")
    lower=min(v.co.z for mesh in models for v in mesh.vertices)
    upper=max(v.co.z for mesh in models for v in mesh.vertices)
    cx=(min(v.co.x for mesh in models for v in mesh.vertices)+max(v.co.x for mesh in models for v in mesh.vertices))/2
    cy=(min(v.co.y for mesh in models for v in mesh.vertices)+max(v.co.y for mesh in models for v in mesh.vertices))/2
    normalize=Matrix.Scale(1/(upper-lower),4) @ Matrix.Translation((-cx,-cy,-lower))
    bark=bpy.data.materials.get("Quaternius bark") or tree_material("Quaternius bark","NormalTree_Bark.png")
    leaves=bpy.data.materials.get("Quaternius leaves") or tree_material("Quaternius leaves","NormalTree_Leaves.png",True)
    for mesh in models:
        mesh.transform(normalize)
        for i,mat in enumerate(mesh.materials):
            label=mat.name.lower() if mat else mesh.name.lower()
            mesh.materials[i]=leaves if ("leav" in label or "folia" in label) else bark
    for ob in imported:
        bpy.data.objects.remove(ob,do_unlink=True)
    _tree_meshes[variant]=models
    return models


def orchard_model(variant,position,height,yaw):
    for mesh in tree_meshes(variant):
        instance=bpy.data.objects.new("Quaternius orchard tree",mesh)
        instance.location=position
        instance.scale=(height,)*3
        instance.rotation_euler.z=math.radians(yaw)
        bpy.context.scene.collection.objects.link(instance)


def sky_panel(dusk=False):
    """A distant cloud layer because orthographic world rays sample one direction."""
    mesh=bpy.data.meshes.new("Distant sky plane")
    mesh.from_pydata([(-178,-112,-95),(178,-112,-95),(178,-112,76),(-178,-112,76)],[],[(0,1,2,3)])
    mesh.update()
    ob=bpy.data.objects.new("Vibrant distant sky",mesh)
    bpy.context.scene.collection.objects.link(ob)
    material=bpy.data.materials.new("Cloud bands at dusk" if dusk else "Cloud bands in blue sky")
    material.use_nodes=True
    nodes=material.node_tree.nodes
    links=material.node_tree.links
    nodes.clear()
    coords=nodes.new("ShaderNodeTexCoord")
    uv=coords.outputs["Generated"]
    separate=nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv,separate.inputs[0])
    gradient=nodes.new("ShaderNodeValToRGB")
    gradient.color_ramp.elements[0].position=.12
    gradient.color_ramp.elements[1].position=.74
    low,high=("#ffcaad","#705ab6") if dusk else ("#89cfff","#2588e8")
    gradient.color_ramp.elements[0].color=sets.hexcol(low)
    gradient.color_ramp.elements[1].color=sets.hexcol(high)
    links.new(separate.outputs["Z"],gradient.inputs[0])
    stretch=nodes.new("ShaderNodeVectorMath")
    stretch.operation="MULTIPLY"
    stretch.inputs[1].default_value=(20,0,16)
    links.new(uv,stretch.inputs[0])
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=1.0
    noise.inputs["Detail"].default_value=3.15
    noise.inputs["Roughness"].default_value=.53
    links.new(stretch.outputs[0],noise.inputs["Vector"])
    cloud=nodes.new("ShaderNodeValToRGB")
    cloud.color_ramp.elements[0].position=.51
    cloud.color_ramp.elements[1].position=.61
    links.new(noise.outputs["Fac"],cloud.inputs[0])
    mix=nodes.new("ShaderNodeMixRGB")
    links.new(cloud.outputs["Color"],mix.inputs[0])
    links.new(gradient.outputs[0],mix.inputs[1])
    mix.inputs[2].default_value=sets.hexcol("#fff0e1" if dusk else "#ffffff")
    emission=nodes.new("ShaderNodeEmission")
    links.new(mix.outputs[0],emission.inputs[0])
    output=nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs[0],output.inputs[0])
    mesh.materials.append(material)
