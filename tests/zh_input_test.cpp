#include "zh_input.h"
#include <cassert>
#include <cstdio>
int main(){
    zhinput::Editor e;
    std::string s;
    auto press=[&](const char* key){return e.key(key,s);};
    auto type=[&](const char* t){for(;*t;++t){char a[]={*t,0};assert(press(a));}};
    type("yuzi");assert(e.candidate(0)=="鱼籽");
    assert(press("enter") && s=="鱼籽" && !press("enter"));
    type("nihao1");assert(s=="鱼籽你好");
    type("shi");assert(e.pages()>1);
    auto first=e.candidate(0);press("/");assert(first!=e.candidate(0));
    press(",");assert(first==e.candidate(0));press("GO");assert(!press("GO"));
    press("del");assert(s=="鱼籽你");type(".,");assert(s=="鱼籽你。，");
    press("tab");type("Ab12,./");assert(s=="鱼籽你。，Ab12,./");
    press("tab");type("zzzz");assert(press("enter") && e.pending());press("GO");
    type("abc");press("tab");assert(s.substr(s.size()-3)=="abc" && !e.chinese);
    press("tab");
    s.assign(510,'a');type("yuzi1");assert(s.size()==510 && e.pending() && e.full);
    press("GO");s.resize(506);type("yuzi ");assert(s.size()==512 && !e.pending());
    press("del");assert(s.size()==509 && zhinput::valid(s));
    assert(!zhinput::valid("中文\n") && !zhinput::valid("\xe5\xa5") && !zhinput::valid("🚀"));
    for(auto& entry:zhinput::dict){
        e.set(entry.spelling);assert(e.pages()>=1 && strlen(entry.spelling)<=16);
        for(int i=0;i<e.pages();++i){
            e.page=i;
            for(int j=0;j<3;++j){
                auto c=e.candidate(j);assert(zhinput::valid(c) && zh::width(c.c_str(),16)<=64);
            }
        }
    }
    puts("PASS pinyin, paging, UTF-8, mixed input, cancellation, overflow, all dictionary glyphs");
}
