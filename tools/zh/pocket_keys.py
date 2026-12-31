"""Actual launcher, routing and main-loop persistence snippets on a synthetic volume."""
from pathlib import Path
import re,subprocess,tempfile
root=Path(__file__).resolve().parents[2]
s=(root/'main/main.cpp').read_text()
def fn(name):
    m=re.search(r'^\w[\w :*]*\b'+name+r'\([^;{}]*\)\n\{',s,re.M)
    assert m,name
    return s[m.start():s.index('\n}',m.end())+2]+'\n'
code='''
#include "pocket_log.h"
#include <cassert>
#include <cstdio>
'''
for name in ('Screen','Key'):
    code+=re.search('^enum class '+name+' .*',s,re.M)[0]+'\n'
code+=s[s.index('struct KeyEvent {'):s.index('struct FileEntry {')]
code+='''
pocket::Board pocketBoard;
pocket::Store pocketDisk(".");
bool dailyHome=true;
bool pocketRequest=false,pocketLoaded=false,dirty=false,display_off=false,display_dim=false;
bool playing=false,mic_pending=false,rec_save_pending=false,rec_play_file=false,connection_upload_active=false;
bool mounted=true;
const char* VOICE_STORE_LABEL="voice";
int ESP_OK=0;
size_t remaining=1024*1024;
bool esp_spiffs_mounted(const char*){return mounted;}
int esp_spiffs_info(const char*,size_t* t,size_t* u){*t=2*1024*1024;*u=*t-remaining;return 0;}
Screen screen=Screen::Launcher;
unsigned last_input_ms=0;
struct {unsigned millis(){return 50;}} M5;
void wakeDisplay(){display_off=false;}
void blockInput(int){}
'''
code+=fn('keyFromName')+fn('shortcutChar')+fn('servicePocketLog')
code+=fn('processPersistence').split('    // Internal flash writes')[0]+'}\n'
code+=fn('handleOneButtonCapture').split("    if (c == 'r' || c == 'v')")[0]+'return false;}\n'
h=fn('handleKey')
code+='void handleKey(KeyEvent ev){\n'+h[h.index('    if (screen==Screen::PocketLog) {'):h.index('    const bool has_shortcut_char')]+'handleOneButtonCapture(ev);}\n'
code+='''
int main(){
 auto key=[](const char* k){handleKey({!strcmp(k,"GO")?Key::Home:keyFromName(k),k});};
 for(bool* busy:{&playing,&mic_pending,&rec_save_pending,&rec_play_file,&connection_upload_active,&pocketBoard.pending}){
    *busy=true;processPersistence();
    assert(!pocketLoaded && !pocketBoard.ramOnly && !pocketRequest);
    *busy=false;
 }
 processPersistence();assert(pocketLoaded && !pocketBoard.ramOnly);
 pocketLoaded=false;
 key("Q");assert(pocketRequest && screen==Screen::PocketLog);servicePocketLog();assert(pocketLoaded);
 for(auto k:{"1","y","u","z","i","1","enter"})key(k);
 assert(pocketBoard.pending && access("YZA.DAT",F_OK)!=0);
 servicePocketLog();assert(!pocketBoard.unsaved);
 key("enter");key("t");remaining=10000;servicePocketLog();assert(pocketBoard.unsaved);
 remaining=1024*1024;key("r");servicePocketLog();assert(!pocketBoard.unsaved);
 key("GO");assert(screen==Screen::Launcher);
 pocketBoard={};pocketLoaded=false;key("t");servicePocketLog();
 assert(pocketBoard.visible()==1 && pocketBoard.items[0].text=="鱼籽");
 key("enter");mic_pending=true;servicePocketLog();assert(pocketBoard.unsaved);
 mic_pending=false;key("r");servicePocketLog();assert(!pocketBoard.unsaved);
 key("GO");pocketBoard={};pocketLoaded=false;mounted=false;key("q");servicePocketLog();
 assert(pocketBoard.ramOnly && !pocketLoaded);
 puts("PASS Q/T, actual dispatch, deferred write, quota and audio guards, retry, reopen, unavailable");
}
'''
with tempfile.TemporaryDirectory() as d:
    Path(d,'keys.cpp').write_text('#include <unistd.h>\n'+code)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',root/'main','keys.cpp',root/'main/pocket_log.cpp','-o','keys'],cwd=d,check=True)
    subprocess.run(['./keys'],cwd=d,check=True)
