import os,iso
d=iso.Disc('Chrono Trigger (Japan).bin')
for n,l,s,_,_ in d.walk():
    if n.endswith('.STR') or 'DUMMY' in n or n.startswith('/SND'): continue
    p='work/ext'+n; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(d.readfile(l,s))
# 압축 오버레이 해제 (NAME_0=코드, NAME_n=데이터)
import ovl,struct
for n in('KOK','MENU','BTL','KAZ'):
    x=open('work/ext/GAME1/%s.BIN'%n,'rb').read();p=i=0
    while p<len(x)-16:
        sz=struct.unpack_from('<I',x,p)[0]
        if not 0x100<sz<0x120000: break
        o,u=ovl.dec(x[p:]);open('work/%s_%d.dec'%(n,i),'wb').write(o)
        p=(p+u+2047)//2048*2048;i+=1
