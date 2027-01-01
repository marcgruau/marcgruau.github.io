import bpy,sys,math,os
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; FR=A[1]; W0,H0=int(A[2]),int(A[3])
D=os.path.dirname(os.path.abspath(__file__)); MESA=os.environ.get('MESA','roble'); SAT=float(os.environ.get('SAT','1.12')); N=16; W,H=1.8,2.7; NX,NY=36,10; T=.0017; FPS=24
# hoja -> (inicio, duracion) en segundos. Paradas: 2-3, 8-9, 12-13, 22-23, 30-31
F={0:(2.6,1.5)}
def tanda(hs,t,paso,d):
    for k,h in enumerate(hs): F[h]=(t+k*paso,d)
tanda([1,2,3],5.9,.28,1.2); tanda([4,5],9.2,.35,1.2); tanda([6,7,8,9,10],12.2,.2,1.15); tanda([11,12,13,14],15.8,.22,1.15); F[15]=(19.4,1.5)
DUR=23.0
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
import glob; EXR=[x for x in glob.glob('/Applications/Blender.app/Contents/Resources/*/datafiles/studiolights/world/*.exr') if 'interior' in x][0]
def ease(x): x=max(0,min(1,x)); return x*x*x*(x*(6*x-15)+10)
def prog(i,t): a,d=F[i]; return max(0,min(1,(t-a)/d))
def mat(a,b):
    m=bpy.data.materials.new(f'h{a}'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value=.42; p.inputs['Specular IOR Level'].default_value=.28
    uv=n.new('ShaderNodeUVMap'); uv.uv_map='UV'; mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(-1,1,1); mp.inputs['Location'].default_value=(1,0,0); l.new(uv.outputs[0],mp.inputs[0])
    im=[]
    for k,src in((a,uv.outputs[0]),(b,mp.outputs[0])):
        x=n.new('ShaderNodeTexImage'); x.image=bpy.data.images.load(f'{D}/{os.environ.get('TEX','tex')}/{k:02d}.png'); x.interpolation='Cubic'; x.extension='EXTEND'; l.new(src,x.inputs[0]); im.append(x)
    g=n.new('ShaderNodeNewGeometry'); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; c=[i for i in mx.inputs if i.type=='RGBA']; o=[i for i in mx.outputs if i.type=='RGBA'][0]
    l.new(g.outputs['Backfacing'],mx.inputs[0]); l.new(im[0].outputs[0],c[0]); l.new(im[1].outputs[0],c[1]); sat=n.new('ShaderNodeHueSaturation'); sat.inputs['Saturation'].default_value=SAT; l.new(o,sat.inputs['Color']); o=sat.outputs[0]; l.new(o,p.inputs['Base Color'])
    tr=n.new('ShaderNodeBsdfTranslucent'); l.new(o,tr.inputs[0]); ms=n.new('ShaderNodeMixShader'); ms.inputs[0].default_value=.04; l.new(p.outputs[0],ms.inputs[1]); l.new(tr.outputs[0],ms.inputs[2]); out=next(x for x in n if x.type=='OUTPUT_MATERIAL'); l.new(ms.outputs[0],out.inputs[0])
    nf=n.new('ShaderNodeTexNoise'); nf.inputs['Scale'].default_value=420; nf.inputs['Detail'].default_value=3; nw=n.new('ShaderNodeTexNoise'); nw.inputs['Scale'].default_value=3.1; ad=n.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.035; l.new(nf.outputs[0],ad.inputs[0]); l.new(nw.outputs[0],ad.inputs[2])
    for q in(nf,nw): l.new(uv.outputs[0],q.inputs['Vector'])
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.08; bp.inputs['Distance'].default_value=.03; l.new(ad.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],p.inputs['Normal']); return m
hojas=[]
for i in range(N):
    v=[(x/NX*W,(y/NY-.5)*H,0) for y in range(NY+1) for x in range(NX+1)]; f=[(y*(NX+1)+x,y*(NX+1)+x+1,(y+1)*(NX+1)+x+1,(y+1)*(NX+1)+x) for y in range(NY) for x in range(NX)]
    me=bpy.data.meshes.new(f'h{i}'); me.from_pydata(v,[],f); u=me.uv_layers.new(name='UV')
    for lp in me.loops: q=lp.vertex_index; u.data[lp.index].uv=((q%(NX+1))/NX,(q//(NX+1))/NY)
    for p in me.polygons: p.use_smooth=True
    me.materials.append(mat(2*i+1,2*i+2)); o=bpy.data.objects.new(f'h{i}',me); S.collection.objects.link(o); hojas.append(me); o.shape_key_add(name='a'); k=o.shape_key_add(name='b')
    for fr_,va in((9,0.),(11,1.)): k.value=va; k.keyframe_insert('value',frame=fr_)
    try:
        for c in me.shape_keys.animation_data.action.fcurves:
            for q in c.keyframe_points: q.interpolation='LINEAR'
    except AttributeError: pass
def pose(t,cual):
    pr=[prog(i,t) for i in range(N)]; izq=sum(ease(p) for p in pr); ab=min(1,izq*(N-izq)/22)
    for i,me in enumerate(hojas):
        p=pr[i]; e=ease(p); ez=ease((p-.5)/.4); z0=T*((N-i)*(1-ez)+(i+1)*ez); co=[]
        for y in range(NY+1):
            x=z=0.; esq=.10*(1-y/NY); xs=[0.];zs=[0.]
            for k in range(NX):
                s=(k+.5)/NX; d=.42; a=math.pi*ease(p*(1+d+.10)-d*(1-s)-esq); x+=math.cos(a)*W/NX; z+=math.sin(a)*W/NX; xs.append(x); zs.append(z)
            for k in range(NX+1):
                s=k/NX; b=ab*.05*(math.sin(math.pi*min(1,s*1.0))**.8 if 0<s<1 else 0)*(1-.35*s); co+=[xs[k],(y/NY-.5)*H,zs[k]+z0*(1-ab+ab*min(1,.35+s*6))+b]
        me.shape_keys.key_blocks[cual].data.foreach_set('co',co); me.update()
    return izq
# mesa
bpy.ops.mesh.primitive_plane_add(size=60); m=bpy.data.materials.new('mesa'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; p=next(x for x in n if x.type=='BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value=.55
tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.3,6.5,1); mp.inputs['Rotation'].default_value=(0,0,.12); ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=2.2; ns.inputs['Detail'].default_value=14; ns.inputs['Roughness'].default_value=.66; ns.inputs['Distortion'].default_value=.6; r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.72; ca,cb={'roble':((.42,.29,.17,1),(.66,.50,.33,1)),'oscura':((.012,.012,.014,1),(.035,.035,.04,1)),'clara':((.62,.60,.57,1),(.78,.76,.73,1))}[MESA]; r.color_ramp.elements[0].color=ca; r.color_ramp.elements[1].color=cb
l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],ns.inputs['Vector']); l.new(ns.outputs[0],r.inputs[0]); l.new(r.outputs[0],p.inputs['Base Color']); bpy.context.object.data.materials.append(m)
def luz(loc,e,sz,c):
    d=bpy.data.lights.new('l','AREA'); d.energy=e; d.size=sz; d.color=c; o=bpy.data.objects.new('l',d); o.location=loc; o.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o)
luz((-5.5,3.6,5.2),620,2.2,(1,.99,.97)); luz((4.5,-3.0,4.0),140,4.0,(.90,.95,1))
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; n=w.node_tree.nodes; b=next(x for x in n if x.type=='BACKGROUND'); e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(EXR); hs=n.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.8; w.node_tree.links.new(e.outputs[0],hs.inputs['Color']); w.node_tree.links.new(hs.outputs[0],b.inputs[0]); b.inputs[1].default_value=.75
import bmesh
def torno(perf,loc,mt):
    ve=[];fa=[];M=72
    for r_,z_ in perf: ve+=[(r_*math.cos(2*math.pi*k/M),r_*math.sin(2*math.pi*k/M),z_) for k in range(M)]
    for a in range(len(perf)-1): fa+=[(a*M+k,a*M+(k+1)%M,(a+1)*M+(k+1)%M,(a+1)*M+k) for k in range(M)]
    me=bpy.data.meshes.new('t'); me.from_pydata(ve,[],fa); me.materials.append(mt); [setattr(p,'use_smooth',True) for p in me.polygons]; o=bpy.data.objects.new('t',me); o.location=loc; S.collection.objects.link(o); return o
def liso(c,ro):
    m=bpy.data.materials.new('m'); m.use_nodes=True; p=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=ro; return m
TX=(2.62,1.62,0); cer=liso((.82,.80,.75),.16)
torno([(0,.01),(.30,.01),(.34,.03),(.40,.12),(.425,.3),(.43,.86),(.42,.88),(.405,.86),(.40,.3),(.37,.12),(.0,.07)],TX,cer); torno([(0,.70),(.40,.70)],TX,liso((.035,.014,.006),.06))
bpy.ops.mesh.primitive_torus_add(location=(TX[0]+.47,TX[1]+.12,.46),rotation=(math.pi/2,0,.25),major_radius=.22,minor_radius=.042,major_segments=64,minor_segments=24); bpy.context.object.scale=(.85,1.15,1); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(cer)
cd=bpy.data.cameras.new('c'); cd.lens=50; cam=bpy.data.objects.new('c',cd); S.collection.objects.link(cam); S.camera=cam; cd.dof.use_dof=True; cd.dof.aperture_fstop=1.6; cd.sensor_width=36
K=[(0,.95,-.05,7.4,-22,44),(2.4,.9,-.08,6.5,-11,56),(4.4,0,-.1,7.0,-4,64),(8.6,0,-.1,6.85,5,62),(11.8,0,-.1,6.8,-5,64),(15.4,0,-.1,6.8,5,62),(19.0,0,-.1,6.8,-3,64),(21.2,-.9,-.08,6.5,9,57),(DUR,-.9,-.05,6.6,14,51)]
def camara(t):
    for a,b in zip(K,K[1:]):
        if t<=b[0]: break
    q=(t-a[0])/(b[0]-a[0]); q=max(0,min(1,q)); q=q*q*(3-2*q); c=[a[k]+(b[k]-a[k])*q for k in range(1,6)]
    az,el=math.radians(c[3]),math.radians(c[4]); g=Vector((c[0],c[1],.12)); pos=g+c[2]*Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))); cam.location=pos; cd.dof.focus_distance=c[2]-.05; cam.rotation_euler=(g-pos).to_track_quat('-Z','Y').to_euler()
R=S.render; R.engine='CYCLES'; pf=bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type='METAL'; pf.get_devices(); [setattr(x,'use',x.type!='CPU') for x in pf.devices]
C=S.cycles; C.device='GPU'; C.samples=int(A[5]); C.use_adaptive_sampling=True; C.adaptive_threshold=.05; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.max_bounces=5; C.sample_clamp_indirect=4; R.use_persistent_data=True; R.use_motion_blur=True; R.motion_blur_shutter=.32
R.resolution_x,R.resolution_y=W0,H0; R.image_settings.file_format='PNG'; R.image_settings.compression=30; S.view_settings.view_transform='Standard'; S.view_settings.look='Medium High Contrast'; S.view_settings.exposure=float(A[4]) if len(A)>4 else 0
if '-' in FR: a,b=map(int,FR.split('-')); fr=range(a,b)
else: fr=[int(float(x)*FPS) for x in FR.split(',')]
for f in fr:
    o=f'{OUT}/{f:04d}.png'
    if os.path.exists(o): continue
    t=f/FPS; pose(t-1/FPS,'a'); pose(t+1/FPS,'b'); S.frame_set(10); camara(t); R.filepath=o; bpy.ops.render.render(write_still=True)
print('LISTO',DUR*FPS)
