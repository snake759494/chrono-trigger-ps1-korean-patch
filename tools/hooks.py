"""MENU/BTL 8x8 타일 텍스트 → 12px 한글 렌더 훅 (어셈블리)"""
import engine
from engine import la,Z
import codec
ABASE=43          # 아틀라스 시작 슬롯(숫자 0x73)
def row_code(p):  # t8=글리프, t3=비트위치 → t5=12비트행 (t4,t6 사용)
    return f'''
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
'''
def charslot(tag,end):  # s0=문자열 → t0=글리프슬롯, s0 전진. 0이면 end
    return f'''
lbu t0,0(s0)
beqz t0,{end}
addiu s0,s0,1
addiu t1,t0,-0x40
sltiu t2,t1,8
beqz t2,{tag}a
nop
lbu t2,0(s0)
addiu s0,s0,1
sll t1,t1,8
or t1,t1,t2
b {tag}b
addiu t0,t1,0xb8
{tag}a:
addiu t0,t0,-0x48
{tag}b:
'''
def saveregs(n,regs): return f'addiu sp,sp,-{n}\n'+''.join(f'sw {r},{16+4*i}(sp)\n' for i,r in enumerate(regs))
def loadregs(n,regs): return ''.join(f'lw {r},{16+4*i}(sp)\n' for i,r in enumerate(regs))+f'jr ra\naddiu sp,sp,{n}\n'
MR=['ra','t1','t2','s0','s1','s2','s3','s4','s5','t9','t3','t4']
def menu(c):
    STR=Z+13056;STK=Z+16880-0x60
    return f'''
mh:
{saveregs(96,MR)}
lhu s5,0(v0)
lhu t3,-2(v0)
andi t0,s5,0x3ff
andi t3,t3,0x3ff
addiu t3,t3,-0x4a
sltiu t3,t3,6
bnez t3,mhz
addiu t4,t0,-0x4a
sltiu t4,t4,6
bnez t4,mhm
addiu t4,t0,-0x80
sltiu t4,t4,0x65
beqz t4,mhr
move a0,s5
addiu t3,zero,0               # 앞 글자 수
addiu t5,v0,-2
mh1:
lhu t4,0(t5)
andi t4,t4,0x3ff
addiu t6,t4,-0x80
sltiu t6,t6,0x65
beqz t6,mh2
addiu t5,t5,-2
b mh1
addiu t3,t3,1
mh2:
addiu t4,t4,-0x4a
sltiu t4,t4,6
beqz t4,mh3
nop
beqz t3,mh3
nop
addiu t3,t3,-1
mh3:
sll s4,t3,1                   # dx
sb t0,80(sp)
sb zero,81(sp)
b mhd
addiu s0,sp,80
mhm:
move a1,t0
lhu a2,2(v0)
jal namestr
andi a2,a2,0xff
addiu s0,v1,1
addiu s4,zero,0
mhd:
lw t1,20(sp)
lhu t3,0(s7)
sll t1,t1,3
addu s4,s4,t3
addu s4,s4,t1                 # x
lh t3,2(s7)
lhu t4,0x78(sp)               # 0x18+96
lw t5,0x80(sp)                # 첫 줄 잘림 (0x20+96)
addu t4,t3,t4
subu t4,t4,t5
addiu t4,t4,-1                # 글자 위
lh t5,6(s7)
addu t5,t5,t3                 # 띠 아래
addiu t6,t4,4
slt t6,t6,t5
beqz t6,mhz
nop
move s3,t4
addiu t6,t3,-2                # 띠 밖 2px까지는 자르지 않는다
slt t6,s3,t6
beqz t6,mhk
addiu t7,t4,10
move s3,t3
mhk:
addiu t6,t5,2
slt t6,t6,t7
beqz t6,mhj
nop
move t7,t5
mhj:
subu s1,t7,s3                 # 높이
blez s1,mhz
subu t4,s3,t4                 # v 오프셋
sll t4,t4,8
or s1,s1,t4
{la('t0',c['flag'])}
lbu t1,0(t0)
bnez t1,mhl
addiu t1,zero,1
jal upload
sb t1,0(t0)
mhl:
{charslot('mc','mhz')}
addiu t1,t0,-{ABASE}
bltz t1,mhsp
sltiu t2,t1,441
beqz t2,mhn
addiu t3,zero,21
divu zero,t1,t3
nop
nop
mflo t4
mfhi t5
sll t6,t4,1
addu t4,t4,t6
sll t4,t4,2                   # v
sll t6,t5,1
addu t5,t5,t6
sll t5,t5,2                   # u
srl t6,s1,8
addu t4,t4,t6
sll t4,t4,8
or s2,t4,t5
andi t0,s5,0x1c00
srl t0,t0,9
{la('t1',0x80064c00)}
addu t1,t1,t0
lhu t0,0(t1)
sll t0,t0,16
or s2,s2,t0                   # uv|clut
{la('t2',0x80064880)}
lw t2,0(t2)                   # 프레임
{la('t3',c['flag']+4)}
lhu t4,0(t3)
lhu t5,2(t3)
beq t4,t2,mhq
nop
sh t2,0(t3)
addiu t5,zero,0
mhq:
sltiu t6,t5,230
beqz t6,mhz
addiu t6,t5,1
sh t6,2(t3)
sll t6,t5,3
subu t6,t6,t5
sll t6,t6,2                   # cnt*28
{la('t7',Z)}
addu t6,t6,t7
beqz t2,mhw
nop
addiu t6,t6,6528
mhw:
lui t0,0xe100
ori t0,t0,0x37
sw t0,4(t6)
lui t0,0x6580
ori t0,t0,0x8080
sw t0,8(t6)
andi t0,s4,0xffff
sll t1,s3,16
or t0,t0,t1
sw t0,12(t6)
sw s2,16(t6)
andi t0,s1,0xff
sll t0,t0,16
ori t0,t0,0xc
sw t0,20(t6)
lui t0,0xe100
ori t0,t0,0x24
andi t4,s6,4                 # 두번째 BG는 0x28 페이지
addu t0,t0,t4
sw t0,24(t6)
# OT 연결
{la('t0',0x800df554)}
addu t0,t0,s6
lbu t0,0(t0)
sll t0,t0,2
sll t1,t2,3
addu t1,t1,t2
sll t1,t1,6
addu t1,t1,t2
sll t1,t1,7
addu t0,t0,t1
{la('t1',0x80065090)}
addu t0,t0,t1
lw t1,0(t0)
lui t3,0xff00
and t4,t1,t3
sll t5,t1,8
srl t5,t5,8
lui t3,0x0600
or t5,t5,t3
sw t5,0(t6)
sll t5,t6,8
srl t5,t5,8
or t5,t5,t4
sw t5,0(t0)
mhn:
b mhl
addiu s4,s4,10
mhsp:
b mhl
addiu s4,s4,5
mhz:
addiu a0,zero,0
mhr:
{loadregs(96,MR)}

mcnt:                          # 설명문 전송용 글자 수 = 실제 픽셀 위치/12 (v1=새 위치)
addiu t0,v1,-8                # 줄 시작이 8px
addiu v0,zero,171
multu t0,v0
nop
nop
mflo v0
srl v0,v0,11
jr ra
addiu v0,v0,-1

mbg2:                          # 두번째 BG(스크롤 목록): v0=맵ptr s2=열 t0=사각형 fp=y s4=잘림
{la('t3',STK)}
sw sp,0x44(t3)
move sp,t3
sw ra,0x28(sp)
sw s7,0x2c(sp)
sw s6,0x30(sp)
sw a3,0x34(sp)
sw t0,0x38(sp)
sw t1,0x3c(sp)
sw t2,0x40(sp)
sh fp,0x18(sp)
andi t3,s4,7
sw t3,0x20(sp)
move s7,t0
addiu s6,zero,4
jal mh
move t1,s2
move v0,a0
lw ra,0x28(sp)
lw s7,0x2c(sp)
lw s6,0x30(sp)
lw a3,0x34(sp)
lw t0,0x38(sp)
lw t1,0x3c(sp)
lw t2,0x40(sp)
jr ra
lw sp,0x44(sp)

upload:
addiu sp,sp,-64
sw ra,16(sp)
sw s0,20(sp)
sw s1,24(sp)
sw s2,28(sp)
sw s3,32(sp)
sw s4,36(sp)
addiu s0,zero,0               # 행
{la('s2',c['G9'])}
up0:
{la('s3',STR)}
move t0,s3
addiu t1,zero,384
up1:
sw zero,0(t0)
addiu t1,t1,-1
bnez t1,up1
addiu t0,t0,4
addiu s1,zero,0               # 열
up2:
move t8,s2
addiu t2,zero,0
addiu t3,zero,0
addiu t7,zero,0
move t9,s3
up3:
slti t4,t2,11
beqz t4,up4
addiu t5,zero,0
{row_code('u')}
up4:
srl t4,t5,1
or t4,t4,t7
srl t6,t7,1
or t4,t4,t6
move t7,t5
addiu t0,zero,0               # 픽셀
addiu a0,zero,11
up5:
srlv t1,t5,a0
andi t1,t1,1
beqz t1,up6
srlv t6,t4,a0
b up7
addiu t6,zero,3
up6:
andi t6,t6,1
up7:
srl a1,t0,1
addu a1,a1,t9
andi a2,t0,1
beqz a2,up8
nop
sll t6,t6,4
up8:
lbu a2,0(a1)
or a2,a2,t6
sb a2,0(a1)
addiu t0,t0,1
bgtz a0,up5
addiu a0,a0,-1
addiu t9,t9,128
addiu t2,t2,1
slti t4,t2,12
bnez t4,up3
addiu t3,t3,11
addiu s2,s2,16
addiu s1,s1,1
slti t0,s1,21
bnez t0,up2
addiu s3,s3,6
addiu t0,zero,448
sh t0,40(sp)
sll t1,s0,3
sll t2,s0,2
addu t1,t1,t2
addiu t1,t1,256
sh t1,42(sp)
addiu t0,zero,64
sh t0,44(sp)
addiu t0,zero,12
sh t0,46(sp)
addiu a0,sp,40
{la('a1',STR)}
jal 0x80054238
nop
jal 0x80053f8c
addiu a0,zero,0
addiu s0,s0,1
slti t0,s0,21
bnez t0,up0
nop
lw ra,16(sp)
lw s0,20(sp)
lw s1,24(sp)
lw s2,28(sp)
lw s3,32(sp)
lw s4,36(sp)
jr ra
addiu sp,sp,64
'''
BR=['ra','s0','s1','s2','s3','s4','s5','s6','s7']
def btl(c):
    BUF=Z+64
    return f'''
hud:                          # 0x8014a728 대체
addiu sp,sp,-32
sw ra,16(sp)
{la('t0',0x80098b08)}
{la('t1',0x80151fa0)}
addiu t2,zero,0
hu1:
lhu t3,0(t0)
lhu t4,0(t1)
beq t3,t4,hu3
andi t5,t4,0xff
addiu t6,t5,-0x4a
sltiu t6,t6,6
bnez t6,hu2
addiu t6,t5,-0x80
sltiu t6,t6,0x65
bnez t6,hu2
lhu t5,-2(t1)                 # 이름 매크로의 번호칸이 바뀜
nop
andi t5,t5,0xff
addiu t6,t5,-0x4a
sltiu t6,t6,6
beqz t6,hu3
nop
hu2:                          # 한글칸이 바뀜 → 윗줄+이 줄 그림자맵 무효화
srl t5,t2,5
sll t5,t5,6
{la('t6',0x80151fa0)}
addu t5,t5,t6
beq t5,t6,hu4
addiu t7,zero,64
addiu t5,t5,-64
hu4:
addiu t6,zero,-1
sh t6,0(t5)
addiu t7,t7,-1
bnez t7,hu4
addiu t5,t5,2
hu3:
addiu t0,t0,2
addiu t1,t1,2
addiu t2,t2,1
slti t3,t2,224
bnez t3,hu1
nop
jal 0x8014a728
nop
jal 0x80053f8c                # 원래 코드의 전송이 끝나기를 기다린다
move a0,zero
{la('a0',0x80098b08)}
addiu a1,zero,7
jal scan
addiu a2,zero,0x15c
lw ra,16(sp)
jr ra
addiu sp,sp,32

msg:                          # 0x8014a604 대체
addiu sp,sp,-32
sw ra,16(sp)
jal 0x8014a604
nop
jal 0x80053f8c                # 원래 코드의 전송이 끝나기를 기다린다
move a0,zero
{la('a0',0x80099148)}
addiu a1,zero,3
jal scan
addiu a2,zero,0x148
lw ra,16(sp)
jr ra
addiu sp,sp,32

scan:                         # a0=맵 a1=행수 a2=대상y
{saveregs(96,BR)}
move s1,a0
move s2,a1
addiu s3,a2,-4
sc0:
addiu s4,zero,0               # 열
sc1:
lhu s5,0(s1)
andi t0,s5,0x300
addiu t1,zero,0x100
bne t0,t1,sc9
andi t0,s5,0xff
addiu t1,t0,-0x4a
sltiu t1,t1,6
beqz t1,sc3
addiu t1,t0,-0x80
slti t2,s4,26                 # 메시지 창 글자 타일 4a~4f(26~31열)는 매크로가 아니다
beqz t2,sc9
move a1,t0
lhu a2,2(s1)
jal namestr
andi a2,a2,0xff
addiu s0,v1,1
b sc6
addiu s6,zero,2               # 소비 칸
sc3:
sltiu t1,t1,0x65
beqz t1,sc9
addiu s6,zero,0
addiu s0,sp,56
sc4:
sll t1,s6,1
addu t1,t1,s1
lhu t1,0(t1)
andi t1,t1,0xff
addiu t2,t1,-0x80
sltiu t2,t2,0x65
beqz t2,sc5
addu t3,s0,s6
sb t1,0(t3)
addiu s6,s6,1
slti t2,s6,16
bnez t2,sc4
nop
sc5:
addu t3,s0,s6
sb zero,0(t3)
sc6:                          # 렌더: s0 문자열
addiu t5,zero,900             # 오른쪽 창 글자를 넘지 않게 폭 제한
addiu t0,zero,2               # (적 이름 4A/4F만)
bne s6,t0,sclx
andi t3,s5,0xff
addiu t0,zero,0x4a
beq t3,t0,sclq
addiu t0,zero,0x4f
bne t3,t0,sclx
sclq:
move t1,s1
addiu t2,s4,2
sclp:
slti t3,t2,32
beqz t3,sclx
addiu t2,t2,1
lhu t3,4(t1)
addiu t1,t1,2
andi t3,t3,0xff
beqz t3,sclp
addiu t4,zero,0xff
beq t3,t4,sclp
addiu t4,zero,0x60            # 손가락(0x160)은 창 왼쪽 끝
subu t5,t2,s4
addiu t5,t5,-1
beq t3,t4,scly
addiu t4,zero,0x4e
addiu t5,t5,-1
bne t3,t4,scly
nop
addiu t5,t5,-1
scly:
sll t5,t5,3
sclx:
sw t5,88(sp)
{la('t9',BUF)}
move t0,t9
addiu t1,zero,576
sc7:
sw zero,0(t0)
addiu t1,t1,-1
bnez t1,sc7
addiu t0,t0,4
addiu s7,zero,0               # px
sc8:
{charslot('bc','scd')}
addiu t1,zero,42              # 공백
beq t0,t1,scs
sw t0,92(sp)
lw t1,88(sp)
addiu t2,s7,9
slt t2,t1,t2
bnez t2,scd
sll t1,t0,3
sll t2,t0,1
addu t1,t1,t2
addu t0,t1,t0                 # x11바이트
{la('t8',c['G9'])}
addu t8,t8,t0
{la('t9',BUF+2*192)}
addu t9,t9,s7
addiu t2,zero,0
addiu t3,zero,0
addiu t7,zero,0
srl v0,s5,6
andi v0,v0,0x70               # 팔레트*16
br3:
slti t4,t2,9
beqz t4,br4
addiu t5,zero,0
{row_code('b').replace('13','15').replace('0x7ff','0x1ff').replace('t5,t5,1'+chr(10),'t5,t5,3'+chr(10))}
br4:
srl t4,t5,1
or t4,t4,t7
srl t6,t7,1
or t4,t4,t6
move t7,t5
addiu a0,zero,11
move a1,t9
br5:
srlv t1,t5,a0
andi t1,t1,1
bnez t1,br7
addiu t6,v0,3
srlv t6,t4,a0
andi t6,t6,1
beqz t6,br8
nop
addiu t6,v0,1
br7:
sb t6,0(a1)
br8:
addiu a1,a1,1
bgtz a0,br5
addiu a0,a0,-1
addiu t9,t9,192
addiu t2,t2,1
slti t4,t2,10
bnez t4,br3
addiu t3,t3,9
slti t0,s7,168
beqz t0,scd
addiu s7,s7,10
lw t0,92(sp)                  # 숫자 8px, 점 5px
addiu t2,zero,168
beq t0,t2,scn
addiu t1,t0,-43
sltiu t1,t1,10
beqz t1,sc8
nop
b sc8
addiu s7,s7,-3
scn:
b sc8
addiu s7,s7,-5
scs:
b sc8
addiu s7,s7,5
scd:
addiu s7,s7,1
srl s7,s7,1                   # hw 폭
slti t0,s7,8
beqz t0,sce
sll t1,s4,2
addiu s7,zero,8
sce:
subu t1,zero,t1
addiu t1,t1,128               # 32열(x=384)을 넘으면 창 테두리 조각을 덮는다
slt t0,t1,s7
beqz t0,scz
nop
move s7,t1
scz:
# 버퍼 폭 압축(192B→폭)
{la('t0',BUF)}
move t1,t0
addiu t2,zero,12
scf:
move t3,t0
move t4,s7
scg:
lhu t5,0(t3)
addiu t3,t3,2
sh t5,0(t1)
addiu t4,t4,-1
bnez t4,scg
addiu t1,t1,2
addiu t2,t2,-1
bnez t2,scf
addiu t0,t0,192
sll t0,s4,2
addiu t0,t0,0x100
sh t0,80(sp)
sh s3,82(sp)
sh s7,84(sp)
addiu t0,zero,12
sh t0,86(sp)
addiu a0,sp,80
{la('a1',BUF)}
jal 0x80054238
nop
jal 0x80053f8c
addiu a0,zero,0
addu s4,s4,s6
sll t0,s6,1
b sca
addu s1,s1,t0
sc9:
addiu s1,s1,2
addiu s4,s4,1
sca:
slti t0,s4,32
bnez t0,sc1
nop
addiu s2,s2,-1
bgtz s2,sc0
addiu s3,s3,8
{loadregs(96,BR)}
'''
engine.EXTRA['MENU']=menu;engine.EXTRA['BTL']=btl
def install(n,o,lab):
    from engine import jal
    if n=='MENU':
        assert o.r(0x800dd670)==0x94440000,hex(o.r(0x800dd670))
        x=o.r(0x800dd674); o.w(0x800dd670,jal(lab['mh']),x)
        assert o.r(0x800dd2a8)==0x94420000; o.w(0x800dd2a8,jal(lab['mbg2']),0)
        assert o.r(0x800d724c)==0x90a20000,hex(o.r(0x800d724c)); o.w(0x800d724c,jal(lab['mcnt']))
        # 빈칸 채우기(코드 8)의 개수를 원본은 글이 어느 뱅크에 있든 0x8017xxxx에서 읽는다(액세서리를 골라 놓을 때).
        # 그 자리가 한글 글꼴의 0이면 65536칸을 채워 멈추므로, 현재 뱅크(0x1f8003d2)에서 읽게 한다
        assert o.r(0x800ada4c)==0x3c058017 and o.r(0x800ada6c)==0xa7a20012 and o.r(0x800ada70)==0x3c101f80
        o.a(0x800ada44,'lui v1,0x1f80\nlbu v1,0x3d2(v1)\nlhu s3,0x12(sp)\nlui v0,0x8000\nsll v1,v1,16\nor v1,v1,v0\naddu v1,v1,s3\nlbu v0,0(v1)\naddiu s3,s3,1\nsh v0,0x10(sp)\nsh v0,0x12(sp)')
    if n=='BTL':
        c=0
        for i in range(len(o.d)//4):
            a=engine.OB+4*i;w=o.r(a)
            if w==jal(0x8014a728): o.w(a,jal(lab['hud']));c+=1
            if w==jal(0x8014a604): o.w(a,jal(lab['msg']));c+=1
        print('BTL 호출',c)
