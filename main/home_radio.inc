// Included inside question::. The main loop owns NVS; HTTP can only stage a profile.
namespace family {
using homepair::View;
static homepair::Profile profile;
static homepair::Handshake hello;
static esp_netif_t* sta=nullptr;
static View view=View::Off;
static bool paired=false,usingSta=false,setup=false,canForget=false;
static homepair::Networks choices;
static homepair::Manual manual;
static std::string selectedName;
static size_t cursor=0;
static char address[20]={};
static char detail[64]={};

enum class Record { Empty, Found, Error };
Record read(homepair::Profile& dst)
{
    dst.clear();
    nvs_handle_t h;
    if(nvs_flash_init()!=ESP_OK)return Record::Error;
    auto rc=nvs_open("yuzi_home",NVS_READONLY,&h);
    if(rc==ESP_ERR_NVS_NOT_FOUND)return Record::Empty;
    if(rc!=ESP_OK)return Record::Error;
    size_t n=sizeof(dst);
    rc=nvs_get_blob(h,"profile",&dst,&n);
    nvs_close(h);
    if(rc==ESP_ERR_NVS_NOT_FOUND)return Record::Empty;
    return rc==ESP_OK && n==sizeof(dst) && dst.valid()?Record::Found:Record::Error;
}

bool persist(bool remove)
{
    homepair::Profile check;
    auto before=read(check);
    check.clear();
    if(remove ? before!=Record::Found : (before!=Record::Empty || !profile.valid()))return false;
    nvs_handle_t h;
    if(nvs_open("yuzi_home",NVS_READWRITE,&h)!=ESP_OK)return false;
    auto rc=remove?nvs_erase_key(h,"profile"):nvs_set_blob(h,"profile",&profile,sizeof(profile));
    bool ok=rc==ESP_OK && nvs_commit(h)==ESP_OK;
    nvs_close(h);
    if(ok){
        auto after=read(check);
        ok=remove?after==Record::Empty:
            (after==Record::Found && !mbedtls_ct_memcmp(&check,&profile,sizeof(check)));
        check.clear();
    }
    return ok;
}

void clear()
{
    profile.clear();hello.clear();view=View::Off;usingSta=false;setup=false;canForget=false;paired=false;
    detail[0]=address[0]=0;cursor=0;
    choices={};manual={};selectedName.clear();
}
void error(const char* msg)
{
    view=View::Error;
    snprintf(detail,sizeof(detail),"%s",msg);
    dirty=true;
}
bool startSta()
{
    if(!sta){
        esp_netif_config_t cfg=ESP_NETIF_DEFAULT_WIFI_STA();
        auto* candidate=esp_netif_new(&cfg);
        if(!candidate)return false;
        if(esp_netif_attach_wifi_station(candidate)!=ESP_OK ||
           esp_wifi_set_default_wifi_sta_handlers()!=ESP_OK){
            esp_netif_destroy_default_wifi(candidate);
            return false;
        }
        sta=candidate;
    }
    if(esp_wifi_set_storage(WIFI_STORAGE_RAM)!=ESP_OK || esp_wifi_set_mode(WIFI_MODE_STA)!=ESP_OK)
        return false;
    wifi_config_t blank={};
    if(esp_wifi_set_config(WIFI_IF_STA,&blank)!=ESP_OK || esp_wifi_start()!=ESP_OK)return false;
    radio=usingSta=true;
    return true;
}
bool scan()
{
    // One bounded foreground scan. Never join open networks or auto-select a neighbour.
    wifi_scan_config_t cfg={};
    cfg.scan_time.active.min=50;cfg.scan_time.active.max=140;
    if(esp_wifi_scan_start(&cfg,true)!=ESP_OK)return false;
    choices={};cursor=0;
    uint16_t n=0;
    if(esp_wifi_scan_get_ap_num(&n)!=ESP_OK){
        esp_wifi_clear_ap_list();return false;
    }
    // Drain the driver queue, releasing each AP immediately, even beyond the UI limit.
    for(unsigned i=0;i<n;++i){
        wifi_ap_record_t ap{};
        if(esp_wifi_scan_get_ap_record(&ap)!=ESP_OK){
            esp_wifi_clear_ap_list();choices={};return false;
        }
        using homepair::Auth;
        Auth auth=Auth::Other;
        switch(ap.authmode){
        case WIFI_AUTH_WPA2_PSK:auth=Auth::WPA2;break;
        case WIFI_AUTH_WPA2_WPA3_PSK:auth=Auth::Mixed;break;
        case WIFI_AUTH_WPA_WPA2_PSK:auth=Auth::LegacyMixed;break;
        case WIFI_AUTH_WPA3_PSK:auth=Auth::WPA3;break;
        case WIFI_AUTH_OPEN:auth=Auth::Open;break;
        case WIFI_AUTH_WPA2_ENTERPRISE:auth=Auth::Enterprise;break;
        case WIFI_AUTH_WEP:case WIFI_AUTH_WPA_PSK:auth=Auth::Legacy;break;
        default:break;
        }
        const char* raw=reinterpret_cast<const char*>(ap.ssid);
        choices.add({std::string(raw,strnlen(raw,32)),ap.rssi,auth});
    }
    std::sort(choices.items.begin(),choices.items.end(),homepair::Network::better);
    view=View::Scan;
    return true;
}
bool join()
{
    if(!profile.ssidLen || profile.ssidLen>32 || profile.passLen<8 || profile.passLen>63)return false;
    wifi_config_t conf={};
    memcpy(conf.sta.ssid,profile.ssid,profile.ssidLen);
    memcpy(conf.sta.password,profile.pass,profile.passLen);
    conf.sta.threshold.authmode=WIFI_AUTH_WPA2_PSK;
    const bool ok=esp_wifi_set_config(WIFI_IF_STA,&conf)==ESP_OK && esp_wifi_connect()==ESP_OK;
    mbedtls_platform_zeroize(&conf,sizeof(conf));
    if(!ok)return false;
    view=View::Connecting;session.start=M5.millis();
    return true;
}
bool ip(esp_netif_ip_info_t& info)
{
    return sta && esp_netif_is_netif_up(sta) && esp_netif_get_ip_info(sta,&info)==ESP_OK &&
           info.ip.addr!=0;
}
std::string stage(const std::string& packet)
{
    if(view!=View::Pair || !profile.stage(packet))return "E";
    unsigned char digest[32];
    if(mbedtls_sha256(profile.secret,sizeof(profile.secret),digest,0)!=0){profile.clear();return "E";}
    for(int i=0;i<6;++i)snprintf(detail+2*i,3,"%02x",digest[i]);
    view=View::Confirm;changed=true;rendered=false;
    return "P";
}
}
