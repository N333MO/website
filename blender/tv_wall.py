"""Original CRT broadcast-wall scene. Run: python3 tv_wall.py  (needs bpy)
Renders ../assets/tvwall.jpg and writes screen corner positions to ../data/screens.json"""
import bpy, bmesh, math, random, json, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

def mat(name, color, rough=.5, metal=0.0, grime=0.0, bump=0.0, scale=6, emit=None, strength=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if grime:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .7
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .7
        r.color_ramp.elements[0].color = (*[c*(1-grime) for c in color], 1)
        r.color_ramp.elements[1].color = (*[min(1, c*(1+grime*.5)) for c in color], 1)
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    if bump:
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = scale*9
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = .03
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        nt.links.new(n2.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

cases = [mat("case_grey", (.085,.09,.092), .42, .5, .55, .25, 3),
         mat("case_black", (.018,.019,.02), .36, .2, .4, .2, 4),
         mat("case_bone", (.24,.23,.2), .55, 0, .55, .2, 3),
         mat("case_wood", (.07,.052,.038), .4, 0, .7, .15, 7)]
bezel = mat("bezel", (.008,.008,.009), .3)
glass = mat("glass", (.012,.016,.017), .08)
chrome = mat("chrome", (.45,.46,.47), .25, 1, .35, 0, 12)
steel = mat("steel", (.11,.115,.12), .45, .9, .5, .2, 5)
black = mat("rubber", (.006,.006,.007), .55)
concrete = mat("concrete", (.11,.115,.118), .9, 0, .6, .8, .9)
wood = mat("desk", (.045,.035,.028), .45, 0, .65, .2, 5)
paper = mat("paper", (.36,.35,.31), .85, 0, .25, .1, 14)
white = mat("print", (.6,.6,.58), .6)
led_g = mat("led_g", (0,.2,.05), .4, emit=(.2,1,.45), strength=9)
led_a = mat("led_a", (.3,.15,0), .4, emit=(1,.55,.12), strength=9)

def finish(o, m, bevel):
    o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 3
        for p in o.data.polygons: p.use_smooth = True
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return o

def box(name, size, loc, m, bevel=.02, rot=(0,0,0), parent=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.parent = parent
    return finish(o, m, bevel)

def cyl(name, r, depth, loc, m, rot=(0,0,0), parent=None, bevel=.008, seg=40, r2=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.parent = parent
    return finish(o, m, bevel)

def cable(pts, r=.022, m=black):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new("cable", cu); S.collection.objects.link(o); o.data.materials.append(m)

def text(s, size, loc, m, parent=None, rot=(math.pi/2,0,0)):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    o = bpy.data.objects.new("t", cu); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.parent = parent; o.data.materials.append(m)

screens = []
knobs = {}
def tv(name, cx, cz, w, h, yaw, case, style, y=0.0, d=.95):
    root = bpy.data.objects.new(name, None); S.collection.objects.link(root)
    root.location = (cx, y, cz); root.rotation_euler = (0, 0, yaw)
    f = -d/2                                    # front face (camera looks toward +Y)
    box(name+"body", (w, d, h), (0,0,0), case, .07, parent=root)
    box(name+"back", (w*.66, .5, h*.66), (0, d/2+.2, 0), case, .09, parent=root)
    # screen opening: control column on the right, or control strip underneath
    if style == "side":
        sw, sh, sx, sz = w*.71, h*.80, -w*.105, 0
    else:
        sw, sh, sx, sz = w*.86, h*.70, 0, h*.09
    box(name+"bez", (sw+.10, .05, sh+.10), (sx, f-.012, sz), bezel, .045, parent=root)
    box(name+"glass", (sw, .02, sh), (sx, f-.036, sz), glass, .008, parent=root)
    t = .045                                     # raised lip around the tube
    for dz in (-1, 1): box("lip", (sw+.13, .07, t), (sx, f-.045, sz+dz*(sh/2+t*.9)), case, .015, parent=root)
    for dx in (-1, 1): box("lip", (t, .07, sh+.13), (sx+dx*(sw/2+t*.9), f-.045, sz), case, .015, parent=root)
    if style == "side":
        px = w*.375
        box("plate", (w*.18, .02, h*.82), (px, f-.008, 0), steel, .008, parent=root)
        knobs[name] = []
        for role, zz in (("vol", .29), ("mute", .11), ("power", -.07)):
            cyl("knob", w*.042, .08, (px, f-.055, h*zz), chrome, (math.pi/2,0,0), root, .012)
            knobs[name].append((role, root, (px, f-.1, h*zz), w*.042))
        for i in range(6):
            box("slot", (w*.13, .014, .016), (px, f-.022, -h*.21-i*.034), black, .004, parent=root)
        cyl("led", .016, .02, (px, f-.025, -h*.45+.06), random.choice((led_g, led_a)), (math.pi/2,0,0), root, 0)
    else:
        zz = -h*.385
        knobs[name] = [(role, root, (w*.12+i*w*.13, f-.08, zz), h*.05) for i, role in enumerate(("power","vol","mute"))]
        for i in range(3):
            cyl("knob", h*.05, .07, (w*.12+i*w*.13, f-.04, zz), chrome, (math.pi/2,0,0), root, .01)
        for i in range(11):
            box("slot", (.018, .014, h*.13), (-w*.40+i*.04, f-.008, zz), black, .004, parent=root)
        box("badge", (w*.17, .016, h*.07), (-w*.09, f-.01, zz), chrome, .006, parent=root)
        text("Nemo", h*.052, (-w*.09, f-.022, zz), black, root)
        cyl("led", .016, .02, (w*.035, f-.012, zz), led_g, (math.pi/2,0,0), root, 0)
    for dx in (-1, 1):
        for dz in (-1, 1):
            cyl("screw", .018, .02, (dx*(w/2-.055), f-.006, dz*(h/2-.055)), steel, (math.pi/2,0,0), root, .004, 12)
    screens.append((root, sx, sz, sw, sh, f-.048))

# name, x, z, width, height, yaw, case, control style
tv("a", -3.28, 2.04, 1.95, 1.50,  .25, cases[2], "side", -.10)
tv("b", -3.22, 3.56, 1.70, 1.30,  .22, cases[1], "under", -.02)
tv("c",   .00, 2.22, 2.70, 2.00,  .00, cases[0], "side", .12)
tv("d", -1.00, 4.00, 1.84, 1.36,  .05, cases[3], "under", .10)
tv("e",  1.00, 3.96, 1.76, 1.28, -.05, cases[1], "side", .08)
tv("f",  3.28, 2.04, 1.95, 1.50, -.25, cases[1], "side", -.10)
tv("g",  3.20, 3.56, 1.72, 1.32, -.22, cases[2], "under", -.02)

# shelving frame
for x in (-4.4, -1.72, 1.72, 4.4):
    box("post", (.09,.09,5.2), (x, .65, 2.4), steel, .012)
    for i in range(22): cyl("hole", .016, .02, (x, .6, .2+i*.22), black, (math.pi/2,0,0), None, 0, 10)
for z, x, w in ((1.20,-3.06,2.7), (1.12,0,3.45), (1.20,3.06,2.7), (2.83,-3.06,2.7), (3.27,0,3.45), (2.83,3.06,2.7)):
    box("shelf", (w,1.15,.08), (x,.08,z), steel, .012)

# rack gear under the outer TVs
for side in (-1, 1):
    for j, z in enumerate((.92, .52)):
        x = side*3.15
        box("rack", (2.0,.8,.34), (x,.05,z), cases[1], .025)
        for i in range(5): cyl("rk", .055, .06, (x-.75+i*.17, -.37, z-.02), chrome, (math.pi/2,0,0))
        for i in range(6): cyl("rl", .018, .02, (x+.2+i*.09, -.36, z+.06), led_g if (i+j)%3 else led_a, (math.pi/2,0,0), None, 0)
        box("meter", (.34,.02,.13), (x+.7,-.355,z-.06), paper, .01)
        box("needle", (.006,.01,.11), (x+.68,-.37,z-.055), black, 0, (0,.6,0))

# room
box("wall", (18,.2,10), (0,1.6,3), concrete, 0)
box("floor", (18,9,.2), (0,-2,-.9), concrete, 0)
for x, z in ((-5.6,3.2), (5.6,3.6)):
    for i in range(3): cyl("pipe", .07, 9, (x+i*.2*(1 if x>0 else -1), 1.35, 2.5), steel)
for i in range(16):
    x0 = random.uniform(-4.3,4.3); x1 = x0+random.uniform(-1.6,1.6)
    cable([(x0,.8,random.uniform(2.5,4.4)), ((x0+x1)/2,.95,random.uniform(.6,2.4)), (x1,.7,random.uniform(-.5,1.2))], random.uniform(.012,.03))
for i in range(4):
    x = -3.4+i*2.2
    cable([(x-1.2,.5,5.6), (x,.4,4.75+random.random()*.25), (x+1.3,.55,5.6)], .02)

# desk (kept low so it never covers a screen)
top = .42
box("top", (5.0,1.5,.12), (0,-1.35,top-.06), wood, .025)
for x in (-2.3,2.3):
    for y in (-1.95,-.75): box("leg", (.1,.1,1.2), (x,y,-.25), steel, .012)

# reel-to-reel recorder
box("deck", (1.35,.75,.16), (-1.45,-1.3,top+.08), cases[0], .03)
for x in (-1.77,-1.13):
    cyl("reel", .27, .03, (x,-1.24,top+.19), chrome)
    cyl("tape", .19, .035, (x,-1.24,top+.195), black)
    cyl("hub", .06, .06, (x,-1.24,top+.21), chrome)
    for k in range(3):
        a = k*2.094+x
        cyl("hole", .045, .006, (x+.12*math.cos(a), -1.24+.12*math.sin(a), top+.215), steel)
for i in range(5): box("key", (.11,.1,.05), (-1.75+i*.15,-1.62,top+.18), chrome if i!=2 else led_a, .012)

# headphones lying flat
for x in (.02,.50):
    cyl("cup", .14, .1, (x,-1.5,top+.05), black, bevel=.03)
    cyl("cap", .09, .02, (x,-1.5,top+.11), chrome)
cable([(.02,-1.42,top+.08), (.08,-1.12,top+.07), (.26,-1.01,top+.07), (.44,-1.12,top+.07), (.50,-1.42,top+.08)], .028, steel)
cable([(.0,-1.6,top+.04), (-.3,-1.85,top+.02), (-.7,-1.7,top+.02), (-.9,-1.4,top+.03)], .012)

# tapes, folder, mug, lamp
for i in range(4):
    box("vhs", (.55,.34,.085), (1.05+random.uniform(-.03,.03), -1.15, top+.045+i*.088), bezel, .01, (0,0,random.uniform(-.2,.2)))
    box("lbl", (.3,.01,.045), (1.05, -1.325, top+.045+i*.088), paper, 0)
box("folder", (.75,.55,.025), (1.5,-1.68,top+.012), cases[2], .006, (0,0,-.22))
box("sheet", (.6,.44,.008), (1.47,-1.68,top+.03), paper, 0, (0,0,-.13))
text("REEL LOG  //  Nemo\n\nTAPE 01 ......\nTAPE 02 ......\nTAPE 03 ......", .045, (1.47,-1.68,top+.037), black, rot=(0,0,-.13))
cyl("mug", .11, .24, (-.55,-1.0,top+.12), cases[2])
cyl("coffee", .095, .005, (-.55,-1.0,top+.241), black, bevel=0)
cyl("lampbase", .17, .05, (2.2,-1.15,top+.025), black)
cable([(2.2,-1.15,top+.04), (2.38,-1.15,top+.42), (2.05,-1.3,top+.60)], .02, steel)
cyl("shade", .2, .24, (1.98,-1.33,top+.54), black, (0,.45,0), r2=.07)

# lights
def area(loc, power, size, color, look):
    l = bpy.data.lights.new("a","AREA"); l.energy = power; l.size = size; l.color = color
    o = bpy.data.objects.new("a", l); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
area((-4.5,-4.5,6), 330, 2.2, (.82,.9,.94), (0,0,2))
area((4.8,-3.8,2.5), 90, 3, (.62,.72,.8), (0,0,2))
area((0,.9,5.6), 120, 3, (.75,.86,.9), (0,1.6,1))
area((1.93,-1.36,top+.42), 9, .14, (1,.78,.52), (1.6,-1.6,0))
for x in (-2,0,2): area((x,-.85,2.4 if x else 3.2), 6, 1.2, (.6,.82,.9), (x,-2,.4))
S.world = bpy.data.worlds.new("w"); S.world.use_nodes = True
bg = S.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (.12,.14,.15,1); bg.inputs["Strength"].default_value = .5

cam = bpy.data.cameras.new("cam"); cam.lens = 45
co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
co.location = (0,-11.2,2.9)
co.rotation_euler = (Vector((0,0,2.25))-co.location).to_track_quat("-Z","Y").to_euler()

S.render.engine = "CYCLES"
S.cycles.samples = int(os.environ.get("SAMPLES", 128))
S.cycles.use_denoising = True
W = int(os.environ.get("WIDTH", 2560))
S.render.resolution_x, S.render.resolution_y = W, W*9//16
S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 90
S.render.filepath = os.path.join(HERE, "..", "assets", "tvwall.jpg")

bpy.context.view_layer.update()
out = []
for root, sx, sz, sw, sh, y in screens:
    q = []
    for dx, dz in ((-1,1),(1,1),(1,-1),(-1,-1)):   # TL TR BR BL
        p = root.matrix_world @ Vector((sx+dx*sw/2, y, sz+dz*sh/2))
        v = world_to_camera_view(S, co, p)
        q.append([round(v.x,5), round(1-v.y,5)])
    ks = []
    for role, r, c, rad in knobs[root.name]:
        a = world_to_camera_view(S, co, r.matrix_world @ Vector(c))
        b = world_to_camera_view(S, co, r.matrix_world @ (Vector(c)+Vector((rad,0,0))))
        ks.append({"role": role, "x": round(a.x,5), "y": round(1-a.y,5), "r": round(math.hypot(b.x-a.x, (b.y-a.y)*9/16),5)})
    out.append({"id": root.name, "quad": q, "knobs": ks})
json.dump(out, open(os.path.join(HERE, "..", "data", "screens.json"), "w"))
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "tv_wall.blend"), compress=True)
