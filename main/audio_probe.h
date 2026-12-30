#pragma once
#include <cstdint>
#include <cstdio>

// This is evidence of software state only, not proof of acoustic output.
struct AudioProbe {
    bool route = false, began = false, running = false;
    int codec = -1; // -1: read unavailable, 0: mismatch, 1: expected
    int volume = 0;
    int submitted = -1, active = -1;
    char line[40] = {};

    void format() {
        std::snprintf(line, sizeof(line), "ADV%d B%d R%d C%c V%d Q%c P%c",
                      route, began, running, marker(codec), volume,
                      marker(submitted), marker(active));
    }
    static char marker(int state) { return state < 0 ? '-' : state ? '1' : '0'; }

    template<class Device>
    void inspect(Device& dev, bool isAdv, bool initOk) {
        *this = {};
        const auto cfg = dev.Speaker.config();
        route = isAdv && cfg.pin_bck == 41 && cfg.pin_ws == 43 && cfg.pin_data_out == 42;
        began = initOk;
        running = dev.Speaker.isRunning();
        volume = dev.Speaker.getVolume();
        if (route) {
            constexpr uint8_t regs[][2] = {{0x0D,0x01},{0x12,0x00},{0x13,0x10},{0x32,0xBF}};
            codec = 1;
            for (const auto& reg : regs) {
                uint8_t val = 0;
                if (!dev.In_I2C.readRegister(0x18, reg[0], &val, 1, 100000)) {
                    codec = -1;
                    break;
                }
                if (val != reg[1]) codec = 0;
            }
        }
        format();
    }

    void observe(bool result, bool playing) {
        submitted = result;
        active = playing;
        format();
    }
};
