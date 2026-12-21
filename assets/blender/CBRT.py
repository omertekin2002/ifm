"""Central Bank of the Republic of Türkiye. Campus frame v2, metres."""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from ifc import *

material('Stone', 'Limestone', [224, 211, 188])
material('Glass', 'Glass', [88, 125, 112], .18)
material('CrownGlass', 'Glass', [108, 134, 104], .14)
material('Metal', 'Metal', [135, 157, 140], .12)
material('Shadow', 'Metal', [49, 73, 63], .07)
material('Trim', 'Metal', [196, 195, 168], .12)
material('Louvre', 'Metal', [68, 91, 77], .06)
material('Lantern', 'Glass', [97, 159, 150], .2)


def blades(center, angle, offset, width, bottom, top, count, depth=.25, key='Metal'):
    """Continuous folded blades, extruded along the bay. Angles in plan."""
    pitch = (top-bottom)/count
    section = [(-.11, bottom), (-.11, top)]
    for i in range(count):
        h = top-i*pitch
        section.extend([(0, h), (depth, h-.67*pitch), (depth, h-.89*pitch)])
    section.append((0, bottom))
    n = len(section)
    points = [(*rotate((x, offset+d), angle, center), y)
              for x in (-width/2, width/2) for d, y in section]
    solid(key, points, [list(range(n)), list(range(n, 2*n))] +
          [(i, j, j+n, i+n) for i, j in edges(list(range(n)))])


def finial(x, z, h, tip, scale):
    # Swollen collars, ball and needle in one continuous turned profile.
    profile = [(0, .33), (.04, .51), (.12, .77), (.19, .86), (.26, .74),
               (.33, .36), (.39, .28), (.4, .55), (.44, .55), (.46, .29),
               (.59, .25), (.62, .39), (.67, .4), (.7, .23), (.92, .15), (1, .085)]
    loft('Metal', [(h+f*(tip-h), ring(10, r*scale, x, z)) for f, r in profile])


def pyramid(x, z, h, top, r, n, main=False):
    def radius(t):
        return (.90 if main else .51) + (r-(.90 if main else .51))*(1-t)**1.17

    def contour(t, extra=0):
        s = radius(t)+extra
        return rect(2*s, 2*s, x, z, s*.225)
    steps = []
    for i in range(n):
        t, u = i/n, (i+1)/n
        y = h+t*(top-h)
        steps.extend([(y, contour(t)), (y+(top-h)*.84/n, contour(u, .22))])
        slab('Metal', contour(t, .33), y-.12, y+.18)
        if i < n-2:
            slab('Louvre', contour(t, .16), y-.33, y-.08)
    loft('CrownGlass', steps+[(top, contour(1))])
    if main:
        for i in range(4):
            for k in range(-4, 5):
                def seam(t):
                    s = radius(t)
                    return (*rotate((s*k*.165, s+.12), i*pi/2, (x,z)), h+t*(top-h))
                levels = []
                for t in (-.002,.2,.4,.6,.8,.94):
                    a,b,y = seam(t)
                    levels.append((y,[rotate(pt,i*pi/2,(a,b)) for pt in rect(.16,.29)]))
                loft('Metal',levels)
        finial(x,z,top-.17,353.9,1.77)
    else:
        finial(x,z,top-.13,75.4,.94)


def shaft(base, top, r, floors):
    # Each broad face has a recessed central curtain wall and two groups
    # of five slender windows. The dark cut corners sit behind the piers.
    cut = 4.55
    box('Glass', 0, 0, 2*r, 2*r, base, top, cut)
    for j in range(1, floors):
        y = base+j*(top-base)/floors
        box('Shadow',0,0,2*r+.22,2*r+.22,y-.41,y+.26,cut+.16)
    for i in range(4):
        def f(key, x, d, w, depth, b=base+.09, t=top-.1):
            facade(key, i, x, r+d, w, depth, b, t)
        for x in (-3.07,0,3.07):
            f('Metal',x,.14,.13,.16)
        for x in (-4.6, -1.54, 1.54, 4.6):
            f('Shadow',x,.32,.42,1.05)
            f('Metal',x,.89,.23,.21,base+.32,top+.54)
        for sign in (-1,1):
            for x in (6.52,r-cut-.97):
                f('Stone',sign*x,.28,2.62,1.58)
                for shift in (-.51,.51):
                    f('Trim',sign*x+shift,1.09,.13,.17,top-12,top-1.1)
            dx = (r-cut-2.21-7.78)/5
            f('Shadow',sign*(7.78+2.5*dx),.18,5*dx,.48,top-9.3,top-.7)
            for j in range(1,5):
                x = sign*(7.78+j*dx)
                f('Stone',x,.25,.62,1.3)
                f('Metal',x,.92,.28,.36,base+.35,top+.46)
        a = i*pi/2-pi/4
        d = (2*r-cut)/sqrt(2)
        p = rotate((0,d+.14),a)
        def diagonal(key, width, thick, lo, hi, shift):
            q = [rotate((x,z+shift),a,p) for x,z in rect(width,thick)]
            slab(key,q,lo,hi)
        diagonal('Shadow',cut*sqrt(2),.32,base+.14,top-.21,0)
        blades(p,a,.2,cut*sqrt(2)-.68,base+.18,top-.48,round((top-base)/.78),.33,'Louvre')
    for k,d,h,y in [('Metal',1.15,.27,top-.98),('Stone',1.49,.67,top-.59)]:
        box(k,0,0,2*(r+d),2*(r+d),y,y+h,cut+1.28)


shaft(27.3,108,25.55,18)
shaft(107.98,229,24.43,27)
# The horizontal upper storeys wrap the corners, stopping either side of
# a continuous vertical strip of glass on each elevation.
box('Glass',0,0,46.7,46.7,228.7,267.6,4)
for j in range(9):
    y = 230+j*4.24
    box('Shadow',0,0,47.4,47.4,y,y+1.43,4.24)
    box('Trim',0,0,48.46,48.46,y+.51,y+1.06,4.62)
for y,d,h,k in [(264,49,.74,'Stone'),(264.65,48.5,2.5,'Metal'),(267,49.65,.83,'Stone')]:
    box(k,0,0,d,d,y,y+h,4.76)
box('Louvre',0,0,48.13,48.13,260.63,264.18,4.44)
box('Glass',0,0,44.4,44.4,267.5,284.55,4)
for i in range(4):
    facade('Glass',i,0,24,13.2,1.85,228.85,268.12)
    for j in range(9):
        y=230.22+j*4.24
        facade('Shadow',i,0,24.98,12.86,.19,y,y+.57)
    for j in range(-2,3):
        facade('Shadow',i,j*3.1,24.99,.45,.84,228.72,268.84)
        facade('Metal',i,j*3.1,25.5,.27,.4,229.27,269.11)
    for j in range(-6,7):
        facade('Trim',i,j*2.96,22.45,.48,1.13,267.69,285.31)
        facade('Metal',i,j*2.96,22.91,.25,.52,268.15,285.89)
    for j in range(1,4):
        p = rotate((18.2+j,22.2-j),i*pi/2)
        box('Trim',*p,.43,.43,267.72,285.12)
for h in (269,281,283,284.7):
    box('Metal',0,0,45.4,45.4,h,h+.52,4.26)
pyramid(0,0,285,330,22.62,15,True)


def pavilion(x,z):
    c = x,z
    # The plaza pair has banks of slats. On the outer road façade
    # the corresponding bays are glazed down to the colonnade.
    box('Stone',x,z,26.45,26.45,.28,36.33,3.2)
    box('Glass',x,z,25.82,25.82,-6.93,1.02,3.13)
    for i in range(4):
        outside = (i==0 and z>0 or i==2 and z<0 or i==1 and x<0 or i==3 and x>0)
        def f(k,u,r,w,d,b,t):
            facade(k,i,u,r,w,d,b,t,c)
        if outside:
            f('Glass',0,13.23,17.92,.23,.1,30.7)
            if z>0:
                f('Shadow',0,13.37,17.84,.19,12.14,30.63)
                blades(c,i*pi/2,13.49,17.76,12.48,30.44,46,.16)
                for y in (12.21,16.62,20.87,25.37,27.39,30.32):
                    f('Trim',0,13.69,17.92,.21,y,y+.19)
            else:
                for y in range(7,31,4):
                    f('Metal',0,13.39,17.94,.23,y,y+.27)
            for j in range(-3,4):
                u = j*3
                f('Stone',u,13.48,.92,1.07,-6.97,34.81)
                f('Stone',u,13.82,.77,.76,32.43,35.78)
                f('Trim',u,13.99,.19,.18,30.02,33.29)
            for j in range(6):
                u = (j-2.5)*3
                f('Metal',u,13.39,.12,.16,-6.7,10.27)
                for y in (3.33,8.61):
                    f('Trim',u,13.49,2.26,.2,y,y+.13)
                for y in (10.77,30.77):
                    f('Shadow',u,13.41,2.22,.39,y,y+1.35)
                    for k in range(-2,3):
                        f('Trim',u+k*.39,13.64,.16,.18,y+.04,y+1.28)
                    if z>0:
                        for l in range(4):
                            p,q = [(u+.64*cos(t*pi/2),13.78,y+.68+.55*sin(t*pi/2)) for t in (l,l+1)]
                            beam('Trim', (*rotate(p[:2],i*pi/2,c),p[2]), (*rotate(q[:2],i*pi/2,c),q[2]),.12+.08*(l%2),.105)
                f('Stone',u,13.45,2.32,.52,32.15,32.52)
            f('Stone',0,13.52,18.88,.69,5.83,6.37)
            f('Stone',0,13.41,19.85,.57,-.21,.53)
            for sign in (-1,1):
                for t in (.36,.66):
                    p = rotate((sign*(10.025+t*3.2),13.225-t*3.2),i*pi/2,c)
                    if i in (0,2):
                        slab('Trim',[rotate(pt,i*pi/2-sign*pi/4,p)
                                     for pt in rect(.32,.16)],.65,33.5)
        else:
            for j in range(-2,3):
                f('Glass',j*3,13.22,1.69,.21,26.11,34.03)
        for j in (-8,-4,0,4,8):
            f('Stone',j,12.85,1.03,.98,-6.96,.24)
    for k,d,b,t in [('Stone',27.6,34.54,35.42),('Trim',28.05,35.36,35.7),
                    ('Stone',28.67,35.65,36.53),('Metal',27.72,36.4,36.81)]:
        box(k,x,z,d,d,b,t,3.71)
    box('Lantern',x,z,23.73,23.73,36.7,45.24,2.83)
    for i in range(4):
        for j in range(-3,4):
            f('Trim',j*2.99,12.03,.4,.62,36.65,45.95)
            if j!=3:
                f('Metal',j*2.99+1.495,11.91,.11,.18,36.9,44.78)
        for j in (1,2):
            p=rotate((9.03+j*.945,11.87-j*.945),i*pi/2,c)
            box('Trim',*p,.38,.38,36.76,45.42)
    for h in (38.12,43.11,44.06,45.03):
        box('Trim',x,z,24.37,24.37,h,h+.22,3.06)
    pyramid(x,z,45.65,69.37,12.33,17)


# The trace follows the raised deck and cuts off before the rear pair.
# Front pavilion axes are set by the notches in the traced plaza face.
for x in (-36,36):
    for z in (-36.1,36.1):
        pavilion(x,z)

box('Glass',0,0,93.2,93.6,-7,27,5)
box('Stone',0,0,94.6,95.2,26.83,27.8,5.43)
for i in range(4):
    r = 46.8 if i%2==0 else 46.6
    def f(k,u,d,w,th,b,t):
        facade(k,i,u,r+d,w,th,b,t)
    for j in range(-8,9):
        u = j*2.78
        f('Stone',u,.37,.62,1.21,12.1,27.56)
        if abs(j)>2 or i!=0:
            f('Stone',u,.14,1.11,1.85,-6.9,12.66)
        else:
            f('Metal',u,.14,.22,.45,-6.82,12.51)
        for shift in (-.7,.7):
            f('Metal',u+shift,.12,.13,.32,.09,12.35)
    for y in (0,6.57,12.3,17.8,26.63):
        if i==0 and y==0: continue
        f('Stone',0,.42,45.47,1.64,y-.38,y+.46)
    if i!=2:
        for lo,hi,n in [(12.79,17.58,6),(18.21,26.4,11)]:
            f('Shadow',0,.13,45.16,.37,lo,hi)
            blades((0,0),i*pi/2,r+.41,45.11,lo+.07,hi-.12,n,.4)
    else:
        for j in (-7,-4,4,7):
            f('Stone',j*2.78,.29,1.21,2.37,-6.77,27.94)
# Projecting canopy, bronze portals, transoms and doors on the plaza axis
for x in (-8.58,8.58):
    box('Stone',x,50.3,1.03,1.28,-.13,7.94)
for k,w,d,b,t in [('Shadow',20.8,7.9,7.54,7.91),('Trim',21.1,8.24,7.87,8.46),
                   ('Metal',21.43,8.49,8.43,8.62)]:
    box(k,0,50.4,w,d,b,t)
for j in range(-6,7):
    box('Stone',j*1.46,50.36,.11,7.25,7.42,7.68)
for j in range(-2,3):
    x=j*2.78
    for s in (-1,1):
        box('Trim',x+s*1.23,47.39,.15,.27,-.12,3.64)
        box('Glass',x+s*.58,47.12,1.1,.49,-.17,3.51)
        box('Trim',x+s*.16,47.42,.08,.19,.82,1.65)
    box('Trim',x,47.41,2.68,.38,3.44,3.74)
    box('Shadow',x,47.36,.105,.17,-.07,3.59)
export('CBRT',[-22.5,-104.5],'The entrance canopy projects toward +Z, the plaza. Four lantern roofs surround the shaft.')
