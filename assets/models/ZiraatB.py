"""Ziraat tower B (lower; rises out of the long podium wing, its deep roof well filled with fan coolers)."""
from ziraat_common import *

T = Tower("ZiraatB", (-116, 47), 177, 186, 174.2, 34)
m = T.m
T.body({1: 34, -1: 34}); T.patches((102.2, 165.2)); T.crown()
F = T.floor
T.core(-7.6, 7.6, -17, 16, 178.6)
for i in range(8): T.fan(-12.2, -17.5 + i * 4.6, 1.35, F, 2.4); T.fan(12.0, -17.5 + i * 4.7, 1.95, F, 2.4)
for j in range(2):
    for i in range(6): T.fan(-8.6 + i * 3.45, 18.8 + j * 3.6, 1.45, F, 2.4)
for i in range(4): T.fan(-4.8 + i * 3.2, 26, 1.35, F, 2.2)
for i in range(4): T.box("Duct", -9 + i * 4.8, -5.4 + i * 4.8, -25.5, -20, F, F + 2 + i % 2)
for x in (-9.2, 9.2): T.box("Duct", x - .5, x + .5, -18, 17, F + .6, F + 1.6)
T.finish(30)
