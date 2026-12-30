#pragma once
#include "mic_stats.h"

namespace micmatrix {
// This pinned Mic_Class clamps producer output to [-32752,32751]. The
// reserved value below is therefore not a legal delivered PCM16 sample.
constexpr int16_t marker = INT16_MIN;
struct Mode { int rate; bool left; const char* label; };
constexpr Mode modes[]={{4000,false,"4R"},{4000,true,"4L"},
                        {16000,false,"16R"},{16000,true,"16L"}};
constexpr int total=sizeof(modes)/sizeof(modes[0]);
struct Result {
    micstats::Window samples;
    int missing=0, zeros=0, blocks=0, adc=0;
    uint32_t elapsed=0;
    void collect(const int16_t* data, size_t n) {
        for (size_t i=0;i<n;i++) {
            if (data[i]==marker) { ++missing; continue; }
            if (data[i]==0) ++zeros;
            samples.add(data[i]);
        }
        ++blocks;
    }
    const char* state() const {
        if (missing) return "MISS";
        if (!samples.count) return "--";
        if (zeros==samples.count) return "ZERO";
        if (!samples.span()) return "DC";
        return "VAR";
    }
};
}
