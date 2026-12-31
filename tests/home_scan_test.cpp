#include "home_view.h"
#include <cassert>
using namespace homepair;
int main(){
    Networks list;
    for(int i=0;i<100;++i)list.add({"AP"+std::to_string(i),-30,Auth::Open});
    list.add({"客厅family",-90,Auth::Mixed});
    list.add({"客厅family",-20,Auth::Open});
    list.add({"客厅family",-42,Auth::WPA2});
    std::sort(list.items.begin(),list.items.end(),Network::better);
    assert(list.truncated && list.items.size()==64);
    assert(list.items.front().name=="客厅family" && list.items.front().rssi==-42);
    assert(list.items.front().supported() && !list.items.back().supported());
    Networks small;
    for(int i=0;i<80;++i)small.add({"same",-60,Auth::WPA2});
    small.add({"second",-65,Auth::LegacyMixed});
    small.add({"",-50,Auth::Open});
    small.add({"bad\n",-50,Auth::WPA2});
    small.add({"test🌊",-50,Auth::WPA3});
    assert(small.items.size()==3 && !small.truncated);
    assert(displayName(small.items.back().name)=="test?" && !small.items.back().supported());
    Manual m;
    for(auto k:{"tab","t","i","n","g","1","tab","A","1","'","."})assert(m.input(k));
    assert(m.name=="厅A1'.");
    m.name=std::string(32,'a');
    assert(m.input("z") && m.name.size()==32 && m.ime.full);
    assert(m.input("del") && m.name.size()==31 && !m.ime.full);
}
