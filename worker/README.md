# IPQuality Counter Worker (`hits.aa.jp.eu.org`)

极简、无 IP 存储的 Cloudflare Worker + D1 原子运行计数器，仅暴露一个接口：

- `POST https://hits.aa.jp.eu.org/hit`（需带请求头 `X-IPQuality: 1`）
- 返回紧凑 JSON 数组 `[daily,total]`（每日按北京时间 UTC+8 零点重置），免费版每日支持约 10 万次写入。

## 部署步骤（`cf` CLI，需 Node.js >= 22.18）

```powershell
# 1. 安装并登录 Cloudflare CLI
npm install --global cf@latest
cf auth login
cf auth whoami

# 2. 在本目录初始化最小工程依赖并创建 D1 数据库
cd worker
cf d1 create --name ipquality-counter
```

将上一步返回的 `uuid` 填入 `cloudflare.config.ts` 中的 `<D1_DATABASE_UUID>`，然后初始化表结构并部署：

```powershell
# 3. 建表（仅需执行一次）
$db = "<D1_DATABASE_UUID>"
$sql = Get-Content -LiteralPath .\schema.sql -Raw
cf d1 query $db --sql "$sql"

# 4. 生成绑定类型、预检并部署（自动绑定 hits.aa.jp.eu.org 自定义域名与 SSL）
cf workers types
cf deploy --dry-run
cf deploy
```

## 验证

```powershell
# 预期返回 405 Method Not Allowed
curl.exe -i https://hits.aa.jp.eu.org/hit

# 预期返回 200 及 [daily,total]（会真实 +1）
curl.exe -i -X POST -H "X-IPQuality: 1" https://hits.aa.jp.eu.org/hit
```
