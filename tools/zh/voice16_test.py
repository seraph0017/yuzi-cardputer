"""Synthetic-only: production recorder setup, block capture, WAV write, read and playback."""
import subprocess, tempfile, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
src=(root/'main/main.cpp').read_text()
def fn(name):
    import re
    m=re.search(r'^\w[\w :*]*\b'+name+r'\([^;{}]*\)\n\{',src,re.M)
    assert m,name
    return src[m.start():src.index('\n}',m.end())+2]+'\n'

code=r'''
#include "mic_stats.h"
#include "audio_probe.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cctype>
#include <cerrno>
#include <string>
#include <vector>
#include <sys/stat.h>
enum class Screen { Launcher,RecorderRecording,RecorderList,RecorderPlaying,Message };
enum class MessageReturn {Recorder};
Screen screen=Screen::Launcher;
std::string last_title,last_body;
void showMessage(std::string a,std::string b,MessageReturn){last_title=a;last_body=b;screen=Screen::Message;}
void blockInput(int){} void applyVolume(){} void appendInboxEvent(std::string,std::string){}
void releaseTransientBuffersForVoice(){} void stopPlayback(){}
bool initVoiceStorage(){return true;}
bool prepareVoiceOutput(){return true;}
const char* VOICE_STORE_DIR=".";
std::string recordings_dir;
std::vector<std::string> recordings;
std::vector<int16_t> pcm_chunk;
int pcm_channels=0,pcm_rate=0;
bool dirty=false,display_off=false,allocFail=false;
constexpr int MALLOC_CAP_SPIRAM=1,MALLOC_CAP_8BIT=2;
void heap_caps_free(void* p){free(p);}
void* heap_caps_malloc(size_t n,int){return allocFail?nullptr:malloc(n);}
int heap_caps_get_largest_free_block(int){return 100000;}
int heap_caps_get_free_size(int){return 100000;}
void vTaskDelay(int){}
int pdMS_TO_TICKS(int n){return n;}
AudioProbe voiceProbe;
struct {
    uint32_t now=1000;
    uint32_t millis(){return now;}
    void update(){} void delay(int n){now+=n;}
    struct {
        struct Config{unsigned sample_rate=0;int magnification=0,noise_filter_level=0;} cfg;
        Config config(){return cfg;} void config(Config c){cfg=c;}
        bool fail=false;int16_t* dest=nullptr;size_t len=0;
        bool begin(){return !fail;} bool isRunning(){return !fail;}
        bool isRecording(){return dest;}
        void end(){dest=nullptr;}
        bool record(int16_t* d,size_t size,unsigned rate){
            assert(!dest && rate==cfg.sample_rate);dest=d;len=size;return true;
        }
    } Mic;
    struct {
        void end(){} bool begin(){return true;} void stop(){}
        bool isRunning(){return true;} bool isPlaying(){return false;}
        std::vector<int16_t> sent;
        bool playRaw(int16_t* p,size_t n,int rate,bool stereo){
            assert(!stereo && rate==pcm_rate);sent.insert(sent.end(),p,p+n);return true;
        }
    } Speaker;
} M5;
'''
code+=src[src.index('constexpr int REC_SAMPLE_RATE'):src.index('std::string active_book_name;')]
for name in ('clearCaptureChunks','prepareCaptureChunks','appendCaptureChunk','putLe16','putLe32',
             'buildWavHeader','readWavHeader','newRecordingNameFromMillis','lowerExt',
             'recSecondsMsFromSamples','recClockDeltaMs','recElapsedMs','recTimeReached',
             'formatTenthsSeconds','startRecording','saveCapturedRecording','finishRecordingStop',
             'consumeCompletedMic','stopRecording','updateRecording','selectedRecordingPath',
             'startRecordingPlayback','stopRecordingPlayback','readNextRecPlayChunk','updateRecordingPlayback'):
    code+=fn(name)
code+=r'''
void capture(bool question,const std::vector<int16_t>& input){
    std::string err;
    assert(startRecording(&err,question));
    unsigned rate=question?16000:4000;
    assert(rec_capture_byte_capacity==80000 && rec_capture_capacity==80000);
    assert(rec_target_seconds==(question?5u:20u) && rec_target_ms==rec_target_seconds*1000);
    assert(rec_record_sample_rate==rate && M5.Mic.cfg.sample_rate==rate && rec_record_bits==8);
    updateRecording();
    for(size_t i=0;i<input.size();i+=1024){
        auto& m=M5.Mic;
        assert(m.dest && m.len==1024);
        size_t k=std::min(m.len,input.size()-i);
        std::copy_n(input.data()+i,k,m.dest);m.dest=nullptr;
        if(i+k==input.size() && input.size()<80000)stopRecording(true);
        else updateRecording();
    }
    assert(rec_save_pending && rec_samples_written==input.size());
    M5.now+=501;updateRecording();
    assert(rec_record_sample_rate==4000 && rec_target_seconds==20 && !rec_save_pending);
    assert(rec_capture_chunks.empty());
    if(question && input.size()<8000){
        assert(last_title=="Record failed" && last_body=="question too short");return;
    }
    assert(last_title==(question?"Question saved":"Record saved"));
    assert(last_body.find(active_recording_name)==0);
    assert(startRecordingPlayback(&err));
    assert(pcm_rate==int(rate) && rec_play_bits==8);
    M5.Speaker.sent.clear();
    for(int i=0;i<32 && screen==Screen::RecorderPlaying;++i)updateRecordingPlayback();
    assert(screen==Screen::RecorderList && M5.Speaker.sent.size()==input.size());
    for(size_t i=0;i<input.size();++i){
        int diff=int(input[i])-M5.Speaker.sent[i];assert(diff>=0 && diff<256);
    }
}
int main(){
    static_assert(REC_MIN_SECONDS==1);
    std::string err;
    M5.Mic.fail=true;assert(!startRecording(&err,true));M5.Mic.fail=false;
    assert(rec_record_sample_rate==4000 && rec_target_seconds==20 && rec_capture_chunks.empty());
    allocFail=true;assert(!startRecording(&err,true));allocFail=false;
    assert(rec_record_sample_rate==4000 && rec_target_seconds==20 && rec_capture_chunks.empty());
    capture(true,std::vector<int16_t>(7*1024,4000));assert(recordings.empty());
    capture(true,std::vector<int16_t>(8*1024,4000));
    capture(true,std::vector<int16_t>(80000,12345));
    capture(false,std::vector<int16_t>(80000,-12345));
    assert(recordings.size()==3);
    std::vector<int16_t> samples;
    int16_t v;
    while(fread(&v,2,1,stdin)==1)samples.push_back(v);
    if(!samples.empty()){
        samples.resize((samples.size()+1023)/1024*1024);
        assert(samples.size()<=80000);capture(true,samples);
        printf("%s",active_recording_name.c_str());
    }
}
'''
with tempfile.TemporaryDirectory() as d:
    Path(d,'capture.cpp').write_text(code)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',root/'main','capture.cpp','-o','test'],cwd=d,check=True)
    subprocess.run(['./test'],cwd=d,input=b'',check=True)
    print('PASS R/V microphone profiles, allocation failure, short rejection, WAV and playback')

    if '--asr' in sys.argv:
        # Synthesise locally. Feed int16 samples through actual firmware PCM8 and WAV code.
        sys.path.insert(0,str(root/'tools/yuzi_voice'))
        import voice
        speech=Path(d,'demo.aiff')
        subprocess.run(['say','-v','Tingting','-r','172','-o',speech,'你好，今天我想学习中文，请给我一个建议。'],check=True)
        pcm=subprocess.check_output(['ffmpeg','-loglevel','error','-i',speech,'-ac','1','-ar','16000','-f','s16le','-'])
        assert 16000<=len(pcm)<=159744
        filename=subprocess.check_output(['./test'],cwd=d,input=pcm).decode()
        assert Path(filename).name==filename and filename.endswith('.WAV')
        raw=Path(d,filename).read_bytes()
        assert len(voice.decode(raw))==(len(pcm)+2047)//2048*1024
        text=voice.transcribe(voice.load_asr(),raw)
        print('Synthetic firmware WAV:',len(raw),'bytes; local ASR:',text)
        assert '学习中文' in text
