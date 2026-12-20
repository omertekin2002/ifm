import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from ifc import *

material('Stone','Sandstone',[198,172,159])
material('Glass','Glass',[66,99,106],.17)
material('Metal','Metal',[82,78,75],.12)
material('Podium','Granite',[151,132,120])
material('Portal','Marble',[233,225,209])
material('Roof','Concrete',[189,187,182])
# The central run behind the open pergola is set back from both long edges.
box('Glass',0,0,31.4,52.6,19,109.6)
box('Roof',0,0,30.7,51.8,109.6,109.85)
box('Metal',0,0,11,45,109.8,112.6)
box('Roof',0,0,11.5,45.5,112.5,112.9)
for s in range(4):
    length,r,bays=(32,26.32,4) if s%2==0 else (53,15.72,6)
    for i in range(bays):
        # Alternate narrow and wide windows in each large stone bay.
        for f,width in [(0,1.31),(.205,.64),(.402,.79),(.635,.63),(.825,.68)]:
            u=length*((i+f)/bays-.5)
            facade('Stone',s,u,r+.21,width,1.01,23.4,110)
            facade('Metal',s,u+width*.5,r+.085,.125,.38,24,109.3)
    for i in range(16):
        y=24+i*5.63
        if i%3==1:
            facade('Metal',s,0,r+.17,length,.38,y-.095,y+.13)
        else:
            facade('Stone',s,0,r+.15,length+.72,1.02,y-.22,y+1.02)
    for i in range(bays+1):
        facade('Stone',s,length*(i/bays-.5),r+.12,1.32,1.2,109,114.78)
    facade('Stone',s,0,r+.17,length+1.27,1.34,113.8,115)
    facade('Stone',s,0,r+.16,length+1.22,1.27,109.14,110.32)
    for i in range(1,15):
        y=24+i*5.63
        facade('Podium',s,0,r+.69,length,.075,y-.14,y-.07)
for i in range(-3,4):
    box('Metal',0,8.63*i,31.7,.38,113.96,114.57)
for side in (-1,1):
    for i in range(-18,19):
        box('Roof',side*10.7,i*1.4,9.64,.16,114,114.22)
# Recessed lobby strip above a four-storey stone podium, with branching
# metal tracery in front of the curtain wall and a projecting marble door.
box('Glass',0,0,35.3,57.2,0,21.7)
box('Podium',0,0,38.1,60.1,19.68,22)
for s in range(4):
    length,r,n=(37,28.65,6) if s%2==0 else (59,17.7,10)
    def at(u,h):
        return (*rotate((u,r+.18),s*pi/2),h)
    for i in range(n+1):
        u=length*(i/n-.5)
        facade('Podium' if i in (0,n) else 'Metal',s,u,r+.44,1.6 if i in (0,n) else .38,1.28,0,20)
        if i<n:
            center=u+length/n/2
            for k in [-1,1]:
                beam('Metal',at(center+k*.28,0),at(center+k*.28,12),.24)
                beam('Metal',at(center+k*.28,12),at(center+k*1.73,14.25),.24)
                beam('Metal',at(center+k*1.73,14.25),at(center+k*1.73,20),.24)
    for y in [5,10,15]:
        facade('Metal',s,0,r+.045,length,.31,y,y+.2)
for x in [-5.3,5.3]:
    box('Portal',x,29.95,1.52,2.65,0,22.8)
box('Portal',0,29.95,12.12,2.65,21.1,22.83)
box('Metal',0,31,12.8,4,6.2,6.76)
export('KuveytTurk',[-107.48,-43.92],'The tall marble entrance surround and metal canopy face +Z.')
