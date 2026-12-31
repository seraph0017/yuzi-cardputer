"""Native 240x135 preview of actual draw functions, with synthetic state only."""
from pathlib import Path
import re,sys,tempfile,subprocess
root=Path(__file__).resolve().parents[2]
main=root/'main'
s=(main/'main.cpp').read_text()
def function(name):
    m=re.search(r'^\w[\w :*]*\b'+name+r'\([^;{}]*\)\n\{',s,re.M)
    assert m,name
    return s[m.start():s.index('\n}',m.end())+2]+'\n'
code=r'''
#include "zh_ui.h"
#include "zh_labels.h"
#include <cassert>
#include <cmath>
#include <vector>
#include <fstream>
#include <cstdio>
struct Surface {
    unsigned short pixels[135][240]={};
    struct Style {uint32_t fore_rgb888,back_rgb888;} st;
    int x=0,y=0,size=1;
    int getCursorX(){return x;} int getCursorY(){return y;}
    int getTextSizeX(){return size;} int width(){return 240;} int height(){return 135;}
    Style getTextStyle(){return st;}
    void setTextSize(int n){size=n;}
    void setTextColor(uint16_t f,uint16_t b){
        auto rgb=[](unsigned v){return ((v&0xf800)<<8)|((v&0x07e0)<<5)|((v&31)<<3);};
        st={rgb(f),rgb(b)};
    }
    void setCursor(int a,int b){x=a;y=b;}
    void fillRect(int a,int b,int w,int h,uint16_t col){
        assert(a>=0 && b>=0 && a+w<=240 && b+h<=135 && w>=0 && h>=0);
        for(int j=b;j<b+h;j++)for(int i=a;i<a+w;i++)pixels[j][i]=col;
    }
    void fillScreen(uint16_t c){fillRect(0,0,240,135,c);}
    void drawFastHLine(int a,int b,int w,uint16_t c){fillRect(a,b,w,1,c);}
    void drawRect(int a,int b,int w,int h,uint16_t c){
        fillRect(a,b,w,1,c);fillRect(a,b+h-1,w,1,c);fillRect(a,b,1,h,c);fillRect(a+w-1,b,1,h,c);
    }
    void drawLine(int a,int b,int x1,int y1,uint16_t c){
        int count=std::max(1,std::max(std::abs(x1-a),std::abs(y1-b)));
        for(int k=0;k<=count;k++)fillRect(a+k*(x1-a)/count,b+k*(y1-b)/count,1,1,c);
    }
    void print(const char* a){zh::line(*this,a);}
    template<class... A>void printf(const char* f,A...args){zh::fmt(*this,f,args...);}
    void pushSprite(int,int){}
    void save(const char* n){
        std::ofstream out(std::string(n)+".ppm",std::ios::binary);out<<"P6\n240 135\n255\n";
        for(auto& row:pixels)for(unsigned u:row){
            out.put(((u>>11)&31)*255/31);out.put(((u>>5)&63)*255/63);out.put((u&31)*255/31);
        }
    }
} canvas;
struct {uint32_t millis() const {return 3600;}} M5;
int launcher_index=3,settings_cursor=1,recorder_cursor=0,notes_cursor=0;
constexpr int LAUNCHER_APP_COUNT=15,REC_RECORD_SECONDS=20;
std::string ram_draft;
bool sd_ready=false;
bool battery_charge_likely=false,display_off=false;
int batteryPercent(){return 86;} int battery_last_mv=4020;
bool settings_cast_editing=false,settings_cast_edit_host=false,power_save=false;
std::string settings_cast_edit_buffer;
bool transfer_stop_required=false;
const char* connection_last_error="none";
const char *cast_host="demo.local",*connection_ap_password="",*cast_last_error="-",*cast_last_path="/demo";
unsigned cast_port=8080,cast_last_code=200;
bool sdUsage(uint64_t*,uint64_t*){return false;}
bool connection_wifi_on=false,connection_http_on=false,connection_upload_active=false,cast_last_ok=true;
int connection_upload_done=1,connection_upload_total=3;
std::vector<std::string> recordings={"REC00001.WAV","REC00002.WAV"};
std::vector<std::string> notes={"NOTE0001.TXT","NOTE0002.TXT"};
std::string pending_delete_name=recordings[0],active_recording_name=recordings[1];
std::string recordingMetaLine(const std::string&){return "WAV  3s  12044B";}
std::string message_title="Record failed",message_body="mic timeout";
bool rec_save_pending=false,rec_write_error=false;
inline constexpr unsigned QUESTION_RATE=16000;
unsigned rec_record_sample_rate=4000;
unsigned rec_requested_seconds=20,rec_target_seconds=20,rec_save_due_ms=4000,rec_started_ms=600;
unsigned rec_samples_written=12000,rec_mic_chunks=12,rec_last_take=1024;
std::vector<int16_t> pcm_chunk(224);
uint32_t recSecondsMsFromSamples(uint32_t n){return n*1000u/rec_record_sample_rate;}
'''
for enum in ['ThemeMode','SoundMode','TimeoutMode','ResumeTarget']:
    code+=re.search('^enum class '+enum+'.*',s,re.M)[0]+'\n'
code+='''
ThemeMode theme_mode=ThemeMode::White;
SoundMode sound_mode=SoundMode::Mid;
TimeoutMode timeout_mode=TimeoutMode::Normal;
ResumeTarget last_resume_target=ResumeTarget::Recorder;
'''
for name in ('uiBg','uiFg','uiDim','uiAccent','uiSignal','themeName','soundName','timeoutName','resumeName','formatBytes','marqueeText','drawCyberAccent','drawBatteryWidget','drawWaveform','formatTenthsSeconds','drawLauncher','drawSettings','drawRecorderList','drawRecorderRecording','drawRecorderDeleteConfirm','drawNotesList','drawMessage','drawConnections'):
    code+=function(name)
code+=r'''
int main(){
 for(size_t i=1;i<sizeof(zhfont::codes)/2;i++) assert(zhfont::codes[i-1]<zhfont::codes[i]);
 assert(zh::width("鱼籽SD",16)==52 && zh::width("录音",10)==20);
 assert(zh::prefix("鱼籽abc",31,16)==3 && zh::prefix("鱼籽abc",32,16)==6);
 assert(zh::index(0x1f680)==-1);
 const char* broken[]={"\xc0\x80","\xe4\xb8","\xed\xa0\x80","\xf4\x90\x80\x80","\x80"};
 for(auto q:broken)assert(zh::next(q)==0xfffd);
 const char* u="鱼籽🚀";assert(zh::next(u)==0x9c7c && zh::next(u)==0x7c7d && zh::next(u)==0x1f680 && !*u);
 // Check every Han glyph in both polarities: preserve ink and 1px counters.
 for(int n:{12,16})for(bool inverse:{false,true}){
    const uint16_t fg=inverse?0:0xffff,bg=inverse?0xffff:0;
    int added=0,ink=0;
    for(unsigned id=95;id<sizeof(zhfont::codes)/2;++id){
        unsigned cp=zhfont::codes[id];
        char text[]={char(224|(cp>>12)),char(128|((cp>>6)&63)),char(128|(cp&63)),0};
        const auto* rows=n==12?zhfont::rows12[id]:zhfont::rows16[id];
        canvas.fillRect(0,0,18,18,0xf800);
        canvas.setCursor(1,1);canvas.setTextColor(fg,bg);
        zh::line(canvas,text,1+n,n);
        assert(canvas.x==1+n);
        for(int y=-1;y<=n;y++)for(int x=-1;x<=n;x++){
            auto pixel=canvas.pixels[y+1][x+1];
            if(x<0||y<0||x==n||y==n){assert(pixel==0xf800);continue;}
            if(rows[y]&(1u<<x)){assert(pixel==fg);++ink;continue;}
            if(x==n-1 || y==n-1 || ((rows[y]<<1)&(rows[y]>>1)&(1u<<x))
               || (y>0 && (rows[y-1]&rows[y+1]&(1u<<x)))) assert(pixel==bg);
            if(pixel!=bg){assert(pixel!=fg);++added;}
        }
    }
    assert(added>ink/5);
    printf("PASS stroke coverage %d px: %d solid, %d shaded\n",n,ink,added);
 }
 for(int i=0;i<15;i++){launcher_index=i;drawLauncher();if(i==3)canvas.save("menu");}
 for(int i=0;i<9;i++){settings_cursor=i;drawSettings();if(i==1)canvas.save("settings");}
 for(int k=0;k<4;k++){theme_mode=ThemeMode(k);drawLauncher();drawSettings();drawRecorderList();}
 theme_mode=ThemeMode::White;
 drawRecorderList();canvas.save("voice");
 drawRecorderDeleteConfirm();canvas.save("delete");
 drawNotesList();canvas.save("notes");
 drawMessage();canvas.save("error");
 message_title="Record saved";message_body="REC00002.WAV\n3.0 sec\nMAN +12ms";drawMessage();canvas.save("saved");
 for(size_t i=0;i<pcm_chunk.size();++i)pcm_chunk[i]=int(4500*std::sin(0.4*i)*std::cos(0.07*i));
 drawRecorderRecording();canvas.save("recording");
 rec_save_pending=true;drawRecorderRecording();
 drawConnections();canvas.save("transfer");
 connection_wifi_on=true;drawConnections();
 canvas.setTextSize(2);
 for(int x=0;x<240;x++){
    canvas.setCursor(x,113);zh::line(canvas,"鱼籽录音测试0123456789.WAV🚀");assert(canvas.x<=240);
 }
 assert(zh::width("回车 回放   退格 删除   GO 返回",12)<=224);
 puts("PASS actual UI functions: 15 launcher positions, 9 settings, 4 themes, no-SD, transfer, messages, capture, delete, notes, edge clipping and UTF-8");
}
'''
# Check all literal Chinese footers at the real horizontal budget.
footers=0
for source in [s,(main/'games_app.cpp').read_text(),(main/'plaud_app.cpp').read_text()]:
    lines=source.splitlines()
    for i,ln in enumerate(lines):
        if "zh::footerY" not in ln and not re.search(r'(?:setCursor\(\s*\d+,\s*12[0-5]\)|text\(c,\d+,12[0-5],)',ln):continue
        pair=ln if 'zh::line(' in ln or 'text(c,' in ln else ln+' '+(lines[i+1] if i+1<len(lines) else '')
        for msg in re.findall(r'"([^"]*[一-鿿][^"]*)"',pair):
            pixels=sum(6 if ord(c)<128 else 12 for c in msg)
            assert pixels<=224,(msg,pixels)
            footers+=1
assert footers>=20
print('PASS Chinese literal footers',footers)
embedded=set((main/'zh_font.h').read_text().split('codes[] = {')[1].split('};')[0].split(','))
for f in [*main.glob('*.cpp'),*main.glob('*.h')]:
    if f.name=='zh_font.h':continue
    for ch in set(re.findall(r'[\u3000-\u9fff\uff01-\uff60]',f.read_text())):
        assert str(ord(ch)) in embedded,ch
with tempfile.TemporaryDirectory() as d:
    Path(d,'ui.cpp').write_text(code)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',main,'ui.cpp','-o','ui'],cwd=d,check=True)
    subprocess.run(['./ui'],cwd=d,check=True)
    if len(sys.argv)>1:
        from PIL import Image
        out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
        grid=Image.new('RGB',(3*240+4*8,3*135+4*8),'#232833')
        for i,name in enumerate('menu voice settings notes recording saved transfer delete error'.split()):
            screen=Image.open(Path(d,name+'.ppm'))
            screen.save(out/(name+'.png'))
            grid.paste(screen,(8+(i%3)*248,8+(i//3)*143))
        grid.resize((grid.width*2,grid.height*2),Image.Resampling.NEAREST).save(out/'yuzi-zh.png')
