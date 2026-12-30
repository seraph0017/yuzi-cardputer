#include "zh_ui.h"
#include "zh_labels.h"
#include "plaud_app.h"
#include <cstdio>
namespace plaud {
static Session session;
static std::string input,status;
static bool discard=false;
static uint32_t tick=0;
void enter(){discard=false;status.clear();}
bool update(uint32_t now){if(session.running&&now/1000!=tick){tick=now/1000;return true;}return false;}
bool handle(Input key,char c,uint32_t now,const char* directory){
 if(key==Input::Back){
  if(session.exists&&(session.running||session.dirty||!input.empty())&&!discard){discard=true;status="BACK AGAIN: DISCARD RAM";return false;}
  if(session.running||session.dirty){session=Session();input.clear();}return true;
 }
 discard=false;
 if(key==Input::Home){
  if(session.running){
   if(!input.empty()){if(!session.add(now,input)){status="NOTE LIMIT: CLEAR INPUT FIRST";return false;}input.clear();}
   session.stop(now);session.save(directory);status=session.dirty?"UNSAVED - ENTER RETRY":"SAVED / IMPORT ON MAC";return false;
  }
  if(session.dirty){status="ENTER RETRY / BACK DISCARD";return false;}
  return true;
 }
 if(key==Input::Ok){
  if(!session.exists||(!session.running&&!session.dirty)) {
   session.start(now,input);input.clear();session.save(directory);status="SESSION ONLY; RECORD ON PLAUD";
  }else if(session.running){
   if(session.add(now,input)){input.clear();session.save(directory);status=session.dirty?"RAM ONLY - RETRY AT END":"NOTE/MARK SAVED";}
   else status="SESSION FULL / GO END";
  }else{session.save(directory);status=session.dirty?session.error:"SAVED / IMPORT ON MAC";}
 }else if(key==Input::Backspace){if(!input.empty())input.pop_back();}
 else if(c>=' '&&c<='~'&&input.size()<(session.running?96u:48u))input.push_back(c);
 return false;
}
void draw(LGFX_Sprite& c,const Palette& p,uint32_t now){
 c.fillScreen(p.background);c.setTextColor(p.foreground,p.background);c.setTextSize(2);c.setCursor(8,7);
 if(session.running){uint32_t seconds=session.elapsed(now)/1000;c.printf("PLAUD %02lu:%02lu",static_cast<unsigned long>(seconds/60),static_cast<unsigned long>(seconds%60));}
 else zh::line(c,"PLAUD 标记");
 c.setTextSize(1);c.setTextColor(p.dim,p.background);c.setCursor(8,24);
 zh::fmt(c,"%s / %u 条标记",!session.exists?"会话就绪":session.dirty?"仅内存":"卡内笔记",static_cast<unsigned>(session.entries.size()));
 c.setTextSize(2);c.setTextColor(p.foreground,p.background);c.setCursor(8,38);zh::fmt(c,"%s",input.empty()?(session.running?"[新笔记 / 标记]":session.exists?session.title.c_str():"会话名称"):input.substr(0,zh::prefix(input.c_str(),220,16)).c_str());
 c.setCursor(8,57);const auto split=zh::prefix(input.c_str(),220,16);if(input.size()>split)zh::line(c,input.c_str()+split);
 c.setTextSize(1);c.setTextColor(p.accent,p.background);c.setCursor(8,79);zh::fmt(c,"%s",status.empty()?"录音请按 PLAUD 设备按键":zh::label(status.c_str()));
 c.setTextColor(p.dim,p.background);c.setCursor(8,zh::statusY);zh::line(c,session.running?"回车 笔记或标记   GO 结束会话":"回车 开始或重试   GO 返回");
 c.setCursor(8,zh::footerY);zh::line(c,"本机不控制外部录音设备");c.pushSprite(0,0);
}
}
