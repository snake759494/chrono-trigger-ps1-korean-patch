"""오버레이 코드 패치 + 폰트영역 동굴 코드"""
import sys,os,struct,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import codec
from keystone import *
ks=Ks(KS_ARCH_MIPS,KS_MODE_MIPS32+KS_MODE_LITTLE_ENDIAN)
OB=0x800a1f50
FB={'KOK':0x80137000,'MENU':0x80172060,'KAZ':0x801c2060,'BTL':0x80157f50}
FOFF={'KOK':0x14000,'MENU':0x62060,'KAZ':0x92060,'BTL':0x2f64}
DATA={'KOK':'KOK_1','MENU':'MENU_2','BTL':'BTL_1','KAZ':'KAZ_1'}
RSZ=27648; CODESZ=0xC00
ADVW=0x80033000            # 글자 진행폭 임시
Z=0x8009c200               # 상시 빈 RAM (0x4200)
def hi(a): return ((a+0x8000)>>16)&0xffff
def lo(a): return ((a&0xffff)^0x8000)-0x8000
def la(r,a): return 'lui %s,0x%x\naddiu %s,%s,%d\n'%(r,hi(a),r,r,lo(a))
def asm(src,addr):
    """keystone 전역 라벨 → 직접 2패스 (지연슬롯 수동)"""
    L=[];lab={};a=addr
    for ln in src.split('\n'):
        ln=ln.split('#')[0].strip()
        if not ln: continue
        m=re.fullmatch(r'(\w+):',ln)
        if m:
            assert m[1] not in lab,m[1]
            lab[m[1]]=a;continue
        if L:
            q=re.match(r'(lw|lh|lhu|lb|lbu)\s+\$?(\w+)',L[-1][1])
            pv=L[-2][1] if len(L)>1 else ''
            if q and not re.match(r'(j|jal|jr|jalr|b\w*)(\s|$)',pv) and re.search(r'(?<!\w)%s(?!\w)'%q[2],ln.split(None,1)[1] if ' ' in ln else ''):
                for k in [k for k in lab if lab[k]==a]: lab[k]=a+4   # 라벨이 바로 앞이면 이동
                L.append((a,'nop'));a+=4
        L.append((a,ln));a+=4
    # 지연슬롯의 로드는 다음(점프한 곳·이어지는 곳) 첫 명령에서 아직 못 쓴다 (실기)
    at={a:ln for a,ln in L}
    for a,ln in L:
        m=re.match(r'(j|jal|b\w*)\s+(?:.*,)?\s*(\w+)$',ln);q=re.match(r'(lw|lh|lhu|lb|lbu)\s+\$?(\w+)',at.get(a+4,''))
        if not m or not q: continue
        for b in {lab.get(m[2])}|(set() if m[1] in('j','jal','b') else {a+8}):
            y=at.get(b,'')
            z=y.split(None,1)[1] if ' ' in y else ''
            if y[:1]!='s' or y[:2] in('sl','sr','su'): z=z.split(',',1)[1] if ',' in z and y[0]!='b' else z
            if re.search(r'(?<!\w)%s(?!\w)'%q[2],z): print('로드지연!',hex(a),ln,'|',at[a+4],'|',hex(b),y)
    out=bytearray()
    for a,ln in L:
        ln=re.sub(r'\b(\w+)$',lambda m:hex(lab[m[1]]) if m[1] in lab else m[1],ln)
        ln=re.sub(r'\$?\b(zero|at|v[01]|a[0-3]|t[0-9]|s[0-7]|k[01]|gp|sp|fp|ra)\b',r'$\1',ln)
        if ln.startswith('.word'): out+=struct.pack('<I',int(ln.split()[1],0));continue
        m=re.match(r'(\w+)\s*(.*)',ln);op=m[1]
        if op in('j','jal'):
            w=(2 if op=='j' else 3)<<26|(int(m[2],16)>>2&0x3ffffff)
        elif op[0]=='b' and op in('beq','bne','beqz','bnez','blez','bgtz','bltz','bgez','b'):
            ar=[x.strip() for x in m[2].split(',')];t=int(ar[-1],16);o=(t-a-4)>>2
            rn=lambda r:['zero','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','fp','ra'].index(r.lstrip('$'))
            o&=0xffff
            if op=='b': w=4<<26|o
            elif op=='beq': w=4<<26|rn(ar[0])<<21|rn(ar[1])<<16|o
            elif op=='bne': w=5<<26|rn(ar[0])<<21|rn(ar[1])<<16|o
            elif op=='beqz': w=4<<26|rn(ar[0])<<21|o
            elif op=='bnez': w=5<<26|rn(ar[0])<<21|o
            elif op=='blez': w=6<<26|rn(ar[0])<<21|o
            elif op=='bgtz': w=7<<26|rn(ar[0])<<21|o
            elif op=='bltz': w=1<<26|rn(ar[0])<<21|o
            elif op=='bgez': w=1<<26|rn(ar[0])<<21|1<<16|o
        elif op=='nop': w=0
        elif op=='move':
            x=[y.strip() for y in m[2].split(',')]; e,_=ks.asm('addu %s,%s,$zero'%(x[0],x[1])); w=int.from_bytes(bytes(e[:4]),'little')
        else:
            try: e,_=ks.asm(ln)
            except KsError as ex: raise SystemExit('asm error: %s %s'%(ln,ex))
            assert len(e)==4 or bytes(e[4:])==b'\0'*(len(e)-4),(ln,bytes(e).hex())
            w=int.from_bytes(bytes(e[:4]),'little')
        out+=struct.pack('<I',w)
    return bytes(out),lab
BASE,OFF,POOL=codec.namepool()
def region(name,extra=''):
    """폰트영역 27648B 생성, 라벨 주소 반환"""
    B=FB[name]
    buf=B+CODESZ-64          # 글리프 버퍼 48B
    offt=B+CODESZ; pool=offt+len(OFF)*2; pool=(pool+3)&~3
    G=(pool+len(POOL)+3)&~3
    cat=buf-16
    src=f'''
expand:                       # 대사 글리프: 0x8002e235 → 버퍼
{la('t9',0x8002e200)}
lbu t0,0x35(t9)
lbu t1,0x36(t9)
slti t2,t1,0x40
bnez t2,ex1
addiu t0,t0,-0x48
addiu t1,t1,-0x3f
sll t1,t1,8
addu t0,t0,t1
ex1:
bgez t0,ex2
nop
addiu t0,zero,0xb7            # 공백
ex2:
sll t0,t0,4
{la('t8',G)}
addu t8,t8,t0
lbu t0,15(t8)
{la('t1',ADVW)}
andi t0,t0,15
sb t0,0(t1)
{la('a0',buf)}
andi t0,a0,0xffff
sb t0,0x76(t9)
srl t1,t0,8
sb t1,0x77(t9)
addiu t0,t0,24
sb t0,0x79(t9)
srl t1,t0,8
sb t1,0x7a(t9)
addiu t2,zero,0               # y
addiu t3,zero,0               # bitpos
addiu t7,zero,0               # prev
ex3:
slti t4,t2,11
beqz t4,ex4
addiu t5,zero,0
srl t4,t3,3
addu t4,t4,t8
lbu t5,0(t4)
lbu t6,1(t4)
sll t5,t5,8
or t5,t5,t6
lbu t6,2(t4)
sll t5,t5,8
or t5,t5,t6
andi t6,t3,7
addiu t4,zero,13
subu t4,t4,t6
srlv t5,t5,t4
andi t5,t5,0x7ff
sll t5,t5,1
ex4:
srl t4,t5,1
or t4,t4,t7
srl t6,t7,1
or t4,t4,t6                   # 그림자+이전
or t4,t4,t5                   # p0
andi t4,t4,0xfff
srl t6,t4,4
sb t6,0(a0)
srl t6,t5,4
sb t6,1(a0)
andi t4,t4,15
sll t6,t4,4
or t4,t4,t6
sb t4,24(a0)
andi t4,t5,15
sll t6,t4,4
or t4,t4,t6
sb t4,25(a0)
move t7,t5
addiu a0,a0,2
addiu t2,t2,1
slti t4,t2,12
bnez t4,ex3
addiu t3,t3,11
jr ra
nop

namestr:                      # a1=리드(4C~4F) a2=id → v1=문자열([n]..)
addiu a1,a1,-0x4a
sll a1,a1,1
{la('v1',cat)}
addu v1,v1,a1
lh v1,0(v1)
addu v1,v1,a2
sll v1,v1,1
{la('a1',offt)}
addu v1,v1,a1
lhu v1,0(v1)
{la('a1',pool)}
jr ra
addu v1,v1,a1

subhook:                      # a0=&문자. 이름 매크로 확장. v0=1이면 2바이트 리드
lbu v0,0(a0)
addiu t0,v0,-0x4a
sltiu t0,t0,6
beqz t0,sh1
move t8,ra
{la('t9',0x8002e200)}
lbu t1,0x37(t9)
lbu t2,0x38(t9)
lbu t3,0x39(t9)
sll t2,t2,8
sll t3,t3,16
or t1,t1,t2
or t1,t1,t3
lui t2,0x8000
addu t1,t1,t2
lbu a2,0(t1)
jal namestr
move a1,v0
lbu t0,0(v1)
sb t0,0x3a(t9)
lbu v0,1(v1)
sb v0,0(a0)
addiu v1,v1,2
sb v1,0x37(t9)
srl t0,v1,8
sb t0,0x38(t9)
srl t0,v1,16
sb t0,0x39(t9)
sh1:
addiu t0,v0,-0x40
jr t8
sltiu v0,t0,8
'''
    blast=buf-8
    if name=='KOK': src+=f'''
b8load:                       # B8 명령: 필요한 청크가 이미 있으면 생략
b blc
addiu t9,zero,1
bankload:                     # ROM.BIN 청크번호 변환 후 로드
move t9,zero
blc:
lw t0,0x10(sp)
addiu t2,zero,0x37
beq t0,t2,bl2
nop
addiu t2,zero,0x38
beq t0,t2,bl5
addiu t1,zero,8
addiu t2,zero,0x39
beq t0,t2,bl5
addiu t1,zero,9
addiu t2,zero,0x36
beq t0,t2,bl5
addiu t1,zero,9
addiu t2,zero,0x3c
beq t0,t2,bl5
addiu t1,zero,10
addiu t2,zero,0x18
beq t0,t2,bl5
addiu t1,zero,10
addiu t2,zero,0x1e
beq t0,t2,bl5
addiu t1,zero,10
b bl5
move t1,t0
bl2:
lui t3,0x8003                 # F7 뱅크: 377000 이후 표는 청크 0x37에
lbu t3,-0x1ed4(t3)
addiu t1,zero,0x37
sltiu t3,t3,0x70
beqz t3,bl5
nop
addiu t1,zero,7
bl5:
lui t5,{(blast+0x8000)>>16:#x}
addiu t5,t5,{(blast&0xffff)-((blast&0x8000)<<1)}
lui t4,0x8006
addiu t6,t0,0xc0
beqz t9,blgo
lw t3,0x4868(t4)
nop
bne t3,t6,blgo
lw t2,0(t5)
nop
beq t2,t1,blret
nop
blgo:
beqz t9,blg2
sw t1,0(t5)
sw t6,0x4868(t4)
blg2:
sw t1,0x10(sp)
j 0x80036b24
nop
blret:
jr ra
nop
'''
    ctx=dict(G=G,buf=buf,offt=offt,pool=pool,cat=cat,flag=buf-32,B=B,G9=G+(codec.NMENU if name=='MENU' else codec.NBTL)*16)
    if name in EXTRA: src+=EXTRA[name](ctx)
    code,lab=asm(src,B)
    assert len(code)<=CODESZ-96,(name,len(code))
    R=bytearray(RSZ)
    R[0:len(code)]=code
    for i,b in enumerate((BASE[3]+160-64,BASE[0]+160-64,BASE[0]-64,BASE[1]-64,BASE[2]-128,BASE[3]-64)): struct.pack_into('<h',R,cat-B+2*i,b)
    struct.pack_into('<%dH'%len(OFF),R,offt-B,*OFF)
    R[pool-B:pool-B+len(POOL)]=POOL
    import hooks
    global USED
    g=codec.fontdata({'MENU':8,'KAZ':0}.get(name,1))
    if name=='MENU': g=g[:codec.NMENU*16]+codec.small(hooks.ABASE,codec.NLAB-hooks.ABASE)
    if name=='BTL': g=g[:codec.NBTL*16]+codec.small(0,codec.NHUD,True)+bytes(1)
    USED=G-B+len(g);assert G-B+len(g)<=RSZ,(G-B+len(g),RSZ)
    R[G-B:G-B+len(g)]=g
    return bytes(R),lab,len(code)
EXTRA={};TAIL={}
class Ov:
    def __init__(s,n):
        s.n=n;s.d=bytearray(open('work/%s.dec'%(n+'_0' if os.path.exists('work/%s_0.dec'%n) else n),'rb').read())
    def r(s,a): return struct.unpack_from('<I',s.d,a-OB)[0]
    def w(s,a,*v):
        for i,x in enumerate(v): struct.pack_into('<I',s.d,a-OB+4*i,x)
    def a(s,addr,src): c,_=asm(src,addr); s.d[addr-OB:addr-OB+len(c)]=c
    def find(s,pred,start,n):
        for i in range(n):
            if pred(s.r(start+4*i)): return start+4*i
        raise Exception('not found')
jal=lambda t:0x0c000000|(t>>2&0x3ffffff)
jmp=lambda t:0x08000000|(t>>2&0x3ffffff)
GF={'KOK':0x80108d70,'MENU':0x800d700c,'BTL':0x800ddabc,'KAZ':0x800a3eb0}
CMP40={'KOK':0x8010752c,'MENU':0x800d56a0,'BTL':0x800dc26c,'KAZ':0x800a2644}
CMP21={'KOK':0x801075a0,'MENU':0x800d5718,'BTL':0x800dc2e0,'KAZ':0x800a26b8}
def patch_common(o,lab):
    n=o.n;f=GF[n]
    # 1) 글리프 주소 계산 대체
    p=o.find(lambda w:w==jal(0x8003a5b4),f,40)
    q=o.find(lambda w:w==0x34a5e279,p,80)
    o.w(p+8,jal(lab['expand']),0,jmp(q+4),0)
    # 2) 진행폭
    e=o.find(lambda w:w==0x2405000c,q,400)
    o.w(e,0x92250000|((ADVW-0x8002e234)&0xffff))      # lbu a1,off(s1)
    assert o.find(lambda w:w==0x3631e234,e-32,8)
    # 3) 2바이트 리드
    a=CMP40[n]
    k=a if o.r(a)>>16==0x2405 else a+4
    assert o.r(k)==0x24050040,hex(o.r(k)); o.w(k,0x24050048)
    b=CMP21[n]; k2=b if o.r(b)>>16==0x2405 else b+4
    assert o.r(k2)==0x24050021; o.w(k2,0x24050040)
    # 제어 점프표에서 코드1 핸들러
    z=o.find(lambda w:w>>26==4 and w&0xffff,k2,12)       # beqz v0,제어코드
    if n=='MENU':
        o.a(z+8,r'lbu s2,0x10(sp)|addiu s5,zero,1|addiu s4,zero,2|j 0x800d60d0|nop'.replace('|',chr(10)));h=0x800d60d0
    else:
      t=o.find(lambda w:w&0xfc00ffff==0x2c000021,b,100)
      u=o.find(lambda w:w>>26==15,t,6); v=o.r(u+4)
      tab=((o.r(u)&0xffff)<<16)+(((v&0xffff)^0x8000)-0x8000)
      h=struct.unpack_from('<I',o.d,tab+4-OB)[0]
      o.a(z+8,'lbu s1,0x10(sp)\nj 0x%x\nnop'%h)
      # 모르는 코드(0x21~0x3F)를 만나면 제자리걸음하며 멈추므로 글 끝(0)으로 처리. 빈 자리는 안 쓰게 된 사전 코드
      c=o.find(lambda w:w==0x2c620021,z,90); assert o.r(c+4)>>16==0x1040 and o.r(c+8)>>26==15
      f0=struct.unpack_from('<I',o.d,tab-OB)[0]; g=z+0x40
      o.a(g,'move s1,zero\nj 0x%x\nnop'%f0); o.w(c+4,0x10400000|((g-c-8)>>2)&0xffff)
    # 4) 이름 문자열 리더 : CMP 1 / CMP 2 연속부
    W=[o.r(OB+4*i) for i in range(len(o.d)//4)]
    c=0
    for i,w in enumerate(W):
        if w==jal(0x8003b0f4) and W[i+1]==0x24050001 and jal(0x8003b0f4) in W[i+2:i+12] and 0x24050002 in W[i+2:i+12] and 0x3400e237 in [x&0xfc00ffff for x in W[i-6:i]]:
            at=OB+4*i
            b1=next(j for j in range(i+2,i+12) if W[j]>>26==5)      # bnez v0,XBA
            b2=next(j for j in range(b1+1,b1+12) if W[j]>>26==4)    # beqz v0,일반
            T=lambda j:OB+4*j+4+(((W[j]&0xffff)^0x8000)-0x8000)*4
            o.a(at,'jal 0x%x\nnop\nbnez v0,0x%x\nnop\nj 0x%x\nnop'%(lab['subhook'],T(b1),T(b2)));c+=1
    assert c,(n,'reader')
    return dict(reader=c,handler=hex(h))
if __name__=='__main__':
    for n in FB:
        R,lab,l=region(n);o=Ov(n);print(n,'code',l,patch_common(o,lab))
