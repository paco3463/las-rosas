"""Las Rosas: the scroll rose.

Builds the whole scene in Blender 5.2 from nothing:
  - a 3D rose (petals, sepals, stem) in deep red velvet
  - a gritty brick back wall, the Las Rosas neon rose (traced from their logo) on a wire mesh panel
  - red neon tubes framing the scene, two red stage beams, haze
  - the animation the homepage scrubs on scroll:
      petals start outside the frame, fly in and assemble while the rose spins,
      the neon sign flickers on, the rose keeps spinning slowly,
      then it drops straight down out of frame and focus racks to the sign.

Run:
  Blender -b --factory-startup -P build_scene.py -- --strokes rose_strokes.json --save las_rosas.blend
  (add --render desktop|mobile --out DIR [--frames a-b] [--scale 50] to render)
"""
import bpy, bmesh, math, json, sys, random
from mathutils import Vector, Matrix, Euler, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

STROKES = arg("--strokes", "rose_outline.json")
SAVE = arg("--save")
RENDER = arg("--render")
OUT = arg("--out", "/tmp/lr")
FRAMES = arg("--frames")
SCALE = int(arg("--scale", "100"))
SAMPLES = int(arg("--samples", "64"))

FSTART, FEND = 1, 200
ASSEMBLE_END = 118      # last petal lands
SIGN_ON = (112, 136)    # neon sign flickers on
DROP = (158, 192)       # rose falls out of frame
random.seed(7)

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = FSTART, FEND
scene.render.fps = 30

def link(obj, coll=None):
    (coll or scene.collection).objects.link(obj)
    return obj

def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links

def bsdf_of(nodes):
    return nodes.get("Principled BSDF")

def setin(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value

# ---------------------------------------------------------------- materials
def petal_material():
    m, n, l = new_mat("Petal")
    b = bsdf_of(n)
    uv = n.new("ShaderNodeUVMap")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(uv.outputs["UV"], sep.inputs[0])
    # base to tip gradient: almost black red at the base, rich crimson, burnt edge at the lip
    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.035, 0.0, 0.004, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.10, 0.0, 0.008, 1)
    e = cr.elements.new(0.35); e.color = (0.40, 0.004, 0.02, 1)
    e = cr.elements.new(0.78); e.color = (0.55, 0.01, 0.03, 1)
    l.new(sep.outputs["X"], ramp.inputs["Fac"])
    # velvet noise
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 38
    noise.inputs["Detail"].default_value = 6
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.35
    l.new(ramp.outputs["Color"], mix.inputs[6])
    l.new(noise.outputs["Color"], mix.inputs[7])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    setin(b, "Roughness", 0.52)
    setin(b, "Subsurface Weight", 0.55)
    setin(b, "Subsurface Radius", (0.9, 0.06, 0.04))
    setin(b, "Subsurface Scale", 0.012)
    setin(b, "Sheen Weight", 0.7)
    setin(b, "Sheen Roughness", 0.35)
    setin(b, "Sheen Tint", (1.0, 0.25, 0.25, 1))
    setin(b, "Specular IOR Level", 0.35)
    # fine bump for veins
    wave = n.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 4
    wave.inputs["Distortion"].default_value = 3
    wave.bands_direction = "Y"
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.018
    l.new(wave.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def green_material():
    m, n, l = new_mat("Stem")
    b = bsdf_of(n)
    setin(b, "Base Color", (0.012, 0.03, 0.012, 1))
    setin(b, "Roughness", 0.45)
    setin(b, "Sheen Weight", 0.2)
    return m

def brick_material():
    m, n, l = new_mat("Brick")
    b = bsdf_of(n)
    tc0 = n.new("ShaderNodeTexCoord")
    sepw = n.new("ShaderNodeSeparateXYZ"); l.new(tc0.outputs["Object"], sepw.inputs[0])
    comb = n.new("ShaderNodeCombineXYZ")
    l.new(sepw.outputs["X"], comb.inputs["X"]); l.new(sepw.outputs["Z"], comb.inputs["Y"]); l.new(sepw.outputs["Y"], comb.inputs["Z"])
    class _TC:  # stand-in so the rest of the graph reads the remapped vector
        outputs = {"Object": comb.outputs["Vector"]}
    tc = _TC()
    brick = n.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.55
    brick.inputs["Brick Width"].default_value = 0.23
    brick.inputs["Row Height"].default_value = 0.075
    brick.inputs["Mortar Size"].default_value = 0.009
    brick.inputs["Mortar Smooth"].default_value = 0.2
    brick.inputs["Color1"].default_value = (0.075, 0.06, 0.056, 1)
    brick.inputs["Color2"].default_value = (0.03, 0.026, 0.025, 1)
    brick.inputs["Mortar"].default_value = (0.012, 0.011, 0.011, 1)
    brick.offset = 0.5
    l.new(tc.outputs["Object"], brick.inputs["Vector"])
    # grime and soot
    grime = n.new("ShaderNodeTexNoise")
    grime.inputs["Scale"].default_value = 2.2
    grime.inputs["Detail"].default_value = 12
    grime.inputs["Roughness"].default_value = 0.7
    l.new(tc.outputs["Object"], grime.inputs["Vector"])
    gr = n.new("ShaderNodeValToRGB")
    gr.color_ramp.elements[0].position = 0.38
    gr.color_ramp.elements[1].position = 0.72
    l.new(grime.outputs["Fac"], gr.inputs["Fac"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    l.new(gr.outputs["Color"], mix.inputs["Factor"])
    l.new(brick.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.25, 0.22, 0.22, 1)
    # chipped paint / graffiti ghost: faint pale patches
    paint = n.new("ShaderNodeTexNoise")
    paint.inputs["Scale"].default_value = 5.5
    paint.inputs["Detail"].default_value = 3
    l.new(tc.outputs["Object"], paint.inputs["Vector"])
    pr = n.new("ShaderNodeValToRGB")
    pr.color_ramp.elements[0].position = 0.62
    pr.color_ramp.elements[1].position = 0.66
    l.new(paint.outputs["Fac"], pr.inputs["Fac"])
    mix2 = n.new("ShaderNodeMix"); mix2.data_type = "RGBA"
    l.new(pr.outputs["Color"], mix2.inputs["Factor"])
    l.new(mix.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = (0.11, 0.1, 0.1, 1)
    mixf = n.new("ShaderNodeMath"); mixf.operation = "MULTIPLY"; mixf.inputs[1].default_value = 0.55
    l.new(pr.outputs["Color"], mixf.inputs[0])
    l.new(mixf.outputs[0], mix2.inputs["Factor"])
    l.new(mix2.outputs[2], b.inputs["Base Color"])
    # roughness: wet streaks
    rr = n.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = 0.35
    rr.inputs["To Max"].default_value = 0.92
    l.new(grime.outputs["Fac"], rr.inputs["Value"])
    l.new(rr.outputs["Result"], b.inputs["Roughness"])
    # bump: mortar recess + surface pitting
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.01
    pit = n.new("ShaderNodeTexNoise"); pit.inputs["Scale"].default_value = 60; pit.inputs["Detail"].default_value = 8
    l.new(tc.outputs["Object"], pit.inputs["Vector"])
    add = n.new("ShaderNodeMath"); add.operation = "ADD"
    mm = n.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.25
    l.new(pit.outputs["Fac"], mm.inputs[0])
    l.new(brick.outputs["Fac"], add.inputs[0])
    l.new(mm.outputs[0], add.inputs[1])
    inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    l.new(add.outputs[0], inv.inputs[1])
    l.new(inv.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def neon_material(name, color, strength):
    m, n, l = new_mat(name)
    for x in list(n):
        n.remove(x)
    out = n.new("ShaderNodeOutputMaterial")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    # glass tube: a little gloss over the emission
    gl = n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.2
    gl.inputs["Color"].default_value = (0.08, 0.05, 0.05, 1)
    add = n.new("ShaderNodeAddShader")
    l.new(em.outputs[0], add.inputs[0]); l.new(gl.outputs[0], add.inputs[1])
    l.new(add.outputs[0], out.inputs["Surface"])
    return m, em

def metal_material():
    m, n, l = new_mat("Wire")
    b = bsdf_of(n)
    setin(b, "Base Color", (0.05, 0.05, 0.05, 1))
    setin(b, "Metallic", 1.0)
    setin(b, "Roughness", 0.4)
    return m

PETAL = petal_material()
GREEN = green_material()
BRICK = brick_material()
NEON_RED = (1.0, 0.012, 0.03, 1)
SIGN_MAT, SIGN_EM = neon_material("NeonSign", NEON_RED, 0.0)
TUBE_MAT, TUBE_EM = neon_material("NeonTubes", NEON_RED, 10.0)
WIRE = metal_material()

# ---------------------------------------------------------------- rose geometry
def petal_mesh(name, L, W, wrap_r, phi0, curl, cup_tip, nu=26, nv=18):
    """Petal in local space: grows along +Z, its outer face toward +Y.
    u along the petal (UV x), v across (UV y)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    grid = []
    # integrate the profile (radial r, height z) with a bending angle
    steps = nu
    prof = [(0.0, 0.0)]
    r = z = 0.0
    for i in range(1, steps + 1):
        u = i / steps
        ang = math.radians(phi0 + curl * u ** 2.2)
        du = L / steps
        r += math.sin(ang) * du
        z += math.cos(ang) * du
        prof.append((r, z))
    for i in range(nu + 1):
        u = i / nu
        c = 0.6
        q = (u - c) / (c if u < c else (1 - c))
        w = W * max(0.0, 1 - abs(q) ** 2.4) ** (1 / 2.4) * (0.22 + 0.78 * min(1, u * 2.6))
        w = max(w, 0.0008)
        row = []
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            x = v * w
            # wrap across the width around a cylinder (edges toward the rose center)
            a = x / wrap_r
            xx = wrap_r * math.sin(a)
            yy = -wrap_r * (1 - math.cos(a))
            # lip rolls outward at the top corners
            roll = cup_tip * (u ** 3.5) * (0.65 + 0.35 * abs(v) ** 2)
            pr, pz = prof[i]
            # little wave on the rim
            wav = 0.035 * W * math.sin(v * 4.0 + L * 40) * (u ** 6)
            row.append(bm.verts.new((xx, pr + yy + roll + wav, pz - 0.15 * roll)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
            for loop, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                loop[uvl].uv = (ii / nu, jj / nv)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(PETAL)
    sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.0022; sol.offset = 0
    sub = ob.modifiers.new("smooth", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return ob

rose_coll = bpy.data.collections.new("Rose"); scene.collection.children.link(rose_coll)
env_coll = bpy.data.collections.new("Bar"); scene.collection.children.link(env_coll)

# The rose root: everything about the rose's motion (spin, drop) happens here
root = bpy.data.objects.new("RoseRoot", None)
link(root, rose_coll)

N_PETALS = 27
GOLD = math.radians(137.508)
petals = []
for i in range(N_PETALS):
    t = i / (N_PETALS - 1)                     # 0 = innermost, 1 = outermost
    L = (0.064 + 0.074 * t ** 0.9) * random.uniform(0.92, 1.08)
    W = L * (0.5 + 0.18 * t)                    # half width
    wrap_r = W / (2.5 - 1.85 * t ** 0.8)        # inner petals wrap hard, outer ones open
    phi0 = -4 + 30 * t ** 1.5 + random.uniform(-4, 4) * t
    curl = 6 + 70 * t ** 1.7
    cup_tip = 0.004 + 0.03 * t ** 1.6
    ob = petal_mesh(f"Petal_{i:02d}", L, W, wrap_r, phi0, curl, cup_tip)
    link(ob, rose_coll)
    psi = i * GOLD + random.uniform(-0.22, 0.22)
    r0 = 0.003 + 0.018 * t ** 0.8
    z0 = 0.03 * (1 - t) ** 1.5                  # inner petals sit higher: a spiral cone
    # final placement in the rose frame
    rot = Matrix.Rotation(psi, 4, "Z") @ Matrix.Rotation(math.radians(random.uniform(-3, 3)), 4, "X")
    final = Matrix.Translation(rot @ Vector((0, r0, z0))) @ rot
    petals.append((ob, final, t))

# receptacle, sepals and stem live on the rose root
recep = bpy.data.meshes.new("Recep")
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.022)
bmesh.ops.scale(bm, vec=(1, 1, 0.8), verts=bm.verts)
bm.to_mesh(recep); bm.free()
rec = bpy.data.objects.new("Receptacle", recep); rec.data.materials.append(GREEN)
for p in rec.data.polygons: p.use_smooth = True
rec.location = (0, 0, 0.0)
link(rec, rose_coll)

sepals = []
for k in range(5):
    sp = petal_mesh(f"Sepal_{k}", 0.075, 0.016, 0.03, 95, 55, 0.0, 16, 8)
    sp.data.materials.clear(); sp.data.materials.append(GREEN)
    a = k * 2 * math.pi / 5 + 0.3
    sp.matrix_basis = Matrix.Translation((0, 0, -0.005)) @ Matrix.Rotation(a, 4, "Z")
    sp.location = (math.sin(-a) * 0.01, math.cos(a) * 0.01, -0.006)
    link(sp, rose_coll)
    sepals.append(sp)

# stem: a gently bent tube with thorns
crv = bpy.data.curves.new("StemCurve", "CURVE"); crv.dimensions = "3D"
crv.bevel_depth = 0.0085; crv.bevel_resolution = 4
spl = crv.splines.new("BEZIER"); spl.bezier_points.add(3)
pts = [(0, 0, -0.01), (0.006, 0.004, -0.25), (-0.01, -0.004, -0.55), (0.004, 0.0, -0.95)]
for bp, p in zip(spl.bezier_points, pts):
    bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
stem = bpy.data.objects.new("Stem", crv); stem.data.materials.append(GREEN)
link(stem, rose_coll)
thorns = []
for k in range(7):
    cone = bpy.data.meshes.new(f"Thorn{k}")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0045, radius2=0.0002, depth=0.014)
    bm.to_mesh(cone); bm.free()
    th = bpy.data.objects.new(f"Thorn{k}", cone); th.data.materials.append(GREEN)
    z = -0.09 - k * 0.11
    a = k * 2.3
    th.location = (math.cos(a) * 0.009, math.sin(a) * 0.009, z)
    th.rotation_euler = Euler((math.radians(70) * math.sin(a + math.pi / 2), math.radians(-70) * math.cos(a + math.pi / 2), 0))
    link(th, rose_coll)
    thorns.append(th)

# ---------------------------------------------------------------- the bar
# wall
bpy.ops.mesh.primitive_plane_add(size=1)
wall = bpy.context.active_object; wall.name = "BrickWall"
wall.scale = (7, 5, 1); wall.rotation_euler = (math.radians(90), 0, 0); wall.location = (0, 1.0, 0)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
wall.data.materials.append(BRICK)
for c in wall.users_collection: c.objects.unlink(wall)
link(wall, env_coll)

# floor (only the mobile camera sees it, barely): wet concrete
bpy.ops.mesh.primitive_plane_add(size=1)
floor = bpy.context.active_object; floor.name = "Floor"
floor.scale = (7, 4, 1); floor.location = (0, -0.5, -0.95)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
fm, fn, fl = new_mat("WetConcrete")
fb = bsdf_of(fn); setin(fb, "Base Color", (0.012, 0.011, 0.011, 1)); setin(fb, "Roughness", 0.18)
floor.data.materials.append(fm)
for c in floor.users_collection: c.objects.unlink(floor)
link(floor, env_coll)

# the neon rose sign from the logo trace
SIGN_Z = 0.06
SIGN_R = 0.235       # half size of the sign on the wall (m)
data = json.load(open(STROKES))
sc = bpy.data.curves.new("NeonRose", "CURVE"); sc.dimensions = "2D"; sc.fill_mode = "BOTH"
sc.extrude = 0.0026; sc.bevel_depth = 0.0024; sc.bevel_resolution = 3
for L in data["loops"]:
    p = L["pts"]
    sp = sc.splines.new("POLY"); sp.points.add(len(p) - 1)
    for pt, (x, y) in zip(sp.points, p):
        pt.co = (x * SIGN_R, y * SIGN_R, 0, 1)
    sp.use_cyclic_u = True
sign = bpy.data.objects.new("NeonRoseSign", sc); sign.data.materials.append(SIGN_MAT)
sign.location = (0, 0.955, SIGN_Z); sign.rotation_euler = (math.radians(90), 0, 0)
link(sign, env_coll)

# the sign hangs on a wire mesh panel, like the stage sign
bpy.ops.mesh.primitive_grid_add(x_subdivisions=34, y_subdivisions=34, size=1)
grid = bpy.context.active_object; grid.name = "WirePanel"
grid.scale = (0.6, 0.58, 1); grid.rotation_euler = (math.radians(90), 0, 0); grid.location = (0, 0.975, SIGN_Z)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
wf = grid.modifiers.new("wire", "WIREFRAME"); wf.thickness = 0.0012
grid.data.materials.append(WIRE)
for c in grid.users_collection: c.objects.unlink(grid)
link(grid, env_coll)

# red neon tubes framing the scene
def tube(name, a, b, r=0.009):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    s = cu.splines.new("POLY"); s.points.add(1)
    s.points[0].co = (*a, 1); s.points[1].co = (*b, 1)
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(TUBE_MAT)
    link(ob, env_coll)
    return ob
# desktop sees the verticals, mobile sees the horizontals
tube("TubeL", (-0.60, 0.93, -0.62), (-0.60, 0.93, 0.70))
tube("TubeR", (0.60, 0.93, -0.62), (0.60, 0.93, 0.70))
tube("TubeL2", (-0.645, 0.93, -0.30), (-0.645, 0.93, 0.44), 0.006)
tube("TubeR2", (0.645, 0.93, -0.44), (0.645, 0.93, 0.30), 0.006)
tube("TubeTop", (-0.24, 0.93, 0.56), (0.24, 0.93, 0.56), 0.007)
tube("TubeBot", (-0.24, 0.93, -0.47), (0.24, 0.93, -0.47), 0.007)

# ---------------------------------------------------------------- lights
def light(name, kind, loc, rot, energy, color, size=0.5, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size * 0.3
    if kind == "SPOT" and spot:
        ld.spot_size = math.radians(spot); ld.spot_blend = 0.6
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = 1.0
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    link(ob, env_coll)
    return ob, ld

RED = (1.0, 0.03, 0.05)
# rim lights from behind, left and right (the rose's red edge)
light("RimL", "AREA", (-0.45, 0.45, 0.35), (-68, -42, 0), 60, RED, 0.35)
light("RimR", "AREA", (0.45, 0.45, 0.28), (-68, 42, 0), 60, (1.0, 0.06, 0.12), 0.35)
# soft key from front top so the velvet reads
light("Key", "AREA", (0.42, -0.8, 0.7), (52, 0, 25), 14, (1.0, 0.5, 0.46), 0.5)
# low magenta fill from below (like a stage wash)
light("Fill", "AREA", (-0.4, -0.6, -0.6), (-120, 0, -30), 2.5, (1.0, 0.1, 0.35), 0.8)
# two stage beams cutting through the haze
light("BeamL", "SPOT", (-0.9, 0.2, 1.3), (34, -30, 0), 90, RED, spot=6)
light("BeamR", "SPOT", (1.0, 0.4, 1.35), (32, 32, 0), 70, (1.0, 0.02, 0.1), spot=5)
# wall wash so the brick shows
light("WallWash", "AREA", (0, 0.82, 0.95), (-12, 0, 0), 5, RED, 1.6)
light("WallRakeL", "AREA", (-0.9, 0.93, 0.0), (0, -88, 0), 16, RED, 1.3)
light("WallRakeR", "AREA", (0.9, 0.93, 0.0), (0, 88, 0), 16, RED, 1.3)
sign_light_ob, sign_light = light("SignGlow", "AREA", (0, 0.88, SIGN_Z), (90, 0, 0), 0.0, RED, 0.6)

# haze
bpy.ops.mesh.primitive_cube_add(size=1)
haze = bpy.context.active_object; haze.name = "Haze"
haze.scale = (4, 3.2, 3); haze.location = (0, -0.4, 0)
hm, hn, hl = new_mat("Haze")
for x in list(hn): hn.remove(x)
ho = hn.new("ShaderNodeOutputMaterial")
pv = hn.new("ShaderNodeVolumePrincipled")
pv.inputs["Density"].default_value = 0.012
pv.inputs["Color"].default_value = (1, 0.9, 0.9, 1)
pv.inputs["Anisotropy"].default_value = 0.35
# uneven smoke
hn_noise = hn.new("ShaderNodeTexNoise"); hn_noise.inputs["Scale"].default_value = 1.3; hn_noise.inputs["Detail"].default_value = 4
hmr = hn.new("ShaderNodeMapRange"); hmr.inputs["To Min"].default_value = 0.0; hmr.inputs["To Max"].default_value = 0.012
hl.new(hn_noise.outputs["Fac"], hmr.inputs["Value"]); hl.new(hmr.outputs["Result"], pv.inputs["Density"])
hl.new(pv.outputs["Volume"], ho.inputs["Volume"])
haze.data.materials.append(hm)
for c in haze.users_collection: c.objects.unlink(haze)
link(haze, env_coll)

# world: black
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1); bg.inputs["Strength"].default_value = 0

# ---------------------------------------------------------------- cameras
def camera(name, lens, sensor_fit):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = sensor_fit
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.0
    cd.clip_start = 0.02; cd.clip_end = 30
    ob = bpy.data.objects.new(name, cd)
    ob.location = (0, -1.55, 0.02); ob.rotation_euler = (math.radians(90), 0, 0)
    link(ob, env_coll)
    return ob, cd

cam_d, camd = camera("CamDesktop", 66, "HORIZONTAL")
cam_m, camm = camera("CamMobile", 58, "VERTICAL")
cam_m.location = (0, -1.55, -0.06)

# ---------------------------------------------------------------- animation
def smoothstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def ease_out(t):
    return 1 - (1 - t) ** 3

def root_matrix(f):
    # slow spin the whole way, a little quicker while the petals land
    spin = math.radians(-40) + math.radians(430) * smoothstep(FSTART, FEND, f) + math.radians(70) * smoothstep(20, ASSEMBLE_END, f)
    # gentle bob while it floats
    bob = 0.006 * math.sin(f / 13.0)
    # the drop: gravity
    d = max(0.0, (f - DROP[0]) / (DROP[1] - DROP[0]))
    fall = -1.55 * d * d
    tilt = math.radians(14) * smoothstep(DROP[0], DROP[1], f)
    # the rose leans toward the camera so we see into the bloom
    lean = math.radians(30)
    return (Matrix.Translation((0, 0, 0.035 + bob + fall)) @ Matrix.Rotation(tilt, 4, "Y")
            @ Matrix.Rotation(lean, 4, "X") @ Matrix.Rotation(spin, 4, "Z"))

# petal schedule: inner petals land first, outer petals wrap around them
sched = []
for ob, final, t in petals:
    land = int(46 + 70 * t + random.uniform(-4, 4))
    land = min(land, ASSEMBLE_END)
    dur = 62 + random.uniform(-8, 10)
    start = land - dur
    # start well outside the frame (both cameras): left, right, above, below, or past the lens
    side = random.choice(["L", "R", "U", "D", "CAM", "L", "R"])
    if side == "L": sp = Vector((random.uniform(-2.4, -1.4), random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.8)))
    elif side == "R": sp = Vector((random.uniform(1.4, 2.4), random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.8)))
    elif side == "U": sp = Vector((random.uniform(-0.8, 0.8), random.uniform(-0.5, 0.3), random.uniform(1.2, 1.7)))
    elif side == "D": sp = Vector((random.uniform(-0.8, 0.8), random.uniform(-0.5, 0.3), random.uniform(-1.7, -1.2)))
    else: sp = Vector((random.uniform(-0.5, 0.5), random.uniform(-2.6, -2.1), random.uniform(-0.3, 0.3)))
    srot = Euler((random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(-3, 3))).to_quaternion()
    swirl = random.choice([-1, 1]) * random.uniform(0.8, 1.6)
    sched.append((ob, final, start, land, sp, srot, swirl))

def petal_world(f, final, start, land, sp, srot, swirl):
    target = root_matrix(f) @ final
    if f >= land:
        return target
    t = max(0.0, (f - start) / (land - start))
    e = ease_out(t)
    tl, tq, _ = target.decompose()
    # curved approach: swirl around the rose axis while closing in
    off = sp - tl
    ang = swirl * (1 - e) * 1.4
    off = Matrix.Rotation(ang, 3, "Z") @ off
    pos = tl + off * (1 - e)
    # a lift on the way in
    pos.z += 0.12 * math.sin(math.pi * e) * (1 if swirl > 0 else -1) * 0.5
    q = srot.slerp(tq, smoothstep(0, 1, e ** 0.8))
    return Matrix.Translation(pos) @ q.to_matrix().to_4x4()

stem_parts = [rec, stem] + sepals + thorns
stem_rest = {o.name: o.matrix_basis.copy() for o in stem_parts}

def stem_world(f, o):
    # the stem, sepals and thorns rise up from below the frame before the petals land
    rise = ease_out(smoothstep(8, 58, f))
    lift = Matrix.Translation((0, 0, -1.3 * (1 - rise)))
    return lift @ root_matrix(f) @ stem_rest[o.name]

for f in range(FSTART, FEND + 1):
    for ob, final, start, land, sp, srot, swirl in sched:
        ob.matrix_world = petal_world(f, final, start, land, sp, srot, swirl)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", frame=f)
    for o in stem_parts:
        o.matrix_world = stem_world(f, o)
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
        if f == FSTART:
            o.keyframe_insert("scale", frame=f)
    # focus: rose, then rack to the sign during the drop
    rack = smoothstep(DROP[0] - 4, DROP[1] + 6, f)
    for cd in (camd, camm):
        cd.dof.focus_distance = 1.55 * (1 - rack) + 2.5 * rack
        cd.dof.keyframe_insert("focus_distance", frame=f)
        cd.dof.aperture_fstop = 2.0 + 1.6 * rack
        cd.dof.keyframe_insert("aperture_fstop", frame=f)
    # neon sign flicker on (a few stutters, then it holds)
    a, b = SIGN_ON
    if f < a:
        s = 0.0
    elif f >= b:
        s = 1.0
    else:
        k = (f - a) / (b - a)
        pattern = [0, 1, 0, 0, 1, 1, 0, 1, 0.3, 1, 1, 0, 1, 1, 1, 0.6, 1, 1, 1, 1, 1, 1, 1, 1]
        s = pattern[min(len(pattern) - 1, int(k * len(pattern)))] * (0.6 + 0.4 * k)
    SIGN_EM.inputs["Strength"].default_value = 14.0 * s
    SIGN_EM.inputs["Strength"].keyframe_insert("default_value", frame=f)
    sign_light.energy = 7.0 * s
    sign_light.keyframe_insert("energy", frame=f)

# keyframes are per-frame samples: make them linear so nothing overshoots
def linearize(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action:
        return
    act = ad.action
    curves = []
    if hasattr(act, "fcurves"):
        curves = list(act.fcurves)
    else:
        try:
            for layer in act.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        curves += list(bag.fcurves)
        except Exception:
            pass
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
for o in scene.objects:
    linearize(o)
for d in (camd, camm, sign_light, SIGN_MAT.node_tree):
    linearize(d)

# ---------------------------------------------------------------- render settings
r = scene.render
r.engine = "BLENDER_EEVEE"
ee = scene.eevee
for k, v in (("taa_render_samples", SAMPLES), ("volumetric_tile_size", "4"), ("volumetric_samples", 96),
             ("volumetric_end", 8.0), ("volumetric_start", 0.1), ("use_shadows", True),
             ("use_raytracing", True), ("volumetric_light_clamp", 0.0), ("use_volumetric_shadows", True),
             ("volumetric_shadow_samples", 32), ("shadow_ray_count", 2), ("shadow_step_count", 8),
             ("use_gtao", True), ("fast_gi_method", "GLOBAL_ILLUMINATION")):
    try:
        setattr(ee, k, v)
    except Exception as ex:
        print("eevee skip", k, ex)
try:
    ee.ray_tracing_method = "SCREEN"
except Exception:
    pass
r.use_motion_blur = True
try:
    r.motion_blur_shutter = 0.45
except Exception:
    pass
try:
    ee.motion_blur_steps = 2
except Exception:
    pass
vs = scene.view_settings
for vt in ("AgX", "Filmic"):
    try:
        vs.view_transform = vt; break
    except Exception:
        pass
print("LOOKS", [i.identifier for i in vs.bl_rna.properties["look"].enum_items])
for lk in ("AgX - Punchy", "AgX - High Contrast", "Punchy", "High Contrast"):
    try:
        vs.look = lk; break
    except Exception:
        pass
vs.exposure = -0.2
print("VIEW", vs.view_transform, vs.look)
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.color_depth = "8"
r.film_transparent = False

if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=SAVE)
    print("saved", SAVE)

if RENDER:
    if RENDER == "desktop":
        scene.camera = cam_d; r.resolution_x, r.resolution_y = 2560, 1440
    else:
        scene.camera = cam_m; r.resolution_x, r.resolution_y = 1440, 2560
    r.resolution_percentage = SCALE
    frames = range(FSTART, FEND + 1)
    if FRAMES:
        if "," in FRAMES:
            frames = [int(x) for x in FRAMES.split(",")]
        else:
            a, b = FRAMES.split("-"); frames = range(int(a), int(b) + 1)
    import time
    for f in frames:
        t0 = time.time()
        scene.frame_set(f)
        r.filepath = f"{OUT}/{RENDER}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
        print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
