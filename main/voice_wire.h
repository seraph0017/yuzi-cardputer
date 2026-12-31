#pragma once
#include <mbedtls/gcm.h>
#include <mbedtls/platform_util.h>
#include <cstring>
#include <string>

namespace vlink {
// One ephemeral AES-128-GCM key per direct session. Nonces are a direction
// byte, a fresh client prefix and a big-endian request sequence.
struct Wire {
    unsigned char key[16]{};
    unsigned char prefix[7]{};
    uint32_t next=1;
    void clear(){mbedtls_platform_zeroize(key,sizeof(key));next=0;}
    bool crypt(bool seal,const unsigned char* client,uint32_t seq,const std::string& input,std::string& result){
        if(!seq || (!seal && input.size()<17))return false;
        unsigned char iv[12]={};
        iv[0]=seal?'S':'C';
        memcpy(iv+1,client,7);
        for(unsigned i=0;i<4;i++)iv[11-i]=uint8_t(seq>>(8*i));
        const auto* in=reinterpret_cast<const unsigned char*>(input.data());
        size_t len=seal?input.size():input.size()-16;
        result.resize(seal?len+16:len);
        auto* out=reinterpret_cast<unsigned char*>(&result[0]);
        mbedtls_gcm_context ctx;
        mbedtls_gcm_init(&ctx);
        int rc=mbedtls_gcm_setkey(&ctx,MBEDTLS_CIPHER_ID_AES,key,128);
        if(!rc){
            const unsigned char aad[]={'Y','Z','V','1'};
            rc=seal ? mbedtls_gcm_crypt_and_tag(&ctx,MBEDTLS_GCM_ENCRYPT,len,iv,sizeof(iv),
                          aad,sizeof(aad),in,out,16,out+len)
                    : mbedtls_gcm_auth_decrypt(&ctx,len,iv,sizeof(iv),aad,sizeof(aad),
                          in+len,16,in,out);
        }
        mbedtls_gcm_free(&ctx);
        if(rc)result.clear();
        return !rc;
    }
    template<class Handler> bool handle(const std::string& packet,std::string& response,Handler handler){
        if(packet.size()<28 || packet.size()>508 || !next || next>1000)return false;
        uint32_t seq=0;
        for(int i=0;i<4;++i)seq=(seq<<8)|uint8_t(packet[i]);
        std::string request;
        const auto* client=reinterpret_cast<const unsigned char*>(packet.data()+4);
        if(seq!=next || (seq>1 && memcmp(prefix,client,7)) ||
           !crypt(false,client,seq,packet.substr(11),request))return false;
        if(seq==1)memcpy(prefix,client,7);
        ++next;
        return crypt(true,prefix,seq,handler(request),response);
    }
};
}
