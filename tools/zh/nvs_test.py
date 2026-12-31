"""Execute production startup logic against synthetic IDF failure codes only."""
from pathlib import Path
import subprocess,tempfile
src=(Path(__file__).resolve().parents[2]/'main/main.cpp').read_text()
def function(name):
    start=src.index('bool '+name+'(char* err, size_t err_len)\n{')
    return src[start:src.index('\n}',start)+2]+'\n'
code=r'''
#include <cassert>
#include <cstdio>
#include <cstring>
using esp_err_t=int;
constexpr int ESP_OK=0,ESP_ERR_NVS_NO_FREE_PAGES=1,ESP_ERR_NVS_NEW_VERSION_FOUND=2,ESP_ERR_INVALID_STATE=3;
int nvs=0,calls=0,erase=0,net=0,mounts=0,stops=0,stop_rc=0;
bool transfer_stop_required=false,connection_stack_ready=false,connection_http_on=false,connection_wifi_on=false;
bool connection_upload_mutex=false,connection_upload_complete=false,http=false;
void* connection_httpd=nullptr; void* connection_ap_netif=nullptr;
char connection_ap_password[16]={};
const char* esp_err_to_name(int){return "ERR";}
int nvs_flash_init(){++calls;return nvs;}
void nvs_flash_erase(){++erase;}
int esp_netif_init(){++net;return 0;}
int esp_event_loop_create_default(){return 0;}
void* esp_netif_create_default_wifi_ap(){return &net;}
struct wifi_init_config_t{};
#define WIFI_INIT_CONFIG_DEFAULT() wifi_init_config_t{}
int esp_wifi_init(wifi_init_config_t*){return 0;}
void initSd(){++mounts;} void initVoiceStorage(){++mounts;}
bool xSemaphoreCreateMutex(){return true;}bool xSemaphoreCreateBinary(){return true;}
struct wifi_config_t{struct {char ssid[32],password[64];int ssid_len,channel,max_connection,authmode;} ap;};
int esp_random(){return 0;}
bool generateTransferPassword(char*,size_t,int){return true;}
constexpr int WIFI_AUTH_WPA2_PSK=2,WIFI_MODE_AP=1,WIFI_IF_AP=1;
int esp_wifi_set_mode(int){return 0;}int esp_wifi_set_config(int,wifi_config_t*){return 0;}
int esp_wifi_start(){return 0;}int esp_wifi_stop(){++stops;return stop_rc;}
bool startConnectionHttp(char*,size_t){return connection_http_on=http;}
void setConnectionStatus(const char*,const char*){}
'''
code+=function('ensureConnectionStack')+function('startConnections')+r'''
int main(){
 char err[64]={};
 for(int i=ESP_ERR_NVS_NO_FREE_PAGES;i<=ESP_ERR_NVS_NEW_VERSION_FOUND+2;i++){
    calls=0;nvs=i;
    assert(!startConnections(err,sizeof(err)));
    assert(!erase && !mounts && !net && calls==1 && !connection_stack_ready && !connection_wifi_on);
    assert(!strncmp(err,"nvs ",4));
 }
 nvs=0;
 assert(!startConnections(err,sizeof(err)) && !connection_wifi_on && stops==1);
 stop_rc=1;
 assert(!startConnections(err,sizeof(err)) && connection_wifi_on && transfer_stop_required);
 assert(!startConnections(err,sizeof(err)) && stops==2);
 connection_wifi_on=transfer_stop_required=false; stop_rc=0;
 http=true;
 assert(startConnections(err,sizeof(err)) && connection_wifi_on && connection_http_on);
 assert(net==1);
 puts("PASS NVS fail closed x4; no erase, remount or network; HTTP failure rollback and normal retry");
}
'''
with tempfile.TemporaryDirectory() as d:
    Path(d,'n.cpp').write_text(code)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','n.cpp','-o','test'],cwd=d,check=True)
    subprocess.run(['./test'],cwd=d,check=True)
