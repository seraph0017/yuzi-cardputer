#pragma once
#include "zh_font.h"
#include <algorithm>
#ifdef YUZI_LAYOUT_TEST
#include <cassert>
#endif
#include <cstdio>
#include <cstring>
#include <string>

// Display-only. No translated strings cross a file, protocol or key boundary.
namespace zh {
// 240x135 landscape: two 12px lines, 5px gap, ten bottom clear rows.
constexpr int footerY=113, statusY=96, footerRight=232;

// Inset row, including the blank area after short names. Keep inverted themes intact.
template<class Canvas> void row(Canvas& c,bool selected,uint16_t fg,uint16_t bg,int height=16,int pad=1) {
    const uint16_t bar=fg==0xffff && bg==0 ? 0xBDF7 : fg;
    const int y=c.getCursorY();
    if(selected)c.fillRect(8,y-pad,224,height+2*pad,bar);
    c.setTextColor(selected?bg:fg,selected?bar:bg);
    c.setCursor(12,y);
}

inline uint32_t next(const char*& s) {
    const unsigned a=static_cast<unsigned char>(*s++);
    if(a<128) return a;
    if(a<194 || a>244) return 0xfffd;
    const int n=a<224?1:a<240?2:3;
    uint32_t cp=a & (127u>>(n+1));
    for(int i=0;i<n;++i) {
        const unsigned b=static_cast<unsigned char>(*s);
        if((b&192)!=128) return 0xfffd;
        ++s;
        cp=(cp<<6)|(b&63);
    }
    if((n==2&&cp<2048)||(n==3&&cp<65536)||(cp>=0xd800&&cp<=0xdfff)||cp>0x10ffff)
        return 0xfffd;
    return cp;
}
inline bool hasHan(const char* s) {
    while(*s) if(next(s)>=0x3000) return true;
    return false;
}
inline int index(uint32_t c) {
    if(c>=32 && c<127) return int(c)-32;
    const auto* first=zhfont::codes;
    const auto* last=first+sizeof(zhfont::codes)/sizeof(*first);
    const auto* it=std::lower_bound(first+95,last,c);
    return it!=last && *it==c ? int(it-first) : -1;
}
inline int advance(uint32_t cp,int size) {
    return (cp>=32 && cp<127)?(size<=12?6:10):size;
}
inline int width(const char* s,int size) {
    int w=0;
    while(*s) w+=advance(next(s),size);
    return w;
}
inline size_t prefix(const char* s,int pixels,int size) {
    const char* start=s;
    while(*s) {
        const char* before=s;
        pixels-=advance(next(s),size);
        if(pixels<0) return size_t(before-start);
    }
    return size_t(s-start);
}
inline uint16_t rgb(uint32_t c) {
    return uint16_t(((c>>8)&0xf800)|((c>>5)&0x7e0)|((c>>3)&31));
}
// Blend in RGB565 component space, including dark ink on a light selection.
inline uint16_t strokeShade(uint16_t fg,uint16_t bg,unsigned weight) {
    auto channel=[=](unsigned shift,unsigned mask) {
        unsigned a=(fg>>shift)&mask, b=(bg>>shift)&mask;
        return ((a*weight+b*(16-weight)+8)>>4)<<shift;
    };
    return uint16_t(channel(11,31)|channel(5,63)|channel(0,31));
}
template<class Canvas> void line(Canvas& c,const char* text,int right=0,int fixedCell=0) {
    int x=c.getCursorX(), y=c.getCursorY();
    if(!right || right>c.width()) right=c.width()==240?footerRight:c.width();
    const int n=fixedCell ? fixedCell : (c.getTextSizeX()>=2?16:12);
#ifdef YUZI_LAYOUT_TEST
    assert(x>=0 && y>=0 && y+n<=c.height() && right>x);
#endif
    if(x<0||y<0||right<=x||y+n>c.height()) return;
#ifdef YUZI_LAYOUT_TEST
    c.recordCell(x,y,n,std::min(width(text,n),right-x),text,width(text,n)>right-x);
#endif
    const auto& st=c.getTextStyle();
    uint16_t fg=rgb(st.fore_rgb888),bg=rgb(st.back_rgb888);
    const uint16_t shade=strokeShade(fg,bg,n==16?10:8);
    const bool cut=width(text,n)>right-x;
    const int reserve=cut && right-x>=12?12:0;
    const char* s=text;
    while(*s) {
        auto cp=next(s);
        int w=advance(cp,n);
        if(x+w>right-reserve) break;
        const int id=index(cp);
#ifdef YUZI_LAYOUT_TEST
        if(id>=0) {
            const auto* bits=n==10?zhfont::rows10[id]:n==12?zhfont::rows12[id]:zhfont::rows16[id];
            for(int j=0;j<n;j++)assert((unsigned(bits[j])>>w)==0);
        }
#endif
        if(fg!=bg)c.fillRect(x,y,w,n,bg);
        if(id<0)c.drawRect(x+1,y+1,w-2,n-2,fg);
        else {
            const auto* rows=n==10?zhfont::rows10[id]:n==12?zhfont::rows12[id]:zhfont::rows16[id];
            for(int j=0;j<n;++j){
                unsigned bits=rows[j];
                // Expand right/down only into open space, never through a
                // one-pixel counter or into the next character's gutter.
                if(cp>=0x3000 && n>=12 && j+1<n && fg!=bg) {
                    const unsigned above=j?rows[j-1]:0, below=rows[j+1];
                    const unsigned right=bits<<1;
                    const unsigned gaps=(right&(bits>>1)) | (above&below);
                    unsigned edge=(right|above)&~(bits|gaps)&((1u<<(w-1))-1);
                    while(edge) {
                        const int first=__builtin_ctz(edge);
                        const int len=__builtin_ctz(~(edge>>first));
                        c.drawFastHLine(x+first,y+j,len,shade);
                        edge&=edge+(1u<<first); // Clear that contiguous run.
                    }
                }
                for(int k=0;bits&&k<w;){
                    if(!(bits&1)){bits>>=1;++k;continue;}
                    const int start=k;
                    while((bits&1)&&k<w){++k;bits>>=1;}
                    // Center the Latin cap height against Han without clipping accents.
                    const int dy=(cp<127 && rows[0]==0 && (n==16 || n==12)) ? -1 : 0;
                    c.drawFastHLine(x+start,y+j+dy,k-start,fg);
                }
            }
        }
        x+=w;
    }
    if(reserve){
        if(fg!=bg)c.fillRect(x,y,12,n,bg);
        for(int k=0;k<3;k++)c.fillRect(x+1+k*4,y+n-4,2,2,fg);
        x+=12;
    }
    c.setCursor(x,y);
}
template<class Canvas,class... Args> void fmt(Canvas& c,const char* format,Args... args) {
    char out[384];
    const int used=std::snprintf(out,sizeof out,format,args...);
    if(used<0)return;
    if(used>=int(sizeof out)){
        size_t i=sizeof(out)-2;
        while(i && (static_cast<unsigned char>(out[i])&192)==128)--i;
        out[i]=0;
    }
    line(c,out);
}
}
