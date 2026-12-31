"""Exercise daily navigation, clock and backlight code from the actual firmware."""
from pathlib import Path
import re,subprocess,tempfile
root=Path(__file__).resolve().parents[2]
s=(root/'main/main.cpp').read_text()
def fn(name):
    m=re.search(r'^\w[\w :*]*\b'+name+r'\([^;{}]*\)\n\{',s,re.M)
    assert m,name
    return s[m.start():s.index('\n}',m.end())+2]+'\n'
code='''
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdint>
'''
for name in ('Screen','Key','TimeoutMode','TimeMode'):
    code+=re.search('^enum class '+name+' .*',s,re.M)[0]+'\n'
code+=s[s.index('struct KeyEvent {'):s.index('struct FileEntry {')]
code+='''
Screen screen=Screen::Launcher;
bool dailyHome=true,dirty=false,display_off=false,display_dim=false,power_save=false;
bool battery_charge_likely=false,speed_paused=false,playing=false,clockSet=false;
int clock_seconds=0,level=81,launcher_index=0,opened=-1;
uint32_t clock_base_ms=0,last_input_ms=0;
constexpr int LAUNCHER_APP_COUNT=15;
TimeoutMode timeout_mode=TimeoutMode::Normal;
struct {struct {int value=90;void setBrightness(int x){value=x;}} Display;
 uint32_t now=0;uint32_t millis(){return now;}} M5;
int batteryPercent(){return level;}
void blockInput(int){} void pulseUi(){} void scanMusic(){}
void resumeContext(){opened=99;}
void openLauncherApp(int i){opened=i;}
namespace reader_catalog {bool keepAwake(bool active,bool paused){return active&&!paused;}}
'''
for name in ('keyFromName','shortcutChar','setBrightnessNormal','wakeDisplay','elapsedClockSeconds','updatePower'):
    code+=fn(name)
h=fn('handleKey')
code+='void press(const char* k){KeyEvent ev{!strcmp(k,"GO")?Key::Home:keyFromName(k),k};\n'
code+=h[h.index('    const bool has_shortcut_char'):h.index('    if (screen == Screen::VideoList) {')]
code+=h[h.index('    if (screen == Screen::Launcher) {'):h.index('    if (screen == Screen::Plaud) {')]
code+='''
}
int main(){
 press("enter");assert(!dailyHome && opened==-1);
 press("up");assert(launcher_index==14);press("enter");assert(opened==14);
 press("left");assert(dailyHome);press("c");assert(opened==4);
 press("a");assert(!dailyHome);press("esc");assert(dailyHome);
 press("GO");assert(screen==Screen::MusicList);
 screen=Screen::Launcher;
 for(auto profile:{TimeoutMode::Short,TimeoutMode::Normal,TimeoutMode::Long}){
    timeout_mode=profile;
    const unsigned off=profile==TimeoutMode::Short?30000:profile==TimeoutMode::Normal?60000:180000;
    last_input_ms=UINT32_MAX-1000;
    M5.now=last_input_ms+off/2+1;updatePower();assert(display_dim && !display_off);
    press("enter");assert(!display_dim && dailyHome && M5.Display.value==90);
    M5.now=last_input_ms+off+1;updatePower();assert(display_off);
    press("enter");assert(!display_off && dailyHome);
    screen=Screen::RecorderRecording;M5.now=last_input_ms+off/2+1;updatePower();assert(!display_dim);
    screen=Screen::Launcher;
 }
 timeout_mode=TimeoutMode::Normal;playing=true;
 M5.now=last_input_ms+10001;updatePower();assert(display_dim);
 M5.now=last_input_ms+30001;updatePower();assert(display_off);
 screen=Screen::ReaderSpeed;updatePower();assert(!display_off && !display_dim);
 screen=Screen::Launcher;playing=false;clockSet=true;
 clock_seconds=86399;clock_base_ms=M5.now;M5.now+=1000;
 assert(elapsedClockSeconds()%86400==0);
 dirty=false;updatePower();assert(dirty);dirty=false;updatePower();assert(!dirty);
 level=14;updatePower();assert(dirty);dirty=false;
 battery_charge_likely=true;M5.now+=501;updatePower();assert(!dirty);
 M5.now+=59999;updatePower();assert(dirty);
 puts("PASS daily navigation, wake-only, wrap-safe idle, 3 profiles, recorder, music and speed reader");
}
'''
with tempfile.TemporaryDirectory() as d:
    Path(d,'test.cpp').write_text('#include <initializer_list>\n'+code)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','test.cpp','-o','test'],cwd=d,check=True)
    subprocess.run(['./test'],cwd=d,check=True)
