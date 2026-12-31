#pragma once
#include "zh_input.h"
#include <vector>

namespace pocket {
constexpr int limit=16;
enum Tab { Quick, Today, Later, Done };
enum Mode { List, Detail, Edit, Confirm };
struct Item {
    std::string text;
    Tab kind;
    bool star=false,done=false;
};
using Items=std::vector<Item>;

class Store {
    std::string root;
    unsigned generation=0;
    int active=-1;
    bool ready=false;
    std::string path(int slot) const {return root+(slot?"/YZB.DAT":"/YZA.DAT");}
public:
    explicit Store(std::string dir):root(dir){}
    bool recovered=false;
    bool load(Items& items);
    bool save(const Items& items,size_t available);
};

struct Board {
    Items items;
    Tab tab=Quick;
    Mode mode=List;
    int cursor=0,editing=-1,offset=0;
    bool pending=false,unsaved=false,ramOnly=false;
    const char* notice="";
    zhinput::Editor ime;
    std::string text;
    Tab group(const Item& a) const {return a.done?Done:a.kind;}
    int count(Tab t) const {
        return std::count_if(items.begin(),items.end(),[&](const Item& a){return group(a)==t;});
    }
    int visible() const {return count(tab);}
    // Stable, important first; newest first within each section.
    int id(int n) const {
        for(int star=1;star>=0;--star)
            for(int i=int(items.size())-1;i>=0;--i)
                if(group(items[i])==tab && items[i].star==star && n--==0)return i;
        return -1;
    }
    void open(Tab t){
        tab=t;mode=List;cursor=offset=0;notice="";
    }
    void change(int idx,const char* message){
        mode=List;offset=0;pending=true;notice=message;
        cursor=std::min(cursor,std::max(0,visible()-1));
        for(int i=0;i<visible();++i)if(id(i)==idx){cursor=i;break;}
    }
    void ack(bool ok){pending=false;unsaved=!ok;}
    void edit(int idx){
        if(idx<0 && items.size()>=limit){notice="已满，请先删除一条";return;}
        editing=idx;ime={};mode=Edit;
        text=idx<0?"":items[idx].text;
    }
    int lines() const {
        int i=id(cursor);if(i<0)return 0;
        const char* p=items[i].text.c_str();int n=0;
        while(*p){p+=zh::prefix(p,224,16);++n;}
        return n;
    }
    // True only when leaving the board. No filesystem access in an input event.
    bool key(const char* name){
        if(!name || !*name || pending)return false;
        char lower[]={0,0};
        if(!name[1] && *name>='A' && *name<='Z' && mode!=Edit){
            lower[0]=char(*name+32);name=lower;
        }
        auto is=[&](const char* k){return !strcmp(name,k);};
        bool back=is("GO")||is("esc")||is("'");
        notice="";
        if(mode==Edit){
            if(ime.key(name,text))return false;
            if(back){mode=editing<0?List:Detail;text.clear();}
            else if(is("enter") && text.find_first_not_of(' ')!=std::string::npos){
                if(editing<0){items.push_back({text,tab});editing=int(items.size())-1;}
                else items[editing].text=text;
                text.clear();change(editing,"已保存");
            }
            return false;
        }
        if(mode==List){
            if(back)return true;
            if(is(",")||is("left"))open(Tab((tab+3)%4));
            else if(is("/")||is("right"))open(Tab((tab+1)%4));
            else if(is("1") && tab!=Done)edit(-1);
            else if(is(";")||is("up"))cursor=std::max(0,cursor-1);
            else if(is(".")||is("down"))cursor=std::min(cursor+1,std::max(0,visible()-1));
            else if(is("r") && unsaved && !ramOnly){pending=true;notice="已保存";}
            else {
                int i=id(cursor);if(i<0)return false;
                auto& a=items[i];
                if(is("d") || (is("enter") && tab==Quick)){mode=Detail;offset=0;}
                else if(is("enter")){a.done=!a.done;change(i,a.done?"已完成":a.kind==Today?"已恢复到今天":"已恢复到以后");}
                else if(is("2")){a.star=!a.star;change(i,a.star?"已置顶":"已取消置顶");}
            }
            return false;
        }
        int i=id(cursor);if(i<0){open(tab);return false;}
        if(mode==Confirm){
            if(back)mode=Detail;
            else if(is("enter")){items.erase(items.begin()+i);change(-1,"已删除");}
            return false;
        }
        if(back){mode=List;offset=0;}
        else if(is("e"))edit(i);
        else if(is("del"))mode=Confirm;
        else if(is(";")||is("up"))offset=std::max(0,offset-3);
        else if(is(".")||is("down")){if(offset+3<lines())offset+=3;}
        else if((is("t") && tab==Quick) || (is("m") && (tab==Today || tab==Later))){
            tab=tab==Today?Later:Today;items[i].kind=tab;
            change(i,tab==Today?"已移到今天":"已移到以后");
        }
        return false;
    }
};
}
