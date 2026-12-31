"""Exercise actual note events and RAM/SD handoff with fake sinks only."""
import re, subprocess, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
s=(root/'main/main.cpp').read_text()
def function(name):
    i=re.search(r'^\w[\w :*]*\b'+name+r'\([^;{}]*\)\n\{',s,re.M)
    assert i,name
    return s[i.start():s.index('\n}',i.end())+2]+'\n'
code='''
#include "zh_input.h"
#include <cassert>
#include <cstdio>
'''
for name in ('Screen','Key','MessageReturn'):
    code+=re.search('^enum class '+name+' .*',s,re.M)[0]+'\n'
code+=s[s.index('struct KeyEvent {'):s.index('struct FileEntry {')]
code+='''
std::string ram_draft,note_input,active_note_name,saved;
zhinput::Editor ime;
Screen screen=Screen::Launcher;
bool dirty=false,sd_ready=false,note_edit_existing=false,fail=false;
int notes_cursor=0, writes=0,events=0;
void blockInput(int){}
void appendInboxEvent(const char*,std::string){++events;}
void showMessage(const char*,std::string,MessageReturn ret){
    screen=ret==MessageReturn::RetryNote?Screen::NotesEdit:Screen::NotesList;
}
bool saveNewNote(std::string* name,std::string*){
    ++writes;if(fail)return false; *name="SYNTH.TXT";saved=note_input;return true;
}
bool saveExistingNote(std::string*){++writes;return !fail;}
'''
for f in ('keyFromName','shortcutChar','beginQuickNote'):
    code+=function(f)
handler=function('handleKey')
code+='void dispatch(KeyEvent ev){\n'
code+=handler[handler.index('    const bool has_shortcut_char'):handler.index('    last_input_ms =')]
code+=handler[handler.index('    if (screen == Screen::NotesEdit) {'):handler.index('    if (screen == Screen::NotesDeleteConfirm) {')]
code+='''
}
int main(){
    auto press=[](const char* n){dispatch({!strcmp(n,"GO")?Key::Home:keyFromName(n),n});};
    beginQuickNote();
    for (auto k:{"y","u","z","i","enter","tab","A","1","2"})press(k);
    assert(screen==Screen::NotesEdit && note_input=="鱼籽A12");
    press("enter");assert(!writes && !events && ram_draft==note_input && screen==Screen::NotesList);
    beginQuickNote();press("del");press("s");press("GO");
    assert(screen==Screen::NotesEdit && !ime.pending());press("GO");
    assert(screen==Screen::NotesList && ram_draft=="鱼籽A12");
    beginQuickNote();sd_ready=true;fail=true;press("enter");
    assert(screen==Screen::NotesEdit && writes==1 && !events && ram_draft==note_input);
    fail=false;press("enter");
    assert(writes==2 && events==1 && ram_draft.empty() && saved=="鱼籽A12");
    ram_draft="继续";beginQuickNote();press("del");press("del");press("enter");
    assert(ram_draft.empty() && writes==2);
    puts("PASS actual note handler: Tab, digits, selection, RAM-only, cancel, retry, save, clear");
}
'''
with tempfile.TemporaryDirectory() as d:
    Path(d,'keys.cpp').write_text(code)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',root/'main','keys.cpp','-o','keys'],cwd=d,check=True)
    subprocess.run(['./keys'],cwd=d,check=True)
