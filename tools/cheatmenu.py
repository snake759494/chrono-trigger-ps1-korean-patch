"""게임 안 치트 메뉴.
- EXE 안 쓰는 함수 0x8003A500(45명령)에 트램펄린 3개:
  A 부팅 때 DUMMY2.DAT 첫 3섹터를 임시 0x801C0000에 읽어 엔진 5KB를 0x80033100~0x800344FF로 복사 (0x80036258의 jal을 가로챔)
  C VSync(0x80052230) 진입마다 vhook(): tick()으로 켜진 치트의 GameShark 코드표 적용(프레임당 1번), 필드(오버레이 4)·대화창 닫힘에서 SELECT를 누르면 메뉴
- 엔진 끝 워드 0x800344FC=MAGIC 이 있어야 C가 엔진을 부른다(읽기 전엔 건너뜀).
- 상태 0x800330E0: +0 켜짐 비트(u16) +2 커서 +4 메뉴 중 +5 SELECT 눌림 +6 이전 패드. 0x800330F0 달리기 토글 상태, 0x800330F8 전투 배속 카운터.
- 전투 배속(마지막 비트)은 코드표 대신 엔진 안 bstub로 처리(0x80109580의 jal을 바꿈, 끄면 바로 원래 속도).
"""
import sys,os,re,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from engine import asm
from PIL import Image,ImageDraw,ImageFont

BASE=0x80033100;SIZE=0x1400;TMP=0x801C0000;MAGIC=0x5A5A;V=0x800330E0
DEAD=0x8003A500;DEADN=45
EXE_OFF=lambda a:0x800+a-0x80034500
X0,Y0,W,H,TOP,RH=16,5,224,200,4,14
NAMES=['전투 중 HP 999 고정','전투 중 MP 99 고정','돈 9999999G','전투 후 레벨 대폭 상승','모든 동료 능력치 최대',
 '모든 동료 기술 습득','회복약·캡슐 8종 99개','전투 2배속']
TITLE='치트 메뉴';FOOT='○ 켜기/끄기    × 닫기';ON,OFF='켬','끔';CUR='▶'
C=dict(BG=0x2462,BORDER=0x6A94,TEXT=0x7FFF,SEL=0x239F,ON=0x2BEA,OFF=0x4210,TITLE=0x7F90,FOOT=0x5AD6)
JAL=lambda t:0x0c000000|(t>>2&0x3ffffff)

def gs_lines(path):
    s=open(path,encoding='utf8').read()
    B=re.findall(r'\[(.*?)\]\nType = Gameshark\nActivation = EndFrame\n(.*?)(?:\n\n|\n?$)',s,re.S)
    R=[]
    for n,c in B:
        L=[(int(x[:2],16),int(x[2:8],16),int(x[9:13],16)) for x in c.strip().split('\n')]
        # (D00A1F50 v, 쓰기) 쌍은 끝으로 모아 "오버레이!=v면 나머지 건너뜀"(01) 한 줄로
        k=[i for i in range(0,len(L)-1) if L[i][:2]==(0xD0,0x0A1F50)]
        vs={L[i][2] for i in k}
        if len(vs)==1 and len(k)>1 and all(L[i+1][0] in(0x80,0x30) for i in k):
            ks=set(k)|{i+1 for i in k}
            L=[L[i] for i in range(len(L)) if i not in ks]+[(0x01,0x0A1F50,vs.pop())]+[L[i+1] for i in k]
        R.append(L)
    return R

def glyphs(texts):
    f=ImageFont.truetype(os.path.join(os.path.dirname(__file__),'..','work','fonts','Galmuri11.ttf'),12)
    chars=sorted(set(''.join(texts)));G={};data=bytearray()
    for i,ch in enumerate(chars):
        im=Image.new('1',(16,16));ImageDraw.Draw(im).text((0,0),ch,font=f,fill=1)
        w=int(round(f.getlength(ch))) if ch!=' ' else 4
        w=min(w,12);bb=im.getbbox()
        assert bb is None or (bb[3]<=12 and bb[2]<=w+1),(ch,bb,w)
        rows=[sum(0x8000>>x for x in range(w) if im.getpixel((x,y))) for y in range(12)]
        data+=bytes([w,0])+struct.pack('<12H',*rows);G[ch]=i+1
    return G,bytes(data)

def LA(r,a): return 'lui $%s,0x%x\nori $%s,$%s,0x%x'%(r,a>>16&0xffff,r,r,a&0xffff)

def src(D):
    c=C;NC=len(NAMES)-1
    return f'''
tick:
{LA('t9',V)}
lhu $t8,0($t9)
{LA('t7',D['CTAB'])}
move $t6,$zero
tk_loop:
srlv $t0,$t8,$t6
andi $t0,$t0,1
beqz $t0,tk_next
sll $t1,$t6,2
addu $t1,$t1,$t7
lhu $t2,0($t1)
lhu $t3,2($t1)
{LA('t4',D['LINES'])}
addu $t4,$t4,$t2
move $t5,$zero
ln_loop:
beqz $t3,tk_next
nop
addiu $t3,$t3,-1
lbu $a0,0($t4)
lbu $a1,1($t4)
lhu $a2,2($t4)
lhu $a3,4($t4)
addiu $t4,$t4,6
bnez $t5,ln_loop
move $t5,$zero
sll $a1,$a1,16
or $a1,$a1,$a2
lui $v0,0x8000
or $a1,$a1,$v0
addiu $v0,$zero,0x80
bne $a0,$v0,n1
addiu $v0,$zero,0x30
j ln_loop
sh $a3,0($a1)
n1:
bne $a0,$v0,n2
addiu $v0,$zero,0x10
j ln_loop
sb $a3,0($a1)
n2:
bne $a0,$v0,n3
addiu $v0,$zero,0xD0
lhu $v1,0($a1)
nop
addu $v1,$v1,$a3
j ln_loop
sh $v1,0($a1)
n3:
bne $a0,$v0,n4
addiu $v0,$zero,0xD1
lhu $v1,0($a1)
nop
xor $v1,$v1,$a3
j ln_loop
sltu $t5,$zero,$v1
n4:
bne $a0,$v0,n5
addiu $v0,$zero,0xE0
lhu $v1,0($a1)
nop
xor $v1,$v1,$a3
j ln_loop
sltiu $t5,$v1,1
n5:
bne $a0,$v0,n6
addiu $v0,$zero,1
lbu $v1,0($a1)
nop
andi $a3,$a3,0xff
xor $v1,$v1,$a3
j ln_loop
sltu $t5,$zero,$v1
n6:
bne $a0,$v0,ln_loop
nop
lw $v1,0($a1)
nop
beq $v1,$a3,ln_loop
nop
tk_next:
addiu $t6,$t6,1
slti $t0,$t6,{NC}
bnez $t0,tk_loop
nop
andi $t0,$t8,0x80
beqz $t0,tk_ret
nop
{LA('a0',0x800A1F50)}
lw $v0,0($a0)
addiu $v1,$zero,7
bne $v0,$v1,tk_ret
nop
{LA('a1',0x80109580)}
lw $v0,0($a1)
{LA('v1',JAL(0x800e6374))}
bne $v0,$v1,tk_ret
nop
{LA('v1',JAL(D['bstub']))}
sw $v1,0($a1)
tk_ret:
jr $ra
nop

bstub:
{LA('t0',V)}
lhu $t1,0($t0)
lbu $t2,0x18($t0)
andi $t3,$t1,0x80
addiu $t4,$zero,3
beqz $t3,b1
nop
addiu $t4,$zero,5
b1:
andi $t3,$t1,0x80
beqz $t3,b_draw
addiu $t2,$t2,1
slt $t3,$t2,$t4
bnez $t3,b2
nop
move $t2,$zero
b2:
sb $t2,0x18($t0)
slti $t3,$t2,2
beqz $t3,b_skip
nop
b_draw:
j 0x800e6374
nop
b_skip:
jr $ra
nop

vhook:
addiu $sp,$sp,-8
sw $ra,0($sp)
jal tick
nop
lw $ra,0($sp)
addiu $sp,$sp,8
{LA('t0',V)}
lbu $t1,4($t0)
nop
bnez $t1,vh_ret
nop
{LA('t2',0x800A1F50)}
lw $t3,0($t2)
{LA('t2',0x80032218)}
lhu $t4,0($t2)
lbu $t5,5($t0)
andi $t4,$t4,0x2000
sltu $t4,$zero,$t4
sb $t4,5($t0)
beqz $t4,vh_ret
nop
bnez $t5,vh_ret
nop
addiu $t6,$zero,8
beq $t3,$t6,vh_go
addiu $t6,$zero,4
bne $t3,$t6,vh_ret
nop
{LA('t2',0x8002E129)}
lbu $t3,0($t2)
nop
bnez $t3,vh_ret
nop
vh_go:
j menu
nop
vh_ret:
jr $ra
nop

menu:
addiu $sp,$sp,-0x40
sw $ra,0x3C($sp)
sw $s0,0x20($sp)
sw $s1,0x24($sp)
sw $s2,0x28($sp)
sw $s3,0x2C($sp)
{LA('s0',V)}
addiu $t0,$zero,1
sb $t0,4($s0)
m_wait:
lui $t0,0x8006
lw $t0,0x48a8($t0)
nop
andi $t0,$t0,8
beqz $t0,m_go
nop
jal 0x80052230
move $a0,$zero
j m_wait
nop
m_go:
jal 0x80053f8c
move $a0,$zero
{LA('t0',0x80032218)}
lhu $t1,0($t0)
nop
sh $t1,6($s0)
jal draw
nop
m_loop:
jal 0x80052230
move $a0,$zero
jal 0x80038a28
nop
{LA('t0',0x80032218)}
lhu $s1,0($t0)
lhu $t1,6($s0)
sh $s1,6($s0)
nor $t1,$t1,$zero
and $s2,$s1,$t1
lbu $s3,2($s0)
andi $t0,$s2,0xA000
bnez $t0,m_exit
nop
andi $t0,$s2,0x0800
beqz $t0,m1
nop
addiu $s3,$s3,{len(NAMES)-1}
m1:
andi $t0,$s2,0x0400
beqz $t0,m2
nop
addiu $s3,$s3,1
m2:
slti $t0,$s3,{len(NAMES)}
bnez $t0,m3
nop
addiu $s3,$s3,-{len(NAMES)}
m3:
sb $s3,2($s0)
andi $t0,$s2,0x0080
beqz $t0,m4
nop
lhu $t1,0($s0)
addiu $t2,$zero,1
sllv $t2,$t2,$s3
and $t3,$t1,$t2
xor $t1,$t1,$t2
bnez $t3,m5
nop
andi $t4,$t2,0x0
beqz $t4,m6
nop
andi $t1,$t1,0xFC7F
or $t1,$t1,$t2
m6:
andi $t4,$t2,0x0
beqz $t4,m5
nop
andi $t1,$t1,0xF3FF
or $t1,$t1,$t2
m5:
sh $t1,0($s0)
m4:
andi $t0,$s2,0x0C80
beqz $t0,m_loop
nop
jal draw
nop
j m_loop
nop
m_exit:
jal 0x80052230
move $a0,$zero
jal 0x80038a28
nop
{LA('t0',0x80032218)}
lhu $t1,0($t0)
nop
bnez $t1,m_exit
nop
sb $zero,4($s0)
addiu $t0,$zero,1
sb $t0,5($s0)
lw $ra,0x3C($sp)
lw $s0,0x20($sp)
lw $s1,0x24($sp)
lw $s2,0x28($sp)
lw $s3,0x2C($sp)
jr $ra
addiu $sp,$sp,0x40

draw:
addiu $sp,$sp,-0x240
sw $ra,0x23C($sp)
sw $s0,0x218($sp)
sw $s1,0x21C($sp)
sw $s2,0x220($sp)
sw $s3,0x224($sp)
sw $s4,0x228($sp)
sw $s5,0x22C($sp)
sw $s7,0x234($sp)
{LA('s7',V)}
move $s0,$zero
d_buf:
move $s1,$zero
d_line:
addiu $t0,$sp,0x10
addiu $t1,$zero,{W}
ori $t2,$zero,{c['BG']}
beqz $s1,d_bord
nop
addiu $t3,$zero,{H-1}
bne $s1,$t3,d_fill
nop
d_bord:
ori $t2,$zero,{c['BORDER']}
d_fill:
sh $t2,0($t0)
addiu $t1,$t1,-1
bnez $t1,d_fill
addiu $t0,$t0,2
ori $t2,$zero,{c['BORDER']}
sh $t2,0x10($sp)
sh $t2,{0x10+2*(W-1)}($sp)
addiu $t0,$s1,-{TOP}
bltz $t0,d_load
nop
addiu $t1,$zero,{RH}
.word 0x0109001a
mflo $s2
mfhi $s3
addiu $s3,$s3,-1
bltz $s3,d_load
nop
slti $t0,$s3,12
beqz $t0,d_load
nop
bnez $s2,d_r1
nop
{LA('a0',D['S_TITLE'])}
addiu $a1,$zero,{(W-D['w_TITLE'])//2}
jal dstr
ori $a2,$zero,{c['TITLE']}
j d_load
nop
d_r1:
slti $t0,$s2,{len(NAMES)+1}
beqz $t0,d_foot
nop
addiu $s4,$s2,-1
lbu $t0,2($s7)
ori $s5,$zero,{c['TEXT']}
bne $t0,$s4,d_r2
nop
ori $s5,$zero,{c['SEL']}
{LA('a0',D['S_CUR'])}
addiu $a1,$zero,5
jal dstr
move $a2,$s5
d_r2:
{LA('t0',D['LABTAB'])}
sll $t1,$s4,1
addu $t0,$t0,$t1
lhu $t1,0($t0)
{LA('a0',D['STRS'])}
addu $a0,$a0,$t1
addiu $a1,$zero,18
jal dstr
move $a2,$s5
lhu $t0,0($s7)
nop
srlv $t0,$t0,$s4
andi $t0,$t0,1
{LA('a0',D['S_OFF'])}
ori $a2,$zero,{c['OFF']}
beqz $t0,d_r3
nop
{LA('a0',D['S_ON'])}
ori $a2,$zero,{c['ON']}
d_r3:
jal dstr
addiu $a1,$zero,{W-22}
j d_load
nop
d_foot:
addiu $t0,$zero,13
bne $s2,$t0,d_load
nop
{LA('a0',D['S_FOOT'])}
addiu $a1,$zero,{(W-D['w_FOOT'])//2}
jal dstr
ori $a2,$zero,{c['FOOT']}
d_load:
lui $t9,0x1f80
dl_w:
lw $t0,0x10a8($t9)
nop
srl $t0,$t0,24
andi $t0,$t0,1
bnez $t0,dl_w
nop
dl_w2:
lw $t0,0x1814($t9)
nop
srl $t0,$t0,26
andi $t0,$t0,1
beqz $t0,dl_w2
nop
lui $t0,0x0100
sw $t0,0x1810($t9)
lui $t0,0xA000
sw $t0,0x1810($t9)
sll $t1,$s0,8
addu $t1,$t1,$s1
addiu $t1,$t1,{Y0}
sll $t1,$t1,16
ori $t1,$t1,{X0}
sw $t1,0x1810($t9)
lui $t0,1
ori $t0,$t0,{W}
sw $t0,0x1810($t9)
addiu $t1,$sp,0x10
addiu $t2,$zero,{W//2}
dl_c:
lw $t0,0($t1)
addiu $t1,$t1,4
addiu $t2,$t2,-1
bnez $t2,dl_c
sw $t0,0x1810($t9)
addiu $s1,$s1,1
slti $t0,$s1,{H}
bnez $t0,d_line
nop
addiu $s0,$s0,1
slti $t0,$s0,2
bnez $t0,d_buf
nop
lw $ra,0x23C($sp)
lw $s0,0x218($sp)
lw $s1,0x21C($sp)
lw $s2,0x220($sp)
lw $s3,0x224($sp)
lw $s4,0x228($sp)
lw $s5,0x22C($sp)
lw $s7,0x234($sp)
jr $ra
addiu $sp,$sp,0x240

dstr:
{LA('t9',D['GLY'])}
ds_loop:
lbu $t0,0($a0)
addiu $a0,$a0,1
beqz $t0,ds_ret
addiu $t0,$t0,-1
addiu $t1,$zero,26
mult $t0,$t1
mflo $t1
addu $t1,$t1,$t9
lbu $t2,0($t1)
sll $t3,$s3,1
addu $t3,$t3,$t1
lhu $t3,2($t3)
sll $t4,$a1,1
addu $t4,$t4,$sp
addiu $t4,$t4,0x10
ori $t5,$zero,0x8000
move $t6,$t2
ds_px:
beqz $t6,ds_adv
nop
and $t7,$t3,$t5
beqz $t7,ds_n
nop
sh $a2,0($t4)
ds_n:
srl $t5,$t5,1
addiu $t4,$t4,2
j ds_px
addiu $t6,$t6,-1
ds_adv:
j ds_loop
addu $a1,$a1,$t2
ds_ret:
jr $ra
nop
'''

def blob(cht):
    G,gd=glyphs(NAMES+[TITLE,FOOT,ON,OFF,CUR])
    enc=lambda s:bytes(G[c] for c in s)+b'\0'
    wid=lambda s:sum(gd[(G[c]-1)*26] for c in s)
    L=gs_lines(cht)[:len(NAMES)-1]
    lines=bytearray();ctab=bytearray()
    for cl in L:
        ctab+=struct.pack('<HH',len(lines),len(cl))
        for t,a,v in cl:
            assert t in(0x80,0x30,0x10,0xD0,0xD1,0xE0,0x01) and (t in(0x30,0xE0) or a%(4 if t==1 else 2)==0),(hex(t),hex(a))
            lines+=bytes([t,a>>16&0xff])+struct.pack('<HH',a&0xffff,v)
    strs=bytearray();lab=bytearray()
    for n in NAMES: lab+=struct.pack('<H',len(strs));strs+=enc(n)
    D={k:0 for k in('CTAB','LINES','bstub','S_TITLE','S_CUR','LABTAB','STRS','S_OFF','S_ON','S_FOOT','GLY')}
    D['w_TITLE']=wid(TITLE);D['w_FOOT']=wid(FOOT)
    for n in NAMES: assert 18+wid(n)<=W-26,(n,wid(n))
    for _ in range(2):
        code,lab_=asm(src(D),BASE)
        p=BASE+len(code);parts=[]
        def put(k,b,al=2):
            nonlocal p
            p=(p+al-1)//al*al;D[k]=p;parts.append((p,bytes(b)));p+=len(b)
        put('CTAB',ctab);put('LINES',lines);put('LABTAB',lab);put('STRS',strs)
        put('S_TITLE',enc(TITLE));put('S_FOOT',enc(FOOT));put('S_ON',enc(ON));put('S_OFF',enc(OFF));put('S_CUR',enc(CUR))
        put('GLY',gd);D['bstub']=lab_['bstub']
    out=bytearray(SIZE);out[:len(code)]=code
    for a,b in parts: out[a-BASE:a-BASE+len(b)]=b
    assert p<=BASE+SIZE-4,('엔진 크기 초과',hex(p-BASE))
    struct.pack_into('<I',out,SIZE-4,MAGIC)
    return bytes(out),lab_,p-BASE

def tramps(lab,off):
    """off: ROM.BIN 시작에서 엔진까지 섹터 수"""
    s=f'''
ta:
addiu $sp,$sp,-0x20
sw $ra,0x18($sp)
lui $a0,0x8006
addiu $a0,$a0,-0x5180
lui $a1,0x{TMP>>16:x}
addiu $a2,$zero,{(SIZE+2047)//2048}
{LA('a3',off)}
addiu $t0,$zero,1
jal 0x8003b784
sw $t0,0x10($sp)
lui $t0,0x{TMP>>16:x}
{LA('t1',BASE)}
{LA('t2',BASE+SIZE)}
cp:
lw $t3,0($t0)
addiu $t0,$t0,4
addiu $t1,$t1,4
bne $t1,$t2,cp
sw $t3,-4($t1)
jal 0x8003793c
nop
lw $ra,0x18($sp)
nop
jr $ra
addiu $sp,$sp,0x20
tc:
lui $t0,0x{(BASE+SIZE-4)>>16:x}
lw $t1,0x{(BASE+SIZE-4)&0xffff:x}($t0)
addiu $t2,$zero,0x{MAGIC:x}
bne $t1,$t2,tc_out
nop
addiu $sp,$sp,-0x18
sw $ra,0x10($sp)
sw $a0,0x14($sp)
jal 0x{lab['vhook']:x}
nop
lw $ra,0x10($sp)
lw $a0,0x14($sp)
addiu $sp,$sp,0x18
tc_out:
lui $v0,0x8006
j 0x80052238
lw $v0,-0x3890($v0)
'''
    code,l=asm(s,DEAD)
    assert len(code)<=DEADN*4,('트램펄린 초과',len(code)//4)
    P=[(DEAD,code),(0x80036258,struct.pack('<I',JAL(l['ta']))),
       (0x80052230,struct.pack('<II',0x08000000|(l['tc']>>2&0x3ffffff),0))]
    return P

ORIG={0x80036258:JAL(0x8003793c),0x80052230:0x3c028006}

def apply(write_at,FL,cht='DuckStation_치트.cht'):
    b,lab,used=blob(cht)
    rom=FL['/ROM.BIN'][0];dl=FL['/DUMMY2.DAT'][0]
    write_at(dl,0,b)
    exe=open('work/ext/SLPS_024.30','rb').read()
    assert exe[EXE_OFF(DEAD):EXE_OFF(DEAD)+4]==bytes.fromhex('e0ffbd27'),'EXE 빈 함수 자리 확인 실패'
    for a,w in ORIG.items(): assert struct.unpack_from('<I',exe,EXE_OFF(a))[0]==w,hex(a)
    for a,c in tramps(lab,dl-rom): write_at(FL['/SLPS_024.30'][0],EXE_OFF(a),c)
    print('치트 메뉴 엔진',hex(used),'/',hex(SIZE))

if __name__=='__main__':
    b,lab,used=blob(sys.argv[1] if len(sys.argv)>1 else 'DuckStation_치트.cht')
    print(hex(used),{k:hex(v) for k,v in lab.items() if k in('tick','vhook','bstub','menu','draw')})
