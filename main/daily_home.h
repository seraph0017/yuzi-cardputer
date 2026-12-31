#pragma once
#include "pocket_log.h"

namespace daily {
// Rendering is deliberately independent of files, networking and audio.
template<class Canvas>
void draw(Canvas& c,const pocket::Board& board,bool loaded,bool synced,uint32_t seconds,
          int battery,bool charging,bool saving,uint16_t fg,uint16_t bg,uint16_t accent,uint16_t dim){
    c.fillScreen(bg);
    auto label=[&](int x,int y,const char* text,int size,uint16_t color){
        c.setTextColor(color,bg);
        c.setCursor(x,y);
        zh::line(c,text,232,size);
    };
    auto digits=[&](int x,int y,const char* text,int scale,uint16_t color){
        c.setTextColor(color,bg);c.setTextSize(scale);c.setCursor(x,y);c.print(text);
    };
    char buf[80];
    if(synced)snprintf(buf,sizeof(buf),"%02u:%02u",unsigned(seconds/3600%24),unsigned(seconds/60%60));
    else snprintf(buf,sizeof(buf),"--:--");
    digits(8,6,buf,3,fg);
    label(105,12,synced?(saving?"省电":"鱼籽"):"C 校时",12,accent);
    const bool low=battery>=0 && battery<=15 && !charging;
    const uint16_t gauge=low?(bg==0?0xfda0:0xb800):fg;
    if(battery<0)snprintf(buf,sizeof(buf),"--%%");
    else snprintf(buf,sizeof(buf),"%d%%%s",battery,charging?"+":"");
    label(201-zh::width(buf,12),12,buf,12,gauge);
    c.drawRect(206,12,23,12,gauge);c.fillRect(229,15,3,6,gauge);
    if(battery>0)c.fillRect(208,14,std::max(1,battery*19/100),8,gauge);
    const bool known=loaded || board.unsaved;
    for(int i=0;i<2;++i){
        int x=8+116*i;
        c.drawFastHLine(x,37,108,dim);
        c.drawFastHLine(x,37,24,accent);
        label(x,47,i?"T":"Q",16,accent);
        label(x+16,47,i?"待办":"速记",16,fg);
        if(known)snprintf(buf,sizeof(buf),"%d",i ? board.count(pocket::Today)+board.count(pocket::Later) : board.count(pocket::Quick));
        else snprintf(buf,sizeof(buf),"--");
        digits(x+108-int(strlen(buf))*18,43,buf,3,accent);
    }
    if(board.unsaved)label(8,76,"改动未保存，断电丢失",12,accent);
    else if(!known)label(8,76,"存储未就绪  Q 重试",12,dim);
    else if(board.notice[0] && !strcmp(board.notice,"已恢复上一版"))label(8,76,board.notice,12,accent);
    else if(low)label(8,76,"电量低，请充电",12,gauge);
    else {
        snprintf(buf,sizeof(buf),"今天 %d   以后 %d   已完成 %d",board.count(pocket::Today),
                 board.count(pocket::Later),board.count(pocket::Done));
        label(8,76,buf,12,dim);
    }
    label(8,96,"V 提问  R 录音  N 笔记  D 看板",12,fg);
    label(8,113,"回车 全部应用  H 家庭  C 时间",12,accent);
    c.pushSprite(0,0);
}
}
