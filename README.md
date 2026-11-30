[![Download latest](https://img.shields.io/badge/⏬-Download_latest-green)](https://github.com/Dawn-515/xmir-patcher/archive/refs/heads/dev.zip)
[![dowloads](https://raw.githubusercontent.com/Dawn-515/xmir-patcher/gh-pages/traffic/clones.svg)](https://github.com/Dawn-515/xmir-patcher/archive/refs/heads/dev.zip)
[![GitHub Stars](https://img.shields.io/github/stars/Dawn-515/xmir-patcher?style=flat)](https://github.com/Dawn-515/xmir-patcher/stargazers)
[![ViewCount](https://views.whatilearened.today/views/github/Dawn-515/xmir-patcher.svg)](https://github.com/Dawn-515/xmir-patcher)
[![Donations Page](https://github.com/andry81-cache/gh-content-static-cache/raw/master/common/badges/donate/donate.svg)](https://github.com/remittor/donate)

# XMiR-Patcher

固件修补工具 / Firmware patcher for Xiaomi routers

在局域网内 root 并修补小米/红米路由器官方 MiWiFi（基于 OpenWrt）固件的 PC 端
Python 工具：利用官方 WEB API 的命令注入漏洞打开 SSH/telnet，随后即可安装永久
SSH、转储与刷写固件、解锁网页隐藏功能、安装翻译、更换 bootloader 等。

> **English**: a PC-side Python tool that roots and patches Xiaomi/Redmi routers
> running stock MiWiFi firmware over the LAN — public web-API command-injection
> exploits open SSH, then permanent SSH, firmware flashing, full-flash backups,
> feature unlocks, EN/RU translations and bootloader replacement follow.

## 功能一览

* **Exploit 链自动回退**：依次尝试多个官方接口注入点，并自动探测固件输入过滤
  等级；某个漏洞被官方修复时自动降级到下一个可用途径
* **永久 SSH**：dropbear + 内核模块（解除 bdata 分区写保护），补丁经
  crontab + firewall 双挂载持久化，固件升级后自动重新生效
* **备份**：全片 Flash 转储 / 指定 MTD 分区备份（含分区表、dmesg、nvram 采集）
* **刷写固件**：解析官方 uImage/FIT/FDT/UBI 镜像，可重打包并刷写 OpenWrt、
  Padavan 或官方固件；支持启动分区切换
* **网页增强**：解锁隐藏功能项、安装英/俄语言包
* **Bootloader**：为支持的机型刷写 Breed / u-boot
* **机型支持**：数十款小米/红米机型，完整列表见
  [src/xmir_patcher/xqmodel.py](src/xmir_patcher/xqmodel.py)

## 环境要求

* 电脑与目标路由器处于同一局域网（默认设备地址 `192.168.31.1`）
* 已知路由器 WEB 管理密码
* Python 3.8+（推荐直接安装 [uv](https://docs.astral.sh/uv/)，依赖与环境自动管理）
* ⚠️ 仅用于你自己拥有或有权处置的设备；刷机有变砖风险，**操作前先用"创建完整备份"**

## Usage / 使用方法

### Windows

* Install `uv` (recommended) or Python 3.8+
* Run `run.bat`（首次运行自动创建 `.venv` 并安装依赖）
* 单步运行：`run.bat connect`、`run.bat gateway 192.168.31.1`、
  `run.bat install_fw`（裸模块名自动解析到 `src/xmir_patcher/` 各子包，
  完整点分名如 `install.install_fw` 亦可）

### Linux / Mac OS

* Install `uv` (recommended) or python 3.8+ and openssl
* Run `./run.sh`（同样自动引导环境；单步：`./run.sh connect`）

### 典型流程

1. 菜单 `2` 连接设备（运行 exploit，打开 SSH）
2. 菜单 `6` 安装永久 SSH
3. 菜单 `4` 创建完整备份
4. 之后按需：`7` 刷固件 / `8` 扩展功能（改密码、解锁、语言、bootloader 等）

## 开发

```bash
uv sync                                          # 依赖 + 可编辑安装（Python 钉 3.13）
uv run python -m unittest discover -s tests -t . # 测试（纯 stdlib，无需设备）
uv run xmir-patcher install_fw                    # 单步运行任一工具模块（裸名自动解析）
```

项目结构、架构要点与贡献约定（面向代理/开发者）见 [AGENTS.md](AGENTS.md)。

## 仓库布局

```
src/xmir_patcher/        全部代码（菜单 / 连接 exploit / 安装 / 格式解析器）
data/ kmod/ bootloader/  运行所需的 payload、内核模块、bootloader 镜像
firmware/                用户放入待刷写的固件文件
tmp/ outdir/ backups/    运行时产物（已被 gitignore）
tests/                   unittest 套件
```

## 许可证

本项目顶层代码采用 [MIT](LICENSE)。**边界声明**：`src/xmir_patcher/xmir_base/`
为 vendored 第三方组件，各自保留原许可证、不受 MIT 覆盖——

| 组件 | 许可证 |
|---|---|
| ubireader | GPL-3.0-or-later |
| fdt | Apache-2.0 |
| telnetlib（stdlib 回移） | PSF |

其中 `ubireader` 由 `install/install_fw.py` 在运行时 import；就包含该组件的组合
分发，以 GPL-3.0+ 的义务为准。

## 维护（fork 徽章自托管）

clone/view 计数徽章由本仓库自带的 `Collect GitHub Traffic` 工作流发布到
`gh-pages` 分支（fork 继承后需一次性配置）：

1. fork 的 Settings → Actions → General：Workflow permissions 改为
   *Read and write*
2. Secrets 中添加 `GH_PAT`（对本仓库有写权限的 PAT；GitHub traffic API 不接受
   Actions 内置的 `GITHUB_TOKEN`）
3. Actions 页手动运行一次该工作流并勾选 `init_pages=true`，创建 gh-pages 分支
   （在此之前，dowloads 计数徽章暂时显示为失效占位）
4. 之后每日 04:00 UTC 自动更新；合并 dev → main 后，把上文下载链接中的
   `dev` 改为 `main`

## Donations

[![Donations Page](https://github.com/andry81-cache/gh-content-static-cache/raw/master/common/badges/donate/donate.svg)](https://github.com/remittor/donate)

---

本仓库 fork 自 [openwrt-xiaomi/xmir-patcher](https://github.com/openwrt-xiaomi/xmir-patcher)。
