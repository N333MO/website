"""Original foggy pine forest. Renders beauty.png and depth.png (needs bpy)."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise
HERE=os.path.dirname(os.path.abspath(__file__)); random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene

def mat(name,c1,c2,scale,rough=.9,bump=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    tc=nt.nodes.new("ShaderNodeTexCoord"); n=nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=8
    r=nt.nodes.new("ShaderNodeValToRGB"); e=r.color_ramp.elements
    e[0].position=.38; e[1].position=.64; e[0].color=(*c1,1); e[1].color=(*c2,1)
    nt.links.new(tc.outputs["Object"],n.inputs["Vector"]); nt.links.new(n.outputs["Fac"],r.inputs["Fac"])
    nt.links.new(r.outputs["Color"],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=rough
    if bump:
        bp=nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=bump; bp.inputs["Distance"].default_value=.08
        nt.links.new(n.outputs["Fac"],bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"],b.inputs["Normal"])
    return m
bark=mat("bark",(.008,.007,.006),(.05,.045,.04),14,bump=1)
needle=mat("needle",(.006,.012,.009),(.028,.042,.033),3,.7)
soil=mat("soil",(.012,.011,.009),(.07,.065,.05),1.3,bump=.8)
path=mat("path",(.05,.047,.042),(.16,.15,.135),2.5,.6,.5)
grass=mat("grass",(.03,.035,.022),(.13,.13,.09),2)

def mesh(name,verts,faces,mats,mi=None):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces)
    for m in mats: me.materials.append(m)
    if mi: me.polygons.foreach_set("material_index",mi)
    me.update(); return me

def pine(h,r,crown_from):
    V=[];F=[];M=[]
    def tri(a,b,c,m):
        i=len(V); V.extend((a,b,c)); F.append((i,i+1,i+2)); M.append(m)
    seg=14; rings=12
    for k in range(rings+1):
        t=k/rings; rad=r*(1-t*.85)*(1+.35*max(0,1-t*9)); 
        for s in range(seg):
            a=s/seg*math.tau; j=1+random.uniform(-.09,.09)
            V.append((rad*j*math.cos(a),rad*j*math.sin(a),t*h))
    for k in range(rings):
        for s in range(seg):
            a=k*seg+s; b=k*seg+(s+1)%seg
            F.append((a,b,b+seg,a+seg)); M.append(0)
    z=h*crown_from
    while z<h:
        t=(z/h-crown_from)/(1-crown_from)
        for _ in range(random.randint(3,5)):
            a=random.uniform(0,math.tau); L=(1-t)*h*.2+.25; L*=random.uniform(.65,1.15)
            d=Vector((math.cos(a),math.sin(a),0)); side=Vector((-d.y,d.x,0))
            o=Vector((0,0,z))
            tip=o+d*L+Vector((0,0,-L*.3))
            tri(o+side*.025,o-side*.025,tip,0)
            for i in range(int(L*34)):
                u=random.uniform(.12,1); p=o.lerp(tip,u); w=(1-u*.7)*L*.26
                q=p+side*random.uniform(-w,w)+d*random.uniform(.03,.16)+Vector((0,0,random.uniform(-.14,.02)))
                tri(p+side*.035,p-side*.035,q,1)
        z+=random.uniform(.2,.34)
    return mesh("pine",V,F,[bark,needle],M)

protos=[pine(random.uniform(13,18),random.uniform(.2,.34),c) for c in (.16,.24,.34,.42,.5)]
def place(me,x,y,z=0,s=1):
    o=bpy.data.objects.new("o",me); S.collection.objects.link(o)
    o.location=(x,y,z); o.scale=(s,s,s); o.rotation_euler=(random.uniform(-.025,.025),random.uniform(-.025,.025),random.uniform(0,6.3))
    return o
px=lambda y: 1.5*math.sin(y*.09)      # winding path
def hz(x,y): 
    d=abs(x-px(y)); return min(max(d-1.3,0)*.16,1.2)+noise.noise(Vector((x*.25,y*.25,0)))*.22*min(1,d/2)
# big trunks framing the shot
for x,y,i,s in ((-4.3,7,4,1.25),(4.9,9,3,1.2),(-6.8,13,2,1.1),(3.9,17,4,1.0),(-3.6,21,3,.95)):
    place(protos[i],x,y,hz(x,y)-.2,s)
n=0
while n<520:
    y=random.uniform(12,95); x=random.uniform(-38,38)
    if abs(x-px(y))<2.8: continue
    place(random.choice(protos),x,y,hz(x,y)-.3,random.uniform(.55,1.1)); n+=1

# ground
nx,ny=260,340; V=[];F=[];M=[]
for j in range(ny+1):
    y=-4+j/ny*110
    for i in range(nx+1):
        x=((i/nx)*2-1); x=x*abs(x)**.6*45
        V.append((x,y,hz(x,y)))
for j in range(ny):
    for i in range(nx):
        a=j*(nx+1)+i; f=(a,a+1,a+nx+2,a+nx+1); F.append(f)
        x,y,_=V[a]; M.append(1 if abs(x-px(y))<1.05+noise.noise(Vector((x*2,y*1.3,0)))*.45 else 0)
place_o=bpy.data.objects.new("g",mesh("g",V,F,[soil,path],M)); S.collection.objects.link(place_o)

# grass tufts and ferns
def tuft():
    V=[];F=[]
    for i in range(46):
        a=random.uniform(0,6.3); l=random.uniform(.18,.55); b=Vector((random.uniform(-.14,.14),random.uniform(-.14,.14),0))
        d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0))*.012; k=len(V)
        m=b+d*l*.25+Vector((0,0,l*.75)); t=b+d*l*.7+Vector((0,0,l*.8))
        V+= [b+s,b-s,m-s*.6,m+s*.6,t]; F+=[(k,k+1,k+2,k+3),(k+3,k+2,k+4)]
    return mesh("tuft",V,F,[grass])
tufts=[tuft() for _ in range(4)]
n=0
while n<3800:
    y=1+random.random()**1.7*40; x=random.uniform(-16,16)
    if abs(x-px(y))<1.0: continue
    place(random.choice(tufts),x,y,hz(x,y),random.uniform(.5,1.35)); n+=1

S.world=bpy.data.worlds.new("w"); S.world.use_nodes=True
bg=S.world.node_tree.nodes["Background"]; bg.inputs["Color"].default_value=(.55,.59,.6,1); bg.inputs["Strength"].default_value=1.5
sun=bpy.data.lights.new("s","SUN"); sun.energy=2.2; sun.angle=.3; sun.color=(.85,.9,.93)
so=bpy.data.objects.new("s",sun); S.collection.objects.link(so); so.rotation_euler=(math.radians(52),math.radians(24),0)

cam=bpy.data.cameras.new("c"); cam.lens=30; co=bpy.data.objects.new("c",cam); S.collection.objects.link(co); S.camera=co
co.location=(0,-1,2.0); co.rotation_euler=(math.radians(96),0,0)
S.render.engine="CYCLES"; S.cycles.samples=int(os.environ.get("SAMPLES",48)); S.cycles.use_denoising=True
S.cycles.max_bounces=4
W=int(os.environ.get("WIDTH",1920)); S.render.resolution_x=W; S.render.resolution_y=W*9//16
S.render.image_settings.file_format="PNG"
S.render.filepath=os.path.join(HERE,"beauty.png"); bpy.ops.render.render(write_still=True)

# depth pass: every surface emits its camera distance
m=bpy.data.materials.new("z"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
cd=nt.nodes.new("ShaderNodeCameraData"); mr=nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value=0; mr.inputs["From Max"].default_value=90
em=nt.nodes.new("ShaderNodeEmission"); out=nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(cd.outputs["View Distance"],mr.inputs["Value"]); nt.links.new(mr.outputs["Result"],em.inputs["Color"])
nt.links.new(em.outputs["Emission"],out.inputs["Surface"])
S.view_layers[0].material_override=m; bg.inputs["Color"].default_value=(1,1,1,1); bg.inputs["Strength"].default_value=1
S.view_settings.view_transform="Raw"; S.cycles.samples=8; S.cycles.use_denoising=False
S.render.image_settings.color_depth="16"; S.render.filepath=os.path.join(HERE,"depth.png"); bpy.ops.render.render(write_still=True)
