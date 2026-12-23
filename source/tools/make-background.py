# Draws the site background as three layers, each in a light and a dark version:
#   bg-sky      sky, snow peaks and the far ridges
#   bg-village  a terraced hill with round thatched houses, two-storey ochre houses and a tree on a stone chautari
#   bg-front    the near slope with rhododendron bushes and millet
# The page moves the layers at different speeds, so each is drawn a little past what the one in front of it hides.
# Phones show only x 560-1040 of the drawing, so the main houses stand there.
import random,math,sys
W,H=1600,1000
def ridge(seed,base,amp,rough,n):
    r=random.Random(seed);ph=[(r.uniform(.5,1.1)*(k+1)*rough,r.uniform(0,6.3),1/(k+1)**1.25) for k in range(5)]
    raw=[sum(a*math.sin(f*x/n*6.3+p) for f,p,a in ph) for x in range(n+1)];lo,hi=min(raw),max(raw)
    return [(round(x*W/n,1),round(base-amp*(v-lo)/(hi-lo),1)) for x,v in zip(range(n+1),raw)]
# summits (x, y) and the saddles between them; both sides are roughened so no two slopes match
SUM=[(-60,520),(70,455),(150,500),(265,418),(350,476),(420,452),(520,508),(640,430),(700,455),(815,352),(872,398),(930,372),(1045,262),(1120,352),(1172,322),(1290,430),(1370,398),(1450,452),(1530,424),(1660,520)]
def rough(a,b,r,n=3,k=.13):
    pts=[a,b]
    for _ in range(n):
        q=[pts[0]]
        for u,v in zip(pts,pts[1:]):
            t=r.uniform(.38,.62);q+=[(u[0]+(v[0]-u[0])*t,u[1]+(v[1]-u[1])*t+r.uniform(-k,k)*abs(v[0]-u[0])),v]
        pts=q
    return pts
def peaks(seed):
    r=random.Random(seed);line=[SUM[0]];face=[]
    for a,b in zip(SUM,SUM[1:]):
        seg=rough(a,b,r);line+=seg[1:]
        if b[1]>a[1]:
            d=b[1]-a[1]+60;foot=(a[0]-d*.12,a[1]+d*1.25);mid=(a[0]+(b[0]-a[0])*.42,a[1]+d*.95)
            face.append(seg+rough(b,mid,r,2,.2)[1:]+rough(mid,foot,r,2,.3)[1:]+rough(foot,a,r,3,.16)[1:-1])
    f=lambda p:[(round(x,1),round(y,1)) for x,y in p]
    return f(line),[f(p) for p in face]
def smooth(p,dy=0):
    d=f"M{p[0][0]} {p[0][1]+dy:.1f}"
    for i in range(1,len(p)-1):
        mx,my=(p[i][0]+p[i+1][0])/2,(p[i][1]+p[i+1][1])/2+dy;d+=f"Q{p[i][0]} {p[i][1]+dy:.1f} {mx:.1f} {my:.1f}"
    return d+f"L{p[-1][0]} {p[-1][1]+dy:.1f}"
def line(p): return "M"+"L".join(f"{x} {y}" for x,y in p)
close=f"V{H}H0Z"
OPEN=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">'
def fills(hills,ids): return "".join(f'<linearGradient id="h{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hills[i][0]}"/><stop offset=".75" stop-color="{hills[i][1]}"/></linearGradient>' for i in ids)
def yat(p,x):
    x=min(max(x,0),W)
    for (x0,y0),(x1,y1) in zip(p,p[1:]):
        if x0<=x<=x1: return y0+(y1-y0)*(x-x0)/((x1-x0) or 1)
    return p[-1][1]
def terraces(p,t,i,n=7):
    q=lambda k:[(x,y+k*(17+i*3)+math.sin(x/170+k)*5) for x,y in p]
    return f'<path fill="none" stroke="{t["line"]}" stroke-opacity="{t["lo"]}" stroke-width="1.6" d="'+"".join(smooth(q(k)) for k in range(1,n))+'"/>'

def far(t):
    o=[OPEN,'<defs>','<linearGradient id="s" x1="0" y1="0" x2="0" y2="1">'+"".join(f'<stop offset="{a}" stop-color="{c}"/>' for a,c in t["sky"])+'</linearGradient>',
     f'<radialGradient id="g" cx=".66" cy=".46" r=".55"><stop offset="0" stop-color="{t["glow"]}" stop-opacity="{t["go"]}"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>',fills(t["hills"],(0,1)),
     '<linearGradient id="f" gradientUnits="userSpaceOnUse" x1="0" y1="330" x2="0" y2="620"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="1000"><path fill="url(#f)" d="M0 0H1600V1000H0z"/></mask>',
     f'</defs><path fill="url(#s)" d="M0 0H{W}V{H}H0z"/><path fill="url(#g)" d="M0 0H{W}V{H}H0z"/>']
    if t["stars"]:
        r=random.Random(12);o.append('<g fill="#f3e9cf">'+"".join(f'<circle cx="{r.uniform(0,W):.0f}" cy="{r.uniform(20,430)**1:.0f}" r="{r.choice((.8,1,1.2,1.7))}" opacity="{r.uniform(.2,.75):.2f}"/>' for _ in range(110))+'</g>')
    pk,face=peaks(7);o.append(f'<g mask="url(#m)"><path fill="{t["snow"]}" d="{line(pk)}{close}"/><path fill="{t["shade"]}" d="{"".join(line(p)+"Z" for p in face)}"/></g>')
    for i,a in enumerate(R[:2]): o.append(f'<path fill="url(#h{i})" d="{smooth(ridge(*a))}{close}"/>')
    return "".join(o)+"</svg>"
R=[(5,620,90,1.5,26),(8,710,105,1.1,20),(21,800,115,.8,16),(34,925,95,.6,14)]

# ---- things that stand on the hill; each is drawn with its foot at 0,0 ----
def lamp(t,x,y,w,h):
    s=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{t["win"]}"/>'
    return (f'<circle cx="{x+w/2}" cy="{y+h/2}" r="{w*2.3:.1f}" fill="{t["win"]}" opacity=".13"/>' if t["stars"] else "")+s
def roundhouse(t):   # a low round wall, ochre below and lime-washed above, under a tall thatch
    return (f'<path fill="{t["wall"]}" d="M-27 -30H27V0Q0 5 -27 0Z"/><path fill="{t["ochre"]}" d="M-27 -14Q0 -9 27 -14V0Q0 5 -27 0Z"/><path fill="{t["dim"]}" d="M9 -30H27V0Q19 2.6 9 2.6Z"/>'
     f'<path fill="{t["door"]}" d="M-6 -22H6V2.8H-6Z"/>'+lamp(t,13,-24,6,7)+
     f'<path fill="{t["thatch"]}" d="M0 -70Q-12 -44 -40 -27Q0 -19 40 -27Q12 -44 0 -70Z"/><path fill="{t["thatch2"]}" d="M0 -70Q12 -44 40 -27Q24 -23.5 9 -22.6Q9 -48 0 -70Z"/>'
     f'<path fill="none" stroke="{t["thatch2"]}" stroke-width="1.4" d="M-4 -58Q-9 -40 -20 -25M-1 -58Q-3 -40 -5 -23M-22 -39Q-6 -34 3 -34"/><path fill="{t["thatch2"]}" d="M-3 -68H3L1.5 -77H-1.5Z"/>')
def longhouse(t):   # two storeys, a carved balcony, a slate roof
    return (f'<path fill="{t["wall"]}" d="M-46 -58H46V0H-46Z"/><path fill="{t["ochre"]}" d="M-46 -25H46V0H-46Z"/><path fill="{t["dim"]}" d="M24 -58H46V0H24Z"/>'
     f'<path fill="{t["door"]}" d="M-7 -21H6V0H-7ZM-50 -31H50V-27H-50ZM-44 -40H44V-38H-44ZM-44 -40H-42V-28H-44ZM-22 -40H-20V-28H-22ZM0 -40H2V-28H0ZM21 -40H23V-28H21ZM42 -40H44V-28H42Z"/>'+lamp(t,-33,-52,9,10)+lamp(t,-6,-52,9,10)+lamp(t,27,-52,9,10)+
     f'<path fill="{t["slate"]}" d="M-60 -54L-40 -82H40L60 -54Z"/><path fill="{t["slate2"]}" d="M20 -82H40L60 -54H28ZM-60 -54H60V-51H-60Z"/><path stroke="{t["slate2"]}" stroke-width="1.2" d="M-47 -72H47M-53 -63H53"/>')
def tree(t,s=1,seed=1):   # rhododendron in flower
    r=random.Random(seed);b=[(-16,-34,17),(0,-46,20),(17,-35,17),(1,-27,19)]
    fl="".join(f'<circle cx="{x+r.uniform(-.78,.78)*q:.1f}" cy="{y+r.uniform(-.78,.6)*q:.1f}" r="{r.uniform(2,3.6):.1f}"/>' for x,y,q in b for _ in range(5))
    return f'<g transform="scale({s})"><path fill="{t["trunk"]}" d="M-2.5 0L-1.5 -24H2L3 0Z"/><g fill="{t["leaf"]}">'+"".join(f'<circle cx="{x}" cy="{y}" r="{q}"/>' for x,y,q in b)+f'</g><circle cx="-6" cy="-47" r="12" fill="{t["leaf2"]}"/><g fill="{t["flower"]}">{fl}</g></g>'
def chautari(t):   # the stone resting place under a big old tree, where trails meet
    c=[(-78,-104,26),(-58,-128,30),(-26,-150,33),(16,-156,34),(52,-134,31),(78,-106,27),(46,-98,28),(-44,-98,28),(0,-112,44)]
    return (f'<path fill="{t["trunk"]}" d="M-13 -20Q-8 -60 -30 -92L-22 -96Q-6 -76 0 -84L14 -120L22 -116Q10 -70 34 -92L38 -86Q14 -60 14 -20Z"/><g fill="{t["leaf"]}">'+"".join(f'<circle cx="{x}" cy="{y}" r="{q}"/>' for x,y,q in c)+
     f'</g><g fill="{t["leaf2"]}"><circle cx="-34" cy="-154" r="20"/><circle cx="8" cy="-166" r="21"/><circle cx="-66" cy="-122" r="17"/><circle cx="46" cy="-140" r="16"/><circle cx="-12" cy="-124" r="17"/><circle cx="70" cy="-108" r="12"/></g>'
     f'<path fill="{t["stone"]}" d="M-66 -10H66V14H-66ZM-52 -24H52V-10H-52Z"/><path fill="none" stroke="{t["stone2"]}" stroke-width="1.6" d="M-66 2H66M-46 -10V2M-20 -10V2M8 -10V2M36 -10V2M-56 2V14M-32 2V14M-6 2V14M22 2V14M50 2V14M-30 -24V-10M0 -24V-10M28 -24V-10"/><path fill="{t["stone2"]}" d="M-54 -26H54V-23H-54Z"/>')
def village(t):
    p=ridge(*R[2]);o=[OPEN,'<defs>'+fills(t["hills"],(2,))+'</defs>']
    at=lambda x,g,s=1,d=0: o.append(f'<g transform="translate({x} {yat(p,x)+d:.0f}) scale({s})">{g}</g>')
    for x,s,sd in ((90,.8,3),(330,1,4),(560,.8,5),(858,.95,6),(1000,.75,7),(1130,.9,8),(1520,1,9)): at(x,tree(t,s,sd),1,6)
    at(1370,chautari(t),.95,8)
    o.append(f'<path fill="url(#h2)" d="{smooth(p)}{close}"/>'+terraces(p,t,2))
    # houses sit on the terraces, a little below the ridge line
    for x,g,s,d in ((190,longhouse,.92,20),(272,roundhouse,.85,30),(455,roundhouse,.8,18),(640,roundhouse,1,24),(742,longhouse,.95,34),(930,roundhouse,.88,26),(1215,roundhouse,.85,22)): at(x,g(t),s,d)
    # the trail that joins them
    q=[(x,yat(p,x)+44+9*math.sin(x/75)) for x in range(-40,1660,40)]
    o.append(f'<path fill="none" stroke="{t["path"]}" stroke-width="5" stroke-linecap="round" stroke-opacity=".8" d="{smooth(q)}"/>')
    return "".join(o)+"</svg>"
def bush(t,seed,w,h):
    r=random.Random(seed);top=lambda x:-h*(1-abs(x/w)**2.4)**.6 if abs(x)<w else 0
    xs=[-w+2*w*(i+.5)/7+r.uniform(-.05,.05)*w for i in range(7)];q=max(22,w*.2)
    o=[f'<g fill="{t["bush"]}">'+"".join(f'<circle cx="{x:.0f}" cy="{top(x)*.86+r.uniform(-4,4):.0f}" r="{q*r.uniform(.85,1.15):.0f}"/>' for x in xs)+f'<path d="M{-w-24} 260V20Q{-w*.8:.0f} {-h*.7:.0f} 0 {-h*.9:.0f}Q{w*.8:.0f} {-h*.7:.0f} {w+24} 20V260Z"/></g>']
    # dark leaves first, then flower heads: domes of five-lobed blossoms spread over the whole bush
    spots=[];tries=0
    while len(spots)<max(4,int(w*h/620)) and tries<900:
        tries+=1;x=r.uniform(-w,w);y=top(x)*r.uniform(.05,1.05)-4+(1-abs(x)/w)*r.uniform(0,30)
        if all((x-u)**2+((y-v)*1.2)**2>38**2 for u,v in spots): spots.append((x,y))
    o.append(f'<path fill="{t["leafy"]}" fill-opacity=".45" d="'+"".join(f'M{x+r.uniform(14,24):.0f} {y+r.uniform(10,20):.0f}q9 -9 20 -4q-8 9 -20 4z' for x,y in spots)+'"/>')
    for x,y in sorted(spots,key=lambda v:v[1]): o.append(f'<use href="#b" transform="translate({x:.0f} {y:.0f}) scale({r.uniform(.7,1.15):.2f}) rotate({r.uniform(-25,25):.0f})"/>')
    return "".join(o)
def front(t):
    p=ridge(*R[3]);r=random.Random(3)
    five="".join(f'<ellipse cx="{6.4*math.sin(a*math.tau/5):.1f}" cy="{-6.4*math.cos(a*math.tau/5):.1f}" rx="4.6" ry="5.6" transform="rotate({a*72} {6.4*math.sin(a*math.tau/5):.1f} {-6.4*math.cos(a*math.tau/5):.1f})"/>' for a in range(5))
    o=[OPEN,f'<defs>{fills(t["hills"],(3,))}<g id="b"><g fill="{t["leafy"]}"><path d="M0 4Q-20 0 -25 9Q-12 14 0 4ZM0 4Q20 0 25 9Q12 14 0 4Z"/></g><g fill="{t["bloom2"]}" transform="translate(-7 1) scale(.9)">{five}</g><g fill="{t["bloom2"]}" transform="translate(8 1) scale(.85)">{five}</g><g fill="{t["bloom"]}" transform="translate(0 -5)">{five}<circle r="2.4" fill="{t["pollen"]}"/></g></g>'
       f'<g id="k"><path fill="none" stroke="{t["stem"]}" stroke-width="2" d="M0 0Q2 -26 -2 -46"/><path fill="none" stroke="{t["millet"]}" stroke-width="4" stroke-linecap="round" d="M-2 -46Q-13 -52 -12 -62M-2 -46Q-7 -58 -3 -67M-2 -46Q3 -58 7 -63M-2 -46Q9 -49 13 -56"/></g></defs>']
    # finger millet along the edge of the slope
    for x in [*range(395,560,23),*range(1010,1190,24)]:
        x+=r.uniform(-7,7);o.append(f'<use href="#k" transform="translate({x:.0f} {yat(p,x)+8:.0f}) scale({r.uniform(.7,1):.2f}) rotate({r.uniform(-7,7):.0f})"/>')
    o.append(f'<path fill="url(#h3)" d="{smooth(p)}{close}"/>'+terraces(p,t,3,4))
    for x,sd,w,h in ((60,41,170,120),(300,42,70,42),(1560,44,170,125),(1300,45,85,50)): o.append(f'<g transform="translate({x} {yat(p,x)+34:.0f})">{bush(t,sd,w,h)}</g>')
    return "".join(o)+"</svg>"

light=dict(stars=False,sky=[(0,"#dfeeed"),(.36,"#f3f5ec"),(.6,"#fdf0d6")],glow="#ffd994",go=".6",snow="#fdfefd",shade="#cbdde0",hills=[("#d3e4df","#eaf1ea"),("#c3dad0","#dfebe3"),("#b3d1c1","#d3e4d9"),("#a3c7b3","#c2dacb")],line="#ffffff",lo=".55",
 wall="#fbf4e6",ochre="#d9936a",dim="#7a4a2a1f",door="#8a5b41",win="#fff0c4",thatch="#d3b27c",thatch2="#bb955c",slate="#93a5a6",slate2="#7d9192",trunk="#8d705a",leaf="#7fae91",leaf2="#94bf9f",flower="#d65a76",stone="#d5d6cc",stone2="#b3b7ab",path="#f3e8cf",
 bush="#86b397",leafy="#5f9677",bloom="#cf3f61",bloom2="#e27c92",pollen="#ffe09a",stem="#8aa779",millet="#c9935a")
dark=dict(stars=True,sky=[(0,"#0b151d"),(.35,"#13252c"),(.58,"#34403a")],glow="#d9a45a",go=".28",snow="#5a7276",shade="#374c52",hills=[("#25393c","#2a3f3c"),("#1b2f2e","#213630"),("#142621","#182b24"),("#0c1a16","#0f1f19")],line="#7fb89a",lo=".12",
 wall="#4c4f47",ochre="#6b3f2c",dim="#0000002e",door="#221a16",win="#ffc766",thatch="#5a4a33",thatch2="#44382a",slate="#33434a",slate2="#27353b",trunk="#2c2621",leaf="#1f3d31",leaf2="#28493a",flower="#a83a56",stone="#3a4642",stone2="#2a3531",path="#5b5a47",
 bush="#12291f",leafy="#1d4432",bloom="#b2304f",bloom2="#7d2740",pollen="#e8b55e",stem="#2f4434",millet="#6e5433")
import sys
for n,t in(("light",light),("dark",dark)):
    for k,f in(("sky",far),("village",village),("front",front)):
        s=f(t);open(f"{sys.argv[1]}/bg-{k}-{n}.svg","w").write(s);print(k,n,len(s))
