"""Render original and revised launchers with the actual firmware draw functions."""
from pathlib import Path
import subprocess,tempfile,sys
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[2]
baseline='b094605eb50e226d2f88ba11a5f9efa7ba56c43a'
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
def source(rel,before):
    if before:return subprocess.check_output(['git','show',baseline+':'+rel],cwd=root)
    return (root/rel).read_bytes()

def render(before):
    folder=out/('before' if before else 'after')
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        for f in ['zh_ui.h','zh_font.h','zh_labels.h','main.cpp']:
            (d/f).write_bytes(source('main/'+f,before))
        harness=(root/'tools/zh/verify.py').read_text().split("code+=r'''\nint main(){")[0]
        scope={'__file__':str(root/'tools/zh/verify.py')}
        exec(harness.replace("main=root/'main'","main=Path("+repr(t)+")"),scope)
        code=scope['code']
        code=code.replace('int batteryPercent(){return 86;}','int batteryPercent(){return 100;}')
        code+=r'''
int main(){
    char name[48];
    for(int theme=0;theme<4;++theme)for(int charging=0;charging<2;++charging)
    for(int app=0;app<15;++app)for(int resume=0;resume<10;++resume){
        theme_mode=ThemeMode(theme);
        battery_charge_likely=charging;
        launcher_index=app;
        last_resume_target=ResumeTarget(resume);
        drawLauncher();
#ifndef OLD
        assert(canvas.getCursorX()<=230);
        // Empty outer border, all 15 choices and all scroll positions.
        for(int y=0;y<135;y++)for(int x=0;x<240;x++)
            if(x<8 || x>=232 || y<6 || y>=125)assert(canvas.pixels[y][x]==uiBg());
        for(int sep:{23,24,25,46,47,68,69,90,91,92,93,94,108,109,110,111,112})
            for(int x=0;x<240;x++)assert(canvas.pixels[sep][x]==uiBg());
        const int selected=app==0?0:app==14?2:1;
        const int top=26+22*selected;
        for(int x=8;x<232;x++){
            assert(canvas.pixels[top][x]!=uiBg());
            assert(canvas.pixels[top+19][x]!=uiBg());
        }
        for(int y=top;y<top+20;y++)for(int x:{8,9,10,11,12,13,226,227,228,229,230,231})
            assert(canvas.pixels[y][x]!=uiBg());
        assert(zh::width(resumeName(),12)+zh::width("2/S   左 首页  Q 速记  T 待办",12)<=220);
        assert(zh::width("回车 打开  R 录音  N 笔记  M 播放",12)<=220);
#endif
        if(theme==0 && !charging && resume==3){
            snprintf(name,sizeof(name),"%02d",app+1);
            canvas.save(name);
        }
    }
}
'''
        # Force an identical battery state and resume context in both builds.
        code=code.replace('return 3600;','return 3000;')
        if before:code='#define OLD\n'+code
        (d/'menu.cpp').write_text(code)
        subprocess.run(['c++','-std=c++17','-Wall','-Werror','-O2','menu.cpp','-o','menu'],cwd=d,check=True)
        subprocess.run([d/'menu'],cwd=folder,check=True)
    screens=[]
    for i in range(1,16):
        ppm=folder/('%02d.ppm'%i)
        im=Image.open(ppm).convert('RGB')
        assert im.size==(240,135)
        im.save(ppm.with_suffix('.png'))
        screens.append(im)
        ppm.unlink()
    return screens

a=render(True);b=render(False)
def sheet(items,cols,filename,scale):
    w,h=240,135
    board=Image.new('RGB',(cols*248+8,((len(items)+cols-1)//cols)*143+8),'#242a32')
    for i,im in enumerate(items):board.paste(im,(8+i%cols*248,8+i//cols*143))
    if scale!=1: board=board.resize((board.width*scale,board.height*scale),Image.Resampling.NEAREST)
    board.save(out/filename)
sheet([im for i in (0,3,12,14) for im in (a[i],b[i])],2,'compare.png',3)
sheet(b,3,'all-15.png',2)
sheet([im for i in range(15) for im in (a[i],b[i])],2,'compare-15.png',2)
for name,ims in [('before',a),('after',b)]:
    print(name,'last non-background pixels:',sorted(set(im.getbbox()[3]-1 for im in ims)))
print('PASS 15 positions x 10 resume labels x 4 themes x 2 battery states per build; selection padding, row gaps, outer margins, pixel snapshots')
