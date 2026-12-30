using LGFX_Sprite=Surface;
constexpr int SCREEN_W=240,READER_LINES_PER_PAGE=4;
struct Habit{int id;std::string title;bool done;};
std::vector<Habit> habits;
int habit_day=1, disabled_habit_count=0,habits_cursor=0,habits_manage_cursor=0,habit_stats_window=7;
bool habit_edit_renaming=false;
std::string habit_input="TEST",pending_habit_name="阅读";
int habitDoneCount(int,int,int){return 2;} int habitStreak(int){return 3;}
std::string random_result="READY";std::vector<std::string>random_history={"YES","NO","MB"};
std::string dashboardMusicName(){return "MUSIC1234.MP3";}
std::string dashboardBookName(){return "DEMO12345.TXT";}
std::string dashboardNoteName(){return "NOTE0001.TXT";}
std::string dashboardRecordingName(){return "REC00001.WAV";}
std::string inbox_status="INTERNAL";
int inbox_cursor=0;std::vector<std::string> inbox_entries,inbox_pending_events;
struct InboxEventView{std::string type,stamp,detail;};
InboxEventView parseInboxEvent(std::string a){return {"VOICE","12:30",a};}
std::string note_input,active_note_name="NOTE0001.TXT",active_book_name="BOOK.TXT",reader_stream_status;
std::vector<std::string>reader_lines,reader_words,reader_stream_lines,books,tracks;
bool note_edit_existing=false,reader_streaming=false,shuffle_on=false,sd_ready=false;
int reader_scroll=0,reader_stream_file_size=100,reader_stream_offset=20,reader_stream_speed_offset=50;
int speed_index=0,speed_wpm=300,selected_book=0,book_marquee_started_ms=0;
bool speed_paused=true;
SpeedMode speed_mode=SpeedMode::Line;
std::string currentSpeedText(){return "阅读笔记";}
bool containsCyrillic(const std::string&){return false;}
int utf8Columns(const std::string& x){return int(x.size());}
void drawMixedTextLine(int,int,const std::string&,int){assert(false);}
void drawCenteredText(const std::string&,int,int,uint16_t){assert(false);}
std::vector<std::string> wrapUtf8TextColumns(std::string s,int){return {s.substr(0,19),s.substr(19,19),s.substr(38)};}
struct Page{int number=0;bool more=false;} music_page,book_page;
namespace reader_catalog {std::string marquee(std::string s,size_t,int){return s;}}
std::set<std::string>reader_bookmarks,reader_stream_bookmarks;
std::string bookmarkKey(std::string s){return s;}
std::string bookDisplayName(std::string s){return s;}
int selected_track=0,music_raw_entries=0,music_mp3_entries=0,music_info_index=1,music_info_total=3;
std::string music_scan_status="NOT SCANNED",music_info_title="音乐",music_info_file="TEST.MP3",music_info_size="32 KB",music_info_status="READY",override_music_path;
int music_underruns=0,pcm_channels=1;
std::string baseName(std::string s){return s;}
std::string musicDisplayName(std::string s){return s;}
bool musicStorageNameNeedsImport(std::string){return false;}
void drawMusicUtf8Line(int x,int y,const std::string& s,int,bool,uint16_t fg,uint16_t bg){
 canvas.setCursor(x,y);canvas.setTextColor(fg,bg);canvas.setTextSize(2);zh::line(canvas,s.c_str());
}
TimeMode time_mode=TimeMode::Clock;TimeSetField time_set_field=TimeSetField::Minutes;
uint32_t elapsedClockSeconds(){return 32000;} uint32_t stopwatchDisplayMs(){return 1000;}
uint32_t timerDisplayMs(){return 300000;}int timerPresetMinutes(){return 5;}
bool stopwatch_running=false,timer_done=false,timer_running=false,alarm_enabled=false,alarm_ringing=false;
int alarm_seconds=600;void formatHMS(unsigned,char* p,size_t n){snprintf(p,n,"09:42:00");}
struct Probe{const char* line="ADV1 B1 R1 C1 V180 Q1 P1";} voiceProbe,alertProbe;
unsigned rec_play_chunks=3;int voice_max=12345,voice_min=-12345;
struct FileEntry{std::string name,path;bool is_dir=false;size_t size=0;};
std::vector<FileEntry> file_entries;
FileEntry file_info_entry={"NEW.TXT","/CARDPTR/NEW.TXT",false,160};
int files_cursor=0;
std::string files_status="NO SD",files_path="/",pending_delete_path;
std::string filesDisplayPath(std::string a){return a;}
bool isSupportedOpenFile(const FileEntry&){return true;}
enum class GnssStatus{Searching,NoFix,Fix,Stale,Error};
struct GnssFix{double latitude=31.2,longitude=121.3,speed_mps=2,altitude_m=30;int satellites=7,sentence_count=900,byte_count=48,line_count=5,checksum_error_count=0;bool seen=true;};
struct {GnssFix f;GnssStatus current=GnssStatus::Searching;const GnssFix& fix(){return f;} GnssStatus status(uint32_t){return current;}} gnss;
struct {bool on=false;bool active(){return on;} unsigned elapsedSeconds(uint32_t){return 318;}double paceSecondsPerKm(uint32_t){return 330;}double distanceMeters(){return 1220;}std::string id(){return "J0001";}std::string detail(){return "WAITING FOR FIX";}} journey;
std::string journey_notice;
namespace video{struct Clip{std::string title;bool folder;};std::vector<Clip>clips;int selected=0;std::string folderTitle;const char* status="";}
struct Palette{uint16_t foreground,background,dim,accent;};
Palette pal{0xffff,0,0xCE79,0x07ff};
struct {bool running=false,dirty=false,exists=false;std::vector<int> entries;std::string title="MEETING";unsigned elapsed(unsigned){return 34000;}} session;
std::string input,status;
int cursor=0;
constexpr uint16_t ink=0xDEFB,black=0x0862;
int book_marquee_selected=-1;
const char* volumeName(){return "MID";}
