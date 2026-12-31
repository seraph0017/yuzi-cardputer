"""Verify non-editor boundaries, then run existing synthetic audio fixtures on this candidate."""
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
# Strip only the daily launcher hooks for legacy key and storage comparisons.
def before_daily(body):
    body=body.replace('        if (question::quickStop(ev)) return;\n','')
    if '    if (screen==Screen::VoiceLink) {' in body:
        a=body.index('    if (screen==Screen::VoiceLink) {')
        b=body.index('    if (screen==Screen::PocketLog) {',a)
        body=body[:a]+body[b:]
    body=body.replace("    if (c == 'h') {question::homeMenu();return true;}\n",'')
    body=body.replace('        if (message_title=="Question saved" && ev.key==Key::Two && !strcmp(ev.name,"2")) {question::begin(true);return;}\n','')
    body=body.replace('        if (message_title=="Question saved" && ev.key==Key::One) {question::begin();return;}\n','')
    body=body.replace('if (!connection_wifi_on && !connection_http_on) {','if (!connection_wifi_on || !connection_http_on) {')
    body=body.replace('if (!connection_wifi_on && !connection_http_on) screen = Screen::Launcher;', 'screen = Screen::Launcher;')
    if '        const char shortcut=shortcutChar(ev);' in body:
        a=body.index('        const char shortcut=shortcutChar(ev);')
        b=body.index('        if (ev.key == Key::Up) { launcher_index',a)
        body=body[:a]+body[b:]
    if '    if (screen==Screen::Launcher && dailyHome && !pocketLoaded' in body:
        a=body.index('    if (screen==Screen::Launcher && dailyHome && !pocketLoaded')
        b=body.index('    if (screen==Screen::PocketLog)',a)
        body=body[:a]+body[b:]
    return body.replace('clockSet=true; clock_seconds =','clock_seconds =')
# Compare the input branch separately against the previous pinyin candidate.
prev=subprocess.check_output(['git','show','701a499:main/main.cpp'],cwd=root).decode()
for name in ('handleOneButtonCapture','handleKey','processPersistence'):
    body=before_daily(function(fw,name))
    if name=='handleOneButtonCapture':
        body=body.replace("if (c == 'r' || c == 'v')", "if (c == 'r')").replace("startRecording(&err, c == 'v')", "startRecording(&err)")
        body=body[:body.index("    if (c=='q' || c=='t')")]+body[body.index("    if (c == 'r')"):]
    elif name=='handleKey':
        body=body[:body.index('    if (screen==Screen::PocketLog) {')]+body[body.index('    const bool has_shortcut_char'):]
    else:
        body=body.replace('    if (screen==Screen::PocketLog) {servicePocketLog();return;}\n','')
    assert body==function(prev,name),name
def outside_notes(src):
    body=before_daily(function(src,'handleKey'))
    if '    if (screen==Screen::PocketLog) {' in body:
        a=body.index('    if (screen==Screen::PocketLog) {')
        b=body.index('    const bool has_shortcut_char',a)
        body=body[:a]+body[b:]
    start=body.index('    if (screen == Screen::NotesList) {')
    end=body.index('    if (screen == Screen::NotesDeleteConfirm) {',start)
    # Limit the exclusion to the two edited blocks plus the editor reset.
    view=body[body.index('    if (screen == Screen::NotesView) {'):body.index('    if (screen == Screen::NotesEdit) {')]
    view=view.replace('                ime = {};\n','')
    return (body[:start]+view+body[end:]).replace('    const bool note_tab=screen==Screen::NotesEdit && ev.name && !strcmp(ev.name,"tab");\n','').replace(' && !note_tab)',')')
assert outside_notes(fw)==outside_notes(original)
poll=function(fw,'pollKey')
assert poll.replace('    if (!raw.pressed) {\n        if (screen==Screen::VoiceLink && last_key_name==keyNameFromRaw(raw)) last_key_name="";\n        return {};\n    }','    if (!raw.pressed) return {};')==function(original,'pollKey')
for name in ('keyFromName','themeName','soundName','timeoutName',
             'loadConfig','saveConfig','consumeCompletedMic','stopRecording',
             'updateRecording','prepareVoiceOutput',
             'startRecordingPlayback','readNextRecPlayChunk','updateRecordingPlayback','applyVolume',
             'saveNewNote','saveExistingNote'):
    assert function(fw,name)==function(original,name),name
# Preserve the baseline outside the bounded V profile and its two UI outcomes.
start=function(fw,'startRecording')
prior=function(original,'startRecording')
assert start.split('    // Use a single')[0].replace(', bool question = false','')==prior.split('    // Cardputer ADV has no PSRAM')[0]
assert start[start.index('    rec_capture_byte_capacity'):start.index('    const auto previous')] == prior[prior.index('    rec_capture_byte_capacity'):prior.index('    cfg.sample_rate')]
assert start[start.index('    cfg.magnification'):start.index('    rec_requested_seconds = rec_target_seconds')].replace('        M5.Mic.config(previous);\n','')==prior[prior.index('    cfg.magnification'):prior.rindex('    rec_started_ms =')]
assert start[start.rindex('    rec_started_ms ='):]==prior[prior.rindex('    rec_started_ms ='):]
saved=function(fw,'saveCapturedRecording')
assert saved[saved.index('    if (rec_samples_written == 0'):]==function(original,'saveCapturedRecording').split('{\n',1)[1]
finish=function(fw,'finishRecordingStop').replace('rec_record_sample_rate==QUESTION_RATE ? "Question saved" : ','').replace('    rec_requested_seconds = rec_target_seconds = REC_RECORD_SECONDS;\n','')
assert finish==function(original,'finishRecordingStop')
assert function(fw,'app_main').replace('        question::tick();\n','')==function(original,'app_main')
assert 'nvs_flash_erase' not in fw
start=function(fw,'startConnections')
assert start.index('ensureConnectionStack(')<start.index('initSd()')<start.index('esp_wifi_start()')
assert 'transfer_stop_required' in function(fw,'stopConnections')
assert 'if (!connection_wifi_on && !connection_http_on) screen = Screen::Launcher;' in fw
for a,b in [('namespace advdin {','void draw() {\n    canvas.fillScreen(uiBg());')]:
    i=fw.index(a);j=fw.index(b,i)
    assert fw[i:j]==original[original.index(a):original.index(b,original.index(a))]
for name in ['main/mic_matrix.h','main/mic_stats.h','main/audio_probe.h',
             'main/persistence.cpp','main/plaud_session.cpp','main/games_core.cpp','partitions.csv',
             'components/M5Unified/src/utility/Mic_Class.cpp','components/M5Unified/src/utility/yuzi_rx_tap.hpp']:
    assert (root/name).read_text()==old(name),name
for anchor in ('    const auto temp = path + ".NEW";','    FILE* f = fopen(path.c_str(), "rb");'):
    previous=old('main/note_store.cpp')
    current=(root/'main/note_store.cpp').read_text()
    if 'temp' in anchor: assert previous[previous.index(anchor):]==current[current.index(anchor):]
    else: assert previous[previous.index(anchor):previous.index('    std::string value')]==current[current.index(anchor):current.index('    std::string value')]
labels=re.search(r'labels\[\] = \{([^}]+)\}',function(fw,'drawLauncher'))[1]
assert re.findall(r'"([^"]+)"',labels)==['音乐','阅读','笔记','录音','时间','文件','帮我选','习惯','设置','传输','收件箱','行程','PLAUD 标记','游戏','视频']
print('PASS GPIO46, capture/playback, configuration, legacy key handling outside note, transfer and pocket screens, persistence and partitions match verified baseline',flush=True)
os.chdir(root.parent)
for name in ['check_capture.py','check_voice_roundtrip.py','check_gpio46.py']:
    code=Path(name).read_text().replace('pocket-voice-fix','pocket-zh-layout').replace('pocket-mic-gpio46','pocket-zh-layout')
    if name=='check_capture.py':
        code=code.replace("('pocket-audio-diag','pocket-zh-layout')","('pocket-zh-layout',)")
        code=code.replace("folder.endswith('fix')","folder.endswith('zh-layout')").replace('#include "audio_probe.h"','#include "audio_probe.h"\n#include "mic_stats.h"')
    elif name=='check_voice_roundtrip.py':
        code=code.replace('#include <sys/stat.h>','#include "mic_stats.h"\nconstexpr unsigned QUESTION_RATE=16000;\n#include <sys/stat.h>')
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
