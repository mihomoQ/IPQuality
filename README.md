# IPQuality（去广告优化版）

基于 [xykt/IPQuality](https://github.com/xykt/IPQuality) 的**去广告优化版 IP 质量体检脚本**，涵盖基础信息、IP 类型属性、多库风险评分与风险因子、流媒体/AI/社交解锁检测以及邮局连通性与 400+ 黑名单检测。

## 测试命令

```bash
# 默认双栈检测
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh)
```

常用参数：

```bash
# 仅检测 IPv4 / 仅检测 IPv6
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -4
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -6

# 英文报告
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -E

# 指定出口网卡 / 代理服务器
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -i eth0
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -x socks5://user:pass@host:port

# 展示完整 IP / 隐私模式（不上传报告）/ 输出 JSON
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -f
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -p
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh) -j
```

> 配套沙箱综合测试脚本：[mihomoQ/NodeQuality](https://github.com/mihomoQ/NodeQuality)（去广告版 NQ，默认集成此脚本）。

## 相对上游的主要优化

- **移除所有赞助广告**：彻底关闭 `show_ad()`，零广告横幅、零额外广告请求。
- **全面修复上游已知检测 Bug**：
  - **Reddit**：同步上游三档风控分级（`解锁` / `受约束` / `屏蔽`），保留精简浏览器请求头、IPv6 `dig AAAA` 防 CNAME 误取与 `200` 拦截页兜底。
  - **TikTok**：精准提取 `webapp.app-context` 两位国家码（不再误抓 `ALISG` / `sg-tiktok` 机房名），支持香港 `/hk/about` 识别为 `屏蔽 [HK]`，IPv6 无 AAAA 显示暗灰 `仅IPv4`（兼容 DNS64）。
  - **Disney+ / YouTube / Netflix / AmazonPV / ChatGPT**：修复 Disney+ `/devices` 403 误报失败与 `jq` 吐 `null`、YouTube 硬编码老 Cookie、AmazonPV 禁区/送中漏判与 IPv6 `仅IPv4`、ChatGPT 香港/大陆误报 `仅APP` 与 IPv6 `trace` 串台、Netflix `403`/`404` 状态与地区兜底。
- **新增 3 项解锁检测**：
  - **IGAudio**：Instagram 版权音乐解锁检测（免硬编码 Cookie 与旧接口限流）。
  - **Meta**：Facebook / Meta 系识别国家检测（三级官方页面兜底）。
  - **Spotify**：Spotify 地区归属、服务开放与送中检测（采用 `validate=1` 接口，避免旧注册接口 `320` 误报）。
- **状态口径统一与送中标红**：YouTube / Meta / IGAudio / Spotify 识别为 `CN` 导致不可用时统一标为 `中国` + 红色 `[CN]`，同时保证 JSON 导出纯净无 ANSI 残留。
- **5×2 双栏紧凑排版**：第 5 板块重排为 5 行 71/72 列镜像双栏布局，兼顾终端与截图美观。
- **自动同步上游提交**：通过 GitHub Actions 每 6 小时自动同步 `xykt/IPQuality` 新提交，遇冲突时自动无损重打补丁并执行实网验证。

## 致谢

- 上游项目：[xykt/IPQuality](https://github.com/xykt/IPQuality)
