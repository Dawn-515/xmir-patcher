# AGENTS.md

本文件为 AI 编码代理在本仓库工作时提供指导；面向用户的文档见 README.md。

## 项目

PC 端 Python 工具，在局域网内 root 并修补小米/红米路由器的官方 MiWiFi 固件。
无构建系统、无 linter；代码全部在 `src/xmir_patcher/` 包内。包布局：
顶层为核心（`cli` 统一分派、`menu`、`gateway`、`connect` 分派器、`read_info`），
子包 `exploits/`（connect1–7 + shexec）、`install/`（install_ssh/install_fw/
install_lang/install_bl/unlock_features/activate_boot/create_backup）、
`formats/`（envbuffer/devtree/xqimage/po2lmo/lmo2po/xqmodel）、
`tools/`（reboot/passw/read_dmesg）、`xmir_base/`（vendored，零修改）。
裸名由 `cli.resolve()` 按文件系统解析成点分名，新增模块放入相应子包即自动可用。

## 常用命令

```bash
uv run xmir-patcher                                # 交互菜单（等价 run.bat）
uv run xmir-patcher install_fw [参数]               # 单脚本：裸名自动解析进子包（等价 run.bat install_fw）
uv run python -m xmir_patcher.install.install_fw   # 完整点分名亦可
uv run python -m unittest discover -s tests -t .    # 测试（纯 stdlib）
```

- 解释器钉死 **3.13**（`.python-version`/`uv.lock`）：ssh2-python 目前仅发布到
  cp313 的 Windows wheel，3.14+ 需外部预编译 libssh2/OpenSSL，源码构建实测失败，勿轻易升。
- 必须从仓库根运行：`config.txt`、`tmp/`、`outdir/`、`backups/`、`data/`、`firmware/`
  全部是 cwd 相对路径。

## 架构要点

### gateway.py —— 核心
`Gateway` 是单设备会话对象，覆盖两个阶段：
- **WEB API（root 前）**：`detect_device()` 抓取页面得硬件名/ROM/MAC/nonce；
  `web_login()` 以 sha1/sha256 哈希换 `stok`；`api_request()` 走
  `/cgi-bin/luci/;stok=...`；`detect_hackCheck()` 探测固件输入过滤强度（1–3 级），
  决定哪些 exploit 可行。telnet 回退密码 = `get_xqpassword()`：md5(序列号+反序 GUID salt) 前 8 位。
- **Shell（root 后）**：SSH（ssh2-python）/telnet/FTP 三通道由 `use_ssh`/`use_ftp`
  选择，上层只走 `run_cmd/upload/download/ping`（telnet 上传 = gzip+base64 按 400 字节
  echo 分块；下载 = dd|base64 分块；上传一律 MD5 校验）。
- `create_gateway()/post_connect()`：exploit 后的 SSH/telnet 拉起与 dropbear 安装。
- **配置两层**：持久层 `config.txt`（IP 等）+ 会话层 `multiprocessing.shared_memory`
  （`XMiR_<pid>`，经 `XMiR_cfg` 环境变量跨子进程传密码/webpassword/ssh_port）。
  菜单把每个脚本作为子进程跑（`-m xmir_patcher.<name>`），shm 是整条链保持同一登录
  会话的唯一机制——不要用 argv/磁盘文件替换，除非重做了子进程链交接。

### exploit 链 —— connect*.py
`connect.py` 按 `['exploits.connect6','exploits.connect5','exploits.connect7']`
顺序经 `import_module(name, gw)` 加载（旧机型走 `connect1`），模块不可用时抛 `ExploitNotWorked` 自动落到下一个；模块
开头固定以 `inited_gw` 取注入的会话对象。每个模块三步走：定义注入函数（官方接口如
arn_switch/start_binding/smartcontroller CVE-2023-26319/get_icon/datacenter7）→
**用可观测标记验证生效**（connect6：写读 uci `iperf_test_thr` 数字；connect5：把系统
时间改成 2033-01-02 03:04 再读回；connect7：本地 HTTPS 服务器 + `name=/../..` 路径
穿越写出 payload.sh，按数值分发命令、同样经 uci 读回）→ 开 SSH 后 `gw.post_connect()`。
新增 exploit：写 `exploits/connectN.py` 并把 `exploits.connectN` 登记进
`connect.py` 的 `exp_modules`。
`connect2/3/4` 是被注释停用的历史模块。

### 其他关键点
- `read_info.DevInfo`：经 shell 采集分区表/nvram/bdata/内核版本/bootloader 类型，
  安装类脚本都依赖它。
- `xqmodel.py`：机型注册表（`mi(id, 名称, similar, altname)`），**加新机型在此**；
  `model_id` 数字序被代码直接用于新旧机型分支。
- `xmir_base/`（包内）：vendored `telnetlib`（3.13 起 stdlib 已删）/`fdt`/`ubireader`。
  `from xmir_patcher import xmir_base` 的唯一作用是把该目录挂到 sys.path 最前，
  vendored 代码保持零修改；此引导 import 必须位于任何 vendored 模块使用之前。
- 安装类脚本（`install_ssh`/`install_lang`/`unlock_features`）共用同一持久化机制：
  补丁脚本存 `/etc/crontabs/patches/` 并同时挂 crontab + firewall include，固件升级后
  自动重施；`install_ssh` 还需按 `{kver}-{arch}{preempt}` 模板选 `kmod/` 内核模块，
  借 `/sys/module/xmir_patcher/parameters/cmd`（`set_mtd_rw|bdata`）解除 bdata 写保护。
- `install_fw.py`：解析官方 uImage/FIT/FDT/UBI，可重打包为 OpenWrt/Padavan/官方格式刷写；
  `create_backup.py` 全片转储；`install_bl.py`（breed 仅 R3G/R3P/RM2100）；
  `activate_boot.py` 切换启动分区。

## 雷区（勿"顺手修复"）

- `shexec.py`：`SHEXECINFO` 字段改名与函数名运行时拼出是**刻意混淆**，用于规避
  Windows Defender 启发式检测，勿还原成规范拼写。
- 许可证边界：仓库顶层为 MIT，但 `xmir_base/ubireader` 是 **GPL-3.0+**（且被
  install_fw 运行时 import）——勿把它的代码移入 MIT 模块或改写其许可头；fdt 为
  Apache-2.0、telnetlib 回移为 PSF，同样保留原头。
- `data/` 被 `.gitignore` 忽略但其内文件均已被跟踪：往这里加新文件需 `git add -f`。
- 远程命令一律走 `gw.run_cmd()`，不要直接用裸 socket，否则 telnet 回退链失效。

## 约定

- 提交信息风格：`subsystem: 简短中文描述`（subsystem = 主要改动文件/模块，如
  `connect6: 新增 "xxx" exploit (for RP04)`、`gateway: 修复 xxx`）。
- 入口脚本头部：shebang + coding 声明 + `xmir_patcher.*` 绝对导入；须可
  `python -m xmir_patcher.<name>` 独立运行。致命错误统一走 gateway 的 `die()`。
- 改依赖或 Python 版本：`pyproject.toml` + `.python-version` 同改，然后
  `uv lock && uv sync` 并跑测试确认 wheel 可用。
