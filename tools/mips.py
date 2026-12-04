import capstone,struct,sys
md=capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32+capstone.CS_MODE_LITTLE_ENDIAN)
def dis(d,base,a,n):
    o=[];
    for i in range(n):
        w=d[a-base+4*i:a-base+4*i+4]
        x=next(md.disasm(w,a+4*i),None)
        o.append('%08x  %-7s %s'%(a+4*i,x.mnemonic,x.op_str) if x else '%08x  .word %08x'%(a+4*i,struct.unpack('<I',w)[0]))
    return '\n'.join(o)
def refs(d,base,lo,hi):
    """lui+imm 조합이 lo..hi 주소를 만드는 곳"""
    r=[];hi16={}
    W=struct.unpack('<%dI'%(len(d)//4),d[:len(d)//4*4])
    for i,w in enumerate(W):
        op=w>>26;rs=w>>21&31;rt=w>>16&31;im=w&0xffff
        if op==15: hi16[rt]=(im,i)
        elif op in(9,32,33,35,36,37,40,41,43,13) and rs in hi16 and i-hi16[rs][1]<24:
            s=im if op==13 else im-65536*(im>>15)
            v=((hi16[rs][0]<<16)+s)&0xffffffff
            if lo<=v<hi: r.append((base+4*i,v))
    return r
if __name__=='__main__':
    d=open('work/ram.bin','rb').read()
    if sys.argv[1]=='r':
        for a,v in refs(d,0x80000000,int(sys.argv[2],16),int(sys.argv[3],16)): print('%08x -> %08x'%(a,v))
    else: print(dis(d,0x80000000,int(sys.argv[2],16),int(sys.argv[3])))
