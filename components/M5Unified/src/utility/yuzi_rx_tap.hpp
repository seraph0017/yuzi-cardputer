#pragma once
#include <cstddef>
#include <cstdint>
#include <atomic>

// Single RX producer. Arm before begin(), publish via the driver's per-block
// release/acquire, detach after end(). No sample history or file output.
namespace yuzi_rx {
struct Snapshot {
    int lo=32767, hi=-32768;
    unsigned count=0, skip=0, levels=0;
    unsigned slot=0, divider=0;
    bool route=false, changed=false;
    int span() const {return count ? hi-lo : 0;}
    void observe(const int16_t* buf, unsigned words, unsigned pins,
                 unsigned mask, unsigned n, bool mapped) {
        if (skip>=words) {skip-=words;return;}
        buf+=skip;
        words-=skip;
        skip=0;
        if (!count) {slot=mask;divider=n;route=mapped;}
        if (slot!=mask || divider!=n || route!=mapped) changed=true;
        levels|=pins;
        for (unsigned j=0;j<words;++j) {
            int x=buf[j];
            if (x<lo) lo=x;
            if (x>hi) hi=x;
        }
        count+=words;
    }
};
inline std::atomic<Snapshot*> target{nullptr};
}
