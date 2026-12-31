"""Host-render firmware page bodies using efont/GLCD pixels and synthetic application state."""
from pathlib import Path
from PIL import Image
import subprocess,sys,tempfile,re
here=Path(__file__).resolve().parent
root=here.parents[1]
out=Path(sys.argv[1]).resolve()
old='b094605eb50e226d2f88ba11a5f9efa7ba56c43a'
def source(name,prior):
    if prior:return subprocess.check_output(['git','show',old+':main/'+name],cwd=root).decode()
    return (root/'main'/name).read_text()
def setup(prior,d):
    for name in ('zh_ui.h','zh_font.h','zh_labels.h','main.cpp'):
        text=source(name,prior)
        if name=='zh_ui.h' and prior:
            text=text.replace('    const auto& st=c.getTextStyle();','    c.recordCell(x,y,n,std::min(width(text,n),right-x),text,width(text,n)>right-x);\n    const auto& st=c.getTextStyle();')
        (d/name).write_text(text)
    head=(here/'verify.py').read_text().split("code+=r'''\nint main(){")[0]
    env={'__file__':str(here/'verify.py')}
    exec(head.replace("main=root/'main'","main=Path("+repr(str(d))+")"),env)
    code=env['code'].replace('void pushSprite(int,int){}','int pushes=0;void pushSprite(int,int){++pushes;}')
    code=code.replace('struct Surface {',r'''
#include <set>
#include <sys/stat.h>
#define PROGMEM
#include "glcdfont.h"
struct Surface {
    struct Cell{int x,y,w,h;std::string text;};
    std::vector<Cell> cells;
    std::string page;
    int overlap=0,edge=0,clipped=0,fills=0,fillsTotal=0;
    bool checking=false;
    void recordCell(int a,int b,int h,int w,const char* s,bool cut){
        if(!checking||!w)return;
#ifndef OLD
        if(b==113 || b==96) {
            if (cut && page!="habits-manage") fprintf(stderr,"FOOTER TRUNCATED %s %s\n",page.c_str(),s);
            assert(!cut || page=="habits-manage");
        }
#endif
        if(cut){++clipped;if(fills==1)fprintf(stderr,"CUT %s: %.80s\n",page.c_str(),s);}
        if(a<0||b<0||a+w>240||b+h>127){
           if(fills==1)fprintf(stderr,"EDGE %s %d,%d %dx%d %s\n",page.c_str(),a,b,w,h,s);
           ++edge;
        }
        for(auto& z:cells)if(a<z.x+z.w&&z.x<a+w&&b<z.y+z.h&&z.y<b+h){
            if(fills==1)fprintf(stderr,"HIT %s %s <> %s y%d/%d\n",page.c_str(),s,z.text.c_str(),b,z.y);
            ++overlap;
        }
        cells.push_back({a,b,w,h,s});
    }
''').replace('void fillScreen(uint16_t c){','void fillScreen(uint16_t c){++fills;++fillsTotal;cells.clear();')
    code=code.replace('void print(const char* a){zh::line(*this,a);}',r'''
    void print(const char* a){
        recordCell(x,y,8*size,6*size*strlen(a),a,false);
        while(*a){
           unsigned ch=(unsigned char)*a++;
           for(int k=0;k<6;k++)for(int j=0;j<8;j++)
             fillRect(x+k*size,y+j*size,size,size,zh::rgb(k<5&&(font[5*ch+k]&(1<<j))?st.fore_rgb888:st.back_rgb888));
           x+=size*6;
        }
    }
    void print(char a){char b[]={a,0};print(b);}
    void println(const char* a){print(a);x=0;y+=8*size;}
''').replace('zh::fmt(*this,f,args...);','char buf[256];snprintf(buf,sizeof buf,f,args...);print(buf);')
    code=code.replace('int batteryPercent(){return 86;}','int batteryPercent(){return 100;}')
    code=code.replace('int launcher_index=3,','int launcher_index=0,')
    src=env['s']
    for kind in ['TimeMode','TimeSetField','SpeedMode']:
        code+=re.search('^enum class '+kind+'.*',src,re.M)[0]+'\n'
    for header in ('zh_input.h','zh_pinyin.h'):
        (d/header).write_text(source(header,prior))
    code+='#include "zh_input.h"\nzhinput::Editor ime;\n'
    code+=(here/'pages_fixture.inc').read_text()
    for header in ('pocket_view.h','pocket_log.h'):
        (d/header).write_text(source(header,prior))
    code+='#include "pocket_view.h"\npocket::Board pocketBoard; bool pocketLoaded=true;\n'
    code+=env['function']('drawTextEditor')+env['function']('drawPocketLog')
    (d/'daily_home.h').write_text(source('daily_home.h',prior))
    code+='#include "daily_home.h"\n'
    for header in ('voice_view.h','voice_link.h'):
        (d/header).write_text(source(header,prior))
    code+='#include "voice_view.h"\n'
    (d/"home_view.h").write_text(source("home_view.h",prior))
    code+='#include "home_view.h"\n'
    for name in ('utf8TailByChars','lowerExt','fileTypeLabel','drawDashboard','drawRandomizer','drawInboxList','drawInboxDetail','drawHabitsList','drawHabitsStats','drawHabitsManage','drawHabitsDisableConfirm','drawHabitsEdit','drawMusicList','drawMusicInfo','drawMusicPlaying','drawTextLineSmart','drawNotesView','drawNotesEdit','drawNotesDeleteConfirm','drawRecorderPlaying','drawReaderList','drawReaderView','speedModeName','drawReaderSpeed','drawBigTime','timeFieldName','drawTimeApp','drawFilesList','drawFilesDeleteConfirm','drawFilesInfo','drawGnssLab','drawRunning'):
        code+=env['function'](name)
    video=src.split('void drawIfDirty()\n{')[1].split('if (screen == Screen::VideoList) {')[1].split('else if (screen == Screen::Launcher)')[0].split('else if (screen==Screen::Launcher && dailyHome)')[0]
    code+='void drawVideoList(){'+video+'\n'
    game=source('games_app.cpp',prior)
    code+=game[game.index('void text('):game.index('void block(')]
    plaud=source('plaud_app.cpp',prior)
    code+=plaud[plaud.index('void draw('):plaud.rfind('}')]
    code+=r"""
#include "mic_matrix.h"
#include "yuzi_rx_tap.hpp"
namespace advdin {
bool before=true,after=false,ready=true;
bool enabled(){return false;}
}
namespace inputcheck {
using namespace micmatrix;
Result stats[total];
yuzi_rx::Snapshot raw[total];
int idx=0; bool live=true,restored=false;
const char* status="SPEAK";
"""
    start=src.index('void draw() {',src.index('namespace inputcheck {'))
    code+=src[start:src.index('void drawRecorderList()',start)]
    code+=(here/'pages_cases.inc').read_text()
    return code
def run(prior):
    folder=out/('before' if prior else 'after')
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        (d/'test.cpp').write_text(setup(prior,d))
        subprocess.run(['c++','-std=c++17','-Wall','-Werror','-O1','-DOLD' if prior else '-DYUZI_LAYOUT_TEST','-I',root/'main','-I',root/'components/M5Unified/src/utility','-I',root/'components/M5GFX/src/lgfx/Fonts','test.cpp','-o','test'],cwd=d,check=True)
        subprocess.run([d/'test'],cwd=folder,check=True)
    for path in folder.glob('*.ppm'):
        with Image.open(path) as im:
            assert im.size==(240,135)
            if not prior:
                # Inspect actual raster, including pixels outside text-cell metrics.
                if path.stem.startswith('daily-'):
                    from PIL import ImageChops
                    ink=ImageChops.difference(im,Image.new(im.mode,im.size,im.getpixel((0,0))))
                    x,y,r,b=ink.getbbox()
                    assert x>=8 and y>=4 and r<=232 and b<=125,(path,x,y,r,b)
                else:assert im.crop((0,125,240,135)).getbbox() is None,path
                if path.stem in ('habits-empty','habits','habits-disabled','home','home8','home15','habits-manage','habits-stats'):
                    assert im.crop((0,108,240,113)).getbbox() is None,path
                    assert im.crop((0,96,240,108)).getbbox(),path
                    assert im.crop((0,113,240,125)).getbbox(),path
            im.save(path.with_suffix('.png'))
        path.unlink()
    return folder
before=run(True);after=run(False)
assert {p.name for p in before.glob('*.png')}<={p.name for p in after.glob('*.png')}
assert len(list(before.glob('wifi-*.png')))==17
assert len(list(after.glob('wifi-*.png')))==17
assert len(list(after.glob('link-*.png')))==12
assert len(list(after.glob('ask-*.png')))==4
assert len(list(after.glob('bridge-*.png')))==3
assert len(list(after.glob('ime-*.png')))==9
for name in ('empty','phrase','page','committed','english','none','card','full'):
    with Image.open(after/('ime-'+name+'.png')) as im:
        assert im.crop((8,113,232,125)).getbbox(), 'editor missing footer'
        if name in ('phrase','page','card'):
            assert im.crop((18,84,82,100)).getbbox(), 'lost first candidate'
with Image.open(after/'ime-english.png') as im:
    assert im.crop((8,46,58,62)).getbbox() and im.getpixel((59,48))!=(0,0,0), 'split time token'
for name in ('book-long','note-long'):
    with Image.open(after/(name+'.png')) as title:
        assert title.crop((154,5,232,17)).getbbox(), 'lost page number'
for name in ('speed','speed-stream'):
    with Image.open(after/(name+'.png')) as speed:
        assert speed.crop((8,96,110,108)).getbbox(), 'lost reading progress'
for name,y in [('books',30),('notes',30),('settings',43),('voice',26),('files',53),('inbox',44),('video',29)]:
    with Image.open(after/(name+'.png')) as im:
        assert im.getpixel((8,y))==im.getpixel((231,y))!=(0,0,0),name
        assert im.getpixel((7,y))==im.getpixel((232,y))==(0,0,0),name
def grid(files,cols,scale,name):
    img=Image.new('RGB',(cols*248+8,((len(files)+cols-1)//cols)*143+8),'#242a32')
    for i,path in enumerate(files):
        with Image.open(path) as src:img.paste(src,(8+(i%cols)*248,8+(i//cols)*143))
    img.resize((img.width*scale,img.height*scale),Image.Resampling.NEAREST).save(out/name)
grid([d/(n+'.png') for n in ('home','home8','home15') for d in (before,after)],2,3,'compare.png')
grid([after/(n+'.png') for n in ('home','habits-empty','habits-stats','settings','music-empty','books','notes','voice','recording','timer','files','random','transfer','inbox','fix','plaud','games','video','error','saved')],4,2,'pages.png')
grid([after/('wifi-'+n+'.png') for n in ('search','scan','unsupported','manual','pinyin','timeout')],2,3,'overview.png')
grid([after/(n+'.png') for n in ('ask-recording','link-review','link-note','link-task','link-wait','link-answer')],2,3,'voice.png')
grid(sorted(after.glob('*.png')),5,1,'all.png')
assert len(list(after.glob('log-*.png')))==15
grid([after/('wifi-'+n+'.png') for n in ('search','scan','unsupported','manual','pinyin','timeout')],2,3,'overview.png')
grid([after/(n+'.png') for n in ('ask-recording','link-review','link-note','link-task','link-wait','link-answer')],2,3,'voice.png')
grid(sorted(after.glob('log-*.png')),3,2,'pocket.png')
assert len(list(after.glob('daily-*.png')))==11
grid([after/('wifi-'+n+'.png') for n in ('search','scan','unsupported','manual','pinyin','timeout')],2,3,'overview.png')
grid([after/(n+'.png') for n in ('ask-recording','link-review','link-note','link-task','link-wait','link-answer')],2,3,'voice.png')
grid(sorted(after.glob('daily-*.png')),2,2,'daily.png')
for folder in (before,after):
    im=Image.open(folder/'habits-empty.png')
    rows=[j for j in range(90,135) if im.crop((0,j,240,j+1)).getbbox()]
    print(folder.name,'habits bottom ink',max(rows),'bottom margin',134-max(rows))
print('PASS',len(list(before.glob('*.png'))),'before',len(list(after.glob('*.png'))),'after; redraw after poisoned frame identical')
