# IPQuality

基于 [xykt/IPQuality](https://github.com/xykt/IPQuality) 自用修改的去广告优化版 IP 质量检测脚本，通过 GitHub Actions 每 6 小时自动同步上游更新。

## 使用方法

```bash
bash <(curl -sL https://ba.sh/ipquality)
```

备用地址（GitHub Raw）：

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ip.sh)
```

### 常用参数

直接跟在命令后面即可，例如 `bash <(curl -sL https://ba.sh/ipquality) -4 -E`：

| 参数 | 说明 |
| :--- | :--- |
| `-4` / `-6` | 仅检测 IPv4 / IPv6 |
| `-E` | 输出英文报告 |
| `-i eth0` | 指定出口网卡 |
| `-x <proxy>` | 指定 HTTP / SOCKS5 代理 |
| `-f` | 显示完整 IP 地址 |
| `-p` | 隐私模式（不上传报告） |
| `-j` | 输出 JSON 格式 |

## 和原版的区别

- 去掉了所有赞助广告和广告位请求
- 第五板块新增 `IGAudio`、`Meta`、`Spotify` 三项检测，改为 5×2 双栏排版，终端和截图更紧凑
- 修复了一批流媒体与社交平台的检测问题：
  - Reddit 保留三档判定（`解锁` / `受约束` / `屏蔽`），修复 IPv6 探测与拦截页误判
  - TikTok 修正地区提取，不再误抓机房标识，补充香港屏蔽识别
  - ChatGPT 修复香港/大陆误报 `仅APP` 及双栈环境串台
  - 修复 Disney+、YouTube、Netflix、AmazonPV 的部分 403、空值与送中误报；TikTok 和 AmazonPV 在无 AAAA 的纯 IPv6 下标记为 `仅IPv4`
  - 被屏蔽或送中（`CN`）的地区统一标红，同时保证 JSON 输出干净无转义残留

配套的去广告版 NQ：[mihomoQ/NodeQuality](https://github.com/mihomoQ/NodeQuality)

## 致谢

感谢原项目 [xykt/IPQuality](https://github.com/xykt/IPQuality)。
