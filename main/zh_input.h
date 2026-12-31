#pragma once
#include "zh_ui.h"
#include "zh_pinyin.h"

namespace zhinput {
inline bool valid(const std::string& value) {
    const char* p=value.c_str();
    while (*p) if (zh::index(zh::next(p))<0) return false;
    return p==value.data()+value.size();
}

inline void eraseLast(std::string& text) {
    if (text.empty()) return;
    size_t n=text.size()-1;
    while (n && (static_cast<unsigned char>(text[n])&192)==128) --n;
    text.resize(n);
}

struct Editor {
    bool chinese=true, full=false;
    std::string spelling;
    const char* words="";
    int page=0, count=0;
    bool pending() const {return !spelling.empty();}
    int pages() const {return (count+2)/3;}
    void set(const std::string& key) {
        spelling=key;
        page=count=0;
        words="";
        const auto* end=dict+sizeof(dict)/sizeof(*dict);
        const auto* found=std::lower_bound(dict,end,key,[](const Entry& a,const std::string& b){
            return b.compare(a.spelling)>0;
        });
        if (found!=end && key==found->spelling) {
            words=found->words;
            count=1+std::count(words,words+strlen(words),' ');
        }
    }
    std::string candidate(int i) const {
        int pos=page*3+i;
        if (i<0 || i>=3 || pos>=count) return {};
        const char* p=words;
        while (pos--) p=strchr(p,' ')+1;
        return std::string(p,strcspn(p," "));
    }
    bool append(std::string& text,const std::string& token) {
        if (text.size()+token.size()>512) {full=true;return true;}
        text+=token;
        if (!token.empty() && pending()) set("");
        return true;
    }
    // Only unconsumed enter/GO events reach the existing save/cancel handler.
    bool key(const char* name,std::string& text) {
        if (!name || !*name) return false;
        full=false;
        if (!strcmp(name,"del")) {
            if (pending()) set(spelling.substr(0,spelling.size()-1));
            else eraseLast(text);
            return true;
        }
        if (!strcmp(name,"GO") || !strcmp(name,"esc") || !strcmp(name,"'")) {
            if (!pending()) return false;
            set("");return true;
        }
        if (!strcmp(name,"tab")) {
            if (pending()) {
                append(text,spelling);
                if (full) return true;
            }
            chinese=!chinese;
            return true;
        }
        const char c=name[1]?0:name[0];
        if (chinese && ((c>='a' && c<='z') || (c>='A' && c<='Z'))) {
            if (spelling.size()<16) set(spelling+char(c|32));
            return true;
        }
        if (pending()) {
            if (c==' ' || !strcmp(name,"enter")) return append(text,candidate(0));
            if (c>='1' && c<='3') return append(text,candidate(c-'1'));
            if (pages()>1) {
                if (c==',' || !strcmp(name,"left")) page=(page+pages()-1)%pages();
                if (c=='/' || !strcmp(name,"right")) page=(page+1)%pages();
            }
            return true;
        }
        if (static_cast<unsigned char>(c)<32 || static_cast<unsigned char>(c)>126) return false;
        if (chinese) {
            if (c==',') return append(text,"，");
            if (c=='.') return append(text,"。");
            if (c=='!') return append(text,"！");
            if (c=='?') return append(text,"？");
            if (c==';') return append(text,"；");
            if (c==':') return append(text,"：");
        }
        return append(text,std::string(1,c));
    }
};
}
