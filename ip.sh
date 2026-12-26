#!/bin/bash
# ==============================================================================
# Project:   IPQuality (https://github.com/mihomoQ/IPQuality)
# Upstream:  https://github.com/xykt/IPQuality (AGPL-3.0 commit 7eb9bd0, 2026-12-09)
# Copyright: (C) 2023-2026 xykt (https://github.com/xykt)
# Modified:  2026-12-26 by mihomoQ (ad-free, zero-check.place direct DBs, RDAP, AI/Wiki/media/mail/DNSBL)
# License:   GNU Affero General Public License v3.0 (AGPL-3.0) - see LICENSE
# ==============================================================================
script_version="v2026-12-26"
check_bash(){
if ((BASH_VERSINFO[0]<4));then
echo "ERROR: Bash version is lower than 4.0!"
echo "Tips: Run the following script to automatically upgrade Bash."
echo "bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ref/upgrade_bash.sh)"
exit 1
fi
}
check_bash
Font_B="\033[1m"
Font_D="\033[2m"
Font_I="\033[3m"
Font_U="\033[4m"
Font_Black="\033[30m"
Font_Red="\033[31m"
Font_Green="\033[32m"
Font_Yellow="\033[33m"
Font_Blue="\033[34m"
Font_Purple="\033[35m"
Font_Cyan="\033[36m"
Font_White="\033[37m"
Back_Black="\033[40m"
Back_Red="\033[41m"
Back_Green="\033[42m"
Back_Yellow="\033[43m"
Back_Blue="\033[44m"
Back_Purple="\033[45m"
Back_Cyan="\033[46m"
Back_White="\033[47m"
Font_Gray="\033[90m"
Back_Gray="\033[100m"
Font_Suffix="\033[0m"
Font_LineClear="\033[2K"
Font_LineUp="\033[1A"
declare IP=""
declare IPhide
declare fullIP=0
declare YY="cn"
declare -A maxmind
declare -A ipinfo
declare -A scamalytics
declare -A ipregistry
declare -A ipapi
declare -A ip2location
declare -A ipquery
declare -A ippure
declare -A tiktok
declare -A disney
declare -A netflix
declare -A youtube
declare -A amazon
declare -A reddit
declare -A chatgpt
declare -A claude
declare -A gemini
declare -A grok
declare -A wikipedia
declare _WORK_ROOT=""
declare ISO3166_Data=""
declare -a JSON_RESULTS=()
declare mode_skip_mail=0
declare CONCURRENT_STAGE=0
declare iface=""
declare xproxy=""
declare -a services=("Gmail" "Outlook" "Yahoo" "Apple" "QQ" "GMX" "163" "Proton" "Fastmail" "Zoho" "Yandex")
declare -A smaildetail
declare -A prov
declare -A proxycheck
declare -A instagram_audio
declare -A meta
declare -A spotify
declare IPV4
declare IPV6
declare IPV4check=1
declare IPV6check=1
declare IPV4work=0
declare IPV6work=0
declare ERRORcode=0
declare shelp
declare -A swarn
declare -A sinfo
declare -A shead
declare -A sbasic
declare -A stype
declare -A sscore
declare -A sfactor
declare -A smedia
declare -A smail
declare -A smailstatus
declare -A stail
declare mode_no=0
declare mode_yes=0
declare mode_lite=0
declare mode_json=0
declare mode_menu=0
declare mode_output=0
declare mode_privacy=0
declare ipjson
declare ibar=0
declare bar_pid
declare ibar_step=0
declare main_pid=$$
declare PADDING=""
declare useNIC=""
declare usePROXY=""
declare CurlARG=""
declare UA_Browser
declare rawgithub=""
shelp_lines=(
"IP QUALITY CHECK SCRIPT IP质量体检脚本"
"Parameters 参数运行: bash <(curl -sL https://ba.sh/IPQuality) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-S] [-x proxy] [-y] [-E]"
"            -4                             Test IPv4                                  测试IPv4"
"            -6                             Test IPv6                                  测试IPv6"
"            -f                             Show full IP on reports                    报告展示完整IP地址"
"            -h                             Help information                           帮助信息"
"            -i eth0                        Specify network interface                  指定检测网卡"
"               ipaddress                   Specify outbound IP Address                指定检测出口IP"
"            -j                             JSON output                                JSON输出"
"            -l cn|en|jp|es|de|fr|ru|pt     Specify script language                    指定报告语言"
"            -n                             No OS or dependencies check                跳过系统检测及依赖安装"
"            -o /path/to/file.ansi          Output ANSI report to file                 输出ANSI报告至文件"
"               /path/to/file.json          Output JSON result to file                 输出JSON结果至文件"
"               /path/to/file.anyother      Output plain text report to file           输出纯文本报告至文件"
"            -p                             Privacy mode - no generate report link     隐私模式：不生成报告链接"
"            -S                             Skip email & DNSBL check                   跳过邮局与黑名单检测"
"            -x http://usr:pwd@proxyurl:p   Specify http proxy                         指定http代理"
"               https://usr:pwd@proxyurl:p  Specify https proxy                        指定https代理"
"               socks5://usr:pwd@proxyurl:p Specify socks5 proxy                       指定socks5代理"
"            -y                             Install dependencies without interupt      自动安装依赖"
"            -E                             Specify English Output                     指定英文输出"
"            -M                             Run with Interactive Interface             交互界面方式运行")
shelp=$(printf "%s\n" "${shelp_lines[@]}")
set_language(){
case "$YY" in
"en"|"jp"|"es"|"de"|"fr"|"ru"|"pt")swarn[1]="ERROR: Unsupported parameters!"
swarn[2]="ERROR: IP address format error!"
swarn[3]="ERROR: Dependent programs are missing. Please run as root or install sudo!"
swarn[4]="ERROR: Parameter -4 conflicts with -i or -6!"
swarn[6]="ERROR: Parameter -6 conflicts with -i or -4!"
swarn[7]="ERROR: The specified network interface or outbound IP is invalid or does not exist!"
swarn[8]="ERROR: The specified proxy parameter is invalid or not working!"
swarn[10]="ERROR: Output file already exist!"
swarn[11]="ERROR: Output file is not writable!"
swarn[40]="ERROR: IPv4 is not available!"
swarn[60]="ERROR: IPv6 is not available!"
sinfo[database]="Checking IP database "
sinfo[media]="Checking stream media "
sinfo[ai]="Checking AI provider "
sinfo[social]="Checking social media "
sinfo[stage_db]="Checking IP databases "
sinfo[stage_media]="Checking media, social & AI "
sinfo[stage_mail]="Checking email & DNSBL "
sinfo[mail]="Connecting Email server "
sinfo[dnsbl]="Checking Blacklist database "
sinfo[ldatabase]=21
sinfo[lmedia]=22
sinfo[lai]=21
sinfo[lsocial]=22
sinfo[lstage_db]=22
sinfo[lstage_media]=28
sinfo[lstage_mail]=23
sinfo[lmail]=24
sinfo[ldnsbl]=28
shead[title]="IP QUALITY CHECK REPORT: "
shead[title_lite]="IP QUALITY CHECK REPORT(LITE): "
shead[ver]="Version: $script_version"
shead[bash]="bash <(curl -sL https://ba.sh/IPQuality) -E"
shead[git]="https://github.com/mihomoQ/IPQuality"
shead[time_raw]=$(date -u +"%Y-%m-%d %H:%M:%S UTC")
shead[time]="Report Time: ${shead[time_raw]}"
shead[ltitle]=25
shead[ltitle_lite]=31
shead[ptime]=$(printf '%7s' '')
sbasic[title]="1. Basic Information"
sbasic[title_lite]="1. Basic Information (Lite)"
sbasic[asn]="ASN:                    "
sbasic[noasn]="Not Assigned"
sbasic[org]="Organization:           "
sbasic[netblock]="Netblock:               "
sbasic[lease]="Lease"
sbasic[location]="Location:               "
sbasic[map]="Map:                    "
sbasic[city]="City:                   "
sbasic[country]="Actual Region:          "
sbasic[regcountry]="Registered Region:      "
sbasic[continent]="Continent:              "
sbasic[timezone]="Time Zone:              "
sbasic[type]="IP Type:                "
sbasic[type0]=" Geo-consistent "
sbasic[type1]=" Geo-discrepant "
stype[business]=" $Back_Yellow$Font_White$Font_B Business $Font_Suffix "
stype[isp]="   $Back_Green$Font_White$Font_B ISP $Font_Suffix    "
stype[hosting]=" $Back_Red$Font_White$Font_B Hosting $Font_Suffix  "
stype[education]="$Back_Yellow$Font_White$Font_B Education $Font_Suffix "
stype[government]="$Back_Yellow$Font_White$Font_B Government $Font_Suffix"
stype[banking]=" $Back_Yellow$Font_White$Font_B Banking $Font_Suffix  "
stype[organization]="$Back_Yellow$Font_White${Font_B}Organization$Font_Suffix"
stype[military]=" $Back_Yellow$Font_White$Font_B Military $Font_Suffix "
stype[library]=" $Back_Yellow$Font_White$Font_B Library $Font_Suffix  "
stype[cdn]="   $Back_Red$Font_White$Font_B CDN $Font_Suffix    "
stype[lineisp]=" $Back_Green$Font_White$Font_B Line ISP $Font_Suffix "
stype[mobile]="$Back_Green$Font_White$Font_B Mobile ISP $Font_Suffix"
stype[spider]="$Back_Red$Font_White$Font_B Web Spider $Font_Suffix"
stype[reserved]=" $Back_Yellow$Font_White$Font_B Reserved $Font_Suffix "
stype[other]="  $Back_Yellow$Font_White$Font_B Other $Font_Suffix   "
stype[title]="2. IP Type"
stype[db]="Database:  "
stype[usetype]="Usage:     "
stype[comtype]="Company:   "
sscore[verylow]="$Font_Green${Font_B}VeryLow$Font_Suffix"
sscore[low]="$Font_Green${Font_B}Low$Font_Suffix"
sscore[medium]="$Font_Yellow${Font_B}Medium$Font_Suffix"
sscore[high]="$Font_Red${Font_B}High$Font_Suffix"
sscore[veryhigh]="$Font_Red${Font_B}VeryHigh$Font_Suffix"
sscore[elevated]="$Font_Yellow${Font_B}Elevated$Font_Suffix"
sscore[suspicious]="$Font_Yellow${Font_B}Suspicious$Font_Suffix"
sscore[risky]="$Font_Red${Font_B}Risky$Font_Suffix"
sscore[highrisk]="$Font_Red${Font_B}HighRisk$Font_Suffix"
sscore[dos]="$Font_Red${Font_B}DoS$Font_Suffix"
sscore[colon]=": "
sscore[title]="3. Risk Score"
sscore[range]="${Font_Cyan}Levels:         $Font_I$Font_White${Back_Green}VeryLow     Low $Back_Yellow     Medium     $Back_Red High   VeryHigh$Font_Suffix"
sfactor[title]="4. Risk Factors"
sfactor[factor]="DB:  "
sfactor[countrycode]="Region: "
sfactor[proxy]="Proxy:  "
sfactor[tor]="Tor:    "
sfactor[vpn]="VPN:    "
sfactor[server]="Server: "
sfactor[abuser]="Abuser: "
sfactor[robot]="Robot:  "
sfactor[yes]="$Font_Red$Font_B Yes$Font_Suffix"
sfactor[no]="$Font_Green$Font_B No $Font_Suffix"
sfactor[na]="$Font_Gray$Font_B N/A$Font_Suffix"
smedia[yes]="  $Back_Green$Font_White Yes $Font_Suffix  "
smedia[no]=" $Back_Red$Font_White Block $Font_Suffix "
smedia[bad]="$Back_Red$Font_White Failed $Font_Suffix "
smedia[pending]="$Back_Yellow$Font_White Pending $Font_Suffix"
smedia[cn]=" $Back_Red$Font_White China $Font_Suffix "
smedia[noprem]="$Back_Red$Font_White NoPrem. $Font_Suffix"
smedia[org]="$Back_Yellow$Font_White NF.Only $Font_Suffix"
smedia[web]="$Back_Yellow$Font_White WebOnly $Font_Suffix"
smedia[app]="$Back_Yellow$Font_White APPOnly $Font_Suffix"
smedia[idc]="  $Back_Yellow$Font_White IDC $Font_Suffix  "
smedia[v4only]=" $Back_Gray$Font_White v4Only $Font_Suffix"
smedia[limited]="$Back_Yellow$Font_White Limited $Font_Suffix"
smedia[captcha]="$Back_Yellow$Font_White CAPTCHA $Font_Suffix"
smedia[readonly]=" $Back_Yellow$Font_White RdOnly $Font_Suffix"
smedia[native]="$Back_Green$Font_White Native $Font_Suffix "
smedia[dns]="$Back_Yellow$Font_White ViaDNS $Font_Suffix "
smedia[nodata]="         "
smedia[title]="5. Accessibility check for media, social and AI services"
smedia[meida]="Service: "
smedia[status]="Status:  "
smedia[region]="Region:  "
smedia[type]="Type:    "
smail[title]="6. Email service availability and blacklist detection"
smail[port]="Local Port 25 Outbound: "
smail[yes]="${Font_Green}Available$Font_Suffix"
smail[no]="${Font_Red}Blocked$Font_Suffix"
smail[occupied]="${Font_Yellow}Occupied$Font_Suffix"
smail[blocked]="${Font_Red}Remote Port 25 unreachable$Font_Suffix"
smail[provider]="Conn: "
smail[dnsbl]="DNSBL database: "
smail[available]="$Font_Suffix${Font_Cyan}Active $Font_B"
smail[clean]="$Font_Suffix${Font_Green}Clean $Font_B"
smail[marked]="$Font_Suffix${Font_Yellow}Marked $Font_B"
smail[blacklisted]="$Font_Suffix${Font_Red}Blacklisted $Font_B"
smail[skipped]="${Font_Gray}Skipped (-S)$Font_Suffix"
smail[proxy_skip]="${Font_Gray}Skipped (HTTP proxy)$Font_Suffix"
smail[hits]="Listed: "
stail[stoday]="IP Checks Today: "
stail[stotal]="; Total: "
stail[thanks]=". Thanks for running xy scripts!"
stail[link]="${Font_I}Report Link: $Font_U"
;;
"cn")swarn[1]="错误：不支持的参数！"
swarn[2]="错误：IP地址格式错误！"
swarn[3]="错误：未安装依赖程序，请以root执行此脚本，或者安装sudo命令！"
swarn[4]="错误：参数-4与-i/-6冲突！"
swarn[6]="错误：参数-6与-i/-4冲突！"
swarn[7]="错误：指定的网卡或出口IP不存在！"
swarn[8]="错误：指定的代理服务器不可用！"
swarn[10]="错误：输出文件已存在！"
swarn[11]="错误：输出文件不可写！"
swarn[40]="错误：IPV4不可用！"
swarn[60]="错误：IPV6不可用！"
sinfo[database]="正在检测IP数据库 "
sinfo[media]="正在检测流媒体服务商 "
sinfo[ai]="正在检测AI服务商 "
sinfo[social]="正在检测社交平台 "
sinfo[stage_db]="正在并发检测IP数据库 "
sinfo[stage_media]="正在并发检测解锁服务 "
sinfo[stage_mail]="正在并发检测邮局与黑名单 "
sinfo[mail]="正在连接邮件服务商 "
sinfo[dnsbl]="正在检测黑名单数据库 "
sinfo[ldatabase]=17
sinfo[lmedia]=21
sinfo[lai]=17
sinfo[lsocial]=17
sinfo[lstage_db]=21
sinfo[lstage_media]=21
sinfo[lstage_mail]=25
sinfo[lmail]=19
sinfo[ldnsbl]=21
shead[title]="IP质量体检报告："
shead[title_lite]="IP质量体检报告(Lite)："
shead[ver]="脚本版本：$script_version"
shead[bash]="bash <(curl -sL https://ba.sh/IPQuality)"
shead[git]="https://github.com/mihomoQ/IPQuality"
shead[time_raw]=$(TZ="Asia/Shanghai" date +"%Y-%m-%d %H:%M:%S CST")
shead[time]="报告时间：${shead[time_raw]}"
shead[ltitle]=16
shead[ltitle_lite]=22
shead[ptime]=$(printf '%8s' '')
sbasic[title]="一、基础信息"
sbasic[title_lite]="一、基础信息 (Lite)"
sbasic[asn]="自治系统号：            "
sbasic[noasn]="未分配"
sbasic[org]="组织：                  "
sbasic[netblock]="网段归属：              "
sbasic[lease]="租赁"
sbasic[location]="坐标：                  "
sbasic[map]="地图：                  "
sbasic[city]="城市：                  "
sbasic[country]="使用地：                "
sbasic[regcountry]="注册地：                "
sbasic[continent]="洲际：                  "
sbasic[timezone]="时区：                  "
sbasic[type]="IP类型：                "
sbasic[type0]=" 原生IP "
sbasic[type1]=" 广播IP "
stype[business]="   $Back_Yellow$Font_White$Font_B 商业 $Font_Suffix   "
stype[isp]="   $Back_Green$Font_White$Font_B 家宽 $Font_Suffix   "
stype[hosting]="   $Back_Red$Font_White$Font_B 机房 $Font_Suffix   "
stype[education]="   $Back_Yellow$Font_White$Font_B 教育 $Font_Suffix   "
stype[government]="   $Back_Yellow$Font_White$Font_B 政府 $Font_Suffix   "
stype[banking]="   $Back_Yellow$Font_White$Font_B 银行 $Font_Suffix   "
stype[organization]="   $Back_Yellow$Font_White$Font_B 组织 $Font_Suffix   "
stype[military]="   $Back_Yellow$Font_White$Font_B 军队 $Font_Suffix   "
stype[library]="  $Back_Yellow$Font_White$Font_B 图书馆 $Font_Suffix  "
stype[cdn]="   $Back_Red$Font_White$Font_B CDN $Font_Suffix    "
stype[lineisp]="   $Back_Green$Font_White$Font_B 家宽 $Font_Suffix   "
stype[mobile]="   $Back_Green$Font_White$Font_B 手机 $Font_Suffix   "
stype[spider]="   $Back_Red$Font_White$Font_B 蜘蛛 $Font_Suffix   "
stype[reserved]="   $Back_Yellow$Font_White$Font_B 保留 $Font_Suffix   "
stype[other]="   $Back_Yellow$Font_White$Font_B 其他 $Font_Suffix   "
stype[title]="二、IP类型属性"
stype[db]="数据库：   "
stype[usetype]="使用类型： "
stype[comtype]="公司类型： "
sscore[verylow]="$Font_Green$Font_B极低风险$Font_Suffix"
sscore[low]="$Font_Green$Font_B低风险$Font_Suffix"
sscore[medium]="$Font_Yellow$Font_B中风险$Font_Suffix"
sscore[high]="$Font_Red$Font_B高风险$Font_Suffix"
sscore[veryhigh]="$Font_Red$Font_B极高风险$Font_Suffix"
sscore[elevated]="$Font_Yellow$Font_B较高风险$Font_Suffix"
sscore[suspicious]="$Font_Yellow$Font_B可疑IP$Font_Suffix"
sscore[risky]="$Font_Red$Font_B存在风险$Font_Suffix"
sscore[highrisk]="$Font_Red$Font_B高风险$Font_Suffix"
sscore[dos]="$Font_Red$Font_B建议封禁$Font_Suffix"
sscore[colon]="："
sscore[title]="三、风险评分"
sscore[range]="$Font_Cyan风险等级：      $Font_I$Font_White$Back_Green极低         低 $Back_Yellow      中等      $Back_Red 高         极高$Font_Suffix"
sfactor[title]="四、风险因子"
sfactor[factor]="库： "
sfactor[countrycode]="地区：  "
sfactor[proxy]="代理：  "
sfactor[tor]="Tor：   "
sfactor[vpn]="VPN：   "
sfactor[server]="服务器："
sfactor[abuser]="滥用：  "
sfactor[robot]="机器人："
sfactor[yes]="$Font_Red$Font_B 是 $Font_Suffix"
sfactor[no]="$Font_Green$Font_B 否 $Font_Suffix"
sfactor[na]="$Font_Gray$Font_B 无 $Font_Suffix"
smedia[yes]=" $Back_Green$Font_White 解锁 $Font_Suffix  "
smedia[no]=" $Back_Red$Font_White 屏蔽 $Font_Suffix  "
smedia[bad]=" $Back_Red$Font_White 失败 $Font_Suffix  "
smedia[pending]="$Back_Yellow$Font_White 待支持 $Font_Suffix "
smedia[cn]=" $Back_Red$Font_White 中国 $Font_Suffix  "
smedia[noprem]="$Back_Red$Font_White 禁会员 $Font_Suffix "
smedia[org]="$Back_Yellow$Font_White 仅自制 $Font_Suffix "
smedia[web]="$Back_Yellow$Font_White 仅网页 $Font_Suffix "
smedia[app]=" $Back_Yellow$Font_White 仅APP $Font_Suffix "
smedia[idc]=" $Back_Yellow$Font_White 机房 $Font_Suffix  "
smedia[v4only]="$Back_Gray$Font_White 仅IPv4 $Font_Suffix"
smedia[limited]="$Back_Yellow$Font_White 受约束 $Font_Suffix "
smedia[captcha]="$Back_Yellow$Font_White 需验证 $Font_Suffix "
smedia[readonly]=" $Back_Yellow$Font_White 只读 $Font_Suffix  "
smedia[native]=" $Back_Green$Font_White 原生 $Font_Suffix  "
smedia[dns]="  $Back_Yellow$Font_White DNS $Font_Suffix  "
smedia[nodata]="         "
smedia[title]="五、流媒体、社交及AI服务解锁检测"
smedia[meida]="服务商： "
smedia[status]="状态：   "
smedia[region]="地区：   "
smedia[type]="方式：   "
smail[title]="六、邮局连通性及黑名单检测"
smail[port]="本地25端口出站："
smail[yes]="$Font_Green可用$Font_Suffix"
smail[no]="$Font_Red阻断$Font_Suffix"
smail[occupied]="$Font_Yellow占用$Font_Suffix"
smail[blocked]="$Font_Red远端25端口不可达$Font_Suffix"
smail[provider]="通信："
smail[dnsbl]="IP地址黑名单数据库："
smail[available]="$Font_Suffix$Font_Cyan有效 $Font_B"
smail[clean]="$Font_Suffix$Font_Green正常 $Font_B"
smail[marked]="$Font_Suffix$Font_Yellow已标记 $Font_B"
smail[blacklisted]="$Font_Suffix$Font_Red黑名单 $Font_B"
smail[skipped]="${Font_Gray}已跳过 (-S)$Font_Suffix"
smail[proxy_skip]="${Font_Gray}代理模式跳过$Font_Suffix"
smail[hits]="命中列表："
stail[stoday]="今日IP检测量："
stail[stotal]="；总检测量："
stail[thanks]="。感谢使用xy系列脚本！"
stail[link]="$Font_I报告链接：$Font_U"
;;
*)echo -ne "ERROR: Language not supported!"
esac
}
countRunTimes(){
local RunTimes=$(curl $CurlARG -s --max-time 10 "https://hits.xykt.de/ip?action=hit" 2>&1)
stail[today]=$(echo "$RunTimes"|jq '.daily')
stail[total]=$(echo "$RunTimes"|jq '.total')
}
show_progress_bar(){
[ "${CONCURRENT_STAGE:-0}" -eq 1 ]&&return 0
[ "${mode_json:-0}" -eq 1 ]&&return 0
[ ! -t 2 ]&&return 0
show_progress_bar_ "$@" 1>&2
}
show_progress_bar_(){
local bar="\u280B\u2819\u2839\u2838\u283C\u2834\u2826\u2827\u2807\u280F"
local n=${#bar}
local disp_ip="$IP"
[ "${fullIP:-0}" -eq 0 ]&&[ -n "${IPhide:-}" ]&&disp_ip="$IPhide"
while sleep 0.1;do
if ! kill -0 $main_pid 2>/dev/null;then
echo -ne ""
exit
fi
echo -ne "\r$Font_Cyan$Font_B[$disp_ip]# $1$Font_Cyan$Font_B$(printf '%*s' "$2" ''|tr ' ' '.') ${bar:ibar++*6%n:6} $(printf '%02d%%' $ibar_step) $Font_Suffix"
done
}
kill_progress_bar(){
[ "${CONCURRENT_STAGE:-0}" -eq 1 ]&&return 0
if [ -n "${bar_pid:-}" ];then
kill "$bar_pid" 2>/dev/null
bar_pid=""
if [ "${mode_json:-0}" -eq 0 ]&&[ -t 2 ];then
echo -ne "\r" 1>&2
fi
fi
}
_start_stage_bar(){
kill_progress_bar
[ "${mode_json:-0}" -eq 1 ]||[ ! -t 2 ]&&return 0
show_progress_bar_ "$1" "$2" 1>&2 &
bar_pid="$!"&&disown "$bar_pid"
}
_save_assoc(){
local out_f="$1" arr_name="$2"
local -a ks=()
eval "ks=(\"\${!${arr_name}[@]}\")"
: >"$out_f"
local k v
for k in "${ks[@]}";do
eval "v=\"\${${arr_name}[\$k]}\""
printf '%s[%q]=%q\n' "$arr_name" "$k" "$v" >>"$out_f"
done
}
_save_assoc_keys(){
local out_f="$1" arr_name="$2"
shift 2
: >"$out_f"
local k v is_set
for k in "$@";do
eval "is_set=\"\${${arr_name}[\$k]+1}\""
if [ -n "$is_set" ];then
eval "v=\"\${${arr_name}[\$k]}\""
printf '%s[%q]=%q\n' "$arr_name" "$k" "$v" >>"$out_f"
fi
done
}
_load_assoc(){
local out_f="$1" arr_name="$2"
[ -s "$out_f" ]||return 0
eval "${arr_name}=()"
source "$out_f"
}
install_dependencies(){
if ! jq --version >/dev/null 2>&1||! curl --version >/dev/null 2>&1||! bc --version >/dev/null 2>&1||! nc -h >/dev/null 2>&1||! dig -v >/dev/null 2>&1;then
echo "Detecting operating system..."
if [ "$(uname)" == "Darwin" ];then
install_packages "brew" "brew install" "no_sudo"
elif [ -f /etc/os-release ];then
. /etc/os-release
if [ $(id -u) -ne 0 ]&&! sudo -v >/dev/null 2>&1;then
ERRORcode=3
return 1
fi
case $ID in
ubuntu|debian|linuxmint)install_packages "apt" "apt-get install -y"
;;
rhel|centos|almalinux|rocky|anolis)if
[ "$(echo $VERSION_ID|cut -d '.' -f1)" -ge 8 ]
then
install_packages "dnf" "dnf install -y"
else
install_packages "yum" "yum install -y"
fi
;;
arch|manjaro)install_packages "pacman" "pacman -S --noconfirm"
;;
alpine)install_packages "apk" "apk add"
;;
fedora)install_packages "dnf" "dnf install -y"
;;
alinux)install_packages "yum" "yum install -y"
;;
suse|opensuse*)install_packages "zypper" "zypper install -y"
;;
void)install_packages "xbps" "xbps-install -Sy"
;;
*)echo "Unsupported distribution: $ID"
exit 1
esac
elif [ -n "$PREFIX" ];then
install_packages "pkg" "pkg install"
else
echo "Cannot detect distribution because /etc/os-release is missing."
exit 1
fi
fi
}
install_packages(){
local package_manager=$1
local install_command=$2
local no_sudo=$3
echo "Using package manager: $package_manager"
echo -e "Lacking necessary dependencies, $Font_I${Font_Cyan}jq curl bc netcat dnsutils iproute$Font_Suffix will be installed using $Font_I$Font_Cyan$package_manager$Font_Suffix."
if [[ $mode_yes -eq 0 ]];then
prompt=$(printf "Continue? (${Font_Green}y$Font_Suffix/${Font_Red}n$Font_Suffix): ")
read -p "$prompt" choice
case "$choice" in
y|Y|yes|Yes|YES)echo "Continue to execute script..."
;;
n|N|no|No|NO)echo "Script exited."
exit 0
;;
*)echo "Invalid input, script exited."
exit 1
esac
else
echo -e "Detected parameter $Font_Green-y$Font_Suffix. Continue installation..."
fi
if [ "$no_sudo" == "no_sudo" ]||[ $(id -u) -eq 0 ];then
local usesudo=""
else
local usesudo="sudo"
fi
case $package_manager in
apt)$usesudo apt update
$usesudo $install_command jq curl bc netcat-openbsd dnsutils iproute2
;;
dnf|yum)$usesudo $install_command epel-release
$usesudo $package_manager makecache
$usesudo $install_command jq curl bc nmap-ncat bind-utils iproute
;;
pacman)$usesudo pacman -Sy
$usesudo $install_command jq curl bc gnu-netcat bind-tools iproute2
;;
apk)$usesudo apk update
$usesudo $install_command jq curl bc netcat-openbsd grep bind-tools iproute2
;;
pkg)$usesudo $package_manager update
$usesudo $package_manager $install_command jq curl bc netcat dnsutils iproute
;;
brew)eval "$(/opt/homebrew/bin/brew shellenv)"
$install_command jq curl bc netcat bind
;;
zypper)$usesudo zypper refresh
$usesudo $install_command jq curl bc netcat bind-utils iproute2
;;
xbps)$usesudo xbps-install -Sy
$usesudo $install_command jq curl bc netcat bind-utils iproute2
esac
}
declare -A browsers=(
[Chrome]="145.0.0.0 144.0.0.0 143.0.0.0 142.0.0.0 141.0.0.0 140.0.0.0"
[Firefox]="147.0 146.0 145.0 144.0 143.0 142.0 141.0 140.0")
generate_random_user_agent(){
local browsers_keys=(${!browsers[@]})
local random_browser_index=$((RANDOM%${#browsers_keys[@]}))
local browser=${browsers_keys[random_browser_index]}
case $browser in
Chrome)local versions=(${browsers[Chrome]})
local version=${versions[RANDOM%${#versions[@]}]}
UA_Browser="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/$version Safari/537.36"
;;
Firefox)local versions=(${browsers[Firefox]})
local version=${versions[RANDOM%${#versions[@]}]}
UA_Browser="Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:$version) Gecko/20100101 Firefox/$version"
esac
}
adapt_locale(){
local ifunicode=$(printf '\u2800')
[[ ${#ifunicode} -gt 3 ]]&&export LC_CTYPE=en_US.UTF-8 2>/dev/null
}
check_connectivity(){
local url="https://www.google.com/generate_204"
local timeout=2
local http_code
http_code=$(curl $CurlARG -s -o /dev/null -w "%{http_code}" --connect-timeout "$timeout" "$url" 2>/dev/null)
if [[ $http_code == "204" ]];then
rawgithub="https://raw.githubusercontent.com/mihomoQ/IPQuality/"
return 0
else
rawgithub="https://testingcf.jsdelivr.net/gh/mihomoQ/IPQuality@"
return 1
fi
}
is_valid_ipv4(){
local ip=$1
if [[ $ip =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]];then
IFS='.' read -r -a octets <<<"$ip"
for octet in "${octets[@]}";do
if ((octet<0||octet>255));then
IPV4work=0
return 1
fi
done
IPV4work=1
return 0
else
IPV4work=0
return 1
fi
}
get_ipv4(){
local response
IPV4=""
local API_NET=("ipinfo.io/ip" "ip.sb" "icanhazip.com" "api64.ipify.org" "ifconfig.co" "ident.me")
for p in "${API_NET[@]}";do
response=$(curl $CurlARG -s4 --max-time 2 "$p")
if [[ $? -eq 0 && $response =~ ^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$ ]];then
IPV4="$response"
break
fi
done
}
hide_ipv4(){
if [[ -n $1 ]];then
IFS='.' read -r -a ip_parts <<<"$1"
IPhide="${ip_parts[0]}.${ip_parts[1]}.*.*"
else
IPhide=""
fi
}
is_valid_ipv6(){
local ip=$1
if [[ $ip =~ ^([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,7}:$ || $ip =~ ^:([0-9a-fA-F]{1,4}:){1,7}$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}$ || $ip =~ ^[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})$ || $ip =~ ^:((:[0-9a-fA-F]{1,4}){1,7}|:)$ || $ip =~ ^fe80:(:[0-9a-fA-F]{0,4}){0,4}%[0-9a-zA-Z]{1,}$ || $ip =~ ^::(ffff(:0{1,4}){0,1}:){0,1}(([0-9]{1,3}\.){3}[0-9]{1,3})$ || $ip =~ ^([0-9a-fA-F]{1,4}:){1,4}:(([0-9]{1,3}\.){3}[0-9]{1,3})$ ]];then
IPV6work=1
return 0
else
IPV6work=0
return 1
fi
}
get_ipv6(){
local response
IPV6=""
local API_NET=("myip.check.place" "ip.sb" "ping0.cc" "icanhazip.com" "api64.ipify.org" "ifconfig.co" "ident.me")
for p in "${API_NET[@]}";do
response=$(curl $CurlARG -s6k --max-time 2 "$p")
response="${response%$'\n'}"
if [[ $? -eq 0 && $response =~ ^[0-9a-fA-F:]+$ && $response == *:* ]];then
IPV6="$response"
break
fi
done
}
hide_ipv6(){
if [[ -n $1 ]];then
local expanded_ip=$(echo "$1"|sed 's/::/:0000:0000:0000:0000:0000:0000:0000:0000:/g'|cut -d ':' -f1-8)
IFS=':' read -r -a ip_parts <<<"$expanded_ip"
while [ ${#ip_parts[@]} -lt 8 ];do
ip_parts+=(0000)
done
IPhide="${ip_parts[0]:-0}:${ip_parts[1]:-0}:${ip_parts[2]:-0}:*:*:*:*:*"
IPhide=$(echo "$IPhide"|sed 's/:0\{1,\}/:/g'|sed 's/::\+/:/g')
else
IPhide=""
fi
}
calculate_display_width(){
local string="$1"
local length=0
local char
for ((i=0; i<${#string}; i++));do
char=$(echo "$string"|od -An -N1 -tx1 -j $((i))|tr -d ' ')
if [ "$(printf '%d\n' 0x$char)" -gt 127 ];then
length=$((length+2))
i=$((i+1))
else
length=$((length+1))
fi
done
echo "$length"
}
calc_padding(){
local input_text="$1"
local total_width=$2
local title_length=$(calculate_display_width "$input_text")
local left_padding=$(((total_width-title_length)/2))
if [[ $left_padding -gt 0 ]];then
PADDING=$(printf '%*s' $left_padding)
else
PADDING=""
fi
}
generate_dms(){
local lat=$1
local lon=$2
if [[ -z $lat || $lat == "null" || -z $lon || $lon == "null" ]];then
echo ""
return
fi
convert_single(){
local coord=$1
local direction=$2
local fixed_coord=$(echo "$coord"|sed 's/\.$/.0/')
local degrees=$(echo "$fixed_coord"|cut -d'.' -f1)
local fractional="0.$(echo "$fixed_coord"|cut -d'.' -f2)"
local minutes=$(echo "$fractional * 60"|bc -l|cut -d'.' -f1)
local seconds_fractional="0.$(echo "$fractional * 60"|bc -l|cut -d'.' -f2)"
local seconds=$(echo "$seconds_fractional * 60"|bc -l|awk '{printf "%.0f", $1}')
echo "$degrees°$minutes′$seconds″$direction"
}
local lat_dir='N'
if [[ $(echo "$lat < 0"|bc -l) -eq 1 ]];then
lat_dir='S'
lat=$(echo "$lat * -1"|bc -l)
fi
local lon_dir='E'
if [[ $(echo "$lon < 0"|bc -l) -eq 1 ]];then
lon_dir='W'
lon=$(echo "$lon * -1"|bc -l)
fi
local lat_dms=$(convert_single $lat $lat_dir)
local lon_dms=$(convert_single $lon $lon_dir)
echo "$lon_dms, $lat_dms"
}
generate_googlemap_url(){
local lat="$1"
local lon="$2"
if [[ ! "$lat" =~ ^-?[0-9]+(\.[0-9]+)?$ ]]||[[ ! "$lon" =~ ^-?[0-9]+(\.[0-9]+)?$ ]];then
echo ""
return
fi
echo "https://maps.google.com/?q=$lat,$lon"
}
_strip_ctrl(){
printf '%s' "$1"|LC_ALL=C tr '\r\n\t' '   '|LC_ALL=C tr -d '\000-\037\177'
}
_jstr(){
local s
s=$(_strip_ctrl "$1")
s="${s//\\/\\\\}"
s="${s//\"/\\\"}"
printf '%s' "$s"
}
_cleanup_all(){
kill_progress_bar 2>/dev/null
[ -n "${_WORK_ROOT:-}" ]&&[ -d "$_WORK_ROOT" ]&&rm -rf "$_WORK_ROOT" 2>/dev/null
}
_init_work_root(){
if [ -z "${_WORK_ROOT:-}" ]||[ ! -d "$_WORK_ROOT" ];then
_WORK_ROOT=$(mktemp -d 2>/dev/null) || return 1
trap '_cleanup_all' EXIT
trap '_cleanup_all; exit 130' INT
trap '_cleanup_all; exit 143' TERM
fi
}
_utf8_width(){
LC_ALL=C awk 'BEGIN{
s=ARGV[1]; n=length(s); w=0; i=1
while(i<=n){
  c=substr(s,i,1)
  if(c < "\x80"){ w+=1; i+=1 }
  else if(c < "\xe0"){ w+=1; i+=2 }
  else if(c < "\xf0"){ w+=2; i+=3 }
  else { w+=2; i+=4 }
}
printf "%d", w
}' "$1"
}
_utf8_trunc(){
LC_ALL=C awk 'BEGIN{
s=ARGV[1]; lim=ARGV[2]+0; n=length(s); w=0; i=1; out=""
while(i<=n){
  c=substr(s,i,1)
  if(c < "\x80"){ cw=1; cl=1 }
  else if(c < "\xe0"){ cw=1; cl=2 }
  else if(c < "\xf0"){ cw=2; cl=3 }
  else { cw=2; cl=4 }
  if(w+cw > lim) break
  out = out substr(s,i,cl); w+=cw; i+=cl
}
printf "%s", out
}' "$1" "$2"
}
_expand_ipv6(){
awk 'BEGIN{
s=tolower(ARGV[1])
sub(/%.*$/, "", s)
if(match(s, /:[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$/)){
  v4=substr(s, RSTART+1)
  m=split(v4, o, ".")
  if(m==4 && o[1]+0<=255 && o[2]+0<=255 && o[3]+0<=255 && o[4]+0<=255){
    s=substr(s, 1, RSTART) sprintf("%04x:%04x", o[1]*256+o[2], o[3]*256+o[4])
  }
}
if(index(s, "::") > 0){
  n=split(s, parts, "::")
  if(n > 2){ print s; exit }
  n1=(parts[1]=="" ? 0 : split(parts[1], a, ":"))
  n2=(parts[2]=="" ? 0 : split(parts[2], b, ":"))
  z=8-n1-n2
  if(z < 0){ print s; exit }
  out=""
  for(i=1;i<=n1;i++){ h=a[i]; if(length(h)>4 || h !~ /^[0-9a-f]+$/){ print s; exit }; out=(out==""?"":out ":") substr("0000" h, length(h)+1) }
  for(i=1;i<=z;i++){ out=(out==""?"":out ":") "0000" }
  for(i=1;i<=n2;i++){ h=b[i]; if(length(h)>4 || h !~ /^[0-9a-f]+$/){ print s; exit }; out=(out==""?"":out ":") substr("0000" h, length(h)+1) }
  print out; exit
}
n1=split(s, a, ":")
if(n1 != 8){ print s; exit }
out=""
for(i=1;i<=8;i++){ h=a[i]; if(length(h)>4 || h !~ /^[0-9a-f]+$/){ print s; exit }; out=(out==""?"":out ":") substr("0000" h, length(h)+1) }
print out
}' "$1"
}
_mask_prefix(){
local pfx="$1"
if [ "${fullIP:-0}" -eq 1 ]||[ -z "$pfx" ];then
printf '%s' "$pfx"
return
fi
if [[ "$pfx" =~ ^([0-9]+\.[0-9]+)\.[0-9]+\.[0-9]+(/[0-9]+)$ ]];then
printf '%s.*.*%s' "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}"
elif [[ "$pfx" =~ ^([0-9a-fA-F:]+)/([0-9]+)$ ]];then
local addr="${BASH_REMATCH[1]}" plen="${BASH_REMATCH[2]}"
local exp g1 g2
exp=$(_expand_ipv6 "$addr")
IFS=':' read -r g1 g2 _ <<<"$exp"
g1=$(printf '%s' "$g1"|sed 's/^0\{1,3\}//')
g2=$(printf '%s' "$g2"|sed 's/^0\{1,3\}//')
if [ "$plen" -le 32 ] 2>/dev/null;then
if [ "$g2" = "0" ];then
printf '%s::/%s' "$g1" "$plen"
else
printf '%s:%s::/%s' "$g1" "$g2" "$plen"
fi
else
printf '%s:%s:*::/%s' "$g1" "$g2" "$plen"
fi
else
printf '%s' "$pfx"
fi
}
_mask_text_ip(){
local txt="$1" ip="$2"
if [ "${fullIP:-0}" -eq 1 ]||[ -z "$txt" ];then
printf '%s' "$txt"
return
fi
if [[ "$ip" =~ ^([0-9]+)\.([0-9]+)\.([0-9]+)\.([0-9]+)$ ]];then
local o1="${BASH_REMATCH[1]}" o2="${BASH_REMATCH[2]}" o3="${BASH_REMATCH[3]}"
txt=$(printf '%s' "$txt"|sed -E "s/(^|[^0-9])${o1}-${o2}-${o3}-[0-9]+/\1${o1}-${o2}-*-*/g; s/(^|[^0-9])${o1}\.${o2}\.${o3}\.[0-9]+/\1${o1}.${o2}.*.*/g")
fi
printf '%s' "$txt"
}
db_provenance(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}RDAP $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-5-${sinfo[ldatabase]:-17}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
prov=()
_init_work_root || return 0
local tmpd
tmpd=$(mktemp -d "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || return 0
local rdap_f="$tmpd/rdap.json" net_f="$tmpd/net.json" reg_f="$tmpd/reg.json"
local fam=""
if [ -z "${usePROXY:-}" ];then
case "$1" in
4)fam="-4" ;;
6)fam="-6" ;;
esac
fi
(
local r ep
for ep in \
  "https://rdap.org/ip/${IP}" \
  "https://rdap.arin.net/registry/ip/${IP}" \
  "https://rdap.db.ripe.net/ip/${IP}" \
  "https://rdap.apnic.net/ip/${IP}" \
  "https://rdap.lacnic.net/rdap/ip/${IP}" \
  "https://rdap.afrinic.net/rdap/ip/${IP}";do
r=$(curl $CurlARG $fam -sSL --connect-timeout 2 --max-time 4 -A "IPQuality-RDAP/1.0" "$ep" 2>/dev/null)
if [ -n "$r" ]&&[[ "$r" == *'"objectClassName"'* ]];then
printf '%s' "$r" >"$rdap_f"
break
fi
done
) &
(
curl $CurlARG $fam -sSL --connect-timeout 2 --max-time 5 -A "IPQuality-RDAP/1.0" "https://stat.ripe.net/data/network-info/data.json?resource=${IP}&sourceapp=ipquality-fork" >"$net_f" 2>/dev/null
) &
(
curl $CurlARG $fam -sSL --connect-timeout 2 --max-time 5 -A "IPQuality-RDAP/1.0" "https://stat.ripe.net/data/rir-stats-country/data.json?resource=${IP}&sourceapp=ipquality-fork" >"$reg_f" 2>/dev/null
) &
wait
if command -v jq >/dev/null 2>&1;then
if [ -s "$net_f" ];then
prov[bgp_prefix]=$(jq -r '.data.prefix // ""' "$net_f" 2>/dev/null)
fi
if [ -s "$rdap_f" ];then
IFS='|' read -r prov[rir] prov[prefix] prov[org] prov[reg_year] prov[lease] prov[alloc_type] prov[reg_cc] < <(jq -r --arg ip "$IP" '
def clean: tostring | gsub("[\u0000-\u001f\u007f|]"; " ") | gsub("^[[:space:]]+|[[:space:]]+$"; "");
def ip4n($s): if ($s|type)=="string" then ($s|split(".")|map(tonumber? // -1)) as $o | if ($o|length)==4 and ($o|all(.>=0 and .<=255)) then ((($o[0]*256+$o[1])*256+$o[2])*256+$o[3]) else -1 end else -1 end;
def pick_cidr($cs; $t):
  (ip4n($t)) as $tv |
  if $tv >= 0 then
    ([ $cs[]? | select((.v4prefix|type)=="string" and ((.length|tonumber? // -1) >= 0) and ((.length|tonumber? // 99) <= 32)) |
       (.length|tonumber) as $len | (ip4n(.v4prefix)) as $sv | (pow(2; 32 - $len)) as $sz |
       select($sv >= 0 and $tv >= $sv and $tv < ($sv + $sz)) |
       "\(.v4prefix)/\($len)" ][0] // ([ $cs[]? | select((.v4prefix|type)=="string" and ((.length|tonumber? // -1) >= 0) and ((.length|tonumber? // 99) <= 32)) | "\(.v4prefix)/\(.length|tonumber)" ][0] // ""))
  else
    ([ $cs[]? | select((.v6prefix|type)=="string" and ((.length|tonumber? // -1) >= 0) and ((.length|tonumber? // 999) <= 128)) | "\(.v6prefix)/\(.length|tonumber)" ][0] // "")
  end;
def all_ents: [ .. | objects | select(has("roles") and (.roles|type=="array")) ];
def top_ents: [ (.entities // [])[]? | select(type=="object" and has("roles") and (.roles|type=="array")) ];
def vkind: (([.vcardArray[1][]? | select(.[0]=="kind") | .[3]][0] // "") | ascii_downcase);
def vfn: ([.vcardArray[1][]? | select(.[0]=="fn") | .[3]][0] // "");
def detect_rir($s):
  if ($s|test("arin")) then "ARIN"
  elif ($s|test("ripe")) then "RIPE"
  elif ($s|test("apnic|nic\\.ad\\.jp|jpnic|cnnic|krnic|kisa|twnic|irinn|idnic|vnnic")) then "APNIC"
  elif ($s|test("lacnic|registro\\.br|nic\\.mx")) then "LACNIC"
  elif ($s|test("afrinic")) then "AFRINIC"
  else "" end;
def is_placeholder($s):
  ($s | test("^((unspecified|not[[:space:]]+disclosed|redacted|private[[:space:]]+(customer|residence|individual|person)|none[[:space:]]+specified|n/a|no[[:space:]]+contact|role[[:space:]]+account|(ip|network)[[:space:]]+admin(istrator)?)([[:space:]_.-]|$)|(na|unknown([[:space:]_-]+(contact|owner|org|organization|entity|user))?|hostmaster([[:space:]_-]+(role|contact|team|desk|admin|mailbox|account))?|noc([[:space:]_-]+(team|contact|role|desk|department|admin|group|ops|operations))?|abuse([[:space:]_-]+(contact|team|desk|department|role|mailbox|handler))?|privacy([[:space:]_-]+(protect|guard|redacted|masked|hidden|service))?)$)";"i"));
def good_fn($fn; $h):
  (($fn|clean) as $c | $c != "" and ($c != ($h // "")) and (is_placeholder($c)|not) and ($c|test("(-MNT$|^MNT-|^MAINT-|^RIPE-NCC|^ARIN-|^APNIC-|^LACNIC-|^AFRINIC-)";"i")|not));
((.port43 // "")|ascii_downcase) as $p43 |
(([ .links[]?.href // "" ] | join(" ")) | ascii_downcase) as $lhref |
(detect_rir($p43) | if . != "" then . else detect_rir($lhref) end) as $rir |
(pick_cidr(.cidr0_cidrs // []; $ip)) as $pfx |
(all_ents) as $ents |
(top_ents) as $tents |
([ $tents[] | select((( .roles|index("registrant")) or ((.handle // "")|test("^ORG-";"i"))) and (vkind == "org")) |
   .handle as $h | vfn as $fn | select(good_fn($fn; $h)) | ($fn|clean) ][0] //
 [ $tents[] | select((( .roles|index("registrant")) or ((.handle // "")|test("^ORG-";"i"))) and (vkind != "individual")) |
   .handle as $h | vfn as $fn | select(good_fn($fn; $h)) | ($fn|clean) ][0] //
 [ $tents[] | select((.roles|index("registrant")) or ((.handle // "")|test("^ORG-";"i"))) |
   .handle as $h | vfn as $fn | select(good_fn($fn; $h)) | ($fn|clean) ][0] //
 [ $tents[] | select(((.roles|index("administrative")) or (.roles|index("technical"))) and (vkind != "individual")) |
   .handle as $h | vfn as $fn | select(good_fn($fn; $h)) | ($fn|clean) ][0] //
 ((.name // "")|clean | if is_placeholder(.) then "" else . end)) as $org |
([ .events[]? | select(.eventAction=="registration") | (.eventDate // "")[0:4] | select(test("^[12][0-9]{3}$") and . != "1970") ][0] //
 [ .events[]? | select(.eventAction=="last changed") | (.eventDate // "")[0:4] | select(test("^[12][0-9]{3}$") and . != "1970") ][0] // "") as $yr |
((.type // "")|ascii_upcase) as $rt |
(if $rir == "ARIN" then
   (if ($rt == "DIRECT ALLOCATION" or $rt == "DIRECT ASSIGNMENT") then "allocated"
    elif ($rt == "ALLOCATION" or $rt == "REALLOCATED" or $rt == "REASSIGNED") then "suballoc"
    else "" end)
 elif ($rt|test("SUB-ALLOCATED|NON-PORTABLE|REALLOCATED|REASSIGNED|LIR-PARTITIONED")) then "suballoc"
 elif ($rt == "ASSIGNED PA" or ($rir == "LACNIC" and $rt == "ASSIGNED")) then "suballoc"
 elif ($rt|test("ALLOCAT(ED|ION)|ASSIGNED PI|PORTABLE|LEGACY")) then "allocated"
 else "" end) as $alloc |
(([ $ents[] | (.handle // ""), ([.vcardArray[1][]? | select(.[0]=="fn") | .[3]][0] // "") ] + [ (.name // "") ] + [ .remarks[]?.description[]? ] + [ .links[]?.href // "" ]) | map(tostring) | join(" ") | ascii_downcase) as $blob |
(if ($blob|test("netutils-mnt|ipxo|maint-as834")) then "IPXO"
 elif ($blob|test("larus-mnt|mnt-larus|maint-larus|larus limited|larus\\.net")) then "LARUS"
 elif ($blob|test("interlir")) then "InterLIR"
 elif ($blob|test("heficed|kronos-mnt")) then "Heficed"
 elif ($blob|test("ipv4\\.?global|hilco-mnt")) then "IPv4.Global"
 elif ($blob|test("brandergroup|brander-mnt|brander group")) then "BranderGroup"
 elif ($blob|test("alphainfo")) then "AlphaInfo"
 else "" end) as $lease |
((.country // "") | if (type=="string" and test("^[A-Za-z]{2}$")) then ascii_upcase else "" end | if (. == "EU" or . == "AP" or . == "ZZ") then "" else . end) as $rcc |
[$rir, $pfx, $org, $yr, $lease, $alloc, $rcc] | join("|")
' "$rdap_f" 2>/dev/null)
fi
if [ -z "${prov[reg_cc]}" ]&&[ -s "$reg_f" ];then
prov[reg_cc]=$(jq -r '(.data.located_resources[0].location // "") | if (type=="string" and test("^[A-Za-z]{2}$")) then ascii_upcase else "" end | if (. == "EU" or . == "AP" or . == "ZZ") then "" else . end' "$reg_f" 2>/dev/null)
fi
if [ -z "${prov[prefix]}" ]&&[ -n "${prov[bgp_prefix]}" ];then
prov[prefix]="${prov[bgp_prefix]}"
fi
fi
rm -rf "$tmpd"
}
_norm_org(){
printf '%s' "$1"|tr '[:upper:]' '[:lower:]'|sed -E 's/[^a-z0-9]+/ /g; s/\b(llc|inc|corp|corporation|ltd|limited|co|company|enterprises|services|communications|networks|network|telecom|telecommunications|group|holdings|international|as|gmbh|sa|nv|bv|ab|ag|plc|pty)\b//g; s/[[:space:]]+//g'
}
_show_provenance(){
local pfx_disp
pfx_disp=$(_mask_prefix "$(_strip_ctrl "${prov[prefix]}")")
if [ -n "$pfx_disp" ]||[ -n "${prov[org]}" ];then
local tag="" rir_c yr_c lease_c
rir_c=$(_strip_ctrl "${prov[rir]}")
yr_c=$(_strip_ctrl "${prov[reg_year]}")
lease_c=$(_strip_ctrl "${prov[lease]}")
if [ -n "$rir_c" ]&&[ -n "$yr_c" ];then
tag="${rir_c} ${yr_c}"
elif [ -n "$rir_c" ];then
tag="${rir_c}"
elif [ -n "$yr_c" ];then
tag="${yr_c}"
fi
if [ -n "$lease_c" ];then
local badge_txt=" ${sbasic[lease]}:${lease_c} "
local badge_w pfx_w tag_w
badge_w=$(_utf8_width "$badge_txt")
pfx_w=$(_utf8_width "$pfx_disp")
tag_w=$(_utf8_width "$tag")
local total_w=$((badge_w + (pfx_w > 0 ? pfx_w + 1 : 0) + (tag_w > 0 ? tag_w + 1 : 0)))
if [ "$total_w" -gt 48 ]&&[ -n "$rir_c" ]&&[ -n "$yr_c" ];then
tag="$rir_c"
tag_w=$(_utf8_width "$tag")
total_w=$((badge_w + (pfx_w > 0 ? pfx_w + 1 : 0) + (tag_w > 0 ? tag_w + 1 : 0)))
fi
if [ "$total_w" -gt 48 ]&&[ -n "$tag" ];then
tag=""
tag_w=0
total_w=$((badge_w + (pfx_w > 0 ? pfx_w + 1 : 0)))
fi
if [ "$total_w" -gt 48 ]&&[ -n "$pfx_disp" ];then
local pmax=$((48 - badge_w - 1))
if [ "$pmax" -ge 8 ];then
pfx_disp="$(_utf8_trunc "$pfx_disp" $((pmax - 2))).."
else
pfx_disp=""
fi
fi
printf '\r%b%s' "$Font_Cyan" "${sbasic[netblock]}"
[ -n "$pfx_disp" ]&&printf '%b%s ' "$Font_Green" "$pfx_disp"
printf '%b%b%b%s%b' "$Back_Yellow" "$Font_White" "$Font_B" "$badge_txt" "$Font_Suffix"
[ -n "$tag" ]&&printf '%b %s' "$Font_Green" "$tag"
printf '%b\n' "$Font_Suffix"
else
local org_disp
org_disp=$(_mask_text_ip "$(_strip_ctrl "${prov[org]}")" "$IP")
local org_col="$Font_Green"
local base_org="${maxmind[org]}"
[ -z "$base_org" ]||[ "$base_org" = "null" ]&&base_org="${ipinfo[org]}"
if [ -n "$org_disp" ]&&[ -n "$base_org" ]&&[ "$base_org" != "null" ];then
local n_prov n_base
n_prov=$(_norm_org "$org_disp")
n_base=$(_norm_org "$base_org")
if [ -n "$n_prov" ]&&[ -n "$n_base" ]&&[[ "$n_prov" != *"$n_base"* ]]&&[[ "$n_base" != *"$n_prov"* ]];then
org_col="$Font_Yellow"
fi
fi
local pfx_w tag_w used=0
pfx_w=$(_utf8_width "$pfx_disp")
tag_w=$(_utf8_width "$tag")
[ "$pfx_w" -gt 0 ]&&used=$((used + pfx_w))
[ "$tag_w" -gt 0 ]&&used=$((used + 2 + tag_w))
local budget=$((48 - used))
printf '\r%b%s' "$Font_Cyan" "${sbasic[netblock]}"
local has_val=0
if [ -n "$pfx_disp" ];then
printf '%b%s' "$Font_Green" "$pfx_disp"
has_val=1
fi
if [ -n "$org_disp" ]&&[ "$budget" -ge 8 ];then
if [ "$has_val" -eq 1 ];then
printf '%b  ' "$Font_Green"
budget=$((budget - 2))
fi
local org_w
org_w=$(_utf8_width "$org_disp")
if [ "$org_w" -gt "$budget" ];then
org_disp="$(_utf8_trunc "$org_disp" $((budget - 2))).."
fi
printf '%b%s' "$org_col" "$org_disp"
has_val=1
fi
if [ -n "$tag" ];then
[ "$has_val" -eq 1 ]&&printf '%b  ' "$Font_Green"
printf '%b%s' "$Font_Green" "$tag"
fi
printf '%b\n' "$Font_Suffix"
fi
fi
}
_emit_json_outputs(){
local count=${#JSON_RESULTS[@]}
[ "$count" -eq 0 ]&&return 0
local payload=""
if [ "$count" -eq 1 ];then
payload="${JSON_RESULTS[0]}"
elif command -v jq >/dev/null 2>&1;then
payload=$(printf '%s\n' "${JSON_RESULTS[@]}"|jq -s '.' 2>/dev/null)
fi
if [ -z "$payload" ];then
payload="[${JSON_RESULTS[0]}"
local idx
for ((idx=1; idx<count; idx++));do
payload+=",${JSON_RESULTS[$idx]}"
done
payload+="]"
fi
if [ "$mode_json" -eq 1 ];then
printf '%s\n' "$payload"
fi
if [ "$mode_output" -eq 1 ];then
case "$outputfile" in
*.[jJ][sS][oO][nN])printf '%s\n' "$payload" >"$outputfile" 2>/dev/null ;;
esac
fi
}
_load_iso3166(){
[ -n "${ISO3166_Data:-}" ]&&return 0
local script_dir=""
if [ -n "${BASH_SOURCE[0]:-}" ]&&[ -f "${BASH_SOURCE[0]}" ];then
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)
fi
if [ -n "$script_dir" ]&&[ -r "${script_dir}/ref/iso3166.json" ];then
ISO3166_Data=$(cat "${script_dir}/ref/iso3166.json" 2>/dev/null)
[ -n "$ISO3166_Data" ]&&return 0
fi
[ -z "${rawgithub:-}" ]&&check_connectivity
local fetched
fetched=$(curl $CurlARG -sL --connect-timeout 3 --max-time 8 "${rawgithub}main/ref/iso3166.json" 2>/dev/null)
if [ -n "$fetched" ]&&command -v jq >/dev/null 2>&1&&printf '%s' "$fetched"|jq . >/dev/null 2>&1;then
ISO3166_Data="$fetched"
fi
}
_cc_to_name(){
local cc="${1^^}"
[[ ! "$cc" =~ ^[A-Z]{2}$ ]]&&return 0
if [ "$YY" = "cn" ];then
case "$cc" in
US)printf '美国'; return ;; GB)printf '英国'; return ;; HK)printf '香港'; return ;;
TW)printf '台湾'; return ;; MO)printf '澳门'; return ;; CN)printf '中国'; return ;;
JP)printf '日本'; return ;; SG)printf '新加坡'; return ;; KR)printf '韩国'; return ;;
DE)printf '德国'; return ;; FR)printf '法国'; return ;; NL)printf '荷兰'; return ;;
CA)printf '加拿大'; return ;; AU)printf '澳大利亚'; return ;; NZ)printf '新西兰'; return ;;
RU)printf '俄罗斯'; return ;; UA)printf '乌克兰'; return ;; BY)printf '白俄罗斯'; return ;;
TR)printf '土耳其'; return ;; AE)printf '阿联酋'; return ;; SA)printf '沙特阿拉伯'; return ;;
IL)printf '以色列'; return ;; IN)printf '印度'; return ;; ID)printf '印度尼西亚'; return ;;
MY)printf '马来西亚'; return ;; TH)printf '泰国'; return ;; VN)printf '越南'; return ;;
PH)printf '菲律宾'; return ;; IT)printf '意大利'; return ;; ES)printf '西班牙'; return ;;
PT)printf '葡萄牙'; return ;; CH)printf '瑞士'; return ;; AT)printf '奥地利'; return ;;
SE)printf '瑞典'; return ;; NO)printf '挪威'; return ;; FI)printf '芬兰'; return ;;
DK)printf '丹麦'; return ;; IE)printf '爱尔兰'; return ;; BE)printf '比利时'; return ;;
LU)printf '卢森堡'; return ;; PL)printf '波兰'; return ;; CZ)printf '捷克'; return ;;
RO)printf '罗马尼亚'; return ;; BG)printf '保加利亚'; return ;; HU)printf '匈牙利'; return ;;
GR)printf '希腊'; return ;; BR)printf '巴西'; return ;; MX)printf '墨西哥'; return ;;
AR)printf '阿根廷'; return ;; CL)printf '智利'; return ;; CO)printf '哥伦比亚'; return ;;
ZA)printf '南非'; return ;; EG)printf '埃及'; return ;; NG)printf '尼日利亚'; return ;;
IR)printf '伊朗'; return ;; KP)printf '朝鲜'; return ;; SY)printf '叙利亚'; return ;;
CU)printf '古巴'; return ;; SC)printf '塞舌尔'; return ;; CY)printf '塞浦路斯'; return ;;
EE)printf '爱沙尼亚'; return ;; LV)printf '拉脱维亚'; return ;; LT)printf '立陶宛'; return ;;
IS)printf '冰岛'; return ;; KZ)printf '哈萨克斯坦'; return ;;
esac
else
case "$cc" in
US)printf 'United States'; return ;; GB)printf 'United Kingdom'; return ;; HK)printf 'Hong Kong'; return ;;
TW)printf 'Taiwan'; return ;; MO)printf 'Macao'; return ;; CN)printf 'China'; return ;;
JP)printf 'Japan'; return ;; SG)printf 'Singapore'; return ;; KR)printf 'South Korea'; return ;;
DE)printf 'Germany'; return ;; FR)printf 'France'; return ;; NL)printf 'Netherlands'; return ;;
CA)printf 'Canada'; return ;; AU)printf 'Australia'; return ;; RU)printf 'Russia'; return ;;
TR)printf 'Turkey'; return ;; AE)printf 'United Arab Emirates'; return ;;
esac
fi
if [ -n "${ISO3166_Data:-}" ]&&command -v jq >/dev/null 2>&1;then
printf '%s' "$ISO3166_Data"|jq -r --arg c "$cc" '.[] | select(.["alpha-2"] == $c) | .name // empty' 2>/dev/null|head -n 1
fi
}
_iso2_from_code3(){
local c3="${1^^}"
[[ ! "$c3" =~ ^[A-Z]{3}$ ]]&&return 0
[ "$c3" = "XKX" ]&&{ printf 'XK'; return; }
if [ -n "${ISO3166_Data:-}" ]&&command -v jq >/dev/null 2>&1;then
local hit
hit=$(printf '%s' "$ISO3166_Data"|jq -r --arg c "$c3" '.[] | select(.["alpha-3"] == $c) | .["alpha-2"] // empty' 2>/dev/null|head -n 1)
[ -n "$hit" ]&&{ printf '%s' "$hit"; return; }
fi
case "$c3" in
USA)printf 'US' ;; GBR)printf 'GB' ;; JPN)printf 'JP' ;; CHN)printf 'CN' ;; HKG)printf 'HK' ;;
MAC)printf 'MO' ;; TWN)printf 'TW' ;; SGP)printf 'SG' ;; KOR)printf 'KR' ;; PRK)printf 'KP' ;;
DEU)printf 'DE' ;; FRA)printf 'FR' ;; NLD)printf 'NL' ;; CAN)printf 'CA' ;; AUS)printf 'AU' ;;
NZL)printf 'NZ' ;; IND)printf 'IN' ;; RUS)printf 'RU' ;; BLR)printf 'BY' ;; UKR)printf 'UA' ;;
ITA)printf 'IT' ;; ESP)printf 'ES' ;; CHE)printf 'CH' ;; AUT)printf 'AT' ;; SWE)printf 'SE' ;;
NOR)printf 'NO' ;; FIN)printf 'FI' ;; DNK)printf 'DK' ;; IRL)printf 'IE' ;; BEL)printf 'BE' ;;
POL)printf 'PL' ;; PRT)printf 'PT' ;; CZE)printf 'CZ' ;; TUR)printf 'TR' ;; ISR)printf 'IL' ;;
ARE)printf 'AE' ;; SAU)printf 'SA' ;; IRN)printf 'IR' ;; SYR)printf 'SY' ;; CUB)printf 'CU' ;;
THA)printf 'TH' ;; VNM)printf 'VN' ;; MYS)printf 'MY' ;; IDN)printf 'ID' ;; PHL)printf 'PH' ;;
BRA)printf 'BR' ;; MEX)printf 'MX' ;; ARG)printf 'AR' ;; CHL)printf 'CL' ;; COL)printf 'CO' ;;
ZAF)printf 'ZA' ;; ROU)printf 'RO' ;;
esac
}
_iso2_from_name(){
local raw="$1"
[ -z "$raw" ]&&return 0
local tok
tok=$(printf '%s' "$raw"|awk -F',' '{s=$NF; gsub(/^[[:space:]]+|[[:space:]]+$/,"",s); print s}')
local low="${tok,,}"
case "$low" in
"usa"|"united states"|"united states of america"|"u.s."|"u.s.a.")printf 'US'; return ;;
"uk"|"united kingdom"|"great britain"|"england"|"scotland"|"wales"|"northern ireland")printf 'GB'; return ;;
"china"|"mainland china"|"prc"|"people's republic of china")printf 'CN'; return ;;
"hong kong"|"hong kong sar"|"hong kong sar china")printf 'HK'; return ;;
"macau"|"macao"|"macau sar"|"macao sar"|"macao sar china")printf 'MO'; return ;;
"taiwan"|"chinese taipei")printf 'TW'; return ;;
"south korea"|"korea"|"republic of korea")printf 'KR'; return ;;
"north korea"|"dprk")printf 'KP'; return ;;
"russia"|"russian federation")printf 'RU'; return ;;
"vietnam"|"viet nam")printf 'VN'; return ;;
"czechia"|"czech republic")printf 'CZ'; return ;;
"turkey"|"turkiye"|"türkiye")printf 'TR'; return ;;
"uae"|"united arab emirates")printf 'AE'; return ;;
"the netherlands"|"netherlands"|"holland")printf 'NL'; return ;;
"the philippines"|"philippines")printf 'PH'; return ;;
"japan")printf 'JP'; return ;; "singapore")printf 'SG'; return ;; "germany")printf 'DE'; return ;;
"france")printf 'FR'; return ;; "canada")printf 'CA'; return ;; "australia")printf 'AU'; return ;;
"new zealand")printf 'NZ'; return ;; "india")printf 'IN'; return ;; "belarus")printf 'BY'; return ;;
"ukraine")printf 'UA'; return ;; "italy")printf 'IT'; return ;; "spain")printf 'ES'; return ;;
"switzerland")printf 'CH'; return ;; "austria")printf 'AT'; return ;; "sweden")printf 'SE'; return ;;
"norway")printf 'NO'; return ;; "finland")printf 'FI'; return ;; "denmark")printf 'DK'; return ;;
"ireland")printf 'IE'; return ;; "belgium")printf 'BE'; return ;; "poland")printf 'PL'; return ;;
"portugal")printf 'PT'; return ;; "brazil")printf 'BR'; return ;; "mexico")printf 'MX'; return ;;
"argentina")printf 'AR'; return ;; "thailand")printf 'TH'; return ;; "malaysia")printf 'MY'; return ;;
"indonesia")printf 'ID'; return ;; "iran")printf 'IR'; return ;; "syria")printf 'SY'; return ;;
"cuba")printf 'CU'; return ;; "romania")printf 'RO'; return ;;
esac
if [[ "$tok" =~ ^[A-Za-z]{2}$ ]];then
printf '%s' "${tok^^}"
return
fi
if [ -n "${ISO3166_Data:-}" ]&&command -v jq >/dev/null 2>&1;then
printf '%s' "$ISO3166_Data"|jq -r --arg q "$low" '.[] | select((.name|ascii_downcase)==$q or (.name|ascii_downcase|startswith($q+",")) or (.name|ascii_downcase|startswith($q+" ("))) | .["alpha-2"] // empty' 2>/dev/null|head -n 1
fi
}
_fill_continent_from_cc(){
local cc="${maxmind[countrycode]:-}"
[[ ! "$cc" =~ ^[A-Z]{2}$ ]]&&return 0
[[ -n "${maxmind[continentcode]:-}" && "${maxmind[continentcode]}" != "null" ]]&&return 0
local ccode="" reg="" inter=""
if [ "$cc" = "AQ" ];then
ccode="AN"
elif [ -n "${ISO3166_Data:-}" ]&&command -v jq >/dev/null 2>&1;then
IFS='|' read -r reg inter < <(printf '%s' "$ISO3166_Data"|jq -r --arg c "$cc" '.[] | select(.["alpha-2"]==$c) | [(.region//""), (.["intermediate-region"]//"")] | join("|")' 2>/dev/null|head -n 1)
case "$reg" in
Asia)ccode="AS" ;;
Europe)ccode="EU" ;;
Africa)ccode="AF" ;;
Oceania)ccode="OC" ;;
Americas)if [ "$inter" = "South America" ];then ccode="SA"; else ccode="NA"; fi ;;
esac
fi
[ -z "$ccode" ]&&return 0
maxmind[continentcode]="$ccode"
if [ "$YY" = "cn" ];then
case "$ccode" in
AS)maxmind[continent]="亚洲" ;; EU)maxmind[continent]="欧洲" ;;
NA)maxmind[continent]="北美洲" ;; SA)maxmind[continent]="南美洲" ;;
AF)maxmind[continent]="非洲" ;; OC)maxmind[continent]="大洋洲" ;;
AN)maxmind[continent]="南极洲" ;;
esac
else
case "$ccode" in
AS)maxmind[continent]="Asia" ;; EU)maxmind[continent]="Europe" ;;
NA)maxmind[continent]="North America" ;; SA)maxmind[continent]="South America" ;;
AF)maxmind[continent]="Africa" ;; OC)maxmind[continent]="Oceania" ;;
AN)maxmind[continent]="Antarctica" ;;
esac
fi
}
_curl_query_arg(){
if [[ $IP == *:* && "${iface:-}" == *:* ]];then
printf '%s' "${usePROXY:-}"
else
printf '%s' "${CurlARG:-}"
fi
}
db_maxmind(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}GeoIP $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-6-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
maxmind=()
local qarg ipapi_lang="en"
qarg=$(_curl_query_arg)
case "$YY" in
cn)ipapi_lang="zh-CN" ;;
jp)ipapi_lang="ja" ;;
es)ipapi_lang="es" ;;
de)ipapi_lang="de" ;;
fr)ipapi_lang="fr" ;;
ru)ipapi_lang="ru" ;;
pt)ipapi_lang="pt-BR" ;;
esac
local resp=""
# 1. Primary: ip-api.com (native CN/EN geo + ASN + proxy/hosting, also seeds ipapi[])
resp=$(curl $qarg -sL --connect-timeout 3 --max-time 8 "http://ip-api.com/json/${IP}?lang=${ipapi_lang}&fields=status,continent,continentCode,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,mobile,proxy,hosting" 2>/dev/null)
if [ -n "$resp" ]&&command -v jq >/dev/null 2>&1&&[ "$(printf '%s' "$resp"|jq -r '.status // ""' 2>/dev/null)" = "success" ];then
local _as _isp _org _px _ht _mb
IFS='|' read -r _as _isp _org maxmind[city] maxmind[sub] maxmind[subcode] maxmind[post] maxmind[lat] maxmind[lon] maxmind[continentcode] maxmind[continent] maxmind[timezone] maxmind[countrycode] maxmind[country] _px _ht _mb < <(printf '%s' "$resp"|jq -r '
def s: if . == null or . == "" then "null" else (tostring|gsub("[|\r\n]";" ")) end;
[(.as|s), (.isp|s), (.org|s), (.city|s), (.regionName|s), (.region|s), (.zip|s), (.lat|s), (.lon|s), (.continentCode|s), (.continent|s), (.timezone|s), (.countryCode|s), (.country|s), (.proxy|s), (.hosting|s), (.mobile|s)] | join("|")
' 2>/dev/null)
if [[ "$_as" =~ ^AS([0-9]+)[[:space:]]*(.*)$ ]];then
maxmind[asn]="${BASH_REMATCH[1]}"
local _asorg="${BASH_REMATCH[2]}"
if [ -n "$_asorg" ];then maxmind[org]="$_asorg"
elif [ "$_isp" != "null" ];then maxmind[org]="$_isp"
else maxmind[org]="$_org"
fi
else
maxmind[asn]="null"
maxmind[org]="${_isp}"
[ "${maxmind[org]}" = "null" ]&&maxmind[org]="$_org"
fi
if [[ "${maxmind[countrycode]}" =~ ^[A-Za-z]{2}$ ]];then
maxmind[countrycode]="${maxmind[countrycode]^^}"
ipapi[countrycode]="${maxmind[countrycode]}"
if [ "$YY" = "cn" ];then
local _cn_name
_cn_name=$(_cc_to_name "${maxmind[countrycode]}")
[ -n "$_cn_name" ]&&maxmind[country]="$_cn_name"
fi
fi
[ "$_px" = "true" ]||[ "$_px" = "false" ]&&ipapi[proxy]="$_px"
[ "$_ht" = "true" ]||[ "$_ht" = "false" ]&&ipapi[server]="$_ht"
[ "$_mb" = "true" ]||[ "$_mb" = "false" ]&&ipapi[mobile]="$_mb"
fi
# 2. Fallback (e.g., pure IPv6-only host): Cloudflare dual-stack api.ip2location.io
if [[ ! "${maxmind[countrycode]:-}" =~ ^[A-Z]{2}$ ]]||[ "${maxmind[asn]:-null}" = "null" ];then
local fam=""
[ -z "${usePROXY:-}" ]&&case "$1" in 4)fam="-4";; 6)fam="-6";; esac
local r2
r2=$(curl $CurlARG $fam -sL --connect-timeout 3 --max-time 8 -H "User-Agent: $UA_Browser" "https://api.ip2location.io/?ip=${IP}" 2>/dev/null)
if [ -n "$r2" ]&&command -v jq >/dev/null 2>&1&&printf '%s' "$r2"|jq -e '.country_code | type == "string" and length == 2' >/dev/null 2>&1;then
if [[ "${maxmind[countrycode]:-}" =~ ^[A-Z]{2}$ ]];then
local _b_asn _b_org
IFS='|' read -r _b_asn _b_org < <(printf '%s' "$r2"|jq -r 'def s: if . == null or . == "" or . == "-" then "null" else (tostring|gsub("[|\r\n]";" ")) end; [(.asn|s), (.as|s)] | join("|")' 2>/dev/null)
[ "${maxmind[asn]:-null}" = "null" ]&&[ -n "$_b_asn" ]&&[ "$_b_asn" != "null" ]&&maxmind[asn]="$_b_asn"
[ "${maxmind[org]:-null}" = "null" ]&&[ -n "$_b_org" ]&&[ "$_b_org" != "null" ]&&maxmind[org]="$_b_org"
else
IFS='|' read -r maxmind[asn] maxmind[org] maxmind[city] maxmind[sub] maxmind[post] maxmind[lat] maxmind[lon] maxmind[timezone] maxmind[countrycode] maxmind[country] < <(printf '%s' "$r2"|jq -r '
def s: if . == null or . == "" or . == "-" then "null" else (tostring|gsub("[|\r\n]";" ")) end;
[(.asn|s), (.as|s), (.city_name|s), (.region_name|s), (.zip_code|s), (.latitude|s), (.longitude|s), (.time_zone|s), ((.country_code//"")|ascii_upcase|s), (.country_name|s)] | join("|")
' 2>/dev/null)
if [ "$YY" = "cn" ]||[ "$YY" = "en" ];then
local _loc_cn
_loc_cn=$(_cc_to_name "${maxmind[countrycode]}")
[ -n "$_loc_cn" ]&&maxmind[country]="$_loc_cn"
fi
fi
fi
fi
# 3. Second fallback: api.ipquery.io
if [[ ! "${maxmind[countrycode]:-}" =~ ^[A-Z]{2}$ ]];then
local r3
r3=$(curl $qarg -sL --connect-timeout 3 --max-time 8 -H "User-Agent: $UA_Browser" "https://api.ipquery.io/${IP}" 2>/dev/null)
if [ -n "$r3" ]&&command -v jq >/dev/null 2>&1&&printf '%s' "$r3"|jq -e '.location.country_code | type == "string" and length == 2' >/dev/null 2>&1;then
IFS='|' read -r maxmind[asn] maxmind[org] maxmind[city] maxmind[sub] maxmind[post] maxmind[lat] maxmind[lon] maxmind[timezone] maxmind[countrycode] maxmind[country] < <(printf '%s' "$r3"|jq -r '
def s: if . == null or . == "" then "null" else (tostring|gsub("[|\r\n]";" ")) end;
[((.isp.asn//"")|sub("^AS";"")|s), ((.isp.org//.isp.isp//"")|s), (.location.city|s), (.location.state|s), (.location.zipcode|s), (.location.latitude|s), (.location.longitude|s), (.location.timezone|s), ((.location.country_code//"")|ascii_upcase|s), (.location.country|s)] | join("|")
' 2>/dev/null)
if [ "$YY" = "cn" ]||[ "$YY" = "en" ];then
local _loc_cn
_loc_cn=$(_cc_to_name "${maxmind[countrycode]}")
[ -n "$_loc_cn" ]&&maxmind[country]="$_loc_cn"
fi
fi
fi
if [[ "${maxmind[countrycode]:-}" =~ ^[A-Z]{2}$ ]]&&{ [ "${maxmind[asn]:-null}" != "null" ]||[ "${maxmind[org]:-null}" != "null" ]; };then
mode_lite=0
else
mode_lite=1
fi
maxmind[regcountrycode]="null"
maxmind[regcountry]="null"
_fill_continent_from_cc
if [[ "${maxmind[lat]:-null}" != "null" && "${maxmind[lon]:-null}" != "null" ]];then
maxmind[dms]=$(generate_dms "${maxmind[lat]}" "${maxmind[lon]}")
maxmind[map]=$(generate_googlemap_url "${maxmind[lat]}" "${maxmind[lon]}")
else
maxmind[dms]="null"
maxmind[map]="null"
fi
}
db_ipinfo(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}IPinfo $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-7-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
ipinfo=()
local tmpcurlarg
tmpcurlarg=$(_curl_query_arg)
local RESPONSE=$(curl $tmpcurlarg -Ls --connect-timeout 3 -m 10 "https://ipinfo.io/widget/demo/$IP")
if [ -z "$RESPONSE" ]||! command -v jq >/dev/null 2>&1||! printf '%s' "$RESPONSE"|jq -e '.data | type == "object"' >/dev/null 2>&1;then
return 0
fi
ipinfo[usetype]=$(echo "$RESPONSE"|jq -r '.data.asn.type')
ipinfo[comtype]=$(echo "$RESPONSE"|jq -r '.data.company.type')
shopt -s nocasematch
case ${ipinfo[usetype]} in
"business")ipinfo[susetype]="${stype[business]}"
;;
"isp")ipinfo[susetype]="${stype[isp]}"
;;
"hosting")ipinfo[susetype]="${stype[hosting]}"
;;
"education")ipinfo[susetype]="${stype[education]}"
;;
""|"null") ;;
*)ipinfo[susetype]="${stype[other]}"
esac
case ${ipinfo[comtype]} in
"business")ipinfo[scomtype]="${stype[business]}"
;;
"isp")ipinfo[scomtype]="${stype[isp]}"
;;
"hosting")ipinfo[scomtype]="${stype[hosting]}"
;;
"education")ipinfo[scomtype]="${stype[education]}"
;;
""|"null") ;;
*)ipinfo[scomtype]="${stype[other]}"
esac
shopt -u nocasematch
ipinfo[countrycode]=$(echo "$RESPONSE"|jq -r '.data.country // ""')
if [[ "${ipinfo[countrycode]}" =~ ^[A-Za-z]{2}$ ]];then
ipinfo[countrycode]="${ipinfo[countrycode]^^}"
else
ipinfo[countrycode]=""
fi
ipinfo[proxy]=$(echo "$RESPONSE"|jq -r '.data.privacy.proxy')
ipinfo[tor]=$(echo "$RESPONSE"|jq -r '.data.privacy.tor')
ipinfo[vpn]=$(echo "$RESPONSE"|jq -r '.data.privacy.vpn')
ipinfo[server]=$(echo "$RESPONSE"|jq -r '.data.privacy.hosting')
ipinfo[asn]=$(echo "$RESPONSE"|jq -r '.data.asn.asn'|sed 's/^AS//')
ipinfo[org]=$(echo "$RESPONSE"|jq -r '.data.asn.name')
ipinfo[city]=$(echo "$RESPONSE"|jq -r '.data.city')
ipinfo[post]=$(echo "$RESPONSE"|jq -r '.data.postal')
ipinfo[timezone]=$(echo "$RESPONSE"|jq -r '.data.timezone')
local tmp_str=$(echo "$RESPONSE"|jq -r '.data.loc')
ipinfo[lat]=$(echo "$tmp_str"|cut -d',' -f1)
ipinfo[lon]=$(echo "$tmp_str"|cut -d',' -f2)
ipinfo[regcountrycode]=$(echo "$RESPONSE"|jq -r '.data.abuse.country // ""')
if [[ "${ipinfo[regcountrycode]}" =~ ^[A-Za-z]{2}$ ]];then
ipinfo[regcountrycode]="${ipinfo[regcountrycode]^^}"
else
ipinfo[regcountrycode]=""
fi
if [[ "${ipinfo[countrycode]}" =~ ^[A-Za-z]{2}$ ]];then
ipinfo[country]=$(_cc_to_name "${ipinfo[countrycode]}")
fi
if [[ "${ipinfo[regcountrycode]}" =~ ^[A-Za-z]{2}$ ]];then
ipinfo[regcountry]=$(_cc_to_name "${ipinfo[regcountrycode]}")
fi
if [ -n "${ISO3166_Data:-}" ]&&printf '%s' "$ISO3166_Data"|jq . >/dev/null 2>&1;then
ipinfo[continent]=$(printf '%s' "$ISO3166_Data"|jq --arg code "${ipinfo[countrycode]}" -r '.[] | select(.["alpha-2"] == $code) | .region // empty' 2>/dev/null|head -n 1)
fi
if [[ ${ipinfo[lat]} != "null" && ${ipinfo[lon]} != "null" && -n ${ipinfo[lat]} && -n ${ipinfo[lon]} ]];then
ipinfo[dms]=$(generate_dms "${ipinfo[lat]}" "${ipinfo[lon]}")
ipinfo[map]=$(generate_googlemap_url "${ipinfo[lat]}" "${ipinfo[lon]}")
else
ipinfo[dms]="null"
ipinfo[map]="null"
fi
}
db_scamalytics(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}Scamalytics $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-12-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
scamalytics=()
local qarg hdr_f="" resp rc=0 code html cf_chal=0
qarg=$(_curl_query_arg)
_init_work_root && hdr_f=$(mktemp "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || hdr_f=$(mktemp)
resp=$(curl $qarg -sL -D "$hdr_f" --connect-timeout 3 -m 10 -H "User-Agent: $UA_Browser" -H "Accept: text/html,application/xhtml+xml" -w '\n%{http_code}' "https://scamalytics.com/ip/${IP}" 2>/dev/null) || rc=$?
if [ -s "$hdr_f" ]&&grep -qi '^cf-mitigated:[[:space:]]*challenge' "$hdr_f";then cf_chal=1; fi
rm -f "$hdr_f"
if [ "$rc" -ne 0 ]||[ "$cf_chal" -eq 1 ];then
return 0
fi
code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
if [ "$code" != "200" ]||[ -z "$html" ]||grep -qiE 'Just a moment|cf-browser-verification|Attention Required!' <<<"$html";then
return 0
fi
local sc_score
sc_score=$(grep -oE '"score"[[:space:]]*:[[:space:]]*"?[0-9]+"?' <<<"$html"|head -n 1|grep -oE '[0-9]+')
if [ -z "$sc_score" ];then
sc_score=$(grep -oiE 'Fraud Score:[[:space:]]*[0-9]+' <<<"$html"|head -n 1|grep -oE '[0-9]+')
fi
IFS='|' read -r scamalytics[countrycode] scamalytics[proxy] scamalytics[tor] scamalytics[vpn] scamalytics[server] scamalytics[abuser] scamalytics[robot] < <(printf '%s' "$html"|tr '\r\n' '  '|sed -E 's/<\/[Tt][Rr]>/\n/g'|awk '
BEGIN{ cc=""; px=""; tor=""; vpn=""; srv=""; dc=""; ab=""; rb="" }
{
  line=tolower($0)
  if (match(line, /<th[^>]*>.*<\/th>/) && match(line, /<td[^>]*>.*<\/td>/)) {
    k=line; sub(/^.*<th[^>]*>/, "", k); sub(/<\/th>.*$/, "", k); gsub(/<[^>]+>/, " ", k); gsub(/[[:space:]]+/, " ", k); sub(/^[[:space:]]+/, "", k); sub(/[[:space:]]+$/, "", k)
    v=line; sub(/^.*<td[^>]*>/, "", v); sub(/<\/td>.*$/, "", v); gsub(/<[^>]+>/, " ", v); gsub(/[[:space:]]+/, " ", v); sub(/^[[:space:]]+/, "", v); sub(/[[:space:]]+$/, "", v)
    if (k ~ /country code$/ && v ~ /^[a-z][a-z]$/) cc=toupper(v)
    else if (k ~ /anonymizing vpn$/) { if (v=="yes") vpn="true"; else if (v=="no") vpn="false" }
    else if (k ~ /tor exit node$/) { if (v=="yes") tor="true"; else if (v=="no") tor="false" }
    else if (k ~ /server$/) { if (v=="yes") srv="true"; else if (v=="no") srv="false" }
    else if (k ~ /datacenter$/) { if (v=="yes") dc="true"; else if (v=="no") dc="false" }
    else if (k ~ /(public proxy|web proxy|residential proxy|openresproxy)$/) {
      if (v=="yes") px="true"
      else if (v=="no" && px=="") px="false"
    }
    else if (k ~ /(firehol|ip2proxylite|ipsum|spamhaus|x4bnet spambot)$/) {
      if (v=="yes") ab="true"
      else if (v=="no" && ab=="") ab="false"
    }
    else if (k ~ /search engine robot$/) { if (v=="yes") rb="true"; else if (v=="no") rb="false" }
  }
}
END{
  if (srv=="" && dc!="") srv=dc
  printf "%s|%s|%s|%s|%s|%s|%s\n", cc, px, tor, vpn, srv, ab, rb
}
')
if [ -z "${scamalytics[abuser]}" ];then
if grep -qE '"is_blacklisted_external"[[:space:]]*:[[:space:]]*true' <<<"$html";then
scamalytics[abuser]="true"
elif grep -qE '"is_blacklisted_external"[[:space:]]*:[[:space:]]*false' <<<"$html";then
scamalytics[abuser]="false"
fi
fi
if [[ "$sc_score" =~ ^[0-9]+$ ]]&&[ "$sc_score" -le 100 ];then
scamalytics[score]="$sc_score"
if [ "$sc_score" -lt 20 ];then
scamalytics[risk]="${sscore[low]}"
elif [ "$sc_score" -lt 60 ];then
scamalytics[risk]="${sscore[medium]}"
elif [ "$sc_score" -lt 90 ];then
scamalytics[risk]="${sscore[high]}"
else
scamalytics[risk]="${sscore[veryhigh]}"
fi
fi
}
db_ipregistry(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}ipregistry $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-11-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
ipregistry=()
local tmpgo="sb69ksjcajfs4c"
local REGISTRY_HTML
REGISTRY_HTML=$(curl $CurlARG -sL -$1 -m 10 -H "User-Agent: $UA_Browser" "https://ipregistry.co")
if [[ -n $REGISTRY_HTML ]];then
if [[ $REGISTRY_HTML =~ apiKey=\"([a-zA-Z0-9]+)\" ]];then
tmpgo="${BASH_REMATCH[1]}"
fi
fi
local RESPONSE
RESPONSE=$(curl $CurlARG -sS -$1 --compressed -m 10 \
-H "authority: api.ipregistry.co" \
-H "origin: https://ipregistry.co" \
-H "referer: https://ipregistry.co/" \
-H "User-Agent: $UA_Browser" \
"https://api.ipregistry.co/$IP?hostname=true&key=$tmpgo")
if [ -z "$RESPONSE" ]||! command -v jq >/dev/null 2>&1||! printf '%s' "$RESPONSE"|jq -e '(.code == null) and (.location | type == "object")' >/dev/null 2>&1;then
return 0
fi
ipregistry[usetype]=$(echo "$RESPONSE"|jq -r '.connection.type')
ipregistry[comtype]=$(echo "$RESPONSE"|jq -r '.company.type')
shopt -s nocasematch
case ${ipregistry[usetype]} in
"business")ipregistry[susetype]="${stype[business]}"
;;
"isp")ipregistry[susetype]="${stype[isp]}"
;;
"hosting")ipregistry[susetype]="${stype[hosting]}"
;;
"education")ipregistry[susetype]="${stype[education]}"
;;
"government")ipregistry[susetype]="${stype[government]}"
;;
""|"null") ;;
*)ipregistry[susetype]="${stype[other]}"
esac
case ${ipregistry[comtype]} in
"business")ipregistry[scomtype]="${stype[business]}"
;;
"isp")ipregistry[scomtype]="${stype[isp]}"
;;
"hosting")ipregistry[scomtype]="${stype[hosting]}"
;;
"education")ipregistry[scomtype]="${stype[education]}"
;;
"government")ipregistry[scomtype]="${stype[government]}"
;;
""|"null") ;;
*)ipregistry[scomtype]="${stype[other]}"
esac
shopt -u nocasematch
ipregistry[countrycode]=$(echo "$RESPONSE"|jq -r '.location.country.code // ""')
if [[ "${ipregistry[countrycode]}" =~ ^[A-Za-z]{2}$ ]];then
ipregistry[countrycode]="${ipregistry[countrycode]^^}"
else
ipregistry[countrycode]=""
fi
local ipreg_cc ipreg_rc ipreg_rn
ipreg_cc="${ipregistry[countrycode]^^}"
ipreg_rc=$(echo "$RESPONSE"|jq -r '.location.region.code // empty')
ipreg_rn=$(echo "$RESPONSE"|jq -r '.location.region.name // empty')
ipreg_rc="${ipreg_rc^^}"
ipreg_rn="${ipreg_rn,,}"
if [[ "$ipreg_cc" == "CN" ]];then
if [[ "$ipreg_rc" == "CN-HK" || "$ipreg_rc" == "CN-91" || "$ipreg_rc" == "HK" || "$ipreg_rc" == "91" || "$ipreg_rn" == *"hong kong"* || "$ipreg_rn" == *"香港"* ]];then
ipregistry[countrycode]="HK"
elif [[ "$ipreg_rc" == "CN-MO" || "$ipreg_rc" == "CN-92" || "$ipreg_rc" == "MO" || "$ipreg_rc" == "92" || "$ipreg_rn" == *"macao"* || "$ipreg_rn" == *"macau"* || "$ipreg_rn" == *"澳门"* || "$ipreg_rn" == *"澳門"* ]];then
ipregistry[countrycode]="MO"
fi
fi
ipregistry[proxy]=$(echo "$RESPONSE"|jq -r '.security.is_proxy')
ipregistry[tor1]=$(echo "$RESPONSE"|jq -r '.security.is_tor')
ipregistry[tor2]=$(echo "$RESPONSE"|jq -r '.security.is_tor_exit')
[[ ${ipregistry[tor1]} == "true" || ${ipregistry[tor2]} == "true" ]]&&ipregistry[tor]="true"
[[ ${ipregistry[tor1]} == "false" && ${ipregistry[tor2]} == "false" ]]&&ipregistry[tor]="false"
ipregistry[vpn]=$(echo "$RESPONSE"|jq -r '.security.is_vpn')
ipregistry[server]=$(echo "$RESPONSE"|jq -r '.security.is_cloud_provider')
ipregistry[abuser]=$(echo "$RESPONSE"|jq -r '.security.is_abuser')
}
db_ipapi(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}ip-api $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-7-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
[[ "${ipapi[countrycode]:-}" =~ ^[A-Z]{2}$ ]]&&return 0
ipapi=()
local qarg resp
qarg=$(_curl_query_arg)
resp=$(curl $qarg -sL --connect-timeout 3 -m 8 "http://ip-api.com/json/${IP}?fields=status,countryCode,proxy,hosting,mobile" 2>/dev/null)
if [ -n "$resp" ]&&command -v jq >/dev/null 2>&1&&[ "$(printf '%s' "$resp"|jq -r '.status // ""' 2>/dev/null)" = "success" ];then
IFS='|' read -r ipapi[countrycode] ipapi[proxy] ipapi[server] ipapi[mobile] < <(printf '%s' "$resp"|jq -r '
def b: if . == true then "true" elif . == false then "false" else "" end;
[ ((.countryCode//"")|if test("^[A-Za-z]{2}$") then ascii_upcase else "" end), (.proxy|b), (.hosting|b), (.mobile|b) ] | join("|")
' 2>/dev/null)
fi
}
db_ipquery(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}IPQuery $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-8-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
ipquery=()
local qarg resp
qarg=$(_curl_query_arg)
resp=$(curl $qarg -sL --connect-timeout 3 -m 10 -H "User-Agent: $UA_Browser" "https://api.ipquery.io/${IP}" 2>/dev/null)
if [ -z "$resp" ]||! command -v jq >/dev/null 2>&1;then
return 0
fi
IFS='|' read -r ipquery[countrycode] ipquery[score] ipquery[proxy] ipquery[tor] ipquery[vpn] ipquery[server] ipquery[mobile] < <(printf '%s' "$resp"|jq -r '
if (.risk|type) != "object" then ""
else
  def b: if . == true then "true" elif . == false then "false" else "" end;
  [ ((.location.country_code//"")|if (type=="string" and test("^[A-Za-z]{2}$")) then ascii_upcase else "" end),
    ((.risk.risk_score//null)|if (type=="number" and .>=0 and .<=100) then (floor|tostring) else "" end),
    (.risk.is_proxy|b), (.risk.is_tor|b), (.risk.is_vpn|b), (.risk.is_datacenter|b), (.risk.is_mobile|b) ] | join("|")
end
' 2>/dev/null)
if [ "${ipquery[server]}" = "true" ];then
ipquery[usetype]="hosting"
ipquery[susetype]="${stype[hosting]}"
elif [ "${ipquery[mobile]}" = "true" ];then
ipquery[usetype]="mobile"
ipquery[susetype]="${stype[mobile]}"
elif [ "${ipquery[server]}" = "false" ];then
ipquery[usetype]="isp"
ipquery[susetype]="${stype[isp]}"
fi
if [[ "${ipquery[score]}" =~ ^[0-9]+$ ]];then
if [ "${ipquery[score]}" -lt 33 ];then
ipquery[risk]="${sscore[low]}"
elif [ "${ipquery[score]}" -lt 66 ];then
ipquery[risk]="${sscore[medium]}"
elif [ "${ipquery[score]}" -lt 90 ];then
ipquery[risk]="${sscore[high]}"
else
ipquery[risk]="${sscore[veryhigh]}"
fi
fi
}
db_ippure(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}IPPure $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-7-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
ippure=()
local fam=""
if [ -z "${usePROXY:-}" ];then
case "$1" in
4)fam="-4" ;;
6)fam="-6" ;;
esac
fi
local resp
resp=$(curl $CurlARG $fam -sL --connect-timeout 3 -m 10 -H "User-Agent: $UA_Browser" "https://my.ippure.com/v1/info" 2>/dev/null)
if [ -z "$resp" ]||! command -v jq >/dev/null 2>&1;then
return 0
fi
local _ret_ip _res _bc _fs
IFS='|' read -r _ret_ip ippure[countrycode] _fs _res _bc < <(printf '%s' "$resp"|jq -r '
if (.ip|type) != "string" then ""
else
  def b: if . == true then "true" elif . == false then "false" else "" end;
  [ (.ip|gsub("[|\r\n]";"")),
    ((.countryCode//"")|if (type=="string" and test("^[A-Za-z]{2}$")) then ascii_upcase else "" end),
    ((.fraudScore//null)|if (type=="number" and .>=0 and .<=100) then (floor|tostring) else "" end),
    (.isResidential|b), (.isBroadcast|b) ] | join("|")
end
' 2>/dev/null)
if [ -z "$_ret_ip" ];then
ippure=()
return 0
fi
if [ "$1" = "6" ];then
if [[ "$_ret_ip" != *:* ]]||[ "$(_expand_ipv6 "$_ret_ip")" != "$(_expand_ipv6 "$IP")" ];then
ippure=()
return 0
fi
elif [ "$_ret_ip" != "$IP" ];then
ippure=()
return 0
fi
if [ "$_res" = "true" ];then
ippure[usetype]="isp"
ippure[susetype]="${stype[isp]}"
elif [ "$_res" = "false" ];then
ippure[usetype]="hosting"
ippure[susetype]="${stype[hosting]}"
fi
[ -n "$_bc" ]&&ippure[broadcast]="$_bc"
# IPPure only scores IPv4 (IPv6 does not compute fraudScore)
if [ "$1" = "4" ]&&[[ "$_fs" =~ ^[0-9]+$ ]];then
ippure[score]="$_fs"
if [ "$_fs" -lt 30 ];then
ippure[risk]="${sscore[low]}"
elif [ "$_fs" -lt 70 ];then
ippure[risk]="${sscore[medium]}"
elif [ "$_fs" -lt 90 ];then
ippure[risk]="${sscore[high]}"
else
ippure[risk]="${sscore[veryhigh]}"
fi
fi
}
db_ip2location(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}IP2Location $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-12-${sinfo[ldatabase]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
ip2location=()
local fam=""
if [ -z "${usePROXY:-}" ];then
case "$1" in
4)fam="-4" ;;
6)fam="-6" ;;
esac
fi
local url="https://api.ip2location.io/?ip=${IP}"
[[ "${IP2LOCATION_API_KEY:-}" =~ ^[A-Za-z0-9_-]+$ ]]&&url="${url}&key=${IP2LOCATION_API_KEY}"
local RESPONSE
RESPONSE=$(printf 'url = "%s"\n' "$url"|curl $CurlARG $fam -sL --connect-timeout 3 -m 10 -H "User-Agent: $UA_Browser" -K - 2>/dev/null)
if [ -z "$RESPONSE" ]||! command -v jq >/dev/null 2>&1;then
return 0
fi
IFS='|' read -r ip2location[countrycode] ip2location[proxy] ip2location[tor] ip2location[vpn] ip2location[server] ip2location[abuser] ip2location[robot] < <(printf '%s' "$RESPONSE"|jq -r '
if (.country_code|type) != "string" or (.country_code|length) != 2 then ""
else
  def b: if . == true then "true" elif . == false then "false" else "" end;
  (.is_proxy|b) as $p0 |
  (.proxy.is_public_proxy|b) as $p1 |
  (.proxy.is_web_proxy|b) as $p2 |
  (if ($p0=="true" or $p1=="true" or $p2=="true") then "true" elif ($p0=="false") then "false" else "" end) as $px |
  (.proxy.is_web_crawler|b) as $r1 |
  (.proxy.is_scanner|b) as $r2 |
  (.proxy.is_botnet|b) as $r3 |
  (if ($r1=="true" or $r2=="true" or $r3=="true") then "true" elif ($r1=="false" and $r2=="false" and $r3=="false") then "false" else "" end) as $rb |
  [ (.country_code|ascii_upcase), $px, (.proxy.is_tor|b), (.proxy.is_vpn|b), (.proxy.is_data_center|b), (.proxy.is_spammer|b), $rb ] | join("|")
end
' 2>/dev/null)
}
db_proxycheck(){
local temp_info="$Font_Cyan$Font_B${sinfo[database]}${Font_I}ProxyCheck $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-11-${sinfo[ldatabase]:-17}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
proxycheck=()
local fam=""
if [ -z "${usePROXY:-}" ];then
case "$1" in
4)fam="-4" ;;
6)fam="-6" ;;
esac
fi
local url="https://proxycheck.io/v2/${IP}?vpn=3&asn=1&risk=1"
[[ "${PROXYCHECK_API_KEY:-}" =~ ^[A-Za-z0-9_-]+$ ]]&&url="${url}&key=${PROXYCHECK_API_KEY}"
local RESPONSE
RESPONSE=$(printf 'url = "%s"\n' "$url"|curl $CurlARG $fam -sL -m 10 -H "User-Agent: $UA_Browser" -K - 2>/dev/null)
if [ -z "$RESPONSE" ]||! command -v jq >/dev/null 2>&1;then
return 0
fi
IFS='|' read -r proxycheck[countrycode] proxycheck[score] proxycheck[proxy] proxycheck[tor] proxycheck[vpn] proxycheck[server] proxycheck[abuser] proxycheck[robot] proxycheck[usetype] < <(printf '%s' "$RESPONSE"|jq -r --arg ip "$IP" '
if (.status // "") != "ok" and (.status // "") != "warning" then ""
else
  (.[$ip] // ([to_entries[] | select(.key != "status" and .key != "message" and .key != "node" and .key != "query time" and (.value|type=="object")) | .value][0])) as $d |
  if ($d|type) != "object" then ""
  else
    (($d.isocode // "") | if (type=="string" and test("^[A-Za-z]{2}$")) then ascii_upcase else "" end) as $cc |
    (($d.risk // null) | if (type=="number" and . >= 0 and . <= 100) then (floor|tostring) elif (type=="string" and test("^[0-9]+$") and (tonumber <= 100)) then . else "" end) as $risk |
    (($d.type // "") | if type=="string" then ascii_downcase else "" end) as $tp |
    (($d.proxy // "") | if type=="string" then ascii_downcase else "" end) as $px |
    (($d.vpn // "") | if type=="string" then ascii_downcase else "" end) as $vp |
    (if $px == "yes" then "true" elif $px == "no" then "false" else "" end) as $f_px |
    (if $tp == "tor" then "true" elif ($px == "yes" or $px == "no" or $tp != "") then "false" else "" end) as $f_tor |
    (if ($vp == "yes" or $tp == "vpn") then "true" elif ($vp == "no" or $px == "yes" or $px == "no") then "false" else "" end) as $f_vpn |
    (if ($tp | test("hosting|datacenter|cloud")) then "true"
     elif ($tp | test("^(residential|wireless|business|education|government|isp)$")) then "false"
     else "" end) as $f_srv |
    (if ($tp | test("compromised")) then "true" else "" end) as $f_ab |
    (if ($tp | test("scraper|bot|crawler")) then "true" else "" end) as $f_rb |
    "\($cc)|\($risk)|\($f_px)|\($f_tor)|\($f_vpn)|\($f_srv)|\($f_ab)|\($f_rb)|\($tp)"
  end
end
' 2>/dev/null)
case "${proxycheck[usetype]}" in
residential|isp)proxycheck[susetype]="${stype[isp]}" ;;
wireless)proxycheck[susetype]="${stype[mobile]}" ;;
business)proxycheck[susetype]="${stype[business]}" ;;
education)proxycheck[susetype]="${stype[education]}" ;;
government)proxycheck[susetype]="${stype[government]}" ;;
*hosting*|*datacenter*|*cloud*|vpn|tor|*compromised*)proxycheck[susetype]="${stype[hosting]}" ;;
esac
if [[ "${proxycheck[score]}" =~ ^[0-9]+$ ]];then
if [ "${proxycheck[score]}" -lt 33 ];then
proxycheck[risk]="${sscore[low]}"
elif [ "${proxycheck[score]}" -lt 66 ];then
proxycheck[risk]="${sscore[medium]}"
elif [ "${proxycheck[score]}" -lt 90 ];then
proxycheck[risk]="${sscore[high]}"
else
proxycheck[risk]="${sscore[veryhigh]}"
fi
fi
}
function check_ip_valide(){
local IPPattern='^(\<([0-9]|[1-9][0-9]|1[0-9][0-9]|2[0-4][0-9]|25[0-5])\>\.){3}\<([0-9]|[1-9][0-9]|1[0-9][0-9]|2[0-4][0-9]|25[0-5])\>$'
IP="$1"
if [[ $IP =~ $IPPattern ]];then
return 0
else
return 1
fi
}
function calc_ip_net(){
sip="$1"
snetmask="$2"
check_ip_valide "$sip"
if [ $? -ne 0 ];then
echo ""
return 1
fi
local ipFIELD1=$(echo "$sip"|cut -d. -f1)
local ipFIELD2=$(echo "$sip"|cut -d. -f2)
local ipFIELD3=$(echo "$sip"|cut -d. -f3)
local ipFIELD4=$(echo "$sip"|cut -d. -f4)
local netmaskFIELD1=$(echo "$snetmask"|cut -d. -f1)
local netmaskFIELD2=$(echo "$snetmask"|cut -d. -f2)
local netmaskFIELD3=$(echo "$snetmask"|cut -d. -f3)
local netmaskFIELD4=$(echo "$snetmask"|cut -d. -f4)
local tmpret1=$((ipFIELD1&netmaskFIELD1))
local tmpret2=$((ipFIELD2&netmaskFIELD2))
local tmpret3=$((ipFIELD3&netmaskFIELD3))
local tmpret4=$((ipFIELD4&netmaskFIELD4))
echo "$tmpret1.$tmpret2.$tmpret3.$tmpret4"
}
function Check_DNS_IP(){
if [ "$1" != "${1#*[0-9].[0-9]}" ];then
if [ "$(calc_ip_net "$1" 255.0.0.0)" == "10.0.0.0" ];then
echo 0
elif [ "$(calc_ip_net "$1" 255.240.0.0)" == "172.16.0.0" ];then
echo 0
elif [ "$(calc_ip_net "$1" 255.255.0.0)" == "169.254.0.0" ];then
echo 0
elif [ "$(calc_ip_net "$1" 255.255.0.0)" == "192.168.0.0" ];then
echo 0
elif [ "$(calc_ip_net "$1" 255.254.0.0)" == "198.18.0.0" ];then
echo 0
elif [ -n "$2" ]&&[ "$(calc_ip_net "$1" 255.255.255.0)" == "$(calc_ip_net "$2" 255.255.255.0)" ];then
echo 0
else
echo 1
fi
elif [ "$1" != "${1#*[0-9a-fA-F]:*}" ];then
local low="${1,,}"
if [[ "$low" == fe8* || "$low" == fc* || "$low" == fd* || "$low" == ff* ]];then
echo 0
else
echo 1
fi
else
echo 1
fi
}
function Check_DNS_1(){
if [ -n "$usePROXY" ];then
echo 1
return
fi
local first_ip ns_ip
first_ip=$(dig +short +time=1 +tries=1 "$1" 2>/dev/null|grep -E '^[0-9a-fA-F:.]+$'|head -n 1)
if [ -z "$first_ip" ];then
echo 1
return
fi
ns_ip=$(awk '/^nameserver[[:space:]]+/{print $2; exit}' /etc/resolv.conf 2>/dev/null)
Check_DNS_IP "$first_ip" "$ns_ip"
}
function Check_DNS_2(){
if [ -n "$usePROXY" ];then
echo 1
return
fi
local loc_cnt pub_cnt
loc_cnt=$(dig +short +time=1 +tries=1 A "$1" 2>/dev/null|grep -cE '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$')
if [ "${loc_cnt:-0}" -ne 1 ];then
echo 1
return
fi
pub_cnt=$(dig +short +time=1 +tries=1 @1.1.1.1 A "$1" 2>/dev/null|grep -cE '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$')
if [ "${pub_cnt:-0}" -ge 3 ];then
echo 0
else
echo 1
fi
}
function Check_DNS_3(){
if [ -n "$usePROXY" ];then
echo 1
return
fi
local probe="test${RANDOM}${RANDOM}.$1"
local loc_ans pub_ans
loc_ans=$(dig +time=1 +tries=1 "$probe" 2>/dev/null|sed -n 's/.*ANSWER: \([0-9]*\).*/\1/p'|head -n 1)
if [ -z "$loc_ans" ]||[ "$loc_ans" = "0" ];then
echo 1
return
fi
pub_ans=$(dig +time=1 +tries=1 @1.1.1.1 "$probe" 2>/dev/null|sed -n 's/.*ANSWER: \([0-9]*\).*/\1/p'|head -n 1)
[ -z "$pub_ans" ]&&pub_ans=$(dig +time=1 +tries=1 @8.8.8.8 "$probe" 2>/dev/null|sed -n 's/.*ANSWER: \([0-9]*\).*/\1/p'|head -n 1)
if [ -z "$pub_ans" ]||[ "$pub_ans" != "0" ];then
echo 1
else
echo 0
fi
}
function Get_Unlock_Type(){
while [ $# -ne 0 ];do
if [ "$1" = "0" ];then
echo "${smedia[dns]}"
return
fi
shift
done
echo "${smedia[native]}"
}
_extract_tiktok_region(){
local r
r=$(grep -oE '"webapp\.app-context":\{[^}]*"region":"[A-Za-z]{2}"' <<<"$1"|head -n 1|sed -E 's/.*"region":"([A-Za-z]{2})".*/\1/')
[[ -z $r ]]&&r=$(grep -oE '"region":"[A-Z]{2}"' <<<"$1"|tail -n 1|sed -E 's/.*"region":"([A-Z]{2})".*/\1/')
printf '%s' "${r^^}"
}
function MediaUnlockTest_TikTok(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}TikTok $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-7-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
tiktok=()
local checkunlockurl="tiktok.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local raw rc http_code effective_url Ftmpresult FRegion="" saw_blocked=0 blocked_region=""
raw=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -m 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.tiktok.com/" 2>&1)
rc=$?
if [ "$rc" -ne 0 ]||[[ -z $raw || $raw == "curl"* ]];then
if [ "$1" = "6" ]&&{ [ "$rc" -eq 6 ]||[[ "$raw" == *"Could not resolve host"* ]]||[ -z "$(dig AAAA www.tiktok.com +short 2>/dev/null|grep -m1 ':')" ]; };then
tiktok[ustatus]="${smedia[v4only]}"
else
tiktok[ustatus]="${smedia[bad]}"
fi
tiktok[uregion]="${smedia[nodata]}"
tiktok[utype]="${smedia[nodata]}"
return
fi
effective_url=$(printf '%s' "$raw"|tail -n 1|tr -d '\r')
http_code=$(printf '%s' "$raw"|tail -n 2|head -n 1|tr -d '\r')
Ftmpresult=$(printf '%s' "$raw"|sed '$d'|sed '$d')
if [[ "$effective_url" == *"/hk/about"* ]]||[[ "$effective_url" == *"/hk/notfound"* ]]||grep -q "discontinued operating TikTok in Hong Kong" <<<"$Ftmpresult";then
saw_blocked=1
blocked_region="HK"
elif [[ "$effective_url" == *"/notfound"* ]]||[ "$http_code" = "451" ]||[ "$http_code" = "403" ];then
saw_blocked=1
else
FRegion=$(_extract_tiktok_region "$Ftmpresult")
fi
if [ -z "$FRegion" ]&&[ "$saw_blocked" -eq 0 ];then
raw=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -m 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.tiktok.com/explore" 2>&1)
rc=$?
if [ "$rc" -eq 0 ]&&[[ -n $raw && $raw != "curl"* ]];then
effective_url=$(printf '%s' "$raw"|tail -n 1|tr -d '\r')
http_code=$(printf '%s' "$raw"|tail -n 2|head -n 1|tr -d '\r')
Ftmpresult=$(printf '%s' "$raw"|sed '$d'|sed '$d')
if [[ "$effective_url" == *"/hk/about"* ]]||[[ "$effective_url" == *"/hk/notfound"* ]]||grep -q "discontinued operating TikTok in Hong Kong" <<<"$Ftmpresult";then
saw_blocked=1
blocked_region="HK"
elif [[ "$effective_url" == *"/notfound"* ]]||[ "$http_code" = "451" ]||[ "$http_code" = "403" ];then
saw_blocked=1
else
FRegion=$(_extract_tiktok_region "$Ftmpresult")
fi
fi
fi
if [ "$saw_blocked" -eq 1 ];then
tiktok[ustatus]="${smedia[no]}"
if [ -n "$blocked_region" ];then
tiktok[uregion]="  [$blocked_region]   "
else
tiktok[uregion]="${smedia[nodata]}"
fi
tiktok[utype]="${smedia[nodata]}"
return
fi
if [ -n "$FRegion" ];then
if [ "$FRegion" = "CN" ];then
tiktok[ustatus]="${smedia[cn]}"
tiktok[uregion]="  $Font_Red[CN]$Font_Green   "
tiktok[utype]="${smedia[nodata]}"
else
tiktok[ustatus]="${smedia[yes]}"
tiktok[uregion]="  [$FRegion]   "
tiktok[utype]="$resultunlocktype"
fi
return
fi
local STmpresult SRegion=""
STmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -m 10 --compressed -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8" -H "Accept-Language: en" "https://www.tiktok.com/" 2>/dev/null)
SRegion=$(_extract_tiktok_region "$STmpresult")
if [ -z "$SRegion" ];then
STmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -m 10 --compressed -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8" -H "Accept-Language: en" "https://www.tiktok.com/explore" 2>/dev/null)
SRegion=$(_extract_tiktok_region "$STmpresult")
fi
if [ -n "$SRegion" ];then
if [ "$SRegion" = "CN" ];then
tiktok[ustatus]="${smedia[cn]}"
tiktok[uregion]="  $Font_Red[CN]$Font_Green   "
tiktok[utype]="${smedia[nodata]}"
else
tiktok[ustatus]="${smedia[idc]}"
tiktok[uregion]="  [$SRegion]   "
tiktok[utype]="$resultunlocktype"
fi
return
else
tiktok[ustatus]="${smedia[bad]}"
tiktok[uregion]="${smedia[nodata]}"
tiktok[utype]="${smedia[nodata]}"
return
fi
}
function MediaUnlockTest_DisneyPlus(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Disney+ $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-8-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
disney=()
local checkunlockurl="disneyplus.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local PreAssertion rc
PreAssertion=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS --max-time 10 -X POST "https://disney.api.edge.bamgrid.com/devices" -H "authorization: Bearer ZGlzbmV5JmJyb3dzZXImMS4wLjA.Cu56AgSfBTDag5NiRA81oLHkDZfu5L3CKadnefEAY84" -H "content-type: application/json; charset=UTF-8" -d '{"deviceFamily":"browser","applicationRuntime":"chrome","deviceProfile":"windows","attributes":{}}' 2>&1)
rc=$?
if [ "$rc" -ne 0 ]||[[ -z $PreAssertion || $PreAssertion == "curl"* ]];then
if [ "$1" = "6" ]&&{ [ "$rc" -eq 6 ]||[[ "$PreAssertion" == *"Could not resolve host"* ]]||[ -z "$(dig AAAA disney.api.edge.bamgrid.com +short 2>/dev/null|grep -m1 ':')" ]; };then
disney[ustatus]="${smedia[v4only]}"
else
disney[ustatus]="${smedia[bad]}"
fi
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
if grep -q '403 ERROR' <<<"$PreAssertion";then
disney[ustatus]="${smedia[no]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
if ! printf '%s' "$PreAssertion"|jq . >/dev/null 2>&1;then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local assertion=$(printf '%s' "$PreAssertion"|jq -r '.assertion // empty')
if [ -z "$assertion" ];then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local disneycookie="grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange&latitude=0&longitude=0&platform=browser&subject_token=${assertion}&subject_token_type=urn%3Abamtech%3Aparams%3Aoauth%3Atoken-type%3Adevice"
local TokenContent
TokenContent=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS --max-time 10 -X POST "https://disney.api.edge.bamgrid.com/token" -H "authorization: Bearer ZGlzbmV5JmJyb3dzZXImMS4wLjA.Cu56AgSfBTDag5NiRA81oLHkDZfu5L3CKadnefEAY84" -H "content-type: application/x-www-form-urlencoded" -d "$disneycookie" 2>&1)
rc=$?
if [ "$rc" -ne 0 ]||[[ -z $TokenContent || $TokenContent == "curl"* ]];then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
if grep -q '403 ERROR' <<<"$TokenContent";then
disney[ustatus]="${smedia[no]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
if ! printf '%s' "$TokenContent"|jq . >/dev/null 2>&1;then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local isBanned=$(printf '%s' "$TokenContent"|jq -r 'select(.error_description == "forbidden-location") | .error_description')
if [ -n "$isBanned" ];then
disney[ustatus]="${smedia[no]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local refreshToken=$(printf '%s' "$TokenContent"|jq -r '.refresh_token // empty')
if [ -z "$refreshToken" ];then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local disneycontent
disneycontent=$(jq -cn --arg rt "$refreshToken" '{"query":"mutation refreshToken($input: RefreshTokenInput!) {\n            refreshToken(refreshToken: $input) {\n                activeSession {\n                    sessionId\n                }\n            }\n        }","variables":{"input":{"refreshToken":$rt}}}')
local tmpresult
tmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -X POST -sSL --max-time 10 "https://disney.api.edge.bamgrid.com/graph/v1/device/graphql" -H "authorization: ZGlzbmV5JmJyb3dzZXImMS4wLjA.Cu56AgSfBTDag5NiRA81oLHkDZfu5L3CKadnefEAY84" -H "content-type: application/json" -d "$disneycontent" 2>&1)
if ! printf '%s' "$tmpresult"|jq . >/dev/null 2>&1;then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local previewcheck=$(curl $CurlARG -$1 -s -o /dev/null -L --max-time 10 -w '%{url_effective}\n' "https://disneyplus.com"|grep preview)
local isUnavailable=$(printf '%s' "$previewcheck"|grep 'unavailable')
local region=$(printf '%s' "$tmpresult"|jq -r '.extensions.sdk.session.location.countryCode // empty')
local inSupportedLocation=$(printf '%s' "$tmpresult"|jq -r 'if .extensions.sdk.session.inSupportedLocation == null then empty else (.extensions.sdk.session.inSupportedLocation|tostring) end')
region="${region^^}"
if ! [[ "$region" =~ ^[A-Z]{2}$ ]];then
region=""
fi
if [ "$region" = "CN" ];then
disney[ustatus]="${smedia[cn]}"
disney[uregion]="  $Font_Red[CN]$Font_Green   "
disney[utype]="${smedia[nodata]}"
return
elif [ "$region" = "JP" ];then
disney[ustatus]="${smedia[yes]}"
disney[uregion]="  [JP]   "
disney[utype]="$resultunlocktype"
return
elif [ -n "$region" ]&&[ "$inSupportedLocation" = "false" ]&&[ -z "$isUnavailable" ];then
disney[ustatus]="${smedia[pending]}"
disney[uregion]="  [$region]   "
disney[utype]="$resultunlocktype"
return
elif [ -n "$region" ]&&[ -n "$isUnavailable" ];then
disney[ustatus]="${smedia[no]}"
disney[uregion]="  [$region]   "
disney[utype]="${smedia[nodata]}"
return
elif [ -n "$region" ]&&[ "$inSupportedLocation" = "true" ];then
disney[ustatus]="${smedia[yes]}"
disney[uregion]="  [$region]   "
disney[utype]="$resultunlocktype"
return
elif [ -z "$region" ];then
disney[ustatus]="${smedia[no]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
else
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
}
function MediaUnlockTest_Netflix(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Netflix $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-8-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
netflix=()
local result1=$(Check_DNS_1 "www.netflix.com")
local result2=$(Check_DNS_2 "www.netflix.com")
local result3=$(Check_DNS_3 "netflix.com")
local resultunlocktype=$(Get_Unlock_Type $result1 $result2 $result3)
local resp1 resp2 code1 code2 body1 body2 region="" unavail1=0 unavail2=0
resp1=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sL -X GET --max-time 10 --tlsv1.3 --write-out '\n%{http_code}' "https://www.netflix.com/title/81280792" 2>/dev/null)
resp2=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sL -X GET --max-time 10 --tlsv1.3 --write-out '\n%{http_code}' "https://www.netflix.com/title/70143836" 2>/dev/null)
code1=$(printf '%s' "$resp1"|tail -n 1|tr -d '\r')
body1=$(printf '%s' "$resp1"|sed '$d')
code2=$(printf '%s' "$resp2"|tail -n 1|tr -d '\r')
body2=$(printf '%s' "$resp2"|sed '$d')
if [ -z "$code1" ]||[ "$code1" = "000" ]||[ -z "$code2" ]||[ "$code2" = "000" ];then
netflix[ustatus]="${smedia[bad]}"
netflix[uregion]="${smedia[nodata]}"
netflix[utype]="${smedia[nodata]}"
return
fi
if [ "$code1" = "403" ]&&[ "$code2" = "403" ];then
netflix[ustatus]="${smedia[no]}"
netflix[uregion]="${smedia[nodata]}"
netflix[utype]="${smedia[nodata]}"
return
fi
region=$(printf '%s' "$body1"|sed -n 's/.*"id":"\([^"]*\)".*"countryName":"[^"]*".*/\1/p'|head -n1)
[[ -z $region ]]&&region=$(printf '%s' "$body2"|sed -n 's/.*"id":"\([^"]*\)".*"countryName":"[^"]*".*/\1/p'|head -n1)
[[ -z $region ]]&&region=$(grep -oE '"requestCountry":\{"id":"[A-Za-z]{2}"' <<<"$body1"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
[[ -z $region ]]&&region=$(grep -oE '"requestCountry":\{"id":"[A-Za-z]{2}"' <<<"$body2"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
local reg_cell="${smedia[nodata]}"
if [[ "$region" =~ ^[A-Za-z]{2}$ ]];then
region="${region^^}"
if [ "$region" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
else
reg_cell="  [$region]   "
fi
fi
if [ "$code1" = "404" ]||grep -q 'Oh no!' <<<"$body1";then
unavail1=1
fi
if [ "$code2" = "404" ]||grep -q 'Oh no!' <<<"$body2";then
unavail2=1
fi
if [ "$unavail1" -eq 1 ]&&[ "$unavail2" -eq 1 ];then
netflix[ustatus]="${smedia[org]}"
netflix[uregion]="$reg_cell"
netflix[utype]="$resultunlocktype"
return
fi
if { [ "$code1" = "200" ]&&[ "$unavail1" -eq 0 ]; }||{ [ "$code2" = "200" ]&&[ "$unavail2" -eq 0 ]; };then
netflix[ustatus]="${smedia[yes]}"
netflix[uregion]="$reg_cell"
netflix[utype]="$resultunlocktype"
return
fi
netflix[ustatus]="${smedia[bad]}"
netflix[uregion]="${smedia[nodata]}"
netflix[utype]="${smedia[nodata]}"
}
function MediaUnlockTest_YouTube_Premium(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Youtube $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-8-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
youtube=()
local checkunlockurl="www.youtube.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local tmpresult rc
tmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" --max-time 10 -sSL -H "Accept-Language: en" -b "CONSENT=YES+cb" "https://www.youtube.com/premium" 2>&1)
rc=$?
if [ "$rc" -ne 0 ]||[[ -z $tmpresult || $tmpresult == "curl"* ]];then
youtube[ustatus]="${smedia[bad]}"
youtube[uregion]="${smedia[nodata]}"
youtube[utype]="${smedia[nodata]}"
return
fi
if grep -q 'www.google.cn' <<<"$tmpresult";then
youtube[ustatus]="${smedia[cn]}"
youtube[uregion]="  $Font_Red[CN]$Font_Green   "
youtube[utype]="${smedia[nodata]}"
return
fi
if grep -qiE 'sorry/index|g-recaptcha|unusual traffic' <<<"$tmpresult";then
youtube[ustatus]="${smedia[limited]}"
youtube[uregion]="${smedia[nodata]}"
youtube[utype]="${smedia[nodata]}"
return
fi
local region
region=$(grep -oE '"contentRegion":"[A-Za-z]{2}"' <<<"$tmpresult"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
[[ -z $region ]]&&region=$(grep -oE '"INNERTUBE_CONTEXT_GL":"[A-Za-z]{2}"' <<<"$tmpresult"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
[[ -z $region ]]&&region=$(grep -oE '"countryCode":"[A-Za-z]{2}"' <<<"$tmpresult"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
region="${region^^}"
if [ "$region" = "CN" ];then
youtube[ustatus]="${smedia[cn]}"
youtube[uregion]="  $Font_Red[CN]$Font_Green   "
youtube[utype]="${smedia[nodata]}"
return
fi
local reg_cell="${smedia[nodata]}"
if [[ "$region" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$region]   "
fi
if grep -q 'Premium is not available in your country' <<<"$tmpresult";then
youtube[ustatus]="${smedia[noprem]}"
youtube[uregion]="$reg_cell"
youtube[utype]="${smedia[nodata]}"
return
elif grep -qE 'ad-free|premiumPurchaseButton|manageSubscriptionButton' <<<"$tmpresult";then
youtube[ustatus]="${smedia[yes]}"
youtube[uregion]="$reg_cell"
youtube[utype]="$resultunlocktype"
return
else
youtube[ustatus]="${smedia[bad]}"
youtube[uregion]="${smedia[nodata]}"
youtube[utype]="${smedia[nodata]}"
fi
}
function MediaUnlockTest_PrimeVideo_Region(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Amazon $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-7-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
amazon=()
local checkunlockurl="www.primevideo.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local tmpresult rc
tmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL --max-time 10 "https://www.primevideo.com" 2>&1)
rc=$?
if [ "$rc" -ne 0 ]||[[ -z $tmpresult || $tmpresult == "curl"* ]];then
if [ "$1" = "6" ]&&{ [ "$rc" -eq 6 ]||[[ "$tmpresult" == *"Could not resolve host"* ]]||[ -z "$(dig AAAA www.primevideo.com +short 2>/dev/null|grep -m1 ':')" ]; };then
amazon[ustatus]="${smedia[v4only]}"
else
amazon[ustatus]="${smedia[bad]}"
fi
amazon[uregion]="${smedia[nodata]}"
amazon[utype]="${smedia[nodata]}"
return
fi
if grep -q 'api-services-support@amazon.com' <<<"$tmpresult";then
amazon[ustatus]="${smedia[no]}"
amazon[uregion]="${smedia[nodata]}"
amazon[utype]="${smedia[nodata]}"
return
fi
local result=$(printf '%s' "$tmpresult"|grep -o -E '"currentTerritory":[[:space:]]*"[A-Za-z]{2}"'|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
result="${result^^}"
if [ "$result" = "CN" ];then
amazon[ustatus]="${smedia[cn]}"
amazon[uregion]="  $Font_Red[CN]$Font_Green   "
amazon[utype]="${smedia[nodata]}"
return
elif [[ "$result" =~ ^(CU|IR|KP|SY)$ ]]||grep -qE '"isServiceRestricted"[[:space:]]*:[[:space:]]*true' <<<"$tmpresult";then
amazon[ustatus]="${smedia[no]}"
if [[ "$result" =~ ^[A-Z]{2}$ ]];then
amazon[uregion]="  [$result]   "
else
amazon[uregion]="${smedia[nodata]}"
fi
amazon[utype]="${smedia[nodata]}"
return
elif [[ "$result" =~ ^[A-Z]{2}$ ]];then
amazon[ustatus]="${smedia[yes]}"
amazon[uregion]="  [$result]   "
amazon[utype]="$resultunlocktype"
return
else
amazon[ustatus]="${smedia[no]}"
amazon[uregion]="${smedia[nodata]}"
amazon[utype]="${smedia[nodata]}"
return
fi
}
function MediaUnlockTest_Reddit(){
local temp_info="$Font_Cyan$Font_B${sinfo[social]}${Font_I}Reddit $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-7-${sinfo[lsocial]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
reddit=()
local checkunlockurl="reddit.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result2=$(Check_DNS_2 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result2)
local resp http_code="" html="" region=""
local resolve_opt=""
if [ "$1" = "6" ]&&[ -z "$usePROXY" ];then
local dual_ipv6
dual_ipv6=$(dig AAAA +time=2 +tries=1 reddit.com +short 2>/dev/null|grep -m1 ':')
[[ -z $dual_ipv6 ]]&&dual_ipv6=$(dig AAAA +time=2 +tries=1 dualstack.reddit.map.fastly.net +short 2>/dev/null|grep -m1 ':')
if [ -n "$dual_ipv6" ];then
resolve_opt="--resolve www.reddit.com:443:[$dual_ipv6]"
else
reddit[ustatus]="${smedia[bad]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
return
fi
fi
resp=$(curl $CurlARG -$1 -sL --http2 --tlsv1.3 --tls-max 1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 $resolve_opt --write-out '\n%{http_code}' "https://www.reddit.com/svc/shreddit/reddit-chat" 2>/dev/null)
http_code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
if [ -z "$http_code" ]||[ "$http_code" = "000" ];then
resp=$(curl $CurlARG -$1 -sL --http2 --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 $resolve_opt --write-out '\n%{http_code}' "https://www.reddit.com/svc/shreddit/reddit-chat" 2>/dev/null)
http_code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
fi
if [ "$http_code" = "200" ];then
if grep -qiE "blocked by network security|Whoa there, pardner" <<<"$html";then
http_code="403"
else
region=$(grep -oE 'country="[^"]+"' <<<"$html"|sed -n 's/^country="\([^"]*\)"$/\1/p'|grep -m1 .)
fi
fi
case "$http_code" in
000|"")reddit[ustatus]="${smedia[bad]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
;;
403|451)reddit[ustatus]="${smedia[no]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
;;
429)reddit[ustatus]="${smedia[limited]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
;;
200)reddit[ustatus]="${smedia[yes]}"
if [[ "$region" =~ ^[A-Za-z]{2}$ ]];then
region="${region^^}"
if [ "$region" = "CN" ];then
reddit[uregion]="  $Font_Red[CN]$Font_Green   "
else
reddit[uregion]="  [$region]   "
fi
else
reddit[uregion]="${smedia[nodata]}"
fi
reddit[utype]="$resultunlocktype"
;;
*)reddit[ustatus]="${smedia[bad]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
esac
}
function MediaUnlockTest_InstagramAudio(){
local temp_info="$Font_Cyan$Font_B${sinfo[social]}${Font_I}IGAudio $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-8-${sinfo[lsocial]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
instagram_audio=()
local checkunlockurl="www.instagram.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local sc pk resp rc http_code html mute="" region="" post_region="" effective_url
local found=0
local saw_blocked=0
local -a ig_posts=("DgYNo9lBlfi:4042040655068157922" "DgdXP7MBPFz:4043490289862898035")
local item
for item in "${ig_posts[@]}";do
sc="${item%%:*}"
resp=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.instagram.com/p/${sc}/" 2>/dev/null)
rc=$?
if [ "$rc" -ne 0 ]||[ -z "$resp" ];then
continue
fi
effective_url=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
http_code=$(printf '%s' "$resp"|tail -n 2|head -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d'|sed '$d')
if grep -qE "executeChallenge|Temporarily Blocked" <<<"$html";then
continue
fi
if [ "$http_code" = "403" ]||[ "$http_code" = "451" ];then
saw_blocked=1
break
fi
if [[ "$effective_url" == *"/accounts/login"* ]]||[[ "$effective_url" == *"/challenge"* ]]||[ "$http_code" = "429" ];then
continue
fi
if [ "$http_code" = "200" ];then
post_region=$(grep -oE '"PolarisSiteData",\[\],\{"country_code":"[A-Z]{2}"' <<<"$html"|head -n 1|sed -E 's/.*"country_code":"([A-Z]{2})"/\1/')
mute=$(grep -oE '"music_consumption_info":\{[^}]*"should_mute_audio":(true|false)' <<<"$html"|head -n 1|sed -E 's/.*"should_mute_audio":(true|false).*/\1/')
if [ "$mute" = "false" ]||[ "$mute" = "true" ];then
[ -n "$post_region" ]&&region="$post_region"
found=1
break
fi
[ -z "$region" ]&&[ -n "$post_region" ]&&region="$post_region"
fi
done
if [ "$found" -eq 0 ]&&[ "$saw_blocked" -eq 0 ];then
local cj home_resp home_rc home_code home_url home_html lsd csrf gql_resp gql_rc gql_code gql_body
_init_work_root && cj=$(mktemp "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || cj=$(mktemp)
home_resp=$(curl $CurlARG -$1 -sL --tlsv1.3 -c "$cj" --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.instagram.com/" 2>/dev/null)
home_rc=$?
if [ "$home_rc" -eq 0 ]&&[ -n "$home_resp" ];then
home_url=$(printf '%s' "$home_resp"|tail -n 1|tr -d '\r')
home_code=$(printf '%s' "$home_resp"|tail -n 2|head -n 1|tr -d '\r')
home_html=$(printf '%s' "$home_resp"|sed '$d'|sed '$d')
if [ "$home_code" = "200" ]&&[[ "$home_url" != *"/accounts/login"* ]]&&[[ "$home_url" != *"/challenge"* ]]&&! grep -qE "executeChallenge|Temporarily Blocked" <<<"$home_html";then
if [ -z "$region" ];then
region=$(grep -oE '"PolarisSiteData",\[\],\{"country_code":"[A-Z]{2}"' <<<"$home_html"|head -n 1|sed -E 's/.*"country_code":"([A-Z]{2})"/\1/')
fi
lsd=$(grep -oE '"LSD",\[\],\{"token":"[^"]+"' <<<"$home_html"|head -n 1|sed -E 's/.*"token":"([^"]+)"/\1/')
if [ -n "$lsd" ];then
for item in "${ig_posts[@]}";do
sc="${item%%:*}"
pk="${item##*:}"
curl $CurlARG -$1 -s --tlsv1.3 -b "$cj" -c "$cj" --user-agent "$UA_Browser" -H 'Accept: */*' -H 'X-IG-App-ID: 936619743392459' -H 'X-ASBD-ID: 129477' -H 'X-IG-WWW-Claim: 0' -H 'Origin: https://www.instagram.com' -H "Referer: https://www.instagram.com/p/${sc}/" --max-time 10 "https://www.instagram.com/api/v1/web/get_ruling_for_content/?content_type=MEDIA&target_id=${pk}" >/dev/null 2>&1
csrf=$(awk '$6=="csrftoken"{print $7}' "$cj"|tail -n 1)
gql_resp=$(curl $CurlARG -$1 -s --tlsv1.3 -X POST -b "$cj" --user-agent "$UA_Browser" -H 'Accept: */*' -H 'Content-Type: application/x-www-form-urlencoded' -H 'X-IG-App-ID: 936619743392459' -H 'X-ASBD-ID: 129477' -H 'X-IG-WWW-Claim: 0' -H 'X-FB-Friendly-Name: PolarisLoggedOutDesktopWWWPostRootContentQuery' -H "X-CSRFToken: ${csrf}" -H "X-FB-LSD: ${lsd}" -H 'X-Requested-With: XMLHttpRequest' -H 'Origin: https://www.instagram.com' -H "Referer: https://www.instagram.com/p/${sc}/" -H 'Sec-Fetch-Site: same-origin' -H 'Sec-Fetch-Mode: cors' -H 'Sec-Fetch-Dest: empty' --data-urlencode "lsd=${lsd}" --data-urlencode 'fb_api_caller_class=RelayModern' --data-urlencode 'fb_api_req_friendly_name=PolarisLoggedOutDesktopWWWPostRootContentQuery' --data-urlencode 'server_timestamps=true' --data-urlencode "variables={\"media_id\":\"${pk}\"}" --data-urlencode 'doc_id=27130156389949648' --compressed --max-time 10 --write-out '\n%{http_code}' "https://www.instagram.com/api/graphql" 2>/dev/null)
gql_rc=$?
[ "$gql_rc" -ne 0 ]&&continue
gql_code=$(printf '%s' "$gql_resp"|tail -n 1|tr -d '\r')
gql_body=$(printf '%s' "$gql_resp"|sed '$d')
[ "$gql_code" != "200" ]&&continue
mute=$(grep -oE '"music_consumption_info":\{[^}]*"should_mute_audio":(true|false)' <<<"$gql_body"|head -n 1|sed -E 's/.*"should_mute_audio":(true|false).*/\1/')
if [ "$mute" = "false" ]||[ "$mute" = "true" ];then
found=1
break
fi
done
fi
fi
fi
rm -f "$cj"
fi
local reg_cell="${smedia[nodata]}"
if [ "$region" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$region" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$region]   "
fi
if [ "$found" -eq 1 ];then
if [ "$region" = "CN" ];then
instagram_audio[ustatus]="${smedia[cn]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
elif [ "$mute" = "false" ];then
instagram_audio[ustatus]="${smedia[yes]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="$resultunlocktype"
else
instagram_audio[ustatus]="${smedia[no]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
fi
elif [ "$saw_blocked" -eq 1 ];then
if [ "$region" = "CN" ];then
instagram_audio[ustatus]="${smedia[cn]}"
else
instagram_audio[ustatus]="${smedia[no]}"
fi
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
else
instagram_audio[ustatus]="${smedia[bad]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
fi
}
_has_ipv6_aaaa(){
[ -n "${usePROXY:-}" ]&&return 0
local host="$1" rec=""
if command -v dig >/dev/null 2>&1;then
rec=$(dig +short +time=2 +tries=1 AAAA "$host" 2>/dev/null|awk '/:/ && !/\./ {print; exit}')
elif command -v getent >/dev/null 2>&1;then
rec=$(getent ahostsv6 "$host" 2>/dev/null|awk '$1 ~ /:/ && $1 !~ /\./ {print $1; exit}')
fi
[ -n "$rec" ]
}
function MediaUnlockTest_Meta(){
local temp_info="$Font_Cyan$Font_B${sinfo[social]}${Font_I}Meta $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-5-${sinfo[lsocial]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
meta=()
if [ "$1" = "6" ]&&! _has_ipv6_aaaa "www.meta.ai"&&! _has_ipv6_aaaa "www.meta.com";then
meta[ustatus]="${smedia[v4only]}"
meta[uregion]="${smedia[nodata]}"
meta[utype]="${smedia[nodata]}"
return
fi
local checkunlockurl="www.meta.ai"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local legal_hdr legal_rc legal_code="" legal_loc="" legal_cc=""
local ai_resp ai_rc ai_code="" ai_body="" ai_allowed="" ai_geo_blocked=0 ai_chal=0
local resp rc http_code effective_url html biz_cc=""
local saw_blocked=0
# 1. Primary CN-redirect probe: Meta legal jurisdiction redirect (no -L, no Accept-Language bias)
legal_hdr=$(curl $CurlARG -$1 -s -D - -o /dev/null --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --max-time 10 "https://www.meta.com/legal/" 2>/dev/null)
legal_rc=$?
if [ "$legal_rc" -eq 0 ]&&[ -n "$legal_hdr" ];then
legal_code=$(printf '%s' "$legal_hdr"|awk 'BEGIN{c=""} /^HTTP\//{c=$2} END{print c}'|tr -d '\r')
legal_loc=$(printf '%s' "$legal_hdr"|grep -i '^[[:space:]]*location:'|tail -n 1|sed -E 's/\r$//; s/^[[:space:]]*[Ll][Oo][Cc][Aa][Tt][Ii][Oo][Nn]:[[:space:]]*//; s/[[:space:]]*$//')
if [[ "$legal_code" =~ ^(301|302|307|308)$ ]];then
local legal_path=""
if [[ "$legal_loc" =~ ^https?://(www\.)?meta\.com(/.*)$ ]];then
legal_path="${BASH_REMATCH[2]}"
elif [[ "$legal_loc" == /* ]];then
legal_path="$legal_loc"
fi
if [[ "$legal_path" =~ ^/[A-Za-z]{2}-([A-Za-z]{2})(/|$) ]];then
legal_cc="${BASH_REMATCH[1]^^}"
elif [[ "$legal_path" =~ ^/([A-Za-z]{2})(/|$) ]];then
local _seg="${BASH_REMATCH[1]^^}"
case "$_seg" in
EN|ZH|JA|KO|HE|EL|HI|DA|NB)legal_cc="" ;;
*)legal_cc="$_seg" ;;
esac
fi
[ "$legal_cc" = "UK" ]&&legal_cc="GB"
fi
if [ "$legal_code" = "403" ]||[ "$legal_code" = "451" ];then
saw_blocked=1
fi
fi
if [ "$legal_cc" = "CN" ];then
meta[ustatus]="${smedia[cn]}"
meta[uregion]="  $Font_Red[CN]$Font_Green   "
meta[utype]="${smedia[nodata]}"
return
fi
# 2. Direct Meta AI availability check (Twitterbot SSR; never trust tosRegion like "RO"/"EU" as ISO-2)
ai_resp=$(curl $CurlARG -$1 -sSL --tlsv1.3 -A "Twitterbot/1.0" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 --write-out '\n%{http_code}' "https://www.meta.ai/" 2>/dev/null)
ai_rc=$?
if [ "$ai_rc" -eq 0 ]&&[ -n "$ai_resp" ];then
ai_code=$(printf '%s' "$ai_resp"|tail -n 1|tr -d '\r')
ai_body=$(printf '%s' "$ai_resp"|sed '$d')
if grep -qE "executeChallenge|Temporarily Blocked" <<<"$ai_body";then
ai_code=""
ai_chal=1
elif [ -n "$ai_body" ];then
ai_allowed=$(printf '%s\n' "$ai_body"|awk '{ if (match($0, /\\?"isAllowed\\?"[[:space:]]*:[[:space:]]*(true|false)/)) { s=substr($0,RSTART,RLENGTH); sub(/.*:/,"",s); gsub(/[[:space:]]+/,"",s); print s; exit } }')
if grep -qiE 'AbraGeoBlockedErrorRoot|not yet available in your country' <<<"$ai_body";then
ai_geo_blocked=1
fi
fi
fi
# 3. Region cross-check: Facebook Business -> WhatsApp -> Instagram PolarisSiteData
resp=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.facebook.com/business/" 2>/dev/null)
rc=$?
if [ "$rc" -eq 0 ]&&[ -n "$resp" ];then
effective_url=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
http_code=$(printf '%s' "$resp"|tail -n 2|head -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d'|sed '$d')
if ! grep -qE "executeChallenge|Temporarily Blocked" <<<"$html";then
if [ "$http_code" = "403" ]||[ "$http_code" = "451" ];then
saw_blocked=1
elif [ "$http_code" = "200" ]&&[[ "$effective_url" != *"/login"* ]]&&[[ "$effective_url" != *"/checkpoint"* ]];then
biz_cc=$(grep -oE '"country"[[:space:]]*:[[:space:]]*"[A-Za-z]{2}"[[:space:]]*,[[:space:]]*"salesRegion"' <<<"$html"|head -n 1|sed -E 's/.*"country"[[:space:]]*:[[:space:]]*"([A-Za-z]{2})".*/\1/')
biz_cc="${biz_cc^^}"
fi
fi
fi
if [ -z "$biz_cc" ]&&[ "$saw_blocked" -eq 0 ];then
local resp2 rc2 code2 url2 html2
resp2=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.whatsapp.com/" 2>/dev/null)
rc2=$?
if [ "$rc2" -eq 0 ]&&[ -n "$resp2" ];then
url2=$(printf '%s' "$resp2"|tail -n 1|tr -d '\r')
code2=$(printf '%s' "$resp2"|tail -n 2|head -n 1|tr -d '\r')
html2=$(printf '%s' "$resp2"|sed '$d'|sed '$d')
if ! grep -qE "executeChallenge|Temporarily Blocked" <<<"$html2";then
if [ "$code2" = "403" ]||[ "$code2" = "451" ];then
saw_blocked=1
elif [ "$code2" = "200" ]&&[[ "$url2" != *"/login"* ]]&&[[ "$url2" != *"/checkpoint"* ]];then
biz_cc=$(grep -oE '"?ipCountry"?[[:space:]]*:[[:space:]]*"[A-Za-z]{2}"' <<<"$html2"|head -n 1|sed -E 's/.*ipCountry"?[[:space:]]*:[[:space:]]*"([A-Za-z]{2})".*/\1/')
biz_cc="${biz_cc^^}"
fi
fi
fi
fi
if [ -z "$biz_cc" ];then
local ig_h
ig_h=$(curl $CurlARG -$1 -sSL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 8 "https://www.instagram.com/" 2>/dev/null)
if [ -n "$ig_h" ];then
biz_cc=$(grep -oE '"PolarisSiteData",\[\],\{"country_code":"[A-Z]{2}"' <<<"$ig_h"|head -n 1|sed -E 's/.*"country_code":"([A-Z]{2})"/\1/')
fi
fi
local region="${biz_cc:-$legal_cc}"
local reg_cell="${smedia[nodata]}"
if [ "$region" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$region" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$region]   "
fi
if [ "$legal_cc" = "CN" ]||[ "$biz_cc" = "CN" ];then
meta[ustatus]="${smedia[cn]}"
meta[uregion]="  $Font_Red[CN]$Font_Green   "
meta[utype]="${smedia[nodata]}"
elif [ "$ai_allowed" = "false" ]||[ "$ai_geo_blocked" -eq 1 ]||[ "$ai_code" = "451" ];then
meta[ustatus]="${smedia[no]}"
meta[uregion]="$reg_cell"
meta[utype]="${smedia[nodata]}"
elif [ "$ai_allowed" = "true" ];then
meta[ustatus]="${smedia[yes]}"
meta[uregion]="$reg_cell"
meta[utype]="$resultunlocktype"
elif [ "$ai_chal" -eq 1 ];then
if [[ "$region" =~ ^[A-Z]{2}$ ]];then
meta[ustatus]="${smedia[captcha]}"
meta[uregion]="$reg_cell"
else
meta[ustatus]="${smedia[bad]}"
meta[uregion]="${smedia[nodata]}"
fi
meta[utype]="${smedia[nodata]}"
elif [ "$ai_code" = "429" ];then
meta[ustatus]="${smedia[limited]}"
meta[uregion]="$reg_cell"
meta[utype]="${smedia[nodata]}"
elif [[ "$region" =~ ^[A-Z]{2}$ ]];then
meta[ustatus]="${smedia[yes]}"
meta[uregion]="$reg_cell"
meta[utype]="$resultunlocktype"
elif [ "$saw_blocked" -eq 1 ]||[ "$ai_code" = "403" ];then
meta[ustatus]="${smedia[no]}"
meta[uregion]="$reg_cell"
meta[utype]="${smedia[nodata]}"
else
meta[ustatus]="${smedia[bad]}"
meta[uregion]="${smedia[nodata]}"
meta[utype]="${smedia[nodata]}"
fi
}
function MediaUnlockTest_Spotify(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Spotify $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-8-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
spotify=()
local checkunlockurl="spclient.wg.spotify.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 "spotify.com")
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local resp http_code body status_code region is_launched
resp=$(curl $CurlARG -$1 -sL --max-time 10 "https://spclient.wg.spotify.com/signup/public/v1/account?validate=1" -H "Accept-Language: en" -H "Cache-Control: no-cache" --user-agent "$UA_Browser" --write-out '\n%{http_code}' 2>/dev/null)
http_code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
body=$(printf '%s' "$resp"|sed '$d')
if [ -z "$http_code" ]||[ "$http_code" = "000" ];then
spotify[ustatus]="${smedia[bad]}"
spotify[uregion]="${smedia[nodata]}"
spotify[utype]="${smedia[nodata]}"
return
fi
if [ "$http_code" = "403" ]||[ "$http_code" = "451" ];then
spotify[ustatus]="${smedia[no]}"
spotify[uregion]="${smedia[nodata]}"
spotify[utype]="${smedia[nodata]}"
return
fi
status_code=$(grep -oE '"status"[[:space:]]*:[[:space:]]*[0-9]+' <<<"$body"|head -n 1|grep -oE '[0-9]+')
region=$(grep -oE '"country"[[:space:]]*:[[:space:]]*"[A-Za-z]{2}"' <<<"$body"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
is_launched=$(grep -oE '"is_country_launched"[[:space:]]*:[[:space:]]*(true|false)' <<<"$body"|head -n 1|grep -oE '(true|false)')
region="${region^^}"
if [ "$status_code" = "320" ]||[ "$status_code" = "120" ];then
spotify[ustatus]="${smedia[no]}"
spotify[uregion]="${smedia[nodata]}"
spotify[utype]="${smedia[nodata]}"
elif [ "$region" = "CN" ];then
spotify[ustatus]="${smedia[cn]}"
spotify[uregion]="  $Font_Red[CN]$Font_Green   "
spotify[utype]="${smedia[nodata]}"
elif [ "$is_launched" = "false" ];then
spotify[ustatus]="${smedia[no]}"
if [[ "$region" =~ ^[A-Z]{2}$ ]];then
spotify[uregion]="  [$region]   "
else
spotify[uregion]="${smedia[nodata]}"
fi
spotify[utype]="${smedia[nodata]}"
elif [ "$is_launched" = "true" ]&&[[ "$region" =~ ^[A-Z]{2}$ ]];then
spotify[ustatus]="${smedia[yes]}"
spotify[uregion]="  [$region]   "
spotify[utype]="$resultunlocktype"
else
spotify[ustatus]="${smedia[bad]}"
spotify[uregion]="${smedia[nodata]}"
spotify[utype]="${smedia[nodata]}"
fi
}
function OpenAITest(){
local temp_info="$Font_Cyan$Font_B${sinfo[ai]}${Font_I}ChatGPT $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-8-${sinfo[lai]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
chatgpt=()
local checkunlockurl="chatgpt.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result2=$(Check_DNS_2 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
checkunlockurl="ios.chat.openai.com"
local result4=$(Check_DNS_1 $checkunlockurl)
local result5=$(Check_DNS_2 $checkunlockurl)
local result6=$(Check_DNS_3 $checkunlockurl)
checkunlockurl="api.openai.com"
local result7=$(Check_DNS_1 $checkunlockurl)
local result8=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result2 $result3 $result4 $result5 $result6 $result7 $result8)
local tmpresult1=$(curl $CurlARG -$1 -sS --max-time 10 'https://api.openai.com/compliance/cookie_requirements' -H 'authority: api.openai.com' -H 'accept: */*' -H 'accept-language: en-US,en;q=0.9' -H 'authorization: Bearer null' -H 'content-type: application/json' -H 'origin: https://platform.openai.com' -H 'referer: https://platform.openai.com/' --user-agent "$UA_Browser" 2>&1)
local tmpresult2=$(curl $CurlARG -$1 -sS --max-time 10 'https://ios.chat.openai.com/' -H 'authority: ios.chat.openai.com' -H 'accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'accept-language: en-US,en;q=0.9' --user-agent "$UA_Browser" 2>&1)
local r1="" r2=""
grep -qiE 'unsupported_country|not available in your country' <<<"$tmpresult1"&&r1="1"
grep -qiE 'VPN|unsupported_country|disallowed_isp' <<<"$tmpresult2"&&r2="1"
if [ -n "$r1" ];then
local code
code=$(curl $CurlARG -$1 -o /dev/null -sS --max-time 10 'https://chatgpt.com/favicon.ico' -H 'authority: chatgpt.com' -H 'origin: https://chatgpt.com' -H 'referer: https://chatgpt.com/' --user-agent "$UA_Browser" -w "%{http_code}" 2>/dev/null|tr -d '\r')
[ "$code" = "200" ]&&r1=""
fi
local countryCode
countryCode=$(curl $CurlARG -$1 --max-time 10 -sS "https://chatgpt.com/cdn-cgi/trace" 2>/dev/null|grep "loc="|awk -F= '{print $2}'|tr -d '\r')
countryCode="${countryCode^^}"
local reg_cell="${smedia[nodata]}"
if [ "$countryCode" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$countryCode" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$countryCode]   "
fi
if [ -z "$r2" ]&&[ -z "$r1" ]&&[[ -n $tmpresult1 && $tmpresult1 != "curl"* ]]&&[[ -n $tmpresult2 && $tmpresult2 != "curl"* ]];then
if [ "$countryCode" = "CN" ];then
chatgpt[ustatus]="${smedia[cn]}"
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="${smedia[nodata]}"
else
chatgpt[ustatus]="${smedia[yes]}"
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="$resultunlocktype"
fi
elif [ -n "$r1" ];then
if [ "$countryCode" = "CN" ];then
chatgpt[ustatus]="${smedia[cn]}"
else
chatgpt[ustatus]="${smedia[no]}"
fi
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="${smedia[nodata]}"
elif [ -z "$r1" ]&&[ -n "$r2" ]&&[[ -n $tmpresult1 && $tmpresult1 != "curl"* ]];then
chatgpt[ustatus]="${smedia[web]}"
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="$resultunlocktype"
elif [[ -z $tmpresult1 || $tmpresult1 == "curl"* ]]&&[ -n "$r2" ];then
if [ "$countryCode" = "CN" ];then
chatgpt[ustatus]="${smedia[cn]}"
else
chatgpt[ustatus]="${smedia[no]}"
fi
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="${smedia[nodata]}"
elif [[ $1 -eq 6 ]]&&[ -z "$r2" ]&&[[ -n $tmpresult2 && $tmpresult2 != "curl"* ]];then
if [ "$countryCode" = "CN" ];then
chatgpt[ustatus]="${smedia[cn]}"
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="${smedia[nodata]}"
else
chatgpt[ustatus]="${smedia[yes]}"
chatgpt[uregion]="$reg_cell"
chatgpt[utype]="$resultunlocktype"
fi
else
chatgpt[ustatus]="${smedia[bad]}"
chatgpt[uregion]="${smedia[nodata]}"
chatgpt[utype]="${smedia[nodata]}"
fi
}
function ClaudeTest(){
local temp_info="$Font_Cyan$Font_B${sinfo[ai]}${Font_I}Claude $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-7-${sinfo[lai]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
claude=()
if [ "$1" = "6" ]&&! _has_ipv6_aaaa "api.anthropic.com"&&! _has_ipv6_aaaa "claude.ai";then
claude[ustatus]="${smedia[v4only]}"
claude[uregion]="${smedia[nodata]}"
claude[utype]="${smedia[nodata]}"
return
fi
local result1=$(Check_DNS_1 "claude.ai")
local result2=$(Check_DNS_3 "claude.ai")
local result3=$(Check_DNS_1 "api.anthropic.com")
local result4=$(Check_DNS_3 "api.anthropic.com")
local resultunlocktype=$(Get_Unlock_Type $result1 $result2 $result3 $result4)
local hdr_f="" api_resp="" api_rc=0 api_code="" api_body="" cf_chal=0 web_url="" cc=""
_init_work_root && hdr_f=$(mktemp "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || hdr_f=$(mktemp)
api_resp=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS -D "$hdr_f" --max-time 8 -w '\n%{http_code}' "https://api.anthropic.com/v1/models" 2>/dev/null) || api_rc=$?
if [ -s "$hdr_f" ]&&grep -qi '^cf-mitigated:[[:space:]]*challenge' "$hdr_f";then cf_chal=1; fi
rm -f "$hdr_f"
if [ "$api_rc" -ne 0 ];then
if [ "$1" = "6" ]&&[ "$api_rc" -eq 6 ];then
claude[ustatus]="${smedia[v4only]}"
else
claude[ustatus]="${smedia[bad]}"
fi
claude[uregion]="${smedia[nodata]}"
claude[utype]="${smedia[nodata]}"
return
fi
api_code=$(printf '%s' "$api_resp"|tail -n 1|tr -d '\r')
api_body=$(printf '%s' "$api_resp"|sed '$d')
web_url=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -o /dev/null --max-time 8 -w '%{url_effective}' "https://claude.ai/" 2>/dev/null||true)
cc=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS --max-time 6 "https://claude.ai/cdn-cgi/trace" 2>/dev/null|awk -F= '/^loc=/{gsub(/\r/,"",$2); print toupper($2); exit}')
local reg_cell="${smedia[nodata]}"
if [ "$cc" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$cc" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$cc]   "
fi
if [ "$cc" = "CN" ];then
claude[ustatus]="${smedia[cn]}"
claude[uregion]="  $Font_Red[CN]$Font_Green   "
claude[utype]="${smedia[nodata]}"
elif [[ "$web_url" == *"app-unavailable-in-region"* ]]||[[ "$cc" =~ ^(HK|MO|RU|BY|IR|KP|SY|CU)$ ]];then
claude[ustatus]="${smedia[no]}"
claude[uregion]="$reg_cell"
claude[utype]="${smedia[nodata]}"
elif [ "$cf_chal" -eq 1 ];then
claude[ustatus]="${smedia[captcha]}"
claude[uregion]="$reg_cell"
claude[utype]="${smedia[nodata]}"
elif [ "$api_code" = "403" ]||[ "$api_code" = "451" ];then
claude[ustatus]="${smedia[no]}"
claude[uregion]="$reg_cell"
claude[utype]="${smedia[nodata]}"
elif [[ "$api_code" =~ ^(200|400|401|405)$ ]];then
claude[ustatus]="${smedia[yes]}"
claude[uregion]="$reg_cell"
claude[utype]="$resultunlocktype"
elif [ "$api_code" = "429" ];then
claude[ustatus]="${smedia[limited]}"
claude[uregion]="$reg_cell"
claude[utype]="${smedia[nodata]}"
else
claude[ustatus]="${smedia[bad]}"
claude[uregion]="${smedia[nodata]}"
claude[utype]="${smedia[nodata]}"
fi
}
function GeminiTest(){
local temp_info="$Font_Cyan$Font_B${sinfo[ai]}${Font_I}Gemini $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-7-${sinfo[lai]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
gemini=()
if [ "$1" = "6" ]&&! _has_ipv6_aaaa "gemini.google.com";then
gemini[ustatus]="${smedia[v4only]}"
gemini[uregion]="${smedia[nodata]}"
gemini[utype]="${smedia[nodata]}"
return
fi
local checkunlockurl="gemini.google.com"
local result1=$(Check_DNS_1 "$checkunlockurl")
local result3=$(Check_DNS_3 "$checkunlockurl")
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local gcookie="CONSENT=YES+cb.20220301-11-p0.en+FX+700"
local page_resp="" page_rc=0 page_code="" final_url="" page_body="" rpc_resp=""
local geo_text="" iso3_code="" cc=""
page_resp=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL --max-time 10 -H "Accept-Language: en-US,en;q=0.9" -b "$gcookie" -w '\n%{http_code}\n%{url_effective}' "https://gemini.google.com/app?hl=en" 2>/dev/null) || page_rc=$?
if [ "$page_rc" -ne 0 ];then
if [ "$1" = "6" ]&&[ "$page_rc" -eq 6 ];then
gemini[ustatus]="${smedia[v4only]}"
else
gemini[ustatus]="${smedia[bad]}"
fi
gemini[uregion]="${smedia[nodata]}"
gemini[utype]="${smedia[nodata]}"
return
fi
rpc_resp=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS --max-time 10 -H "Accept-Language: en-US,en;q=0.9" -b "$gcookie" --data-urlencode 'f.req=[[["K4WWud","[[0],[\"en-US\"]]",null,"generic"]]]' "https://gemini.google.com/_/BardChatUi/data/batchexecute?rpcids=K4WWud&hl=en" 2>/dev/null||true)
if [ -n "$page_resp" ];then
final_url=$(printf '%s' "$page_resp"|tail -n 1|tr -d '\r')
page_code=$(printf '%s' "$page_resp"|tail -n 2|head -n 1|tr -d '\r')
page_body=$(printf '%s' "$page_resp"|sed '$d'|sed '$d')
iso3_code=$(printf '%s\n' "$page_body"|awk '{ if (match($0, /,2,1,200,"[A-Z][A-Z][A-Z]"/)) { print substr($0, RSTART+10, 3); exit } }')
fi
if [ -n "$rpc_resp" ];then
local rpc_line
rpc_line=$(printf '%s\n' "$rpc_resp"|grep -m 1 '"K4WWud"'||true)
if [ -n "$rpc_line" ];then
if command -v jq >/dev/null 2>&1;then
geo_text=$(printf '%s' "$rpc_line"|jq -r '.[] | select(.[0]=="wrb.fr" and .[1]=="K4WWud") | .[2] | fromjson | .[0][0] // empty' 2>/dev/null|head -n 1||true)
fi
[ -z "$geo_text" ]&&geo_text=$(printf '%s\n' "$rpc_line"|sed -n 's/.*\[\[\\"\([^\\"]*\)\\",\\"SWML_DESCRIPTION.*/\1/p'|head -n 1||true)
fi
fi
[ -n "$geo_text" ]&&cc=$(_iso2_from_name "$geo_text")
[ -z "$cc" ]&&[ -n "$iso3_code" ]&&cc=$(_iso2_from_code3 "$iso3_code")
cc="${cc^^}"
local reg_cell="${smedia[nodata]}"
if [ "$cc" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$cc" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$cc]   "
fi
if [ "$cc" = "CN" ]||[[ "$final_url" == *"google.cn"* ]];then
gemini[ustatus]="${smedia[cn]}"
gemini[uregion]="  $Font_Red[CN]$Font_Green   "
gemini[utype]="${smedia[nodata]}"
elif [[ "$final_url" == *"google.com/sorry"* ]]||[[ "$rpc_resp" == *"google.com/sorry"* ]]||[ "$page_code" = "429" ];then
gemini[ustatus]="${smedia[captcha]}"
gemini[uregion]="$reg_cell"
gemini[utype]="${smedia[nodata]}"
elif [[ "$final_url" =~ (/faq|unavailable|support\.google\.com) ]]||[ "$page_code" = "403" ]||[ "$page_code" = "451" ]||[[ "$cc" =~ ^(HK|MO|RU|BY|IR|KP|SY|CU)$ ]];then
gemini[ustatus]="${smedia[no]}"
gemini[uregion]="$reg_cell"
gemini[utype]="${smedia[nodata]}"
elif [ "$page_code" = "200" ]&&{ [ -n "$geo_text" ]||[ -n "$cc" ]||grep -qiE 'BardChatUi|gemini\.google\.com|WIZ_global_data' <<<"$page_body"; };then
gemini[ustatus]="${smedia[yes]}"
gemini[uregion]="$reg_cell"
gemini[utype]="$resultunlocktype"
else
gemini[ustatus]="${smedia[bad]}"
gemini[uregion]="${smedia[nodata]}"
gemini[utype]="${smedia[nodata]}"
fi
}
function GrokTest(){
local temp_info="$Font_Cyan$Font_B${sinfo[ai]}${Font_I}Grok $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-5-${sinfo[lai]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
grok=()
if [ "$1" = "6" ]&&! _has_ipv6_aaaa "api.x.ai";then
grok[ustatus]="${smedia[v4only]}"
grok[uregion]="${smedia[nodata]}"
grok[utype]="${smedia[nodata]}"
return
fi
local result1=$(Check_DNS_1 "grok.com")
local result2=$(Check_DNS_3 "grok.com")
local result3=$(Check_DNS_1 "api.x.ai")
local result4=$(Check_DNS_3 "api.x.ai")
local resultunlocktype=$(Get_Unlock_Type $result1 $result2 $result3 $result4)
local hdr_f="" http_code="" api_rc=0 cf_chal=0 cc=""
_init_work_root && hdr_f=$(mktemp "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || hdr_f=$(mktemp)
http_code=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS -D "$hdr_f" -o /dev/null --max-time 8 -w '%{http_code}' "https://api.x.ai/v1/models" 2>/dev/null) || api_rc=$?
if [ -s "$hdr_f" ]&&grep -qi '^cf-mitigated:[[:space:]]*challenge' "$hdr_f";then cf_chal=1; fi
rm -f "$hdr_f"
if [ "$api_rc" -ne 0 ];then
if [ "$1" = "6" ]&&[ "$api_rc" -eq 6 ];then
grok[ustatus]="${smedia[v4only]}"
else
grok[ustatus]="${smedia[bad]}"
fi
grok[uregion]="${smedia[nodata]}"
grok[utype]="${smedia[nodata]}"
return
fi
http_code="${http_code//$'\r'/}"
cc=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS --max-time 6 "https://grok.com/cdn-cgi/trace" 2>/dev/null|awk -F= '/^loc=/{gsub(/\r/,"",$2); print toupper($2); exit}')
local reg_cell="${smedia[nodata]}"
if [ "$cc" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$cc" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$cc]   "
fi
if [ -z "$http_code" ]||[ "$http_code" = "000" ];then
grok[ustatus]="${smedia[bad]}"
grok[uregion]="${smedia[nodata]}"
grok[utype]="${smedia[nodata]}"
elif [ "$cc" = "CN" ];then
grok[ustatus]="${smedia[cn]}"
grok[uregion]="  $Font_Red[CN]$Font_Green   "
grok[utype]="${smedia[nodata]}"
elif [ "$cf_chal" -eq 1 ];then
grok[ustatus]="${smedia[captcha]}"
grok[uregion]="$reg_cell"
grok[utype]="${smedia[nodata]}"
elif [[ "$cc" =~ ^(RU|BY|IR|KP|SY|CU)$ ]]||[ "$http_code" = "403" ]||[ "$http_code" = "451" ];then
grok[ustatus]="${smedia[no]}"
grok[uregion]="$reg_cell"
grok[utype]="${smedia[nodata]}"
elif [[ "$http_code" =~ ^(200|400|401)$ ]];then
grok[ustatus]="${smedia[yes]}"
grok[uregion]="$reg_cell"
grok[utype]="$resultunlocktype"
elif [ "$http_code" = "429" ];then
grok[ustatus]="${smedia[limited]}"
grok[uregion]="$reg_cell"
grok[utype]="${smedia[nodata]}"
else
grok[ustatus]="${smedia[bad]}"
grok[uregion]="${smedia[nodata]}"
grok[utype]="${smedia[nodata]}"
fi
}
function WebTest_Wikipedia(){
local temp_info="$Font_Cyan$Font_B${sinfo[social]}${Font_I}Wiki $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-5-${sinfo[lsocial]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
wikipedia=()
if [ "$1" = "6" ]&&! _has_ipv6_aaaa "zh.wikipedia.org";then
wikipedia[ustatus]="${smedia[v4only]}"
wikipedia[uregion]="${smedia[nodata]}"
wikipedia[utype]="${smedia[nodata]}"
return
fi
local checkunlockurl="zh.wikipedia.org"
local result1=$(Check_DNS_1 "$checkunlockurl")
local result3=$(Check_DNS_3 "$checkunlockurl")
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local hdr_f="" resp="" rc=0 code="" body="" reg=""
_init_work_root && hdr_f=$(mktemp "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || hdr_f=$(mktemp)
resp=$(curl $CurlARG -$1 -sSL --max-time 10 -A "IPQuality/1.0 (https://github.com/mihomoQ/IPQuality)" -D "$hdr_f" -w '\n%{http_code}' "https://zh.wikipedia.org/w/api.php?action=query&meta=userinfo&uiprop=blockinfo&format=json" 2>/dev/null) || rc=$?
if [ -s "$hdr_f" ];then
reg=$(grep -i '^set-cookie:' "$hdr_f" 2>/dev/null|grep -ioE 'GeoIP=[A-Za-z]{2}([:;]|$)'|tail -n 1|cut -d= -f2|cut -c1-2|tr '[:lower:]' '[:upper:]')
[ "$reg" = "XX" ]&&reg=""
fi
rm -f "$hdr_f"
if [ "$rc" -ne 0 ];then
if [ "$1" = "6" ]&&[ "$rc" -eq 6 ];then
wikipedia[ustatus]="${smedia[v4only]}"
else
wikipedia[ustatus]="${smedia[bad]}"
fi
wikipedia[uregion]="${smedia[nodata]}"
wikipedia[utype]="${smedia[nodata]}"
return
fi
code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
body=$(printf '%s' "$resp"|sed '$d')
local reg_cell="${smedia[nodata]}"
if [ "$reg" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
elif [[ "$reg" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$reg]   "
fi
if [ "$code" = "403" ]||[ "$code" = "451" ];then
wikipedia[ustatus]="${smedia[no]}"
wikipedia[uregion]="$reg_cell"
wikipedia[utype]="${smedia[nodata]}"
elif [ "$code" = "429" ];then
wikipedia[ustatus]="${smedia[limited]}"
wikipedia[uregion]="$reg_cell"
wikipedia[utype]="${smedia[nodata]}"
elif [ "$code" = "200" ]&&{ { command -v jq >/dev/null 2>&1&&printf '%s' "$body"|jq -e '.query.userinfo | type == "object"' >/dev/null 2>&1; }||{ ! command -v jq >/dev/null 2>&1&&grep -q '"userinfo"' <<<"$body"; }; };then
local has_block=0
if command -v jq >/dev/null 2>&1;then
printf '%s' "$body"|jq -e '.query.userinfo | (.blockid != null or .blockedby != null)' >/dev/null 2>&1&&has_block=1
else
grep -qE '"blockid"|"blockedby"' <<<"$body"&&has_block=1
fi
if [ "$has_block" -eq 1 ];then
wikipedia[ustatus]="${smedia[readonly]}"
wikipedia[uregion]="$reg_cell"
wikipedia[utype]="$resultunlocktype"
else
wikipedia[ustatus]="${smedia[yes]}"
wikipedia[uregion]="$reg_cell"
wikipedia[utype]="$resultunlocktype"
fi
else
wikipedia[ustatus]="${smedia[bad]}"
wikipedia[uregion]="${smedia[nodata]}"
wikipedia[utype]="${smedia[nodata]}"
fi
}
_probe_smtp_mx(){
local mx="$1" ver="$2" use_curl_smtp="$3"
local fam=""
if [ -z "$usePROXY" ];then
case "$ver" in
4)fam="-4" ;;
6)fam="-6" ;;
esac
fi
if [ "$use_curl_smtp" = "1" ];then
local out rej_code
out=$(curl $CurlARG $fam -v --connect-timeout 4 --max-time 6 -X NOOP "smtp://${mx}:25/ipquality.local" 2>&1)
rej_code=$(grep -oE '^< (421|450|451|452|550|551|552|553|554)[ -]' <<<"$out"|head -n 1|awk '{print $2}')
if [ -n "$rej_code" ];then
printf 'reject|%s\n' "$rej_code"
return 0
fi
if grep -qE '^< 250[ -]' <<<"$out";then
printf 'ok|250\n'
return 0
fi
if grep -qE '^< 220[ -]' <<<"$out"&&! grep -qE '^< [45][0-9]{2}[ -]' <<<"$out";then
printf 'ok|220\n'
return 0
fi
printf 'fail|000\n'
return 0
fi
if [ -n "$usePROXY" ];then
printf 'fail|000\n'
return 0
fi
local to_bin=""
command -v timeout >/dev/null 2>&1&&to_bin="timeout"
[ -z "$to_bin" ]&&command -v gtimeout >/dev/null 2>&1&&to_bin="gtimeout"
if [ -z "$to_bin" ];then
printf 'fail|000\n'
return 0
fi
local dev_res
dev_res=$("$to_bin" 5 bash -c '
exec 3<>"/dev/tcp/$1/25" 2>/dev/null || exit 1
code=""
while IFS= read -r -t 4 line <&3;do
  line=$(printf "%s" "$line"|tr -d "\r")
  code="${line:0:3}"
  [ "${line:3:1}" != "-" ]&&break
done
if [[ "$code" =~ ^(421|450|451|452|550|551|552|553|554)$ ]];then
  printf "reject|%s\n" "$code"; exec 3>&-; exit 0
fi
[ "$code" != "220" ]&&{ exec 3>&-; exit 1; }
printf "EHLO ipquality.local\r\n" >&3
ecode=""
while IFS= read -r -t 4 line <&3;do
  line=$(printf "%s" "$line"|tr -d "\r")
  ecode="${line:0:3}"
  [ "${line:3:1}" != "-" ]&&break
done
printf "QUIT\r\n" >&3 2>/dev/null
exec 3>&-
if [[ "$ecode" =~ ^(421|450|451|452|550|551|552|553|554)$ ]];then
  printf "reject|%s\n" "$ecode"
elif [ "$ecode" = "250" ];then
  printf "ok|250\n"
else
  printf "ok|220\n"
fi
' _ "$mx" 2>/dev/null)
if [ -n "$dev_res" ];then
printf '%s\n' "$dev_res"
else
printf 'fail|000\n'
fi
}
check_email_service(){
local service="$1" ver="${2:-4}" use_curl_smtp="${3:-1}"
local domain=""
case "$service" in
"Gmail")domain="gmail.com";;
"Outlook")domain="outlook.com";;
"Yahoo")domain="yahoo.com";;
"Apple")domain="me.com";;
"QQ")domain="qq.com";;
"GMX")domain="gmx.com";;
"163")domain="163.com";;
"Proton")domain="proton.me";;
"Fastmail")domain="fastmail.com";;
"Zoho")domain="zoho.com";;
"Yandex")domain="yandex.ru";;
*)return 0 ;;
esac
local -a mx_hosts=()
local mx_h
while IFS= read -r mx_h;do
[ -n "$mx_h" ]&&mx_hosts+=("$mx_h")
done < <(dig +short +time=2 +tries=1 MX "$domain" 2>/dev/null|sort -n|awk '{sub(/\.$/,"",$2); if($2!="" && $2!=".") print $2}'|head -n 2)
local state="fail" code="000" res
for mx_h in "${mx_hosts[@]}";do
res=$(_probe_smtp_mx "$mx_h" "$ver" "$use_curl_smtp")
state="${res%%|*}"
code="${res#*|}"
if [ "$state" = "ok" ]||[ "$state" = "reject" ];then
break
fi
done
case "$state" in
ok)
smail[$service]="${Font_Black}+${Font_Suffix}${Back_Green}${Font_White}${Font_B}${service}${Font_Suffix}"
smailstatus[$service]="true"
smaildetail[$service]="ok"
smail[remote]=1
smail[local]=1
;;
reject)
smail[$service]="${Font_Black}!${Font_Suffix}${Back_Yellow}${Font_White}${Font_B}${service}${Font_Suffix}"
smailstatus[$service]="false"
smaildetail[$service]="rejected"
smail[remote]=1
smail[local]=1
;;
*)
smail[$service]="${Font_Black}-${Font_Suffix}${Back_Red}${Font_White}${Font_B}${service}${Font_Suffix}"
smailstatus[$service]="false"
smaildetail[$service]="unreachable"
;;
esac
}
check_mail(){
local ver="${1:-4}"
smail[local]=0
smail[remote]=0
smail[proxy_skip]=0
smail[skipped]=0
if [ -n "$xproxy" ]&&[[ "${xproxy,,}" =~ ^https?:// ]];then
smail[proxy_skip]=1
local svc
for svc in "${services[@]}";do
smailstatus[$svc]="null"
smaildetail[$svc]="skipped"
done
return 0
fi
local use_curl_smtp=0
curl -V 2>/dev/null|grep -qiE '^Protocols:.*\bsmtp\b'&&use_curl_smtp=1
_init_work_root || return 0
local tmpd
tmpd=$(mktemp -d "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || return 0
local svc
for svc in "${services[@]}";do
(
check_email_service "$svc" "$ver" "$use_curl_smtp"
printf '%s|%s\n' "${smaildetail[$svc]:-unreachable}" "${smailstatus[$svc]:-false}" >"$tmpd/${svc}.res"
) &
done
wait
local det st
for svc in "${services[@]}";do
det="unreachable"
st="false"
if [ -s "$tmpd/${svc}.res" ];then
IFS='|' read -r det st <"$tmpd/${svc}.res"
fi
smaildetail[$svc]="$det"
smailstatus[$svc]="$st"
case "$det" in
ok)
smail[$svc]="${Font_Black}+${Font_Suffix}${Back_Green}${Font_White}${Font_B}${svc}${Font_Suffix}"
smail[remote]=1
smail[local]=1
;;
rejected)
smail[$svc]="${Font_Black}!${Font_Suffix}${Back_Yellow}${Font_White}${Font_B}${svc}${Font_Suffix}"
smail[remote]=1
smail[local]=1
;;
*)
smail[$svc]="${Font_Black}-${Font_Suffix}${Back_Red}${Font_White}${Font_B}${svc}${Font_Suffix}"
;;
esac
done
rm -rf "$tmpd"
}
_dnsbl_classify(){
local dig_out="$1" dig_rc="$2" zone="$3" is_sh="${4:-0}"
if [ "$dig_rc" -ne 0 ]||[ -z "$dig_out" ];then
printf 'Skip|%s\n' "$zone"
return 0
fi
local status ans
status=$(awk '/status:/{for(i=1;i<=NF;i++) if($i=="status:"){gsub(/,/,"",$(i+1)); print $(i+1); exit}}' <<<"$dig_out")
case "$status" in
NXDOMAIN)
printf 'Clean|%s\n' "$zone"
;;
NOERROR)
ans=$(awk 'toupper($4)=="A"{print $5}' <<<"$dig_out")
if [ -z "$ans" ];then
printf 'Skip|%s\n' "$zone"
elif grep -qE '^127\.255\.255\.' <<<"$ans";then
printf 'Skip|%s\n' "$zone"
elif ! grep -qE '^127\.' <<<"$ans";then
printf 'Skip|%s\n' "$zone"
elif [ "$zone" != "bl.0spam.org" ]&&grep -qE '^127\.0\.0\.1$' <<<"$ans"&&! grep -qvE '^127\.0\.0\.1$' <<<"$ans";then
printf 'Skip|%s\n' "$zone"
elif [ "$is_sh" = "1" ];then
local tags="" bl=0
grep -qE '^127\.0\.0\.2$' <<<"$ans"&&{ tags="${tags:+${tags}/}SBL"; bl=1; }
grep -qE '^127\.0\.0\.3$' <<<"$ans"&&{ tags="${tags:+${tags}/}CSS"; bl=1; }
grep -qE '^127\.0\.0\.[4-7]$' <<<"$ans"&&{ tags="${tags:+${tags}/}XBL"; bl=1; }
grep -qE '^127\.0\.0\.9$' <<<"$ans"&&{ tags="${tags:+${tags}/}DROP"; bl=1; }
grep -qE '^127\.0\.0\.(10|11)$' <<<"$ans"&&tags="${tags:+${tags}/}PBL"
local lbl="$zone"
[ -n "$tags" ]&&lbl="${zone}(${tags})"
if [ "$bl" -eq 1 ];then
printf 'Blacklisted|%s\n' "$lbl"
else
printf 'Marked|%s\n' "$lbl"
fi
elif [ "$zone" = "bl.0spam.org" ];then
if grep -qE '^127\.0\.0\.([1-9]|1[0-9])$' <<<"$ans";then
printf 'Blacklisted|%s\n' "$zone"
else
printf 'Marked|%s\n' "$zone"
fi
elif [ "$zone" = "dnsbl.spfbl.net" ]||[ "$zone" = "bl.suomispam.net" ];then
if grep -qE '^127\.0\.0\.2$' <<<"$ans";then
printf 'Blacklisted|%s\n' "$zone"
else
printf 'Marked|%s\n' "$zone"
fi
elif grep -qE '^127\.0\.0\.([2-7]|38|43)$' <<<"$ans";then
printf 'Blacklisted|%s\n' "$zone"
else
printf 'Marked|%s\n' "$zone"
fi
;;
*)
printf 'Skip|%s\n' "$zone"
;;
esac
}
_dnsbl_check_one(){
local rev="$1" zone="$2"
local out rc
out=$(dig +noall +comments +answer +time=2 +tries=2 "${rev}.${zone}" A 2>/dev/null)
rc=$?
_dnsbl_classify "$out" "$rc" "$zone" 0
}
_rev_ipv6(){
local exp hex
exp=$(_expand_ipv6 "$1")
hex="${exp//:/}"
[[ "$hex" =~ ^[0-9a-f]{32}$ ]]||return 1
local i out=""
for ((i=31; i>=0; i--));do
out+="${out:+.}${hex:$i:1}"
done
printf '%s' "$out"
}
_dnsbl_check_spamhaus(){
local rev="$1" ver="${2:-4}" zone="zen.spamhaus.org"
local ns out rc res fam="-4" test_rev="2.0.0.127"
if [ "$ver" = "6" ];then
fam="-6"
test_rev="2.0.0.0.0.0.f.7.f.f.f.f.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0"
fi
ns=$(dig +short +time=2 +tries=1 NS "$zone" 2>/dev/null|awk '/^[A-Za-z0-9.-]+\.?$/{sub(/\.$/,""); print; exit}')
[ -z "$ns" ]&&ns="a.gns.spamhaus.org"
out=$(dig $fam +noall +comments +answer +time=2 +tries=2 "@${ns}" "${rev}.${zone}" A 2>/dev/null)
rc=$?
res=$(_dnsbl_classify "$out" "$rc" "$zone" 1)
if [[ "$res" == Skip* ]];then
out=$(dig +noall +comments +answer +time=2 +tries=2 "@${ns}" "${rev}.${zone}" A 2>/dev/null)
rc=$?
res=$(_dnsbl_classify "$out" "$rc" "$zone" 1)
fi
if [[ "$res" == Skip* ]];then
out=$(dig +noall +comments +answer +time=2 +tries=2 "${rev}.${zone}" A 2>/dev/null)
rc=$?
res=$(_dnsbl_classify "$out" "$rc" "$zone" 1)
if [[ "$res" == Clean* ]];then
local probe
probe=$(dig +short +time=2 +tries=1 "${test_rev}.${zone}" A 2>/dev/null)
grep -qE '^127\.0\.0\.' <<<"$probe"||res="Skip|${zone}"
fi
fi
printf '%s\n' "$res"
}
check_dnsbl_parallel(){
local ip_to_check="$1"
smail[t]=0
smail[c]=0
smail[m]=0
smail[b]=0
smail[bl_hits]=""
smail[mk_hits]=""
local rev="" ver=4
local -a rbl_zones=()
if [[ "$ip_to_check" =~ ^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$ ]];then
rev="${BASH_REMATCH[4]}.${BASH_REMATCH[3]}.${BASH_REMATCH[2]}.${BASH_REMATCH[1]}"
ver=4
rbl_zones=(
  "b.barracudacentral.org"
  "bl.spamcop.net"
  "dnsbl-1.uceprotect.net"
  "dnsbl-2.uceprotect.net"
  "dnsbl-3.uceprotect.net"
  "psbl.surriel.com"
  "z.mailspike.net"
  "dnsbl.dronebl.org"
  "truncate.gbudb.net"
  "all.s5h.net"
  "bl.0spam.org"
  "bl.blocklist.de"
  "bl.nordspam.com"
  "spam.dnsbl.anonmails.de"
  "ips.backscatterer.org"
  "bl.suomispam.net"
  "spamsources.fabel.dk"
  "rbl.interserver.net"
  "rbl.blockedservers.com"
  "torexit.dan.me.uk"
  "singular.ttk.pte.hu"
  "dnsbl.justspam.org"
  "spam.spamrats.com"
  "dyna.spamrats.com"
  "noptr.spamrats.com"
  "auth.spamrats.com"
  "dnsbl.kempt.net"
  "bl.scientificspam.net"
  "korea.services.net"
  "bl.spameatingmonkey.net"
  "backscatter.spameatingmonkey.net"
  "dnsbl.zapbl.net"
  "bsb.spamlookup.net"
  "dnsblchile.org"
  "mail-abuse.blacklist.jippg.org"
  "rbl.abuse.ro"
  "rbl.schulte.org"
  "spam.pedantic.org"
  "spambot.bls.digibase.ca"
  "bad.virusfree.cz"
  "bip.virusfree.cz"
  "bl.nosolicitado.org"
  "bl.virtuallifebrasil.com.br"
  "blackholes.alphanet.ch"
  "dnsbl.spfbl.net"
  "dnsbl.threatint.zone"
  "light.dnsbl.brukalai.lt"
  "netblockbl.spamgrouper.to"
  "rbl.metunet.com"
  "rblproxy.clientnshosting.net"
)
elif [[ "$ip_to_check" == *:* ]];then
rev=$(_rev_ipv6 "$ip_to_check") || return 0
ver=6
rbl_zones=(
  "bl.ipv6.spameatingmonkey.net"
  "dnsbl.dronebl.org"
  "bl.nordspam.com"
  "all.s5h.net"
  "dnsbl.threatint.zone"
  "torexit.dan.me.uk"
)
else
return 0
fi
_init_work_root || return 0
local tmpd
tmpd=$(mktemp -d "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || return 0
_dnsbl_check_spamhaus "$rev" "$ver" >"$tmpd/00_spamhaus.out" &
local idx=1 z zf
local -a pids=()
for z in "${rbl_zones[@]}";do
printf -v zf '%02d.out' "$idx"
_dnsbl_check_one "$rev" "$z" >"$tmpd/$zf" &
pids+=($!)
((idx++))
if [ "${#pids[@]}" -ge 12 ];then
wait "${pids[@]}"
pids=()
fi
done
wait
local total=0 clean=0 marked=0 blacklisted=0
local -a bl_list=() mk_list=()
local f cls lbl
for f in "$tmpd"/*.out;do
[ -s "$f" ]||continue
IFS='|' read -r cls lbl <"$f"
case "$cls" in
Clean)((total++)); ((clean++)) ;;
Blacklisted)((total++)); ((blacklisted++)); bl_list+=("$lbl") ;;
Marked)((total++)); ((marked++)); mk_list+=("$lbl") ;;
*)continue ;;
esac
done
rm -rf "$tmpd"
smail[t]="$total"
smail[c]="$clean"
smail[m]="$marked"
smail[b]="$blacklisted"
local IFS=','
smail[bl_hits]="${bl_list[*]}"
smail[mk_hits]="${mk_list[*]}"
}
check_dnsbl(){
local temp_info="$Font_Cyan$Font_B${sinfo[dnsbl]} $Font_Suffix"
((ibar_step=95))
show_progress_bar "$temp_info" $((40-1-${sinfo[ldnsbl]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
check_dnsbl_parallel "$IP"
smail[sdnsbl]="$Font_Cyan${smail[dnsbl]}  ${smail[available]}${smail[t]}   ${smail[clean]}${smail[c]}   ${smail[marked]}${smail[m]}   ${smail[blacklisted]}${smail[b]}$Font_Suffix"
}
show_head(){
echo -ne "\r$(printf '%72s'|tr ' ' '#')\n"
if [[ $mode_lite -eq 0 ]];then
if [ $fullIP -eq 1 ];then
calc_padding "$(printf '%*s' "${shead[ltitle]}" '')$IP" 72
echo -ne "\r$PADDING$Font_B${shead[title]}$Font_Cyan$IP$Font_Suffix\n"
else
calc_padding "$(printf '%*s' "${shead[ltitle]}" '')$IPhide" 72
echo -ne "\r$PADDING$Font_B${shead[title]}$Font_Cyan$IPhide$Font_Suffix\n"
fi
else
if [ $fullIP -eq 1 ];then
calc_padding "$(printf '%*s' "${shead[ltitle_lite]}" '')$IP" 72
echo -ne "\r$PADDING$Font_B${shead[title_lite]}$Font_Cyan$IP$Font_Suffix\n"
else
calc_padding "$(printf '%*s' "${shead[ltitle_lite]}" '')$IPhide" 72
echo -ne "\r$PADDING$Font_B${shead[title_lite]}$Font_Cyan$IPhide$Font_Suffix\n"
fi
fi
calc_padding "${shead[git]}" 72
echo -ne "\r$PADDING$Font_U${shead[git]}$Font_Suffix\n"
if [[ -n ${shead[bash]} ]];then
calc_padding "${shead[bash]}" 72
echo -ne "\r$PADDING${shead[bash]}\n"
fi
echo -ne "\r${shead[ptime]}${shead[time]}  ${shead[ver]}\n"
echo -ne "\r$(printf '%72s'|tr ' ' '#')\n"
}
show_basic(){
echo -ne "\r${sbasic[title]}\n"
if [[ -n ${maxmind[asn]} && ${maxmind[asn]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[asn]}${Font_Green}AS${maxmind[asn]}$Font_Suffix\n"
echo -ne "\r$Font_Cyan${sbasic[org]}$Font_Green${maxmind[org]}$Font_Suffix\n"
else
echo -ne "\r$Font_Cyan${sbasic[asn]}${sbasic[noasn]}$Font_Suffix\n"
fi
_show_provenance
if [[ ${maxmind[dms]} != "null" && ${maxmind[map]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[location]}$Font_Green${maxmind[dms]}$Font_Suffix\n"
echo -ne "\r$Font_Cyan${sbasic[map]}$Font_U$Font_Green${maxmind[map]}$Font_Suffix\n"
fi
local city_info=""
if [[ -n ${maxmind[sub]} && ${maxmind[sub]} != "null" ]];then
city_info+="${maxmind[sub]}"
fi
if [[ -n ${maxmind[city]} && ${maxmind[city]} != "null" ]];then
[[ -n $city_info ]]&&city_info+=", "
city_info+="${maxmind[city]}"
fi
if [[ -n ${maxmind[post]} && ${maxmind[post]} != "null" ]];then
[[ -n $city_info ]]&&city_info+=", "
city_info+="${maxmind[post]}"
fi
if [[ -n $city_info ]];then
echo -ne "\r$Font_Cyan${sbasic[city]}$Font_Green$city_info$Font_Suffix\n"
fi
if [[ -n ${maxmind[countrycode]} && ${maxmind[countrycode]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[country]}$Font_Green[${maxmind[countrycode]}]${maxmind[country]}$Font_Suffix"
if [[ -n ${maxmind[continentcode]} && ${maxmind[continentcode]} != "null" ]];then
echo -ne "$Font_Green, [${maxmind[continentcode]}]${maxmind[continent]}$Font_Suffix\n"
else
echo -ne "\n"
fi
elif [[ -n ${maxmind[continentcode]} && ${maxmind[continentcode]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[continent]}$Font_Green[${maxmind[continentcode]}]${maxmind[continent]}$Font_Suffix\n"
fi
if [[ -n ${maxmind[regcountrycode]} && ${maxmind[regcountrycode]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[regcountry]}$Font_Green[${maxmind[regcountrycode]}]${maxmind[regcountry]}$Font_Suffix\n"
fi
if [[ -n ${maxmind[timezone]} && ${maxmind[timezone]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[timezone]}$Font_Green${maxmind[timezone]}$Font_Suffix\n"
fi
if [[ "${maxmind[countrycode]:-}" =~ ^[A-Z]{2}$ && "${maxmind[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]];then
if [ "${maxmind[countrycode]}" == "${maxmind[regcountrycode]}" ];then
echo -ne "\r$Font_Cyan${sbasic[type]}$Back_Green$Font_B$Font_White${sbasic[type0]}$Font_Suffix\n"
else
echo -ne "\r$Font_Cyan${sbasic[type]}$Back_Red$Font_B$Font_White${sbasic[type1]}$Font_Suffix\n"
fi
fi
}
show_basic_lite(){
echo -ne "\r${sbasic[title_lite]}\n"
if [[ -n ${ipinfo[asn]} && ${ipinfo[asn]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[asn]}${Font_Green}AS${ipinfo[asn]}$Font_Suffix\n"
echo -ne "\r$Font_Cyan${sbasic[org]}$Font_Green${ipinfo[org]}$Font_Suffix\n"
else
echo -ne "\r$Font_Cyan${sbasic[asn]}${sbasic[noasn]}$Font_Suffix\n"
fi
_show_provenance
if [[ ${ipinfo[dms]} != "null" && ${ipinfo[map]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[location]}$Font_Green${ipinfo[dms]}$Font_Suffix\n"
echo -ne "\r$Font_Cyan${sbasic[map]}$Font_U$Font_Green${ipinfo[map]}$Font_Suffix\n"
fi
local city_info=""
if [[ -n ${ipinfo[sub]} && ${ipinfo[sub]} != "null" ]];then
city_info+="${ipinfo[sub]}"
fi
if [[ -n ${ipinfo[city]} && ${ipinfo[city]} != "null" ]];then
[[ -n $city_info ]]&&city_info+=", "
city_info+="${ipinfo[city]}"
fi
if [[ -n ${ipinfo[post]} && ${ipinfo[post]} != "null" ]];then
[[ -n $city_info ]]&&city_info+=", "
city_info+="${ipinfo[post]}"
fi
if [[ -n $city_info ]];then
echo -ne "\r$Font_Cyan${sbasic[city]}$Font_Green$city_info$Font_Suffix\n"
fi
if [[ -n ${ipinfo[countrycode]} && ${ipinfo[countrycode]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[country]}$Font_Green[${ipinfo[countrycode]}]${ipinfo[country]}$Font_Suffix"
if [[ -n ${ipinfo[continent]} && ${ipinfo[continent]} != "null" ]];then
echo -ne "$Font_Green, ${ipinfo[continent]}$Font_Suffix\n"
else
echo -ne "\n"
fi
elif [[ -n ${ipinfo[continent]} && ${ipinfo[continent]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[continent]}$Font_Green${ipinfo[continent]}$Font_Suffix\n"
fi
if [[ -n ${ipinfo[regcountrycode]} && ${ipinfo[regcountrycode]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[regcountry]}$Font_Green[${ipinfo[regcountrycode]}]${ipinfo[regcountry]}$Font_Suffix\n"
fi
if [[ -n ${ipinfo[timezone]} && ${ipinfo[timezone]} != "null" ]];then
echo -ne "\r$Font_Cyan${sbasic[timezone]}$Font_Green${ipinfo[timezone]}$Font_Suffix\n"
fi
if [[ "${ipinfo[countrycode]:-}" =~ ^[A-Z]{2}$ && "${ipinfo[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]];then
if [ "${ipinfo[countrycode]}" == "${ipinfo[regcountrycode]}" ];then
echo -ne "\r$Font_Cyan${sbasic[type]}$Back_Green$Font_B$Font_White${sbasic[type0]}$Font_Suffix\n"
else
echo -ne "\r$Font_Cyan${sbasic[type]}$Back_Red$Font_B$Font_White${sbasic[type1]}$Font_Suffix\n"
fi
fi
}
show_type(){
local _e="     ${Font_Gray}-${Font_Suffix}      "
echo -ne "\r${stype[title]}\n"
echo -ne "\r$Font_Cyan${stype[db]}$Font_I   IPinfo    ipregistry  ProxyCheck    IPPure     IPQuery   $Font_Suffix\n"
echo -ne "\r$Font_Cyan${stype[usetype]}$Font_Suffix${ipinfo[susetype]:-$_e}${ipregistry[susetype]:-$_e}${proxycheck[susetype]:-$_e}${ippure[susetype]:-$_e}${ipquery[susetype]:-$_e}\n"
echo -ne "\r$Font_Cyan${stype[comtype]}$Font_Suffix${ipinfo[scomtype]:-$_e}${ipregistry[scomtype]:-$_e}\n"
}
show_type_lite(){
local _e="     ${Font_Gray}-${Font_Suffix}      "
echo -ne "\r${stype[title]}\n"
echo -ne "\r$Font_Cyan${stype[db]}$Font_I   IPinfo    ipregistry  ProxyCheck $Font_Suffix\n"
echo -ne "\r$Font_Cyan${stype[usetype]}$Font_Suffix${ipinfo[susetype]:-$_e}${ipregistry[susetype]:-$_e}${proxycheck[susetype]:-$_e}\n"
echo -ne "\r$Font_Cyan${stype[comtype]}$Font_Suffix${ipinfo[scomtype]:-$_e}${ipregistry[scomtype]:-$_e}\n"
}
sscore_text(){
local text="$1"
local p2=$2
local p3=$3
local p4=$4
local p5=$5
local p6=$6
local tmplen
local tmp
if ((p2>=p4));then
tmplen=$((49+15*(p2-p4)/(p5-p4)-p6))
elif ((p2>=p3));then
tmplen=$((33+16*(p2-p3)/(p4-p3)-p6))
elif ((p2>=0));then
tmplen=$((17+16*p2/p3-p6))
else
tmplen=0
fi
tmp=$(printf '%*s' $tmplen '')
local total_length=${#tmp}
local text_length=${#text}
local tmp1="${tmp:1:total_length-text_length}$text|"
sscore[text1]="${tmp1:1:16-p6}"
sscore[text2]="${tmp1:17-p6:16}"
sscore[text3]="${tmp1:33-p6:16}"
sscore[text4]="${tmp1:49-p6}"
}
show_score(){
echo -ne "\r${sscore[title]}\n"
echo -ne "\r${sscore[range]}\n"
if [[ -n ${scamalytics[risk]} && "${scamalytics[score]}" =~ ^[0-9]+$ ]];then
sscore_text "${scamalytics[score]}" ${scamalytics[score]} 20 60 100 13
echo -ne "\r${Font_Cyan}Scamalytics${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${scamalytics[risk]}\n"
fi
if [[ -n ${proxycheck[risk]} && "${proxycheck[score]}" =~ ^[0-9]+$ ]];then
sscore_text "${proxycheck[score]}" ${proxycheck[score]} 33 66 100 12
echo -ne "\r${Font_Cyan}ProxyCheck${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${proxycheck[risk]}\n"
fi
if [[ -n ${ipquery[risk]} && "${ipquery[score]}" =~ ^[0-9]+$ ]];then
sscore_text "${ipquery[score]}" ${ipquery[score]} 33 66 100 9
echo -ne "\r${Font_Cyan}IPQuery${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${ipquery[risk]}\n"
fi
if [[ -n ${ippure[risk]} && "${ippure[score]}" =~ ^[0-9]+$ ]];then
sscore_text "${ippure[score]}" ${ippure[score]} 30 70 100 8
echo -ne "\r${Font_Cyan}IPPure${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${ippure[risk]}\n"
fi
}
format_factor(){
local -a gaps
local limit
if [ "${mode_lite:-0}" -ne 0 ];then
limit=3
gaps=("   " "        " "      ")
else
limit=7
gaps=(" " "     " "     " "     " "      " "      " "     ")
fi
local -a vals=("$@")
local -A cc_cnt=()
local i v up maj_cc="" top_c=0 sec_c=0
for ((i=0; i<limit && i<${#vals[@]}; i++));do
v="${vals[$i]}"
if [[ "$v" =~ ^[A-Za-z]{2}$ ]];then
up="${v^^}"
cc_cnt[$up]=$(( ${cc_cnt[$up]:-0} + 1 ))
fi
done
for up in "${!cc_cnt[@]}";do
if [ "${cc_cnt[$up]}" -gt "$top_c" ];then
sec_c=$top_c
top_c=${cc_cnt[$up]}
maj_cc="$up"
elif [ "${cc_cnt[$up]}" -gt "$sec_c" ];then
sec_c=${cc_cnt[$up]}
fi
done
if [ "$top_c" -lt 2 ]||[ "$top_c" -le "$sec_c" ];then
maj_cc=""
fi
local tmp_txt=""
for ((i=0; i<limit; i++));do
tmp_txt+="${gaps[$i]}"
v="${vals[$i]}"
if [[ "$v" == "true" ]];then
tmp_txt+="${sfactor[yes]}"
elif [[ "$v" == "false" ]];then
tmp_txt+="${sfactor[no]}"
elif [[ "$v" =~ ^[A-Za-z]{2}$ ]];then
up="${v^^}"
if [ -n "$maj_cc" ]&&[ "$up" != "$maj_cc" ];then
tmp_txt+="${Font_Yellow}[${up}]${Font_Suffix}"
else
tmp_txt+="${Font_Green}[${up}]${Font_Suffix}"
fi
else
tmp_txt+="${sfactor[na]}"
fi
done
echo "$tmp_txt"
}
show_factor(){
local tmp_factor=""
echo -ne "\r${sfactor[title]}\n"
echo -ne "\r$Font_Cyan${sfactor[factor]}${Font_I}IP2Location ip-api ipregistry IPQuery Scamalytics IPinfo ProxyCheck$Font_Suffix\n"
tmp_factor=$(format_factor "${ip2location[countrycode]}" "${ipapi[countrycode]}" "${ipregistry[countrycode]}" "${ipquery[countrycode]}" "${scamalytics[countrycode]}" "${ipinfo[countrycode]}" "${proxycheck[countrycode]}")
echo -ne "\r$Font_Cyan${sfactor[countrycode]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[proxy]}" "${ipapi[proxy]}" "${ipregistry[proxy]}" "${ipquery[proxy]}" "${scamalytics[proxy]}" "${ipinfo[proxy]}" "${proxycheck[proxy]}")
echo -ne "\r$Font_Cyan${sfactor[proxy]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[tor]}" "${ipapi[tor]}" "${ipregistry[tor]}" "${ipquery[tor]}" "${scamalytics[tor]}" "${ipinfo[tor]}" "${proxycheck[tor]}")
echo -ne "\r$Font_Cyan${sfactor[tor]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[vpn]}" "${ipapi[vpn]}" "${ipregistry[vpn]}" "${ipquery[vpn]}" "${scamalytics[vpn]}" "${ipinfo[vpn]}" "${proxycheck[vpn]}")
echo -ne "\r$Font_Cyan${sfactor[vpn]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[server]}" "${ipapi[server]}" "${ipregistry[server]}" "${ipquery[server]}" "${scamalytics[server]}" "${ipinfo[server]}" "${proxycheck[server]}")
echo -ne "\r$Font_Cyan${sfactor[server]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[abuser]}" "${ipapi[abuser]}" "${ipregistry[abuser]}" "${ipquery[abuser]}" "${scamalytics[abuser]}" "${ipinfo[abuser]}" "${proxycheck[abuser]}")
echo -ne "\r$Font_Cyan${sfactor[abuser]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[robot]}" "${ipapi[robot]}" "${ipregistry[robot]}" "${ipquery[robot]}" "${scamalytics[robot]}" "${ipinfo[robot]}" "${proxycheck[robot]}")
echo -ne "\r$Font_Cyan${sfactor[robot]}$Font_Suffix$tmp_factor\n"
}
show_factor_lite(){
local tmp_factor=""
echo -ne "\r${sfactor[title]}\n"
echo -ne "\r$Font_Cyan${sfactor[factor]}$Font_I   ProxyCheck  ipregistry  IPinfo$Font_Suffix\n"
tmp_factor=$(format_factor "${proxycheck[countrycode]}" "${ipregistry[countrycode]}" "${ipinfo[countrycode]}")
echo -ne "\r$Font_Cyan${sfactor[countrycode]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${proxycheck[proxy]}" "${ipregistry[proxy]}" "${ipinfo[proxy]}")
echo -ne "\r$Font_Cyan${sfactor[proxy]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${proxycheck[tor]}" "${ipregistry[tor]}" "${ipinfo[tor]}")
echo -ne "\r$Font_Cyan${sfactor[tor]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${proxycheck[vpn]}" "${ipregistry[vpn]}" "${ipinfo[vpn]}")
echo -ne "\r$Font_Cyan${sfactor[vpn]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${proxycheck[server]}" "${ipregistry[server]}" "${ipinfo[server]}")
echo -ne "\r$Font_Cyan${sfactor[server]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${proxycheck[abuser]}" "${ipregistry[abuser]}" "${ipinfo[abuser]}")
echo -ne "\r$Font_Cyan${sfactor[abuser]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${proxycheck[robot]}" "${ipregistry[robot]}" "${ipinfo[robot]}")
echo -ne "\r$Font_Cyan${sfactor[robot]}$Font_Suffix$tmp_factor\n"
}
_fmt_media_stat(){
local raw="$1"
local plain
plain=$(clean_ansi "$raw")
if [ "$YY" != "cn" ];then
case "$plain" in
"Yes")printf '%b' "  ${Back_Green}${Font_White} Yes ${Font_Suffix}  " ;;
"IDC")printf '%b' "  ${Back_Yellow}${Font_White} IDC ${Font_Suffix}  " ;;
"Block")printf '%b' " ${Back_Red}${Font_White} Block ${Font_Suffix} " ;;
"China")printf '%b' " ${Back_Red}${Font_White} China ${Font_Suffix} " ;;
"Failed")printf '%b' " ${Back_Red}${Font_White} Failed ${Font_Suffix}" ;;
"NF.Only")printf '%b' "${Back_Yellow}${Font_White} NF.Only ${Font_Suffix}" ;;
"WebOnly")printf '%b' "${Back_Yellow}${Font_White} WebOnly ${Font_Suffix}" ;;
"APPOnly")printf '%b' "${Back_Yellow}${Font_White} APPOnly ${Font_Suffix}" ;;
"Pending")printf '%b' "${Back_Yellow}${Font_White} Pending ${Font_Suffix}" ;;
"NoPrem.")printf '%b' "${Back_Red}${Font_White} NoPrem. ${Font_Suffix}" ;;
"Limited")printf '%b' "${Back_Yellow}${Font_White} Limited ${Font_Suffix}" ;;
"CAPTCHA")printf '%b' "${Back_Yellow}${Font_White} CAPTCHA ${Font_Suffix}" ;;
"RdOnly")printf '%b' " ${Back_Yellow}${Font_White} RdOnly ${Font_Suffix}" ;;
"v4Only")printf '%b' " ${Back_Gray}${Font_White} v4Only ${Font_Suffix}" ;;
*)printf '         ' ;;
esac
else
case "$plain" in
"解锁")printf '%b' " ${Back_Green}${Font_White} 解锁 ${Font_Suffix} " ;;
"屏蔽")printf '%b' " ${Back_Red}${Font_White} 屏蔽 ${Font_Suffix} " ;;
"失败")printf '%b' " ${Back_Red}${Font_White} 失败 ${Font_Suffix} " ;;
"中国")printf '%b' " ${Back_Red}${Font_White} 中国 ${Font_Suffix} " ;;
"机房")printf '%b' " ${Back_Yellow}${Font_White} 机房 ${Font_Suffix} " ;;
"仅自制")printf '%b' "${Back_Yellow}${Font_White} 仅自制 ${Font_Suffix}" ;;
"仅网页")printf '%b' "${Back_Yellow}${Font_White} 仅网页 ${Font_Suffix}" ;;
"禁会员")printf '%b' "${Back_Red}${Font_White} 禁会员 ${Font_Suffix}" ;;
"待支持")printf '%b' "${Back_Yellow}${Font_White} 待支持 ${Font_Suffix}" ;;
"仅APP")printf '%b' " ${Back_Yellow}${Font_White} 仅APP ${Font_Suffix}" ;;
"受约束")printf '%b' "${Back_Yellow}${Font_White} 受约束 ${Font_Suffix}" ;;
"需验证")printf '%b' "${Back_Yellow}${Font_White} 需验证 ${Font_Suffix}" ;;
"只读")printf '%b' " ${Back_Yellow}${Font_White} 只读 ${Font_Suffix} " ;;
"仅IPv4")printf '%b' "${Back_Gray}${Font_White} 仅IPv4 ${Font_Suffix}" ;;
*)printf '        ' ;;
esac
fi
}
_fmt_media_reg(){
local raw="$1" stat_raw="$2"
local plain stat_plain slot len pad left right color
plain=$(clean_ansi "$raw")
stat_plain=$(clean_ansi "$stat_raw")
if [ "$YY" != "cn" ];then slot=7;else slot=8;fi
if [ -z "$plain" ];then
printf '%*s' "$slot" ""
return
fi
len=${#plain}
if [ "$len" -gt "$slot" ];then
if [[ "$plain" == \[*\] ]];then
plain="[${plain:1:$((slot-2))}]"
else
plain="${plain:0:$slot}"
fi
len=${#plain}
fi
pad=$((slot-len))
if [ "$YY" != "cn" ];then
left=$((pad/2))
else
left=$(((pad+1)/2))
fi
right=$((pad-left))
case "$stat_plain" in
"屏蔽"|"中国"|"禁会员"|"失败"|"Block"|"China"|"NoPrem."|"Failed")color="$Font_Red" ;;
*)
if [ "$plain" = "[CN]" ];then
color="$Font_Red"
else
color="$Font_Green"
fi
;;
esac
printf '%*s%b%s%b%*s' "$left" "" "$color" "$plain" "$Font_Suffix" "$right" ""
}
_fmt_media_type(){
local raw="$1"
local plain
plain=$(clean_ansi "$raw")
if [ "$YY" != "cn" ];then
case "$plain" in
"Native")printf '%b' "${Back_Green}${Font_White} Native ${Font_Suffix}" ;;
"ViaDNS")printf '%b' "${Back_Yellow}${Font_White} ViaDNS ${Font_Suffix}" ;;
*)printf '        ' ;;
esac
else
case "$plain" in
"原生")printf '%b' " ${Back_Green}${Font_White} 原生 ${Font_Suffix}" ;;
"DNS")printf '%b' " ${Back_Yellow}${Font_White} DNS ${Font_Suffix} " ;;
*)printf '       ' ;;
esac
fi
}
_fmt_media_row(){
local lname="$1" lstat="$2" lreg="$3" ltype="$4"
local rname="$5" rstat="$6" rreg="$7" rtype="$8"
if [ "$YY" != "cn" ];then
echo -ne "\r${Font_Cyan}${Font_I}$(printf '%-8s' "$lname")${Font_Suffix}$(_fmt_media_stat "$lstat")$(_fmt_media_reg "$lreg" "$lstat") $(_fmt_media_type "$ltype")  ${Font_D}|${Font_Suffix}  ${Font_Cyan}${Font_I}$(printf '%-8s' "$rname")${Font_Suffix}$(_fmt_media_stat "$rstat")$(_fmt_media_reg "$rreg" "$rstat") $(_fmt_media_type "$rtype")${Font_Suffix}\n"
else
echo -ne "\r${Font_Cyan}${Font_I}$(printf '%-8s' "$lname")${Font_Suffix} $(_fmt_media_stat "$lstat")$(_fmt_media_reg "$lreg" "$lstat")$(_fmt_media_type "$ltype")   ${Font_D}|${Font_Suffix}   ${Font_Cyan}${Font_I}$(printf '%-8s' "$rname")${Font_Suffix} $(_fmt_media_stat "$rstat")$(_fmt_media_reg "$rreg" "$rstat")$(_fmt_media_type "$rtype")${Font_Suffix}\n"
fi
}
show_media(){
echo -ne "\r${smedia[title]}\n"
_fmt_media_row "TikTok"   "${tiktok[ustatus]}"    "${tiktok[uregion]}"    "${tiktok[utype]}"    "ChatGPT" "${chatgpt[ustatus]}"         "${chatgpt[uregion]}"         "${chatgpt[utype]}"
_fmt_media_row "Disney+"  "${disney[ustatus]}"    "${disney[uregion]}"    "${disney[utype]}"    "Claude"  "${claude[ustatus]}"          "${claude[uregion]}"          "${claude[utype]}"
_fmt_media_row "Netflix"  "${netflix[ustatus]}"   "${netflix[uregion]}"   "${netflix[utype]}"   "Gemini"  "${gemini[ustatus]}"          "${gemini[uregion]}"          "${gemini[utype]}"
_fmt_media_row "Youtube"  "${youtube[ustatus]}"   "${youtube[uregion]}"   "${youtube[utype]}"   "Grok"    "${grok[ustatus]}"            "${grok[uregion]}"            "${grok[utype]}"
_fmt_media_row "AmazonPV" "${amazon[ustatus]}"    "${amazon[uregion]}"    "${amazon[utype]}"    "Meta"    "${meta[ustatus]}"            "${meta[uregion]}"            "${meta[utype]}"
_fmt_media_row "Spotify"  "${spotify[ustatus]}"   "${spotify[uregion]}"   "${spotify[utype]}"   "IGAudio" "${instagram_audio[ustatus]}" "${instagram_audio[uregion]}" "${instagram_audio[utype]}"
_fmt_media_row "Wiki"     "${wikipedia[ustatus]}" "${wikipedia[uregion]}" "${wikipedia[utype]}" "Reddit"  "${reddit[ustatus]}"          "${reddit[uregion]}"          "${reddit[utype]}"
}
show_mail(){
echo -ne "\r${smail[title]}\n"
if [ "${smail[skipped]:-0}" -eq 1 ];then
echo -ne "\r$Font_Cyan${smail[port]}$Font_Suffix${smail[skipped]}\n"
return 0
fi
if [ "${smail[proxy_skip]:-0}" -eq 1 ];then
echo -ne "\r$Font_Cyan${smail[port]}$Font_Suffix${smail[proxy_skip]}\n"
elif [ "${smail[local]:-0}" -eq 1 ];then
echo -ne "\r$Font_Cyan${smail[port]}$Font_Suffix${smail[yes]}\n"
else
echo -ne "\r$Font_Cyan${smail[port]}$Font_Suffix${smail[no]}\n"
fi
if [ "${smail[proxy_skip]:-0}" -eq 0 ];then
if [ "${smail[remote]:-0}" -eq 1 ];then
local svc
printf '\r%b%s%b' "$Font_Cyan" "${smail[provider]}" "$Font_Suffix"
for svc in "${services[@]}";do
printf '%b' "${smail[$svc]}"
done
printf '\n'
else
echo -ne "\r$Font_Cyan${smail[provider]}${smail[blocked]}$Font_Suffix\n"
fi
fi
echo -ne "\r${smail[sdnsbl]}\n"
if [ -n "${smail[bl_hits]:-}" ]||[ -n "${smail[mk_hits]:-}" ];then
local lbl_w indent budget cur_w=0 shown=0 extra=0 tok tw col sep
lbl_w=$(_utf8_width "${smail[hits]}")
budget=$((72 - lbl_w))
indent=$(printf '%*s' "$lbl_w" '')
printf '\r%b%s%b' "$Font_Cyan" "${smail[hits]}" "$Font_Suffix"
local -a bl_a=() mk_a=()
[ -n "${smail[bl_hits]:-}" ]&&IFS=',' read -r -a bl_a <<<"${smail[bl_hits]}"
[ -n "${smail[mk_hits]:-}" ]&&IFS=',' read -r -a mk_a <<<"${smail[mk_hits]}"
for tok in "${bl_a[@]}";do
[ -z "$tok" ]&&continue
if [ "$shown" -ge 10 ];then ((extra++)); continue; fi
tw=${#tok}; sep=0; [ "$cur_w" -gt 0 ]&&sep=1
if [ $((cur_w + sep + tw)) -gt "$budget" ]&&[ "$cur_w" -gt 0 ];then
printf '\n%s' "$indent"; cur_w=0; sep=0
fi
[ "$sep" -eq 1 ]&&printf ' '
printf '%b%s%b' "$Font_Red" "$tok" "$Font_Suffix"
cur_w=$((cur_w + sep + tw)); ((shown++))
done
for tok in "${mk_a[@]}";do
[ -z "$tok" ]&&continue
if [ "$shown" -ge 10 ];then ((extra++)); continue; fi
tw=${#tok}; sep=0; [ "$cur_w" -gt 0 ]&&sep=1
if [ $((cur_w + sep + tw)) -gt "$budget" ]&&[ "$cur_w" -gt 0 ];then
printf '\n%s' "$indent"; cur_w=0; sep=0
fi
[ "$sep" -eq 1 ]&&printf ' '
printf '%b%s%b' "$Font_Yellow" "$tok" "$Font_Suffix"
cur_w=$((cur_w + sep + tw)); ((shown++))
done
if [ "$extra" -gt 0 ];then
local more="+(${extra})"
sep=0; [ "$cur_w" -gt 0 ]&&sep=1
if [ $((cur_w + sep + ${#more})) -gt "$budget" ]&&[ "$cur_w" -gt 0 ];then
printf '\n%s' "$indent"; sep=0
fi
[ "$sep" -eq 1 ]&&printf ' '
printf '%b%s%b' "$Font_Gray" "$more" "$Font_Suffix"
fi
printf '\n'
fi
}
show_tail(){
echo -ne "\r$(printf '%72s'|tr ' ' '=')\n"
echo -ne "\r$Font_I${stail[stoday]}${stail[today]}${stail[stotal]}${stail[total]}${stail[thanks]} $Font_Suffix\n"
echo -e ""
}
get_opts(){
while getopts "i:l:o:x:fhjnpyEMS46" opt;do
case $opt in
4)if [[ $IPV4check -ne 0 ]];then
IPV6check=0
else
ERRORcode=4
fi
;;
6)if [[ $IPV6check -ne 0 ]];then
IPV4check=0
else
ERRORcode=6
fi
;;
f)fullIP=1
;;
h)show_help
;;
i)iface="$OPTARG"
useNIC=" --interface $iface"
;;
j)mode_json=1
;;
l)YY=$(echo "$OPTARG"|tr '[:upper:]' '[:lower:]')
;;
n)mode_no=1
;;
o)mode_output=1
outputfile="$OPTARG"
[[ -z $outputfile ]]&&{
ERRORcode=1
break
}
[[ -e $outputfile ]]&&{
ERRORcode=10
break
}
touch "$outputfile" 2>/dev/null||{
ERRORcode=11
break
}
;;
p)mode_privacy=1
;;
S)mode_skip_mail=1
;;
x)xproxy="$OPTARG"
if [[ "${xproxy,,}" == socks5://* ]];then
xproxy="socks5h://${xproxy:9}"
elif [[ "${xproxy,,}" == socks4://* ]];then
xproxy="socks4a://${xproxy:9}"
fi
usePROXY=" -x $xproxy"
;;
y)mode_yes=1
;;
E)YY="en"
;;
M)mode_menu=1
;;
\?)ERRORcode=1
esac
done
if [[ $mode_menu -eq 1 ]];then
if [[ $YY == "cn" ]];then
echo "交互菜单 (-M) 在此独立 AGPL-3.0 分支中已禁用，请使用 -h 查看参数。"
else
echo "Interactive menu (-M) is disabled in this standalone AGPL-3.0 fork; use -h for options."
fi
exit 1
fi
CurlARG="$useNIC$usePROXY"
}
show_help(){
echo -ne "\r$shelp\n"
exit 0
}
clean_ansi(){
local input="$1"
input=$(echo "$input"|sed 's/\\033/\x1b/g')
input=$(echo "$input"|sed 's/\x1b\[[0-9;]*m//g')
input=$(echo "$input"|sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
echo -n "$input"
}
factor_bool(){
local tmp_txt=""
if [[ $1 == "true" ]];then
tmp_txt+=".Factor |= . * { $3: { $2: true } } | "
elif [[ $1 == "false" ]];then
tmp_txt+=".Factor |= . * { $3: { $2: false } } | "
elif [[ "$1" =~ ^[A-Za-z]{2}$ ]];then
tmp_txt+=".Factor |= . * { $3: { $2: \"${1^^}\" } } | "
else
tmp_txt+=".Factor |= . * { $3: { $2: null } } | "
fi
[[ -z $tmp_txt ]]&&tmp_txt="null"
echo "$tmp_txt"
}
save_json(){
local head_updates=""
local basic_updates=""
local type_updates=""
local score_updates=""
local factor_updates=""
local media_updates=""
local mail_updates=""
if [ $fullIP -eq 1 ];then
head_updates+=".Head |= . + { IP: \"${IP:-null}\" } | "
else
head_updates+=".Head |= . + { IP: \"${IPhide:-null}\" } | "
fi
head_updates+=".Head |= . + { Command: \"$(_jstr "${shead[bash]:-null}")\" } | "
head_updates+=".Head |= . + { GitHub: \"$(_jstr "${shead[git]:-null}")\" } | "
head_updates+=".Head |= . + { Time: \"$(_jstr "${shead[time_raw]:-null}")\" } | "
head_updates+=".Head |= . + { Version: \"$(_jstr "${script_version:-null}")\" } | "
if [ $mode_lite -eq 0 ];then
basic_updates+=".Info |= . + { ASN: \"$(_jstr "${maxmind[asn]:-null}")\" } | "
basic_updates+=".Info |= . + { Organization: \"$(_jstr "${maxmind[org]:-null}")\" } | "
basic_updates+=".Info |= . + { Latitude: \"$(_jstr "${maxmind[lat]:-null}")\" } | "
basic_updates+=".Info |= . + { Longitude: \"$(_jstr "${maxmind[lon]:-null}")\" } | "
basic_updates+=".Info |= . + { DMS: \"$(_jstr "${maxmind[dms]:-null}")\" } | "
basic_updates+=".Info |= . + { Map: \"$(_jstr "${maxmind[map]:-null}")\" } | "
basic_updates+=".Info |= . + { TimeZone: \"$(_jstr "${maxmind[timezone]:-null}")\" } | "
basic_updates+=".Info |= . * { City: { Name: \"$(_jstr "${maxmind[city]:-null}")\" } } | "
basic_updates+=".Info |= . * { City: { PostalCode: \"$(_jstr "${maxmind[post]:-null}")\" } } | "
basic_updates+=".Info |= . * { City: { SubCode: \"$(_jstr "${maxmind[subcode]:-null}")\" } } | "
basic_updates+=".Info |= . * { City: { Subdivisions: \"$(_jstr "${maxmind[sub]:-null}")\" } } | "
basic_updates+=".Info |= . * { Region: { Code: \"$(_jstr "${maxmind[countrycode]:-null}")\" } } | "
basic_updates+=".Info |= . * { Region: { Name: \"$(_jstr "${maxmind[country]:-null}")\" } } | "
basic_updates+=".Info |= . * { Continent: { Code: \"$(_jstr "${maxmind[continentcode]:-null}")\" } } | "
basic_updates+=".Info |= . * { Continent: { Name: \"$(_jstr "${maxmind[continent]:-null}")\" } } | "
basic_updates+=".Info |= . * { RegisteredRegion: { Code: \"$(_jstr "${maxmind[regcountrycode]:-null}")\" } } | "
basic_updates+=".Info |= . * { RegisteredRegion: { Name: \"$(_jstr "${maxmind[regcountry]:-null}")\" } } | "
if [[ "${maxmind[countrycode]:-}" =~ ^[A-Z]{2}$ && "${maxmind[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]];then
if [ "${maxmind[countrycode]}" == "${maxmind[regcountrycode]}" ];then
basic_updates+=".Info |= . + { Type: \"$(clean_ansi "${sbasic[type0]:-null}")\" } | "
else
basic_updates+=".Info |= . + { Type: \"$(clean_ansi "${sbasic[type1]:-null}")\" } | "
fi
else
basic_updates+='.Info |= . + { Type: "null" } | '
fi
else
basic_updates+=".Info |= . + { ASN: \"$(_jstr "${ipinfo[asn]:-null}")\" } | "
basic_updates+=".Info |= . + { Organization: \"$(_jstr "${ipinfo[org]:-null}")\" } | "
basic_updates+=".Info |= . + { Latitude: \"$(_jstr "${ipinfo[lat]:-null}")\" } | "
basic_updates+=".Info |= . + { Longitude: \"$(_jstr "${ipinfo[lon]:-null}")\" } | "
basic_updates+=".Info |= . + { DMS: \"$(_jstr "${ipinfo[dms]:-null}")\" } | "
basic_updates+=".Info |= . + { Map: \"$(_jstr "${ipinfo[map]:-null}")\" } | "
basic_updates+=".Info |= . + { TimeZone: \"$(_jstr "${ipinfo[timezone]:-null}")\" } | "
basic_updates+=".Info |= . * { City: { Name: \"$(_jstr "${ipinfo[city]:-null}")\" } } | "
basic_updates+=".Info |= . * { City: { PostalCode: \"$(_jstr "${ipinfo[post]:-null}")\" } } | "
basic_updates+='.Info |= . * { City: { SubCode: "null" } } | '
basic_updates+='.Info |= . * { City: { Subdivisions: "null" } } | '
basic_updates+=".Info |= . * { Region: { Code: \"$(_jstr "${ipinfo[countrycode]:-null}")\" } } | "
basic_updates+=".Info |= . * { Region: { Name: \"$(_jstr "${ipinfo[country]:-null}")\" } } | "
basic_updates+='.Info |= . * { Continent: { Code: "null" } } | '
basic_updates+=".Info |= . * { Continent: { Name: \"$(_jstr "${ipinfo[continent]:-null}")\" } } | "
basic_updates+=".Info |= . * { RegisteredRegion: { Code: \"$(_jstr "${ipinfo[regcountrycode]:-null}")\" } } | "
basic_updates+=".Info |= . * { RegisteredRegion: { Name: \"$(_jstr "${ipinfo[regcountry]:-null}")\" } } | "
if [[ "${ipinfo[countrycode]:-}" =~ ^[A-Z]{2}$ && "${ipinfo[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]];then
if [ "${ipinfo[countrycode]}" == "${ipinfo[regcountrycode]}" ];then
basic_updates+=".Info |= . + { Type: \"$(clean_ansi "${sbasic[type0]:-null}")\" } | "
else
basic_updates+=".Info |= . + { Type: \"$(clean_ansi "${sbasic[type1]:-null}")\" } | "
fi
else
basic_updates+='.Info |= . + { Type: "null" } | '
fi
fi
type_updates+=".Type |= . * { Usage: { IPinfo: \"$(clean_ansi "${ipinfo[susetype]:-null}")\" } } | "
type_updates+=".Type |= . * { Usage: { ipregistry: \"$(clean_ansi "${ipregistry[susetype]:-null}")\" } } | "
type_updates+=".Type |= . * { Usage: { ProxyCheck: \"$(clean_ansi "${proxycheck[susetype]:-null}")\" } } | "
type_updates+=".Type |= . * { Usage: { IPPure: \"$(clean_ansi "${ippure[susetype]:-null}")\" } } | "
type_updates+=".Type |= . * { Usage: { IPQuery: \"$(clean_ansi "${ipquery[susetype]:-null}")\" } } | "
type_updates+=".Type |= . * { Company: { IPinfo: \"$(clean_ansi "${ipinfo[scomtype]:-null}")\" } } | "
type_updates+=".Type |= . * { Company: { ipregistry: \"$(clean_ansi "${ipregistry[scomtype]:-null}")\" } } | "
score_updates+=".Score |= . + { SCAMALYTICS: \"$(_jstr "${scamalytics[score]:-null}")\" } | "
score_updates+=".Score |= . + { ProxyCheck: \"$(_jstr "${proxycheck[score]:-null}")\" } | "
score_updates+=".Score |= . + { IPQuery: \"$(_jstr "${ipquery[score]:-null}")\" } | "
score_updates+=".Score |= . + { IPPure: \"$(_jstr "${ippure[score]:-null}")\" } | "
factor_updates+=$(factor_bool "${ip2location[countrycode]}" "IP2LOCATION" "CountryCode")
factor_updates+=$(factor_bool "${ipapi[countrycode]}" "ipapi" "CountryCode")
factor_updates+=$(factor_bool "${ipregistry[countrycode]}" "ipregistry" "CountryCode")
factor_updates+=$(factor_bool "${ipquery[countrycode]}" "IPQuery" "CountryCode")
factor_updates+=$(factor_bool "${scamalytics[countrycode]}" "SCAMALYTICS" "CountryCode")
factor_updates+=$(factor_bool "${ipinfo[countrycode]}" "IPinfo" "CountryCode")
factor_updates+=$(factor_bool "${proxycheck[countrycode]}" "ProxyCheck" "CountryCode")
factor_updates+=$(factor_bool "${ip2location[proxy]}" "IP2LOCATION" "Proxy")
factor_updates+=$(factor_bool "${ipapi[proxy]}" "ipapi" "Proxy")
factor_updates+=$(factor_bool "${ipregistry[proxy]}" "ipregistry" "Proxy")
factor_updates+=$(factor_bool "${ipquery[proxy]}" "IPQuery" "Proxy")
factor_updates+=$(factor_bool "${scamalytics[proxy]}" "SCAMALYTICS" "Proxy")
factor_updates+=$(factor_bool "${ipinfo[proxy]}" "IPinfo" "Proxy")
factor_updates+=$(factor_bool "${proxycheck[proxy]}" "ProxyCheck" "Proxy")
factor_updates+=$(factor_bool "${ip2location[tor]}" "IP2LOCATION" "Tor")
factor_updates+=$(factor_bool "${ipapi[tor]}" "ipapi" "Tor")
factor_updates+=$(factor_bool "${ipregistry[tor]}" "ipregistry" "Tor")
factor_updates+=$(factor_bool "${ipquery[tor]}" "IPQuery" "Tor")
factor_updates+=$(factor_bool "${scamalytics[tor]}" "SCAMALYTICS" "Tor")
factor_updates+=$(factor_bool "${ipinfo[tor]}" "IPinfo" "Tor")
factor_updates+=$(factor_bool "${proxycheck[tor]}" "ProxyCheck" "Tor")
factor_updates+=$(factor_bool "${ip2location[vpn]}" "IP2LOCATION" "VPN")
factor_updates+=$(factor_bool "${ipapi[vpn]}" "ipapi" "VPN")
factor_updates+=$(factor_bool "${ipregistry[vpn]}" "ipregistry" "VPN")
factor_updates+=$(factor_bool "${ipquery[vpn]}" "IPQuery" "VPN")
factor_updates+=$(factor_bool "${scamalytics[vpn]}" "SCAMALYTICS" "VPN")
factor_updates+=$(factor_bool "${ipinfo[vpn]}" "IPinfo" "VPN")
factor_updates+=$(factor_bool "${proxycheck[vpn]}" "ProxyCheck" "VPN")
factor_updates+=$(factor_bool "${ip2location[server]}" "IP2LOCATION" "Server")
factor_updates+=$(factor_bool "${ipapi[server]}" "ipapi" "Server")
factor_updates+=$(factor_bool "${ipregistry[server]}" "ipregistry" "Server")
factor_updates+=$(factor_bool "${ipquery[server]}" "IPQuery" "Server")
factor_updates+=$(factor_bool "${scamalytics[server]}" "SCAMALYTICS" "Server")
factor_updates+=$(factor_bool "${ipinfo[server]}" "IPinfo" "Server")
factor_updates+=$(factor_bool "${proxycheck[server]}" "ProxyCheck" "Server")
factor_updates+=$(factor_bool "${ip2location[abuser]}" "IP2LOCATION" "Abuser")
factor_updates+=$(factor_bool "${ipapi[abuser]}" "ipapi" "Abuser")
factor_updates+=$(factor_bool "${ipregistry[abuser]}" "ipregistry" "Abuser")
factor_updates+=$(factor_bool "${ipquery[abuser]}" "IPQuery" "Abuser")
factor_updates+=$(factor_bool "${scamalytics[abuser]}" "SCAMALYTICS" "Abuser")
factor_updates+=$(factor_bool "${ipinfo[abuser]}" "IPinfo" "Abuser")
factor_updates+=$(factor_bool "${proxycheck[abuser]}" "ProxyCheck" "Abuser")
factor_updates+=$(factor_bool "${ip2location[robot]}" "IP2LOCATION" "Robot")
factor_updates+=$(factor_bool "${ipapi[robot]}" "ipapi" "Robot")
factor_updates+=$(factor_bool "${ipregistry[robot]}" "ipregistry" "Robot")
factor_updates+=$(factor_bool "${ipquery[robot]}" "IPQuery" "Robot")
factor_updates+=$(factor_bool "${scamalytics[robot]}" "SCAMALYTICS" "Robot")
factor_updates+=$(factor_bool "${ipinfo[robot]}" "IPinfo" "Robot")
factor_updates+=$(factor_bool "${proxycheck[robot]}" "ProxyCheck" "Robot")
media_updates+=".Media |= . * { TikTok: { Status: \"$(_jstr "$(clean_ansi "${tiktok[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${tiktok[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${tiktok[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { DisneyPlus: { Status: \"$(_jstr "$(clean_ansi "${disney[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${disney[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${disney[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Netflix: { Status: \"$(_jstr "$(clean_ansi "${netflix[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${netflix[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${netflix[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Youtube: { Status: \"$(_jstr "$(clean_ansi "${youtube[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${youtube[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${youtube[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { AmazonPrimeVideo: { Status: \"$(_jstr "$(clean_ansi "${amazon[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${amazon[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${amazon[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Spotify: { Status: \"$(_jstr "$(clean_ansi "${spotify[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${spotify[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${spotify[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Wikipedia: { Status: \"$(_jstr "$(clean_ansi "${wikipedia[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${wikipedia[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${wikipedia[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { ChatGPT: { Status: \"$(_jstr "$(clean_ansi "${chatgpt[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${chatgpt[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${chatgpt[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Claude: { Status: \"$(_jstr "$(clean_ansi "${claude[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${claude[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${claude[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Gemini: { Status: \"$(_jstr "$(clean_ansi "${gemini[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${gemini[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${gemini[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Grok: { Status: \"$(_jstr "$(clean_ansi "${grok[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${grok[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${grok[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Meta: { Status: \"$(_jstr "$(clean_ansi "${meta[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${meta[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${meta[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { InstagramAudio: { Status: \"$(_jstr "$(clean_ansi "${instagram_audio[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${instagram_audio[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${instagram_audio[utype]:-null}")")\" } } | "
media_updates+=".Media |= . * { Reddit: { Status: \"$(_jstr "$(clean_ansi "${reddit[ustatus]:-null}")")\", Region: \"$(_jstr "$(clean_ansi "${reddit[uregion]}"|tr -d '[]')")\", Type: \"$(_jstr "$(clean_ansi "${reddit[utype]:-null}")")\" } } | "
local _tmp_json _prov_nb _prov_org
_tmp_json=$(printf '%s' "$ipjson"|jq "$head_updates$basic_updates$type_updates$score_updates$factor_updates$media_updates.")
if [ $? -eq 0 ]&&[ -n "$_tmp_json" ];then
ipjson="$_tmp_json"
fi
_prov_nb=$(_mask_prefix "$(_strip_ctrl "${prov[prefix]}")")
_prov_org=$(_mask_text_ip "$(_strip_ctrl "${prov[org]}")" "$IP")
_tmp_json=$(printf '%s' "$ipjson"|jq --arg nb "$_prov_nb" --arg rir "$(_strip_ctrl "${prov[rir]}")" --arg org "$_prov_org" --arg yr "$(_strip_ctrl "${prov[reg_year]}")" --arg alloc "$(_strip_ctrl "${prov[alloc_type]}")" --arg lease "$(_strip_ctrl "${prov[lease]}")" '.Info.Provenance = {Netblock:(if $nb=="" then "null" else $nb end), RIR:(if $rir=="" then "null" else $rir end), Org:(if $org=="" then "null" else $org end), RegYear:(if $yr=="" then "null" else $yr end), AllocType:(if $alloc=="" then "null" else $alloc end), Lease:(if $lease=="" then "null" else $lease end)}')
if [ $? -eq 0 ]&&[ -n "$_tmp_json" ];then
ipjson="$_tmp_json"
fi
local _m_port="null" _m_skip="false" _m_svc_body="" _m_det_body="" _ms _msep="" _md _mb
if [ "${smail[skipped]:-0}" -eq 1 ];then
_m_skip="true"
elif [ "${smail[proxy_skip]:-0}" -eq 1 ];then
_m_port="null"
elif [ "${smail[local]:-0}" -eq 1 ];then
_m_port="true"
else
_m_port="false"
fi
for _ms in "${services[@]}";do
_md="${smaildetail[$_ms]:-}"
if [ "${smail[skipped]:-0}" -eq 1 ]||[ "${smail[proxy_skip]:-0}" -eq 1 ];then
_md="skipped"; _mb="null"
elif [ "$_md" = "ok" ]||[ "${smailstatus[$_ms]:-}" = "true" ];then
_md="ok"; _mb="true"
elif [ "$_md" = "rejected" ];then
_mb="false"
else
_md="${_md:-unreachable}"; _mb="false"
fi
_m_svc_body+="${_msep}\"${_ms}\":${_mb}"
_m_det_body+="${_msep}\"${_ms}\":\"${_md}\""
_msep=","
done
local _m_svc_json="{${_m_svc_body}}" _m_det_json="{${_m_det_body}}"
local _dt="null" _dc="null" _dm="null" _db="null"
[[ "${smail[t]:-}" =~ ^[0-9]+$ ]]&&_dt="${smail[t]}"
[[ "${smail[c]:-}" =~ ^[0-9]+$ ]]&&_dc="${smail[c]}"
[[ "${smail[m]:-}" =~ ^[0-9]+$ ]]&&_dm="${smail[m]}"
[[ "${smail[b]:-}" =~ ^[0-9]+$ ]]&&_db="${smail[b]}"
_tmp_json=$(printf '%s' "$ipjson"|jq --argjson skipped "$_m_skip" --argjson port25 "$_m_port" --argjson svcs "$_m_svc_json" --argjson det "$_m_det_json" --argjson dt "$_dt" --argjson dc "$_dc" --argjson dm "$_dm" --argjson db "$_db" --arg bl "${smail[bl_hits]:-}" --arg mk "${smail[mk_hits]:-}" '.Mail = ($svcs + {Skipped:$skipped, Port25:$port25, ProviderDetail:$det, DNSBlacklist:{Total:$dt, Clean:$dc, Marked:$dm, Blacklisted:$db, Hits:(if $bl=="" then [] else ($bl|split(",")) end), MarkedHits:(if $mk=="" then [] else ($mk|split(",")) end)}})')
if [ $? -eq 0 ]&&[ -n "$_tmp_json" ];then
ipjson="$_tmp_json"
fi
}
check_IP(){
IP=$1
local ver=$2
ibar_step=0
trap "kill_progress_bar" RETURN
ipjson='{
      "Head": {},
      "Info": {},
      "Type": {},
      "Score": {},
      "Factor": {},
      "Media": {},
      "Mail": {}
    }'
maxmind=(); prov=(); ipinfo=(); scamalytics=(); ipregistry=(); ipapi=(); ip2location=(); proxycheck=(); ipquery=(); ippure=()
tiktok=(); disney=(); netflix=(); youtube=(); amazon=(); spotify=(); wikipedia=()
chatgpt=(); claude=(); gemini=(); grok=(); meta=(); instagram_audio=(); reddit=()
smailstatus=(); smaildetail=()
local _sk
for _sk in local remote skipped proxy_skip t c m b bl_hits mk_hits sdnsbl "${services[@]}";do
unset "smail[$_sk]"
done
[[ $ver -eq 4 ]]&&hide_ipv4 "$IP"
[[ $ver -eq 6 ]]&&hide_ipv6 "$IP"
_init_work_root
local stage_d
stage_d=$(mktemp -d "${_WORK_ROOT}/XXXXXX" 2>/dev/null)
if [ -n "$stage_d" ];then
# Stage 1a: GeoIP (db_maxmind) + countRunTimes + db_provenance (RDAP+RIPEstat) + ISO3166 in parallel
( CONCURRENT_STAGE=1; countRunTimes; _save_assoc_keys "$stage_d/stail.sh" stail today total ) &
( CONCURRENT_STAGE=1; db_provenance "$ver"; _save_assoc "$stage_d/prov.sh" prov ) &
if [ -z "${ISO3166_Data:-}" ];then
( CONCURRENT_STAGE=1; _load_iso3166; [ -n "${ISO3166_Data:-}" ]&&printf '%s' "$ISO3166_Data" >"$stage_d/iso3166.json" ) &
fi
db_maxmind "$ver"
wait
[ -s "$stage_d/stail.sh" ]&&source "$stage_d/stail.sh"
_load_assoc "$stage_d/prov.sh" prov
[ -z "${ISO3166_Data:-}" ]&&[ -s "$stage_d/iso3166.json" ]&&ISO3166_Data=$(cat "$stage_d/iso3166.json" 2>/dev/null)
_fill_continent_from_cc
if [[ "${prov[reg_cc]:-}" =~ ^[A-Z]{2}$ ]];then
maxmind[regcountrycode]="${prov[reg_cc]}"
if [ "${maxmind[regcountrycode]}" = "${maxmind[countrycode]}" ]&&[ -n "${maxmind[country]}" ]&&[ "${maxmind[country]}" != "null" ];then
maxmind[regcountry]="${maxmind[country]}"
else
maxmind[regcountry]=$(_cc_to_name "${maxmind[regcountrycode]}")
[ -z "${maxmind[regcountry]}" ]&&maxmind[regcountry]="${maxmind[regcountrycode]}"
fi
fi

# Stage 1b: All direct Risk & Type DBs in parallel (zero check.place proxy!)
ibar_step=20
_start_stage_bar "$Font_Cyan$Font_B${sinfo[stage_db]}$Font_Suffix" $((40-${sinfo[lstage_db]}))
( CONCURRENT_STAGE=1; db_ipinfo; _save_assoc "$stage_d/ipinfo.sh" ipinfo ) &
( CONCURRENT_STAGE=1; db_ipregistry "$ver"; _save_assoc "$stage_d/ipregistry.sh" ipregistry ) &
( CONCURRENT_STAGE=1; db_proxycheck "$ver"; _save_assoc "$stage_d/proxycheck.sh" proxycheck ) &
( CONCURRENT_STAGE=1; db_scamalytics "$ver"; _save_assoc "$stage_d/scamalytics.sh" scamalytics ) &
( CONCURRENT_STAGE=1; db_ipquery "$ver"; _save_assoc "$stage_d/ipquery.sh" ipquery ) &
( CONCURRENT_STAGE=1; db_ippure "$ver"; _save_assoc "$stage_d/ippure.sh" ippure ) &
( CONCURRENT_STAGE=1; db_ip2location "$ver"; _save_assoc "$stage_d/ip2location.sh" ip2location ) &
( CONCURRENT_STAGE=1; db_ipapi "$ver"; _save_assoc "$stage_d/ipapi.sh" ipapi ) &
wait
kill_progress_bar
_load_assoc "$stage_d/ipinfo.sh" ipinfo
_load_assoc "$stage_d/ipregistry.sh" ipregistry
_load_assoc "$stage_d/proxycheck.sh" proxycheck
_load_assoc "$stage_d/scamalytics.sh" scamalytics
_load_assoc "$stage_d/ipquery.sh" ipquery
_load_assoc "$stage_d/ippure.sh" ippure
_load_assoc "$stage_d/ip2location.sh" ip2location
_load_assoc "$stage_d/ipapi.sh" ipapi
if [[ ! "${maxmind[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]]&&[[ "${ipinfo[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]];then
maxmind[regcountrycode]="${ipinfo[regcountrycode]}"
if [ "${maxmind[regcountrycode]}" = "${maxmind[countrycode]}" ]&&[ -n "${maxmind[country]}" ]&&[ "${maxmind[country]}" != "null" ];then
maxmind[regcountry]="${maxmind[country]}"
else
maxmind[regcountry]=$(_cc_to_name "${maxmind[regcountrycode]}")
[ -z "${maxmind[regcountry]}" ]&&maxmind[regcountry]="${maxmind[regcountrycode]}"
fi
fi
if [[ ! "${ipinfo[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]]&&[[ "${prov[reg_cc]:-}" =~ ^[A-Z]{2}$ ]];then
ipinfo[regcountrycode]="${prov[reg_cc]}"
ipinfo[regcountry]=$(_cc_to_name "${ipinfo[regcountrycode]}")
[ -z "${ipinfo[regcountry]}" ]&&ipinfo[regcountry]="${ipinfo[regcountrycode]}"
fi

# Stage 2: All 14 media, social, AI & Wiki checks in parallel
ibar_step=55
_start_stage_bar "$Font_Cyan$Font_B${sinfo[stage_media]}$Font_Suffix" $((40-${sinfo[lstage_media]}))
( CONCURRENT_STAGE=1; MediaUnlockTest_TikTok "$ver"; _save_assoc "$stage_d/tiktok.sh" tiktok ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_DisneyPlus "$ver"; _save_assoc "$stage_d/disney.sh" disney ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Netflix "$ver"; _save_assoc "$stage_d/netflix.sh" netflix ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_YouTube_Premium "$ver"; _save_assoc "$stage_d/youtube.sh" youtube ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_PrimeVideo_Region "$ver"; _save_assoc "$stage_d/amazon.sh" amazon ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Spotify "$ver"; _save_assoc "$stage_d/spotify.sh" spotify ) &
( CONCURRENT_STAGE=1; WebTest_Wikipedia "$ver"; _save_assoc "$stage_d/wikipedia.sh" wikipedia ) &
( CONCURRENT_STAGE=1; OpenAITest "$ver"; _save_assoc "$stage_d/chatgpt.sh" chatgpt ) &
( CONCURRENT_STAGE=1; ClaudeTest "$ver"; _save_assoc "$stage_d/claude.sh" claude ) &
( CONCURRENT_STAGE=1; GeminiTest "$ver"; _save_assoc "$stage_d/gemini.sh" gemini ) &
( CONCURRENT_STAGE=1; GrokTest "$ver"; _save_assoc "$stage_d/grok.sh" grok ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Meta "$ver"; _save_assoc "$stage_d/meta.sh" meta ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_InstagramAudio "$ver"; _save_assoc "$stage_d/instagram_audio.sh" instagram_audio ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Reddit "$ver"; _save_assoc "$stage_d/reddit.sh" reddit ) &
wait
kill_progress_bar
_load_assoc "$stage_d/tiktok.sh" tiktok
_load_assoc "$stage_d/disney.sh" disney
_load_assoc "$stage_d/netflix.sh" netflix
_load_assoc "$stage_d/youtube.sh" youtube
_load_assoc "$stage_d/amazon.sh" amazon
_load_assoc "$stage_d/spotify.sh" spotify
_load_assoc "$stage_d/wikipedia.sh" wikipedia
_load_assoc "$stage_d/chatgpt.sh" chatgpt
_load_assoc "$stage_d/claude.sh" claude
_load_assoc "$stage_d/gemini.sh" gemini
_load_assoc "$stage_d/grok.sh" grok
_load_assoc "$stage_d/meta.sh" meta
_load_assoc "$stage_d/instagram_audio.sh" instagram_audio
_load_assoc "$stage_d/reddit.sh" reddit

# Stage 3: Mail + DNSBL in parallel (or skipped via -S)
if [ "$mode_skip_mail" -eq 1 ];then
smail[skipped]=1
else
ibar_step=85
_start_stage_bar "$Font_Cyan$Font_B${sinfo[stage_mail]}$Font_Suffix" $((40-${sinfo[lstage_mail]}))
( CONCURRENT_STAGE=1; check_mail "$ver"
  _save_assoc_keys "$stage_d/mail.sh" smail local remote skipped proxy_skip "${services[@]}"
  _save_assoc "$stage_d/mail_st.sh" smailstatus
  _save_assoc "$stage_d/mail_dt.sh" smaildetail ) &
( CONCURRENT_STAGE=1; check_dnsbl "$IP"
  _save_assoc_keys "$stage_d/dnsbl.sh" smail t c m b bl_hits mk_hits sdnsbl ) &
wait
kill_progress_bar
[ -s "$stage_d/mail.sh" ]&&source "$stage_d/mail.sh"
_load_assoc "$stage_d/mail_st.sh" smailstatus
_load_assoc "$stage_d/mail_dt.sh" smaildetail
[ -s "$stage_d/dnsbl.sh" ]&&source "$stage_d/dnsbl.sh"
fi
rm -rf "$stage_d"
else
_load_iso3166
countRunTimes
db_maxmind "$ver"
db_provenance "$ver"
if [[ "${prov[reg_cc]:-}" =~ ^[A-Z]{2}$ ]];then
maxmind[regcountrycode]="${prov[reg_cc]}"
maxmind[regcountry]=$(_cc_to_name "${maxmind[regcountrycode]}")
[ -z "${maxmind[regcountry]}" ]&&maxmind[regcountry]="${maxmind[regcountrycode]}"
fi
db_ipinfo
db_scamalytics "$ver"
db_ipregistry "$ver"
db_ipapi "$ver"
db_ipquery "$ver"
db_ippure "$ver"
db_ip2location "$ver"
db_proxycheck "$ver"
if [[ ! "${maxmind[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]]&&[[ "${ipinfo[regcountrycode]:-}" =~ ^[A-Z]{2}$ ]];then
maxmind[regcountrycode]="${ipinfo[regcountrycode]}"
maxmind[regcountry]=$(_cc_to_name "${maxmind[regcountrycode]}")
[ -z "${maxmind[regcountry]}" ]&&maxmind[regcountry]="${maxmind[regcountrycode]}"
fi
MediaUnlockTest_TikTok "$ver"
MediaUnlockTest_DisneyPlus "$ver"
MediaUnlockTest_Netflix "$ver"
MediaUnlockTest_YouTube_Premium "$ver"
MediaUnlockTest_PrimeVideo_Region "$ver"
MediaUnlockTest_Spotify "$ver"
WebTest_Wikipedia "$ver"
OpenAITest "$ver"
ClaudeTest "$ver"
GeminiTest "$ver"
GrokTest "$ver"
MediaUnlockTest_Meta "$ver"
MediaUnlockTest_InstagramAudio "$ver"
MediaUnlockTest_Reddit "$ver"
if [ "$mode_skip_mail" -eq 1 ];then
smail[skipped]=1
else
check_mail "$ver"
check_dnsbl "$IP"
fi
fi
[ "${mode_json:-0}" -eq 0 ]&&[ -t 2 ]&&echo -ne "$Font_LineClear" 1>&2
if [[ $mode_lite -eq 0 ]];then
local ip_report=$(show_head
show_basic
show_type
show_score
show_factor
show_media
show_mail "$ver"
show_tail)
else
local ip_report=$(show_head
show_basic_lite
show_type_lite
show_score
show_factor_lite
show_media
show_mail "$ver"
show_tail)
fi
local report_link=""
[[ mode_json -eq 1 || mode_output -eq 1 || mode_privacy -eq 0 ]]&&save_json
[[ $mode_lite -eq 0 && mode_privacy -eq 0 && mode_json -eq 0 ]]&&report_link=$(curl -$ver -s --max-time 10 -X POST https://upload.check.place -d "type=ip" --data-urlencode "json=$ipjson" --data-urlencode "content=$ip_report")
if [[ mode_json -eq 0 ]];then
echo -ne "\r$ip_report\n"
[[ mode_privacy -eq 0 && $report_link == *"https://Report.Check.Place/"* ]]&&echo -ne "\r${stail[link]}$report_link$Font_Suffix\n"
echo -ne "\r\n"
else
JSON_RESULTS+=("$ipjson")
fi
if [[ mode_output -eq 1 ]];then
case "$outputfile" in
*.[aA][nN][sS][iI])echo "$ip_report" >>"$outputfile" 2>/dev/null
;;
*.[jJ][sS][oO][nN])[[ mode_json -eq 0 ]]&&JSON_RESULTS+=("$ipjson")
;;
*)echo -e "$ip_report"|sed 's/\x1b\[[0-9;]*[mGKHF]//g' >>"$outputfile" 2>/dev/null
esac
fi
}
generate_random_user_agent
adapt_locale
get_opts "$@"
set_language
if [[ $ERRORcode -ne 0 ]];then
echo -ne "\r$Font_B$Font_Red${swarn[$ERRORcode]}$Font_Suffix\n"
exit $ERRORcode
fi
[[ $mode_no -eq 0 ]]&&install_dependencies 1>&2
if [[ $ERRORcode -ne 0 ]];then
echo -ne "\r$Font_B$Font_Red${swarn[$ERRORcode]}$Font_Suffix\n"
exit $ERRORcode
fi
if [[ $IPV4check -ne 0 && $IPV6check -ne 0 ]];then
_init_work_root
_ip_d=$(mktemp -d "${_WORK_ROOT}/XXXXXX" 2>/dev/null)
if [ -n "$_ip_d" ];then
( get_ipv4; printf '%s' "$IPV4" >"$_ip_d/v4" ) &
( get_ipv6; printf '%s' "$IPV6" >"$_ip_d/v6" ) &
wait
[ -s "$_ip_d/v4" ]&&IPV4=$(cat "$_ip_d/v4")
[ -s "$_ip_d/v6" ]&&IPV6=$(cat "$_ip_d/v6")
rm -rf "$_ip_d"
else
get_ipv4
get_ipv6
fi
is_valid_ipv4 "$IPV4"
is_valid_ipv6 "$IPV6"
elif [[ $IPV4check -ne 0 ]];then
get_ipv4
is_valid_ipv4 "$IPV4"
elif [[ $IPV6check -ne 0 ]];then
get_ipv6
is_valid_ipv6 "$IPV6"
fi
if [[ -n $useNIC && $IPV4work -eq 0 && $IPV6work -eq 0 ]];then
ERRORcode=7
elif [[ -n $usePROXY && $IPV4work -eq 0 && $IPV6work -eq 0 ]];then
ERRORcode=8
elif [[ $IPV4check -eq 1 && $IPV6check -eq 0 && $IPV4work -eq 0 ]];then
ERRORcode=40
elif [[ $IPV4check -eq 0 && $IPV6check -eq 1 && $IPV6work -eq 0 ]];then
ERRORcode=60
fi
if [[ $ERRORcode -ne 0 ]];then
echo -ne "\r$Font_B$Font_Red${swarn[$ERRORcode]}$Font_Suffix\n"
exit $ERRORcode
fi
[[ $mode_json -eq 0 ]]&&[ -t 1 ]&&clear
[[ $IPV4work -ne 0 && $IPV4check -ne 0 ]]&&check_IP "$IPV4" 4
[[ $IPV6work -ne 0 && $IPV6check -ne 0 ]]&&check_IP "$IPV6" 6
_emit_json_outputs
