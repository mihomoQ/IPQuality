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
| **一、基础信息** | MaxMind 地理/ASN、5 大 RIR RDAP 网段归属与租赁标识（IPXO 等）、SWIP 差异高亮、Google Maps 坐标 |
| **二、IP 类型属性** | `IPinfo`、`ipregistry`、`ipapi`、`IP2Location`、`AbuseIPDB`（使用类型 / 公司类型） |
| **三、风险评分** | `IP2Location`、`Scamalytics`、`ipapi`、`AbuseIPDB`、`ProxyCheck`（0–100 风险分） |
| **四、风险因子** | 7 家权威库交叉核验地区漂移、代理、Tor、VPN、机房、滥用与机器人 |
| **五、流媒体 / 社交 / AI** | 7×2 宽表：`TikTok`、`Disney+`、`Netflix`、`YouTube`、`AmazonPV`、`Spotify`、`IGAudio`、`ChatGPT`、`Claude`、`Gemini`、`MetaAI`、`Grok`、`Reddit`、`Wikipedia` |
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
| `-p` | 隐私模式，禁止上传报告及请求运行计数接口 |
| `-S` | 跳过邮局连通性与 DNSBL 检测 |
| `-j` | 仅输出 JSON，不上传报告，不请求运行计数接口 |
| `-o <file>` | 额外导出报告至文件（`.ansi` / `.json` / 纯文本） |
| `PROXYCHECK_API_KEY` | 可选环境变量，使用个人 ProxyCheck Key 提升日查询额度 |

## 隐私与运行统计

- 普通模式下，脚本每次运行会向自建计数接口 `https://hits.aa.jp.eu.org/hit`（源码见 [worker/](worker/)）发送一次空 `POST` 请求，用于统计今日（北京时间零点日切）与累计运行次数；IPv4 / IPv6 双栈运行合计只计数一次。
- 计数请求不附带被检测 IP、检测报告或设备标识；D1 数据库仅存日期与汇总数字，应用日志关闭自动调用日志且不记录访客 IP（服务托管于 Cloudflare，网络连接由其基础设施处理）。
- 使用 `-p` 或 `-j` 参数可完全跳过计数请求；若计数服务不可达或超时（3 秒上限），脚本会自动隐藏统计行，不影响检测与结果导出。
- 提示：普通模式下完整报告仍可能上传至 Check.Place 生成报告链接，如需禁止报告上传请加 `-p`。

## 致谢与协议

- 本项目基于 [xykt/IPQuality](https://github.com/xykt/IPQuality) 的 **AGPLv3** 版本（`7eb9bd0`，2026-12-09）独立维护，继续遵循 [GNU AGPLv3](LICENSE) 开源。
- 感谢 [Stance-git/ip-quality](https://github.com/Stance-git/ip-quality) 在网段归属与租赁段识别、ESMTP 三态拒收、DNSBL 命中列表及 AmazonPV / MetaAI 响应分类思路上的启发（相关模块均为基于公开标准的独立实现）。
- 配套去广告版 NQ：[mihomoQ/NodeQuality](https://github.com/mihomoQ/NodeQuality)。
