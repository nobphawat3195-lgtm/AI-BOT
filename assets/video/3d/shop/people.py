YL=(.83,.47,.01); NV=(.012,.022,.07); BLK=(.02,.02,.022); tx=lambda **k:{a:R0+'/w/'+b for a,b in k.items()}; EV=int(OPT.get('ev',1))   # ev: key every n-th frame (tests)
FR=sorted(set([int(q)+d for q in OPT['frames'].split(',') for d in (-1,0,1)])) if 'frames' in OPT else range(0,N+2)
host=Human('host',clothes=('male_casualsuit04','shoes03'),tex=tx(male_casualsuit04='polo.png'),cap=YL,height=.62,skin='middleage_asian_male')
A0,A1=V((2.0,.6,0)),V((.95,-4.0,0)); WL=(A1-A0).length; STR=1.36; HS=host.scale; HH=host.hip-.012
hw=math.atan2(A1.x-A0.x,A1.y-A0.y)
def sc3(p,k): return tuple(q*k for q in p)
for fr in FR:
    t=max(0,(fr-1)/FPS); u=min(1,max(0,t/3.7)); g=min(1,u*1.08-.08*u**6) if u<1 else 1; d=WL*g; p=A0+(A1-A0)*g; ph=2*pi*d/STR; go=1-ease((t-3.35)/.4)
    feet={};fa=[];to=[]
    for k,o in (('L',0),('R',pi)):
        c=(ph+o)%(2*pi)
        if c<pi:                                               # stance: heel strike, flat, heel off
            q=c/pi; fw=.34*(1-2*q); r=.32*(1-ease(q/.18))-.42*ease((q-.68)/.32); z=.075*ease((q-.68)/.32); tt=.42*ease((q-.68)/.32)
        else: q=(c-pi)/pi; fw=-.34+.68*ease(q); r=-.42*(1-ease(q/.45))+.32*ease((q-.55)/.45); z=.075*(1-q)+.075*sin(pi*q); tt=.42*(1-ease(q/.3))
        feet[k]=((-1 if k=='L' else 1)*(.075+.03*(1-go)),fw*go,z*go); fa.append(r*go); to.append(-tt*go)
    sw=sin(ph+pi/2)*go; hip=HH-(.030+.012*cos(2*ph+.4))*go; sd=.035*sin(ph)*go
    rest={k:(sg*.235*HS,(.03+.21*sw*sg)*HS,(.815+.05*abs(sw))*HS) for k,sg in (('L',-1),('R',1))}
    turn=ease((t-3.3)/.7); hd=angm(hw,math.radians(128),turn)
    wai=ease((t-3.75)/.5)*(1-ease((t-5.35)/.45)); bow=ease((t-4.15)/.45)*(1-ease((t-5.0)/.45))
    beck=ease((t-5.7)/.5)*(1-ease((t-10.6)/.6)); hd=angm(hd,math.radians(100),beck); wv=sin(2*pi*(t-5.7)*.95)
    br=.004*sin(2*pi*t/3.4)
    hand={k:mix(rest[k],(sg*.030,.235,1.27*HS+br),wai) for k,sg in (('L',-1),('R',1))}
    hand['L']=mix(hand['L'],(-.52*HS,.16,1.33*HS+.02*wv),beck); hand['R']=mix(hand['R'],(.24-.10*wv,.36-.05*wv,1.26*HS+.07*wv),beck)
    el={'L':mix((-.12,-1,-.1),(-.9,-.1,-.8),max(wai,beck*.6)),'R':mix((.12,-1,-.1),(.9,-.1,-.8),max(wai,beck*.8))}
    pl={'L':((.03,.30,1),(1,.05,0),wai),'R':((-.03,.30,1),(-1,.05,0),wai)}
    if beck>.001: pl={'L':((-1,.10,.10),(0,.55,.85),beck),'R':((-.35-.35*wv,.55,.85+.1*wv),(-.75,-.65,.1),beck)}
    host.pose(fr,p.x,p.y,hd,hip,feet,hand,lean=.045*go+.30*bow,side=sd,twist=-.13*sw*go-.10*beck,nod=.20*bow+.02,look=.18*go*0+.25*beck*0,elb=el,foota=fa,toe=to,curl=(.42*(1-max(wai,beck))+.06,)*2 if beck<.5 else (.10,.12+.16*(1-wv)),palm=pl)
OV=dict(clothes=('male_worksuit01','shoes03'),glove=BLK)
m1=Human('m1',tex=tx(male_worksuit01='over.png'),cap=NV,hair='short01',skin='young_asian_male',weight=.55,height=.55,**OV)
for fr in FR:
    t=max(0,(fr-1)/FPS); r=sin(2*pi*t/1.27); q=sin(2*pi*t/5.08)
    m1.pose(fr,-.90+.02*q,2.05,math.radians(205),m1.hip-.025,{'L':(-.15,-.08,0),'R':(.15,.14,0)},{'L':(-.15,.27,1.70),'R':(.16+.09*r,.33+.02*r,1.68+.035*r)},lean=-.10,twist=.08*r,nod=-.50,look=.10*q,elb={'L':(-.8,.3,-.6),'R':(.9,.2,-.5)},curl=(.9,1.35),palm={'L':((.1,.25,1),(.3,1,0),.7),'R':((-.5,.35,.75),(.2,1,-.2),.7)})
m2=Human('m2',tex=tx(male_worksuit01='over.png'),cap=YL,hair='short04',skin='middleage_asian_male',weight=.6,height=.5,tone=(.72,.53,.40),**OV)
for fr in FR:
    t=max(0,(fr-1)/FPS); c=(t%2.12)/2.12; run=ease(c/.12)*(1-ease((c-.62)/.12)); j=.005*run*sin(fr*2.4); a=2*pi*int(t//2.12)*2/5
    m2.pose(fr,5.52,.92,math.radians(90),m2.hip-.05,{'L':(-.17,.20,0),'R':(.17,-.16,0)},{'L':(-.12,.46+j,1.33+.02*cos(a)),'R':(.05+.03*sin(a),.36+j-.05*(1-run),1.27+.04*cos(a))},lean=.16,twist=-.06*(1-run),nod=.22,elb={'L':(-.6,-.2,-.8),'R':(.7,-.4,-.6)},curl=(1.0,1.4),palm={'R':((0,1,.05),(-1,0,0),1),'L':((.35,1,0),(.6,0,.6),.8)})
gun=empty('gun'); gun.rotation_mode='QUATERNION'
lathe([(0,-.09),(.030,-.09),(.036,-.05),(.036,.03),(.026,.075),(.014,.09),(.014,.15),(0,.15)],'yellow',gun,32,'z').location=(0,0,0); box((0,-.075,-.045),(.034,.12,.04),'dark',gun,.012); box((0,-.145,-.045),(.05,.05,.075),'dark',gun,.01)
for fr in FR:
    S.frame_set(fr); pb=m2.arm.pose.bones['middle_01_r']; h=pb.head; R=Matrix.Rotation(-math.radians(90),3,'Z'); gun.location=h+R@V((-.03,.02,.06)); X=R@V((1,0,0)); Z=R@V((0,1,0)); Y=V((0,0,1)); gun.rotation_quaternion=Matrix((X*-1,Y,Z)).transposed().to_quaternion(); key(gun,fr,'location','rotation_quaternion')
wr=empty('wr'); wr.rotation_mode='QUATERNION'; box((0,0,.02),(.018,.010,.26),'steel',wr,.004); lathe([(.012,-.012),(.024,-.012),(.024,.012),(.012,.012)],'steel',wr,20,'x').location=(0,0,.155)
for fr in FR:
    S.frame_set(fr); pb=m1.arm.pose.bones; a=pb['pinky_01_r'].head; b=pb['index_01_r'].head; wr.location=(a+b)/2; q=(b-a).to_track_quat('Z','Y'); wr.rotation_quaternion=q; key(wr,fr,'location','rotation_quaternion')
m3=Human('m3','female','young_asian_female',('female_casualsuit01','shoes03'),'ponytail01',tex=tx(female_casualsuit01='polof.png'),height=.6)
for fr in FR:
    t=max(0,(fr-1)/FPS); q=sin(2*pi*t/5.3); m3.pose(fr,-5.0,3.35,pi,None,None,{'L':(-.12,.36,1.10+.006*q),'R':(.14,.36,1.10-.006*q)},lean=.06,look=.22*q,nod=.08,curl=(.4,.4),palm={'L':((.2,1,0),(0,0,-1),1),'R':((-.2,1,0),(0,0,-1),1)})
box((-5.0,2.98,1.12),(.42,.15,.02),'dark',bevel=.004)

