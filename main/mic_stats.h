#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace micstats {
inline uint8_t pcm8(int16_t sample) {
    return static_cast<uint8_t>((static_cast<int32_t>(sample) + 32768) >> 8);
}
struct Window {
    int low=32767, high=-32768, qlow=255, qhigh=0;
    int64_t sum=0, squares=0;
    int count=0, clipped=0;
    void add(int16_t sample) {
        const int x=sample, q=pcm8(sample);
        if (x<low) low=x;
        if (x>high) high=x;
        if (q<qlow) qlow=q;
        if (q>qhigh) qhigh=q;
        sum+=x;
        squares+=int64_t(x)*x;
        ++count;
        if (x<=-32752 || x>=32751) ++clipped;
    }
    int span() const {return count ? high-low : 0;}
    int decodedSpan() const {return count ? (qhigh-qlow)*256 : 0;}
    int rms() const {
        if (!count) return 0;
        // DC-removed RMS. Each window holds <=8192 samples.
        return static_cast<int>(std::sqrt(double(squares*count-sum*sum))/count+0.5);
    }
};
struct Session {
    Window quiet, speech;
    int blocks=0;
    bool done() const {return blocks>=13;}
    bool speaking() const {return blocks>=5 && !done();}
    void consume(const int16_t* data) {
        if (done()) return;
        if (blocks) {
            Window& w=speaking()?speech:quiet;
            for (size_t i=0;i<1024;++i) w.add(data[i]);
        }
        ++blocks; // discard initial transient, then 4 quiet and 8 speech blocks
    }
};
template<class Bus> int codec(Bus& bus) {
    constexpr uint8_t regs[][2]={{1,0xBA},{2,0x18},{0x0D,1},{0x0E,2},
                                 {0x14,0x10},{0x17,0xBF},{0x1C,0x6A}};
    int mismatch=0;
    for (const auto& item:regs) {
        uint8_t value=0;
        if (!bus.readRegister(0x18,item[0],&value,1,100000)) return -int(item[0]);
        if (!mismatch && value!=item[1]) mismatch=item[0];
    }
    return mismatch;
}
}
