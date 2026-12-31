#pragma once
#include "voice_wire.h"
#include <mbedtls/md.h>
extern "C" {
#include <mbedtls/constant_time.h>
}
#include <cstdint>

namespace homepair {
// Fixed-size record; no other namespace, file, or Wi-Fi driver config is touched.
struct Profile {
    uint8_t version=0, ssidLen=0, passLen=0;
    unsigned char ssid[32]{}, pass[63]{}, secret[32]{};
    void clear(){mbedtls_platform_zeroize(this,sizeof(*this));}
    bool valid() const {
        if(version!=1 || !ssidLen || ssidLen>32 || passLen<8 || passLen>63)return false;
        for(int i=0;i<ssidLen;++i)if(ssid[i]<32 || ssid[i]==127)return false;
        for(int i=0;i<passLen;++i)if(pass[i]<32 || pass[i]>126)return false;
        for(auto b:secret)if(b)return true;
        return false;
    }
    bool stage(const std::string& packet){
        if(packet.size()!=33 || packet[0]!='P')return false;
        memcpy(secret,packet.data()+1,32);
        return valid();
    }
};
static_assert(sizeof(Profile)==130);
struct Handshake {
    unsigned char nonce[32]{};
    bool live=false;
    void clear(){mbedtls_platform_zeroize(this,sizeof(*this));}
    // The client proves possession before receiving a device proof; neither
    // a public challenge nor a fixed MAC address can authorize a transfer.
    bool accept(const Profile& profile,const std::string& packet,vlink::Wire& wire,std::string& response){
        if(!live || !profile.valid() || packet.size()!=68 || packet.compare(0,4,"YZH1"))return false;
        unsigned char message[69]={'Y','Z','H','1',0},out[32]{};
        memcpy(message+5,nonce,32);
        memcpy(message+37,packet.data()+4,32);
        auto mac=[&](unsigned char tag){
            message[4]=tag;
            return mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256),
                    profile.secret,32,message,sizeof(message),out)==0;
        };
        if(!mac('C') || mbedtls_ct_memcmp(out,packet.data()+36,32)!=0 || !mac('S'))return false;
        response.assign(reinterpret_cast<char*>(out),32);
        if(!mac('K'))return false;
        memcpy(wire.key,out,16);wire.next=1;
        mbedtls_platform_zeroize(out,sizeof(out));clear();return true;
    }
};
}
