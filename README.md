# IPQuality

基于 [xykt/IPQuality](https://github.com/xykt/IPQuality) 修改的去广告优化版 IP 质量检测脚本，通过 GitHub Actions 每 6 小时自动同步上游更新。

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
| `-j` | 输出 JSON 格式 |

## 主要改动

- 移除所有赞助广告及相关请求
- 第五板块新增 `IGAudio`、`Meta`、`Spotify` 三项检测，调整为 5×2 双栏布局，适配终端与截图宽度
- 修复多项流媒体与社交平台的检测逻辑：
  - Reddit 采用 TLS 1.3 两档判定（`解锁` / `屏蔽`），避免正常 IP 因默认握手被误判，并修复 IPv6 探测与拦截页识别
  - TikTok 修正地区代码提取，避免误识别机房标识，并补充香港地区屏蔽识别
  - ChatGPT 修复香港与大陆地区误报 `仅APP` 及双栈请求协议混用问题
  - 修复 Disney+、YouTube、Netflix、AmazonPV 的部分 403、空值与送中误判；TikTok 与 AmazonPV 在无 AAAA 记录的 IPv6 环境下标记为 `仅IPv4`
  - 被屏蔽或识别为 `CN` 的地区统一标红显示，同时确保 JSON 输出无 ANSI 转义残留

配套去广告版 NQ：[mihomoQ/NodeQuality](https://github.com/mihomoQ/NodeQuality)

## 致谢

感谢上游项目 [xykt/IPQuality](https://github.com/xykt/IPQuality)。
