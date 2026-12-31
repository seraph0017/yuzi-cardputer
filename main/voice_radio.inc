// Included inside the firmware namespace. This AP never registers Transfer routes.
// Only the HTTP task and main loop share session data. Never stop httpd under lock.
namespace question {
using vlink::Phase;
static std::mutex lock;
static vlink::Session session;
static vlink::Wire wire;
static httpd_handle_t server=nullptr;
static bool radio=false, ownStack=false, changed=false;
static std::string file;
static char password[17]={}, code[33]={};
static uint32_t reviewAt=0;
static bool rendered=false;
static size_t shownPage=0;
#include "home_radio.inc"
using homepair::View;

esp_err_t handle(httpd_req_t* req)
{
    if((req->content_len<28 && req->content_len!=4) || req->content_len>508)return ESP_FAIL;
    std::string packet(req->content_len,'\0'),reply;
    const uint32_t since=M5.millis();
    for(size_t pos=0;pos<packet.size();){
        if(M5.millis()-since>4000)return ESP_FAIL;
        int n=httpd_req_recv(req,&packet[pos],packet.size()-pos);
        if(n<=0)return ESP_FAIL;
        pos+=size_t(n);
    }
    {
        std::lock_guard<std::mutex> guard(lock);
        if(session.phase==Phase::Idle || session.phase==Phase::StopError ||
           session.expired(M5.millis()))return ESP_FAIL;
        const Phase old=session.phase;
        if(family::hello.live){
            if(packet=="YZH1")reply.assign(reinterpret_cast<char*>(family::hello.nonce),32);
            else if(!family::hello.accept(family::profile,packet,wire,reply))return ESP_FAIL;
        } else if(!wire.handle(packet,reply,[](const std::string& request){
            if(family::setup)return family::stage(request);
            return session.exchange(request,[](size_t pos,size_t length){
                std::string bytes(length,'\0');
                FILE* f=fopen(file.c_str(),"rb");
                if(!f)return std::string();
                bool ok=fseek(f,long(pos),SEEK_SET)==0 && fread(&bytes[0],1,length,f)==length;
                if(fclose(f)!=0 || !ok)return std::string();
                return bytes;
            });
        }))return ESP_FAIL;
        if(old==Phase::Approved && session.phase==Phase::Waiting)session.start=M5.millis();
        if(session.phase!=old)changed=true;
    }
    httpd_resp_set_type(req,"application/octet-stream");
    httpd_resp_set_hdr(req,"Cache-Control","no-store");
    return httpd_resp_send(req,reply.data(),reply.size());
}

bool shutdownLink()
{
    {
        std::lock_guard<std::mutex> guard(lock);
        wire.clear();
        family::clear();
        file.clear();
        mbedtls_platform_zeroize(password,sizeof(password));
        mbedtls_platform_zeroize(code,sizeof(code));
    }
    if(server && httpd_stop(server)==ESP_OK)server=nullptr;
    if(radio && esp_wifi_stop()==ESP_OK)radio=false;
    if(!radio && !server && ownStack && esp_wifi_deinit()==ESP_OK){
        ownStack=false;
        connection_stack_ready=false;
    }
    if(server || radio || ownStack){
        std::lock_guard<std::mutex> guard(lock);
        session.phase=Phase::StopError;
        dirty=true;
        return false;
    }
    return true;
}

void closeWith(const char* reason)
{
    {
        std::lock_guard<std::mutex> guard(lock);
        session.cancel();changed=false;
    }
    if(!shutdownLink())return;
    if(reason)session.fail(reason);
    else screen=Screen::Launcher;
    dirty=true;
    blockInput(300);
}

void listen()
{
    httpd_config_t cfg=HTTPD_DEFAULT_CONFIG();
    cfg.server_port=8765;cfg.max_uri_handlers=1;cfg.max_open_sockets=2;
    cfg.stack_size=8192;cfg.recv_wait_timeout=2;cfg.send_wait_timeout=2;
    cfg.lru_purge_enable=true;
    httpd_uri_t uri={};
    uri.uri="/v1/voice";uri.method=HTTP_POST;uri.handler=handle;
    if(httpd_start(&server,&cfg)!=ESP_OK || httpd_register_uri_handler(server,&uri)!=ESP_OK)
        closeWith("问答服务启动失败");
}

void homeError(const char* why)
{
    const bool management=family::setup && family::paired;
    closeWith(why);
    if(session.phase!=Phase::StopError){
        family::canForget=management;
        family::error(why);
    }
}

void searchHome()
{
    homepair::draw(canvas,View::Searching,"","",uiFg(),uiBg(),uiAccent(),uiDim());
    if(!family::scan())homeError("搜索失败");
    else {session.start=M5.millis();blockInput(250);}
    dirty=true;
}

void homeMenu()
{
    screen=Screen::VoiceLink;
    dirty=true;rendered=false;blockInput(300);
    if(connection_httpd || connection_wifi_on || connection_http_on || playing || mic_pending ||
       rec_save_pending || rec_play_file || connection_upload_active || journey.active()){
        family::error("设备忙");return;
    }
    auto state=family::read(family::profile);
    family::paired=state==family::Record::Found;
    family::setup=true;
    if(state==family::Record::Error){homeError("配对读取失败");return;}
    char err[64]={};
    if(!ensureConnectionStack(err,sizeof(err))){homeError("网络初始化失败");return;}
    ownStack=true;
    if(!family::startSta()){homeError("无线启动失败");return;}
    session.begin(M5.millis(),0,"");
    if(family::paired){
        if(!family::join())homeError("连接失败");
    } else searchHome();
}

void begin(bool home=false)
{
    // The caller admits only the current successful V save, never a directory scan.
    screen=Screen::VoiceLink;
    dirty=true;blockInput(400);
    rendered=false;
    const auto name=message_body.substr(0,message_body.find('\n'));
    if(!voiceNameValid(name) || name!=active_recording_name || connection_httpd ||
       connection_wifi_on || connection_http_on || mic_pending || rec_save_pending ||
       playing || rec_play_file || connection_upload_active || journey.active()){
        session.fail("设备忙，请稍后再试");return;
    }
    file=std::string(VOICE_STORE_DIR)+"/"+name;
    char hash[65]={};size_t bytes=0;
    if(!voiceDigest(file,hash,&bytes) || bytes<8044 || bytes>80044 ||
       bytes!=size_t(rec_samples_written)+44){
        closeWith("录音校验失败");return;
    }
    char err[64]={};
    if(!ensureConnectionStack(err,sizeof(err))){
        closeWith("网络初始化失败");return;
    }
    ownStack=true;
    if(home){
        if(family::read(family::profile)!=family::Record::Found){
            homeError("请先按 H 配对");return;
        }
        family::paired=true;
        session.begin(M5.millis(),bytes,hash);
        if(!family::startSta() || !family::join())homeError("连接家庭网络失败");
        return;
    }
    wifi_config_t ap={};
    const char ssid[]="Yuzi-Voice";
    memcpy(ap.ap.ssid,ssid,sizeof(ssid));
    ap.ap.ssid_len=sizeof(ssid)-1;
    ap.ap.max_connection=1;ap.ap.channel=1;ap.ap.authmode=WIFI_AUTH_WPA2_PSK;
    snprintf(password,sizeof(password),"%08x%08x",unsigned(esp_random()),unsigned(esp_random()));
    memcpy(ap.ap.password,password,sizeof(password));
    if(esp_wifi_set_storage(WIFI_STORAGE_RAM)!=ESP_OK || esp_wifi_set_mode(WIFI_MODE_AP)!=ESP_OK ||
       esp_wifi_set_config(WIFI_IF_AP,&ap)!=ESP_OK || esp_wifi_start()!=ESP_OK){
        closeWith("热点启动失败");return;
    }
    radio=true;
    // Generate the independent application key only with RF entropy available.
    esp_fill_random(wire.key,sizeof(wire.key));wire.next=1;
    for(unsigned i=0;i<16;++i)snprintf(code+2*i,3,"%02x",wire.key[i]);
    session.begin(M5.millis(),bytes,hash);
    listen();
}

static bool quickPending=false;
bool quickStop(const KeyEvent& ev)
{
    if(ev.key!=Key::Two || !ev.name || strcmp(ev.name,"2") ||
       rec_record_sample_rate!=QUESTION_RATE || rec_save_pending || rec_write_error)return false;
    stopRecording(true);
    quickPending=rec_save_pending;
    return true;
}

void advertise(uint32_t ip)
{
    static uint32_t last=0;
    if(uint32_t(M5.millis()-last)<3000)return;
    unsigned char packet[72];
    {
        std::lock_guard<std::mutex> guard(lock);
        if(!homepair::beacon(family::profile,family::hello,ip,packet))return;
    }
    last=M5.millis();
    int fd=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
    if(fd<0)return;
    int yes=1;
    sockaddr_in dst={};
    dst.sin_family=AF_INET;dst.sin_port=htons(8766);dst.sin_addr.s_addr=INADDR_BROADCAST;
    if(setsockopt(fd,SOL_SOCKET,SO_BROADCAST,&yes,sizeof(yes))==0)
        sendto(fd,packet,sizeof(packet),MSG_DONTWAIT,reinterpret_cast<sockaddr*>(&dst),sizeof(dst));
    lwip_close(fd);
}

// Called only by the foreground loop after the radio has shut down.
void editDraft(char kind,const std::string& text)
{
    auto& b=pocketBoard;
    if(!pocketLoaded && !b.pending && !b.unsaved && !b.ramOnly){
        pocketRequest=true;
        servicePocketLog();
    }
    if(!pocketLoaded || b.pending || b.unsaved || b.ramOnly || b.items.size()>=pocket::limit){
        session.fail("请先检查速记空间和保存状态");dirty=true;return;
    }
    b.open(kind=='N'?pocket::Quick:pocket::Today);
    b.edit(-1);b.text=text;
    session.cancel();screen=Screen::PocketLog;
    dirty=true;blockInput(350);
}

void tick()
{
    if(quickPending && !rec_save_pending){
        quickPending=false;
        if(screen==Screen::Message && message_title=="Question saved"){begin(true);return;}
    }
    if(screen!=Screen::VoiceLink)return;
    if(family::usingSta){
        esp_netif_ip_info_t info={};
        if(!server && family::view==View::Connecting){
            if(M5.millis()-session.start>=20000){homeError("连接超时");return;}
            if(!family::ip(info))return;
            snprintf(family::address,sizeof(family::address),IPSTR,IP2STR(&info.ip));
            session.start=M5.millis();
            if(family::setup && !family::paired){
                esp_fill_random(wire.key,16);wire.next=1;
                for(unsigned i=0;i<16;++i)snprintf(code+2*i,3,"%02x",wire.key[i]);
                family::view=View::Pair;
                listen();
            } else {
                family::view=View::Ready;
                if(!family::setup){
                    wire.clear();
                    esp_fill_random(family::hello.nonce,32);family::hello.live=true;
                    listen();
                }
            }
            dirty=true;return;
        }
        if(!server && M5.millis()-session.start>=vlink::timeout){homeError("操作超时");return;}
        if(server && !family::setup && family::view==View::Ready && family::ip(info))
            advertise(info.ip.addr);
        if((server || family::view==View::Ready) && !family::ip(info)){
            bool terminal;
            {std::lock_guard<std::mutex> guard(lock);terminal=session.phase==Phase::Answer || session.phase==Phase::Failed;}
            if(!terminal){homeError("家庭网络已断开");return;}
        }
    }
    bool stop=false,expired=false;
    {
        std::lock_guard<std::mutex> guard(lock);
        const Phase p=session.phase;
        if(p==Phase::StopError)return;
        if(changed){
            changed=false;dirty=true;
            if(p==Phase::Review || p==Phase::Answer || family::view==View::Confirm){
                last_input_ms=M5.millis();
                if(display_off || display_dim)setBrightnessNormal();
                rendered=false;blockInput(350);
            }
        }
        stop=server && (p==Phase::Answer || p==Phase::Failed);
        expired=server && !stop && session.expired(M5.millis());
    }
    if(expired)closeWith("会话超时");
    else if(stop)shutdownLink();
}

void input(Key key,const char* name="")
{
    View view;
    {std::lock_guard<std::mutex> guard(lock);view=family::view;}
    if(view==View::Password && name && name[0] && !name[1] && name[0]>=32 && name[0]<=126){
        auto& p=family::profile;
        if(p.passLen<63)p.pass[p.passLen++]=name[0];
        dirty=true;return;
    }
    auto selectNetwork=[](const std::string& ssid){
        if(ssid.empty() || ssid.size()>32)return;
        auto& p=family::profile;
        p.clear();p.version=1;p.ssidLen=ssid.size();
        memcpy(p.ssid,ssid.data(),p.ssidLen);
        family::selectedName=homepair::displayName(ssid);
        family::view=View::Password;blockInput(200);
    };
    if(view==View::Manual){
        auto& m=family::manual;
        if(key==Key::Home || (name && !strcmp(name,"esc"))){
            m={};family::view=View::Scan;blockInput(200);
        } else if(name && !m.input(name) && key==Key::Ok){
            const auto& items=family::choices.items;
            auto found=std::find_if(items.begin(),items.end(),[&](const homepair::Network& ap){return ap.name==m.name;});
            if(found!=items.end() && !found->supported()){
                family::cursor=size_t(found-items.begin());family::view=View::Scan;
            } else selectNetwork(m.name);
        }
        dirty=true;return;
    }
    if(key==Key::Home || key==Key::Back){closeWith(nullptr);return;}
    if(view==View::Scan){
        auto& i=family::cursor;
        const auto& names=family::choices.items;
        if(key==Key::One)searchHome();
        else if(key==Key::Two && name && !strcmp(name,"2")){
            family::manual={};family::view=View::Manual;blockInput(200);
        }
        else if(key==Key::Up && i)--i;
        else if(key==Key::Down && i+1<names.size())++i;
        else if(key==Key::Ok && i<names.size() && names[i].supported())selectNetwork(names[i].name);
        dirty=true;return;
    }
    if(view==View::Password){
        auto& p=family::profile;
        if(key==Key::Backspace && p.passLen)p.pass[--p.passLen]=0;
        if(key==Key::Ok && p.passLen>=8 && !family::join())homeError("连接失败");
        dirty=true;return;
    }
    if(((view==View::Error && family::canForget) || (view==View::Ready && family::setup && family::paired)) && key==Key::Two){
        if(!shutdownLink())return;
        family::view=View::Forget;rendered=false;dirty=true;blockInput(350);return;
    }
    if(view==View::Confirm || view==View::Forget){
        if(key!=Key::Ok || !rendered || M5.millis()-reviewAt<350)return;
        const bool forget=view==View::Forget;
        bool ok=false;
        {
            std::lock_guard<std::mutex> guard(lock);
            if(!forget && session.expired(M5.millis()))return;
            session.cancel();changed=false;
            ok=family::persist(forget);
        }
        if(!shutdownLink())return;
        if(ok)family::view=forget?View::Removed:View::Saved;
        else family::error("保存状态未确认");
        dirty=true;blockInput(300);return;
    }
    std::lock_guard<std::mutex> guard(lock);
    if(session.phase!=Phase::Review && session.phase!=Phase::Answer)return;
    if(!rendered || shownPage!=session.page)return;
    if(key==Key::Left || key==Key::Up)session.move(-1);
    if(key==Key::Right || key==Key::Down)session.move(1);
    if(key==Key::Ok && session.phase==Phase::Answer && session.kind!='A' &&
       !server && !radio && !ownStack && session.page+1==session.pages() &&
       M5.millis()-reviewAt>=350){
        editDraft(session.kind,session.text);return;
    }
    if(key==Key::Ok && M5.millis()-reviewAt>=350 && !session.expired(M5.millis()))
        session.confirm();
    if(shownPage!=session.page)rendered=false;
    dirty=true;
}

void draw()
{
    std::lock_guard<std::mutex> guard(lock);
    const View view=family::view;
    if(view==View::Manual){
        homepair::manual(canvas,family::manual,uiFg(),uiBg(),uiAccent());return;
    }
    if(view==View::Scan){
        homepair::networks(canvas,family::choices,family::cursor,uiFg(),uiBg(),uiAccent());
        return;
    }
    if(view!=View::Off && (view!=View::Ready || session.phase==Phase::Pair)){
        const char* label=(view==View::Ready || view==View::Pair)?family::address:family::detail;
        char mask[48]={};
        const char* sub=code;
        if(view==View::Password){
            label=family::selectedName.c_str();
            snprintf(mask,sizeof(mask),"密码长度 %u / 63  最少 8 位",unsigned(family::profile.passLen));
            sub=mask;
        }
        if(view==View::Ready)sub=family::setup?"V 提问并保存后按 2":"等待已配对的 Mac";
        homepair::draw(canvas,view,label,sub,uiFg(),uiBg(),uiAccent(),uiDim(),family::canForget || (family::setup && family::paired));
        if((view==View::Confirm || view==View::Forget) && !rendered){
            rendered=true;reviewAt=M5.millis();
        }
        return;
    }
    vlink::draw(canvas,session,password,code,uiFg(),uiBg(),uiAccent(),uiDim());
    if(session.phase==Phase::Review || session.phase==Phase::Answer){
        if(!rendered || shownPage!=session.page)reviewAt=M5.millis();
        rendered=true;shownPage=session.page;
    }
}
}
