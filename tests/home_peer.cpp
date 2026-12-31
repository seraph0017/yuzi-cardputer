#include "home_pair.h"
#include "voice_link.h"
#include <iostream>
#include <cassert>
int main(){
    homepair::Profile p;
    p.version=p.ssidLen=1;p.ssid[0]='x';p.passLen=8;memset(p.pass,'a',8);
    homepair::Handshake hs;hs.live=true;
    std::cin.read(reinterpret_cast<char*>(p.secret),32);
    std::cin.read(reinterpret_cast<char*>(hs.nonce),32);
    std::string hash(64,0),pcm(8044,0);
    std::cin.read(hash.data(),64);std::cin.read(pcm.data(),8044);
    vlink::Wire wire;wire.clear();
    vlink::Session s;s.begin(0,pcm.size(),hash);
    std::string line;
    while(std::getline(std::cin,line)){
        std::string req,out;
        for(size_t i=0;i<line.size();i+=2)req+=char(std::stoi(line.substr(i,2),nullptr,16));
        if(req=="confirm")assert(s.confirm());
        else if(hs.live && req=="YZH1")out.assign(reinterpret_cast<char*>(hs.nonce),32);
        else if(hs.live)hs.accept(p,req,wire,out);
        else wire.handle(req,out,[&](const std::string& r){
            return s.exchange(r,[&](size_t pos,size_t len){return pcm.substr(pos,len);});
        });
        for(unsigned char c:out)printf("%02x",c);
        std::cout<<std::endl;
    }
}
