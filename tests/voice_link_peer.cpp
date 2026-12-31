// Pipe-only emulator of the production firmware protocol; no network or hardware.
#include "voice_link.h"
#include "voice_wire.h"
#include <iostream>
#include <sstream>
#include <cassert>
int main(){
    vlink::Session s;
    vlink::Wire w;
    std::string pcm,hash;
    std::getline(std::cin,hash);
    size_t n=0;
    std::cin>>n;std::cin.get();
    assert(n<=80044);
    pcm.resize(n);std::cin.read(&pcm[0],n);
    std::cin.read(reinterpret_cast<char*>(w.key),16);
    s.begin(0,n,hash);
    std::string line;
    while(std::getline(std::cin,line)){
        if(line=="confirm"){while(s.page+1<s.pages())s.move(1);std::cout<<s.confirm()<<std::endl;continue;}
        if(line=="cancel"){s.cancel();std::cout<<"OK"<<std::endl;continue;}
        if(line=="kind"){std::cout<<s.kind<<std::endl;continue;}
        if(line=="text"){std::cout<<s.text<<std::endl;continue;}
        std::string packet,out;
        for(size_t i=0;i<line.size();i+=2)packet+=char(std::stoi(line.substr(i,2),nullptr,16));
        bool ok=w.handle(packet,out,[&](const std::string& req){
            return s.exchange(req,[&](size_t pos,size_t len){return pcm.substr(pos,len);});
        });
        if(!ok)std::cout<<"reject";
        else for(unsigned char c:out)printf("%02x",c);
        std::cout<<std::endl;
    }
}
