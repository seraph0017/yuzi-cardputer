# 鱼籽路线图 · 2026-12-31

下列阶段是建议顺序，不是已交付清单。优先让 ADV 在不连 Mac、不买外设时也能常用。

| 阶段 | 建议范围 | 首个验收点 |
|---|---|---|
| P6.5 | 先验证当前候选 | 经授权更新后验证登录自启、地址变化、语音取消、问答和两种草稿重启重读 |
| P7.0 | 应用中心：分类、收藏、最近使用 | 15 个既有入口和快捷键仍可达，保留原编号和配置；无卡可用 |
| P7.1 | 内置红外发射 | 先支持一台自有设备的电源、音量或模式；学习信号需要接收器 |
| P7.2 | 游戏中心 | 在现有三款基础上先做小批原创数字、逻辑、迷宫游戏，支持暂停和退出 |
| P7.3–7.5 | BLE 键鼠与翻页、水平仪、计时工具、鱼苗桌面互动 | 逐项验证断开、功耗与按键冲突 |
| P8 | microSD 存储、长录音、中文小说、音频、离线阅读包 | SD 到货可提前验证 TXT、字库缺字、标点分页、章节和断点续读；EPUB 先评估主机转换 |
| P9 | 鱼哨与桌面助手 | 先只读状态，显示更新时间，断网仍可使用核心功能 |
| P10 | GNSS、LoRa、外壳 | 核对使用地区、芯片、驱动、总线共享和天线后再选型 |

## 范围与取舍

- 阅读已有基础阅读器与书签，游戏已有方块、纸牌和 DOOM LITE。社区项目仅作调研，未导入第三方整机镜像、游戏资源或书籍。移植前逐项核对许可证。
- 先用内置硬件，不急购副屏或旋钮。天线按用途选择；LoRa 不增强 Wi-Fi。厂商若仅提供整机固件，先索取硬件接口资料，避免牺牲现有系统。
- 4 MiB 应用槽仍余 2,289,104 B，不等于运行时可用 RAM。每次新增应用复核体积、堆峰值、字形、输入和离线退出。

---

以下保留上游路线，不代表鱼籽计划。

# Roadmap

## Current: rc4, Reader acceptance and a useful demo

Verify indexed Reader titles, selected-row scrolling and screen wake during
active speed reading on the ADV. Use the live 3D emulator for repeatable UI
checks and Framewright demonstrations, while keeping physical media, power,
audio and GNSS gates separate. Record the working device paths when available.

## Reliability

Complete verified internal Voice export and short-note transcription on the
owner's Mac. Exercise interrupted writes and storage recovery on backed-up
media. Recovery-folder pruning needs a measured retention policy; do not delete
older generations automatically just to reclaim space.

## Maintainability

Keep rules and renderers separate. Games is the first application module; move
another screen only when modifying its behavior. Preserve main-loop ownership
of audio, storage and network handoffs. Maintain the firmware size budget and
checksummed release packaging.

## GPS: paused

The CAP's expander answers at 0x43; direct GNSS UART tests received zero bytes.
Resume only after reseating/contact checks and, if needed, independent power or
USB-UART measurements. Raw NMEA comes before outdoor fix and Journey + Music.
Meshtastic is not planned.

## Later

Prepared-first Browser, more Reader/Notes polish, optional host routing and final
artwork. A real no-PSRAM ADV Doom donor exists, but its larger app partition,
engine/WAD licenses and memory lifecycle need separate qualification. It is not
a drop-in replacement for the integrated DOOM LITE game or the Voice layout.

## Emulator qualification

Keep input delivery acknowledged and working files on the internal temporary
disk. Extend one peripheral at a time: synthetic SD, then verified audio output
are proposed next slices. A cable indicator is not an implemented I2S stream.
Do not replace physical acceptance with simulator results.

## Unreleased PLAUD Link: preparation complete

The firmware session mode, Note Pro functional simulator and Companion local
sessions/import/capture have software checks. Keep hardware flashing and
Framewright handoff deferred until the owner explicitly resumes those phases.
After unboxing, verify the real Note Pro geometry/button behavior, authorize the
official client and implement/validate live account content mapping. Real microphone
recording, input loss and native save dialogs still require their acceptance checks.
