int main(){
 const std::string big="阅读笔记文件录音播放列表文件信息设置习惯1234567890.TXT";
 for(int i=0;i<224;i++)pcm_chunk[i]=int(3700*sin(i*.2));
 auto run=[](const char* page,auto draw){
    canvas.page=page;
    canvas.checking=true;
    canvas.fills=0;
    draw(); assert(canvas.fills==1);
    unsigned short first[135][240];memcpy(first,canvas.pixels,sizeof first);
    canvas.save(page);
    memset(canvas.pixels,0x55,sizeof first);
    draw(); assert(!memcmp(first,canvas.pixels,sizeof first));
    canvas.checking=false;
 };
 launcher_index=0;run("home",drawLauncher);
 launcher_index=7;run("home8",drawLauncher);
 launcher_index=14;run("home15",drawLauncher);
 run("habits-empty",drawHabitsList);
 disabled_habit_count=1;run("habits-disabled",drawHabitsList);
 habits={{1,"阅读",true},{2,"录音",false},{3,"笔记",true},{4,big,false}};
 habit_day=365;habits_cursor=3;run("habits",drawHabitsList);
 run("habits-stats",drawHabitsStats);
 run("habits-manage",drawHabitsManage);
 run("habits-disable",drawHabitsDisableConfirm);
 run("habits-edit",drawHabitsEdit);
 run("dashboard",drawDashboard);
 run("random",drawRandomizer);
 run("inbox-empty",drawInboxList);
 inbox_entries={big,big,big};run("inbox",drawInboxList);run("event",drawInboxDetail);
 run("music-empty",drawMusicList);run("music-missing",drawMusicInfo);
 tracks={"音乐","播放","录音"};run("music",drawMusicList);run("track",drawMusicInfo);run("playing",drawMusicPlaying);
 run("books-empty",drawReaderList);books={big,"笔记","录音","设置"};run("books",drawReaderList);run("book-empty",drawReaderView);
 reader_lines={"阅读","文件","笔记",big};run("book",drawReaderView);run("speed",drawReaderSpeed);
 reader_streaming=true;reader_stream_lines=reader_lines;run("stream",drawReaderView);
 run("notes",drawNotesList);run("note",drawNotesView);note_input=std::string(57,'X');run("editor",drawNotesEdit);
 notes_cursor=1;run("note-delete",drawNotesDeleteConfirm);notes.clear();notes_cursor=0;run("notes-empty",drawNotesList);
 run("voice",drawRecorderList);run("recording",drawRecorderRecording);run("playback",drawRecorderPlaying);
 run("record-delete",drawRecorderDeleteConfirm);recordings.clear();run("voice-empty",drawRecorderList);
 rec_save_pending=true;run("saving",drawRecorderRecording);rec_save_pending=false;rec_write_error=true;run("write-error",drawRecorderRecording);
 run("clock",drawTimeApp);time_mode=TimeMode::Stopwatch;run("stopwatch",drawTimeApp);
 time_mode=TimeMode::Timer;run("timer",drawTimeApp);timer_done=true;run("done",drawTimeApp);
 time_mode=TimeMode::Alarm;run("alarm",drawTimeApp);
 run("files-empty",drawFilesList);file_entries={file_info_entry,file_info_entry,{big,big,true,0}};
 run("files",drawFilesList);run("file",drawFilesInfo);run("file-delete",drawFilesDeleteConfirm);
 run("settings",drawSettings);settings_cursor=4;settings_cast_editing=settings_cast_edit_host=true;settings_cast_edit_buffer="192.168.100.122";run("settings-edit",drawSettings);
 run("transfer",drawConnections);connection_wifi_on=true;run("ap",drawConnections);connection_upload_active=true;run("upload",drawConnections);
 run("journey",drawGnssLab);gnss.current=GnssStatus::Fix;journey.on=true;run("fix",drawGnssLab);run("run",drawRunning);
 run("plaud",[]{draw(canvas,pal,3000);});session.running=true;input=std::string(53,'N');run("plaud-note",[]{draw(canvas,pal,3000);});
 run("games",[]{drawMenu(canvas,pal);});
 run("video-empty",drawVideoList);video::clips={{big,true},{"视频",false},{"演示",false},{"文件",true},{"视频",false}};run("video",drawVideoList);
 run("error",drawMessage);message_title="Record saved";message_body="REC00001.WAV\n3.0 sec\nMAN +12ms";run("saved",drawMessage);
 message_title="Delete failed";message_body=big+"\n"+big+"\n"+big;run("long-message",drawMessage);
 printf("page checks: %d frames, %d collisions, %d edge violations, %d clipped runs\n",canvas.fillsTotal,canvas.overlap,canvas.edge,canvas.clipped);
#ifndef OLD
 assert(!canvas.overlap&&!canvas.edge);
#endif
}
