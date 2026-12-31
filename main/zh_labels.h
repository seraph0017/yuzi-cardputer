#pragma once
#include <cstring>
#include <string>
namespace zh {
// Exact matches only, called for system labels and errors, never paths or user text.
inline const char* label(const char* key) {
    static constexpr struct { const char* key; const char* value; } entries[] = {
        {"BACK AGAIN: DISCARD RAM","再按返回键丢弃未存内容"},{"NOTE LIMIT: CLEAR INPUT FIRST","已到上限，请先清空输入"},
        {"UNSAVED - ENTER RETRY","未保存，回车重试"},{"SAVED / IMPORT ON MAC","已保存，可在 Mac 导入"},
        {"ENTER RETRY / BACK DISCARD","回车重试，返回键放弃"},{"SESSION ONLY; RECORD ON PLAUD","仅作标记，录音请按 PLAUD"},
        {"RAM ONLY - RETRY AT END","仅在内存，结束时重试"},{"NOTE/MARK SAVED","笔记或标记已保存"},
        {"SESSION FULL / GO END","会话已满，GO 结束"},{"READY","就绪"},{"OK","成功"},
        {"LISTEN","音乐"},{"READ","阅读"},{"NOTE","笔记"},{"VOICE","录音"},{"TIMER","倒计时"},
        {"WRITE","笔记"},{"HABIT","习惯"},{"MISSING","文件缺失"},{"IMPORT REQUIRED","需要导入"},
        {"BAD small","文件过小"},{"BAD read","读取失败"},{"BAD no sync","未找到同步帧"},{"BAD zero","空文件"},
        {"BAD no track","未选择曲目"},{"decode failed","解码失败"},{"decode produced no pcm","没有解码出音频"},
        {"bad ID3 offset","ID3 偏移异常"},{"bad ID3 size","ID3 大小异常"},{"fat read failed","读卡失败"},
        {"fat seek failed","文件定位失败"},{"not playing","未在播放"},{"write open","打开写入失败"},
        {"journeys directory","行程目录异常"},{"journey folder","行程文件夹异常"},
        {"track open","打开轨迹失败"},{"track header","写入轨迹头失败"},{"none","无"},
        {"http init","HTTP 初始化失败"},{"cast host/port unset","未设投送主机或端口"},
        {"url too long","地址过长"},{"CARDPTR not dir","CARDPTR 不是目录"},
        {"WHITE","白色"},{"GREEN","绿色"},{"YELLOW","黄色"},{"INVERT","反色"},
        {"OFF","关"},{"LOW","低"},{"MID","中"},{"LOUD","高"},{"MAX","最大"},{"MUTE","静音"},
        {"NORMAL","标准"},{"SHORT","短"},{"LONG","长"},{"YES","是"},{"NO","否"},{"MB","再想想"},
        {"DIR","文件夹"},{"MP3 audio","MP3 音频"},{"TXT text","TXT 文本"},{"WAV audio","WAV 音频"},
        {"PCM audio","PCM 音频"},{"UNSUPPORTED","不支持"},{"NO SD","未插 SD 卡"},{"EMPTY","空目录"},
        {"VIRTUAL","虚拟目录"},{"FAT OK","已挂载"},{"QUEUED","等待保存"},{"SAVED","已保存"},
        {"BAD MP3","音乐文件异常"},{"Playback stopped","播放已停止"},{"Record failed","录音失败"},
        {"Question saved","提问已保存"},{"question too short","不足半秒，请重新录音"},
        {"Record saved","录音已保存"},{"Play failed","播放失败"},{"Read failed","读取失败"},
        {"Note failed","笔记打开失败"},{"Edit failed","编辑失败"},{"Note saved","笔记已保存"},
        {"Save failed","保存失败"},{"Note deleted","笔记已删除"},{"Delete failed","删除失败"},
        {"BAD REC","录音文件异常"},{"Delete skipped","未删除"},{"Rec deleted","录音已删除"},
        {"Test file","测试文件"},{"Test failed","测试失败"},{"Open failed","打开失败"},
        {"Deleted","已删除"},{"Restore failed","恢复失败"},{"CAST PORT","投送端口"},
        {"SD REPROBE","重新检测 SD 卡"},{"ABOUT","关于鱼籽"},{"JOURNEY","行程"},{"VIDEO","视频"},
        {"UART unavailable","串口不可用"},{"Stop Transfer","请先停止传输"},{"Stop audio / Journey","请先停止音频或行程"},
        {"Insert SD","请插入 SD 卡"},{"SD not ready","SD 卡未就绪"},{"sd mount","SD 卡挂载失败"},
        {"bad value","数值无效"},{"unsupported","不支持此类型"},{"unsupported event","不支持此事件"},
        {"bad rec","录音过短或损坏"},{"bad wav header","WAV 文件头错误"},{"unsupported wav","不支持此 WAV 格式"},
        {"wav must be pcm mono 8/16","仅支持单声道 PCM 8/16 位"},{"no tracks","暂无曲目"},{"no music","暂无音乐"},
        {"no playable track","没有可播放的曲目"},{"no books","暂无书籍"},{"no note","暂无笔记"},
        {"no file","没有文件"},{"no event","暂无事件"},{"open","打开失败"},{"start","启动失败"},
        {"write","写入失败"},{"write failed","写入失败"},{"storage","存储异常"},{"empty","内容为空"},
        {"empty file","空文件"},{"empty title","标题为空"},{"empty filename","文件名为空"},
        {"speaker init","扬声器初始化失败"},{"speaker submit","音频提交失败"},{"mic init","麦克风初始化失败"},
        {"mic submit","采集提交失败"},{"mic timeout","采集超时"},{"mic drain","采集结束超时"},
        {"voice storage","录音存储不可用"},{"ram alloc","内存不足"},{"select recording","请先选择录音"},
        {"folders disabled","不支持删除文件夹"},{"start failed","启动失败"},{"no playable tracks","没有可播放曲目"},
        {"View only","仅可查看"},{"No note","未选择笔记"},{"Long or unreadable","过长或不可读"},
        {"Note changed","笔记已更改"},{"Invalid length","长度无效"},{"SD open failed","SD 打开失败"},
        {"INTERNAL","内部存储"},{"NOT SCANNED","未扫描"},{"FAT SCAN","扫描中"},{"RETRY","重试"},
        {"missing","文件缺失"},{"STOP FIRST","请先停止"},{"WAITING FOR FIX","等待定位"},
        {"WAITING FOR FRESH FIX","等待更新定位"},{"POSITION JUMP REJECTED","已忽略位置跳变"},
        {"TRACK WRITE FAILED","轨迹写入失败"},{"TRACK CLOSE FAILED","轨迹关闭失败"},
        {"SAVED: NO FIX","已保存，未定位"},{"UART driver unavailable","串口驱动不可用"},
        {"UART configuration failed","串口设置失败"},{"Changed","文件已更改"},{"Verify failed","校验失败"},{"note namespace full","笔记编号已用完"},
        {"file too big","文件过大"},{"file too small","文件过小"},{"word too long","单词过长"},
        {"book missing","书籍缺失"},{"book not found","未找到书籍"},{"end of book","已到书末"},
        {"note missing","笔记缺失"},{"voice missing","录音缺失"},{"track missing","曲目缺失"},
        {"Audio busy","音频忙"},{"Audio stalled","音频卡顿"},{"Audio unavailable","音频不可用"},
        {"Bad JPEG","图像损坏"},{"Invalid video","视频无效"},{"Low audio memory","音频内存不足"},
        {"Low video memory","视频内存不足"},{"SD check failed","SD 卡检测失败"},
        {"Unsupported filename","不支持此文件名"},{"Video read error","视频读取失败"},
        {"NO SD / RAM ONLY","无 SD 卡，仅保存在内存"},{"NAMESPACE FULL","编号已用完"},
        {"SESSION FILE CHANGED","会话文件已变更"},{"SD RECOVERY FAILED","SD 恢复失败"},
        {"SD OPEN FAILED","SD 打开失败"},{"SD VERIFY FAILED","SD 校验失败"},{"SD SAVE FAILED","SD 保存失败"},
        {"NO MOVE","无法移动"},{"ENTER SELECT","回车 选择"},{"CANCELLED","已取消"},{"CHOOSE DESTINATION","选择目标位置"}
    };
    for (const auto& pair : entries) if (!std::strcmp(key,pair.key)) return pair.value;
    return key;
}

inline std::string status(const std::string& value) {
    static constexpr struct {const char* from; const char* to;} prefixes[] = {
        {"SAVED ","已保存 "},{"LOGGING ","记录中 "},{"BUILD ","构建 "},{"PASS ","密码 "},
        {"FREE ","可用 "},{"USED ","已用 "},{"SIZE ","大小 "},{"OPEN ERR ","打开失败 "},
        {"ERR ","错误 "},{"READ: ","读取: "},{"SPEED: ","速读: "},{"OK sync ","同步点 "},
        {"BAD fat read ","读卡失败 "},{"low heap ","内存不足 "},{"fat open ","打开失败 "},
        {"open: ","打开失败: "},{"write: ","写入失败: "},{"stat: ","文件状态: "},
        {"mkdir: ","创建目录失败: "},{"ram L","内存不足 L"}
    };
    for (const auto& pair:prefixes) if (value.rfind(pair.from,0)==0) {
        auto rest=value.substr(std::strlen(pair.from));
        if (rest.size()>=7 && rest.compare(rest.size()-7,7," POINTS")==0)
            rest.replace(rest.size()-7,7," 个点");
        return std::string(pair.to)+rest;
    }
    return label(value.c_str());
}
}
