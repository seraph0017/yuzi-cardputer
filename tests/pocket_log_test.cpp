#include "pocket_log.h"
#include <cassert>
#include <fstream>
using namespace pocket;
int main(int argc,char** argv){
    assert(argc==2);
    const std::string root=argv[1];
    std::ofstream(root+"/REC00001.WAV")<<"synthetic sentinel";
    Store disk(root);
    Board b;
    assert(disk.load(b.items) && b.items.empty());
    b.open(Quick); b.key("1");
    for(auto k:{"y","u","z","i","1","enter"}) b.key(k);
    assert(b.pending && b.items[0].text=="鱼籽");
    assert(!disk.save(b.items,65536)); b.ack(false);
    assert(!b.pending && b.unsaved);
    assert(disk.save(b.items,512*1024)); b.ack(true);
    Board again; Store reload(root);
    assert(reload.load(again.items) && again.items[0].text=="鱼籽");
    b.key("enter"); b.key("t");assert(b.tab==Today && b.items[0].kind==Today);
    b.ack(true);b.key("2");assert(b.items[0].star); b.ack(true);
    b.key("enter");assert(b.items[0].done && b.visible()==0); b.ack(true);
    b.open(Done);b.key("enter");assert(!b.items[0].done && b.items[0].kind==Today); b.ack(true);
    b.open(Today);b.key("d");b.key("m");assert(b.tab==Later);b.ack(true);
    b.key("d");b.key("del");b.key("GO");assert(b.items.size()==1);
    assert(disk.save(b.items,512*1024));
    Store newest(root); Items latest;
    assert(newest.load(latest) && latest[0].kind==Later && latest[0].star);
    std::ifstream input(root+"/YZB.DAT",std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(input)),{});
    for(size_t n=0;n<bytes.size();++n){
        std::ofstream(root+"/YZB.DAT",std::ios::binary|std::ios::trunc).write(bytes.data(),n);
        Store interrupted(root);Items previous;
        assert(interrupted.load(previous) && interrupted.recovered && previous[0].kind==Quick);
    }
    bytes.back()^=1;
    std::ofstream(root+"/YZB.DAT",std::ios::binary|std::ios::trunc)<<bytes;
    Store recover(root);Items result;assert(recover.load(result) && result[0].kind==Quick);
    std::ofstream(root+"/YZA.DAT",std::ios::binary|std::ios::trunc)<<"bad";
    Store corrupt(root);assert(!corrupt.load(result) && !corrupt.save(result,512*1024));
    b.open(Later); b.key("d"); b.key("del");b.key("enter");assert(b.items.empty());
    b.ack(true);b.open(Quick);
    for(int i=0;i<limit;++i){b.key("1");b.text=std::string(512,'A');b.key("enter");b.ack(true);}
    b.key("1");assert(b.mode==List && b.items.size()==limit);
    std::string sentinel;
    std::ifstream recording(root+"/REC00001.WAV");std::getline(recording,sentinel);
    assert(sentinel=="synthetic sentinel");
    b.key("enter");assert(b.lines()>3);b.key(".");assert(b.offset==3);
    b.key("E");b.text="已修改";b.key("GO");assert(b.items.back().text.size()==512);
    b.key("e");b.text="已修改";b.key("enter");assert(b.items.back().text=="已修改");
    b.ack(false);b.key("R");assert(b.pending);b.ack(true);assert(!b.unsaved);
    puts("PASS quick notes, task lifecycle, reserve, reload, damaged slot, limit");
}
