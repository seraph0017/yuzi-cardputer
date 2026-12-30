# 鱼籽 · Yuzi Cardputer

基于 [Pocket OS / ABVx](https://github.com/markoblogo/Pocket-OS-Cardputer-ABV) 的个人随身终端，面向 **M5Stack Cardputer ADV（ESP32-S3，240 × 135）**。优先在离线环境中记录、查阅和回放。

## 当前状态

本仓库首次导入的是 2026-12-31 的本地开发快照 `7f002fb`，不是已经完成实机验收的固件发布版。

| 本地版本 | 验证范围 |
| --- | --- |
| `7f002fb` | 跨页面排版，已有主机像素检查和编译记录，未刷入 |
| `9e71db3` | 主菜单修正，已验证写入与启动，习惯页提示贴底，未复验录放 |
| `bc97448` | 中文界面，已确认新录音人声回放清晰 |

- 15 项中文启动菜单、内嵌 UI 字库、长字段省略。尚非完整中文输入或通用阅读字库。
- 仅在识别为 ADV 且麦克风输入为 GPIO46 时释放输出并设为输入下拉。请勿直接套用到原版 Cardputer。
- 无卡短录约 20 秒。microSD 长录、可靠同步、自动转写和 Agent 看板仍属后续计划。
- [本地收件原型](tools/yuzi-ingest/)用于校验已导出的文件，不是联网同步服务。

## 界面预览

左侧为旧版，右侧为候选版。下图由固件绘制函数和合成数据生成，不是 LCD 实拍。

![习惯页与主菜单前后对比](docs/preview/compare.png)

[跨页示例](docs/preview/pages.png) · [63 个画面](docs/preview/all.png) · [15 项菜单](docs/preview/all-15.png) · [中文排版说明](docs/YUZI-ZH.md)

## 开发

使用 ESP-IDF 5.4.4，在已配置的 ESP-IDF 环境中从仓库根运行：

```sh
sh tools/check_host.sh
idf.py build
```

主机检查和编译不代表设备验收。首次公开快照未包含本地 Git 历史和外层工作区，因此 tools/zh 下依赖历史提交或外层夹具的对比脚本需原开发环境。文档中的短提交号指本地历史。

本仓库不含设备备份、录音、个人设置或预编译固件。操作硬件前应独立核实机型、分区与备份，勿直接套用上游刷写流程。

## 来源与许可

[上游说明](README.upstream.md)记录原项目的功能与发布流程，不代表鱼籽实测状态。保留[原项目 MIT 许可](LICENSE)、[依赖说明](docs/DEPENDENCIES.md)、[efont 字体许可](docs/EFONT-LICENSE.txt)及各组件的原始许可。
