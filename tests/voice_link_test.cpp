#include "voice_link.h"
#include <cassert>
#include <cstdio>
using namespace vlink;
int main(){
    Session s;
    auto empty=[](size_t,size_t){return std::string();};
    s.begin(0xfffffff0u,8044,std::string(64,'a'));
    assert(s.exchange("M",empty)[0]=='M');
    assert(!s.expired(10) && s.expired(180000));
    assert(!s.confirm() && !s.claim("hello"));
    assert(!s.transcribe("你好"));
    assert(!s.audioComplete(7));
    assert(!s.audioComplete(8044));s.offset=8044;assert(s.audioComplete(8044));
    assert(!s.transcribe(std::string(481,'a')));
    assert(!s.transcribe("🚀"));
    assert(!s.transcribe(std::string("a\0b",3)));
    std::string longText(160,'a');
    assert(s.transcribe(longText));
    assert(!s.confirm() && !s.claim(longText));
    assert(!s.transcribe("变更"));
    while(s.page+1<s.pages())s.move(1);
    assert(s.confirm() && !s.confirm());
    assert(!s.claim("different") && s.claim(longText) && !s.claim(longText));
    assert(s.reply("收到") && !s.reply("重复"));
    s.cancel();assert(!s.reply("迟到") && !s.confirm());
    s.begin(0,80044,std::string(64,'b'));
    assert(s.exchange("M",empty)[0]=='M');
    assert(!s.audioComplete(80045));
    s.offset=80044;assert(s.audioComplete(80044) && s.transcribe("你好"));
    s.cancel();assert(!s.claim("你好"));
    puts("PASS session order, UTF-8, pagination, confirmation, timeout and cancellation");
}
