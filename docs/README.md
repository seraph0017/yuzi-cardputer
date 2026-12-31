# 鱼籽文档导航

[项目入口](../README.md) · [现状](PROJECT_STATUS.md) · [路线](ROADMAP.md) · [验收](HARDWARE_ACCEPTANCE.md) · [数据安全](DATA_SAFETY.md)

[首页](YUZI-DAILY.md) · [中文输入](YUZI-ZH.md) · [速记待办](YUZI-POCKET.md) · [收件](YUZI-BRIDGE.md) · [语音](YUZI-VOICE.md)

下方英文索引保留原项目版本信息，勿将其发布流程当作鱼籽更新指令。

---

# Documentation index

| Document | Status | Use |
| --- | --- | --- |
| `INSTALL.md` | Current | Backup, flash and first boot |
| `SMOKE_TEST.md` | Current acceptance contract | Host and physical-device checks |
| `HARDWARE_ACCEPTANCE.md` | Open release gate | Evidence required before stable release |
| `DATA_SAFETY.md` | Current | Storage guarantees and limits |
| `PROJECT_STATUS.md` | Current | Implemented behavior and open evidence |
| `DEPENDENCIES.md` | Current | Version, source and license provenance |
| `ROADMAP.md` | Current direction | Work after the release candidate |
| [VIDEO.md](VIDEO.md) | rc6 pilot | Video conversion, playlists, startup clip and diagnostics |
| `GAMES.md` | Current | Rules, controls, orientation and Games checks |
| `FIRMWARE_MODULES.md` | Current | Ownership of rules, rendering and hardware |
| `AUDIT_2026-12-04.md` | Scoped rc4 review | Findings, fixes and remaining evidence |
| `EMULATOR.md` | Experimental, exercised | Real firmware, 3D viewer, controls and reproducible setup |
| `PLAUD_LINK.md` | Local integration | Note Pro simulation, Companion sessions and filming; no cloud login |
| `FRAMEWRIGHT.md` | Capture contract | Whole-device recordings, receipts and editing handoff |
| `TONFELD.md` | Current | Optional LAN player controls; old YTMamp links redirect here |
| `DEMO_PLAN.md` | Physical filming plan | Actual-device demo after the relevant smoke checks |
| `ARCHITECTURE_DECISIONS.md` | Mixed history/current | Accepted decisions and hardware-gated proposals |
| Other architecture documents | Reference or proposal | Read their status statement before implementation |

Published release status belongs in `PROJECT_STATUS.md`; physical-device evidence
belongs in `HARDWARE_ACCEPTANCE.md`. `SMOKE_TEST.md` defines the procedure and
links to the acceptance record. A proposal or simulator result does not establish
physical Cardputer behavior.

Dated release reviews and `archive/` are historical evidence, not the current
feature matrix. Research-donor documents are proposals, not adopted runtimes.

- [Emulator media and review capture](EMULATOR_MEDIA.md): shared source folders, disposable FAT, English UI and native capture.
