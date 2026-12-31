"""Subset vendored /efont/ Chinese bitmaps into fixed, flash-only 10/16px cells."""
from pathlib import Path
import ctypes,re,subprocess,tempfile
root=Path(__file__).resolve().parents[2]
source=root/'components/M5GFX/src/lgfx/Fonts/efont/lgfx_efont_cn.c'
def fontdata():
    with tempfile.TemporaryDirectory() as d:
        lib=Path(d)/'font.so'
        subprocess.run(['cc','-shared','-fPIC','-Wno-overlength-strings',source,'-o',lib],check=True)
        obj=ctypes.CDLL(str(lib))
        source_text=source.read_text()
        for size in (10,12,16):
            name='lgfx_efont_cn_'+str(size)
            length=int(re.search(name+r'\[(\d+)\]',source_text)[1])
            yield size,bytes((ctypes.c_uint8*length).in_dll(obj,name))
def read_glyphs(data):
    i=23
    while data[i+1]:
        yield data[i],data[i+2:i+data[i+1]]
        i+=data[i+1]
    i=23+int.from_bytes(data[21:23],'big')
    i+=int.from_bytes(data[i:i+2],'big')
    while i+2<len(data):
        key=int.from_bytes(data[i:i+2],'big')
        if not key: break
        step=data[i+2]
        assert step>=3
        yield key,data[i+3:i+step]
        i+=step
def pixels(buf,d,n):
    bits=int.from_bytes(buf,'little')
    def take(k,signed=False):
        nonlocal bits
        a=bits&((1<<k)-1);bits>>=k
        return a-((1<<(k-1)) if signed else 0)
    w=take(d[4]);h=take(d[5]);x=take(d[6],True);y=take(d[7],True);adv=take(d[8],True)
    rows=[0]*n
    top=n+(d[12]-256 if d[12]>=128 else d[12])-y-h
    raw=[]
    while len(raw)<w*h:
        a,b=take(d[2]),take(d[3]);assert a+b
        while True:
            raw.extend([0]*a+[1]*b)
            if not take(1):break
    assert len(raw)==w*h
    for k,bit in enumerate(raw):
        if bit:
            yy=top+k//w;xx=x+k%w
            assert 0<=yy<n and 0<=xx<n,(n,xx,yy)
            rows[yy]|=1<<xx
    return rows
def build():
    files=[*root.glob('main/*.cpp'),*root.glob('main/*.h')]
    chars=sorted(set(''.join(re.findall(r'[\u3000-\u9fff\uff01-\uff60]', '\n'.join(p.read_text() for p in files if p.name!='zh_font.h')))))
    # Retain previously supported characters for existing titles and names.
    chars=sorted(set(chars).union("丁拉销撤和确快捷寻认操"))
    codes=list(range(32,127))+list(map(ord,chars))
    text=['// Derived from /efont/ (c) 2000-2003 The Electronic Font Open Laboratory.',
          '// License: docs/EFONT-LICENSE.txt. Regenerate with tools/zh/make_font.py.',
          '#pragma once','#include <cstdint>','namespace zhfont {',
          'inline constexpr uint16_t codes[] = {'+','.join(map(str,codes))+'};']
    for n,d in fontdata():
        glyph=dict(read_glyphs(d))
        missing=[chr(c) for c in codes if c not in glyph]
        print(n,len(glyph),'missing',missing)
        assert not missing
        text.append('inline constexpr uint16_t rows%d[][%d] = {'%(n,n))
        for c in codes:
            rows=pixels(glyph[c],d,n)
            assert c==32 or any(rows),chr(c)
            text.append('{'+','.join(map(str,rows))+'},')
        text.append('};')
    text.append('}')
    (root/'main/zh_font.h').write_text('\n'.join(text)+'\n')
    print('CJK',len(chars),'total',len(codes),'bytes',len(codes)*78)
if __name__=='__main__':build()
