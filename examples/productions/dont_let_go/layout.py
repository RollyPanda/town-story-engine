"""Offscreen blocking renderer for Kit's switchback. Uses the engine's textured R6 meshes,
joint pivots, face decals, font and foley. Python dependencies: moderngl, Pillow, numpy.
Positive X is uphill, Y is up, positive Z faces the camera.
"""
from pathlib import Path
from functools import lru_cache
import json, math, random, re, subprocess, sys, bisect
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFont

clip=Path(__file__).resolve().parent
repo=clip.parents[2]
assets=repo/'assets'
W,H,FPS=360,640,18
ends=[0,5,11,17,23,29,35,40,46,52,58,64,70,76,82,88,94,101]
lines=(repo/'scripts/dont_let_go_apple.md').read_text().split('## Recording copy')[1].split('## Animation plan')[0].strip().split('\n\n')
ctx=gl.create_standalone_context(backend='egl')
fbo=ctx.simple_framebuffer((W,H),components=3)
fbo.use()
ctx.enable(gl.DEPTH_TEST)
pr=ctx.program(vertex_shader="""#version 330
in vec3 pos; in vec3 norm; in vec2 uv; uniform mat4 model, vp;
out vec3 normal; out vec2 tex; out vec3 point;
void main(){vec4 w=model*vec4(pos,1); point=w.xyz;normal=mat3(transpose(inverse(model)))*norm;
tex=uv;gl_Position=vp*w;}""",fragment_shader="""#version 330
in vec3 normal,point;in vec2 tex;uniform sampler2D atlas;uniform vec3 tint,sky;
uniform int mode;out vec4 outColor;
void main(){vec4 t=texture(atlas,tex);vec3 c=tint;
if(mode==1)c=t.rgb*tint;
if(mode==2)c=mix(tint,t.rgb,t.a);
if(mode==3)c=mix(tint,vec3(.96,.94,.82),1.-smoothstep(.10,.14,abs(tex.y-.52)));
float l=.71+.32*max(dot(normalize(normal),normalize(vec3(-.5,1,.65))),0.);
outColor=vec4(mix(c*l,sky,.55*smoothstep(18.,75.,-point.z)),1);}""")
def rgb(c): return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
def trans(x=0,y=0,z=0):
    m=np.eye(4);m[:3,3]=(x,y,z);return m
def scale(x,y=None,z=None): return np.diag([x,x if y is None else y,x if z is None else z,1])
def rot(a,axis):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a));m=np.eye(4)
    i,j=((1,2),(2,0),(0,1))[axis];m[i,i]=m[j,j]=c;m[i,j]=-s;m[j,i]=s;return m
def gpu(p,n,u,f):
    v=np.concatenate([p,n,u],axis=1).astype('f4')
    return ctx.vertex_array(pr,[(ctx.buffer(v.tobytes()),'3f 3f 2f','pos','norm','uv')],ctx.buffer(np.asarray(f,'i4').tobytes()))
def sphere():
    p=[];uv=[];f=[]
    for i in range(13):
        lat=math.pi*(i/12-.5)
        for j in range(21):
            a=math.tau*j/20;p.append([math.cos(lat)*math.cos(a),math.sin(lat),math.cos(lat)*math.sin(a)]);uv.append([j/20,i/12])
            k=len(p)-1
            if i and j:f.extend([k-22,k-21,k,k-22,k,k-1])
    return gpu(p,p,uv,f)
ball=sphere()
def cube():
    p=[];n=[];f=[]
    for ax in range(3):
        for sign in (-1,1):
            k=len(p)
            for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                v=[0.,0.,0.];v[ax]=sign*.5;v[(ax+1)%3]=a*.5;v[(ax+2)%3]=b*.5;p.append(v)
                normal=[0,0,0];normal[ax]=sign;n.append(normal)
            f+= [k,k+1,k+2,k,k+2,k+3]
    return gpu(p,n,[(0,0)]*len(p),f)
block=cube()
@lru_cache(None)
def texture(path):
    im=Image.open(path).convert('RGBA'); t=ctx.texture(im.size,4,im.tobytes());t.build_mipmaps();t.repeat_x=t.repeat_y=False;return t
def draw(shape,m,color,mode=0,tex=None):
    pr['model'].write(m.T.astype('f4').tobytes());pr['tint'].value=rgb(color) if isinstance(color,str) else color
    pr['mode'].value=mode
    if tex: texture(tex).use()
    shape.render()
def box(x,y,z,w,h,d,c,tilt=0):
    draw(block,trans(x,y,z)@rot(tilt,2)@scale(w,h,d),c)
def orb(x,y,z,w,h,d,c):draw(ball,trans(x,y,z)@scale(w,h,d),c)
def camera(x,y,z,span,sky):
    eye=np.array([x+1.1,y+3.4,z+18]);at=np.array([x,y,z]);back=eye-at;back/=np.linalg.norm(back)
    right=np.cross([0,1,0],back);right/=np.linalg.norm(right);up=np.cross(back,right)
    view=np.eye(4);view[:3,:3]=[right,up,back];view[:3,3]=-view[:3,:3]@eye
    proj=np.diag([2/span,2*W/H/span,-.012,1]);pr['vp'].write((proj@view).T.astype('f4').tobytes());pr['sky'].value=rgb(sky);fbo.clear(*rgb(sky),depth=1)
def convert(p):return np.asarray(p)*[1,1,-1]
@lru_cache(None)
def rig(name):
    base=assets/'avatars_classic'/name;data=json.loads((base/'avatar.json').read_text())
    def mesh(g):return gpu(convert(g['verts']),convert(g['normals']),g['uvs'],g['faces'])
    return base,{k:(g,mesh(g)) for k,g in data['parts'].items()},[(a,mesh(a)) for a in data['accessories']]
def actor(name,x,y,z,size=1,yaw=0,act='idle',face='happy',phase=0):
    base,parts,acc=rig(name);s=math.sin(phase*9); walk=act in ('run','push','walk')
    if act=='sit':y-=.78*size
    root=trans(x,y+(abs(s)*.12 if walk else .025*math.sin(phase*3))*size,z)@rot(yaw,1)@scale(size)@trans(0,3,0)
    mats={}
    for k,(g,mesh) in parts.items():
        m=root
        if k!='Torso':
            piv=convert(g['pivot']);off=convert(g['center'])-piv
            arm='Arm' in k;leg='Leg' in k;side=1 if 'Right' in k else -1
            angle=0
            if arm:angle={'push':-77,'reach':-83,'hug':-67,'wave':-132 if side==1 else 0,'run':36*s*side-15,'walk':20*s*side,'sit':-24,'hold':-57 if side==1 else -3}.get(act,0)
            if leg:angle=-78 if act=='sit' else (32*s*side if walk else 0)
            m=root@trans(*piv)@rot(angle,0)@trans(*off)
        mats[k]=m
        if k=='Head':draw(mesh,m,g['color'],2,assets/'generated/faces_classic'/(face+'.png'))
        else:draw(mesh,m,(1,1,1),1,base/g['texture'])
    for a,mesh in acc:draw(mesh,mats[a['part']],a['tint'],1 if a['texture'] else 0,base/a['texture'] if a['texture'] else None)
def ease(t):t=min(1,max(0,t));return t*t*(3-2*t)
def step(t,a,b):return ease((t-a)/(b-a))
def apple(x,y,z,r=.32):
    orb(x,y,z,r,r*.95,r,'ed403a');box(x+.02,y+r,z,.07,.21,.08,'634423',-13)
    orb(x+.13,y+r+.05,z,.14,.045,.07,'72b34a')
def stone(x,y,z,r,roll=0,striped=True):
    draw(ball,trans(x,y+r,z)@rot(roll+26,2)@scale(r,r,r*.92),'647084' if striped else '856e67',3 if striped else 0)
def ground(x):return x*.22
def chair(x,z,broken=False):
    box(x,.73 if not broken else .13,z,1.9,.18,1.55,'ddad68')
    box(x,1.6 if not broken else .23,z-.65,1.9,1.7,.2,'fed695',65 if broken else 0)
    for dx in (-.72,.72):
        for dz in (-.53,.53):box(x+dx,.35,z+dz,.19,.75,.18,'835538',65 if broken else 0)
def tree(x,z,size):
    box(x,1.65*size,z,.8*size,3.5*size,.8*size,'885736')
    for dx,dy in [(-1,3.8),(1,4),(0,5)]:
        orb(x+dx*size,dy*size,z,1.8*size,1.65*size,1.65*size,'559348' if dx<0 else '71aa4f')
    for dx,dy in [(-1.4,3.5),(.7,4.4),(-.3,5.3)]:apple(x+dx*size,dy*size,z+1.35*size,.23*size)
def landscape(valley,night):
    for i in range(9):
        x=(i-4)*13
        draw(block,trans(x,-12+(i%3)*2.3,-30-i%2*4)@rot(43,2)@scale(18,18,7),'839bb1' if not night else '475878')
    for i in range(8):
        x=(i-4)*12
        orb(x,9+3*math.sin(i*7),-20,5.5,1.1,2,'edf1ee' if not night else '77829d')
    if not valley:
        box(0,-10.15,-.1,70,20,9,'a17a60',12.41)
        box(0,-.26,-.1,66,.24,8.8,'ceb08a',12.41)
        box(0,-.08,-2.8,66,.22,1.5,'8b715e',12.41)
        for i in range(-7,8):
            xx=i*2.5
            box(xx,ground(xx)-1.6-(i%3)*.55,4.45,1.25+(i%2)*.6,.17,.25,'aa8166',12)
            box(xx+.4,ground(xx)-.42,4.44,1.3,.25,.27,'ba9979',12)
        for i in range(-3,4):
            xx=i*5
            box(xx,-2+xx*.18,-13,1,3.5,1,'918577')
            orb(xx,xx*.18,-13,1.9,2,1.9,'879f88')
        for i in range(-4,6):
            x=i*4.5;orb(x,ground(x)+.12,-3.5,.8,.75,.6,'82786b')
        for i in range(20):
            x=(i-10)*2.6;orb(x,ground(x)+.09,2+math.sin(i)*.45,.17,.10,.23,'b09474')
    else:
        box(0,-5,-8,80,10,58,'89b85b' if not night else '678451')
        for x,z,size in [(-9,-6,1.3),(8,-7,1.3),(-2,-13,1.7),(3,-17,1.4),(-13,-15,1.5)]:tree(x,z,size)
        for x in range(-11,12,2):
            box(x,.75,-9,.32,1.55,.32,'98734e')
        box(0,1,-9,24,.22,.17,'dbbc82')
        for j in range(28):
            xx=math.sin(j*19.1)*13;zz=math.cos(j*13.7)*7
            box(xx,.13,zz,.045,.24,.05,'5a8e4f')
            orb(xx,.28,zz,.11,.075,.10,'f8d678' if j%2 else 'fff0dc')
def wall():
    for z in (-2,0,2):box(-3.8,1.2,z,.48,2.4,.44,'89512c')
    for y in (.55,1.35):box(-3.8,y,0,.34,.65,6,'bf8551')
def loungers(t):
    for k,(x,z,n) in enumerate([(-4,-3,'fogg'),(3,-4,'dad_rain'),(-6,-7,'theo'),(0,-7,'nora'),(6,-7,'gary')]):
        chair(x,z);actor(n,x,.6,z,.68,8-k*4,'sit',phase=t+k)
def table():
    box(0,1.45,-.5,8,.22,2.1,'b8834e')
    for x in (-3.3,3.3):box(x,.7,-.5,.36,1.4,1.65,'936943')
    box(0,.74,-2.05,8,.32,1,'d7ab71')
    for x in (-2.8,-.5,1.8):orb(x,1.62,-.55,.56,.09,.41,'faf1d6');apple(x,1.84,-.55,.21)
    for x in (-4,4):
        box(x,2.9,-2,.18,5.8,.18,'7c5637');orb(x,5.55,-2,.43,.51,.38,'ffdb7b')

def shot(i,t):
    valley=i in (9,10,11,12,13,17)
    def hill(n,x,size,act='idle',face='happy',yaw=46,z=.25,lift=0):
        actor(n,x,ground(x)+lift,z,size,yaw,act,face,t)
    def rock(x,r,angle=0,marked=True,z=0):stone(x,ground(x),z,r,angle,marked)
    # Horizontal field width controls camera size. Look from the same bank throughout.
    views={1:(-.4-.9*t,.85+.6*t,3.3+1.1*t),2:(-.75,2.2,6.6),3:(0,2.8,7),4:(1,4.6,10),5:(-.4,4.1,7),
           6:(.2,2.8,8),7:(-.1,2.5,6.3),8:(2-6*t,2,9),9:(-3.2,2,7),
           10:(0,2.7,9.5),11:(1,4,11),12:(0,2.3,9),13:(0,2.4,9),
           14:(.4,2.5,7),15:(1+t*2,3,10),16:(1,2.3,8),17:(0,2.5,10)}
    x,y,span=views[i];camera(x,y,0,span*(1-.045*t),'7082a1' if i==17 else 'a4dcf1' if valley else 'bbd4e7')
    landscape(valley,i==17)
    if i<=2:
        x=1.6-2.85*step(t,0,.52) if i==1 else -1.25-.55*step(t,.15,.7)
        hill('mom',-2.15,1,'reach', 'worried' if i==1 else 'happy',35,-.6)
        rock(-.5,2.3,0,False,-2.5)
        hill('remy',-2.35,.35,'reach','shock' if i==1 else 'grin',48,1)
        rock(x,.29,-480*t,z=1.25)
    if i in (3,4,5):
        r=.46+1.63*step(t,.1,.8) if i==3 else 2.09
        size=.38+.37*step(t,.03,.67) if i==3 else .75
        x=-1.15+.55*t;hill('remy',x,size,'push','grin',67,lift=.65*math.sin(math.pi*step(t,.72,1)) if i==3 else 0)
        rock(x+size*1.4+r*.65,r,-50*t)
        hill('mom',-2.7,1,'hold' if i==5 else 'push','sad' if i==5 else 'happy',50,-2.4)
        if i==4:
            for k,n in enumerate(['gary','red','ivy']):hill(n,4+k*3,.7,'push',z=-2.8)
            orb(3,9,-6,.52,.52,.52,'ffe391')
        if i==5:
            if t<.46:
                box(-.5,7,-2,3,.66,2,'d38860');box(-.5,7.47,-2,3.1,.33,2.05,'fff2d8');apple(-.5,7.9,-2,.32)
            else:
                box(-2.35,2.25,-1.25,.93,1.12,.1,'c39666');box(-2.35,2.25,-1.17,.77,.95,.08,'ffe5c1')
                actor('grandma',-2.35,1.86,-1.05,.16,0)
    if i in (6,7):
        hill('mom',1.05,1,'reach','worried',-58,-.18)
        rock(3.45,2.1,0,False,-1.3-step(t,0,.45)*.5)
        x=-.65-.42*step(t,.2,.56) if i==6 else -1.07+.5*step(t,.18,.6)
        hill('remy',x,.74,'reach','shock' if i==6 or t<.62 else 'worried',60,.65)
        rx=-.25 if i==6 else -.25-5*step(t,.38,1)
        rock(rx,1.03,110*t if i==7 else 0,z=1.35)
    if i==8:
        rx=2-8*t;rock(rx,1.5,240*t,z=-.9)
        hill('remy',2.8-6.7*t,.76,'run','worried',-65,1)
        hill('mom',4.1,1,'wave',z=-2.4)
    if i in (9,10,11,12,13):
        wall()
        sx=-7+2*step(t,0,.26) if i==9 else -5
        stone(sx,0,-.4,1.1,90*min(t,.26) if i==9 else 24)
        if i in (10,11,12,13):loungers(t)
        kx=(-4.8 if i==9 else -.65) if i!=13 else -.65+4*step(t,.40,1)
        gx=-2.95 if i==9 else .8
        actor('grandma',gx,(-2.05+2.05*step(t,.52,.83)) if i==9 else 0,-.7,.9,-24,
              'hug' if i==10 else 'wave' if i==11 else 'hold','grin',t)
        actor('remy',kx,0,.8,.74,-40 if i!=13 else 62,'run' if i==13 and t>.4 else 'hug' if i==10 else 'hold',
              'shock' if i in (9,12) and t>.4 else 'happy',t)
        if i==9:
            a=step(t,.33,.78);apple(-3.02-1.78*a,2.7+2.3*math.sin(math.pi*a)-.42*a,.7,.34)
        elif i==13:apple(kx+.54,2.08,1.2,.28)
        if i==11:
            for k in range(3):actor(['red','gary','ivy'][k],1+k*2,6+k*.39,-18,.4,48,'push',phase=t)
            box(5,6,-18,12,.55,2,'a78564',11)
        if i==12:
            a=step(t,.48,.79);chair(-2.35,1.7,broken=a>.6);stone(-5.4+3.35*a,0,1.7,.87,180*a,False)
    if i in (14,15,16):
        hill('mom',-.65,1,'hold' if i==14 else 'wave','happy',-27,-1.25)
        rock(.65,1.85,0,False,-3.55)
        kx=-2.25+1.65*step(t,.13,.78) if i==14 else -.7+1.45*step(t,.06,.58) if i==16 else -.7
        hill('remy',kx,.74,'run' if i==14 and t<.55 else 'push' if i==16 else 'hold','worried' if i==16 and t<.65 else 'happy',60,1.3)
        if i==14:apple(kx+.65,2.05,.98,.31)
        if i in (15,16):
            for k,n in enumerate(['jax','red','ivy','gary']):
                x=2.4+k*2.9
                hill(n,x,.75,'wave' if i==15 and t>k*.12 else 'push' if t<.7 else 'idle',z=-.75)
                rock(x+.85-(.55*step(t,0,.32) if i==16 and k==0 else 0),1.05,20*t,False,-1.45-(1.6*step(t,.35,.80) if i==16 else 0))
    if i==17:
        table();chair(3.1,1,True)
        actor('mom',.9-1.25*step(t,.42,.74),.65,-2,1,5,'sit','grin',t)
        actor('grandma',3.1-1.55*step(t,.35,.88),.65*step(t,.73,.97),-2,.9,-12,'sit' if t>.83 else 'walk','grin',t)
        actor('remy',-2.7,.65,-2,.75,14,'sit','grin',t)
        for j,n in enumerate(['jax','red','gary','ivy']):actor(n,-4.9+j*3,0,-5.4,.65,15,'hold','happy',t)

def timed_audio():
    import soundfile as sf
    from scipy.signal import resample_poly
    segments=json.loads((clip/'audio/segments.json').read_text())
    words=' '.join(lines).split();norm=lambda w:re.sub(r'[^a-z0-9]','',w.lower())
    assert [norm(w) for w in words]==[norm(s['text']) for s in segments]
    sr=24000; mix=np.zeros(101*sr,dtype='f4');starts=[];index=0
    for i,line in enumerate(lines):
        stop=index+len(line.split());a=segments[index]['start'];b=segments[stop]['start'] if stop<len(words) else segments[-1]['end']+.10
        duration=ends[i+1]-ends[i];tempo=max(.76,(b-a)/(duration-.25))
        raw=subprocess.check_output(['ffmpeg','-loglevel','error','-ss',str(a),'-i',str(clip/'audio/vo_raw.wav'),'-t',str(duration),
            '-af',f'atrim=duration={b-a},atempo={tempo}', '-ar',str(sr),'-ac','1','-f','f32le','-'])
        wave=np.frombuffer(raw,'<f4');pos=ends[i]*sr;mix[pos:pos+len(wave)]+=wave*.85
        starts.extend([ends[i]+(s['start']-a)/tempo for s in segments[index:stop]])
        index=stop
    for sec,name,level in [(1.8,'wood_knock',.16),(6.2,'hit_soft',.16),(30.9,'step_concrete',.2),(37.1,'cloth',.22),(40.8,'whoosh',.17),(47.2,'wood_knock',.48),(51.2,'bird',.12),(67.9,'wood_knock',.44),(68.2,'bodyfall',.23),(89.4,'hit_soft',.26),(98.8,'plate',.20)]:
        wave,rate=sf.read(assets/'sfx'/(name+'_0.wav'),dtype='float32');wave=wave.mean(axis=1) if wave.ndim>1 else wave
        wave=resample_poly(wave,sr,rate);pos=int(sec*sr);mix[pos:pos+len(wave)]+=wave*level
    sf.write(clip/'audio/layout.wav',mix/max(1,np.abs(mix).max()*1.03),sr)
    return words,starts

if __name__=='__main__':
    words,starts=timed_audio()
    font=ImageFont.truetype(str(assets/'fonts/Fredoka-var.ttf'),28)
    samples='--sheet' in sys.argv
    if samples:sheet=Image.new('RGB',(6*135,3*240))
    else:
        encoder=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(clip/'audio/layout.wav'),'-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(clip/'blocking.mp4')],stdin=subprocess.PIPE)
    for i in range(1,18):
        frames=(ends[i]-ends[i-1])*FPS
        for j in ([frames//2] if samples else range(frames)):
            shot(i,j/frames)
            im=Image.frombytes('RGB',(W,H),fbo.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            sec=ends[i-1]+j/FPS;idx=max(0,bisect.bisect_right(starts,sec)-1)
            if sec-starts[idx]<.75:
                ImageDraw.Draw(im).text((W/2,H*.73),words[idx].strip('.,?!').lower(),font=font,anchor='mm',fill='white',stroke_width=2,stroke_fill='#24232c')
            if samples:sheet.paste(im.resize((135,240)),((i-1)%6*135,(i-1)//6*240))
            else:encoder.stdin.write(im.tobytes())
        print('Shot',i,flush=True)
    if samples:sheet.save(clip/'layout-sheet.jpg')
    else:
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError('Encoding failed')
