"""Model the gecko's accessories in Blender and save each as a cut-out that lines up with ../gecko.png.

blender -b --factory-startup -P wallpapers/gecko/accessories.py -- [--draft] [--out DIR] [name ...]
"""

import argparse
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector, noise
import numpy as np

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1920, 1088
TAU = math.tau


# Scene: one unit is 100 picture pixels, x right, z up, the camera looks along +y.

def at(x, y, depth=0.0):
    return Vector((x / 100, depth, -y / 100))


def material(color, rough=0.55, metal=0.0, glow=0.0):
    name = f"{color} {rough} {metal} {glow}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    srgb = [int(color[n:n + 2], 16) / 255 for n in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    made = bpy.data.materials.new(name)
    inputs = made.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value = (*linear, 1)
    inputs["Roughness"].default_value = rough
    inputs["Metallic"].default_value = metal
    inputs["Emission Color"].default_value = (*linear, 1)
    inputs["Emission Strength"].default_value = glow
    return made


GOLD = ("#E9B94E", 0.32, 0.55)


def mesh(vertices, faces, colors, place=Matrix(), pick=None, smooth=True, thick=0.0):
    """Add a mesh. `colors` is one color or several; `pick` maps a face index to one of them."""
    colors = colors if isinstance(colors, list) else [colors]
    data = bpy.data.meshes.new("part")
    data.from_pydata([place @ Vector(v) for v in vertices], [], faces)
    for color in colors:
        data.materials.append(material(*(color if isinstance(color, tuple) else (color,))))
    for index, face in enumerate(data.polygons):
        face.use_smooth = smooth
        face.material_index = pick(index) if pick else 0
    made = bpy.data.objects.new("part", data)
    bpy.context.collection.objects.link(made)
    if thick:
        solid = made.modifiers.new("thick", "SOLIDIFY")
        solid.thickness, solid.offset = thick, 0
    return made


def grid(rows, columns, closed):
    wrap = columns if closed else columns - 1
    return [(r * columns + c, r * columns + (c + 1) % columns, (r + 1) * columns + (c + 1) % columns,
             (r + 1) * columns + c) for r in range(rows - 1) for c in range(wrap)]


def spline(points, steps):
    """Catmull-Rom through points of any dimension."""
    points = [np.array(p, float) for p in points]
    points = [2 * points[0] - points[1], *points, 2 * points[-1] - points[-2]]
    out = []
    for a, b, c, d in zip(points, points[1:], points[2:], points[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [*out, points[-2]]


def lathe(profile, colors, place=Matrix(), shape=None, pick=None, columns=128):
    """Turn (radius, height) pairs round the z axis; `shape` may move each point."""
    rows = [Vector((r * math.cos(TAU * c / columns), r * math.sin(TAU * c / columns), z))
            for r, z in profile for c in range(columns)]
    return mesh([shape(v) for v in rows] if shape else rows, grid(len(profile), columns, True), colors, place,
                (lambda i: pick(i // columns)) if pick else None)


def sweep(points, colors, place=Matrix(), steps=14, columns=40, rib=(0, 0.0), flat=1.0, pick=None):
    """Draw a tube through (x, y, z, radius) points; `rib` is (ribs round the tube, their depth)."""
    path = spline(points, steps)
    centers, radii = [Vector(p[:3]) for p in path], [max(float(p[3]), 0.001) for p in path]
    side, vertices = Vector((0, 1, 0)), []
    for i, center in enumerate(centers):
        ahead = (centers[min(i + 1, len(centers) - 1)] - centers[max(i - 1, 0)]).normalized()
        side = (side - ahead * side.dot(ahead)).normalized()
        across = ahead.cross(side)
        for c in range(columns):
            turn = TAU * c / columns
            radius = radii[i] * (1 + rib[1] * math.cos(rib[0] * turn))
            vertices.append(center + radius * (math.cos(turn) * side * flat + math.sin(turn) * across))
    faces = grid(len(centers), columns, True)
    faces += [tuple(range(columns)), tuple(range(len(vertices) - columns, len(vertices)))]
    along = np.cumsum([(b - a).length for a, b in zip(centers, centers[1:])])
    return mesh(vertices, faces, colors, place, (lambda i: pick(along[min(i // columns, len(along) - 1)] / along[-1])) if pick else None)


def ball(center, radius, color, place=Matrix(), scale=(1, 1, 1), turn=(0, 0, 0), fluff=0.0):
    rows, columns, vertices = 48, 64, []
    local = Matrix.Translation(center) @ Euler(turn).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    for r in range(rows):
        for c in range(columns):
            up, round_ = math.pi * r / (rows - 1), TAU * c / columns
            v = Vector((math.sin(up) * math.cos(round_), math.sin(up) * math.sin(round_), math.cos(up)))
            size = radius * (1 + fluff * noise.noise(v * 5 + Vector(center)) + fluff * 0.7 * noise.noise(v * 11))
            vertices.append(local @ (v * size))
    return mesh(vertices, grid(rows, columns, True), color, place)


def ring(radius, thick, color, place=Matrix(), height=0.0, tall=1.0, fluff=0.0, shape=None):
    rows, columns, vertices = 200, 28, []
    for r in range(rows):
        for c in range(columns):
            turn, tube = TAU * r / rows, TAU * c / columns
            v = Vector((math.cos(turn), math.sin(turn), 0))
            spot = v * radius + Vector((0, 0, tube))
            size = thick * (1 + fluff * noise.noise(spot * 4) + fluff * 0.7 * noise.noise(spot * 9))
            v = v * (radius + size * math.cos(tube)) + Vector((0, 0, height + tall * size * math.sin(tube)))
            vertices.append(shape(v) if shape else v)
    faces = [tuple(n % len(vertices) for n in f) for f in grid(rows + 1, columns, True)]
    return mesh(vertices, faces, color, place)


def petal(length, width, color, place=Matrix(), cup=0.3, curl=0.2, tip=1.0):
    """A leaf or petal growing along +z from the origin, its face towards -y."""
    rows, columns, vertices = 24, 17, []
    for r in range(rows):
        u = r / (rows - 1)
        half = width / 2 * math.sin(math.pi * u ** 0.75) ** (0.65 * tip) if 0 < u < 1 else 0.004
        for c in range(columns):
            v = 2 * c / (columns - 1) - 1
            vertices.append((v * half, -cup * half * v * v * 2 - curl * length * u * u, length * u))
    return mesh(vertices, grid(rows, columns, False), color, place, thick=0.025)


def plate(outline, color, place=Matrix(), depth=0.1):
    """A flat shape in the x-z plane with soft edges."""
    curve = bpy.data.curves.new("plate", "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = depth / 2, 0.03, 4
    line = curve.splines.new("POLY")
    line.points.add(len(outline) - 1)
    for point, (x, z) in zip(line.points, outline):
        point.co = (x, z, 0, 1)
    line.use_cyclic_u = True
    curve.materials.append(material(*(color if isinstance(color, tuple) else (color,))))
    made = bpy.data.objects.new("plate", curve)
    made.matrix_world = place @ Matrix.Rotation(math.pi / 2, 4, "X")
    bpy.context.collection.objects.link(made)


def move(x=0.0, y=0.0, z=0.0, tilt=0.0, lean=0.0, spin=0.0, size=1.0):
    """tilt: clockwise on screen, lean: top towards the viewer, spin: round its own axis (degrees)."""
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(tilt), 4, "Y")
            @ Matrix.Rotation(math.radians(lean), 4, "X") @ Matrix.Rotation(math.radians(spin), 4, "Z")
            @ Matrix.Scale(size, 4))


def head(x=1030, y=240, tilt=9, lean=17, size=1.0):
    return Matrix.Translation(at(x, y)) @ move(tilt=tilt, lean=lean, size=size)


# The waving hand: a stick runs behind the palm and out between two fingers.
HAND, GAP = at(400, 610), at(300, 324)


def stick(color, top=GAP, thick=0.055):
    sweep([(*(HAND + (HAND - top) * 0.28), thick), (*HAND, thick), (*top, thick)], color)
    return Matrix.Translation(top) @ move(tilt=math.degrees(math.atan2(top.x - HAND.x, top.z - HAND.z)))


# Hats

def santa_hat():
    place = head(1015, 250, 5, size=.92)
    red = ("#C93A34", 0.75)
    sweep([(0, 0, -.1, 1.36), (0, 0, .45, 1.26), (-.12, 0, 1.0, .98), (-.5, 0, 1.42, .68), (-1.05, 0, 1.52, .46),
           (-1.6, 0, 1.24, .3), (-1.95, 0, .72, .16)], red, place, columns=64)
    ring(1.4, .3, ("#F4ECE0", .95), place, fluff=.32)
    ball((-2.0, -.05, .42), .36, ("#F4ECE0", .95), place, fluff=.5)


def party_hat(cone, dots, puff):
    place = head(1050, 246, 14, size=.82)
    lathe([(1.08, -.15), (1.04, 0), (.02, 2.05)], (cone, .5), place)
    for row, (height, count) in enumerate([(.28, 9), (.78, 7), (1.24, 5), (1.62, 3)]):
        radius = 1.06 * (1 - height / 2.07)
        for n in range(count):
            turn = TAU * (n + row * .5) / count
            ball((radius * math.cos(turn), radius * math.sin(turn), height), .13, (dots[(n + row) % len(dots)], .5), place,
                 scale=(1, 1, .9))
    ring(1.08, .13, (puff, .9), place, fluff=.6)
    ball((0, 0, 2.08), .27, (puff, .9), place, fluff=.6)


def witch_hat():
    place, felt = head(1025, 246, 7, size=.95), ("#4A3566", .8)
    wave = lambda v: v + Vector((0, 0, .1 * math.sin(3 * math.atan2(v.y, v.x)) * max(0, v.length - 1.1)))
    lathe([(1.0, .06), (1.7, .04), (2.3, -.04), (2.38, -.08), (2.3, -.12), (1.7, -.04), (1.0, -.04)], felt, place, wave)
    sweep([(0, 0, -.05, 1.22), (0, 0, .5, .98), (.05, 0, 1.05, .68), (-.08, 0, 1.5, .42), (-.42, 0, 1.75, .24), (-.85, 0, 1.68, .05)],
          felt, place, columns=64)
    lathe([(1.22, .06), (1.25, .1), (1.13, .38), (1.09, .4)], ("#E8883A", .55), place)
    buckle(place, 1.24, .24, .5)


def buckle(place, radius, height, size):
    for x, z, w, h in [(0, .4, 1, .2), (0, -.4, 1, .2), (-.42, 0, .2, 1), (.42, 0, .2, 1)]:
        x, z, w, h = (n * size for n in (x, z, w, h))
        plate([(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)], GOLD,
              place @ move(0, -radius, height, lean=-12), .06)


def leaf_hat():
    place, straw = head(1035, 222, 9, 17), ("#E6CB8E", .7)
    lathe([(.001, 1.5), (.05, 1.48), (2.5, .05), (2.56, 0), (.05, 1.38)], straw, place,
          lambda v: v * (1 + .008 * math.cos(72 * math.atan2(v.y, v.x))), columns=360)
    for n in range(1, 12):
        ring(.05 + n * .21, .022, ("#CBA763", .7), place, 1.49 - n * .1225)
    ring(2.58, .05, ("#B98E4C", .6), place, -.02)


def bunny_ears():
    for x, tilt, length in [(1052, -7, 1.08), (1122, 15, 1.0)]:
        place = head(x, 268, tilt, 0)
        ball((0, 0, length), 1, ("#F1E6DA", .9), place, scale=(.4, .18, length))
        ball((0, -.13, length * .96), 1, ("#EBA7AE", .8), place, scale=(.24, .11, length * .78))


def top_hat():
    place, felt = head(1035, 244, 10), ("#3E9A5B", .75)
    lathe([(1.0, .06), (1.7, .1), (1.82, .06), (1.7, .0), (1.0, -.04)], felt, place)
    lathe([(1.16, 0), (1.12, .4), (1.12, 1.0), (1.22, 1.5), (1.18, 1.58), (.02, 1.6)], felt, place)
    lathe([(1.17, .06), (1.21, .1), (1.17, .46), (1.13, .48)], ("#1F2B22", .6), place)
    buckle(place, 1.2, .28, .52)


def cowboy_hat():
    place, felt = head(1035, 240, 9, 15), ("#B98450", .8)
    curl = lambda v: v + Vector((0, 0, .5 * (abs(v.x) / 2.4) ** 2.4))
    lathe([(1.0, .06), (1.8, .04), (2.4, .02), (2.47, -.02), (2.4, -.06), (1.8, -.04), (1.0, -.04)], felt, place, curl)
    crease = lambda v: Vector((v.x * (1 - .1 * v.z), v.y, v.z - .34 * math.exp(-(v.x / .36) ** 2) * max(0, v.z - .5)))
    lathe([(1.26, -.02), (1.22, .3), (1.16, .8), (1.08, 1.15), (.92, 1.4), (.6, 1.5), (.3, 1.52), (.01, 1.52)], felt, place, crease)
    lathe([(1.27, .06), (1.3, .1), (1.27, .32), (1.22, .34)], ("#5E3A24", .6), place)
    buckle(place, 1.3, .21, .3)


def straw_hat():
    place, straw = head(1035, 240, 9, 16), ("#E4BF72", .75)
    brim = []
    for n in range(12):
        brim += [(1.05 + n * .11, .05 - n * .008), (1.13 + n * .11, .085 - n * .008)]
    lathe([*brim, (2.4, -.06), (1.0, -.06)], straw, place)
    dome = [(1.2 * math.cos(a) ** .62 + .01, 1.12 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 30)]
    lathe([(r * (1 + .012 * (i % 2)), z) for i, (r, z) in enumerate(dome)], straw, place)
    lathe([(1.2, .02), (1.25, .06), (1.23, .34), (1.17, .36)], ("#B5452F", .6), place)


def hard_hat():
    place, shell = head(1030, 242, 8, 14), ("#F0B433", .3)
    lathe([(1.45 * math.cos(a) + .001, 1.3 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 24)], shell, place)
    lathe([(1.4, .08), (1.6, .04), (1.72, -.02), (1.6, -.06), (1.38, -.04)], shell, place,
          lambda v: Vector((v.x, v.y * (1.18 if v.y < 0 else 1), v.z - (.08 * v.y ** 2 / 2 if v.y < 0 else 0))))
    for x, high in [(-.42, 1.27), (0, 1.36), (.42, 1.27)]:
        reach = math.sqrt(1 - (x / 1.45) ** 2)
        sweep([(x, -1.47 * reach * math.cos(a), high * math.sin(a) * (1.02 if x == 0 else .99), .11)
               for a in np.linspace(.12, math.pi - .12, 9)], shell, place)


def crown():
    place = head(1035, 238, 10, 15, .95)
    columns, rows = 240, 8
    vertices = []
    for r in range(rows):
        for c in range(columns):
            turn, up = TAU * c / columns, r / (rows - 1)
            peak = .55 + .75 * abs(2 * ((c * 7 / columns + .25) % 1) - 1) ** 1.3
            radius = 1.12 + .2 * up * peak
            vertices.append((radius * math.cos(turn), radius * math.sin(turn), up * peak))
    mesh(vertices, grid(rows, columns, True), GOLD, place, thick=.08)
    ring(1.14, .1, GOLD, place, .02)
    ball((0, 0, .3), 1.02, ("#8E2F3E", .85), place, scale=(1, 1, .68))
    for n in range(7):
        turn = TAU * (n + .75) / 7
        ball((1.38 * math.cos(turn), 1.38 * math.sin(turn), 1.36), .13, GOLD, place)
        ball((1.17 * math.cos(turn), 1.17 * math.sin(turn), .32), .13, (("#C93A4A", "#3E7FB5")[n % 2], .15), place)


def grad_cap():
    place, cloth = head(1035, 238, 9, 20), ("#2B3553", .75)
    lathe([(1.2, -.12), (1.22, .1), (1.16, .55)], cloth, place)
    board = place @ move(0, 0, .6, spin=38)
    outline = [(-1.55, -1.55), (1.55, -1.55), (1.55, 1.55), (-1.55, 1.55)]
    plate(outline, cloth, board @ Matrix.Rotation(-math.pi / 2, 4, "X"), .06)
    ball((0, 0, .7), .1, GOLD, place)
    end = move(spin=38) @ Vector((1.5, -1.5, .7))
    sweep([(0, 0, .72, .035), (end.x * .6, end.y * .6, .71, .035), (*end, .035), (end.x + .03, end.y - .05, .1, .035)], GOLD, place)
    sweep([(end.x + .03, end.y - .05, .12, .07), (end.x + .03, end.y - .05, 0, .1), (end.x + .03, end.y - .05, -.5, .15)],
          GOLD, place, rib=(10, .15))


def toque():
    place = head(1028, 250, 7, size=.87)
    shape = lambda v: Vector((v.x, v.y, v.z)) * (1 + .025 * math.cos(44 * math.atan2(v.y, v.x)) * min(1, Vector((v.x, v.y)).length))
    dome = [(1.36 * math.cos(a) ** .75 + .01, 1.45 * math.sin(a)) for a in np.linspace(0, math.pi / 2 - .01, 40)]
    lathe(dome, [("#C5473C", .9), ("#F1E6D6", .9)], place, shape, lambda row: int(12 <= row <= 15), 264)
    cuff = [(1.4 + .13 * math.cos(a), .12 + .3 * math.sin(a)) for a in np.linspace(-math.pi / 2, 3 * math.pi / 2, 24)]
    lathe(cuff, ("#F1E6D6", .9), place, lambda v: v * (1 + .03 * math.cos(44 * math.atan2(v.y, v.x))), columns=264)
    ball((0, 0, 1.68), .4, ("#F1E6D6", .95), place, fluff=.7)


def sprout():
    place, green = head(1085, 285, 4, 0), ("#8CC152", .5)
    sweep([(0, 0, -.2, .075), (.04, 0, .5, .065), (-.02, 0, 1.05, .05)], ("#6FA544", .55), place)
    for tilt, size in [(-58, 1.25), (52, 1.05)]:
        petal(size, .6 * size, green, place @ move(-.02, 0, 1.0, tilt=tilt, lean=20), .16, .1, 1.7)


def flower(color, heart, count=9, wide=.5):
    place = Matrix.Translation(at(812, 262, -.3)) @ move(tilt=-14)
    for layer, (size, lean) in enumerate([(.86, 8), (.66, 22)]):
        for n in range(count):
            petal(size, wide * size / .8, (color, .6), place @ move(0, -.06 * layer, 0, tilt=360 * (n + layer / 2) / count) @ move(lean=lean), .3, .05, .8)
    ball((0, -.17, 0), .22, (heart, .8), place, scale=(1, .6, 1), fluff=.25)


# Round the neck and on the chest

def scarf(color, stripe):
    wool, band = (color, .95), (stripe, .95)
    bands = lambda t: int(t * 11 % 1 > .72)
    tail = [(*at(905, 770, -.5), .3), (*at(925, 830, -.75), .36), (*at(938, 920, -.7), .4), (*at(930, 1010, -.6), .42)]
    sweep(tail, [wool, band], columns=96, steps=30, rib=(16, .05), flat=.4, pick=lambda t: int(.62 < t < .72 or .8 < t < .9))
    for n in range(9):
        x = 893 + n * 9.5
        sweep([(*at(x, 1003, -.62), .045), (*at(x + random.uniform(-3, 3), 1048, -.6), .035)], wool, columns=10)
    sweep([(*at(590, 640, .5), .3), (*at(596, 672, .1), .36), (*at(672, 716, -.3), .4), (*at(790, 736, -.45), .42),
           (*at(905, 728, -.35), .38), (*at(985, 700, 0), .3), (*at(1006, 684, .3), .2)], wool, columns=120, steps=40, rib=(20, .05))
    sweep([(*at(588, 690, .4), .3), (*at(594, 720, -.1), .4), (*at(668, 770, -.5), .44), (*at(790, 796, -.7), .46),
           (*at(915, 784, -.6), .44), (*at(1000, 740, -.1), .36), (*at(1014, 712, .3), .2)],
          [wool, band], columns=120, steps=40, rib=(20, .05), pick=bands)
    ball(at(906, 790, -.85), .42, wool, scale=(.85, .8, 1))


def bow_tie(color, dot):
    place = Matrix.Translation(at(880, 752, -.6)) @ move(tilt=5)
    for side in (-1, 1):
        sweep([(.08 * side, 0, 0, .16), (.35 * side, 0, 0, .3), (.75 * side, 0, 0, .46), (.98 * side, 0, 0, .46), (1.04 * side, 0, 0, .3)],
              (color, .6), place, columns=64, flat=.4)
        for x, z in [(.5, .12), (.52, -.14), (.76, 0), (.86, .27), (.88, -.26)]:
            ball((x * side, -.15, z), .055, (dot, .6), place, scale=(1, .6, 1))
    ball((0, -.06, 0), .22, (color, .6), place, scale=(.85, .8, 1.05))


def poppy():
    place = Matrix.Translation(at(735, 850, -.5)) @ move(tilt=-8)
    petal(.7, .2, ("#4F7A45", .7), place @ move(.05, .06, 0, tilt=128), .2, .05)
    for layer, turns in enumerate([(0, 180), (90, 270)]):
        for turn in turns:
            petal(.52, .74, ("#CF3B2E", .75), place @ move(0, -.05 * layer, 0, tilt=turn) @ move(lean=10), .22, .05, .5)
    ball((0, -.13, 0), .13, ("#1E1A1C", .6), place, scale=(1, .5, 1))


# In the waving hand

def candy_cane():
    red, cream = ("#CF3B35", .25), ("#F6EEE2", .25)
    foot, bend = HAND + (HAND - at(328, 395)) * .5, at(328, 395)
    up = (bend - HAND).normalized()
    left = Vector((-up.z, 0, up.x))
    # Even spacing near the bend keeps the curve from bulging.
    points = [(*foot, .2), (*HAND, .2), *[(*(bend - up * n), .2) for n in (1, .6, .3, 0)]]
    for angle in np.linspace(.5, math.pi * 1.08, 7):
        points.append((*(bend + left * .55 * (1 - math.cos(angle)) + up * .62 * math.sin(angle)), .2))
    sweep(points, [red, cream], steps=30, columns=48, pick=lambda t: int(t * 11 % 1 > .5))


def balloon(top, color, shape="round", size=1.0):
    knot = Vector((top.x, top.y, top.z - (1.28 if shape == "round" else 1.08) * size))
    sweep([(*HAND, .018), (*(HAND.lerp(knot, .45) + Vector((-.16, 0, 0))), .018), (*knot, .018)], ("#EFE3D0", .8), columns=8)
    place = Matrix.Translation(top) @ move(tilt=-6, size=size)
    if shape == "round":
        lathe([(math.sin(a) * (1 + .0 * a), 1.12 * math.cos(a) - .16 * (a / math.pi) ** 4) for a in np.linspace(.001, math.pi - .03, 60)],
              (color, .22), place)
    else:
        rows, columns, vertices = 60, 120, []
        for r in range(rows):
            up = math.pi * r / (rows - 1)
            for c in range(columns):
                t = TAU * c / columns
                x, z = 16 * math.sin(t) ** 3, 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
                fat = math.sin(up) ** .72
                vertices.append((x * fat / 14, -.62 * math.cos(up), (z + 2.5) * fat / 14 - .05))
        mesh(vertices, grid(rows, columns, True), (color, .22), place)
    lathe([(.03, 0), (.13, -.13)], (color, .3), Matrix.Translation(knot + Vector((0, 0, .07 * size))))


def balloons():
    balloon(at(395, 205, .6), "#F0BE4A", size=.8)
    balloon(at(215, 240, .3), "#5AA9C9", size=.85)
    balloon(at(310, 330, 0), "#E5705F", size=.85)


def star(outer, inner):
    return [((outer if n % 2 == 0 else inner) * math.sin(math.pi * n / 5),
             (outer if n % 2 == 0 else inner) * math.cos(math.pi * n / 5)) for n in range(10)]


def star_lantern():
    place, wood = stick(("#8A5A34", .7), at(318, 375), .06) @ move(z=1.12, spin=-8), ("#F4D27A", .4)
    points = star(1.3, .56)
    vertices = [(0, -.42, 0), (0, .42, 0), *[(x, 0, z) for x, z in points]]
    faces = [(0, 2 + n, 2 + (n + 1) % 10) for n in range(10)] + [(1, 2 + (n + 1) % 10, 2 + n) for n in range(10)]
    mesh(vertices, faces, [("#E2503C", .35, 0, .55), ("#F2A93C", .35, 0, .6)], place, lambda i: i % 2, smooth=False)
    for n, (x, z) in enumerate(points):
        after = points[(n + 1) % 10]
        sweep([(x, 0, z, .035), (after[0], 0, after[1], .035)], wood, place, columns=12)
        sweep([(x, 0, z, .025), (0, -.42, 0, .025)], wood, place, columns=12)
    ring(1.34, .05, wood, place @ Matrix.Rotation(math.pi / 2, 4, "X"))
    for x in (-.8, .8):
        sweep([(x, 0, -1.05, .03), (x, 0, -1.3, .06), (x, 0, -1.75, .1)], ("#E2503C", .7), place, rib=(8, .2))


def lotus():
    place = stick(("#6E9A58", .6), at(322, 385), .065) @ move(tilt=10, lean=14)
    for count, size, lean, color, turn in [(8, 1.15, 66, "#E58FA6", 0), (8, 1.2, 42, "#EFA9BA", 22), (6, 1.12, 20, "#F6C9D2", 10)]:
        for n in range(count):
            petal(size, .8, (color, .6), place @ move(spin=360 * n / count + turn, z=.02) @ move(y=-.08, lean=lean), .3, -.16, 1.1)
    ball((0, 0, .3), .26, ("#EFC95A", .7), place, scale=(1, 1, .7))
    for n in range(6):
        petal(.6, .4, ("#7FA765", .6), place @ move(spin=60 * n, z=-.04) @ move(lean=88), .3, -.1)


def blossom(place, size, color):
    for n in range(5):
        petal(.5 * size, .46 * size, (color, .55), place @ move(tilt=72 * n) @ move(lean=18), .3, .05, .55)
    ball((0, -.1 * size, 0), .09 * size, ("#D98A2E", .7), place, scale=(1, .7, 1))


def apricot_branch():
    bark = ("#7B5138", .8)
    main = [at(445, 735), HAND, at(345, 452), at(330, 350), at(268, 235), at(255, 130)]
    sweep([(*p, .085 - n * .011) for n, p in enumerate(main)], bark)
    for path in [[at(340, 420), at(255, 370), at(185, 350)], [at(328, 345), at(395, 270), at(415, 185)], [at(282, 262), at(205, 215), at(165, 160)]]:
        sweep([(*p, .05 - n * .012) for n, p in enumerate(path)], bark)
    for x, y, size, tilt in [(190, 345, 1.05, 10), (268, 365, .95, 40), (330, 345, 1.2, 0), (412, 188, 1.05, 25), (385, 280, .9, 60),
                             (275, 240, 1.25, 15), (168, 165, .95, 50), (256, 128, 1.0, 0), (212, 225, .8, 30), (345, 445, .85, 20)]:
        blossom(Matrix.Translation(at(x, y, -.2)) @ move(tilt=tilt, lean=random.uniform(-15, 20)), size * 1.1, "#FFD955")
    for x, y in [(225, 322), (372, 232), (300, 180), (235, 175), (150, 335), (432, 158)]:
        ball(at(x, y, -.1), .085, ("#A9B84E", .6), scale=(1, 1, 1.25))


def olive_branch():
    leaf = ("#A9BC86", .6)
    path = spline([at(440, 725), HAND, at(345, 452), at(300, 320), at(300, 175)], 20)
    sweep([(*p, .05) for p in path[::8]] + [(*path[-1], .03)], ("#8B7350", .7))
    for n, index in enumerate(range(38, len(path), 7)):
        for side in (-1, 1):
            petal(.82 - n * .03, .26, leaf if (n + side) % 3 else ("#C5D2A4", .6),
                  Matrix.Translation(path[index]) @ move(tilt=side * (52 - n * 2) - 10, lean=8), .25, .06, 1.1)
    petal(.7, .24, leaf, Matrix.Translation(path[-1]) @ move(tilt=4), .25, .05, 1.1)
    for index, side in [(44, 1), (54, -1), (63, 1)]:
        ball(Vector(path[index]) + Vector((.2 * side, -.2, -.12)), .13, ("#6F8249", .3), scale=(1, 1, 1.3))


LEAF = [(0, 1), (.17, .68), (.36, .78), (.28, .3), (.5, .52), (.57, .37), (.85, .43), (.76, .2), (.88, .09), (.44, -.27),
        (.49, -.44), (.05, -.38), (.05, -.8)]


def maple_flag():
    place = stick(("#E9DCC4", .5), at(262, 190), .06)
    ball((0, 0, .06), .1, GOLD, place)
    wide, tall, columns, rows = 2.7, 1.42, 540, 284
    leaf = [(x * .56, z * .56 + .02) for x, z in LEAF + [(-x, z) for x, z in LEAF[::-1]]]

    def inside(x, z):
        hit = False
        for (ax, az), (bx, bz) in zip(leaf, leaf[1:] + leaf[:1]):
            if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
                hit = not hit
        return hit

    def color(face):
        x, z = (face % (columns - 1) + .5) / (columns - 1) - .5, .5 - (face // (columns - 1) + .5) / (rows - 1)
        return int(abs(x) > .25 or inside(x * wide, z * tall))

    lean = math.radians(19)
    vertices = [(.04 + wide * u + tall * v * math.tan(lean), .2 * math.sin(u * 7.5 + v) * u ** .6, -.12 - tall * v + .1 * math.sin(u * 5) - .18 * u)
                for v in np.linspace(0, 1, rows) for u in np.linspace(0, 1, columns)]
    mesh(vertices, grid(rows, columns, False), [("#F5EFE4", .8), ("#DE4436", .8)], place @ move(tilt=19), color)


# name: (layer, builder). Hats go under the eyes, held things behind the hand, the rest on top.
ACCESSORIES = {
    "santa-hat": ("hat", santa_hat),
    "party-hat": ("hat", lambda: party_hat("#E8705F", ["#F4D06A", "#F6EEE2", "#7CC4D6"], "#F4D06A")),
    "party-hat-gold": ("hat", lambda: party_hat("#E3B653", ["#F6EEE2", "#33466F"], "#F6EEE2")),
    "witch-hat": ("hat", witch_hat),
    "leaf-hat": ("hat", leaf_hat),
    "bunny-ears": ("hat", bunny_ears),
    "top-hat": ("hat", top_hat),
    "cowboy-hat": ("hat", cowboy_hat),
    "straw-hat": ("hat", straw_hat),
    "hard-hat": ("hat", hard_hat),
    "crown": ("hat", crown),
    "grad-cap": ("hat", grad_cap),
    "toque": ("hat", toque),
    "sprout": ("hat", sprout),
    "daisy": ("hat", lambda: flower("#F7F0E4", "#EDB63F")),
    "pink-flower": ("hat", lambda: flower("#EE9DB2", "#F3D27A", 6, .72)),
    "scarf": ("front", lambda: scarf("#E2A24C", "#F3E7D2")),
    "red-scarf": ("front", lambda: scarf("#C5473C", "#F1E6D6")),
    "bow-tie": ("front", lambda: bow_tie("#C5473C", "#F6EEE2")),
    "poppy": ("front", poppy),
    "candy-cane": ("held", candy_cane),
    "heart-balloon": ("held", lambda: balloon(at(292, 250), "#DB3F49", "heart", 1.12)),
    "balloons": ("held", balloons),
    "star-lantern": ("held", star_lantern),
    "lotus": ("held", lotus),
    "apricot-branch": ("held", apricot_branch),
    "olive-branch": ("held", olive_branch),
    "maple-flag": ("held", maple_flag),
}


# Rendering

def stage(draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = (16, True) if draft else (96, True)
    scene.render.threads_mode, scene.render.threads = "FIXED", 6
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.film_transparent = True
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.view_settings.view_transform = "Standard"
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type, camera.data.ortho_scale = "ORTHO", WIDTH / 100
    camera.location, camera.rotation_euler = (WIDTH / 200, -20, -HEIGHT / 200), (math.pi / 2, 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.world = bpy.data.worlds.new("world")
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .6, .78, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .55
    # Same light as the picture: warm from the front right, violet along the left edge.
    for color, power, angle, turn in [((1, .95, .86), 2.6, 25, (55, 0, 38)), ((.5, .42, 1), 1.6, 20, (75, 0, -118))]:
        light = bpy.data.objects.new("light", bpy.data.lights.new("light", "SUN"))
        light.data.color, light.data.energy, light.data.angle = color, power, math.radians(angle)
        light.rotation_euler = [math.radians(n) for n in turn]
        scene.collection.objects.link(light)


def frame():
    """Render only the part of the picture the accessory covers."""
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE") for c in o.bound_box]
    across, up = [c.x * 100 / WIDTH for c in corners], [1 + c.z * 100 / HEIGHT for c in corners]
    render = bpy.context.scene.render
    render.use_border = True
    render.border_min_x, render.border_max_x = max(0, min(across) - .005), min(1, max(across) + .005)
    render.border_min_y, render.border_max_y = max(0, min(up) - .005), min(1, max(up) + .005)


def pixels(path):
    image = bpy.data.images.load(str(path))
    out = np.empty(WIDTH * HEIGHT * 4, np.float32)
    image.pixels.foreach_get(out)
    bpy.data.images.remove(image)
    return out.reshape(HEIGHT, WIDTH, 4)[::-1]


def blur(channel, sigma):
    reach = math.ceil(sigma * 3)
    kernel = np.exp(-np.arange(-reach, reach + 1) ** 2 / (2 * sigma ** 2))
    kernel /= kernel.sum()
    for axis in (0, 1):
        channel = np.apply_along_axis(np.convolve, axis, channel, kernel, "same")
    return channel


def finish(path, layer):
    """Hide what the gecko covers and add the soft shadow the accessory casts on it."""
    item, body, eyes = pixels(path), pixels(HERE.parent / "gecko.png")[..., 3], pixels(HERE / "eyes.png")[..., 3]
    alpha = item[..., 3]
    shadow = np.zeros_like(alpha)
    if layer != "held":
        shadow = .42 * blur(np.roll(alpha, (16, -10), (0, 1)), 11) * body
    if layer == "hat":
        alpha, shadow = alpha * (1 - eyes), shadow * (1 - eyes)
    elif layer == "held":
        # The gecko is not fully opaque in places; nothing may shine through it.
        alpha = alpha * (1 - np.clip(body * 1.6 - .2, 0, 1))
    total = alpha + shadow * (1 - alpha)
    ink = np.array([.09, .07, .16])
    rgb = (item[..., :3] * alpha[..., None] + ink * (shadow * (1 - alpha))[..., None]) / np.maximum(total, 1e-4)[..., None]
    total[total < 1 / 255] = 0
    rgb[total == 0] = 0
    image = bpy.data.images.new("finished", WIDTH, HEIGHT, alpha=True)
    image.pixels.foreach_set(np.dstack([rgb, total])[::-1].astype(np.float32).ravel())
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", metavar="name", help=", ".join(ACCESSORIES))
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--out", type=Path, default=HERE)
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for name in options.names or ACCESSORIES:
        layer, build = ACCESSORIES[name]
        random.seed(name)
        stage(options.draft)
        build()
        frame()
        path = options.out.resolve() / f"{name}.png"
        bpy.context.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        finish(path, layer)
        print("Saved", path)


main()
