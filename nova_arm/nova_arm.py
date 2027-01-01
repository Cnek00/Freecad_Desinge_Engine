"""NOVA: futuristik 6 eksenli kol + 3 parmakli tutucu (CadQuery konsept modeli).
pip install cadquery ; python nova_arm.py -> STEP + test raporu. Motorlar zarf hacmidir."""
import itertools, math, cadquery as cq

V = cq.Vector; Y = V(0,1,0)
def box(x0,x1,y0,y1,z0,z1): return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cylz(r,z0,z1,x=0,y=0): return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0),V(0,0,1))
def cyly(r,y0,y1,z,x=0): return cq.Solid.makeCylinder(r,y1-y0,V(x,y0,z),Y)
def cylx(r,x0,x1,y,z): return cq.Solid.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def ring(ro,ri,z0,z1): return cylz(ro,z0,z1).cut(cylz(ri,z0,z1))
def octa(a,b,z,c=0.3):
    k=c*min(a,b)
    p=[(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k),(-a+k,-b),(a-k,-b),(a,-b+k)]
    return cq.Wire.makePolygon([V(x,y,z) for x,y in p],close=True)
def loft(sec,c=0.3): return cq.Solid.makeLoft([octa(a,b,z,c) for z,a,b in sec],True)

BLACK,GRAPHITE,METAL,CYAN,WHITE = (0.06,0.07,0.09),(0.2,0.22,0.26),(0.62,0.66,0.72),(0.0,0.85,1.0),(0.86,0.88,0.92)
A2,A3,A5,TCP = 165,445,695,795
parts=[]
def add(n,g,s,col=GRAPHITE): parts.append((n,g,s,col))

def cap(name,g,y,z,r,s):           # eklem kapagi: metal disk + isik halkasi + gobek
    d=lambda a,b: (min(y+s*a,y+s*b),max(y+s*a,y+s*b))
    add(name+"_disk",g,cyly(r,*d(0,4),z).cut(cyly(r*0.74,*d(1,4),z)),METAL)
    add(name+"_isik",g,cyly(r*0.70,*d(1,3),z).cut(cyly(r*0.52,*d(1,3),z)),CYAN)
    add(name+"_gobek",g,cyly(r*0.42,*d(1,6),z),BLACK)

# ---- 0 taban
b=loft([(0,96,96),(14,96,96),(20,86,86)],0.6).cut(cylz(30,-1,71))
for x,y in itertools.product((-68,68),repeat=2): b=b.cut(cylz(3.4,-1,30,x,y))
b=b.cut(cylz(75,20,30))
add("taban_plakasi",0,b,BLACK)
p=cylz(75,20,64).cut(cylz(30,20,64))
for i in range(12):
    p=p.cut(box(68,80,-5,5,28,56).rotate(V(0,0,0),V(0,0,1),i*30))
add("taban_kulesi",0,p.clean(),GRAPHITE)
add("taban_isik",0,ring(75,66,64,68),CYAN)
add("taban_tac",0,ring(75,57,68,76),WHITE)
add("A1_motor",0,cylz(29.8,0,68),BLACK)
add("A1_rulman",0,ring(55,35,70,82),METAL)

# ---- 1 omuz
add("donus_diski",1,cylz(56,82,86).fuse(cylz(68,86,92)),BLACK)
add("omuz_isik",1,ring(66,40,92,95),CYAN)
t=cylz(64,95,102).fuse(cylz(40,92,95))
for s in (-1,1):
    y0,y1=sorted((30*s,44*s))
    ch=box(-34,34,y0,y1,100,A2).fuse(cyly(34,y0,y1,A2))
    t=t.fuse(ch)
t=t.cut(cyly(8.2,-45,45,A2))
for y0,y1 in ((-37,-30),(30,37)): t=t.cut(cyly(14,y0,y1,A2))
add("omuz_catali",1,t.clean(),WHITE)
for i,(y0,y1) in enumerate(((-37,-30),(30,37))):
    add(f"A2_rulman_{i}",1,cyly(14,y0,y1,A2).cut(cyly(8,y0,y1,A2)),METAL)
add("A2_motor",1,cyly(30,44,100,A2),BLACK); cap("A2_kapak",1,100,A2,31,1); cap("omuz_kapak",1,-44,A2,28,-1)

# ---- 2 ust kol: iki yarim, derin catal
low=loft([(135,22,28),(190,28,28),(305,25,28)]).cut(box(-19,19,-21,21,192,305)).cut(cyly(8,-29,29,A2))
up=loft([(305,25,28),(385,24,28),(A3,23,28)]).cut(box(-20,20,-21,21,305,370)).fuse(cyly(27,-28,28,A3))
up=up.cut(box(-45,45,-20,20,372,500)).cut(cyly(7,-29,29,A3))
for z,y in itertools.product((290,320),(-10,10)):
    h=cylx(2.2,-34,34,y,z); low,up=low.cut(h),up.cut(h)
add("ust_kol_alt",2,low.clean(),GRAPHITE); add("ust_kol_ust",2,up.clean(),GRAPHITE)
for s in (-1,1):                                   # on/arka zirh (uc segment)
    for i,(z0,z1) in enumerate(((228,276),(280,338),(342,368))):
        o=loft([(z0,34,23),((z0+z1)/2,39,26),(z1,33,21)],0.6).cut(loft([(z0-1,29.5,30),(z1+1,29.5,30)]))
        o=o.intersect(box(0,60,-26,26,z0,z1) if s>0 else box(-60,0,-26,26,z0,z1))
        for x0 in (-34,28):
            for y in (-10,10):
                for z in (290,320): o=o.cut(cylx(4,x0,x0+8,y,z))
        o=o.cut(up).cut(low)
        add(f"zirh_ustkol_{s}_{i}",2,o,WHITE)
        dis=lambda e: loft([(z0,34+e,23),((z0+z1)/2,39+e,26),(z1,33+e,21)],0.6)
        serit=dis(1.2).cut(dis(0)).intersect(box(*sorted((0,60*s)),-2.5,2.5,z0+8,z1-8))
        add(f"isik_ustkol_{s}_{i}",2,serit,CYAN)
for z,y in itertools.product((290,320),(-10,10)):
    for s in (-1,1): add(f"civata_{z}_{y}_{s}",2,cylx(3.5,*sorted((29.5*s,32*s)),y,z),METAL)
for s in (-1,1):                                   # yan paneller
    def plaka(pts,y0,y1): return cq.Workplane("XZ",origin=(0,y1,0)).polyline(pts).close().extrude(y1-y0).val()
    serit=plaka([(-3,222),(3,222),(9,290),(3,358),(-3,358),(3,290)],*sorted((28*s,29.6*s))).cut(up).cut(low)
    panel=plaka([(-16,212),(16,212),(21,290),(13,366),(-13,366),(-21,290)],*sorted((28*s,29.4*s))).cut(up).cut(low).cut(serit)
    add(f"yan_panel_{s}",2,panel,WHITE); add(f"yan_isik_{s}",2,serit,CYAN)
add("A2_mil",2,cyly(8,-44,44,A2),METAL)
add("A3_motor",2,cyly(26,28,76,A3),BLACK); cap("A3_kapak",2,76,A3,27,1); cap("dirsek_kapak",2,-28,A3,25,-1)

# ---- 3 dirsek
e=cyly(22,-17.5,17.5,A3).fuse(box(-20,20,-17.5,17.5,A3,483)).fuse(loft([(481,20,24),(492,22,33),(522,22,33),(535,22,29)],0.6))
e=e.cut(cyly(7,-29,29,A3)).cut(cylz(19,485,535))
add("dirsek_govdesi",3,e.clean(),WHITE)
add("A3_mil",3,cyly(7,-28,28,A3),METAL); add("A4_motor",3,cylz(19,485,535),BLACK)

# ---- 4 on kol: ic tup + burgulu bicaklar
add("A4_isik",4,ring(29,18,535.5,539),CYAN)
add("A4_gobek",4,cylz(30,539,548),METAL)
f=cylz(22,548,648).cut(cylz(17,548,640)).fuse(box(-19,19,-26,26,644,663))
for s in (-1,1):
    y0,y1=sorted((17.5*s,26*s))
    f=f.fuse(box(-17,17,y0,y1,655,A5)).fuse(cyly(17,y0,y1,A5))
f=f.cut(cyly(5,-27,27,A5))
add("on_kol_cekirdek",4,f.clean(),BLACK)
for i in range(4):
    bl=(cq.Workplane("XY",origin=(0,0,550)).center(0,0).polyline([(25,-9),(31,-5),(31,5),(25,9)]).close()
        .twistExtrude(90,75)).val().rotate(V(0,0,0),V(0,0,1),i*90)
    add(f"burgu_bicak_{i}",4,bl,WHITE if i%2==0 else GRAPHITE)
def trim(r):
    for n,_,o,_ in parts:
        if n.startswith("burgu"): r=r.cut(o)
    return r
add("on_kol_bilezik_alt",4,trim(ring(31,22,548,553).cut(f)),METAL)
add("on_kol_bilezik_ust",4,trim(ring(31,22,638,644).cut(f)),METAL)
add("A5_motor",4,cyly(17,26,60,A5),BLACK); cap("A5_kapak",4,60,A5,18,1); cap("bilek_kapak",4,-26,A5,16,-1)

# ---- 5 bilek
w=cyly(15,-17,17,A5).fuse(box(-14,14,-17,17,A5,718)).fuse(loft([(716,17,17),(724,24,24),(756,24,24),(766,21,21)],0.6))
w=w.cut(cyly(5,-27,27,A5)).cut(cylz(18,722,766))
add("bilek",5,w.clean(),WHITE)
add("A5_mil",5,cyly(5,-26,26,A5),METAL); add("A6_motor",5,cylz(18,722,766),BLACK)

# ---- 6 tutucu: 3 parmak, her biri 2 eklemli (ACIK derece)
add("A6_isik",6,ring(22,8,766.5,769),CYAN)
add("A6_flansi",6,cylz(23,769,TCP),METAL)
add("tutucu_govde",6,loft([(TCP,30,30),(812,34,34),(820,28,28)],0.7),GRAPHITE)
def fingers(acik=12):
    out=[]
    for i in range(3):
        def prism(pts,t):
            return cq.Workplane("XZ").polyline(pts).close().extrude(t/2,both=True).val()
        z0,L=828,42
        mount=box(20,34,-9,9,818,z0+4).cut(box(19,40,-5.2,5.2,821,840)).cut(cyly(2.5,-10,10,z0,28))
        prox=prism([(23,z0-5),(33,z0-5),(33,z0+L),(28,z0+L+7),(23,z0+L)],10).cut(cyly(2.5,-6,6,z0,28)).cut(box(20,36,-3.2,3.2,z0+L-8,z0+L+9)).cut(cyly(2,-6,6,z0+L,28))
        dist=prism([(24,z0+L-4),(32,z0+L-4),(30,z0+L+22),(20,z0+L+38),(18,z0+L+34),(24,z0+L+18)],6).cut(cyly(2,-4,4,z0+L,28))
        dist=dist.rotate(V(28,0,z0+L),V(28,1,z0+L),-acik*1.8)
        pin1,pin2=cyly(2.5,-9,9,z0,28),cyly(2,-5,5,z0+L,28)
        prox,dist,pin2=[s.rotate(V(28,0,z0),V(28,1,z0),acik) for s in (prox,dist,pin2)]
        for n,s,c in (("yuva",mount,BLACK),("p1",prox,WHITE),("p2",dist,GRAPHITE),("pim1",pin1,METAL),("pim2",pin2,CYAN)):
            out.append((f"parmak{i}_{n}",6,s.rotate(V(0,0,0),V(0,0,1),i*120),c))
    return out
parts+=fingers()
# govde, parmak yuvalarina yer acar
for i,(n,g,s,c) in enumerate(parts):
    if n=="tutucu_govde":
        for m,_,o,_ in parts:
            if m.startswith("parmak"): s=s.cut(o)
        parts[i]=(n,g,s,c)

def vol(a,b):
    p,q=a.BoundingBox(),b.BoundingBox()
    if p.xmax<q.xmin or q.xmax<p.xmin or p.ymax<q.ymin or q.ymax<p.ymin or p.zmax<q.zmin or q.zmax<p.zmin: return 0
    return sum(s.Volume() for s in a.intersect(b).Solids())

def test():
    print("parca",len(parts),"gecersiz",[n for n,_,s,_ in parts if not s.isValid()])
    print("cakisma",[(a[0],b[0],round(vol(a[2],b[2]))) for a,b in itertools.combinations(parts,2) if vol(a[2],b[2])>1])
    for name,g,z,lim in (("A2",2,A2,(-45,120)),("A3",3,A3,(-120,120)),("A5",5,A5,(-100,100))):
        bad={}
        for ang in range(lim[0],lim[1]+1,5):
            mv=[(n,s.rotate(V(0,0,z),V(0,1,z),ang)) for n,k,s,_ in parts if k>=g]
            hit=next(((n,m) for n,s in mv for m,k,t,_ in parts if k<g and vol(s,t)>1),None)
            if not hit and min(s.BoundingBox().zmin for _,s in mv)<0: hit="masa"
            if hit: bad[ang]=hit
        print(name,lim,"engel:",bad if len(bad)<4 else (len(bad),min(bad),max(bad),list(bad.items())[:2],list(bad.items())[-2:]))
    for a in (0,30):
        F=fingers(a); print("tutucu",a,[(x[0],y[0]) for x,y in itertools.combinations(F,2) if vol(x[2],y[2])>1][:4])

if __name__=="__main__":
    test()
    asm=cq.Assembly(name="NOVA")
    for n,_,s,c in parts: asm.add(cq.Workplane().add(s),name=n,color=cq.Color(*c))
    asm.export("nova_arm.step")
