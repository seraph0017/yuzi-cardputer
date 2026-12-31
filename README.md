# 鱼籽 · Yuzi Cardputer

基于 [Pocket OS / ABVx](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV) 的个人随身终端，面向 **M5Stack Cardputer ADV（ESP32-S3，240 × 135）**。优先在离线环境中记录、查阅和回放。

## 2026-12-31 · P6.5 源码快照

| 阶段 | 证据与边界 |
|---|---|
| P6.5 · b92d4c1 | 固件已编译，主机模拟和独立复核通过。Mac 登录项已启动，**新版 ADV 尚未刷入**。 |
| P6.4.1 · b094605 | 实机已验证应用写入、完整读回与启动，家庭 Wi-Fi 配对、真人语音转写、确认发送、回答回屏首次通过。 |
| bc97448 | 中文新录回放有人声的历史基线。 |

短哈希为原开发仓版本，非此快照仓的提交。先看[当前状态](docs/PROJECT_STATUS.md)、[硬件验收](docs/HARDWARE_ACCEPTANCE.md)和[后续路线](docs/ROADMAP.md)。

## 从首页开始

- [日常首页](docs/YUZI-DAILY.md)：回车打开应用，Q 速记、T 今天、N 笔记；[离线拼音](docs/YUZI-ZH.md)用 Tab 切换中英文。无卡的 N 草稿只在内存，[Q/T 共用 16 条机身记录](docs/YUZI-POCKET.md)。
- R 本地短录最长 20 秒，V 语音提问最长 5 秒。保留 ADV 专用 GPIO46 修复，不适用于原版 Cardputer。
- [家庭语音](docs/YUZI-VOICE.md)：H 配对。在已刷版 V 保存后按 2；候选版也可在录制中按 2。Mac 本地转写，核对文字后才送 CC Switch；新版的速记和待办草稿要再次编辑确认才入库。
- [收件工具](docs/YUZI-BRIDGE.md)与[本地导入](tools/yuzi-ingest/)不等于自动同步。配对前阅读[数据边界](docs/DATA_SAFETY.md)：机身 NVS 未加密。

## 界面预览

主机合成画面，不是实机照片。

![语音问答和草稿](docs/preview/voice.png)

[家庭 Wi-Fi](docs/preview/overview.png) · [首页](docs/preview/daily.png) · [速记待办](docs/preview/pocket.png) · [165 个画面](docs/preview/all.png) · [15 项菜单](docs/preview/all-15.png)

## 开发

使用 ESP-IDF 5.4.4，在已配置的 ESP-IDF 环境中从仓库根运行：

```sh
sh tools/check_host.sh
idf.py build
```

主机检查和编译不代表设备验收。公开快照未包含本地 Git 历史和外层工作区，因此 tools/zh 下依赖历史提交或外层夹具的对比脚本需原开发环境。文档中的短提交号指本地历史。

本仓库不含设备备份、录音、个人设置或预编译固件。操作硬件前应独立核实机型、分区与备份，勿直接套用上游刷写流程。

## 来源与许可

[上游说明](README.upstream.md)记录原项目的功能与发布流程，不代表鱼籽实测状态。保留[原项目 MIT 许可](LICENSE)、[依赖说明](docs/DEPENDENCIES.md)、[efont 字体许可](docs/EFONT-LICENSE.txt)及各组件的原始许可。
