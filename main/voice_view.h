#pragma once
#include "voice_link.h"

namespace vlink {
template<class Canvas>
void draw(Canvas& c,const Session& s,const char* pass,const char* code,
          uint16_t fg,uint16_t bg,uint16_t accent,uint16_t dim){
    c.fillScreen(bg);
    auto line=[&](int x,int y,const char* str,uint16_t color,int font=12){
        c.setTextColor(color,bg);c.setCursor(x,y);zh::line(c,str,232,font);
    };
    const char* foot="GO 取消";
    switch(s.phase){
    case Phase::Pair:{
        line(8,5,"连接 Mac",fg,16);
        line(8,28,"热点  Yuzi-Voice",accent);
        line(8,45,("密码  "+std::string(pass)).c_str(),fg);
        line(8,64,"单次配对码  输入到 Mac",dim);
        std::string grouped;
        for(size_t i=0;code[i];++i){
            if(i && i%8==0)grouped+=' ';
            grouped+=code[i];
        }
        line(8,82,grouped.c_str(),accent);
        foot="仅限本次提问   GO 取消";
        break;
    }
    case Phase::Audio:
    case Phase::ASR:
        line(8,6,"语音提问",fg,16);
        line(8,40,s.phase==Phase::Audio?"正在传输录音":"Mac 正在转写",accent,16);
        line(8,82,"尚未发送给模型",dim);
        break;
    case Phase::Review:
    case Phase::Answer:{
        const bool review=s.phase==Phase::Review;
        const bool draft=!review && s.kind!='A';
        line(8,5,review?"核对转写":s.kind=='N'?"速记草稿":s.kind=='T'?"待办草稿":"回答",accent,16);
        char pages[24];
        snprintf(pages,sizeof(pages),"%u / %u",unsigned(s.page+1),unsigned(s.pages()));
        line(166,7,pages,dim);
        size_t pos=0;
        for(size_t j=0;j<s.page;++j)pos=s.boundary(pos);
        for(int j=0;j<3 && pos<s.text.size();++j){
            size_t n=zh::prefix(s.text.c_str()+pos,224,16);
            line(8,29+21*j,s.text.substr(pos,n).c_str(),fg,16);
            pos+=n;
        }
        line(8,96,review?"确认后仅发送文字给模型":draft?"尚未保存，可编辑后保存":"语音问答已结束",dim);
        if(draft)foot=s.page+1<s.pages()?"右 下一页   GO 放弃":"回车 编辑   GO 放弃";
        else if(!review)foot=s.pages()>1?"左右 翻页   GO 返回":"GO 返回";
        else if(s.pages()==1)foot="回车 确认发送   GO 取消";
        else foot=s.page+1<s.pages()?"右 下一页   GO 取消":"回车 发送   左 上页   GO 取消";
        break;
    }
    case Phase::Approved:
    case Phase::Waiting:
        line(8,6,"语音提问",fg,16);
        line(8,40,s.phase==Phase::Approved?"等待 Mac 确认":"正在等待回答",accent,16);
        line(8,80,"已发出的请求无法撤回",dim);
        foot="GO 退出";
        break;
    case Phase::StopError:
        line(8,6,"连接未关闭",fg,16);
        line(8,43,"请再次停止热点",accent);
        foot="GO 重试停止";
        break;
    default:
        line(8,6,"问答未完成",fg,16);
        line(8,40,s.text.c_str(),accent,16);
        line(8,84,"原录音仍在机身",dim);
        foot="GO 返回";
    }
    line(8,113,foot,fg);
    c.pushSprite(0,0);
}
}
