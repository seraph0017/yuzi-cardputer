#pragma once
#include "home_pair.h"

namespace homepair {
// Network byte order. The session nonce already belongs to the public challenge.
// Authentication of this hint never replaces the subsequent mutual handshake.
inline bool beacon(const Profile& p,const Handshake& hs,uint32_t ip,unsigned char (&out)[72]){
    if(!p.valid() || !hs.live || !ip)return false;
    memcpy(out,"YZD1",4);
    memcpy(out+4,&ip,4);
    memcpy(out+8,hs.nonce,32);
    return mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256),
                           p.secret,32,out,40,out+40)==0;
}
}
