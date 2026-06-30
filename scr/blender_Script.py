import math
import bpy
import sys
import os
import numpy as np
from mathutils import Vector, Matrix


# =========================
# INPUT
# =========================

argv = sys.argv

# Alles nach "--" auslesen
argv = argv[argv.index("--") + 1:]


obj_path = argv[0]

offset = float(argv[1])


export_dir = os.path.dirname(obj_path)
export_path = os.path.join(export_dir, "Grid.obj")


# =========================
# CLEAN SCENE
# =========================
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# =========================
# IMPORT
# =========================
bpy.ops.wm.obj_import(filepath=obj_path)

obj = bpy.context.selected_objects[0]
mesh = obj.data

# =========================
# POINT CLOUD
# =========================
coords = np.array([obj.matrix_world @ v.co for v in mesh.vertices])

center = coords.mean(axis=0)

# =========================
# OUTLIER REMOVAL (stable)
# =========================
dist = np.linalg.norm(coords - center, axis=1)
filtered = coords[dist < np.percentile(dist, 90)]

# =========================
# PCA (plane normal)
# =========================
cov = np.cov(filtered - filtered.mean(axis=0), rowvar=False)
eigvals, eigvecs = np.linalg.eigh(cov)

normal = eigvecs[:, 0]
normal = normal / np.linalg.norm(normal)

n = Vector(normal)

# =========================
# FLIP FIX (Hauptproblem!)
# =========================
WORLD_UP = Vector((0, 0, 1))

if n.dot(WORLD_UP) < 0:
    n = -n

# =========================
# PLANE BASIS (stable)
# =========================
world_right = Vector((1, 0, 0))

tangent = world_right - n * world_right.dot(n)
if tangent.length < 1e-6:
    tangent = Vector((0, 1, 0)) - n * n.y

tangent.normalize()
bitangent = n.cross(tangent).normalized()

# =========================
# ROTATION MATRIX
# =========================
rot = Matrix((
    (tangent.x, bitangent.x, n.x),
    (tangent.y, bitangent.y, n.y),
    (tangent.z, bitangent.z, n.z),
)).to_4x4()

# =========================
# GRID SIZE (FIXED)
# =========================
x_size = np.percentile(coords[:, 0], 95) - np.percentile(coords[:, 0], 5)
z_size = np.percentile(coords[:, 2], 95) - np.percentile(coords[:, 2], 5)

grid_size = max(x_size, z_size)

# =========================
# CREATE GRID
# =========================
bpy.ops.mesh.primitive_grid_add(
    x_subdivisions=50,
    y_subdivisions=50,
    size=30
)

grid = bpy.context.active_object
grid.name = "Grid"

# 🔥 FIX: correct scale (NO magic multiplier)
grid.scale = (grid_size * 0.5, grid_size * 0.5, 1)

# =========================
# APPLY ROTATION FIRST
# =========================
grid.matrix_world = rot

grid.rotation_euler = (
    grid.rotation_euler.x ,
    grid.rotation_euler.y + math.radians(180),
    grid.rotation_euler.z 
)

# =========================
# APPLY POSITION
# =========================
grid.location = Vector(center) + n * offset

# =========================
# EXPORT
# =========================
bpy.ops.object.select_all(action='DESELECT')
grid.select_set(True)
grid.rotation_euler[2] = math.radians(180)
bpy.context.view_layer.objects.active = grid

bpy.ops.wm.obj_export(
    filepath=export_path,
    export_selected_objects=True
    
)
bpy.ops.wm.save_mainfile(filepath=os.path.join(export_dir, "Grid.blend"))


print("Exportiert:", export_path)