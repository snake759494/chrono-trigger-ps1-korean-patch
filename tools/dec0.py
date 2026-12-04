import sys
from jptab import *
rom=open('work/ext/ROM.BIN','rb').read()
def dec(b):
    o='';i=0
    while i<len(b):
        c=b[i]
        if c in(1,2) and i+1<len(b): o+=C.get(c*256+b[i+1],'{?%02x%02x}'%(c,b[i+1]));i+=2;continue
        o+=C[c] if c>=0x40 else '{%02X}'%c
        i+=1
    return o
if __name__=='__main__':
    a=int(sys.argv[1],16);n=int(sys.argv[2],16)
    print(dec(rom[a:a+n]).replace('{00}','{00}\n'))
