import sys,os,struct,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import engine,hooks,events,ovl,iso,cdecc
SRC='Chrono Trigger (Japan).bin';DST='Chrono Trigger (Korean).bin'
FL={n:(l,s) for n,l,s,_,_ in iso.Disc(SRC).walk()}
W={}                      # (lba) -> 2048B
def put(lba,off,data):
    """논리 오프셋에 쓰기"""
    for i in range(0,len(data)):
        pass
def write_at(lba,off,data):
    src=iso.Disc(SRC);p=0
    while p<len(data):
        s=lba+(off+p)//2048;o=(off+p)%2048;n=min(2048-o,len(data)-p)
        b=W.get(s)
        if b is None: b=bytearray(src.read(s));W[s]=b
        b[o:o+n]=data[p:p+n];p+=n
SLOT={'KOK':[(0,0x2d800),(0x2d800,0x4d000)],'MENU':[(0,0x21000),(0x22000,0x9c800)],'BTL':[(0,0x4a000),(0x4a000,0x8a800)],'KAZ':[(0,0x1c000),(0x1c000,0xad800)]}
def flush():
    if not os.path.exists(DST) or os.path.getsize(DST)!=os.path.getsize(SRC): shutil.copyfile(SRC,DST)
    # 이전 빌드에서 바꾼 섹터는 원본으로 되돌림
    prev=set(map(int,open('work/sectors.txt').read().split())) if os.path.exists('work/sectors.txt') else set()
    with open(SRC,'rb') as s,open(DST,'r+b') as d:
        for l in sorted(prev|set(W)):
            s.seek(l*2352);o=s.read(2352)
            if l in W and bytes(W[l])!=o[24:2072]:
                x=bytearray(o);x[24:2072]=W[l];o=bytes(cdecc.fix_sector_mode2form1(x))
            d.seek(l*2352);d.write(o)
    open('work/sectors.txt','w').write(' '.join(map(str,sorted(W))))
    open(DST[:-4]+'.cue','w').write('FILE "%s" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'%DST)
def main(only=None):
    ch=events.build();rl=FL['/ROM.BIN'][0]
    for c,b in ch.items(): write_at(rl,c<<16,bytes(b))
    import patches
    for n in engine.FB:
        o=engine.Ov(n);R,lab,l=engine.region(n);engine.patch_common(o,lab)
        dat=bytearray(open('work/%s.dec'%engine.DATA[n],'rb').read())
        patches.apply(n,o,lab,dat)
        f=engine.FOFF[n];u=len(R)-len(engine.TAIL.get(n,b''));dat[f:f+len(R)]=R[:u]+engine.TAIL.get(n,b'')
        for (a,e),blob in zip(SLOT[n],(bytes(o.d),bytes(dat))):
            z=ovl.enc(blob);assert len(z)<=e-a,(n,hex(len(z)),hex(e-a))
            print(n,hex(len(z)),'/',hex(e-a)); write_at(FL['/GAME1/%s.BIN'%n][0],a,z)
    patches.disc(write_at,FL)
    import cheatmenu;cheatmenu.apply(write_at,FL)
    flush();print('done',len(W),'sectors')
if __name__=='__main__': main()
