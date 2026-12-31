#pragma once
#include "zh_input.h"


namespace vlink {
enum class Phase { Idle, Pair, Audio, ASR, Review, Approved, Waiting, Answer, Failed, StopError };
constexpr size_t block=1024;
constexpr uint32_t timeout=180000;
struct Session {
    Phase phase=Phase::Idle;
    uint32_t start=0;
    size_t size=0,offset=0,page=0;
    std::string sha,text;
    char kind='A';  // Answer, Note or Task. No persistence on the HTTP task.
    // Once the one-time grant has been claimed, allow a full 90 s model call
    // plus transport time even if pairing took most of the initial window.
    bool expired(uint32_t now) const {
        return uint32_t(now-start)>=(phase==Phase::Waiting?105000u:timeout);
    }
    void begin(uint32_t now,size_t length,const std::string& hash){
        *this={}; start=now;size=length;sha=hash;phase=Phase::Pair;
    }
    void cancel(){*this={};}
    void fail(const char* msg){text=msg;phase=Phase::Failed;page=0;}
    bool audioComplete(size_t n){
        if(phase!=Phase::Audio || n!=size || offset!=size)return false;
        phase=Phase::ASR;return true;
    }
    size_t boundary(size_t pos) const {
        for(int line=0;line<3 && pos<text.size();++line)
            pos+=zh::prefix(text.c_str()+pos,224,16);
        return pos;
    }
    size_t pages() const {
        size_t n=0;
        for(size_t pos=0;pos<text.size();pos=boundary(pos))++n;
        return n;
    }
    void move(int dir){
        if(phase!=Phase::Review && phase!=Phase::Answer)return;
        if(dir<0 && page) --page;
        if(dir>0 && page+1<pages()) ++page;
    }
    static bool supported(const std::string& value){
        return value.size()<=480 && value.find_first_not_of(' ')!=std::string::npos && zhinput::valid(value);
    }
    bool transcribe(const std::string& value){
        if(phase!=Phase::ASR || !supported(value))return false;
        text=value;page=0;phase=Phase::Review;return true;
    }
    bool confirm(){
        if(phase!=Phase::Review || page+1!=pages())return false;
        phase=Phase::Approved;return true;
    }
    bool claim(const std::string& value){
        if(phase!=Phase::Approved || text!=value)return false;
        phase=Phase::Waiting;return true;
    }
    bool reply(const std::string& value){
        if(phase!=Phase::Waiting || !supported(value))return false;
        text=value;page=0;phase=Phase::Answer;return true;
    }
    // Request and response verb occupy one byte. Sequential chunks, no directory API.
    template<class Read> std::string exchange(const std::string& req,Read read){
        if(req=="M" && phase==Phase::Pair){
            phase=Phase::Audio;
            return "M"+std::to_string(size)+":"+sha;
        }
        if(req=="D" && phase==Phase::Audio){
            const size_t len=std::min(block,size-offset);
            std::string data=read(offset,len);
            if(!len || data.size()!=len){fail("读取失败");return "E";}
            offset+=len;
            if(offset==size)audioComplete(offset);
            return "D"+data;
        }
        if(req.size()>1 && req[0]=='T' && phase==Phase::ASR){
            if(transcribe(req.substr(1)))return "K";
            fail("转写有缺字，请重录");return "E";
        }
        if(req.size()>1 && req[0]=='C'){
            if(phase==Phase::Review && req.substr(1)==text)return "W";
            if(claim(req.substr(1)))return "Y";
        }
        if(req=="I" && phase==Phase::Waiting)return "I";
        if(req.size()>1 && (req[0]=='A'||req[0]=='N'||req[0]=='T') && phase==Phase::Waiting){
            kind=req[0];
            if(reply(req.substr(1)))return "K";
            fail("回答有缺字");return "E";
        }
        if(req=="F" && (phase==Phase::ASR || phase==Phase::Waiting)){
            fail(phase==Phase::ASR?"转写失败，请重录":"模型未返回答案");return "K";
        }
        return "E";
    }
};
}
