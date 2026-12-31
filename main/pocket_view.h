#pragma once
#include "pocket_log.h"

namespace pocket {
template<class Canvas>
void draw(Canvas& c,const Board& b,uint16_t fg,uint16_t bg,uint16_t accent,uint16_t dim){
    const char* tabs[]={"速记","今天","以后","已完成"};
    c.fillScreen(bg);
    auto label=[&](int x,int y,const char* text,uint16_t color,int size=12,int right=232){
        c.setCursor(x,y);c.setTextColor(color,bg);zh::line(c,text,right,size);
    };
    int i=b.id(b.cursor);
    if(b.mode==Confirm && i>=0){
        label(8,7,b.tab==Quick?"删除速记？":"删除待办？",accent,16);
        label(8,40,b.items[i].text.c_str(),fg,16);
        label(8,90,"删除后不可恢复",dim);
        label(8,113,"回车 删除   GO 保留",fg);
        return;
    }
    if(b.mode==Detail && i>=0){
        label(8,5,b.tab==Quick?"速记详情":"待办详情",fg,16);
        char pos[36];
        snprintf(pos,sizeof(pos),"%s %d/%d",tabs[b.tab],b.offset/3+1,(b.lines()+2)/3);
        label(132,8,pos,accent);
        const char* p=b.items[i].text.c_str();
        for(int j=0;*p && j<b.offset+3;++j){
            size_t n=zh::prefix(p,224,16);
            if(j>=b.offset)label(8,28+(j-b.offset)*21,std::string(p,n).c_str(),fg,16);
            p+=n;
        }
        label(8,96,b.tab==Quick?"T 转为今天待办  E 编辑":b.tab==Done?"E 编辑  列表回车恢复":
              b.tab==Today?"M 移到以后   E 编辑":"M 移到今天   E 编辑",accent);
        label(8,113,"上下 翻页  退格 删除  GO 返回",dim);
        return;
    }
    const int x[]={8,61,115,168};
    for(int k=0;k<4;++k){
        bool sel=k==b.tab;
        label(x[k],sel?4:6,tabs[k],sel?accent:dim,sel?16:12);
        if(sel)c.drawFastHLine(x[k],22,k==3?48:32,accent);
    }
    const int n=b.visible();
    if(!n){
        const char* empty[]={"还没有速记","今天没有待办","暂无延期事项","暂无已完成事项"};
        label(8,39,empty[b.tab],fg,16);
        label(8,68,b.tab==Quick?"按 1 记下一个想法":b.tab==Done?"完成的待办会显示在这里":"按 1 添加待办",accent);
    }else{
        const int first=std::min(std::max(0,b.cursor-1),std::max(0,n-3));
        for(int j=first;j<n && j<first+3;++j){
            const auto& a=b.items[b.id(j)];
            int y=29+21*(j-first);
            c.setCursor(8,y);zh::row(c,j==b.cursor,fg,bg);
            // Completion and priority are independent, including on inverted rows.
            const auto ink=j==b.cursor?bg:(a.star?accent:fg);
            if(b.tab!=Quick){
                c.drawRect(14,y+2,12,12,ink);
                if(a.done){
                    c.drawLine(16,y+7,19,y+10,ink);
                    c.drawLine(19,y+10,24,y+4,ink);
                }
            }
            if(a.star){
                const int px=b.tab==Quick?15:32;
                c.fillRect(px,y+2,7,8,ink);
                c.fillRect(px,y+10,2,2,ink);
                c.fillRect(px+5,y+10,2,2,ink);
            }
            c.setCursor(b.tab==Quick?29:45,y);
            zh::line(c,a.text.c_str(),228,16);
        }
    }
    if(b.ramOnly)label(8,96,"仅在内存，断电丢失",accent);
    else if(b.unsaved)label(8,96,"未写入，仅内存  R 重试",accent);
    else if(*b.notice)label(8,96,b.notice,accent);
    else {
        char status[64];
        snprintf(status,sizeof(status),"%d/%d  %s",n?b.cursor+1:0,n,
                 b.tab==Quick?"回车 详情  2 置顶":b.tab==Done?"回车 恢复  D 详情":"回车 完成  D 详情  2 置顶");
        if(n)label(8,96,status,accent);
        else {
            snprintf(status,sizeof(status),"机身已用 %u / %d 条",unsigned(b.items.size()),limit);
            label(8,96,status,accent);
        }
    }
    label(8,113,b.tab==Done?"左右 切换   GO 返回":"1 新建  左右 切换  GO 返回",fg);
}
}
