# AGENTS.md

本文件为 AI 编码代理（Claude Code 等）在本仓库中工作时提供指导。

## 项目是什么

XMiR-Patcher 是一个 PC 端独立 Python 工具，用于在局域网内"root"并修补运行官方 MiWiFi
（基于 OpenWrt）固件的小米/红米路由器：利用官方 WEB API 中的命令注入漏洞打开
SSH/telnet，然后安装永久 SSH、读取设备信息、转储/刷写固件、备份 MTD 分区、解锁网页
隐藏功能、安装英/俄翻译、替换 bootloader 等。目标路由器应在本地网络中（默认 IP
`192.168.31.1`，保存在 `config.txt`）。

仓库没有构建系统、没有测试、没有 linter。

## 如何运行

代码位于 `src/xmir_patcher/` 包中，模块既可以被导入也可以作为工具运行：
`python -m xmir_patcher.<name>`（如 `python -m xmir_patcher.connect6`）；
`xmir-patcher` 控制台入口指向 `xmir_patcher.menu:main`。

- **Windows**：`run.bat` → 交互菜单；`run.bat <模块名> [参数]`（`.py` 后缀可省，内部映射为
  `-m xmir_patcher.<模块名>`）→ 直接运行单个脚本。运行器优先使用项目 `.venv`，首次运行时
  自动引导（有 `uv` 则 `uv sync`，否则系统 Python 建 venv + `pip install -e .`）。
  早先仓库内置的 `python/` 嵌入式 3.8（含 `python38._pth`、`python/xmir_base` 副本）已删除，
  zip 下载不再自带解释器。`!START.bat` 只是新开一个控制台窗口调用 run.bat。
- **Linux/macOS**：`./run.sh`（优先走 `uv run`；无 uv 时创建 `venv/` 并 `pip install -e .`）或
  `./run.sh <模块名> [参数]`。依赖统一由 `pyproject.toml` 声明（requirements.txt 已移除）。
  需要 Python 3.8+（gateway.py 中硬性检查）和 openssl。
- **必须在仓库根目录运行**：`config.txt`、`tmp/`、`outdir/`、`backups/`、`data/`、`firmware/`
  等路径全部是相对路径；`run.sh` 会校验这一点。
- `menu.py` 把每个菜单项作为子进程运行（`sys.executable -m xmir_patcher.<name>`），因此所有
  顶层脚本必须保持"可独立运行、自行配置"。
- **测试**：`python -m unittest discover -s tests -t .`（纯 stdlib，无需额外依赖；
  `uv run` 或 `.venv` 内解释器均可运行）。

## 架构

### gateway.py —— 核心，其余一切构建于其上

`Gateway` 是单设备会话对象，覆盖两种访问阶段：

- **WEB API（root 之前）**：`detect_device()` 从 `/cgi-bin/luci/web` 页面抓取硬件名、ROM
  版本、MAC、nonce key；`web_login()` 以 sha1/sha256 密码哈希（`encryptmode` 来自
  `init_info`）登录换取 `stok` 令牌；`api_request()` 调用
  `http(s)://<ip>/cgi-bin/luci/;stok=<tok>/api/...`。`detect_hackCheck()` 探测固件输入过滤
  强度（1–3 级），决定哪些 exploit 可能有效。telnet 回退密码由 `get_xqpassword()` 计算：
  md5(序列号 + 反序 GUID salt) 前 8 位（salt 源自官方 mkxqimage 工具）。
- **Shell（root 之后）**：主通道是 ssh2-python 的 SSH（scp 上传/下载 + MD5 校验），telnet
  回退（上传 = gzip+base64 后按 400 字节 `echo` 分块写入临时文件再解码还原；下载 =
  `dd | base64` 分块取回），以及 FTP 回退（旧机型 exploit 路径）；由 `gw.use_ssh` /
  `gw.use_ftp` 标志选择通道，上层统一走 `run_cmd()`、`upload()`、`download()`、`ping()`。
- **连接拉起辅助**：`post_connect(exec_cmd)` 先试 SSH:22 → 失败则用 `bdata` 打开 telnet →
  必要时安装 dropbear（"XMiR-SSH"，`install_dropbearmulti`）。`create_gateway(...)` 是
  connect 脚本用的工厂函数（先检测 SSH 是否已通，已通时可能直接 `die`）。已假定设备
  被 root 过的功能脚本直接构造 `gateway.Gateway()`，它自动检测设备 + SSH，SSH 不可达即
  退出。
- **配置分两层**：持久层 `config.txt`（JSON：`device_ip_addr`、`img_write`）与**存放在
  `multiprocessing.shared_memory` 中的会话配置**（名为 `XMiR_<pid>`，1 MB JSON），通过
  `XMiR_cfg` 环境变量传给子进程。`passw`、`webpassword`、`ssh_port` 等敏感/活动状态都走
  共享内存——这就是菜单 → 子进程 → exploit 脚本链条保持同一登录会话的机制。属性访问器
  （`gw.passw`、`gw.ssh_port`、`gw.webpassword`）读写 shm；`gw.ip_addr` 读写 config.txt。
  不要用 argv/env/磁盘文件替换 shm，除非先确认子进程链条依然工作。

### Exploit 链条 —— connect*.py

`connect.py` 是入口：`model_id` 小于 R2100 的旧机型 → `connect1.py`（c_upload/netspeed
exploit，`ssh_port=122`）；其余机型按列表 `['connect6', 'connect5', 'connect7']` 顺序用
`import_module(name, gw)` 加载，直到某个成功。`import_module` 按文件路径加载与 gateway.py
同目录的 `connectN.py`（以 `xmir_patcher.connectN` 全名注册进 sys.modules），并把现成的
gateway 对象注入为 `inited_gw`，每个模块都以如下模式开头：

```python
try:
    gw = inited_gw
except NameError:
    gw = create_gateway(...)
```

每个模块定义若干 exploit 函数，把 shell 命令注入存在漏洞的官方接口（`misystem/arn_switch`、
`xqsystem/start_binding`、smartcontroller CVE-2023-26319、`xqsystem/get_icon`、
`datacenter7` 等），**先验证注入确实生效再使用**，验证手段因模块而异：

- `connect6`：注入执行 `uci set diag.config.iperf_test_thr=<标记数>` 并提交，用
  `get_diag_iperf_test_thr()` 读回比对；
- `connect5`：注入把系统时间设为标记值 `2033-01-02 03:04`，用 `get_device_systime()` 读回，
  随后恢复原时间；
- `connect7`：先探测 `get_icon` 接口存在（返回 PNG），再起本地 HTTPS 服务器（证书在
  `data/https/`），利用其 `name=/../..` 路径穿越让路由器从 PC 服务器拉取内容写出脚本
  `/etc/diag_info/stat/firewall/payload.sh`，脚本内按 `iperf_test_thr` 数值分发命令，执行结果
  同样经该 uci 值读回。

确认后模块执行 sed 解除 dropbear 限制、`nvram`/`bdata` 开关、`passwd root` 等命令打开
SSH/telnet，最后调用 `gw.post_connect(exec_cmd)`。exploit 不可用时抛 `ExploitNotWorked`，
connect.py 落到下一个模块。流程控制异常类定义在 gateway.py：`ExploitFixed`、
`ExploitNotWorked`、`ExploitError`。新增 exploit：照此模式写 `connectN.py` 并把模块名加进
`connect.py` 的 `exp_modules` 列表。`connect2.py`/`connect3.py`/`connect4.py` 仍在仓库中，
但 connect.py 里对它们的调度已全部注释（历史模块）。

`connect7.py` 在 Windows 上通过 `shexec.py` 提权执行 `netsh` 添加防火墙规则（规则名
`XMiR-Patcher_<python路径md5>`）。注意 `shexec.py` 的 ctypes `SHEXECINFO` 故意使用改名后的
结构体字段（`lpVVEERRBB`、`lpExeName` 等），且目标函数名在运行时从 shell32.dll 字节中
拼出——这是**为规避 Windows Defender 启发式检测的刻意混淆**（提交 "connect7: Rewrite
ShellExecute code"），不要把这些名字"恢复"成规范的 `lpVerb`/`ShellExecuteW`。

### 设备信息与二进制格式解析

- `read_info.py` —— `DevInfo` 经 shell 采集一切：dmesg、MTD 分区表、FDT/dts 分区、nvram、
  bdata、内核版本/cmdline、bootloader 类型（uboot/breed）、breed/uboot env 等；`SysLog`
  作为回退，解析下载下来的官方 syslog。功能脚本（`install_ssh`、`install_fw`、
  `activate_boot`、`create_backup`）都先实例化 `DevInfo`。
- `xqmodel.py` —— 机型注册表：`mi(id, "R3600", similar, altname)`，含 OpenWrt compatible
  名与别名。`model_id` 按数字排序并被代码直接比较（区分新旧机型分支）。
  **新增机型支持改这里。**
- `envbuffer.py` —— u-boot/breed env 分区编解码（带 CRC32 前缀的 `key\0value\0` 块）。
- `devtree.py` + `xmir_base/fdt`（现位于 `src/xmir_patcher/` 下）—— 最小化扁平 DTB 读取器，
  供 `install_fw.py` 使用。
- `xqimage.py` —— 官方 XQ `HDR1` 固件镜像头解析/构建（`miwifi_ssh.bin` 格式）；目前仅被
  已停用的历史模块 `connect3.py` 引用。
- `src/xmir_patcher/xmir_base/` —— 内置（vendored）第三方包：`fdt`、`telnetlib`（stdlib 版本
  在 Python 3.13 被移除）、`ubireader`（UBI/UBIFS）。`from xmir_patcher import xmir_base`
  （gateway.py 与各入口脚本都会执行）唯一的作用是把本目录插到 `sys.path` 最前面，使 vendored
  包的绝对自引用（`from ubireader import ...`）与 `import telnetlib`/`import fdt` 解析到内置
  副本——vendored 代码因此保持零修改字节拷贝，这个引导 import 必须出现在任何 vendored 模块
  使用之前。

### 功能脚本（菜单项）

- `install_ssh.py` —— 永久 SSH。补丁脚本存放于 `/etc/crontabs/patches/`，并同时挂入
  crontab 与 firewall include 脚本（`uci set firewall.*=include`），因此每次重启或固件升级
  后自动重新生效。需要 `kmod/` 中选择匹配的内核模块，文件名模板
  `kmod/xmir_patcher-{kver}-{arch}{preempt}.ko`（kver 4.4/5.4/6.6；arch arm64/armv7/mips；
  内核 banner 含 PREEMPT 时加 `-preempt` 后缀），该 ko 暴露
  `/sys/module/xmir_patcher/parameters/cmd`（`set_mtd_rw|bdata`）使通常只读的 bdata 分区可写。
- `unlock_features.py` —— 生成 `XQFeatures.lua`（功能开关表，安装到
  `/usr/lib/lua/xiaoqiang/`）以及 install/uninstall sh 脚本，使用同一套
  crontab+firewall 持久化机制。
- `install_lang.py` + `po2lmo.py`/`lmo2po.py` —— 把 `data/*.po` 翻译文件（base.en.po、
  base.ru.po）编译成 `.lmo` 上传安装；同时下载 luci 的 htm/lua 文件、扫描其中的中文字符串、
  生成 sed 替换脚本处理 .lmo 覆盖不到的部分。`lmo2po.py` 用于把 .lmo 反解析回 .po。
- `install_fw.py` —— 扫描 `firmware/` 目录中的固件镜像（用户自行放入，见
  `firmware/readme.txt`），解析官方 uImage/FIT/FDT/UBI 结构，可重打包/刷写为 OpenWrt
  （"100" 系列）、Padavan 或官方固件；`flash()`/`save_image_to_disk()` 写入 MTD。
  `create_backup.py` 全量转储 MTD 到 `backups/`。`install_bl.py breed|uboot` 刷 `bootloader/`
  中的镜像（breed 仅限 R3G/R3P/RM2100）。`activate_boot.py` 在 breed 或官方 u-boot 的 env 中
  切换启动分区/内核地址（官方 uboot 有单独实现的 env 写入算法）。
- 小型工具：`reboot`、`passw`、`read_dmesg`、`gateway <ip>`（修改设备 IP；均经
  `python -m xmir_patcher.<name>` 调用）。

### 提交进 git 的二进制/payload 目录

- `data/payload/`、`data/payload_ssh/` —— 各架构 busybox / dropbearmulti 二进制、sh 脚本、
  `speedtest_urls.xml`；`data/https/` —— 本地 HTTPS 服务器证书；`data/*.sh`、`data/*.po`。
  注意：`data/` 被列在 `.gitignore` 中但其文件已被跟踪——以后往这里加新文件需要
  `git add -f`。
- `kmod/`、`bootloader/` —— 预编译内核模块与 bootloader 镜像。
- 这些目录（连同 `firmware/`）留在仓库根、按 cwd 相对路径寻址，属于运行时**工作区**：
  不打进 wheel（`pyproject.toml` 中 wheel 仅含 `src/xmir_patcher`，sdist 额外携带它们）。
- `tmp/`、`outdir/`、`backups/`、`venv/`、`config.txt`、`full_info.txt` 是运行时产物
  （backups/ 与 venv/ 等按 .gitignore 规则处理）。

## 约定

- 提交信息风格：`subsystem: Short description`，subsystem 为本次改动的主要文件/模块名，
  例如 `connect6: Add new exploit "datacenter7" (for RP04/RP08)`、`gateway: Add support
  https`、`kmod: Add kmods for 6.6 linux kernels (only for ARM64)`。
- 每个入口脚本都以 `#!/usr/bin/env python3` / `-*- coding: utf-8 -*-` 头部块开头；跨模块
  引用一律用 `xmir_patcher.*` 包绝对导入，脚本可独立运行：`python -m xmir_patcher.<name>`。
- 致命错误统一用 gateway.py 的 `die()`（打印 + `sys.exit`）；其余输出全为控制台
  `print(..., flush=True)`，没有 GUI。
- 远程文件上传后一律 MD5 校验；远程命令一律走 `gw.run_cmd()`（不要直接用裸 socket），
  以保证 SSH/telnet 回退链条始终可用。
- `.github/workflows/traffic.yml` 只负责把 clone/下载统计汇总成 `gh-pages` 分支上的 SVG
  徽章（README 计数器），与工具本身无关。
