#pragma once
#include "zh_input.h"
#include <vector>

namespace homepair {
enum class View { Off, Searching, Scan, Manual, Password, Pair, Confirm, Forget, Saved, Removed, Connecting, Ready, Error };
enum class Auth { WPA2, Mixed, LegacyMixed, WPA3, Open, Enterprise, Legacy, Other };
struct Network {
    std::string name;
    int rssi;
    Auth auth;
    bool supported() const {
        return auth==Auth::WPA2 || auth==Auth::Mixed || auth==Auth::LegacyMixed;
    }
    const char* type() const {
        switch(auth){
        case Auth::WPA2:return "WPA2";
        case Auth::Mixed:return "WPA2/3";
        case Auth::LegacyMixed:return "WPA/2";
        case Auth::WPA3:return "WPA3";
        case Auth::Open:return "开放";
        case Auth::Enterprise:return "企业";
        case Auth::Legacy:return "WEP/WPA";
        default:return "其他";
        }
    }
    static bool better(const Network& a,const Network& b){
        if(a.supported()!=b.supported())return a.supported();
        return a.rssi>b.rssi;
    }
};
struct Networks {
    std::vector<Network> items;
    bool truncated=false;
    void add(const Network& ap){
        if(ap.name.empty() || ap.name.size()>32)return;
        for(unsigned char ch:ap.name)if(ch<32 || ch==127)return;
        for(auto& entry:items)if(entry.name==ap.name){
            if(Network::better(ap,entry))entry=ap;
            return;
        }
        if(items.size()<64){items.push_back(ap);return;}
        truncated=true;
        auto worst=std::max_element(items.begin(),items.end(),Network::better);
        if(Network::better(ap,*worst))*worst=ap;
    }
};
// Display fallback only: never pass rendered text to the Wi-Fi driver.
inline std::string displayName(const std::string& raw){
    std::string text;
    for(const char* p=raw.c_str();*p;){
        const char* start=p;
        if(zh::index(zh::next(p))<0)text+='?';
        else text.append(start,size_t(p-start));
    }
    return text;
}
struct Manual {
    std::string name;
    zhinput::Editor ime;
    Manual(){ime.chinese=false;}
    bool input(const char* key){
        auto old=ime;
        auto before=name;
        if(!strcmp(key,"'") && !ime.pending())ime.append(name,"'");
        else if(!ime.key(key,name))return false;
        if(name.size()>32){name=before;ime=old;ime.full=true;}
        else ime.full=false;
        return true;
    }
};
template<class Canvas>
void manual(Canvas& c,const Manual& m,uint16_t fg,uint16_t bg,uint16_t accent){
    c.fillScreen(bg);
    const auto& e=m.ime;
    auto line=[&](int y,const char* text,uint16_t col,int size=12){
        c.setTextColor(col,bg);c.setCursor(8,y);zh::line(c,text,232,size);
    };
    char buf[96];
    snprintf(buf,sizeof(buf),"手动输入  %s  %u/32",e.chinese?"拼音":"英文",unsigned(m.name.size()));
    line(5,buf,accent,16);
    line(31,m.name.empty()?"输入网络名称":m.name.c_str(),fg);
    if(e.pending()){
        snprintf(buf,sizeof(buf),"%s  %d/%d",e.spelling.c_str(),e.count?e.page+1:0,e.pages());
        line(53,buf,accent);
        std::string words;
        for(int i=0;i<3;++i)if(!e.candidate(i).empty())words+=std::to_string(i+1)+" "+e.candidate(i)+"  ";
        line(74,words.c_str(),fg);
    } else line(65,"2.4 GHz  WPA2 / WPA2+WPA3",fg);
    line(96,e.full?"最多 32 字节，请退格":e.pending()?"1-3 选字  , / 翻页":"Tab 切换中英文",accent);
    line(113,e.pending()?"回车 选字  GO 返回":"回车 下一步  GO 返回",fg);
    c.pushSprite(0,0);
}
template<class Canvas>
void networks(Canvas& c,const Networks& list,size_t selected,uint16_t fg,uint16_t bg,uint16_t accent){
    const auto& names=list.items;
    c.fillScreen(bg);
    char buf[80];
    snprintf(buf,sizeof(buf),"家庭 Wi-Fi  %u/%u%s",names.empty()?0u:unsigned(selected+1),unsigned(names.size()),list.truncated?"+":"");
    c.setTextColor(accent,bg);c.setCursor(8,5);zh::line(c,buf,232,16);
    int start=std::max(0,std::min(int(selected)-1,int(names.size())-3));
    if(names.empty()){
        c.setCursor(8,43);zh::line(c,"未找到 2.4 GHz 网络",232,16);
    }
    for(int i=start;i<int(names.size()) && i<start+3;++i){
        const auto& ap=names[i];
        int y=29+(i-start)*21;
        c.setCursor(8,y);zh::row(c,size_t(i)==selected,fg,bg);
        zh::line(c,displayName(ap.name).c_str(),144,16);
        snprintf(buf,sizeof(buf),"%s %d",ap.type(),ap.rssi);
        c.setCursor(150,y+2);zh::line(c,buf,228,12);
    }
    const char* hint="2.4 GHz  请靠近路由器重扫";
    if(!names.empty())hint=names[selected].supported()?"回车 选择   信号 dBm":"不支持此类型，请用 WPA2";
    c.setTextColor(fg,bg);c.setCursor(8,96);zh::line(c,hint,232,12);
    c.setCursor(8,113);zh::line(c,"1 重扫  2 手动输入  GO 返回",232,12);
    c.pushSprite(0,0);
}
template<class Canvas>
void draw(Canvas& c,View view,const char* detail,const char* code,uint16_t fg,uint16_t bg,uint16_t accent,uint16_t dim,bool manage=false){
    c.fillScreen(bg);
    auto line=[&](int y,const char* label,uint16_t col,int size=12){
        c.setTextColor(col,bg);c.setCursor(8,y);zh::line(c,label,232,size);
    };
    line(5,"家庭模式",fg,16);
    const char* foot="GO 返回";
    switch(view){
    case View::Searching:
        line(37,"正在搜索 2.4 GHz 网络",accent,16);
        line(74,"请稍候",dim);
        foot="";
        break;
    case View::Pair:
        line(30,detail,accent,16);
        line(56,"在 Mac 输入地址和配对码",dim);
        line(80,code,fg);
        foot="等待配对   GO 取消";
        break;
    case View::Password:
        line(31,detail,accent,12);
        line(56,"输入家庭 Wi-Fi 密码",fg);
        line(77,code,dim);
        foot="回车 连接   GO 取消";
        break;
    case View::Confirm:
        line(29,"请核对 Mac 配对指纹",fg);
        line(46,detail,accent,16);
        line(70,"机身将明文保存网络密码",fg);
        line(87,"仅在可信设备上确认",dim);
        foot="回车 保存配对   GO 取消";
        break;
    case View::Forget:
        line(35,"解除家庭配对？",accent,16);
        line(67,"清除本机网络和配对信息",fg);
        line(86,"Mac 端需另行解除",dim);
        foot="回车 解除   GO 取消";
        break;
    case View::Saved:
        line(34,"配对已保存",accent,16);
        line(66,"回到家庭网络后使用",fg);
        line(86,"按 V 提问，保存后按 2",dim);
        break;
    case View::Removed:
        line(36,"本机已解除配对",accent,16);
        line(70,"请在 Mac 端同步解除",dim);
        break;
    case View::Connecting:
        line(37,"正在连接家庭网络",accent,16);
        line(74,"连接超时将返回离线",dim);
        foot="GO 取消";
        break;
    case View::Ready:
        line(30,"已连接家庭网络",accent,16);
        line(58,detail,fg,16);
        line(87,code,dim);
        foot=manage?"2 解除配对   GO 断开":"GO 取消";
        break;
    default:
        line(37,detail,accent,16);
        line(74,!strcmp(detail,"连接超时") || !strcmp(detail,"连接失败") ? "检查密码、2.4 GHz 和信号" : "请检查配对和网络设置",dim);
        foot=manage?"2 解除配对   GO 返回":"GO 返回";
    }
    if(*foot)line(113,foot,fg);
    c.pushSprite(0,0);
}
}
