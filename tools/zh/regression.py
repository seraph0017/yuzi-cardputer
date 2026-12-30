"""Verify render-only scope, then run existing synthetic audio fixtures on this candidate."""
import subprocess,re,os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
base='a68277ba61889c71b1d9ffbf09ef886f3e0e3a5a'
def old(path):
    return subprocess.check_output(['git','show',base+':'+path],cwd=root).decode()
def function(src,name):
    i=re.search(r'^\w[\w :"*]*\b'+name+r'\([^;{}]*\)\n\{',src,re.M)
    assert i,name
    return src[i.start():src.index('\n}',i.end())+2]
fw=(root/'main/main.cpp').read_text()
original=old('main/main.cpp')
for name in ('handleKey','pollKey','keyFromName','app_main','themeName','soundName','timeoutName',
             'loadConfig','saveConfig','startRecording','consumeCompletedMic','stopRecording',
             'finishRecordingStop','updateRecording','saveCapturedRecording','prepareVoiceOutput',
             'startRecordingPlayback','readNextRecPlayChunk','updateRecordingPlayback','applyVolume',
             'startConnections','stopConnections','saveNewNote','saveExistingNote'):
    assert function(fw,name)==function(original,name),name
for a,b in [('namespace advdin {','void draw() {\n    canvas.fillScreen(uiBg());')]:
    i=fw.index(a);j=fw.index(b,i)
    assert fw[i:j]==original[original.index(a):original.index(b,original.index(a))]
for name in ['main/mic_matrix.h','main/mic_stats.h','main/audio_probe.h','main/note_store.cpp',
             'main/persistence.cpp','main/plaud_session.cpp','main/games_core.cpp','partitions.csv',
             'components/M5Unified/src/utility/Mic_Class.cpp','components/M5Unified/src/utility/yuzi_rx_tap.hpp']:
    assert (root/name).read_text()==old(name),name
assert len(re.findall(r'"\[[^\]]+\] [^"]+"',function(fw,'drawLauncher')))==15
print('PASS GPIO46, capture/playback, configuration, key handling, storage and partitions match verified baseline',flush=True)
os.chdir(root.parent)
for name in ['check_capture.py','check_voice_roundtrip.py','check_gpio46.py']:
    code=Path(name).read_text().replace('pocket-voice-fix','pocket-zh-layout').replace('pocket-mic-gpio46','pocket-zh-layout')
    if name=='check_capture.py':
        code=code.replace("('pocket-audio-diag','pocket-zh-layout')","('pocket-zh-layout',)")
        code=code.replace("folder.endswith('fix')","folder.endswith('zh-layout')").replace('#include "audio_probe.h"','#include "audio_probe.h"\n#include "mic_stats.h"')
    elif name=='check_voice_roundtrip.py':
        code=code.replace('#include <sys/stat.h>','#include "mic_stats.h"\n#include <sys/stat.h>')
    else:
        code=code.replace('#include "mic_matrix.h"','#include "mic_matrix.h"\n#include "zh_ui.h"')
        code=code.replace('struct Canvas {','''struct Canvas {
 int getCursorX(){return x;} int getCursorY(){return 96;}
 int getTextSizeX(){return size;} int width(){return 240;} int height(){return 135;}
 struct Style{unsigned fore_rgb888,back_rgb888;};
 Style getTextStyle(){return {0xffffff,0};}
 void fillRect(int a,int b,int w,int h,int){assert(a+w<=240&&b+h<=135);}
 void drawRect(int a,int b,int w,int h,int c){fillRect(a,b,w,h,c);}
 void drawFastHLine(int a,int b,int w,int c){fillRect(a,b,w,1,c);}''')
    exec(compile(code,name,'exec'),{})
