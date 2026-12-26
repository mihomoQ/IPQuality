# IPQuality

无广告、阶段并发加速的 IP 质量与流媒体解锁体检脚本，支持 IPv4 / IPv6 双栈、中英双语、72 列紧凑排版与 JSON 输出。

## 快速开始

```bash
bash <(curl -sL https://ba.sh/IPQuality)
```

备用地址（GitHub Raw）：

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh)
```

## 检测项

| 板块 | 内容 |
| :--- | :--- |
| **一、基础信息** | 全直连地理/ASN（`ip-api` / `IP2Location` / `IPQuery`）、5 大 RIR RDAP + RIPEstat 注册地与租赁标识（IPXO 等）、SWIP 差异高亮、Google Maps 坐标 |
| **二、IP 类型属性** | `IPinfo`、`ipregistry`、`ProxyCheck`、`IPPure`、`IPQuery` 全直连交叉判断 |
| **三、风险评分** | `Scamalytics`、`ProxyCheck`、`IPQuery`、`IPPure` 全直连 0–100 风险分 |
| **四、风险因子** | 7 家免中转直连库（`IP2Location`、`ip-api`、`ipregistry`、`IPQuery`、`Scamalytics`、`IPinfo`、`ProxyCheck`）交叉核验地区漂移、代理、Tor、VPN、机房、滥用与机器人 |
| **五、流媒体 / 社交 / AI** | 7×2 双栏：`TikTok`、`Disney+`、`Netflix`、`YouTube`、`AmazonPV`、`Spotify`、`Wiki`、`ChatGPT`、`Claude`、`Gemini`、`Grok`、`Meta`、`IGAudio`、`Reddit` |
| **六、邮局与黑名单** | 11 家主流邮局并发 25 端口 ESMTP 三态检测（`+` 可用 / `!` 拒收 / `-` 不可达），支持 **51 个活跃 IPv4** 与 **7 个原生 IPv6** DNSBL（含 Spamhaus 权威直查与命中列表） |

## 常用参数

参数直接追加在命令后，例如 `bash <(curl -sL https://ba.sh/IPQuality) -4 -E`：

| 参数 / 变量 | 说明 |
| :--- | :--- |
| `-4` / `-6` | 仅检测 IPv4 / IPv6 |
| `-E` / `-l <lang>` | 输出英文或其他语言（`cn\|en\|jp\|es\|de\|fr\|ru\|pt`） |
| `-i <iface\|ip>` | 指定出口网卡或出口 IP |
| `-x <proxy>` | 指定 HTTP / SOCKS5 代理 |
| `-f` | 显示完整 IP（默认脱敏） |
| `-p` | 隐私模式，不上传报告链接 |
| `-S` | 跳过邮局连通性与 DNSBL 检测 |
| `-j` / `-o <file>` | 输出 JSON 或导出结果到文件（`.ansi` / `.json` / 纯文本） |
| `PROXYCHECK_API_KEY` | 可选环境变量，使用个人 ProxyCheck Key 提升日查询额度 |
| `IP2LOCATION_API_KEY` | 可选环境变量，使用个人 IP2Location.io Key 解锁更细代理因子 |

## 致谢与协议

- 本项目基于 [xykt/IPQuality](https://github.com/xykt/IPQuality) 的 **AGPLv3** 版本（`7eb9bd0`，2026-12-09）独立维护，继续遵循 [GNU AGPLv3](LICENSE) 开源。
- 感谢 [Stance-git/ip-quality](https://github.com/Stance-git/ip-quality) 在网段归属与租赁段识别、ESMTP 三态拒收及 DNSBL 命中列表等功能思路上的启发（相关模块均为基于公开标准的独立实现）。
- 配套去广告版 NQ：[mihomoQ/NodeQuality](https://github.com/mihomoQ/NodeQuality)。
