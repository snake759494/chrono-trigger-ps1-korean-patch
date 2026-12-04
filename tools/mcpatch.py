"""MC_*/SYSDEMO/OMAKE : TIM 글리프 폰트 + u16 인덱스 문자열 한글화"""
import sys,os,struct,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mctab,labels8,engine,omname
from mips import refs
from PIL import Image,ImageDraw,ImageFont
CAP={'READ0':231,'WRIT0':231,'SYST0':189,'DEMO0':168,'OMK_MES':882}
_f=ImageFont.truetype('work/fonts/Galmuri11.ttf',12)
def wrap(t,w=18):
    N=chr(10);o=[]
    for l in t.split(N):
        while len(l)>w:
            p=l.rfind(' ',0,w+1)
            if p<=0: break
            o.append(l[:p]);l=l[p+1:]
        o.append(l)
    return N.join(o)
def load(fin,fout):
    I=dict(l.rstrip('\n').split('\t',1) for l in open(fin,encoding='utf8') if '\t' in l)
    O=dict(l.rstrip('\n').split('\t',1) for l in open(fout,encoding='utf8') if '\t' in l)
    return {I[k].replace('|','\n'):wrap(O[k].replace('|','\n')) for k in O if k in I}
def gly(ch):
    """12x12 값: 2=본체 1=그림자"""
    im=Image.new('L',(12,13));d=ImageDraw.Draw(im);w=d.textlength(ch,font=_f)
    x=0 if '가'<=ch<='힣' else int((12-w)//2) if ch in'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ' else 1 if ch in '.,!' else int(12-w) if ch in '『「(（' else 0
    d.text((x,-(ch==',')),ch,font=_f,fill=255)
    b=[[im.getpixel((x,y+1))>127 if y<11 else False for x in range(12)] for y in range(12)]
    return [[2 if b[y][x] else 1 if (x and b[y][x-1]) or (y and b[y-1][x]) or (x and y and b[y-1][x-1]) else 0 for x in range(12)] for y in range(12)]
def labels(n,d,LB,E,R,base=0):
    Z=lambda k:bytes(k)
    W=struct.unpack('<%dI'%(len(d)//4),d[:len(d)//4*4]);B=mctab.B
    def put(o,k):
        b=bytes([1,0])+b''.join(struct.pack('<H',E[c]) for c in k)+bytes([255,255])
        if len(b)>32: raise Exception((n,k))
        d[o:o+32]=b.ljust(32,Z(1))
    for o,k in LB.items(): put(o,k)
    spare=[o for o in labels8.slots(n) if o not in LB]
    if n in('MC_READ','MC_WRITE'):
        from ctxt import R
        for t in('つよくてニューゲーム','セーブかいすう'):
            x=d.find(bytes(R[c] for c in t)); o=spare.pop(50);put(o,labels8.KO[t]);c=0
            for a,v in refs(bytes(d),B,B+x,B+x+1):
                i=a-B; w=struct.unpack_from('<I',d,i)[0]; nv=(B+o)&0xffff
                assert w&0xffff==(B+x)&0xffff and ((B+o+0x8000)>>16)==((B+x+0x8000)>>16)
                struct.pack_into('<I',d,i,w&0xffff0000|nv);c+=1
            assert c
    d8=[i for i in range(len(W)-1) if W[i]==0x2462ffc0 and W[i+1]==0x2c420029]
    f=lambda i:next(k for k in range(i,0,-1) if W[k]>>16==0x27bd and W[k]&0x8000)
    d12=f(next(i for i,w in enumerate(W) if w==0x2ce201b9))*4+B
    i=f(d8[0]); assert W[i]==0x27bdffb0 and W[i+1]==0xafb00028,(hex(W[i]),hex(W[i+1]))
    if n=='OMAKE':
        fr=next(x for x in R if x[1]-x[0]>=700); st=(fr[0]+3)&~3; fr[0]=st+656
    else:
        S=set(spare); st=next(o for o in sorted(S) if all(o+32*k in S for k in range(12)))
    cont=i*4+B+8
    # 글자 함수 안의 스프라이트 호출 가로채기: 좁은 공백(6px), 라벨 색(어둡게) 지원
    a12=(d12-B)//4; J=lambda k:(W[k]&0x3ffffff)*4+0x80000000
    raw=[k for k in range(a12,a12+130) if W[k]>>26==3][1]
    col=J(next(k for k in range(d8[0],d8[0]+30) if W[k]>>26==3))
    b12=next(k for k in range(a12+100,a12+260) if W[k]>>16==0x27bd and W[k]&0x8000)   # 색 있는 12px 함수
    cal=[k for k in range(b12,b12+130) if W[k]>>26==3 and J(k)==col]; assert len(cal)==1,(n,cal)
    src=f'''lbu t0,0(a2)
addiu t1,zero,1
beq t0,t1,LX
nop
ICON
NM:
addiu sp,sp,-0x50
j 0x{cont:x}
sw s0,0x28(sp)
LX:
sw a3,0xc(sp)
addiu sp,sp,-0x20
sw ra,0x18(sp)
MODE
addiu a2,a2,2
LY:
addiu a1,a1,-2
addiu a3,zero,0xff
addiu t0,zero,0x123
sw t0,0x10(sp)
jal 0x{d12:x}
sw zero,0x14(sp)
lw ra,0x18(sp)
nop
jr ra
addiu sp,sp,0x20
T1:
lhu t0,0(s2)
addiu t1,zero,{E[' ']}
bne t0,t1,T1D
nop
jr ra
addiu s4,s4,-6
T1D:
lw t0,0x60(sp)
addiu t1,zero,0x123
beq t0,t1,T1C
nop
j 0x{J(raw):x}
nop
T1C:
addiu sp,sp,-0x30
sw ra,0x28(sp)
addiu t0,zero,12
sw t0,0x10(sp)
sw t0,0x14(sp)
lw t0,0x48(sp)
lw t1,0xac(sp)
lbu t2,0xb0(sp)
lbu t3,0xb4(sp)
andi t1,t1,0xff
sw t0,0x18(sp)
sw t1,0x1c(sp)
sw t2,0x20(sp)
jal 0x{col:x}
sw t3,0x24(sp)
lw ra,0x28(sp)
nop
jr ra
addiu sp,sp,0x30
T2:
lhu t0,0(s3)
addiu t1,zero,{E[' ']}
bne t0,t1,T2D
nop
jr ra
addiu s2,s2,-6
T2D:
j 0x{col:x}
nop'''
    icon=mode=''
    if n=='OMAKE':      # [1][b1][b2].. = 이름 문자열 표, [아이콘][1][b1][b2].. = 아이콘+이름
        buf=B+st+648
        mode=f'''lbu t0,1(a2)
nop
beqz t0,LZ
addiu t0,t0,-1
lbu t1,2(a2)
sll t0,t0,9
addiu t1,t1,-1
sll t1,t1,2
addu t0,t0,t1
{engine.la('a2',B+base)}
b LY
addu a2,a2,t0
LZ:'''
        icon=f'''beqz t0,NM
nop
lbu t2,1(a2)
nop
bne t2,t1,NM
nop
lbu t2,0x10(sp)
lbu t3,0x14(sp)
addiu sp,sp,-0x38
sw t2,0x10(sp)
sw t3,0x14(sp)
sw ra,0x18(sp)
sw a0,0x1c(sp)
sw a1,0x20(sp)
sw a3,0x24(sp)
sw t0,0x28(sp)
addiu a0,a0,9
jal LX
addiu a2,a2,1
lw ra,0x18(sp)
lw a0,0x1c(sp)
lw a1,0x20(sp)
lw a3,0x24(sp)
lw t0,0x28(sp)
addiu sp,sp,0x38
{engine.la('a2',buf)}
sw t0,0(a2)'''
    src=src.replace('ICON',icon).replace('MODE',mode)
    c,lab=engine.asm(src,B+st); assert len(c)<=(648 if n=='OMAKE' else 384),len(c)
    d[st:st+len(c)]=c
    struct.pack_into('<II',d,i*4,engine.jmp(B+st),0)
    struct.pack_into('<I',d,raw*4,0x0c000000|(lab['T1']&0xfffffff)>>2);struct.pack_into('<I',d,cal[0]*4,0x0c000000|(lab['T2']&0xfffffff)>>2)
    # 큰 글씨 변형(x,y,라벨번호) → 일반 라벨 함수로
    j=f(d8[1]); w=next((k for k in range(len(W)-6) if W[k]==0x27bdffe8 and W[k+1]==0x00042400 and W[k+2]==0x00052c00 and W[k+3]==0x00061400 and W[k+4]==0x000212c3),None)
    assert w,(n,'라벨함수')
    struct.pack_into('<II',d,j*4,engine.jmp(B+w*4),0)
    if n=='OMAKE':      # 미술관 조작 설명(고해상도 화면)은 원본처럼 두 배로 확대해 그림
        c,_=engine.asm(f'''addiu sp,sp,-0x40
sw ra,0x38(sp)
sw s0,0x2c(sp)
sw s1,0x30(sp)
sw s2,0x34(sp)
move s1,a0
addiu s2,a1,-4
sll a2,a2,5
lui s0,0x800b
addiu s0,s0,-0x14ee
addu s0,s0,a2
BL:
lhu t0,0(s0)
ori t1,zero,0xffff
beq t0,t1,BE
addiu s0,s0,2
addiu t1,zero,{E[' ']}
beq t0,t1,BL
addiu s1,s1,12
addiu s1,s1,-12
sltiu t1,t0,441
bnez t1,BK
addiu t4,zero,0x3e
addiu t0,t0,-441
addiu t4,zero,0x3f
BK:
addiu t1,zero,21
.DIV
nop
mflo t2
mfhi t3
sll a2,t3,1
addu a2,a2,t3
sll a2,a2,2
sll a3,t2,1
addu a3,a3,t2
sll a3,a3,2
addiu t0,zero,12
sw t0,0x10(sp)
sw t0,0x14(sp)
addiu t0,zero,0x7c01
sw t0,0x18(sp)
sw t4,0x1c(sp)
addiu t0,zero,0x80
sw t0,0x20(sp)
sw t0,0x24(sp)
move a0,s1
move a1,s2
jal 0x800c59d4
addiu s1,s1,24
b BL
nop
BE:
lw ra,0x38(sp)
lw s0,0x2c(sp)
lw s1,0x30(sp)
lw s2,0x34(sp)
jr ra
addiu sp,sp,0x40'''.replace('.DIV','move zero,zero'),B+j*4)
        c=bytes(c);q=struct.pack('<I',struct.unpack('<I',engine.asm('move zero,zero',0)[0])[0]);assert c.count(q)==1 and len(c)<=0x114,(c.count(q),len(c))
        d[j*4:j*4+len(c)]=c.replace(q,struct.pack('<I',8<<21|9<<16|0x1b))      # divu t0,t1
def run(n,tr,log=True):
    d,S,P=mctab.strings(n);d=bytearray(d);T=mctab.tab(n);timn=mctab.F[n][1]
    tim=bytearray(open('work/ext/IMAI/%s.TIM'%timn,'rb').read())
    keep={}                      # 번역 없는 문자열은 원래 인덱스(숫자 등)
    new={}
    num={c:T.index(c) for c in '0123456789' if c in T}
    for c in '⑩⑪⑫⑬⑭⑮':
        if c in T: num[c]=T.index(c)
    used=set(num.values())
    sp=T.index('　') if '　' in T else None
    miss=set();need={}
    for o,(t,q) in S.items():
        k=tr.get(t)
        if k is None:
            if all(c in num or c in '\n' for c in t): k=t
            else: miss.add(t);continue
        new[o]=k
        for c in k:
            if c not in '\n 　' and c not in num: need[c]=need.get(c,0)+1
    LB={}
    for o,b in labels8.slots(n).items():
        t=labels8.txt(b);k=labels8.ko(t)
        if k and (n=='OMAKE' or t in (labels8.CORE[:4] if n in('MC_READ','MC_WRITE') else labels8.CORE)): LB[o]=k
    if n=='MC_READ': LB.update({0x13a0:'액티브',0x13c0:'웨이트'})
    for k in list(LB.values())+(['강한 채로 새 게임'] if n in('MC_READ','MC_WRITE') else []):
        for c in k:
            if c not in ' 　' and c not in num and c not in need: need[c]=1
    NL=[x for x in omname.find(bytes(d)) if x[4]] if n=='OMAKE' else []
    for x in NL:
        for c in x[4]:
            if c not in ' 　' and c not in num and c not in need: need[c]=1
    # 공백 셀: 마지막 빈 셀 사용
    cap=CAP[timn]
    free=[i for i in range(cap) if i not in used]
    blank=free.pop();nb=free.pop()      # 12px 공백, 6px 공백
    assert len(need)<=len(free),(n,'글자수',len(need),len(free))
    E=dict(num)
    for c,i in zip(sorted(need,key=lambda c:-need[c]),free): E[c]=i
    E[' ']=nb;E['　']=blank
    E['\n']=0x8000
    enc=lambda s:b''.join(struct.pack('<H',E[c]) for c in s)+b'\xff\xff'
    # 풀: 번역 대상 문자열 구간들
    R=[]
    for o,(t,q) in sorted(S.items()):
        if o not in new: continue
        e=(q+3)&~3
        if R and o<=R[-1][1]+2: R[-1][1]=max(R[-1][1],e)
        else: R.append([o,e])
    tot=sum(b-a for a,b in R);place={};use=0
    for o in sorted(new,key=lambda o:-len(new[o])):
        b=enc(new[o]);L=(len(b)+3)&~3
        if b in place: a=place[b]
        else:
            f=next((f for f in R if f[1]-f[0]>=L),None);assert f,(n,'공간',tot,new[o])
            a=f[0];f[0]+=L;d[a:a+L]=b.ljust(L,b'\0');place[b]=a;use+=L
        for p in P[o]: struct.pack_into('<I',d,p,mctab.B+a)
    base=min(a for a,b in R)&~3 if NL else 0
    pl={}
    R.sort(key=lambda f:f[0]-f[1])
    for p,ic,raw,t,k in NL:
        if k not in pl:
            b=enc(k);L=(len(b)+3)&~3
            f=next(f for f in reversed(R) if f[1]-f[0]>=L and f[0]-base<65000)
            pl[k]=f[0];d[f[0]:f[0]+L]=b.ljust(L,bytes(1));f[0]+=L
        v=(pl[k]-base)>>2; assert 0<=v<16384 and (pl[k]-base)&3==0
        q=p+(1 if ic else 0);e=q
        while e<q+29 and (e<q+len(raw) or d[e]==0): e+=1
        w=min(max(3,round(sum(.5 if c in ' :,' else 1 for c in k)*1.5)),e-q-1)
        assert w>=3,(hex(p),k)
        d[q:e]=(bytes([1,(v>>7)+1,(v&127)+1])+bytes([0x20])*(w-3)).ljust(e-q,bytes(1))
    labels(n,d,LB,E,R,base)
    if n=='MC_SYSTM':     # ENDING NO 01 GET! (ASCII→8x8 변환표의 소문자 a~d 칸을 엔딩획득 타일로)
        for p,b in ((0x14,b'ab NO %02d+ cd!'),(0x2c,b'ab NO %02d cd!')):
            assert d[p:p+6]==b'ENDING';d[p:p+20]=b.ljust(20,bytes(1))
        assert d[0x163c+0x41]==0xf1;d[0x163c+0x41:0x163c+0x45]=bytes([0xe6,0xe8,0xea,0xec])
    if n=='OMAKE':        # 도장: 세 글자 이름(36px)과 두 자리 레벨이 겹치지 않게 6px 오른쪽
        o=0x800bb0d8-mctab.B;assert struct.unpack_from('<I',d,o)[0] in(0x02a02021,0x02a02025),hex(struct.unpack_from('<I',d,o)[0])
        struct.pack_into('<I',d,o,0x26a40006)
    if n=='MC_READ':      # 액티브/웨이트(36px)를 원본 ACTIVE(48px)의 가운데로
        assert d[0x2d0c:0x2d10]==bytes.fromhex('6b000424');d[0x2d0c]=0x71
    # 폰트
    po=64 if timn!='OMK_MES' else 96
    stride=128 if timn!='OMK_MES' else 256
    def cell(i):
        x=(i%21)*12;y=(i//21)*12
        if timn=='OMK_MES' and i>=441: i-=441;x=256+(i%21)*12;y=(i//21)*12
        return x,y
    body,sh=COL[timn]
    inv={i:c for c,i in E.items() if i!=0x8000}
    for i in range(cap):
        if i in used: continue
        c=inv.get(i);g=gly(c) if c and c not in ' 　' else [[0]*12]*12
        X,Y=cell(i)
        for y in range(12):
            for x in range(12):
                p=po+(Y+y)*stride+(X+x)//2
                if p>=len(tim): continue
                v=(0,sh,body)[g[y][x]]
                tim[p]=(tim[p]&0x0f)|v<<4 if (X+x)&1 else (tim[p]&0xf0)|v
    if log: print(n,'문자열',len(new),'미번역',len(miss),list(miss)[:6],'글자',len(need),'/',len(free),'공간',use,'/',tot)
    return bytes(d),timn,bytes(tim)
def colors():
    C={}
    for t in CAP:
        d=open('work/ext/IMAI/%s.TIM'%t,'rb').read()
        po=64 if t!='OMK_MES' else 96
        import collections
        c=collections.Counter()
        for b in d[po:po+128*36]: c[b&15]+=1;c[b>>4]+=1
        C[t]=c.most_common(6)
    return C
COL={t:(3,1) for t in CAP}
def f8win():
    import codec
    f=ImageFont.truetype('work/fonts/Galmuri7.ttf',8)
    d=bytearray(open('work/ext/IMAI/F8_WIN.TIM','rb').read())
    def px(x,y,v):
        p=1056+y*128+x//2; d[p]=(d[p]&15)|v<<4 if x&1 else (d[p]&0xf0)|v
    def text(t,X,Y,w,h,bg,body,sh,ox=0,oy=0):
        im=Image.new('L',(w,h+2));ImageDraw.Draw(im).text((ox,oy),t,font=f,fill=255)
        b=[[im.getpixel((x,y))>127 for x in range(w)] for y in range(h)]
        for y in range(h):
            for x in range(w):
                s_=(x and b[y][x-1]) or (y and b[y-1][x])
                px(X+x,Y+y,body if b[y][x] else sh if s_ else bg)
    for c in codec.S1:
        k=codec.E[c][0]; text(c,(k&15)*8,(k>>4)*8,8,8,0,3,1,oy=-1)
    for k,c in zip((0xe6,0xe8,0xea,0xec),'엔딩획득'): text(c,(k&15)*8,(k>>4)*8,8,8,0,3,1,oy=-1)
    import pix
    def box(t,f,X,Y,w,h,bg,body,sh,iw,iy,mx=3):
        m,s=pix.shadow(pix.line(t,f,iw,1,mx))
        for y in range(h):
            for x in range(w):
                i,j=y-iy,x-(w-iw)//2;k=0<=i<m.shape[0] and 0<=j<m.shape[1]
                px(X+x,Y+y,body if k and m[i,j] else sh if k and s[i,j] else bg)
    for x in (179,211): box('슬롯','7',x,152,20,8,4,3,5,18,0,2)         # 원본 スロット 20x8
    for x in (16,72): box('이동','9',x,181,24,11,0,3,1,22,1)          # 원본 いどう 22x10
    box('샘플','11b',112,168,48,12,0,5,8,44,0,3)                      # 원본 SAMPLE 48x12
    return bytes(d)
def install(write_at,FL):
    write_at(FL['/IMAI/F8_WIN.TIM'][0],0,f8win()) if '/IMAI/F8_WIN.TIM' in FL else 0
    tr=load('work/tr/mc_in.txt','work/tr/mc_out.txt')
    for n in('MC_READ','MC_WRITE','MC_SYSTM','SYSDEMO'):
        d,t,tim=run(n,tr)
        write_at(FL['/GAME2/%s.BIN'%n][0],0,d);write_at(FL['/IMAI/%s.TIM'%t][0],0,tim)
    if os.path.exists('work/tr/om_out_A.txt') and os.path.exists('work/tr/om_out_B.txt'):
        for x in 'AB': tr.update(load('work/tr/om_in_%s.txt'%x,'work/tr/om_out_%s.txt'%x))
        d,t,tim=run('OMAKE',tr)
        write_at(FL['/GAME2/OMAKE.BIN'][0],0,d);write_at(FL['/IMAI/OMK_MES.TIM'][0],0,tim)
if __name__=='__main__': install(lambda *a:None,{k:(0,0) for k in ['/GAME2/%s.BIN'%n for n in mctab.F]+['/IMAI/%s.TIM'%t for t in CAP]})
