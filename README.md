# IPQuality

基于 [xykt/IPQuality](https://github.com/xykt/IPQuality) 的 **AGPLv3** 历史版本（commit `7eb9bd0`，2026-12-09）独立维护的去广告优化版 IP 质量检测脚本，继续遵循原 **GNU AGPLv3** 协议开源（已停止同步上游后续更改协议的版本）。

## 使用方法

```bash
bash <(curl -sL https://ba.sh/IPQuality)
```

备用地址（GitHub Raw）：

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh)
```

### 常用参数

参数直接附加在命令后即可，例如 `bash <(curl -sL https://ba.sh/IPQuality) -4 -E`：

| 参数 | 说明 |
| :--- | :--- |
| `-4` / `-6` | 仅检测 IPv4 / IPv6 |
| `-E` | 输出英文报告 |
| `-i eth0` | 指定出口网卡 |
| `-x <proxy>` | 指定 HTTP / SOCKS5 代理 |
| `-f` | 显示完整 IP 地址 |
| `-p` | 隐私模式（不上传报告） |
| `-S` | 跳过邮局连通性与黑名单检测 |
| `-j` | 输出 JSON 格式 |

## 主要改动

- 移除所有赞助广告及相关请求，调整启动顺序（`-h` 秒出、按需探测协议族、支持 `-S` 跳过邮局与黑名单）并引入阶段并发加速
- 第一板块新增 `网段归属` 溯源（5 大 RIR RDAP 网段归属、租赁段标识与 SWIP 差异高亮；不输出 PTR 主机名，避免截图泄露 IP）
- 第三、四板块将长期全局限流的 `DB-IP` 与依赖演示页抓取的 `IPWHOIS` 替换为老牌商业反代理库 `ProxyCheck`（免 Key 双栈直连，提供 0–100 风险分与代理/Tor/VPN/机房因子，亦支持可选 `PROXYCHECK_API_KEY`）
- 第五板块新增 `IGAudio`、`Meta`、`Spotify` 三项检测，调整为 5×2 双栏布局，适配终端与截图宽度（`Meta` 采用 `meta.com/legal/` 重定向与 `facebook.com/business/` / `whatsapp.com/` 双重交叉检测，任意一方识别为 `CN` 即判定送中）
- 重构第六板块：并发 ESMTP 25 端口握手（去重并更新为 11 家现代独立邮局：`Gmail` / `Outlook` / `Yahoo` / `Apple` / `QQ` / `GMX` / `163` / `Proton` / `Fastmail` / `Zoho` / `Yandex`，保持单行 71/72 列三态胶囊排版）与 40 个精选活跃 IPv4 DNSBL（含 Spamhaus 权威 NS 直查、失败关闭与命中名单展示）
- 修复多项流媒体、社交与基础检测逻辑：
  - Reddit 采用 TLS 1.3 两档判定（`解锁` / `屏蔽`），避免正常 IP 因默认握手被误判，并修复 IPv6 探测与拦截页识别
  - TikTok 修正地区代码提取，避免误识别机房标识，并补充香港地区屏蔽识别
  - ChatGPT 切换至 `chatgpt.com` 追踪接口，修复香港与大陆误报 `仅APP` 及超时误判
  - 修复 Disney+（内联请求体，去除外部依赖）、YouTube、Netflix、AmazonPV 及 `Check_DNS` 的多处误判；TikTok、Disney+ 与 AmazonPV 在无 AAAA 记录的 IPv6 环境下标记为 `仅IPv4`
  - 修复 JSON 转义与双栈合并数组输出、被屏蔽或识别为 `CN` 的地区标红，以及无 ANSI 转义残留

配套去广告版 NQ：[mihomoQ/NodeQuality](https://github.com/mihomoQ/NodeQuality)

## 致谢

- 感谢上游项目 [xykt/IPQuality](https://github.com/xykt/IPQuality)。
- 感谢 [Stance-git/ip-quality](https://github.com/Stance-git/ip-quality) 在网段归属与租赁段识别、ESMTP 拒收三态展示及 DNSBL 命中列表等功能思路上提供的启发（本仓库相关模块均为基于公开标准的独立实现）。
