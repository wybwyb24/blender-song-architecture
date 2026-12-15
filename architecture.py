"""北宋木构、临水聚落与东溪磨坊。One Blender unit = 1 m.
Run architecture.build() after creating the shared river basin. All geometry is
authored in object-local space, with the mill at local water level and the
village and monastery origins at grade. No images or view-dependent geometry.
"""
import math as m
import random
import numpy as np

# Albedos are scene-linear. Geometry uses these keys, not scene material indices.
_PALETTE = {
    'wood':       ((.176,.083,.036),.66),
    'woodheart':  ((.104,.047,.021),.69),
    'woodcut':    ((.243,.132,.061),.63),
    'woodwear':   ((.273,.158,.086),.70),
    'woodwet':    ((.059,.034,.019),.36),
    'wooddoor':   ((.060,.031,.019),.57),
    'woodlacquer':((.207,.052,.025),.47),
    'woodold':    ((.146,.078,.038),.74),
    'tile':       ((.063,.068,.073),.74),
    'tileash':    ((.101,.107,.108),.69),
    'tilecap':    ((.128,.132,.134),.62),
    'tileblack':  ((.039,.043,.048),.70),
    'straw':      ((.319,.202,.086),.86),
    'strawcut':   ((.427,.277,.121),.84),
    'stone':      ((.23,.208,.172),.85),
    'stoneaged':  ((.165,.157,.143),.82),
    'stonewet':   ((.091,.094,.078),.52),
    'stonemoss':  ((.073,.081,.043),.69),
    'stonebrick': ((.143,.107,.080),.78),
    'plaster':    ((.596,.511,.372),.89),
    'plasterold': ((.461,.378,.259),.91),
    'plasterburnt':((.130,.087,.047),.91),
    'plasterlime':((.344,.283,.193),.90),
    'metal':      ((.147,.103,.059),.46),
    'cloth':      ((.079,.176,.166),.84),
    'clothrust':  ((.316,.085,.033),.85),
    'clothhemp':  ((.398,.281,.148),.84),
    'clothgrain': ((.313,.223,.125),.91),
    'clothlantern':((.775,.373,.093),.74),
    'woodsilver': ((.191,.139,.096),.79),
    'woodpeel':   ((.257,.174,.113),.76),
    'woodbark':   ((.081,.053,.032),.84),
    'tileliver':  ((.113,.087,.065),.80),
    'tilelichen': ((.071,.082,.059),.85),
    'tilepot':    ((.209,.113,.064),.39),
    'tilejar':    ((.066,.084,.065),.21),
    'tileceladon':((.214,.271,.201),.25),
    'clothlinen': ((.431,.362,.227),.92),
    'clothindigo':((.040,.071,.089),.83),
    'cordhemp':   ((.186,.124,.064),.82),
    'strawreed':  ((.214,.138,.066),.90),
    'stoneearth': ((.083,.068,.055),.84),
    'stonelime':  ((.155,.146,.129),.75),
    'stoneochre': ((.168,.119,.073),.86),
    'stonelichen':((.042,.057,.033),.88),
}

def _materials():
    import bpy
    out = {}
    for key,(c,rough) in _PALETTE.items():
        mat = bpy.data.materials.new("汀州 · "+key)
        out[key] = mat
        mat.diffuse_color = (*c,1.)
        mat.roughness = rough
        mat.use_nodes = True
        nt = mat.node_tree
        bs = nt.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*c,1.)
        bs.inputs['Roughness'].default_value = rough
        if key == 'metal':
            bs.inputs['Metallic'].default_value = mat.metallic = .72
        def node(kind,x,y):
            n = nt.nodes.new(kind)
            n.location=(x,y)
            return n
        link = nt.links.new
        coords = node('ShaderNodeTexCoord',-1220,0)
        vec = coords.outputs['Object']
        if 'wood' in key or 'straw' in key:
            scale = node('ShaderNodeVectorMath',-1030,-10)
            scale.operation='MULTIPLY'
            # Deck boards run across the river crossing. Piles run vertically.
            scale.inputs[1].default_value = (
                (.28,3.8,3.2) if key in ('woodwear','woodold','woodcut') else
                (3.1,3.1,.36) if key in ('woodwet','wooddoor','woodheart') else
                (2.8,.51,2.6))
            link(vec,scale.inputs[0])
            woodvec = scale.outputs[0]
        else:
            woodvec = vec
        def noise(vector,scale,y):
            tex = node('ShaderNodeTexNoise',-800,y)
            tex.inputs['Scale'].default_value = scale
            tex.inputs['Detail'].default_value = 4.0
            tex.inputs['Roughness'].default_value = .65
            link(vector,tex.inputs['Vector'])
            return tex.outputs[0]
        broad = noise(vec,1.45,230)
        grain = noise(woodvec,16 if key!='water' else 9,-80)
        mixed = node('ShaderNodeMixRGB',-552,200)
        mixed.inputs[0].default_value = .51
        link(broad,mixed.inputs[1])
        link(grain,mixed.inputs[2])
        ramp=node('ShaderNodeValToRGB',-354,270)
        for e,p in zip(ramp.color_ramp.elements,(.29,.70)):
            e.position=p
        link(mixed.outputs[0],ramp.inputs[0])
        # Object-local colour does not swim on the wheel or loose cloth.
        vc=node('ShaderNodeVertexColor',-371,515)
        vc.layer_name='Joinery'
        for e,f in zip(ramp.color_ramp.elements,(.36,1.48)):
            e.color=(f,f,f,1.)
        mod=node('ShaderNodeMixRGB',-95,462)
        mod.blend_type='MULTIPLY'
        mod.inputs[0].default_value=.76
        link(vc.outputs['Color'],mod.inputs[1])
        link(ramp.outputs[0],mod.inputs[2])
        link(mod.outputs[0],bs.inputs['Base Color'])
        bump=node('ShaderNodeBump',-294,-160)
        bump.inputs['Strength'].default_value=.22
        bump.inputs['Distance'].default_value=(.00072 if key in ('metal','tileceladon','tilejar','tilepot') else
                                               .004 if key.startswith(('wood','tile')) else .017)
        link(grain,bump.inputs['Height'])
        link(bump.outputs['Normal'],bs.inputs['Normal'])
        if key=='clothlantern':
            # A lit silk shade admits scattered light from the oil flame inside.
            shade=node('ShaderNodeBsdfTranslucent',246,-225)
            shade.inputs[0].default_value=(*c,1.)
            mix=node('ShaderNodeMixShader',475,82)
            mix.inputs[0].default_value=.67
            link(bs.outputs[0],mix.inputs[1])
            link(shade.outputs[0],mix.inputs[2])
            link(mix.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
    return out

def add(a,b):
    return a[0]+b[0],a[1]+b[1],a[2]+b[2]

def minus(a,b):
    return a[0]-b[0],a[1]-b[1],a[2]-b[2]

def mult(a,s):
    return a[0]*s,a[1]*s,a[2]*s

def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def unit(a):
    return mult(a,1/m.sqrt(sum(e*e for e in a)))

def lerp(a,b,t):
    return add(a,mult(minus(b,a),t))

def up(a,z):
    return a[0],a[1],a[2]+z

def basis(a,b):
    z=unit(minus(b,a))
    x=unit(cross((0.,0.,1.) if abs(z[2])<.999 else (0.,1.,0.),z))
    return x,cross(z,x)

_Q=((-1,-1),(1,-1),(1,1),(-1,1))
_B=tuple((x,y,z) for z in (-1,1) for x,y in _Q)
_F=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))

def _rings(sides,steps,closed=True):
    faces=[(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j)
           for i in range(steps-1) for j in range(sides)]
    if closed:
        faces.extend([tuple(range(sides-1,-1,-1)),tuple(range((steps-1)*sides,steps*sides))])
    return faces

_EIGHT=_rings(8,4)
_OCTS=((-1,0),(0,-1),(0,-1),(1,0),(1,0),(0,1),(0,1),(-1,0))
_CORNERS=((-1,-1),(-1,-1),(1,-1),(1,-1),(1,1),(1,1),(-1,1),(-1,1))

def _weather(mesh,me):
    """Tint separate members on the ground, not in screen space.
    A common POINT attribute is consumed in both the .blend and raster pass."""
    xyz=np.asarray(mesh.verts,'f')
    info=np.asarray(mesh.member,'f')
    count=info[:,0].astype(np.int32)
    mid,rand,vary=np.repeat(info[:,1:],count,axis=0).T
    mid=mid.astype(np.int32)
    pal=list(mesh.slots)
    cols=np.array([_PALETTE.get(k,((.25,.25,.25),1))[0] for k in pal],'f')[mid]
    flags=np.array([[k.startswith(p) for p in ('wood','stone','tile','plaster','straw','clothlantern')] for k in pal])[mid]
    wood,stone,tile,lime,straw,lantern=flags.T
    x,y,z=xyz.T
    # Low-frequency difference in run-off and sun bleaching between members.
    a=np.sin(.97*x+2.886*y-.193*z)+.66*np.sin(3.43*x+.13*y+1.21*z)
    b=np.sin(6.17*x+.83*y+.16*z+1.4*a)+.47*np.sin(14.167*y+8.323*x+1.84*z)
    d=np.sin(23.14*x+18.49*y+3.10*z+.477*b)
    bleach=np.clip(.195+.11*a+.132*b+.05*rand,.0,.8)
    v=.97+rand*.088+.055*a+.025*d
    v[wood]+=rand[wood]*.067+.045*b[wood]
    v[stone]+=.068*rand[stone]+.114*b[stone]
    v[lime]+= .072*b[lime]-.038*d[lime]
    v[tile]+=.059*b[tile]-.032*np.abs(d[tile])
    # Courses weather in patches. Leave pottery and metal unaffected by roof stains.
    roof=np.array([k in ('tile','tileash','tilecap','tileblack','tilelichen','tileliver') for k in pal])[mid]
    if roof.any():
        waves=np.sin(.57*x+.26*y+.094*z+.19*a)+.49*np.cos(1.327*x+1.765*y-.28*z+.19*b)
        age=roof*np.clip(.34+.47*waves+.094*b+.079*d,0.,1.)
        v*=1.-.196*age
        cols[:,2]*=1.-.124*age
        cols[:,1]*=1.+.042*age
    # A damp tied bundle ages together. Avoid a checkerboard of fresh stalks.
    v[straw]+=.034*rand[straw]+.022*b[straw]
    if straw.any() and mesh.name.startswith(('东溪','江村','南堍')):
        old=np.clip(.25+.36*np.sin(.86*x-.43*y)+.11*a+.084*b,0.,1.)
        v[straw]*=.866-.21*old[straw]
        cols[straw]=cols[straw]*.64+np.array([.258,.176,.095])*.36
    # Ease the sRGB red dominance of aged cellulose. No cyan or green dye.
    cols[wood]=cols[wood]*(1.-bleach[wood,None]*.51)+np.array([.137,.121,.100])*bleach[wood,None]*.51
    cols[:,0]*=1.+.060*vary
    cols[:,2]*=1.-.064*vary
    if ('立轮' not in mesh.name and '卧轮' not in mesh.name):
        elev=z+float(mesh.pos[2])
        wet=(stone|wood)*np.clip((.702-elev+.048*b+.055*d)*2.1,0,1)
        v*=1.-.36*wet
        cols[:,0]*=1.-.097*wet
    else:
        # Paddle fibres retain spray. The darkened strip follows the rim.
        v*=1.-.39*np.clip((np.hypot(y,z)-1.175)*2.,0,1)
        if '立轮' in mesh.name:
            wear=np.clip((np.hypot(y,z)-1.605)*13+.089*b,0.,1.)
            v[wood]*=1.-.071*np.abs(b[wood])+.226*wear[wood]
            cols[wood,2]*=1.+.105*wear[wood]
    if '砖坝' in mesh.name:
        # The spray band rises toward the wheel opening; spalls retain silt.
        near=np.clip((3.5-np.abs(x))*.64,0,1)
        damp=np.clip(1.08-z*.91+near*.55+.157*a+.107*b,0,1)*stone
        v*=1.-.48*damp
        cols[:,1]*=1.+.083*damp
        cols[:,0]*=1.-.114*damp
    if lime.any():
        # Splash and carbonaceous grime: an irregular band that follows the
        # floor, plus torn areas where the lath has lost its lime finish.
        foot=.287
        if '前殿' in mesh.name or '后阁' in mesh.name:
            foot=np.where(z>4.64,4.66,.786)
        low=z-foot
        runoff=np.clip(.49-low+.103*a+.068*b+.042*d,0,1)*lime
        v*=1.-.51*runoff
        cols[:,2]*=1.-.156*runoff
        s=.57*np.sin(2.63*x+1.353*y+.253*a)+.426*np.cos(1.47*x-2.32*y+3.164*z)
        stain=np.clip((s+.261*b+.072*d-.66)*2.1,0.,1.)*lime
        v*=1.-.164*stain
        cols[:,1]*=1.-.059*stain
        cols[:,2]*=1.-.104*stain
        if '东溪' in mesh.name or '磨屋' in mesh.name:
            v*=1.-.19*lime*np.clip((low-2.22)*1.18+.09*b,0.,1.)
        if '云居院' in mesh.name:
            # Staining under exposed rail joints and changes in the rearward lime.
            stain=np.clip(.24+.26*np.sin(.678*x-.26*z+.38*a)+.091*b+.076*d,0.,1.)
            v*=1.-lime*(.091+.23*stain)
    if lantern.any():
        q=z[lantern]
        dz=(q-(q.max()+q.min())*.5)
        v[lantern]=.918-.589*np.minimum(1.,(dz/.178)**2)
    cols*=np.maximum(.16,v)[:,None]
    rgba=np.ones((len(x),4),'f')
    rgba[:,:3]=np.clip(cols,.004,.86)
    attr=me.color_attributes.new(name='Joinery',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',rgba.ravel())

class Mesh:
    def __init__(self,name,pos=(0,0,0),angle=0):
        self.name,self.pos,self.angle = name,pos,angle
        self.verts,self.faces,self.slots,self.ids=[],[],{},[]
        self.member=[]
        self.rng=random.Random(str(name)+str(pos))
        self.finework=name.startswith(('溪磨','东溪','利往','云居院'))
    def poly(self,material,pts,faces):
        n=len(self.verts)
        self.verts.extend(pts)
        self.faces.extend(tuple(i+n for i in f) for f in faces)
        self.ids.extend([self.slots.setdefault(material,len(self.slots))]*len(faces))
        self.member.append((len(pts),self.slots[material],self.rng.uniform(-1,1),self.rng.uniform(-1,1)))
    def hewn(self,k,a,b,axisU,axisV,w,h):
        # Clip the corners with real geometry. Separate end cuts catch the sun.
        stone=k.startswith('stone')
        depth=m.dist(a,b)
        w,h=w*.5,h*.5
        s=min(w,h,depth*.34)
        radius=min(.032 if stone else .013,s*(.24 if stone else .127))
        R=self.rng.uniform
        bevel=[radius*R(.64,1.4) for _ in range(8)]
        pts=[]
        for t,shrink in ((0,1),(radius/depth,0),(1-radius/depth,0),(1,1)):
            x,y,z=lerp(a,b,t)
            for i,((j,k0),(du,dv)) in enumerate(zip(_CORNERS,_OCTS)):
                q=bevel[i]*R(.81,1.24)
                u=j*(w-q*(1-abs(du))-radius*shrink*.72)
                v=k0*(h-q*(1-abs(dv))-radius*shrink*.72)
                if stone:
                    u+=R(-.093,.093)*radius
                    v+=R(-.097,.097)*radius
                pts.append((x+u*axisU[0]+v*axisV[0],y+u*axisU[1]+v*axisV[1],z+u*axisU[2]+v*axisV[2]))
        self.poly(k,pts,_EIGHT)
    def infill(self,k,c,size):
        # Thin lime render applied to flexible lath. Both sides have relief.
        w,d,h=size
        thick=min(w,d)
        horizontal=w>=d
        u=max(w,d)
        N=max(2,min(52,round(u/.18)))
        H=max(2,min(21,round(h/.16)))
        ox,oy,oz=c
        r=self.rng
        seed=r.uniform(-4.,4.)
        pts=[];faces=[]
        for side in (-1,1):
            start=len(pts)
            for j in range(H+1):
                for i in range(N+1):
                    x=(i/N-.5)*u
                    z=(j/H-.5)*h
                    spread=(.006*m.sin(x*4.+.43*z+seed)+.003*m.cos(3*z+1.9*x)+r.uniform(-.002,.002))
                    y=side*(thick*.5+min(.95,thick*20)*spread)
                    pts.append((ox+x,oy+y,oz+z) if horizontal else (ox-y,oy+x,oz+z))
                    if i and j:
                        a=len(pts)-1
                        q=(a-N-2,a-N-1,a,a-1)
                        faces.append(q if side<0 else q[::-1])
        a0=(N+1)*(H+1)
        border=list(range(N))+[j*(N+1)+N for j in range(H)]+[H*(N+1)+j for j in range(N,0,-1)]+[j*(N+1) for j in range(H,0,-1)]
        for a,b in zip(border,border[1:]+border[:1]):
            faces.append((b,a,a+a0,b+a0))
        self.poly(k,pts,faces)
    def box(self,k,c,size):
        if self.finework:
            if k.startswith('plaster') and min(size)>.012:
                return self.infill(k,c,size)
            if k.startswith(('wood','stone')) and max(size)>.124 and min(size)>.028:
                ax=max(range(3),key=size.__getitem__)
                X=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
                t=mult(X[ax],.5*size[ax])
                return self.hewn(k,minus(c,t),add(c,t),X[(ax+1)%3],X[(ax+2)%3],size[(ax+1)%3],size[(ax+2)%3])
        a,b,d=[s*.5 for s in size]
        x,y,z=c
        self.poly(k,[(x+i*a,y+j*b,z+l*d) for i,j,l in _B],_F)
    def beam(self,k,a,b,w,h=None):
        x,y=basis(a,b)
        if self.finework and min(w,h or w)>.031 and k.startswith(('wood','stone')) and m.dist(a,b)>.14:
            return self.hewn(k,a,b,x,y,w,h or w)
        u,v=mult(x,.5*w),mult(y,.5*(h or w))
        offs=[add(mult(u,i),mult(v,j)) for i,j in _Q]
        self.poly(k,[add(p,o) for p in (a,b) for o in offs],_F)
    def rod(self,k,a,b,r,n=8,r1=None):
        x,y=basis(a,b)
        if self.finework and r>=.09 and k.startswith(('wood','stone')):
            n=max(16,n)
        rim=[add(mult(x,m.cos(i*m.tau/n)),mult(y,m.sin(i*m.tau/n))) for i in range(n)]
        self.poly(k,[add(p,mult(q,t)) for p,t in ((a,r),(b,r1 or r)) for q in rim],
                  [tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+
                  [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
    def shaft(self,k,x,y,z0,z1,r,n=8,r1=None):
        self.rod(k,(x,y,z0),(x,y,z1),r,n,r1)
    def sheet(self,k,points,thick=.07):
        # points go counterclockwise as seen from outside.
        p=list(points)
        self.poly(k,[up(q,-thick) for q in p]+p,_F)
    def send(self):
        import bpy
        me=bpy.data.meshes.new(self.name)
        me.from_pydata(self.verts,[],self.faces)
        for key in self.slots:
            me.materials.append(_MATS[key])
        me.polygons.foreach_set('material_index',self.ids)
        smooth=np.array([k in ('tilejar','tilepot','tileceladon','clothgrain','clothhemp','clothlantern')
                         for k in self.slots])
        if smooth.any():
            me.polygons.foreach_set('use_smooth',np.ascontiguousarray(smooth[np.asarray(self.ids)]))
        _weather(self,me)
        me.update()
        ob=bpy.data.objects.new(self.name,me)
        _GROUP.objects.link(ob)
        ob.location=self.pos
        ob.rotation_euler.z=self.angle
        return ob

def rail(g,a,b,pitch=1.64,height=.91,mat='woodheart',slim=False):
    n=max(1,round(m.dist(a,b)/pitch))
    s=.084 if slim else .108
    if not hasattr(g,'railnodes'):g.railnodes=set()
    for i in range(n+1):
        p=lerp(a,b,i/n)
        token=tuple(round(x,2) for x in p)
        if token in g.railnodes:continue
        g.railnodes.add(token)
        g.beam(mat,up(p,-.10),up(p,height+.092),s)
        if not slim:
            g.box('woodcut',up(p,height+.078),(s*1.24,s*1.24,.036))
    for h,w in ((.18,.78),(.54,.56),(1.,1.)):
        g.beam(mat,up(a,h*height),up(b,h*height),s*w,s*w*.79)
    if not slim:
        g.beam('woodold',up(a,height+.038),up(b,height+.038),.129,.026)

def _courses(g,p,a,b,stop,extent=1.,minor=False):
    """Lapped concave fields and round cover rolls, clipped to each hip.
    p is the same roof-section transform as the timber rafters. The high end
    of each tile tucks beneath the lower projecting lip of the next course."""
    rows=max(1,round(b*extent/.232))
    n=max(4,round(a*2/.218))
    pitch=2*a/n
    rng=g.rng
    R=rng.uniform
    profile=((0,.056),(.146,.045),(.246,.014),(.50,.001),(.754,.014),(.854,.045),(1.,.056))
    m0=len(profile)
    faces=[(j,j+1,j+1+m0,j+m0) for j in range(m0-1)]
    faces.extend((2*m0+j,2*m0+j+1,j+1,j) for j in range(m0-1))
    # Tile underside sits in the bedding mortar and continues beneath the lap.
    # Keep a net underside at the open projecting drip edge.
    eaves=faces+[(2*m0+j,m0+j,m0+j+1,2*m0+j+1) for j in range(m0-1)]
    edges=[-a]+[-a+pitch*i+R(-.017,.017) for i in range(1,n)]+[a]
    for i in range(n):
        run=edges[i]
        pitch=edges[i+1]-run
        center=run+pitch*.5
        limit=min(stop(center),extent)
        if limit<.009: continue
        moss=(m.sin(.93*center+.1*b)+.31*m.sin(6.47*center)+R(-.09,.16))>.86
        steps=[(-R(.070,.142) if not minor else -.047)/b]
        for row in range(1,rows):
            if extent*row/rows>limit-.012:break
            steps.append(row*extent/rows+R(-.015,.015)/b)
        steps.append(limit)
        for j,(lo,hi) in enumerate(zip(steps,steps[1:])):
            k=rng.choices(('tile','tileash','tileblack','tileliver','tilelichen'),(72,22,5,1,5 if moss else 1))[0]
            dz=R(-.008,.009)
            damp=.5+.5*m.sin(.845*center+.63*b+4.93*lo)
            crown=R(.51,.83) if g.name.startswith('云居院') else R(.78,1.04)
            roll=R(-.011,.011)
            nick=(rng.random() < (.10 if j==0 else .016))
            chip=rng.randrange(1,m0-1)
            pts=[]
            # Corners meet their neighbours on the same underlying curvature.
            for row in range(3):
                for l,(u,h) in enumerate(profile):
                    x=run+pitch*u
                    t=hi if row==1 else lo
                    if row==1: t+=.035/b
                    elif nick and l==chip: t+=.038/b
                    t=min(stop(x),t)
                    wave=.008*m.sin(2.33*x+2*t)+.007*m.sin(5.4*x-t)+roll*(u-.5)
                    wave-=.012*damp*(1.-t)
                    # Slightly varied fall / lapping. Rise at the drip edge
                    # separates shadow and upper glaze at low camera angles.
                    height=(.041 if row==1 else .062)+wave+dz+h*crown
                    if row==2: height-=.024
                    pts.append(p(x,t,height))
            g.poly(k,pts,eaves if j==0 else faces)
        if not minor:
            g.rod('tileash' if rng.random()<.456 else 'tile',p(run,.032,.054),
                  p(run,steps[0]-.009,.058),.053,9,R(.044,.051))

def _thatch(g,p,a,b):
    """Overlapping straw sheaves with projecting cut ends and reed ties."""
    rng=g.rng
    R=rng.uniform
    for row,t in enumerate((0.,.204,.421,.639,.839)):
        for j in range(round(a*2/.061)):
            i=-a+.015+j*.061+R(-.021,.021)
            k=rng.choices(('straw','strawreed','strawcut'),(58,31,11))[0]
            u=t-R(.015,.068)-.037*m.sin(1.654*i+row*.77)-.023*m.cos(4.193*i-row*.64)
            if not row:u=max(-.073,u)
            hi=min(t+R(.27,.355),1.015)
            end=R(-.015,.021)+.019*m.sin(2.823*i+.41*row)
            tilt=R(-.037,.037)+.044*m.sin(1.43*i-.544*row)
            w=R(.041,.062)
            pts=[]
            for q,h in ((u,end+.062),(.74*u+.26*hi,.080+end),(.5*u+.5*hi,.035+end),(hi,.007)):
                for k0 in (-1,0,1):
                    pts.append(p(i+w*k0+tilt*(q-u)*2,q,h+(0 if k0 else .019)))
            g.poly(k,pts,[(j,j+1,j+4,j+3) for j in (0,1,3,4,6,7)])
            # Some short stalks break the cut instead of a comb-like trim.
            for l in range(8 if not row else 3):
                x=i+R(-.048,.048)
                g.rod(rng.choice((k,'straw','strawreed','strawcut')),
                    p(x,u-R(.005,.029),end+R(-.121,.076) if not row else end+R(-.028,.092)),
                    p(x+R(-.051,.056),u+R(.132,.213),end+R(.036,.098)),R(.004,.009),3,R(.001,.006))
    for u in (.176,.632,.931):
        g.rod('woodold',p(-a,u,.087),p(a,u,.087),.023,7)
        for x in range(-int(a),int(a)+1):
            g.rod('cordhemp',p(x,u-.035,.005),p(x,u,.116),.008,4)
            g.rod('cordhemp',p(x,u,.116),p(x,u+.043,.012),.008,4)

def roof(g,x,y,z,width,depth,rise,axis=0,kind='gable',straw=False,fine=False,crest=False):
    """Roof skin divided at the purlins. The same surface supports tile rolls,
    eaves, gable battens and rafters. The flank of a hip-gable stops short of the ridge."""
    a,b=width*.5,depth*.5
    apex=(kind=='peak')
    hip=(kind=='hip')
    eave=('straw' if straw else 'tile')
    cap=('strawcut' if straw else 'tilecap')
    def pt(i,j,h):
        return (x-j,y+i,z+h) if axis else (x+i,y+j,z+h)
    def pos(t):
        if apex: return max(.015,a*(1-t))
        if hip: return a-b*.55*min(1,t/.57)
        return a
    def h(t): return rise*t*(.76+.24*t)
    lev=[0,.27,.57,.81,1.] if fine else [0,.57,1.]
    detailed=fine and g.finework
    for side in (-1,1):
        def p(i,t,extra=0):
            return pt(side*i,-side*b*(1-t),h(t)+extra)
        for s,t in zip(lev,lev[1:]):
            g.sheet(eave,(p(-pos(s),s),p(pos(s),s),p(pos(t),t),p(-pos(t),t)),.155 if straw else .092)
            for i in (-1,1):
                g.beam(cap,p(i*pos(s),s,.024),p(i*pos(t),t,.024),.148 if apex or hip else .114,.101)
            if apex or (hip and s<.57):
                def q(i,u):
                    return pt(side*pos(u),side*i*b*(1-u),h(u))
                g.sheet(eave,(q(-1,s),q(1,s),q(1,t),q(-1,t)),.085)
        g.beam('woodheart',p(-a,0,-.123),p(a,0,-.123),.133,.13)
        if apex or hip:
            g.beam('woodheart',pt(side*a,-b,-.12),pt(side*a,b,-.12),.132,.128)
        if not apex:
            u=.57 if hip else 0
            loc=pos(u)-.045
            g.poly('woodheart' if fine else 'woodold',
                (pt(side*loc,-side*b*(1-u),h(u)-.065),
                 pt(side*loc,side*b*(1-u),h(u)-.065),pt(side*loc,0,rise-.062)),[(0,1,2)])
            g.beam('wood',pt(side*loc,-b*(1-u),h(u)-.122),pt(side*loc,b*(1-u),h(u)-.122),.14,.137)
            g.beam('wood',pt(side*(loc+.034),0,h(u)-.09),pt(side*(loc+.034),0,rise-.13),.126)
        if detailed:
            def stop(ax):
                if apex:return 1.-abs(ax)/a
                if not hip or abs(ax)<=pos(1):return 1.
                return .57*(a-abs(ax))/(a-pos(1))
            if straw:
                _thatch(g,p,a,b)
            else:
                _courses(g,p,a,b,stop)
                for i in (-1,1):
                    for s,t in zip(lev,lev[1:]):
                        g.rod('tilecap',p(i*pos(s),s,.084),p(i*pos(t),t,.084),.089,9)
                if apex or hip:
                    def hipmap(i,t,dz):
                        return pt(side*pos(t),side*i,h(t)+dz)
                    _courses(g,hipmap,b,a if apex else b*.55/.57,lambda ax:1.-abs(ax)/b,1. if apex else .57,True)
            for j in range(round(width/.417)):
                ax=-a+(j+.5)*.417
                g.beam('woodcut',p(ax,-.019,-.143),p(ax,min(.59,stop(ax)),-.116),.082,.093)
        elif g.name.startswith('云居院') and not straw and not hip and not apex:
            # Narrower outbuildings retain a rolled clay roof with folded
            # lips at the eave, even when seen across the main courtyard.
            count=round(width/.224)
            for i in range(count):
                ax=a*((i+.5)*2/count-1.)
                rk=g.rng.choice(('tile','tile','tileash','tileblack'))
                for j in range(4):
                    u=(j-.044)/4.
                    g.rod(rk,p(ax,u,.042),p(ax,(j+1)/4.,.035),.05,6,.043)
                g.rod('tileash',p(ax,.043,.051),p(ax,-.03,.011),.047,7)
        elif fine:
            count=round(width/(.174 if straw else .207))
            for i in range(count):
                ax=a*((i+.5)*2/count-1.)
                tmax=(1.-abs(ax)/a) if apex else (1. if abs(ax)<=pos(1) else .57*(a-abs(ax))/(a-pos(1)))
                if tmax<=.01: continue
                # continuous convex tile rolls and varied straw ridges
                rk=(cap if i%4==0 else 'tileash') if not straw else ('strawcut' if i%3==0 else 'straw')
                m0=0.
                for t in lev[1:]:
                    m1=min(tmax,t)
                    g.beam(rk,p(ax,m0,.007),p(ax,m1,.007),.053 if not straw else .078,.048)
                    if t>=tmax: break
                    m0=t
                if i%2==0:
                    g.beam('woodcut',p(ax,0,-.144),p(ax,min(.48,tmax),-.116),.082,.093)
                if not straw:
                    g.rod(rk,p(ax,0,-.032),pt(side*ax,-side*(b+.064),-.06),.055,7)
                else:
                    g.beam('strawcut',p(ax,0,-.07),pt(side*ax,-side*(b+.065+.054*m.sin(i*43)),-.18),.043,.062)
            if apex or hip:
                count=round(depth/.19)
                for i in range(count):
                    ay=b*((i+.5)*2/count-1.)
                    stop=min(1 if apex else .57,1.-abs(ay)/b)
                    m0=0.
                    for t in lev[1:]:
                        u=min(t,stop)
                        g.beam('tileash',pt(side*pos(m0),ay,h(m0)+.008),pt(side*pos(u),ay,h(u)+.008),.06,.05)
                        if t>=stop:break
                        m0=t
    if apex:
        g.shaft('woodheart',x,y,z+rise-.21,z+rise+.46,.093,10,.065)
        g.shaft('metal',x,y,z+rise+.12,z+rise+.32,.145,10,.089)
    else:
        for j,(w,c) in enumerate(((.28,eave),(.193,cap))):
            g.beam(c,pt(-pos(1)-.08,0,rise+.07+j*.105),pt(pos(1)+.08,0,rise+.07+j*.105),w,.128)
        if detailed and not straw:
            run=pos(1)+.069
            count=max(1,round(2*run/.271))
            for i in range(count):
                u=(2*i/count-1)*run
                k=g.rng.choice(('tile','tileash','tileash','tilecap'))
                g.rod(k,pt(u,0,rise+.212),pt(u+2*run/count+.009,0,rise+.212),.099,9,.086)
        if crest:
            for k in (-1,1):
                g.beam('tileash',pt(k*pos(1),0,rise+.13),pt(k*(pos(1)+.23),0,rise+.65),.27,.25)
                g.beam('tilecap',pt(k*(pos(1)+.23),0,rise+.65),pt(k*(pos(1)+.11),0,rise+.84),.18,.16)

def _spin(ob,axis,speed):
    d=ob.driver_add('rotation_euler',axis).driver
    d.expression='(frame-1)*%.12f'%(speed/24.)
    return ob

def curtain(origin,width,drop,heading=0,phase=0.,key='cloth',loose=False):
    g=Mesh("江风 · 布幌",origin,heading)
    nx,ny=(19,18) if loose else (35,12)
    def p(i,j):
        t,u=i/nx,j/ny
        r=u*drop
        dz=.18+abs(2*t-1)**4*.62+.20*m.cos(m.pi*(t-.5)) if not loose else 1.
        ripple=(.009+.164*u)*m.sin(5*m.pi*t+u*1.8+phase)+r*.15+.018*u*m.sin(13*m.pi*t+.31*phase)
        hem=.011*m.sin(8.4*t+phase)+.014*m.cos(t*11.+phase)
        return ((t-.5)*width+.026*u*m.sin(4.2*u+t+phase),ripple,-r*dz+u*hem)
    for j in range(ny):
        for i in range(nx):
            v=[p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)]
            g.poly('clothhemp' if j==ny-1 else key,v,[(0,1,2,3)])
    _cable(g,'clothhemp',[p(j,ny) for j in range(nx+1)],.006,4)
    _cable(g,'clothgrain',[p(j,0) for j in range(nx+1)],.012,5)
    ob=g.send()
    d=ob.driver_add('rotation_euler',0).driver
    d.expression='%.5f*sin(frame*.091+%.5f)+.047*sin(frame*.183+%.5f)'%(.108 if loose else .076,phase,phase*3.)
    return ob

def _pile(g,x,y,h,r,wet,a,b):
    """Slight checking around the waterline; tie heights follow each bent."""
    R=g.rng.uniform
    n=21
    cuts={g.rng.randrange(0,7),g.rng.randrange(8,14),g.rng.randrange(15,21)}
    meridian=[]
    for i in range(n):
        t=(i+R(-.147,.147))*m.tau/n
        d=R(.968,1.035)
        if i in cuts:
            meridian.extend([(t-.039,d,0),(t,d,1),(t+.035,d,0)])
        else:meridian.append((t,d,0))
    pts=[]
    zz=[-9.7,-.7,.044,.182,wet+.163,wet+.301,wet+.534,.964,1.277,1.613,2.232,3.053,h-2.01,h-1.176,h-.872]
    for j,z in enumerate(zz):
        d=r*(1.043-.0161*z)
        lean=max(0.,-z)/9.7
        for t,d0,notch in meridian:
            u=t+.012*m.sin(4.1*t+z)+.023*m.sin(z*.85)
            rho=d*(d0+R(-.009,.009))-(R(.007,.037) if notch else 0.)
            pts.append((x+a*lean+rho*m.cos(u),y+b*lean+rho*m.sin(u),z+R(-.029,.029)))
    g.poly(g.rng.choice(('woodheart','woodbark','woodheart','woodold')),pts,_rings(len(meridian),len(zz)))

def _bales(g):
    """Sacks behind the outer landing rail. Leave the stair and bollards clear."""
    rng=random.Random(31134)
    for x,y in ((-7.67,-3.332),(-7.019,-3.447),(-7.51,-2.779),(7.38,2.59),(7.77,3.27)):
        _sack(g,x,y,1.008,rng.uniform(.731,.915),rng.uniform(.291,.358),rng)
    _basket(g,-8.156,-2.719,1.008,.562,.359)
    _basket(g,7.861,-2.753,1.008,.446,.329)
    _jar(g,-8.347,3.189,1.008,.738,'tilepot')
    _jar(g,-7.793,3.325,1.008,.608,'tilejar')
    _coil(g,-8.789,-1.926,1.008,1.293)
    _coil(g,8.804,1.774,1.008,.956)
    for s in (-1,1):
        for t in (-1,1):
            _lashing(g,s*9.25,t*1.11,1.187,.155,4,.017,.017)
            g.rod('woodbark',(s*9.25,t*1.11-.211,1.362),(s*9.25,t*1.11+.243,1.362),.025,6)
            # Hemp stays knotted at either bollard. No hanging cord crosses the fairway.
            if s<0 and t>0:
                _cable(g,'cordhemp',[(-9.249,.945,1.241),(-9.441,1.008,1.113),
                    (-9.488,1.131,.863),(-9.483,1.304,.691),(-9.429,1.414,.653),
                    (-9.387,1.565,.712),(-9.367,1.712,.993),(-9.318,1.892,1.291),
                    (-9.212,1.976,1.501)],.017,6)
    g.rod('woodcut',(-8.763,-4.22,2.343),(-8.77,-3.627,2.343),.026,8)
    _coil(g,-8.764,-3.799,2.361,1.231,True)

def _courtstep(g,i):
    """A return landing joins the last riser to level ground four metres inland."""
    x=9.08*i
    # fields._Bank.link supplies the earth core, reaching local z 1.681.
    # This revetment meets it on the face towards the river.
    g.box('stoneaged',(x,4.26,1.),(1.891,3.511,1.071))
    for j in range(6):
        for l in range(2):
            g.box(g.rng.choice(('stone','stonelime','stoneaged')),(x+i*(l-.5)*1.026,2.693+.584*j,1.624),
                  (1.031,.59,.158))
    for j in range(5):
        for q in range(4):
            _quoin(g,x+i*(q-1.5)*.519,2.413,.643+j*.194,.517,.196,
                    g.rng.choice(('stoneaged','stone','stoneaged','stonebrick')))
    for y in (2.693,3.277,3.864,4.448,5.033):
        g.box('stoneaged',(10.021*i,y,.986),(.379,.569,1.062))
    # A low outer rail turns the corner with the path.
    rail(g,(8.161*i,2.701,1.647),(10.007*i,2.701,1.647),slim=True)
    rail(g,(10.007*i,2.701,1.647),(10.007*i,5.705,1.647),slim=True)
    if i<0:
        _jar(g,-9.542,3.183,1.703,.64,'tilepot')
        _jar(g,-9.541,3.687,1.703,.42)
        _basket(g,-9.458,4.183,1.703,.476,.286)

def bridge():
    rng=random.Random(1103)
    origin=(5500.,0.,0.)
    g=Mesh('利往 · 三十三排三木桥脚及纵梁',origin)
    def z(y):
        t=max(0.,(abs(y)-16.)/112.)
        return 6.5-4.35*(1.-m.cos(t*m.pi))*.5
    for j in range(-16,17):
        y=j*8.
        h=z(y)
        for x in (-1.85,0,1.85):
            r=rng.uniform(.212,.254)
            a=rng.uniform(-.098,.10)
            b=rng.uniform(-.098,.10)
            wet=rng.uniform(.19,.36)
            if abs(j)<6:
                _pile(g,x,y,h,r,wet,a,b)
                if ((x<0 and j in (-3,-2,2,4)) or (x>0 and j in (-3,3))):
                    _lashing(g,x,y,wet+.52,r*1.101,5,.016,.021)
                    _lashing(g,x,y,h-2.357,r*1.052,3,.013,-.023,'woodbark')
            else:
                g.rod('woodwet',(x+a,y+b,-9.7),(x,y,wet),r*1.16,12,r*1.05)
                g.shaft('woodheart',x,y,wet,h-.884,r*1.05,12,r*.96)
            # A scribed and pegged joint at the head of the foundation pile.
            # The collar bridges the visible water stain and the dry upper shaft.
            if h>2.84:
                g.shaft('woodold',x,y,wet+.31,wet+.523,r*1.15,12,r*1.13)
                g.rod('woodcut',(x-r*1.25,y,wet+.411),(x+r*1.25,y,wet+.411),.037,7)
            g.shaft('wood',x,y,h-.89,h-.75,r*1.1,12)
            g.box('woodheart',(x,y,h-.966),(.531,.60,.25))
            # Short parallel corbels enlarge the bearing of the principal beams.
            g.box('wood',(x,y,h-.74),(.47,1.38,.208))
            if abs(j)<16:
                for k in (-1,1):
                    g.beam('woodold',(x,y,h-1.39),(x,y+k*.73,h-.712),.158,.173)
        g.box('woodheart',(0,y,h-.887),(5.17,.55,.395))
        if h>2.42:
            g.box('woodheart',(0,y+.165,h-1.782),(4.72,.176,.192))
            g.box('woodold',(0,y-.165,h-1.782),(4.72,.176,.192))
            for k in (-1,1):
                g.beam('woodheart',(k*1.83,y,h-2.10),(k*.72,y,h-1.06),.172)
                g.rod('woodcut',(k*1.84,y-.34,h-1.79),(k*1.84,y+.34,h-1.79),.052,6)
        if abs(j)<=5:
            for k in (-1,1):
                g.rod('woodcut',(k*2.351,y,h-.884),(k*2.664,y,h-.884),.056,9,.051)
                g.box('woodbark',(k*2.439,y,h-.865),(.051,.572,.42))
                for s in (-1,1):
                    g.rod('metal',(k*2.431,y+s*.217,h-.892),(k*2.491,y+s*.217,h-.892),.022,7)
            for x in (-1.851,0,1.851):
                g.rod('woodold',(x,y-.336,h-.892),(x,y+.342,h-.892),.052,9)
                g.rod('woodheart',(x,y-.368,h-.897),(x,y-.331,h-.897),.042,9)
        if j==16: continue
        for x in (-1.85,-.915,0,.915,1.85):
            g.beam('woodheart' if x else 'wood',(x,y,h-.382),(x,y+8,z(y+8)-.382),.364,.53)
        for x in (-2.32,2.32):
            g.beam('wood',(x,y,h-.19),(x,y+8,z(y+8)-.19),.16,.234)
            # These tie blocks close the gap between the edge member and
            # main stringer under each rail post.
            for k in range(6):
                u=k/6
                g.box('woodold',(x*.912,y+8*u,h*(1-u)+z(y+8)*u-.343),(.586,.164,.114))
                g.rod('woodcut',(x*.97,y+8*u,h*(1-u)+z(y+8)*u-.198),
                      (x*1.047,y+8*u,h*(1-u)+z(y+8)*u-.198),.034,6)
    g.send()

    for j0 in (-16,-4,4):
        g=Mesh('利往 · 横板木铺面与连栏',origin)
        for j in range(j0,{-16:-4,-4:4,4:16}[j0]):
            y=j*8.
            h0,h1=z(y),z(y+8)
            def height(t):
                return h0+(h1-h0)*t
            for i in range(31):
                t=(i+.5)/31.
                h=height(t)
                k=rng.choices(('woodcut','woodwear','wood','woodold'),(43,23,19,15))[0]
                g.box(k,(rng.uniform(-.026,.026),y+t*8,h-.061+rng.uniform(-.002,.002)),
                      (4.80+rng.uniform(-.04,.04),8./31.-.006,.126))
                if abs(j)<=4 and i%2==0:
                    for sign in (-1,1):
                        g.shaft('metal',sign*1.85,y+t*8,h-.01,h+.005,.021,6)
                if abs(j)<=4 and rng.random()<.39:
                    left=rng.uniform(-1.85,1.2)
                    g.box('woodold' if i%4 else 'woodwear',(left,y+t*8,h+.006),(.43,.026,.0025))
            for x in (-2.267,2.267):
                if -1<=j<=0: continue
                rail(g,(x,y,h0),(x,y+8,h1),pitch=1.333,height=1.02)
        g.send()

    g=Mesh('利往 · 桥心系舟平台及两翼踏道',origin)
    for side in (-1,1):
        # The platform at the base of the stairs projects into the river.
        for x in (2.83,6.50,8.77):
            for y in (-4.,0.,4.):
                g.shaft('woodwet',side*x,y,-9.7,.6,.18,10)
                g.shaft('woodheart',side*x,y,.58,6.1,.165,10)
                g.box('wood',(side*x,y,.66),(.365,.354,.279))
            for level in (.55,5.985):
                g.box('woodheart',(side*x,0,level),(.30,8.7,.30))
        for y in (-4,0,4):
            g.box('woodold',(5.16*side,y,.76),(8.18,.286,.164))
        for i in range(38):
            g.box(rng.choice(('woodold','wood','woodcut')),(5.26*side,(i-18.5)*.232,.925),(8.14,.226,.162))
        for y in (-4.32,4.32):
            rail(g,(side*1.45,y,1.),(side*9.24,y,1.),slim=True)
        for j in (-1,1):
            rail(g,(side*9.23,j*1.13,1.),(side*9.23,j*4.31,1.),slim=True)
            g.shaft('woodwet',side*9.25,j*1.11,-9.7,1.5,.136,10)
            g.shaft('wood',side*9.25,j*1.11,1.47,1.58,.18,10)
        # A through opening along each side of the bridge deck contains the stair.
        for x,w in ((2.71,.78),(6.92,4.57)):
            for i in range(37):
                g.box(rng.choice(('woodcut','wood','woodwear')),(side*x,(i-18)*.235,6.435),(w,.229,.13))
            g.box('woodheart',(side*x,0,6.18),(.19,8.75,.445))
        for y in (-4.15,4.15):
            g.box('woodheart',(5.54*side,y,6.19),(7.33,.268,.38))
            rail(g,(side*2.27,y,6.5),(side*9.14,y,6.5),height=1.)
        for x in (3.073,4.679):
            g.beam('woodheart',(x*side,-3.69,5.98),(x*side,3.75,.92),.18,.27)
            rail(g,(x*side,-3.73,6.42),(x*side,3.53,1.02),pitch=1.77,slim=True)
        for i in range(29):
            g.box('wood',(3.88*side,-3.67+i*.249,6.433-(i+1)*(5.50/29)),(1.638,.273,.128))
        for y in (-3.98,3.98):
            g.box('woodold',(3.864*side,y,6.435),(1.635,.769,.13))
        rail(g,(side*9.094,-4.154,6.5),(side*9.094,4.154,6.5),height=1.)
    _bales(g)
    g.send()

    g=Mesh('利往 · 十字廊与重檐攒尖正亭',origin)
    for i in (-1,1):
        for j in (-1,1):
            for s in (2.15,5.31,8.42,11.64,14.75):
                x,y=2.14*i,j*s
                _post(g,x,y,6.5,9.415,.159)
            for s in (5.59,8.59):
                _post(g,i*s,j*2.25,6.5,9.415,.16)
        g.box('woodheart',(i*2.14,0,9.43),(.244,30.26,.285))
        g.box('wood',(0,i*2.25,9.44),(17.79,.245,.265))
        for s in (5.31,8.42,11.64,14.75):
            g.box('wood',(0,i*s,9.31),(5.47,.168,.245))
            tip=10.835 if s<14 else 10.035
            g.box('woodheart',(0,i*s,(tip+9.39)/2),(.179,.151,tip-9.39))
            for j in (-1,1):
                g.beam('woodold',(j*2.089,i*s,9.517),(0,i*s,tip),.145,.15)
                g.beam('wood',(j*2.149,i*s,8.757),(j*1.599,i*s,9.292),.124)
        for s in (5.59,8.59):
            g.box('wood',(i*s,0,9.32),(.21,5.537,.261))
            tip=10.674 if s<8 else 9.847
            g.box('woodheart',(i*s,0,(tip+9.41)/2),(.154,.18,tip-9.41))
            for j in (-1,1):
                g.beam('woodold',(i*s,j*2.219,9.533),(i*s,0,tip),.145,.15)
                g.beam('wood',(i*s,j*2.214,8.75),(i*s,j*1.589,9.328),.122)
        g.box('woodheart',(0,i*8.85,10.832),(.23,10.377,.223))
        g.box('woodheart',(i*5.632,0,10.791),(5.079,.189,.193))
        for j in (-1,1):
            for y in (5.31,8.42,11.64):
                curtain((5500+i*2.225,j*(y+1.555),9.275),3.02,1.11,m.pi/2,y*i+j)
        curtain((5500+i*8.67,0,9.285),4.42,1.18,m.pi/2,i)
        # The long arms have a broken ridge and a short, hipped end.
        roof(g,0,i*8.79,9.62,14.27,5.76,1.523,1,'hip',fine=True)
        roof(g,i*5.45,0,9.605,7.92,6.095,1.48,0,'hip',fine=True)
        for j in (-1,1):
            g.shaft('woodheart',2.22*i,2.22*j,9.25,12.32,.173,12)
        for j in range(23):
            x=-2.08+j*.189
            g.box('strawcut',(x,i*2.21,11.665),(.076,.096,1.087))
            g.box('strawcut',(i*2.21,x,11.665),(.096,.076,1.087))
        for h in (11.178,12.111):
            g.box('woodheart',(2.21*i,0,h),(.176,4.747,.158))
            g.box('woodheart',(0,2.21*i,h),(4.747,.176,.158))
        # Enclose the lower part of the lantern beneath the louvers. Wall
        # abutments stand behind the tile lips and follow the lower roof.
        for row in range(5):
            h=10.494+.144*row
            g.box('woodold',(2.19*i,0,h),(.093,4.371,.148))
            g.box('woodold',(0,2.19*i,h),(4.371,.093,.148))
        for j in (-1,1):
            g.beam('woodheart',(2.167*i,2.17*j,10.403),(1.367*i,2.17*j,11.085),.113)
            g.beam('woodheart',(2.17*i,2.167*j,10.403),(2.17*i,1.367*j,11.085),.113)
        # Two benches and low tables in the transverse arm, beyond the staircase.
        for j in (-1,1):
            g.box('woodcut',(i*6.72,j*1.25,6.988),(1.745,.36,.102))
            for x in (6.02,7.408):
                g.box('woodheart',(i*x,j*1.25,6.718),(.151,.282,.437))
        g.box('woodold',(i*6.72,0,7.277),(1.895,1.041,.105))
        for x in (6.02,7.408):
            for j in (-1,1):
                g.box('wood',(i*x,j*.414,6.89),(.116,.106,.75))
    _jar(g,-6.277,-.201,7.329,.343,'tileceladon')
    _jar(g,-6.575,-.123,7.329,.089,'tilejar',True)
    _jar(g,-6.983,.16,7.329,.082,'tileceladon',True)
    _basket(g,7.691,-1.377,6.505,.425,.276)
    roof(g,0,0,9.818,7.23,7.23,2.038,0,'peak',fine=True)
    roof(g,0,0,12.315,6.756,6.756,2.31,0,'peak',fine=True)
    for sign in (-1,1):
        for side in (-1,1):
            x,y=side*2.5,sign*128.
            g.box('stone',(x,y,2.17),(1.043,1.23,.46))
            g.shaft('woodheart',x,y,2.28,5.61,.192,12,.127)
            g.box('wood',(x,y,5.011),(.958,.128,.166))
            g.shaft('woodcut',x,y,5.35,5.565,.206,10,.136)
            g.shaft('metal',x,y,5.565,5.879,.135,10,.019)
        g.box('stoneaged',(0,sign*128.21,1.231),(5.89,1.617,1.817))
    g.send()

def _post(g,x,y,h,t,r):
    sides=36 if g.name.startswith('云居院') and y<=-19 else 22 if g.finework else 10
    g.shaft('stoneaged',x,y,h-.02,h+.124,r*1.38,sides,r*1.19)
    g.shaft('woodheart',x,y,h+.105,t,r,sides,r*.9)
    g.box('wood',(x,y,t-.215),(r*2.42,r*2.42,.188))
    for a,b,z in ((.861,.15,t-.104),(.178,1.081,t+.032)):
        g.box('woodcut',(x,y,z),(a,b,.158))

def build():
    import bpy
    global _MATS,_GROUP
    _MATS=_materials()
    _GROUP=bpy.data.collections.new('山居 • 北宋木构与津梁')
    bpy.context.scene.collection.children.link(_GROUP)
    bridge()
    villages()
    mill()
    temple()
    return _GROUP

def _lamp(g,loc,kind,watts,rgb,radius):
    import bpy
    name='窗下 · 绢罩油灯' if kind=='silk' else '灶间 · 灶膛'
    lamp=bpy.data.lights.new(name,'POINT')
    lamp.energy=watts
    lamp.color=rgb
    lamp.shadow_soft_size=radius
    ob=bpy.data.objects.new(name,lamp)
    _GROUP.objects.link(ob)
    ca,sa=m.cos(g.angle),m.sin(g.angle)
    x,y,z=loc
    ob.location=add(g.pos,(x*ca-y*sa,x*sa+y*ca,z))
    # datum.apply raises the object and building together. The final centre
    # is read directly from the evaluated object matrix on packet export.
    ob['js_kind']=kind
    ob['js_rgb']=list(rgb)
    ob['js_watts']=float(watts)
    ob['js_radius']=float(radius)
    return ob

def _cable(g,k,points,r=.012,n=6):
    """A single swept, capped strand. Uses parallel transport around bends."""
    pts=[]
    x=None
    for i,p in enumerate(points):
        tangent=unit(minus(points[min(len(points)-1,i+1)],points[max(i-1,0)]))
        if x is None:
            x,y=basis(p,points[1])
        else:
            y=unit(cross(tangent,x))
            x=cross(y,tangent)
        for j in range(n):
            a=j*m.tau/n
            pts.append(add(p,add(mult(x,m.cos(a)*r),mult(y,m.sin(a)*r))))
    g.poly(k,pts,_rings(n,len(points)))

def _lashing(g,x,y,z,r,turns=3,c=.014,lean=0.,k='cordhemp'):
    p=[]
    for j in range(turns*22+1):
        a=j*m.tau/22
        p.append((x+r*m.cos(a),y+r*m.sin(a),z+c*j/10.1+lean*m.cos(a)))
    _cable(g,k,p,c,5)

def _coil(g,x,y,z,size=1.,hung=False):
    turns=5
    p=[]
    for j in range(30*turns+1):
        t=j/30.
        a=t*m.tau
        if hung:
            offset=.038*m.sin(1.68*t+.77)
            p.append((x+size*(.151*m.cos(a)*(1-.44*m.sin(a))+offset),
                      y+size*(.017*m.cos(a)+.033*t-.067),
                      z+size*(-.333+.372*m.sin(a)+offset*(1-m.sin(a)))))
        else:
            r=.139+.032*t
            p.append((x+r*m.cos(a)*size,y+.792*r*m.sin(a)*size,z+.017*size))
    if hung:
        p.extend([(x+.169*size,y+.053*size,z-.597*size),(x+.194*size,y+.042*size,z-.836*size)])
    else:
        p.extend([(x+.284*size,y+.179*size,z+.017*size),(x+.162*size,y+.284*size,z+.017*size),
                  (x-.157*size,y+.333*size,z+.017*size)])
    _cable(g,'cordhemp',p,.015*size,7)

def _turn(g,k,x,y,z,profile,n=24,cap=True):
    pts=[(x+r*m.cos(j*m.tau/n),y+r*m.sin(j*m.tau/n),z+h) for h,r in profile for j in range(n)]
    g.poly(k,pts,_rings(n,len(profile),cap))

def _jar(g,x,y,z,h=.463,k='tilejar',bowl=False):
    # A glazed vessel with a thick foot and a turned-over lip. Open at the top.
    pf=((0,.46),(.06,.49),(.16,.45),(.33,.73),(.56,.92),(.92,1.10),(1,1.12),
         (1,1.05),(.8,.96),(.35,.61),(.23,.39)) if bowl else (
         (0,.317),(.065,.32),(.107,.304),(.32,.414),(.559,.435),(.69,.386),
         (.76,.313),(.82,.245),(.93,.241),(.949,.282),(.99,.28),(1,.209),(.81,.207),
         (.65,.344),(.55,.38),(.40,.382),(.11,.25))
    n=52 if g.name.startswith(('云居院','溪磨')) else 24
    # Give the throwing line and the foot a rounded silhouette under close light.
    profile=[]
    for (a,b),(c,d) in zip(pf,pf[1:]):
        profile.append((a*h,b*h))
        if n>24 and c-a>.13:
            profile.append(((a+c)*.5*h,((b+d)*.5+.012)*h))
    profile.append((pf[-1][0]*h,pf[-1][1]*h))
    _turn(g,k,x,y,z,profile,n)
    if not bowl:_turn(g,k,x,y,z+h*.74,[(0,h*.345),(.009,h*.348),(.014,.334*h)],n,False)

def _basket(g,x,y,z,h,r,filling=False):
    # Split-willow basket, bent frame, narrow over-under reeds at the rim.
    rng=g.rng
    _turn(g,'woodbark',x,y,z,[(0,.72*r),(.95*h,.984*r),(h,.95*r),(.096*h,.68*r)],24)
    for i in range(18):
        a=i*m.tau/18
        g.rod('strawreed',(x+.73*r*m.cos(a),y+.73*r*m.sin(a),z),
              (x+r*m.cos(a),y+r*m.sin(a),z+h),.013,5)
    for j in range(12):
        p=[]
        for i in range(37):
            a=i*m.tau/36
            d=r*(.74+.269*j/11)+.009*m.sin(9*a+j*3.1416)
            p.append((x+d*m.cos(a),y+d*m.sin(a),z+.013+(h-.022)*j/11))
        _cable(g,rng.choice(('strawreed','straw','cordhemp')),p,.018,5)
    if filling:
        g.shaft('strawcut',x,y,z+h-.036,z+h+.085,.973*r,17,.28*r)
        for j in range(77):
            t=rng.random()*m.tau
            d=m.sqrt(rng.random())*.97*r
            a,b=x+d*m.cos(t),y+d*m.sin(t)
            g.rod('straw' if j%4 else 'clothlinen',(a,b,z+h+.103-.108*d/r),
                  (a+.029,b+.012,z+h+.096-.108*d/r),.012,4,.005)
    else:
        _cable(g,'woodcut',[(x+.96*r*m.cos(j*m.pi/20),y+r*.234*m.cos(j*m.pi/20),
                        z+h+r*1.12*m.sin(j*m.pi/20)) for j in range(21)],.016)

def _oil(g,loc,watts=4.3):
    # A small suspended oil cup. Curved silk shade remains translucent.
    x,y,z=loc
    _turn(g,'metal',x,y,z,[(-.229,.046),(-.22,.078),(-.165,.124),(-.149,.125)])
    profile=[(j*.326/12-.163,.078+.069*m.sin(j*m.pi/12)**.72) for j in range(13)]
    _turn(g,'clothlantern',x,y,z,profile,20,False)
    for i in (-1,1):
        _turn(g,'woodheart',x,y,z+i*.163,[(-.014,.108),(.002,.126),(.012,.113)])
        g.rod('cordhemp',(x+i*.103,y,z+.165),(x,y,z+.29),.007,5)
    g.shaft('cordhemp',x,y,z+.287,2.912,.007,5)
    g.box('woodheart',(x,y+.133,2.937),(.084,1.184,.094))
    # Curved ribs and two narrow cane bands break up the lit cloth.
    for j in (2,10):
        u,r=profile[j]
        _turn(g,'cordhemp',x,y,z,[(u-.009,r+.009),(u+.009,r+.009)],24,False)
    _turn(g,'metal',x,y,z,[(.145,.111),(.164,.127),(.189,.093),(.211,.046)])
    for i in range(8):
        a=m.tau*i/8
        _cable(g,'woodlacquer',[(x+(r+.004)*m.cos(a),y+(r+.004)*m.sin(a),z+u)
                                for u,r in profile],.006,5)
    g.shaft('metal',x,y,z-.163,z-.093,.054,14,.041)
    g.shaft('cordhemp',x,y,z-.094,z-.051,.007,6)
    _lamp(g,(x,y,z-.017),'silk',watts,(1.,.394,.122),.076)

_KITCHENS={(5486,154),(5518,178),(5487,-145),(9537,109),(1618,452),(16286,598)}

def _kitchen(g,straw,lit):
    """Masonry stove, firebox, cooking vessel and flue, aligned to detail.smoke."""
    x,y=-1.472,.335
    foot=.287
    g.box('stoneaged',(x,y,foot+.081),(1.82,1.266,.163))
    g.box('stoneearth',(x,y+.254,.746),(1.753,.613,.658))
    # A real aperture towards the door, darkened by long use.
    for side in (-1,1):
        g.box('plasterlime',(x+side*.579,y-.331,.712),(.613,.543,.558))
        g.box('stonebrick',(x+side*.304,y-.544,.714),(.088,.132,.514))
    g.box('plasterburnt',(x,y-.268,.999),(1.76,.706,.137))
    g.box('stoneaged',(x,y,1.102),(1.884,1.257,.099))
    g.box('stoneearth',(x,y-.364,.469),(.547,.761,.062))
    for j in range(5):
        s=x+(j-2)*.086
        g.rod('woodbark',(s,y-.913+.079*(j%3),.534),(s+.025,y-.108,.533),.045,8,.034)
    # Iron pot, turned rim and a fitted wooden lid.
    _turn(g,'metal',x,y,1.117,[(0,.248),(.106,.351),(.171,.382),(.196,.406),(.217,.404),(.218,.373)])
    _turn(g,'woodbark',x,y,1.333,[(0,.376),(.033,.384),(.074,.249),(.087,.142)])
    g.box('woodold',(x,y,1.449),(.208,.052,.073))
    for k in (-1,1):
        g.box('metal',(x+k*.413,y,1.28),(.122,.141,.038))
    if not lit:return
    _lamp(g,(x,y-.474,.701),'hearth',3.6 if straw else 2.8,(1.,.245,.054),.091)
    g.box('plasterburnt',(-2.,y+.337,1.562),(.361,.421,.828))
    g.beam('plasterburnt',(-2.,y+.337,1.955),(-2.,0,3.028),.348,.323)
    g.box('plasterburnt',(-2.,0,3.659),(.338,.324,1.458))
    # Short vent protected by overlapping ridge tiles. Emitter at local x=-2.
    top=4.804 if straw else 4.741
    for side in (-1,1):
        g.box('stonebrick',(-2.+side*.179,0,top-.099),(.108,.413,.466))
    g.box('tileblack',(-2.,0,top+.149),(.624,.604,.061))
    for i in range(5):
        g.rod('tileash',(-2.+(i-2)*.121,-.307,top+.179),(-2.+(i-2)*.121,.322,top+.196),.069,8)
    _jar(g,-.784,.301,1.151,.252,'tilepot')
    g.rod('woodcut',(-1.039,.089,1.167),(-.759,.199,1.462),.011,6)
    _turn(g,'woodold',-1.055,.086,1.157,[(0,.051),(.057,.079),(.057,.059),(.016,.047)],14)
    if g.finework:
        _jar(g,-2.815,.078,.289,.669,'tilepot')
        _jar(g,-3.344,.57,.289,.486,'tilejar')
        _basket(g,-2.749,-.678,.289,.344,.254)

def _weatherboards(g,a,b,z,rise):
    """Timber gables inside the verge, in staggered tapered lengths."""
    for k in (-1,1):
        x=k*(a-.027)
        for row in range(8):
            u,v=(row+.032)/8.,(row+1)/8.
            lo,hi=z+rise*u-.054,z+rise*v-.054
            i,j=b*(1.-u)*.936,max(.023,b*(1.-v)*.936)
            shade=g.rng.choice(('woodheart','woodbark','woodold','woodheart'))
            pts=[(t,y,h) for t in (x-.017,x+.017) for y,h in ((-i,lo),(i,lo),(j,hi),(-j,hi))]
            g.poly(shade,pts,_F)
        for s in (-1,1):
            g.beam('woodold',(x+k*.012,s*(b-.113),z-.14),
                   (x+k*.012,0,z+rise-.208),.073,.093)
        for i in (-2,-1,1,2):
            y=b*.254*i
            g.shaft('woodheart',x+k*.025,y,z-.089,z+rise*(1.-abs(i)*.278)-.066,.032,7)
            g.rod('woodcut',(x,y,z-.098),(x+k*.078,y,z-.098),.021,7)

def _awning(g,b):
    """Woven reed roof over the domestic threshold, bound to a bamboo frame."""
    rng=g.rng
    for i in range(88):
        x=(i-43.5)*.046
        z=2.387+rng.uniform(-.009,.013)
        end=-b-1.73+rng.uniform(-.051,.013)
        g.rod(rng.choice(('strawreed','straw','strawcut','straw')),
              (x,end,z),(x+.021,-b-.049,2.982),.023,5)
        if rng.random()<.67:
            g.rod('strawreed',(x,end,z),(x+rng.uniform(-.022,.022),
                  end-rng.uniform(.022,.104),z-rng.uniform(.056,.136)),.011,4,.003)
    for j in range(4):
        y=-b-1.612+j*.431
        z=2.456+.151*j
        g.rod('cordhemp',(-2.006,y,z),(2.007,y,z),.011,6)
    for i in (-1,0,1):
        g.rod('woodbark',(i*1.864,-b-1.724,2.26),(i*1.864,-b-.024,2.909),.043,9)

def _house(g,w=8.72,d=3.83,straw=False,fine=False,millhouse=False,lamp=False):
    a,b=w*.5,d*.5
    h=2.7 if not millhouse else 2.88
    mid=1.43 if not millhouse else 2.16
    homes=g.name.startswith(('东溪','江村','南堍'))
    builder=random.Random(str(g.pos)+' proportion')
    if homes:
        h=builder.uniform(2.521,2.841)
        mid=builder.uniform(1.169,1.482)
    f=.287
    wall='plasterold' if straw else 'plaster'
    if not millhouse:
        g.box('stoneaged',(0,0,-.672),(w+.52,d+.526,1.736))
        for i in range(2):
            g.box('stone',(0,-b-.388-i*.288,.12-i*.11),(2.01,.38,.17))
    else:
        for xx in (-a+.36,-mid,mid,a-.36):
            g.box('woodheart',(xx,0,-.01),(.28,d+.37,.28))
        for i in range(36):
            g.box('woodold',((i-17.5)*(w+.4)/36,0,.198),((w+.4)/36-.009,d+.418,.178))
    g.box('woodold',(0,0,f-.046),(w+.19,d+.17,.089))
    g.box('plasterburnt',(0,b,f+h*.49),(w,.126,h*.98))
    g.box(wall,(0,b+.068,f+h*.49),(w,.021,h*.98))
    for x in (-a,-mid,mid,a):
        for y in (-b,b):
            g.shaft('woodheart',x,y,f,f+h,.117 if millhouse else .097,8)
            g.shaft('stone',x,y,f-.017,f+.096,.14,8)
        g.box('wood',(x,0,f+h-.12),(.173,d+.401,.212))
        g.box('woodheart',(x,0,f+h+.51),(.124,.14,1.024))
    for x in (-a,a):
        if millhouse:
            # A side entrance from each flight of stairs.
            lo,hi=.64,2.059
            g.box('plasterold',(x,(lo-b)/2,f+.488*h),(.127,b+lo,h*.976))
            g.box('plasterold',(x,(hi+b)/2,f+.488*h),(.127,b-hi,h*.976))
            g.box('plasterold',(x,(lo+hi)/2,f+h-.305),(.127,hi-lo,.57))
            for yp in (lo,hi,-.94):
                g.box('woodheart',(x,yp,1.721),(.216,.136,2.893))
            g.box('wood',(x,(lo+hi)/2,2.585),(.20,hi-lo,.154))
            g.box('wood',(x,-.84,1.115),(.168,2.95,.102))
            g.beam('wooddoor',(x,lo,1.396),(x*.764,lo+.33,1.396),.102,2.20)
            g.box('woodold',(x,.00,.438),(.179,d,.184))
        else:
            g.box(wall,(x,0,f+.488*h),(.127,d,h*.976))
        for k in (-1,1):
            g.beam('woodold',(x,k*b,f+h-.039),(x,0,f+h+1.045),.105,.089)
    for y in (-b,b):
        g.box('woodheart',(0,y,f+h-.068),(w+.375,.192,.216))
        g.box('wood',(0,y-.051,f+.085),(w+.152,.1,.145))
    # Infill, full-height vertical window bars, lintel and threshold.
    for i in (-1,1):
        x=i*(a+mid)*.5
        span=a-mid
        g.box(wall,(x,-b,f+.435),(span,.124,.87))
        g.box(wall,(x,-b,f+h-.241),(span,.124,.417))
        for z in (.86,h-.42):
            g.box('wood',(x,-b,f+z),(span,.17,.131))
        count=int(span/.185)
        for j in range(1,count):
            g.box('woodold',(i*(mid+span*j/count),-b,f+(h+.44)*.5),(.048,.068,h-1.23))
    if not millhouse:
        lit=g.pos[:2] in _KITCHENS
        for side,angle in (((-1,-1.39),(1,-1.082)) if lit else ((-1,-.44),(1,-1.21))):
            # Hinged wooden leaves stand at unequal angles in the opening.
            a0=(side*mid,-b-.015,f+1.109)
            a1=add(a0,(-side*m.cos(angle)*mid,m.sin(angle)*mid,0))
            g.beam('wooddoor',a0,a1,.077,2.212)
            for z in (-.839,.839):
                g.beam('woodheart',up(a0,z),up(a1,z),.135,.11)
            if fine:
                for j in range(6):
                    c=lerp(a0,a1,(j+.5)/6)
                    g.beam('woodold',up(c,-1.06),up(c,1.059),.076)
        g.box(wall,(0,-b,f+(h+2.19)*.5),(2*mid,.109,h-2.19))
        g.box('wood',(0,-b,f+2.225),(2*mid,.157,.149))
        if lit or g.finework:
            _kitchen(g,straw,lit)
        else:
            g.box('stoneaged',(-2.,.39,.721),(1.63,1.009,.87))
            g.shaft('metal',-2.,.392,1.12,1.323,.298,10,.344)
        g.box('woodcut',(a-1.59,-.287,1.104),(1.79,.874,.088))
        for i,j in _Q:
            g.box('woodold',(a-1.59+i*.715,-.287+j*.344,.67),(.09,.09,.787))
        if lamp:
            if g.angle<0:
                _oil(g,(-2.916,-1.486,1.687),2.15)
            else:
                _oil(g,(-2.781,-1.47,1.892 if straw else 1.774),3.52 if straw else 2.82)
    else:
        _oil(g,(-3.455,-1.974,1.809),4.4)
        g.box('woodheart',(0,-b,f+.81),(mid*2,.122,.119))
        g.box('woodold',(0,-b,f+.19),(mid*2,.114,.102))
    rise=1.42 if not straw else 1.49
    if homes:rise+=builder.uniform(-.174,.204)
    roof(g,0,0,f+h+.059,w+1.239,d+1.49,rise,straw=straw,fine=fine)
    if g.finework:
        _weatherboards(g,a+.62,b+.745,f+h+.059,rise)
    if fine:
        for i in range(5):
            g.box('stone',((i-2)*(w+.25)/5,-b-.272,.129),((w+.25)/5-.017,.086,.122))
        if not millhouse:
            for x in (-a,a):
                for i in (-1,1):
                    g.box('woodold',(x+.064*m.copysign(1,x),i*.447,f+h+.261),(.079,.077,.537))
            # Sloping mat lean-to above the door, triangulated knee braces.
            g.sheet('straw',((-2.02,-b-1.717,2.38),(2.02,-b-1.717,2.38),
                            (2.02,-b-.048,2.974),(-2.02,-b-.048,2.974)),.072)
            for i in (-1,1):
                g.shaft('woodheart',i*1.892,-b-1.62,-.29,2.415,.079)
                g.beam('woodold',(i*1.892,-b-1.63,1.863),(i*1.892,-b-.99,2.563),.081)
            g.box('wood',(0,-b-1.641,2.304),(4.14,.121,.117))
            if g.finework:_awning(g,b)

def _screen(g,a,b,h=1.24):
    dist=m.dist(a,b)
    n=max(1,round(dist/1.54))
    for i in range(n+1):
        p=lerp(a,b,i/n)
        g.shaft('woodheart',*p[:2],p[2]-.58,p[2]+h+.094,.065,6)
    for f in (.14,.74,.98):
        g.beam('woodold',up(a,h*f),up(b,h*f),.062)
    n=max(1,round(dist/.293))
    for i in range(n):
        p=lerp(a,b,(i+.5)/n)
        g.beam(g.rng.choice(('woodcut','woodold','woodsilver','wood')),up(p,-.1),
               add(p,(g.rng.uniform(-.036,.036),g.rng.uniform(-.019,.019),h+g.rng.uniform(-.022,.107))),.036,.033)

def _gateway(g,x,y,z=0,w=2.97):
    for sign in (-1,1):
        _post(g,x+sign*w*.5,y,z,z+2.523,.137)
    g.box('woodheart',(x,y,z+2.42),(w+.65,.238,.206))
    for sign in (-1,1):
        u=x+sign*w*.5
        g.box('woodheart',(u,y,z+2.579),(.188,1.775,.161))
        g.box('wood',(u,y,z+2.799),(.086,.138,.448))
        for s in (-1,1):
            g.beam('woodold',(u,y+s*.819,z+2.648),(u,y,z+3.102),.091)
    g.box('woodheart',(x,y,z+3.078),(w+.86,.144,.12))
    roof(g,x,y,z+2.75,w+.926,1.714,.474,fine=g.finework)
    if g.name.startswith('云居院'):
        # Exposed soffit and braced corner joints above the principal threshold.
        for side in (-1,1):
            X=x+side*w*.5
            _turn(g,'stoneaged',X,y,z,[(0,.261),(.022,.27),(.071,.257),(.107,.213),(.143,.188)],24)
            _turn(g,'woodold',X,y,z,[(.142,.166),(.19,.17),(.207,.141)],24)
            g.beam('woodold',(X,y,z+2.126),(X-.407*side,y,z+2.4),.101,.117)
            g.box('woodold',(X,y,z+2.511),(.379,.362,.071))
            g.rod('woodcut',(X,y-.132,z+2.425),(X,y+.135,z+2.425),.036,11)
            for j in range(4):
                a,b=j/4.,(j+1)/4.
                def soffit(k,t):
                    return x-k*side*(w*.5+.354),y+side*(.854-.846*t),z+2.625+.439*t
                g.sheet(g.rng.choice(('woodheart','woodbark','woodold')),
                        [soffit(-1,a),soffit(1,a),soffit(1,b-.003),soffit(-1,b-.003)],.028)
            for j in range(17):
                X=x+(j-8)*.291
                g.rod('wood',(X,y+side*.855,z+2.546),(X,y,z+3.012),.054,9,.047)
                g.rod('woodsilver',(X,y+side*.855,z+2.546),(X,y+side*.875,z+2.535),.05,9)

def _pavilion(g,x,y,z,span=4.07,straw=False,fine=False):
    t=span/2
    for i,j in _Q:
        _post(g,x+i*t,y+j*t,z,z+2.844,.138)
    for s in (-1,1):
        g.box('woodheart',(x+s*t,y,z+2.839),(.19,span+.41,.167))
        g.box('wood',(x,y+s*t,z+2.846),(span+.37,.168,.189))
        g.box('woodold',(x+s*(t-.27),y,z+.49),(.363,span-.2,.087))
        for sy in (-1,1):
            g.box('wood',(x+s*(t-.27),y+sy*t*.79,z+.23),(.176,.149,.489))
    roof(g,x,y,z+3.059,span+1.607,span+1.607,1.947,kind='peak',straw=straw,fine=fine)
    if g.name.startswith('云居院'):
        for i,j in _Q:
            dx,dy=x+i*t,y+j*t
            g.beam('woodold',(dx,dy,z+2.344),(dx-.611*i,dy,z+2.821),.114,.126)
            g.beam('woodold',(dx,dy,z+2.344),(dx,dy-.611*j,z+2.821),.114,.126)
            g.box('woodheart',(dx,dy,z+2.672),(.368,.347,.142))
        if x<0:
            # The sheltered side has a single partially lowered woven blind.
            _shade(g,x,y+t-.143,z+2.766,span-.329,1.258)
        else:
            g.box('woodheart',(x,y+t-.104,z+.505),(span-.265,.119,.115))
            g.box('woodold',(x,y+t-.104,z+.926),(span-.265,.141,.097))
            for i in range(9):
                g.box('woodold',(x+(i-4)*.368,y+t-.104,z+.701),(.071,.079,.423))

def _terrace(x,y,z,straw=False):
    g=Mesh('傍水 · 干阑观鱼轩',(x,y,z))
    for j in (-3,0,3,6,9):
        for i in ((-3,0,3) if j<6 else (-.93,.93)):
            g.shaft('woodwet',i,j,-10,.12,.137,8)
        g.box('woodheart',(0,j,-.053),(6.96 if j<6 else 2.47,.23,.29))
    for i in (-3,0,3):
        g.box('wood',(i,0,.094),(.216,6.94,.23))
    for i in range(31):
        g.box('woodcut' if i%3 else 'woodold',(0,.225*(i-15),.261),(6.861,.218,.125))
    for i in range(28):
        g.box('wood' if i%3 else 'woodold',(0,3.603+.211*i,.261),(2.33,.207,.125))
    rail(g,(-3.363,-3.36,.324),(3.363,-3.36,.324),slim=True)
    for s in (-1,1):
        rail(g,(3.365*s,-3.33,.324),(3.365*s,3.36,.324),slim=True)
        rail(g,(3.365*s,3.36,.324),(1.09*s,3.36,.324),slim=True)
        rail(g,(1.09*s,3.37,.324),(1.09*s,9.39,.324),slim=True)
        g.box('woodheart',(s*.93,6.3,.085),(.206,6.26,.255))
    _pavilion(g,0,0,.324,4.21,straw,True)
    for s in (-1,1):
        g.box('stoneaged',(.563*s,9.537,.052),(1.124,.428,.214))
        g.beam('woodheart',(s*3,0,-1.21),(s*1.87,0,-.026),.125)
        g.beam('woodheart',(s*3,-3,-1.148),(s*3,-1.844,-.013),.141)
    _coil(g,2.613,-2.68,.325)
    _jar(g,-2.62,1.47,.324,.578,'tilepot')
    g.send()

def _fuel(g,x,y,z=0):
    rng=random.Random(str(g.pos)+str((x,y)))
    for j in range(rng.choice((3,4,5))):
        for i in range(10-j-rng.choice((0,0,1))):
            a=x+i*.185+j*.09
            g.rod('woodheart' if i%3==0 else 'woodold',
                   (a,y+rng.uniform(-.537,-.405),z+.089+j*.166),
                   (a+rng.uniform(-.055,.055),y+.526,z+.086+j*.166),
                   rng.uniform(.083,.102),7)
    for i in (-.162,1.787):
        g.shaft('wood',x+i,y,z-.084,z+.81,.063,6)

def _banner(g,x,y,z,phase):
    g.shaft('woodheart',x,y,z-.34,z+4.52,.082,8,.052)
    g.box('woodcut',(x+.6,y,z+4.38),(1.582,.087,.072))
    curtain(add(g.pos,(x+.705,y,4.35+z)),1.129,2.22,0,phase,'clothrust',True)

def villages():
    for idx,(x,y) in enumerate(((1600,440),(5500,166),(16300,610))):
        origin=(x,y,2.15)
        locs=[(-14,-12,0,False),(18,12,0,False),(-22,7,.14,False),
              (11,-9,.12,True),(-27,-8,m.pi/2,True),(26,-4,m.pi/2,False),
              (1,13,0,False)]
        if idx==0:
            locs.pop(0)
            locs[3]=(-22,-7,m.pi/2,True)
            locs.append((14,1,0,False))
        elif idx==2:
            locs.pop(1)
            locs[1]=(-19,12,-.08,True)
            locs.append((16,8,-.1,False))
        for j,(dx,dy,ang,straw) in enumerate(locs):
            g=Mesh('江村 · 茅舍' if straw else '江村 · 瓦屋',add(origin,(dx,dy,0)),ang)
            _house(g,8.54+.38*(j%3),3.88,straw=straw,fine=j in (0,1,3),lamp=j==0)
            g.send()
        g=Mesh('江村 · 门庭与篱垣',origin)
        _screen(g,(-31,-18,0),(-15.5,-18,0),(.9,1.26,1.11)[idx])
        _screen(g,(-12.5,-18,0),(-6,-18,0),(.84,1.26,.98)[idx])
        _screen(g,(-31,-18,0),(-31,12,0),(1.09,1.35,.864)[idx])
        _screen(g,(7,-16,0),(19,-16,0),(1.13,.97,1.366)[idx])
        _screen(g,(22,-16,0),(31,-16,0),(.94,1.01,1.23)[idx])
        _screen(g,(31,-16,0),(31,15,0),(1.18,1.04,1.32)[idx])
        _gateway(g,-14,-18)
        _gateway(g,20.5,-16)
        _banner(g,7.1,-16.54,.02,idx)
        _fuel(g,-22.42,-12.27)
        if idx==0:
            # The upstream yard dries reeds on a sloping rack.
            for j in (-23,-21):
                g.shaft('woodbark',j,-15.23,-.213,1.827,.061)
                g.rod('woodold',(j,-14.17,-.1),(j,-15.23,1.755),.045,7)
            for h in (.664,1.648):
                g.rod('wood',(-23.28,-15.235,h),(-20.79,-15.235,h),.055,8)
            for j in range(31):
                x=-22.92+j*.058
                g.rod(g.rng.choice(('strawreed','woodcut','straw')),
                      (x,-15.763,.017),(x+g.rng.uniform(-.14,.117),-15.27,g.rng.uniform(1.729,2.136)),
                      .036,5,.02)
        if idx==2:
            # The flat lower reach has a little lean-to wood store under repair.
            for i,j in _Q:
                g.shaft('woodheart',25.453+1.891*i,-12.118+j*1.107,-.33,2.128+j*.178,.097)
            g.sheet('strawreed',[(23.21,-13.46,1.974),(27.68,-13.46,1.974),
                                 (27.68,-10.71,2.414),(23.21,-10.71,2.414)],.12)
            for k in range(21):
                x=23.286+.209*k
                g.rod('woodold' if not k%5 else 'straw',
                      (x,-13.452,1.964),(x,-10.72,2.408),.051,6)
            for j in (-1,1):
                g.box('wood',(25.453,-12.118+j*1.107,2.011+j*.178),(4.38,.116,.169))
            _fuel(g,23.791,-12.24)
            _fuel(g,25.842,-12.086)
        g.send()
        if idx!=1:
            _terrace(origin[0],origin[1]-31,2.15,idx==0)
    for j,(x,y,a) in enumerate(((5487,-145,0),(5516,-148,-.25),(5529,-141,.26))):
        g=Mesh("南堍 · 渡舍",(x,y,2.15),a)
        _house(g,straw=j==2,fine=j==0,lamp=j==0)
        g.send()

MILL_X=9550

def _paddle(g,j,t,k):
    """A metre-wide hand-planed board. Axial end cuts and the impact edge
    remain within the original 1.70 m sweep and 0.499 m half-width."""
    rng=random.Random(74012+j)
    R=rng.uniform
    y,z=1.257*m.cos(t),1.257*m.sin(t)
    dy,dz=1.699*m.cos(t+.031)-y,1.699*m.sin(t+.031)-z
    length=m.hypot(dy,dz)
    dy,dz=dy/length,dz/length
    def at(x,u,h):
        return x,y+u*dy-h*dz,z+u*dz+h*dy
    cut=R(.006,.013)
    split=R(-.303,.301)
    loss=R(.006,.022) if j%4 else R(.016,.033)
    p=[]
    sites=[-.499,-.49,-.42,-.309,-.158,0.,.137,.294,.426,.49,.499]
    for x in sites:
        bevel=.007 if abs(x)>.496 else 0.
        height=.0297-bevel*.63+R(-.0018,.0018)
        dent=loss*max(0.,1.-abs(x-split)/.163)
        stop=length-bevel-R(.0025,.008)-dent
        start=bevel+R(-.0025,.004)
        for u,h in ((start,-.021),(start+cut,-height),(.73*stop,-height-.001),
                    (stop-cut,-height),(stop,-height*.52),(stop,height*.58),
                    (stop-cut,height),(.73*stop,height),(start+cut,height),(start,.021)):
            p.append(at(x,u,h+R(-.0016,.0016)))
    g.poly(k,p,_rings(10,len(sites)))
    for side in (-1,1):
        x=side*.385
        for u in (.072,.255):
            g.rod('woodbark',at(x,u,-.041),at(x,u,.037),.018,8,.016)
            g.rod('woodsilver',at(x,u,.035),at(x,u,.039),.009,7)
    # Short split lines are seated in the upper broad face, not flat decals.
    for _ in range(rng.randrange(1,4)):
        u=R(.058,.367)
        s=rng.choice((-1,1))
        g.rod('woodheart',at(s*.482,u,.027),at(s*R(.167,.411),u+.004,.027),.0039,4,.001)

def _wheel():
    g=Mesh("溪磨 · 立轮与横轴",(MILL_X,99.,1.42))
    g.rod('woodold',(-1.39,0,0),(2.72,0,0),.167,16)
    for k in (-1,1):
        g.rod('woodwet',(k*.232,0,0),(k*.49,0,0),.301,14)
        g.rod('metal',(k*.355,0,0),(k*.409,0,0),.315,14)
        g.rod('metal',(k*.382,0,0),(k*.537,0,0),.178,12,.14)
        def p(t,r,x=.388): return (k*x,r*m.cos(t),r*m.sin(t))
        for j in range(32):
            t=j*m.tau/32
            t1=t+m.tau/32
            g.beam('woodwet',p(t,1.47),p(t1,1.47),.121,.128)
            g.beam('woodold',p(t,1.27),p(t1,1.27),.083,.081)
            if j%2==0:
                g.beam('wood',p(t,.08),p(t,1.48),.105,.118)
                g.rod('woodcut',p(t,1.421,.426),p(t,1.421,.482),.037,9)
                g.rod('metal',p(t,1.421,.48),p(t,1.421,.49),.023,7)
            if k==1:
                # Tip radius 1.70 m, canted paddles across the entire rim.
                paddle=g.rng.choices(('woodsilver','woodcut','wood','woodold','woodpeel'),(24,22,27,17,10))[0]
                _paddle(g,j,t,paddle)
                for s in (-1,1):
                    a=p(t+.025,1.512,.388*s)
                    b=p(t-.032,1.512,.388*s)
                    g.rod('woodheart',a,b,.019,7)
    def q(t,r): return (1.84,r*m.cos(t),r*m.sin(t))
    for i in range(24):
        t=m.tau*i/24
        g.beam('woodheart',q(t,.548),q(t+m.tau/24,.548),.122,.161)
        g.beam('woodcut',q(t,.554),q(t,.716),.179,.066)
        if not i%3:g.beam('wood',q(t,.09),q(t,.545),.108)
    _spin(g.send(),0,-.974)
    g=Mesh('溪磨 · 卧轮与上磨扇',(MILL_X+2.225,99.,2.088))
    g.shaft('woodheart',0,0,-1.28,2.319,.079,10)
    g.shaft('wood',0,0,-.041,.059,.354,16)
    for i in range(14):
        a=m.tau*i/14
        g.shaft('woodcut',.323*m.cos(a),.323*m.sin(a),-.144,.018,.042,7)
    g.shaft('stoneaged',0,0,2.137,2.427,.735,24,.708)
    g.shaft('stone',0,0,2.426,2.462,.548,24,.435)
    g.shaft('wood',.263,.15,2.453,2.621,.078,8)
    _spin(g.send(),2,-.974*24/14.)

def _sack(g,x,y,z,h,r,rng):
    """Hemp puckers below the binding, fading into heavier folds at the foot."""
    rings=((0,.762),(.027,.864),(.082,.966),(.164,1.),(.239,.982),(.375,.994),
           (.487,1.002),(.62,.96),(.712,.878),(.776,.72),(.842,.494),(.883,.26),
           (.907,.184),(.927,.216),(.966,.342),(.993,.378),(.993,.259),(.949,.113))
    pts=[]
    n=22
    seed=rng.uniform(0,m.tau)
    bend=rng.uniform(-.081,.095)
    for j,(t,w) in enumerate(rings):
        for i in range(n):
            a=m.tau*i/n
            puck=.048*m.sin(a*6+t)+.022*m.cos(a*9+.5*t+seed)
            drape=.072*m.cos(a*2-.63+seed)+.012*m.sin(21*t+3*a)+.033*m.cos(a*4+t+seed)
            d=r*w*(1+drape+puck*max(.22,2.5*t*t))
            lift=(.013*m.sin(a*4.+t*5+seed)+.019*m.cos(a*3+.27*t))*min(1.,t*6)
            pts.append((x+m.cos(a)*d+bend*t*t,y+m.sin(a)*d*.866+.042*t,z+h*(t+lift)))
    g.poly(rng.choice(('clothhemp','clothgrain','clothlinen')),pts,_rings(n,len(rings)))
    _lashing(g,x+bend*.82,y+.037,z+.894*h,r*.257,2,.008)
    _cable(g,'cordhemp',[(x+bend*.82,y+.037-r*.26,z+.914*h),(x+.074,y-r*.506,z+h*.83),
                         (x+r*.63,y-r*.641,z+h*.67),(x+r*.57,y-r*.848,z+h*.43)],.006,4)

def _sieve(g,x,y,z,r):
    # A shallow winnowing sieve, hung by its rim.
    g.rod('woodold',(x,y+.106,z+r-.017),(x,y-.119,z+r-.017),.026,7)
    g.rod('strawreed',(x,y+.021,z),(x,y-.001,z),r-.021,28)
    for j in range(3):
        pts=[(x+r*m.cos(i*m.tau/36),y-.014*j,z+r*m.sin(i*m.tau/36)) for i in range(37)]
        _cable(g,'woodcut' if j==1 else 'straw',pts,.013,5)
    for i in range(-15,16):
        d=r*i/16
        half=m.sqrt(r*r-d*d)
        g.rod('strawcut',(x+d,y-.006,z-half),(x+d,y-.006,z+half),.006,4)
        g.rod('straw',(x-half,y-.011,z+d),(x+half,y-.011,z+d),.009,4)
    for i in range(12):
        a=i*m.tau/12.
        g.rod('cordhemp',(x+r*m.cos(a),y-.052,z+r*m.sin(a)),
              (x+r*m.cos(a),y+.027,z+r*m.sin(a)),.011,4)

def _shade(g,x,y,z,w,drop):
    # Reed blind caught in mid-roll. One pull cord hangs lower.
    n=max(3,round(drop/.024))
    for j in range(n):
        u=drop*j/n
        r=g.rng.choice(('strawreed','straw','straw','woodsilver'))
        g.rod(r,(x-w*.5,y,z-u),(x+w*.5,y-.026,z-u-.061*j/n),.012,6)
    g.rod('woodbark',(x-w*.5,y,z-drop),(x+w*.5,y-.023,z-drop-.062),.065,12)
    for j in range(18):
        a=j*m.tau/18.
        g.rod('strawreed' if j%3 else 'straw',(x-w*.5,y+.066*m.cos(a),z-drop+.066*m.sin(a)),
              (x+w*.5,y-.023+.066*m.cos(a),z-drop-.062+.066*m.sin(a)),.012,5)
    for q in (-.44,-.22,.024,.266,.441):
        d=drop+.061*(q+.5)
        t=y-.023*(q+.5)
        u=x+w*q
        p=[(u,t-.014,z+.026),(u,t-.022,z-d+.141)]
        p.extend((u,t-.083*m.cos(a*m.pi/12),z-d-.083*m.sin(a*m.pi/12)) for a in range(13))
        p.append((u,t+.019,z-.016))
        _cable(g,'cordhemp',p,.007,4)
    g.rod('cordhemp',(u,t,z-d),(u-.034,t-.012,z-d-.441),.007,4)
    g.rod('woodcut',(u-.034,t-.012,z-d-.441),(u-.033,t-.012,z-d-.521),.013,7,.019)

def _drying(g,x,y,z,w,k='clothindigo'):
    # Cloth draped over a real rail. Shaped across both hems and the fold.
    pts=[]
    faces=[]
    profile=[(-.079-.008*m.sin(t*.65),-.638+t*.055) for t in range(12)]
    profile.extend((-.079*m.cos(i*m.pi/9),.078*m.sin(i*m.pi/9)) for i in range(10))
    profile.extend((.079+.005*m.sin(t*.37),.014-.046*t) for t in range(1,10))
    for j,(dep,u) in enumerate(profile):
        for i in range(31):
            t=i/30.
            q=abs(u)
            run=x+(t-.5)*w+.067*q
            dz=u-.058*t+.019*m.sin(2.1*t)*q
            offset=(.008+.042*q)*m.sin(t*7*m.pi+.51*u)+.013*m.cos(t*14.5+u)
            pts.append((run,y+dep+offset,z+dz))
            if j and i:
                idx=len(pts)-1
                faces.append((idx-32,idx-31,idx,idx-1))
    g.poly(k,pts,faces)
    for j in (1,3,len(profile)-2):
        _cable(g,'clothlinen' if j!=3 else 'clothhemp',[(a,b-.002 if j<4 else b+.002,c)
                                  for a,b,c in pts[j*31:j*31+31]],.004,4)

def _broom(g,x,y,z):
    g.rod('woodcut',(x,y,z+.286),(x+.482,y+.136,z+1.626),.021,9,.017)
    for i in range(68):
        R=g.rng.uniform
        a=R(-.169,.137)
        p=(x+a,y+R(-.057,.019),z+R(-.007,.035))
        q=(x+.023+a*.217,y+.014+R(-.026,.015),z+.347+R(-.042,.081))
        g.rod(g.rng.choice(('straw','strawreed','strawcut')),p,q,R(.006,.016),4,.006)
    _lashing(g,x+.014,y+.009,z+.251,.059,3,.008)

def _miller(g):
    rng=random.Random(9164)
    for x,y in ((-1.63,-1.19),(-1.082,-1.63),(-1.628,-1.858),(-.658,1.173),(.183,1.456)):
        _sack(g,x,y,.29,rng.uniform(.744,.978),rng.uniform(.289,.356),rng)
    # A ladder and hanging sieves against the back wall.
    for x in (-3.88,-3.434):
        g.beam('woodcut',(x,1.38,.266),(x,2.162,2.714),.068)
    for j in range(7):
        g.box('wood',(-3.65,1.466+j*.103,.551+j*.32),(.542,.076,.078))
    _sieve(g,-1.441,2.202,1.983,.397)
    _sieve(g,-.567,2.216,2.211,.301)
    _sieve(g,3.374,2.184,2.002,.515)
    for x in (-4.669,-2.098,0.,2.084,4.669):
        g.box('woodold',(x,2.262,1.693),(.127,.129,2.816))
    for h in (.629,2.743):
        g.box('woodold',(0,2.209,h),(10.114,.141,.129))
    # Pegged boarding on the windward side, short repairs on the other bay.
    for x,n in ((-3.678,3),(3.689,8)):
        for j in range(n):
            w=rng.uniform(2.611,2.952)
            g.box(rng.choice(('wood','woodold','woodheart','woodsilver')),
                  (x+rng.uniform(-.05,.05),-2.445,.43+j*.083),(w,.073,rng.uniform(.074,.084)))
            for i in (-1,1):
                a=x+i*(w*.5-.101)
                g.rod('woodbark',(a,-2.493,.43+j*.083),(a,-2.461,.43+j*.083),.013,6)
    _shade(g,-3.633,-2.469,2.778,2.803,.176)
    _shade(g,3.675,-2.469,2.772,2.805,.884)
    _basket(g,.653,-1.685,.293,.472,.363,True)
    g.beam('woodold',(.858,-1.934,.284),(1.217,-1.757,1.656),.047)
    # Earthenware and a scoop on a low plank by the open grain basket.
    g.box('woodsilver',(-.336,-1.948,.719),(.772,.489,.045))
    for i in (-1,1):
        g.box('woodheart',(-.336+i*.311,-1.948,.493),(.054,.407,.412))
    _jar(g,-.532,-1.883,.742,.376)
    _jar(g,-.169,-2.017,.742,.111,'tileceladon',True)
    g.rod('woodcut',(-.118,-2.035,.808),(.123,-1.844,.972),.013,7,.022)
    _jar(g,-4.688,-1.707,.289,.684,'tilepot')
    _jar(g,-4.123,-1.613,.289,.425)
    _basket(g,-3.403,-1.592,.289,.396,.304)
    _jar(g,4.346,-1.077,.289,.792)
    _sack(g,4.387,-1.771,.291,.862,.315,rng)
    _broom(g,4.396,-2.651,.361)
    _drying(g,-3.442,-2.711,1.157,.721)
    # A suspended pan and beam balance above the eastern return, hanging
    # clear of the stair and of the rail. The basket sits under the hook.
    x,y=3.991,-2.807
    g.beam('woodheart',(x,-2.298,2.956),(x,-2.978,2.956),.069,.086)
    g.shaft('cordhemp',x,y,2.108,2.94,.008,5)
    g.rod('woodold',(x-.568,y,2.158),(x+.336,y,2.097),.023,7,.037)
    for i in range(3):
        a=m.tau*i/3
        g.rod('cordhemp',(x+.273,y,2.107),(x+.273+.213*m.cos(a),y+.213*m.sin(a),1.496),.006,5)
    _turn(g,'metal',x+.273,y,1.419,[(0,.06),(.023,.142),(.084,.228),
          (.101,.223),(.048,.157),(.019,.068)])
    g.shaft('cordhemp',x-.348,y,1.867,2.147,.007,5)
    _turn(g,'metal',x-.348,y,1.727,[(0,.067),(.064,.065),(.127,.022),(.15,.012)],12)
    for s in (-1,1):
        g.beam('woodold',(4.725*s,-2.464,2.402),(4.725*s,-3.017,3.072),.091)
        g.box('wood',(4.709*s,-2.49,2.875),(.7,.196,.139))
    # Coiled rope on a timber peg.
    _coil(g,-2.186,-2.801,1.482,1.092,True)
    g.rod('woodcut',(-2.186,-2.336,1.482),(-2.186,-2.961,1.482),.036,9)
    for j in range(4):
        g.box(rng.choice(('woodold','wood','woodsilver')),(0,-2.651-j*.102,.304),(10.722,.097,.097))
    for j in range(7):
        g.box('woodheart',((j-3)*1.657,-2.631,.162),(.133,1.282,.177))

def _quoin(g,x,y,z,w,h,k,side=0):
    """Chipped blocks against a recessed mortar bed, y decreasing to water."""
    R=g.rng.uniform
    pts=[]
    cut=[R(.008,.061) for i in range(4)]
    profile=[]
    for j in range(4):
        a,b=_Q[j]
        du,dv=_Q[(j+1)%4]
        p=(a*w*.5,b*h*.5)
        q=(du*w*.5,dv*h*.5)
        for t in (cut[j]/m.dist(p,q),.42,1.-cut[(j+1)%4]/m.dist(p,q)):
            profile.append((p[0]*(1-t)+t*q[0]+R(-.007,.007),
                            p[1]*(1-t)+t*q[1]+R(-.006,.006)))
    tilt=R(-.056,.056)
    rake=R(-.032,.032)
    for i,(depth,dw,dh) in enumerate(((.201,.99,.967),(.034,1.,1.),(.007,.921,.867),(-.002,.47,.462))):
        for j,(u,v) in enumerate(profile):
            if i==2:
                du,dv=R(-.05,.08),R(-.086,.1)
            else: du,dv=0.,0.
            pts.append((x+u*(dw+du),y+depth+R(-.005,.005)+tilt*u,z+v*(dh+dv)+rake*u))
    # x cross z is negative Y. All four rings face the river.
    if side:
        pts=[(-side*b,a,c) for a,b,c in pts]
    faces=_rings(12,4)
    g.poly(k,pts,[f[::-1] for f in faces] if side<0 else faces)

def _jointgrowth(g,x,y,z,scale):
    """Minute pockets of lichen, moss and a few stems rooted in wet joints."""
    R=g.rng.uniform
    for j in range(g.rng.randint(4,12)):
        u,v=R(-scale,scale),R(-.03,.005)
        d=.023*R(.31,1.35)
        yy=y+R(-.006,.018)
        q=g.rng.choice(('stonemoss','stonemoss','stonelichen','stonewet'))
        _turn(g,q,x+u,yy,z+v,[(-d,.016),(-.5*d,d),(.003,.93*d),(.019,d*.467)],6)
    if g.rng.random()<.48:
        for i in range(g.rng.randint(2,5)):
            length=R(.11,.372)
            p=(x+R(-.035,.032),y+.074,z+.012)
            az=R(-.617,.617)
            for j in range(8):
                leaf=R(.014,.035)
                q=add(p,(az*length*.125+R(-.014,.014),-.079 if j==0 else -.012 if j<4 else R(-.006,.009),
                         .008 if not j else -.124*length))
                g.rod('stonelichen',p,q,.003,3)
                p=q
                h=(-1)**j
                g.poly('stonemoss' if g.rng.random()<.3 else 'stonelichen',
                       [p,add(p,(leaf*h*.85,-.009,leaf*.195)),add(p,(1.52*h*leaf,-.014,-leaf)),
                        add(p,(leaf*h*.36,-.012,-.842*leaf)),add(p,(.89*h*leaf,-.020,-leaf*.415))],
                       [(l,(l+1)%4,4) for l in range(4)])

def _racewall(g,sign):
    """Masonry and timber around the north apron, outside the wheel sweep.
    All positions relative to (9550,99,0). The wetted width belongs to
    waterways.trough. No extra white water or hidden background is built."""
    rng=g.rng
    # Return walls retain the dry bank between sill and stair cheek.
    a,b=5.512,8.117
    for j in range(6):
        x=a
        while x<b:
            w=min(rng.uniform(.331,.661),b-x)
            if b-x-w<.207:w=b-x
            _quoin(g,(x+.5*w)*sign,3.92+rng.uniform(-.021,.025),.751+j*.17,w,.171,
                   rng.choice(('stoneaged','stonelime','stonebrick','stoneochre')))
            x+=w
    for i in range(4):
        x=(a+(i+.5)*(b-a)/4)*sign
        g.box('stoneaged',(x,4.082,1.713),(.663,.42,.128))
    # Braces between the trestle feet restrain lateral movement.
    g.beam('woodbark',(sign*5.289,3.419,1.73),(sign*6.433,3.419,2.658),.142,.132)
    g.beam('woodbark',(sign*6.378,3.416,1.182),(sign*7.952,3.416,1.666),.146,.158)
    g.box('woodwet',(sign*6.414,3.518,1.348),(.419,.459,.227))
    _lashing(g,sign*6.417,3.522,1.578,.166,4,.015)
    # The cheeks are wettest just downstream of the gate. Split coping
    # stones and the retaining curb sit beyond the 0.499 m paddle half span.
    for j in range(7):
        u=j/7.
        v=(j+1)/7.
        def edge(q):return (sign*.986,2.042+3.588*q,.793+2.371*q)
        g.beam(rng.choice(('stonelime','stoneaged','stonewet')),edge(u),edge(v),.54,.127)
    g.beam('woodwet',(sign*.866,2.108,1.128),(sign*.866,5.736,3.341),.092,.076)
    for j in range(3):
        y=2.61+j*1.456
        g.shaft('woodbark',sign*.869,y,.875+j*.917,1.611+j*.856,.068,9)
    for j in range(5):
        z=.155+.172*j
        g.box('stonewet' if j<3 else 'stonemoss',(sign*1.086,-.681,z),
              (.481+rng.uniform(-.042,.057),.25+rng.uniform(-.018,.026),.17))
    # Sidewall behind the gearing, built from the bank towards the chute.
    for j in range(7):
        for i in range(3):
            x=sign*(1.521+i*.486)
            _quoin(g,x,1.633+rng.uniform(-.028,.026),.432+j*.202,
                   .484,.205,rng.choice(('stonewet','stoneaged','stonelime')))
    g.box('woodwet',(1.981*sign,1.698,1.81),(1.612,.287,.183))
    g.beam('woodold',(sign*1.425,1.696,1.882),(sign*2.557,1.694,3.314),.123,.125)
    g.shaft('woodbark',sign*1.472,1.68,1.871,3.366,.088,9)
    # Pegs, diagonal knee and edge weathering at the outer front bent.
    g.beam('woodold',(sign*4.967,-.882,2.391),(sign*4.063,-.882,3.273),.141,.13)
    for x in (2.87,4.969):
        g.box('woodold',(sign*x,-.882,2.428),(.389,.368,.077))
        g.box('woodheart',(sign*x,-.882,3.128),(.388,.396,.14))
        g.rod('woodsilver',(sign*x,-1.083,3.117),(sign*x,-1.151,3.117),.036,8)
    for x in (2.928,4.451):
        g.rod('woodold',(sign*x,-1.007,2.219),(sign*x,-1.051,2.219),.036,8)
    # Weathered plank stop at the stairs, with broad tenon heads.
    for i in range(4):
        x=(5.393+.31*i)*sign
        g.rod('woodsilver',(x,2.552,3.416-.21*i),(x,2.642,3.416-.21*i),.023,6)

def mill():
    rng=random.Random(9163)
    base=(MILL_X,99.,0.)
    g=Mesh('溪磨 · 砖坝砌体及轴枕',base)
    for i in (-1,1):
        # Split piers flank a clear central wheel pit.
        edge=1.801 if i<0 else 2.782
        post_x=(edge+5.42)/2
        g.box('stoneaged',(post_x*i,1.57,.619),(5.42-edge,5.092,2.702))
        g.box('stonewet',(post_x*i,-.986,.337),(5.42-edge,.379,1.601))
        if i>0:
            # Recess for the right-angle gearing. The shaft rests on a
            # low pedestal. The cheeks clear the toothed rim at all angles.
            g.box('stonewet',(2.171,1.71,-.128),(1.381,4.927,1.427))
            g.box('woodheart',(2.191,.034,.697),(.569,.463,.269))
            g.box('woodold',(2.651,0,1.034),(.179,.289,.897))
            g.box('wood',(2.649,0,1.519),(.184,.427,.17))
        g.box('stoneearth',(post_x*i,-1.118,1.116),(5.42-edge,.258,1.712))
        courses=[-.012]+[.183*j+rng.uniform(-.033,.035) for j in range(1,11)]+[1.975]
        for j in range(11):
            u=edge-.063 if j>2 else 1.716
            first=True
            while u<5.51:
                w=rng.uniform(.38,.734)*(.48 if first and j%2 else 1.)
                if 5.51-u-w<.21:w=5.51-u
                lo,hi=courses[j:j+2]
                mid=(u+w*.5)*i
                step=.012*m.sin(2.7*mid)+.011*m.sin(5.7*mid+j*.732)
                k=rng.choice(('stonemoss','stonewet','stoneaged','stonewet')) if j<2 else rng.choice(
                    ('stonebrick','stoneaged','stoneaged','stoneaged','stonelime','stonelime','stone','stoneochre'))
                face=-1.32+rng.uniform(-.024,.035)
                _quoin(g,mid,face,(lo+hi)*.5+step,w-.006,hi-lo-.003,k)
                if (j<6 and rng.random()<.42) or (j>=6 and rng.random()<.105):
                    _jointgrowth(g,mid,face+.013,hi+step,w*.36)
                u+=w
                first=False
            for n in range(10):
                k=rng.choice(('stonewet','stonemoss','stoneaged')) if j<3 else rng.choice(('stoneaged','stonebrick','stonelime','stone'))
                y0=-.888+n*.537+.081*(j%2)
                _quoin(g,y0,-5.55+rng.uniform(-.021,.021),sum(courses[j:j+2])*.5,.523,courses[j+1]-courses[j],k,side=i)
        for j in range(5):
            y=-1.38+.89*j
            u=5.13+.184*m.sin(4*j)
            g.box('stonewet',(i*u,y,.047),(.96,1.126,.435))
        cuts=[edge]+[edge+j*(5.51-edge)/5+rng.uniform(-.107,.107) for j in range(1,5)]+[5.51]
        for a,b in zip(cuts,cuts[1:]):
            g.box(rng.choice(('stoneaged','stone','stonelime')),
                  (i*(a+b)*.5,-1.036+rng.uniform(-.038,.036),2.018+rng.uniform(-.006,.006)),
                  (b-a-.009,.891,rng.uniform(.136,.155)))
        for xx in (i*5.59,i*4.65):
            g.shaft('woodwet',xx,-1.663,-2,.724,.149,9,.125)
            g.shaft('woodold',xx,-1.663,.70,.81,.134,8)
            _lashing(g,xx,-1.663,rng.uniform(.230,.373),.153,rng.randint(3,6),.018,rng.uniform(-.023,.024))
            if rng.random()<.45:
                _cable(g,'cordhemp',[(xx-.094,-1.781,.39),(xx-.063,-1.837,.34),
                                     (xx+.046,-1.891,.073),(xx-.025,-1.867,-.13)],.011)
            g.shaft('woodbark',xx,-1.663,.771,.815,.095,12,.069)
        for y in (2.21,3.75):
            g.box('woodheart',(i*5.408,y,3.474),(1.065,.18,.258))
        g.box('woodcut',(i*5.474,2.787,3.645),(.531,1.737,.163))
        g.box('stonewet',(1.095*i,2.79,.213),(.431,6.889,1.418))
        g.box('stoneaged',(1.113*i,3.32,.958),(.453,5.543,.89))
        g.box('stoneaged',(1.114*i,0.,1.006),(.483,.682,.204))
        for y in (0.,2.98,5.92):
            g.box('woodheart',(1.137*i,y,1.377),(.393,.484,.562))
        for y in (-.882,1.6,3.84):
            g.box('woodheart',(post_x*i,y,2.178),(5.58-edge,.272,.362))
            for x in (2.87,4.969):
                g.shaft('wood',x*i,y,2.292,3.393,.155,10)
            g.box('woodheart',(3.613*i,y,3.332),(3.774,.339,.366))
            g.beam('woodold',(i*2.849,y,2.357),(i*4.236,y,3.341),.147)
        g.box('woodheart',(4.985*i,1.584,3.394),(.369,5.408,.318))
        # Inclined channel wall, avoiding the spinning paddles.
        g.beam('stoneaged',(i*.972,2.042,.408),(i*.972,5.63,2.779),.513,.702)
        g.box('stoneaged',(i*.994,6.,1.87),(.436,.85,1.859))
        g.shaft('woodheart',i*.978,5.86,2.089,4.356,.122,8)
        # Timber stairs run from the mill deck onto the two banks.
        _courtstep(g,i)
        for j in range(12):
            g.box(rng.choice(('wood','woodold','woodold','woodsilver')),(i*(5.327+.252*j),3.522,3.619-.169*j),(.269,1.709,.159))
        for y in (2.701,4.347):
            g.beam('woodheart',(5.205*i,y,3.542),(8.272*i,y,1.479),.192,.215)
            rail(g,(5.26*i,y,3.71),(8.12*i,y,1.65),slim=True)
        for x in (i*6.417,i*7.99):
            g.shaft('woodwet',x,3.522,-.711,3.096 if abs(x)<7 else 1.91,.153)
        g.box('woodheart',(i*3.182,-1.032,3.423),(4.771,.283,.282))
        _racewall(g,i)
    # Lower apron and spillway paving stop clear of the central wheel path.
    for i in (-1,1):
        for j in range(19 if i<0 else 9):
            u=rng.uniform(3.35,5.711)
            q=rng.uniform(.052,.263)
            h=rng.uniform(.077,.344)
            _turn(g,rng.choice(('stonewet','stonemoss','stoneaged')),u*i,rng.uniform(-1.914,-1.331),
                  h, [(-h-.218,q*1.231),(-.084,q),(0,q*.442)],rng.randint(5,8))
    # Peened and wedged bearings on the two cheeks of the wheel pit.
    for i in (-1,1):
        g.box('woodwet',(i*1.134,0,1.672),(.419,.512,.099))
        for s in (-1,1):
            g.shaft('woodcut',i*1.136,s*.186,1.219,1.751,.031,7)
        g.box('woodold',(i*1.138,-.232,1.275),(.373,.107,.112))
    g.box('wood',(0,5.86,4.223),(2.672,.31,.24))
    g.box('woodold',(0,5.86,2.915),(1.985,.182,1.288))
    g.box('woodheart',(0,5.86,3.783),(.123,.135,.954))
    g.box('woodheart',(0,1.81,3.391),(10.461,.218,.289))
    # Bond the downstream facing into the wheel pit. Recess the return
    # at the east bearing, clear of the axle journal and the rotating gear.
    for side,edge in ((-1,1.801),(1,2.782)):
        R=g.rng.uniform
        levels=[.016]+[.193*i+R(-.021,.021) for i in range(1,10)]+[1.966]
        for j,(z0,z1) in enumerate(zip(levels,levels[1:])):
            k=('stonewet','stonemoss','stoneaged') if j<3 else ('stoneaged','stonebrick','stonelime','stoneaged')
            gaps=((-1.262,-.259),(.26,1.664)) if (side>0 and z0<1.663 and z1>1.181) else ((-1.262,1.664),)
            for a,b in gaps:
                n=max(2,round((b-a)/R(.412,.534)))
                cuts=[a]+[a+(b-a)*(i+R(-.243,.243))/n for i in range(1,n)]+[b]
                for u,v in zip(cuts,cuts[1:]):
                    _quoin(g,(u+v)/2,edge-R(.048,.077),(z0+z1)/2,v-u-.005,z1-z0-.003,
                           g.rng.choice(k),side=-side)
        for i in range(5):
            _quoin(g,1.089*side,-.839+R(-.014,.005),.155+.172*i,.449,.164,
                   g.rng.choice(('stonewet','stoneaged','stonemoss')))
    g.send()
    _wheel()
    # Water enters the masonry chute at Y 105.06. The adjacent stream module owns all fluid geometry.
    g=Mesh("溪磨 · 磨屋与石臼",(MILL_X,100.354,3.503))
    _house(g,10.386,4.716,millhouse=True,fine=True)
    _miller(g)
    g.shaft('stoneaged',2.225,-1.354,.273,.733,.765,24,.738)
    for i in (-1,1):
        for j in (-1,1):
            g.box('wood',(2.225+i*.795,-1.354+j*.699,1.051),(.095,.11,1.531))
        g.box('woodheart',(2.225+i*.795,-1.354,1.821),(.119,1.633,.119))
    g.box('woodold',(2.225,-1.354,1.831),(1.816,.149,.136))
    g.shaft('woodcut',2.225,-1.354,1.174,1.856,.088,4,.619)
    g.box('woodheart',(0,-2.475,.293),(4.446,.616,.111))
    for i in (-1,1):
        rail(g,(i*2.107,-2.708,.349),(i*5.34,-2.708,.349),height=.754,slim=True)
    g.send()
    for j,(x,y,a,straw) in enumerate(((-13,109,0,True),(14,109,-.066,False),
                                       (-25,116,.08,False),(26,114,.24,True))):
        g=Mesh("东溪 · 粮栈" if not straw else "东溪 · 农户",(MILL_X+x,y,1.65),a)
        _house(g,8.56+(.51 if j==1 else 0),3.896,straw,fine=True,lamp=j<2)
        g.send()
    g=Mesh("东溪 · 柴门与布幌",(MILL_X,100.,1.65))
    _fuel(g,-17.055,4.417)
    _jar(g,-16.042,6.364,.014,.636,'tilepot')
    _jar(g,-15.399,6.421,.021,.79)
    _broom(g,-14.007,6.994,.025)
    _basket(g,-12.02,5.431,.017,.515,.284)
    _jar(g,17.455,6.132,.015,.817,'tilepot')
    _jar(g,16.907,5.717,.015,.412)
    _basket(g,11.408,5.563,.014,.473,.279)
    _coil(g,11.942,4.827,.01,.856)
    _fuel(g,17.874,5.664)
    for x,y in ((-10.704,6.241),(-10.22,6.041),(-9.79,6.288),(16.43,6.418),(16.994,6.234)):
        _sack(g,x,y,0.,rng.uniform(.674,.848),.262,rng)
    _banner(g,10.11,4.739,0,1.617)
    _gateway(g,-20.,7.476)
    _screen(g,(-28.08,7.476,0),(-21.524,7.476,0))
    _screen(g,(-28.08,7.476,0),(-28.08,12.726,0))
    _screen(g,(-18.483,7.476,0),(-17.574,7.476,0))
    _screen(g,(17.875,7.113,0),(31.494,7.113,0))
    _screen(g,(31.494,7.113,0),(31.494,15.11,0))
    g.send()

def _corbel(g,x,y,z,sgn):
    # Stepped corbel: a squared block bearing the splayed lower arms and
    # two transverse blocks carrying the eave purlin. Scale follows the posts.
    def tou(u,v,h,w):
        verts=[]
        for t,s in ((0,.664),(.062,.909),(.104,1.),(.17,1.)):
            verts.extend([(x+u+i*w*s*.5,y+v+j*w*s*.5,z+h+t) for i,j in _Q])
        g.poly('woodheart',verts,_rings(4,4))
    tou(0,0,-.473,.44)
    y0=y+.608*sgn
    g.beam('wood',(x,y,z-.362),(x,y+.754*sgn,z-.117),.19,.187)
    g.box('woodlacquer',(x,y0,z-.155),(.872,.152,.124))
    for k in (-1,1):
        g.beam('woodlacquer',(x+.237*k,y0,z-.147),(x+.536*k,y0,z-.066),.143,.122)
        tou(.423*k,.608*sgn,-.029,.192)
    g.box('woodheart',(x,y0,z+.149),(1.293,.176,.15))

def _eavesupports(g,a,b,top):
    """Close the ceiling behind the eaves and seat the rafters on real timber."""
    # The bearing height uses the same quadratic section as roof().
    over=1.7635
    t=(over-.608)/(b+over)
    soffit=top+.335+3.116*t*(.76+.24*t)-.116
    plate=soffit-.124
    g.box('woodold',(0,0,top+.057),(a*2+.326,b*2+.328,.132))
    for i in range(10):
        x=(i-4.5)*a/5.
        g.box('woodheart',(x,0,top-.084),(.105,2*b+.15,.161))
    for s in (-1,1):
        at=s*(b+.608)
        g.box('woodheart',(0,at,plate),(2*a+1.866,.195,.205))
        g.box('woodold',(0,at,plate+.099),(2*a+1.952,.153,.059))
        for i in range(6):
            x=a*(i*.4-1)
            g.box('wood',(x,at,(plate-.095+top+.186)*.5),(.249,.213,plate-.095-top-.186))
            g.box('woodlacquer',(x,at,plate-.148),(.637,.248,.117))
            # Paired raking arms tie the purlin seat to the fascia.
            for d in (-1,1):
                g.beam('woodheart',(x+d*.289,at,top+.174),
                       (x+d*.289,s*(b+over-.038),top+.207),.122,.143)
            g.rod('woodcut',(x,at,plate-.14),(x,at+s*.157,plate-.14),.038,8)
        for i in range(10):
            y=(i-4.5)*(b+.716)/5.
            g.beam('woodold',(s*(a-.061),y,top-.039),
                   (s*(a+1.751),y,top+.204),.099,.138)

def _hallsteps(g,a,b,rear):
    g.box('stoneaged',(0,0,-.028),(a*2+3.13,b*2+2.82,1.29))
    g.box('stone',(0,0,.674),(a*2+3.39,b*2+3.04,.202))
    for k in (-1,1):
        for j in range(18):
            span=(a*2+3.433)/18
            x=(j-8.5)*span
            g.box(g.rng.choice(('stoneaged','stonelime','stone')),(x,k*(b+1.047),.688),(span-.009,1.052,.211))
            for i in range(3):
                g.box(g.rng.choice(('stoneaged','stonelime','stonebrick')),(x,k*(b+1.32),.095+i*.201),
                      (span-.009,.324,.198))
    if rear:return
    for i in range(5):
        if i<4:
            g.box('stoneaged',(0,-b-1.70-.346*i,.168-.089*i),
                  (5.784,.392,.819-.14*i))
        for j in range(-2,3):
            g.box(g.rng.choice(('stone','stone','stonelime')),(1.14*j,-b-1.70-.346*i,.607-.157*i-.015*(not j)),
                  (1.139,.376,.176))
    for k in (-1,1):
        g.beam('stoneaged',(k*2.942,-b-3.214,.077),(k*2.942,-b-1.469,.852),.251,.221)
        _turn(g,'stoneaged',k*2.941,-b-1.436,.719,[(0,.171),(.18,.173),(.249,.137),(.28,.173),(.322,.168),(.438,.047)],12)

def _stairfloor(g,a,b,z,h):
    # The staircase has an actual opening through the upper platform.
    # The two outer solid decks are connected beyond the top and bottom steps.
    lo,hi=-5.968,-4.416
    for x1,x2,y1,y2 in ((-a-.995,lo,-b-.97,b+.97),(hi,a+.995,-b-.97,b+.97),
                          (lo,hi,-b-.97,-2.896),(lo,hi,2.778,b+.97)):
        for k,t,d in (('woodheart',.06,.225),('woodold',.213,.082)):
            g.box(k,((x1+x2)*.5,(y1+y2)*.5,z+h+t),(x2-x1,y2-y1,d))
    for x in (lo+.072,hi-.072):
        g.beam('woodheart',(x,-3.096,z+.016),(x,2.863,z+3.681),.113,.187)
        rail(g,(x,-3.096,z+.156),(x,2.863,z+3.859),1.466,.89,slim=True)
        rail(g,(x,-2.852,z+3.854),(x,2.78,z+3.854),1.471,.866,slim=True)
    rail(g,(lo+.072,-2.852,z+3.854),(hi-.072,-2.852,z+3.854),1.471,.866,slim=True)
    for j in range(21):
        g.box('woodold',((hi+lo)*.5,-2.903+j*.276,z+(j+1)*3.874/22-.054),(1.551,.307,.101))
    # Cross ties bear the balcony joists at every column. The narrow gap
    # towards the centre leaves the stair and both landings unobstructed.
    for side in (-1,1):
        g.box('woodheart',(0,side*(b+.847),z+h-.135),(2*a+1.899,.175,.192))
        for i in range(6):
            x=a*(i*.4-1)
            g.box('wood',(x,side*(b+.525),z+h-.156),(.173,1.138,.198))
            g.beam('woodold',(x,side*(b+.064),z+h-.746),
                   (x,side*(b+.811),z+h-.156),.129,.153)

def _hallfurniture(g,b):
    # Low stand and bronze bowl, off the through route. No fictive inscription.
    x,y=3.546,.537
    g.box('woodlacquer',(x,y,1.633),(2.327,.878,.138))
    for i,j in _Q:
        g.box('woodheart',(x+.923*i,y+.302*j,1.197),(.129,.109,.803))
        g.box('woodlacquer',(x+.923*i,y,1.412),(.151,.694,.118))
    _turn(g,'metal',x,y,1.696,[(0,.226),(.077,.245),(.163,.167),(.209,.279),
          (.35,.365),(.387,.354),(.456,.328),(.472,.353),(.517,.344),(.523,.307),(.27,.232)])
    for i in (-1,1):
        _cable(g,'metal',[(x+i*.346,y,1.996),(x+i*.485,y,2.06),
                           (x+i*.488,y,2.216),(x+i*.339,y,2.194)],.023,7)
        _jar(g,x+i*.703,y-.156,1.702,.127,'tileceladon',True)
    _jar(g,-7.733,-b-.835,.793,.978)
    _jar(g,-6.904,-b-.835,.793,.739,'tilepot')
    _broom(g,7.581,-b-.587,.797)

def _courtyard(g):
    # Paving interrupted by older worn stones and drainage at the two eaves.
    rng=g.rng
    for x in (-4.79,4.79):
        for j in range(13):
            g.box(rng.choice(('stoneaged','stonelime','stone')),(x+(.709*j-4.21),-10.772,-.039),
                  (.711,.431,.114))
            g.box('stoneaged',(x+(.709*j-4.21),-11.161,-.044),(.702,.071,.138))
    for k in (-1,1):
        for j in range(13):
            x=k*(2.125+.663*j)
            y=-14.244+.723*m.sin(.345*j)+.074*k
            g.box(rng.choice(('stoneaged','stonelime','stone')),
                  (x,y+rng.uniform(-.054,.054),-.029),(.65,1.104,.089))
    # A low water basin and a dipper beside the covered approach.
    x,y=-8.113,-12.079
    g.box('stoneaged',(x,y,.115),(1.642,1.371,.282))
    _turn(g,'stone',x,y,.257,[(0,.478),(.099,.462),(.182,.419),(.35,.575),(.463,.614),
          (.50,.589),(.51,.505),(.404,.475),(.265,.326),(.23,.139)],64)
    # The handle bears on the southwest lip. The underside of the bowl
    # meets the opposite lip. Both previously hung above the stone.
    g.rod('woodcut',(x-.587,y-.41,.773),(x+.289,y+.354,.82),.022,14,.025)
    _turn(g,'woodold',x+.337,y+.399,.761,
          [(0,.087),(.013,.092),(.136,.109),(.143,.106),(.143,.091),(.024,.079)],36)
    for h in (.784,.863):
        r=.096 if h<.8 else .105
        _turn(g,'woodbark',x+.337,y+.399,h,[(0,r),(.008,r+.002),(.011,r)],30,False)
    _jar(g,13.413,-11.221,.311,.433,'tilepot')
    _jar(g,13.857,-11.067,.311,.507)
    for x,y in [(-19.11,-17.317),(-19.033,-15.124),(18.44,-7.303)]:
        # Plain upright tablet set on two broad steps.
        h=rng.uniform(1.348,1.911)
        g.box('stoneaged',(x,y,.1),(1.402,.871,.217))
        g.box('stone',(x,y,.247),(1.151,.586,.127))
        g.box('stoneaged',(x,y,.31+h*.5),(.794,.21,h))
        g.box('stonelime',(x,y,.295+h),(.847,.258,.134))

def _hall(origin,name,rear=False):
    g=Mesh(name,origin)
    a,b=(8.722,4.837) if rear else (8.39,4.512)
    _hallsteps(g,a,b,rear)
    if not rear:_hallfurniture(g,b)
    for n in (0,1):
        a1,b1=a-n*.741,b-n*.594
        z=.786+n*3.874
        h=3.65 if not n else 3.21
        for i in range(6):
            x=a1*(i*.4-1)
            for k in (-1,1):
                _post(g,x,k*b1,z,z+h,.226 if not n else .203)
                if n:_corbel(g,x,k*b1,z+h,k)
                _turn(g,'stoneaged',x,k*b1,z,[(0,.312),(.076,.321),(.112,.277),(.186,.252)],16)
                g.box('woodlacquer',(x,k*b1,z+h-.203),(.306,1.323,.167))
                g.box('woodheart',(x,k*b1,z+h+.002),(1.251,.216,.145))
            g.box('wood',(x,0,z+h-.191),(.239,2*b1+.943,.234))
            if i==5: continue
            cx=x+.2*a1
            w=.40*a1
            for k in (-1,1):
                if i==2 and (not n or (rear and k<0) or (not rear and k>0)):
                    g.box('woodlacquer',(cx,k*b1,z+h-.392),(w,.218,.514))
                    g.box('woodheart',(cx,k*b1,z+h-.679),(w,.203,.135))
                    continue
                g.box('plaster',(cx,k*b1,z+.515),(w,.168,1.031))
                g.box('plasterold',(cx,k*b1,z+h-.435),(w,.157,.811))
                for t in (1.025,h-.81):
                    g.box('wood',(cx,k*b1,z+t),(w,.229,.126))
                if not rear and k<0 and ((n and i in (0,3)) or (not n and i==4)):
                    _shade(g,cx,-b1-.229,z+h-.745,w-.335,.666 if i==3 else .24 if not n else .339)
                for j in range(1,19):
                    g.box('woodlacquer',(x+j*w/19,k*b1,z+(h+.221)*.5),(.064,.077,h-1.84))
        for k in (-1,1):
            g.box('woodheart',(0,b1*k,z+h-.125),(2*a1+1.132,.24,.314))
            g.box('plasterold',(a1*k,0,z+h*.5),(.157,2*b1,h))
            g.box('wood',(a1*k,0,z+h-.132),(.248,2*b1+.716,.259))
            for j in (-1,0,1):
                _post(g,k*a1,j*b1*.5,z,z+h,.164)
            if n:
                spans=((-a-.78,-1.698),(1.698,a+.78)) if ((rear and k<0) or (not rear and k>0)) else ((-a-.78,a+.78),)
                for xa,xb in spans:
                    rail(g,(xa,k*(b+.76),z),(xb,k*(b+.76),z),mat='woodlacquer',slim=True)
                rail(g,(k*(a+.78),-b-.76,z),(k*(a+.78),b+.76,z),mat='woodlacquer',slim=True)
        if not n:
            _stairfloor(g,a,b,z,h)
            for k in (-1,1):
                p=(k*a1*.2,-b1,z+1.35)
                q=(k*(a1*.2-(.722 if k>0 else .294)),-b1+(1.347 if k>0 else 1.478),z+1.35)
                g.beam('wooddoor',p,q,.116,2.71)
                for u in (-1.137,-.033,1.144):
                    g.beam('wood',up(p,u),up(q,u),.185,.128)
                for j in range(9):
                    s=lerp(p,q,(j+.5)/9)
                    g.beam('woodheart',up(s,-1.312),up(s,1.305),.137,.153)
                for x in (-a1*.8,-a1*.4,0,a1*.4,a1*.8):
                    g.beam('woodheart',(x,b1*k,z+h-.611),(x,k*(b1+.897),z+h-.04),.138)
        else:
            _eavesupports(g,a1,b1,z+h)
            for k in (-1,1):
                g.box('woodheart',(0,k*(b1+.6),z+h+.178),(2*a1+1.325,.244,.146))
            roof(g,0,0,z+h+.335,2*a1+3.55,2*b1+3.527,3.116,
                 kind='hip',fine=True,crest=True)
    g.send()

def temple():
    origin=(10900.,550.,345.)
    _hall(add(origin,(0,-4.515,0)),'云居院 · 五开间前殿')
    _hall(add(origin,(0,12.93,0)),'云居院 · 后阁',True)
    g=Mesh('云居院 · 重廊与山门',origin)
    for i in (-1,1):
        for j in (1.1,4.03,6.83):
            g.shaft('woodheart',i*1.59,j,.414,7.72,.15)
        for z in (.796,4.672):
            g.box('woodheart',(0,4.16,z-.127),(3.75,7.13,.263))
            rail(g,(i*1.699,.67,z),(i*1.699,7.61,z),slim=True)
        g.box('wood',(i*1.59,4.116,7.79),(.237,7.641,.23))
    g.box('stone',(0,4.,.338),(4.059,8.785,.736))
    roof(g,0,4.123,7.937,7.5,4.654,1.209,axis=1)
    _gateway(g,0,-20.,0,w=4.15)
    _courtyard(g)
    for i in (-1,1):
        _screen(g,(i*2.15,-20,0),(i*22,-20,0),1.47)
        _screen(g,(i*22,-20,0),(i*22,22,0),1.47)
        g.box('stoneaged',(i*14.,-12.753,.036),(5.294,5.218,.55))
        _pavilion(g,i*14.,-12.753,.311,4.111,fine=True)
    _screen(g,(-22,22,0),(22,22,0),1.47)
    for j in range(8):
        g.box('stoneaged' if j%3 else 'stone',(0,-19.376+j*1.037,.002),(3.027,1.002,.056))
    g.send()
    for i in (-1,1):
        g=Mesh("云居院 · 僧舍",add(origin,(i*16.,5.,0)),-i*m.pi/2)
        _house(g,13.595,5.107)
        g.send()
    g=Mesh("云居院 · 三层方形石僧塔",add(origin,(-29.,-15.,0)))
    for j in range(3):
        w=3.356-j*.52
        g.box('stoneaged',(0,0,.116+.194*j),(w,w,.209))
    for j in range(3):
        z=.592+.805*j
        w=1.708-.258*j
        g.box('stone',(0,0,z+.302),(w,w,.641))
        for k in (-1,1):
            g.box('stoneaged',(k*w*.5,0,z+.3),(.079,w*.388,.366))
            g.box('stoneaged',(0,k*w*.5,z+.3),(w*.388,.079,.366))
        for i in range(3):
            s=w+.273+i*.186
            g.box('stoneaged',(0,0,z+.598+i*.083),(s,s,.098))
    for j in range(4):
        g.shaft('stone',0,0,2.996+.144*j,3.141+.144*j,.49-j*.098,8,.281-j*.059)
    g.shaft('metal',0,0,3.474,3.969,.093,8,.026)
    g.send()
