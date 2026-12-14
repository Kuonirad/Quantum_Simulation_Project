"""Render an XY cross section of an exported 3D probability density in Blender."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def surface(data_file):
    """Build a mesh in physical x,y coordinates with height proportional to density."""
    data = json.loads(Path(data_file).read_text(encoding="utf-8"))
    x, y, z = (np.asarray(data[key], dtype=float) for key in "xyz")
    rho = np.asarray(data["density"], dtype=float)
    if any(a.ndim != 1 or len(a) < 2 or not np.isfinite(a).all() for a in (x, y, z)):
        raise ValueError("Invalid grid axes")
    if rho.shape != (len(x), len(y), len(z)) or not np.isfinite(rho).all() or np.any(rho < 0):
        raise ValueError("Invalid density grid")
    plane = rho[:, :, np.argmin(np.abs(z))]
    vertices = [
        (float(px), float(py), 12 * float(plane[i, j]))
        for i, px in enumerate(x)
        for j, py in enumerate(y)
    ]
    stride = len(y)
    faces = []
    for i in range(len(x) - 1):
        for j in range(len(y) - 1):
            k = i * stride + j
            faces.append((k, k + stride, k + stride + 1, k + 1))
    return vertices, faces


def render(data_file, output, samples):
    import bpy
    from mathutils import Vector

    vertices, faces = surface(data_file)
    scene = bpy.data.scenes.new("Probability density")
    mesh = bpy.data.meshes.new("Density slice")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    surface_object = bpy.data.objects.new("Density", mesh)
    scene.collection.objects.link(surface_object)
    material = bpy.data.materials.new("Surface")
    material.diffuse_color = (0.08, 0.46, 0.67, 1)
    mesh.materials.append(material)

    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    camera.location = (11, -15, 10)
    camera.rotation_euler = (
        (Vector((0, 0, 0.6)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 14
    scene.camera = camera
    light = bpy.data.lights.new("Key", type="AREA")
    light.energy, light.size = 2000, 5
    lamp = bpy.data.objects.new("Key", light)
    scene.collection.objects.link(lamp)
    lamp.location = (-3, -2, 7)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(Path(output).resolve())
    bpy.ops.render.render(write_still=True, scene=scene.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("density")
    parser.add_argument("output")
    parser.add_argument("--samples", type=int, default=32)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.samples < 1:
        parser.error("Use at least one sample")
    render(args.density, args.output, args.samples)
