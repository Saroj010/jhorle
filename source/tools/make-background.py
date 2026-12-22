# Draws the site background: a quiet Himalayan skyline over layered, terraced Magar hills. Light and dark versions.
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
def svg(t):
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice"><defs>',
     '<linearGradient id="s" x1="0" y1="0" x2="0" y2="1">'+"".join(f'<stop offset="{a}" stop-color="{c}"/>' for a,c in t["sky"])+'</linearGradient>',
     f'<radialGradient id="g" cx=".66" cy=".46" r=".55"><stop offset="0" stop-color="{t["glow"]}" stop-opacity="{t["go"]}"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>']
    for i,(a,b) in enumerate(t["hills"]): o.append(f'<linearGradient id="h{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".75" stop-color="{b}"/></linearGradient>')
    o.append('<linearGradient id="f" gradientUnits="userSpaceOnUse" x1="0" y1="330" x2="0" y2="620"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="1000"><path fill="url(#f)" d="M0 0H1600V1000H0z"/></mask>')
    o.append(f'</defs><path fill="url(#s)" d="M0 0H{W}V{H}H0z"/><path fill="url(#g)" d="M0 0H{W}V{H}H0z"/>')
    pk,face=peaks(7);o.append(f'<g mask="url(#m)"><path fill="{t["snow"]}" d="{line(pk)}{close}"/><path fill="{t["shade"]}" d="{"".join(line(p)+"Z" for p in face)}"/></g>')
    L=[(5,620,90,1.5,26),(8,710,105,1.1,20),(21,800,115,.8,16),(34,905,120,.6,14)]
    for i,a in enumerate(L):
        p=ridge(*a);o.append(f'<path fill="url(#h{i})" d="{smooth(p)}{close}"/>')
        if i>=2:
            q=lambda k:[(x,y+k*(17+i*3)+math.sin(x/170+k)*5) for x,y in p]
            o.append(f'<path fill="none" stroke="{t["line"]}" stroke-opacity="{t["lo"]}" stroke-width="1.6" d="'+"".join(smooth(q(k)) for k in range(1,7))+'"/>')
    return "".join(o)+"</svg>"
light=dict(sky=[(0,"#e9f2f0"),(.38,"#f6f6ee"),(.6,"#faf3e3")],glow="#ffe2a6",go=".55",snow="#fdfefd",shade="#d3e1e3",hills=[("#dfeae6","#f0f4ee"),("#d5e5dd","#e9f1ea"),("#cbdfd4","#dfebe3"),("#cfe2d7","#d8e8de")],line="#ffffff",lo=".6")
dark=dict(sky=[(0,"#0e1a20"),(.35,"#15272b"),(.58,"#2b3a34")],glow="#d9a45a",go=".22",snow="#52686c",shade="#33464b",hills=[("#25393a","#2a3f3b"),("#1c302d","#22372f"),("#152722","#1a2e26"),("#0f1e19","#12231c")],line="#7fb89a",lo=".13")
import os
for n,t in(("light",light),("dark",dark)):
    s=svg(t);open(f"{sys.argv[1]}/bg-hills-{n}.svg","w").write(s);print(n,len(s))
