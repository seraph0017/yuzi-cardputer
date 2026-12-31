#include "pocket_log.h"
#include <cerrno>
#include <cstdio>
#include <unistd.h>

namespace pocket {
namespace {
// Two fixed names. A truncated write never replaces the last valid generation.
constexpr size_t maxBytes=13+limit*(512+3);
unsigned checksum(const std::string& s){
    unsigned crc=0xffffffff;
    for(unsigned char c:s){
        crc^=c;
        for(int k=0;k<8;++k)crc=(crc>>1)^((crc&1)?0xedb88320u:0);
    }
    return ~crc;
}
void put(std::string& s,unsigned n,int bytes){
    while(bytes--){s+=char(n&255);n>>=8;}
}
unsigned get(const std::string& s,size_t p,int bytes){
    unsigned n=0;
    while(bytes--)n=(n<<8)|static_cast<unsigned char>(s[p+bytes]);
    return n;
}
bool encode(const Items& items,unsigned gen,std::string& raw){
    if(items.size()>limit || !gen)return false;
    raw="YZQ1";put(raw,gen,4);put(raw,items.size(),1);
    for(auto& a:items){
        if(a.kind>Later || (a.kind==Quick && a.done) || a.text.empty() ||
           a.text.size()>512 || !zhinput::valid(a.text))return false;
        put(raw,unsigned(a.kind)|(a.star?4:0)|(a.done?8:0),1);
        put(raw,a.text.size(),2);raw+=a.text;
    }
    put(raw,checksum(raw),4);return true;
}
enum Status { Missing, Invalid, Error, Valid };
Status readSlot(const std::string& path,Items& out,unsigned& gen){
    FILE* f=fopen(path.c_str(),"rb");
    if(!f)return errno==ENOENT?Missing:Error;
    std::string raw;
    char block[256];
    while(raw.size()<=maxBytes){
        size_t n=fread(block,1,sizeof(block),f);
        raw.append(block,n);if(n<sizeof(block))break;
    }
    bool bad=ferror(f);
    if(fclose(f)!=0 || bad)return Error;
    if(raw.size()>maxBytes || raw.size()<13 || raw.compare(0,4,"YZQ1"))return Invalid;
    size_t end=raw.size()-4;
    if(get(raw,end,4)!=checksum(raw.substr(0,end)))return Invalid;
    unsigned version=get(raw,4,4),count=get(raw,8,1);
    if(!version || count>limit)return Invalid;
    size_t pos=9;
    Items values;
    for(unsigned j=0;j<count;++j){
        if(pos+3>end)return Invalid;
        unsigned flags=get(raw,pos,1),len=get(raw,pos+1,2);pos+=3;
        if(flags>15 || (flags&3)>Later || ((flags&3)==Quick && (flags&8)) ||
           !len || len>512 || pos+len>end)return Invalid;
        auto text=raw.substr(pos,len);pos+=len;
        if(!zhinput::valid(text))return Invalid;
        values.push_back({text,Tab(flags&3),bool(flags&4),bool(flags&8)});
    }
    if(pos!=end)return Invalid;
    out.swap(values);gen=version;return Valid;
}
}
bool Store::load(Items& items){
    ready=false;recovered=false;
    Items a,b;unsigned ga=0,gb=0;
    auto sa=readSlot(path(0),a,ga),sb=readSlot(path(1),b,gb);
    if(sa==Error || sb==Error || (ga && ga==gb))return false;
    if(!ga && !gb && (sa!=Missing || sb!=Missing))return false;
    recovered=sa==Invalid || sb==Invalid;
    active=gb>ga?1:ga?0:-1;generation=std::max(ga,gb);
    items.swap(gb>ga?b:a);ready=true;return true;
}
bool Store::save(const Items& items,size_t available){
    if(!ready || available<256*1024+maxBytes || generation==0xffffffffu)return false;
    std::string raw;
    if(!encode(items,generation+1,raw))return false;
    int next=active==0?1:0;
    const auto target=path(next);
    FILE* f=fopen(target.c_str(),"wb");if(!f)return false;
    bool ok=fwrite(raw.data(),1,raw.size(),f)==raw.size() && fflush(f)==0 && fsync(fileno(f))==0;
    if(fclose(f)!=0 || !ok)return false;
    Items check;unsigned g=0;std::string copy;
    if(readSlot(target,check,g)!=Valid || !encode(check,g,copy) || raw!=copy)return false;
    active=next;generation=g;recovered=false;return true;
}
}
