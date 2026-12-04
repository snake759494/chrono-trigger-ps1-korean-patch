"""메뉴 한자 아이콘(天冥水火, 技, ITEM) → 한글. ROM 0x3fd298, SFC 3bpp 16x16 (타일 좌상·우상·좌하·우하)"""
from PIL import Image
import pix,numpy as np
from ctxt import rom
A=0x3fd298
SK=(84,85,96,97);CF=(64,65,66,67)
IT=(82,83,94,95)
GI="""
.11111...11
.....1...11
....11...11
....1....11
...11....11
..11.....11
.11......11
""".split()
DG="""
.111111..1111111
.1............11
.111111......11.
...11....1111111
1111111....11...
""".split()
EL={'천':"""
....#......#.
....#......#.
.########..#.
...........#.
....#......#.
....#...####.
...#.#.....#.
..#...#....#.
.#.....#...#.
.............
..#..........
..#..........
..##########.
""",'화':"""
....#.....#..
.########.#..
..........#..
...####...#..
..#....#..#..
..#....#..###
...####...#..
..........#..
....#.....#..
....#.....#..
.########.#..
..........#..
..........#..
"""}
def get(d,o,q):
    g=[[0]*16 for _ in range(16)]
    for i,t in enumerate(q):
        for y in range(8):
            b=d[o+24*t+2*y],d[o+24*t+2*y+1],d[o+24*t+16+y]
            for x in range(8): g[i//2*8+y][i%2*8+x]=sum((b[k]>>(7-x)&1)<<k for k in range(3))
    return g
def put(d,o,q,g):
    for i,t in enumerate(q):
        for y in range(8):
            b=[0,0,0]
            for x in range(8):
                for k in range(3): b[k]|=(g[i//2*8+y][i%2*8+x]>>k&1)<<(7-x)
            d[o+24*t+2*y],d[o+24*t+2*y+1],d[o+24*t+16+y]=b
def install(d,o):
    assert d[o:o+24*104]==rom[A:A+24*104]
    # 속성: 원본 한자는 13x13 획 + 오른쪽·아래 어두운 그림자(7), 왼쪽 위가 밝은 금속색(2~6)
    for i,c in enumerate('천명수화'):
        m=pix.vec(c,'NanumSquareNeo-bRg.ttf',13,13)>.42
        if c in EL: m=np.array([[q=='1' or q=='#' for q in r] for r in EL[c].split()])
        g=[[1]*16 for _ in range(16)]
        for y in range(13):
            for x in range(13):
                if m[y,x]: g[y+2][x+2]=7
        for y in range(13):
            for x in range(13):
                if m[y,x]: r=((x-5)**2+(y-3)**2)**.5;g[y+1][x+1]=2 if r<2 else 3 if r<5 else 4 if r<7 else 5 if r<9.5 else 6
        put(d,o,range(4*i,4*i+4),g)
    # 技(13x13): 밝은 판은 그대로, 글자 자리만 다시
    g=get(d,o,SK);m=pix.vec('기','NanumSquareNeo-dEb.ttf',11,12)>.5
    for y in range(14):
        for x in range(14):
            k=1<=y<13 and 1<=x<12 and m[y-1,x-1]
            g[y][x]=1 if k else 5 if 1<=y-1<13 and 1<=x-1<12 and m[y-2,x-2] else 7-((x*5+y*3)%7<2)
    put(d,o,SK,g)
    # ITEM(14x6) → 도구
    g=get(d,o,IT);m=pix.line('도구','7',15,1,1)
    for y in range(4,12):
        for x in range(15): g[y][x]=7 if y<11 and m[y-4,x] else 1
    put(d,o,IT,g)
    # 技 / ITEM 작은 그림
    g=get(d,o,CF)
    for y in range(7):
        for x in range(2,14): g[y+1][x]=7 if x-2<11 and GI[y][x-2]=='1' else (g[y+1][x] if y==0 and g[y+1][x]!=7 else 1)
    for y in range(5):
        for x in range(1,15): g[y+10][x]=6 if DG[y][x-1]=='1' else 1
    put(d,o,CF,g)
if __name__=='__main__':
    d=bytearray(rom);install(d,A);S=Image.new('L',(112,16))
    for k,q in enumerate([range(4*i,4*i+4) for i in range(4)]+[SK,CF,IT]):
        g=get(d,A,q)
        for y in range(16):
            for x in range(16): S.putpixel((k*16+x,y),g[y][x]*36)
    S.resize((1120,160),0).save('work/v/z.png')
