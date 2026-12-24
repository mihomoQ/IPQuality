#!/usr/bin/env python3
"""Deterministically patch upstream xykt/IPQuality ip.sh:
1. Remove all sponsor ads (disable show_ad, no ad*.ans / sponsor.ans fetches)
2. Fix upstream MediaUnlockTest_Netflix (403/404 status handling, -z region fallback, empty-region guard),
   MediaUnlockTest_PrimeVideo_Region (IPv6 no-AAAA -> v4 Only while preserving DNS64, timeout -> Failed),
   and MediaUnlockTest_TikTok (STmpresult fallback typo, IPv6 no-AAAA -> v4 Only while preserving DNS64)
3. Fix MediaUnlockTest_Reddit (single-step TLS 1.3 2-tier Yes/Block grading with --tls-max 1.3 + fallback, clean headers, IPv6 CNAME fix, 200-block guard)
4. Add MediaUnlockTest_InstagramAudio (licensed music should_mute_audio + region + GraphQL fallback,
   validated response parsing, unified CN priority over mute=false)
5. Add MediaUnlockTest_Meta (dual-check meta.com/legal 302 redirect + Facebook Business/WhatsApp GeoIP;
   either CN -> China [CN], no bare-200 false green and no meta.com/about US-default fallback)
6. Add MediaUnlockTest_Spotify (Spotify availability & region check via spclient validate GET API)
7. Add clean-room Section 1 netblock provenance check (official 5-RIR RDAP + RIPEstat prefix fallback)
8. Render [CN] in red while sanitizing ANSI before stripping brackets in save_json()
9. Optimize show_media() into a slim 5x2 dual-column layout (5 rows, 71/72 cols, centered divider)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATCH_VERSION = "v2026-12-24"
FORK_GIT_URL = "https://github.com/mihomoQ/IPQuality"
FORK_BASH_CN = "bash <(curl -sL https://ba.sh/IPQuality)"
FORK_BASH_EN = "bash <(curl -sL https://ba.sh/IPQuality) -E"

NEW_DECLARATIONS = """declare _WORK_ROOT=""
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
declare -A spotify"""

NEW_PROVENANCE_FUNCS = r"""_strip_ctrl(){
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
if(index(s, "::") > 0){
  n=split(s, parts, "::")
  if(n > 2){ print s; exit }
  n1=(parts[1]=="" ? 0 : split(parts[1], a, ":"))
  n2=(parts[2]=="" ? 0 : split(parts[2], b, ":"))
  z=8-n1-n2
  if(z < 0){ print s; exit }
  out=""
  for(i=1;i<=n1;i++){ h=a[i]; out=(out==""?"":out ":") substr("0000" h, length(h)+1) }
  for(i=1;i<=z;i++){ out=(out==""?"":out ":") "0000" }
  for(i=1;i<=n2;i++){ h=b[i]; out=(out==""?"":out ":") substr("0000" h, length(h)+1) }
  print out; exit
}
n1=split(s, a, ":")
if(n1 != 8){ print s; exit }
out=""
for(i=1;i<=8;i++){ h=a[i]; out=(out==""?"":out ":") substr("0000" h, length(h)+1) }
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
local rdap_f="$tmpd/rdap.json" net_f="$tmpd/net.json"
local fam=""
case "$1" in
4)fam="-4" ;;
6)fam="-6" ;;
esac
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
wait
if command -v jq >/dev/null 2>&1;then
if [ -s "$net_f" ];then
prov[bgp_prefix]=$(jq -r '.data.prefix // ""' "$net_f" 2>/dev/null)
fi
if [ -s "$rdap_f" ];then
IFS='|' read -r prov[rir] prov[prefix] prov[org] prov[reg_year] prov[lease] prov[alloc_type] < <(jq -r --arg ip "$IP" '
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
def detect_rir($s):
  if ($s|test("arin")) then "ARIN"
  elif ($s|test("ripe")) then "RIPE"
  elif ($s|test("apnic|nic\\.ad\\.jp|jpnic|cnnic|krnic|kisa|twnic|irinn|idnic|vnnic")) then "APNIC"
  elif ($s|test("lacnic|registro\\.br|nic\\.mx")) then "LACNIC"
  elif ($s|test("afrinic")) then "AFRINIC"
  else "" end;
def good_fn($fn; $h):
  ($fn != "" and ($fn != ($h // "")) and (($fn|ascii_downcase) != "private customer") and ($fn|test("(-MNT$|^MNT-|^MAINT-|^RIPE-NCC|^ARIN-|^APNIC-|^LACNIC-|^AFRINIC-)";"i")|not));
((.port43 // "")|ascii_downcase) as $p43 |
(([ .links[]?.href // "" ] | join(" ")) | ascii_downcase) as $lhref |
(detect_rir($p43) | if . != "" then . else detect_rir($lhref) end) as $rir |
(pick_cidr(.cidr0_cidrs // []; $ip)) as $pfx |
(all_ents) as $ents |
([ $ents[] | select((.roles|index("registrant")) or ((.handle // "")|test("^ORG-";"i"))) |
   .handle as $h |
   ([.vcardArray[1][]? | select(.[0]=="fn") | .[3]][0] // "") as $fn |
   select(good_fn($fn; $h)) | ($fn|clean) ][0] //
 [ $ents[] | select((.roles|index("administrative")) or (.roles|index("technical"))) |
   .handle as $h |
   ([.vcardArray[1][]? | select(.[0]=="fn") | .[3]][0] // "") as $fn |
   select(good_fn($fn; $h)) | ($fn|clean) ][0] //
 ((.name // "")|clean)) as $org |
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
[$rir, $pfx, $org, $yr, $lease, $alloc] | join("|")
' "$rdap_f" 2>/dev/null)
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
}"""

NEW_GOOGLEMAP_FUNC = r"""generate_googlemap_url(){
local lat="$1"
local lon="$2"
if [[ ! "$lat" =~ ^-?[0-9]+(\.[0-9]+)?$ ]]||[[ ! "$lon" =~ ^-?[0-9]+(\.[0-9]+)?$ ]];then
echo ""
return
fi
echo "https://maps.google.com/?q=$lat,$lon"
}"""

NEW_CHECK_DNS_FUNCS = r"""function Check_DNS_IP(){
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
}"""

NEW_TIKTOK_FUNC = r"""_extract_tiktok_region(){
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
}"""

NEW_DISNEY_FUNC = r"""function MediaUnlockTest_DisneyPlus(){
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
}"""

NEW_YOUTUBE_FUNC = r"""function MediaUnlockTest_YouTube_Premium(){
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
}"""

NEW_AMAZON_FUNC = r"""function MediaUnlockTest_PrimeVideo_Region(){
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
}"""

NEW_NETFLIX_FUNC = r"""function MediaUnlockTest_Netflix(){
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
}"""

NEW_MEDIA_FUNCS = r"""function MediaUnlockTest_Reddit(){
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
function MediaUnlockTest_Meta(){
local temp_info="$Font_Cyan$Font_B${sinfo[social]}${Font_I}Meta $Font_Suffix"
((ibar_step+=2))
show_progress_bar "$temp_info" $((40-5-${sinfo[lsocial]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
meta=()
local checkunlockurl="www.meta.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local legal_hdr legal_rc legal_code="" legal_loc="" legal_cc=""
local resp rc http_code effective_url html biz_cc=""
local saw_blocked=0
# 1. Primary: Meta legal jurisdiction redirect (no -L, no Accept-Language bias)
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
# Short-circuit if meta.com/legal/ already flags CN
if [ "$legal_cc" = "CN" ];then
meta[ustatus]="${smedia[cn]}"
meta[uregion]="  $Font_Red[CN]$Font_Green   "
meta[utype]="${smedia[nodata]}"
return
fi
# 2. Secondary cross-check: Facebook Business (fallback WhatsApp) — either CN -> China [CN]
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
local region="${biz_cc:-$legal_cc}"
if [ "$legal_cc" = "CN" ]||[ "$biz_cc" = "CN" ];then
meta[ustatus]="${smedia[cn]}"
meta[uregion]="  $Font_Red[CN]$Font_Green   "
meta[utype]="${smedia[nodata]}"
elif [[ "$region" =~ ^[A-Z]{2}$ ]];then
meta[ustatus]="${smedia[yes]}"
meta[uregion]="  [$region]   "
meta[utype]="$resultunlocktype"
elif [ "$saw_blocked" -eq 1 ];then
meta[ustatus]="${smedia[no]}"
meta[uregion]="${smedia[nodata]}"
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
}"""

NEW_OPENAI_FUNC = r"""function OpenAITest(){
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
}"""

NEW_SHOW_TYPE_FUNCS = r"""show_type(){
local _e="     ${Font_Gray}-${Font_Suffix}      "
echo -ne "\r${stype[title]}\n"
echo -ne "\r$Font_Cyan${stype[db]}$Font_I   IPinfo    ipregistry    ipapi    IP2Location   AbuseIPDB $Font_Suffix\n"
echo -ne "\r$Font_Cyan${stype[usetype]}$Font_Suffix${ipinfo[susetype]:-$_e}${ipregistry[susetype]:-$_e}${ipapi[susetype]:-$_e}${ip2location[susetype]:-$_e}${abuseipdb[susetype]:-$_e}\n"
echo -ne "\r$Font_Cyan${stype[comtype]}$Font_Suffix${ipinfo[scomtype]:-$_e}${ipregistry[scomtype]:-$_e}${ipapi[scomtype]:-$_e}${ip2location[scomtype]:-$_e}\n"
}
show_type_lite(){
local _e="     ${Font_Gray}-${Font_Suffix}      "
echo -ne "\r${stype[title]}\n"
echo -ne "\r$Font_Cyan${stype[db]}$Font_I   IPinfo    ipregistry    ipapi $Font_Suffix\n"
echo -ne "\r$Font_Cyan${stype[usetype]}$Font_Suffix${ipinfo[susetype]:-$_e}${ipregistry[susetype]:-$_e}${ipapi[susetype]:-$_e}\n"
echo -ne "\r$Font_Cyan${stype[comtype]}$Font_Suffix${ipinfo[scomtype]:-$_e}${ipregistry[scomtype]:-$_e}${ipapi[scomtype]:-$_e}\n"
}"""

NEW_PROXYCHECK_FUNC = r"""db_proxycheck(){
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
IFS='|' read -r proxycheck[countrycode] proxycheck[score] proxycheck[proxy] proxycheck[tor] proxycheck[vpn] proxycheck[server] proxycheck[abuser] proxycheck[robot] < <(printf '%s' "$RESPONSE"|jq -r --arg ip "$IP" '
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
    "\($cc)|\($risk)|\($f_px)|\($f_tor)|\($f_vpn)|\($f_srv)|\($f_ab)|\($f_rb)"
  end
end
' 2>/dev/null)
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
}"""

NEW_SHOW_SCORE_FUNC = r"""show_score(){
echo -ne "\r${sscore[title]}\n"
echo -ne "\r${sscore[range]}\n"
if [[ "${ip2location[score]}" =~ ^[0-9]+$ && $mode_lite -eq 0 ]];then
sscore_text "${ip2location[score]}" ${ip2location[score]} 33 66 99 13
echo -ne "\r${Font_Cyan}IP2Location${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${ip2location[risk]}\n"
fi
if [[ "${scamalytics[score]}" =~ ^[0-9]+$ ]];then
sscore_text "${scamalytics[score]}" ${scamalytics[score]} 20 60 100 13
echo -ne "\r${Font_Cyan}Scamalytics${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${scamalytics[risk]}\n"
fi
if [[ -n ${ipapi[score]} && "${ipapi[scorenum]}" =~ ^[0-9]+(\.[0-9]+)?$ ]];then
local tmp_score=$(echo "${ipapi[scorenum]} * 10000 / 1"|bc)
if [[ "$tmp_score" =~ ^[0-9]+$ ]];then
sscore_text "${ipapi[score]}" $tmp_score 85 300 10000 7
echo -ne "\r${Font_Cyan}ipapi${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${ipapi[risk]}\n"
fi
fi
if [[ "${abuseipdb[score]}" =~ ^[0-9]+$ && $mode_lite -eq 0 ]];then
sscore_text "${abuseipdb[score]}" ${abuseipdb[score]} 25 25 100 11
echo -ne "\r${Font_Cyan}AbuseIPDB${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${abuseipdb[risk]}\n"
fi
if [[ -n ${proxycheck[risk]} && "${proxycheck[score]}" =~ ^[0-9]+$ ]];then
sscore_text "${proxycheck[score]}" ${proxycheck[score]} 33 66 100 12
echo -ne "\r${Font_Cyan}ProxyCheck${sscore[colon]}$Font_White$Font_B${sscore[text1]}$Back_Green${sscore[text2]}$Back_Yellow${sscore[text3]}$Back_Red${sscore[text4]}$Font_Suffix${proxycheck[risk]}\n"
fi
}"""

NEW_FORMAT_FACTOR = r"""format_factor(){
local -a gaps
local limit
if [ "${mode_lite:-0}" -ne 0 ];then
limit=3
gaps=("   " "        " "      ")
else
limit=7
gaps=(" " "     " "      " "     " "     " "      " "     ")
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
}"""

NEW_SHOW_FACTOR = r"""show_factor(){
local tmp_factor=""
echo -ne "\r${sfactor[title]}\n"
echo -ne "\r$Font_Cyan${sfactor[factor]}${Font_I}IP2Location  ipapi  ipregistry ipdata Scamalytics IPinfo ProxyCheck$Font_Suffix\n"
tmp_factor=$(format_factor "${ip2location[countrycode]}" "${ipapi[countrycode]}" "${ipregistry[countrycode]}" "${ipdata[countrycode]}" "${scamalytics[countrycode]}" "${ipinfo[countrycode]}" "${proxycheck[countrycode]}")
echo -ne "\r$Font_Cyan${sfactor[countrycode]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[proxy]}" "${ipapi[proxy]}" "${ipregistry[proxy]}" "${ipdata[proxy]}" "${scamalytics[proxy]}" "${ipinfo[proxy]}" "${proxycheck[proxy]}")
echo -ne "\r$Font_Cyan${sfactor[proxy]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[tor]}" "${ipapi[tor]}" "${ipregistry[tor]}" "${ipdata[tor]}" "${scamalytics[tor]}" "${ipinfo[tor]}" "${proxycheck[tor]}")
echo -ne "\r$Font_Cyan${sfactor[tor]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[vpn]}" "${ipapi[vpn]}" "${ipregistry[vpn]}" "${ipdata[vpn]}" "${scamalytics[vpn]}" "${ipinfo[vpn]}" "${proxycheck[vpn]}")
echo -ne "\r$Font_Cyan${sfactor[vpn]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[server]}" "${ipapi[server]}" "${ipregistry[server]}" "${ipdata[server]}" "${scamalytics[server]}" "${ipinfo[server]}" "${proxycheck[server]}")
echo -ne "\r$Font_Cyan${sfactor[server]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[abuser]}" "${ipapi[abuser]}" "${ipregistry[abuser]}" "${ipdata[abuser]}" "${scamalytics[abuser]}" "${ipinfo[abuser]}" "${proxycheck[abuser]}")
echo -ne "\r$Font_Cyan${sfactor[abuser]}$Font_Suffix$tmp_factor\n"
tmp_factor=$(format_factor "${ip2location[robot]}" "${ipapi[robot]}" "${ipregistry[robot]}" "${ipdata[robot]}" "${scamalytics[robot]}" "${ipinfo[robot]}" "${proxycheck[robot]}")
echo -ne "\r$Font_Cyan${sfactor[robot]}$Font_Suffix$tmp_factor\n"
}"""

NEW_SHOW_FACTOR_LITE = r"""show_factor_lite(){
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
}"""

NEW_PROGRESS_FUNCS = r"""show_progress_bar(){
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
}"""

NEW_MAIL_DNSBL_FUNCS = r"""_probe_smtp_mx(){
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
_dnsbl_check_spamhaus(){
local rev="$1" zone="zen.spamhaus.org"
local ns out rc res
ns=$(dig +short +time=2 +tries=1 NS "$zone" 2>/dev/null|awk '/^[A-Za-z0-9.-]+\.?$/{sub(/\.$/,""); print; exit}')
[ -z "$ns" ]&&ns="a.gns.spamhaus.org"
out=$(dig -4 +noall +comments +answer +time=2 +tries=2 "@${ns}" "${rev}.${zone}" A 2>/dev/null)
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
probe=$(dig +short +time=2 +tries=1 "2.0.0.127.${zone}" A 2>/dev/null)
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
if [[ ! "$ip_to_check" =~ ^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$ ]];then
return 0
fi
local rev="${BASH_REMATCH[4]}.${BASH_REMATCH[3]}.${BASH_REMATCH[2]}.${BASH_REMATCH[1]}"
local -a rbl_zones=(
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
)
_init_work_root || return 0
local tmpd
tmpd=$(mktemp -d "${_WORK_ROOT}/XXXXXX" 2>/dev/null) || return 0
_dnsbl_check_spamhaus "$rev" >"$tmpd/00_spamhaus.out" &
local idx=1 z zf
for z in "${rbl_zones[@]}";do
printf -v zf '%02d.out' "$idx"
_dnsbl_check_one "$rev" "$z" >"$tmpd/$zf" &
((idx++))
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
}"""

NEW_SHOW_MAIL = r"""show_mail(){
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
if [ "$1" -eq 4 ];then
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
else
echo -ne "\r$Font_Cyan${smail[dnsbl]}  ${smail[v4only]}\n"
fi
}"""

NEW_GET_OPTS_FUNC = r"""get_opts(){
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
}"""

NEW_READ_REF = r"""read_ref(){
Media_Cookie=""
IATA_Database="${rawgithub}main/ref/iata-icao.csv"
}"""

NEW_CHECK_IP_FUNC = r"""check_IP(){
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
maxmind=(); prov=(); ipinfo=(); scamalytics=(); ipregistry=(); ipapi=(); abuseipdb=(); ip2location=(); proxycheck=(); ipdata=()
tiktok=(); disney=(); netflix=(); youtube=(); amazon=(); reddit=(); instagram_audio=(); meta=(); spotify=(); chatgpt=()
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
# Stage 1a: db_maxmind in parent (sets mode_lite) + countRunTimes & db_provenance in parallel
( CONCURRENT_STAGE=1; countRunTimes; _save_assoc_keys "$stage_d/stail.sh" stail today total ) &
( CONCURRENT_STAGE=1; db_provenance "$ver"; _save_assoc "$stage_d/prov.sh" prov ) &
db_maxmind "$ver"
wait
[ -s "$stage_d/stail.sh" ]&&source "$stage_d/stail.sh"
_load_assoc "$stage_d/prov.sh" prov

# Stage 1b: Risk DBs concurrently (max 2 concurrent workers hitting ipinfo.check.place)
ibar_step=20
_start_stage_bar "$Font_Cyan$Font_B${sinfo[stage_db]}$Font_Suffix" $((40-${sinfo[lstage_db]}))
( CONCURRENT_STAGE=1; db_ipinfo; _save_assoc "$stage_d/ipinfo.sh" ipinfo ) &
( CONCURRENT_STAGE=1; db_ipregistry "$ver"; _save_assoc "$stage_d/ipregistry.sh" ipregistry ) &
( CONCURRENT_STAGE=1; db_proxycheck "$ver"; _save_assoc "$stage_d/proxycheck.sh" proxycheck ) &
( CONCURRENT_STAGE=1; db_ipapi "$ver"; _save_assoc "$stage_d/ipapi.sh" ipapi
  if [ "$mode_lite" -eq 0 ];then
    db_abuseipdb "$ver"; _save_assoc "$stage_d/abuseipdb.sh" abuseipdb
    db_ipdata "$ver"; _save_assoc "$stage_d/ipdata.sh" ipdata
  fi ) &
if [ "$mode_lite" -eq 0 ];then
( CONCURRENT_STAGE=1; db_scamalytics "$ver"; _save_assoc "$stage_d/scamalytics.sh" scamalytics
  db_ip2location "$ver"; _save_assoc "$stage_d/ip2location.sh" ip2location ) &
fi
wait
kill_progress_bar
_load_assoc "$stage_d/ipinfo.sh" ipinfo
_load_assoc "$stage_d/ipregistry.sh" ipregistry
_load_assoc "$stage_d/proxycheck.sh" proxycheck
_load_assoc "$stage_d/ipapi.sh" ipapi
if [ "$mode_lite" -eq 0 ];then
_load_assoc "$stage_d/scamalytics.sh" scamalytics
_load_assoc "$stage_d/abuseipdb.sh" abuseipdb
_load_assoc "$stage_d/ip2location.sh" ip2location
_load_assoc "$stage_d/ipdata.sh" ipdata
fi

# Stage 2: All 10 media, social & AI checks in parallel
ibar_step=55
_start_stage_bar "$Font_Cyan$Font_B${sinfo[stage_media]}$Font_Suffix" $((40-${sinfo[lstage_media]}))
( CONCURRENT_STAGE=1; MediaUnlockTest_TikTok "$ver"; _save_assoc "$stage_d/tiktok.sh" tiktok ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_DisneyPlus "$ver"; _save_assoc "$stage_d/disney.sh" disney ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Netflix "$ver"; _save_assoc "$stage_d/netflix.sh" netflix ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_YouTube_Premium "$ver"; _save_assoc "$stage_d/youtube.sh" youtube ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_PrimeVideo_Region "$ver"; _save_assoc "$stage_d/amazon.sh" amazon ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Reddit "$ver"; _save_assoc "$stage_d/reddit.sh" reddit ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_InstagramAudio "$ver"; _save_assoc "$stage_d/instagram_audio.sh" instagram_audio ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Meta "$ver"; _save_assoc "$stage_d/meta.sh" meta ) &
( CONCURRENT_STAGE=1; MediaUnlockTest_Spotify "$ver"; _save_assoc "$stage_d/spotify.sh" spotify ) &
( CONCURRENT_STAGE=1; OpenAITest "$ver"; _save_assoc "$stage_d/chatgpt.sh" chatgpt ) &
wait
kill_progress_bar
_load_assoc "$stage_d/tiktok.sh" tiktok
_load_assoc "$stage_d/disney.sh" disney
_load_assoc "$stage_d/netflix.sh" netflix
_load_assoc "$stage_d/youtube.sh" youtube
_load_assoc "$stage_d/amazon.sh" amazon
_load_assoc "$stage_d/reddit.sh" reddit
_load_assoc "$stage_d/instagram_audio.sh" instagram_audio
_load_assoc "$stage_d/meta.sh" meta
_load_assoc "$stage_d/spotify.sh" spotify
_load_assoc "$stage_d/chatgpt.sh" chatgpt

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
if [ "$ver" -eq 4 ];then
( CONCURRENT_STAGE=1; check_dnsbl "$IP"
  _save_assoc_keys "$stage_d/dnsbl.sh" smail t c m b bl_hits mk_hits sdnsbl ) &
fi
wait
kill_progress_bar
[ -s "$stage_d/mail.sh" ]&&source "$stage_d/mail.sh"
_load_assoc "$stage_d/mail_st.sh" smailstatus
_load_assoc "$stage_d/mail_dt.sh" smaildetail
[ -s "$stage_d/dnsbl.sh" ]&&source "$stage_d/dnsbl.sh"
fi
rm -rf "$stage_d"
else
countRunTimes
db_maxmind "$ver"
db_provenance "$ver"
db_ipinfo
[[ $mode_lite -eq 0 ]]&&db_scamalytics "$ver"||scamalytics=()
db_ipregistry "$ver"
db_ipapi "$ver"
[[ $mode_lite -eq 0 ]]&&db_abuseipdb "$ver"||abuseipdb=()
[[ $mode_lite -eq 0 ]]&&db_ip2location "$ver"||ip2location=()
db_proxycheck "$ver"
[[ $mode_lite -eq 0 ]]&&db_ipdata "$ver"||ipdata=()
MediaUnlockTest_TikTok "$ver"
MediaUnlockTest_DisneyPlus "$ver"
MediaUnlockTest_Netflix "$ver"
MediaUnlockTest_YouTube_Premium "$ver"
MediaUnlockTest_PrimeVideo_Region "$ver"
MediaUnlockTest_Reddit "$ver"
MediaUnlockTest_InstagramAudio "$ver"
MediaUnlockTest_Meta "$ver"
MediaUnlockTest_Spotify "$ver"
OpenAITest "$ver"
if [ "$mode_skip_mail" -eq 1 ];then
smail[skipped]=1
else
check_mail "$ver"
[[ $ver -eq 4 ]]&&check_dnsbl "$IP"
fi
fi
[ "${mode_json:-0}" -eq 0 ]&&[ -t 2 ]&&echo -ne "$Font_LineClear" 1>&2
if [ $ver -eq 4 ]||[[ $IPV4work -eq 0 || $IPV4check -eq 0 ]];then
for ((i=0; i<ADLines; i++));do
echo -ne "$Font_LineUp" 1>&2
echo -ne "$Font_LineClear" 1>&2
done
fi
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
}"""

NEW_ENTRYPOINT = r"""generate_random_user_agent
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
check_connectivity
read_ref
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
ADLines=0
[[ $IPV4work -ne 0 && $IPV4check -ne 0 ]]&&check_IP "$IPV4" 4
[[ $IPV6work -ne 0 && $IPV6check -ne 0 ]]&&check_IP "$IPV6" 6
_emit_json_outputs"""

NEW_SHOW_MEDIA = r"""_fmt_media_stat(){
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
_fmt_media_row "TikTok"   "${tiktok[ustatus]}"  "${tiktok[uregion]}"  "${tiktok[utype]}"  "ChatGPT" "${chatgpt[ustatus]}"         "${chatgpt[uregion]}"         "${chatgpt[utype]}"
_fmt_media_row "Disney+"  "${disney[ustatus]}"  "${disney[uregion]}"  "${disney[utype]}"  "Reddit"  "${reddit[ustatus]}"          "${reddit[uregion]}"          "${reddit[utype]}"
_fmt_media_row "Netflix"  "${netflix[ustatus]}" "${netflix[uregion]}" "${netflix[utype]}" "IGAudio" "${instagram_audio[ustatus]}" "${instagram_audio[uregion]}" "${instagram_audio[utype]}"
_fmt_media_row "Youtube"  "${youtube[ustatus]}" "${youtube[uregion]}" "${youtube[utype]}" "Meta"    "${meta[ustatus]}"            "${meta[uregion]}"            "${meta[utype]}"
_fmt_media_row "AmazonPV" "${amazon[ustatus]}"  "${amazon[uregion]}"  "${amazon[utype]}"  "Spotify" "${spotify[ustatus]}"         "${spotify[uregion]}"         "${spotify[utype]}"
}"""

NEW_SHOW_AD = """show_ad(){
ADLines=0
}"""


def replace_bash_function(text: str, func_name: str, replacement: str) -> str:
    """Replace a top-level bash function definition up to its matching closing brace line."""
    lines = text.split("\n")
    start_re = re.compile(rf"^(?:function\s+)?{re.escape(func_name)}\s*\(\)\s*\{{")
    start_idx = None
    for i, line in enumerate(lines):
        if start_re.match(line):
            start_idx = i
            break
    if start_idx is None:
        raise RuntimeError(f"Could not find function {func_name}() in ip.sh")

    depth = 0
    end_idx = None
    for i in range(start_idx, len(lines)):
        cleaned = re.sub(r"'[^']*'", "", lines[i])
        cleaned = cleaned.replace("\\\\", "")
        cleaned = re.sub(r"\\[{}]", "", cleaned)
        depth += cleaned.count("{") - cleaned.count("}")
        if depth == 0:
            end_idx = i
            break
    if end_idx is None:
        raise RuntimeError(f"Could not find matching closing brace for {func_name}()")

    new_lines = lines[:start_idx] + replacement.split("\n") + lines[end_idx + 1 :]
    return "\n".join(new_lines)


def remove_bash_function_if_present(text: str, func_name: str) -> str:
    start_re = re.compile(rf"^(?:function\s+)?{re.escape(func_name)}\s*\(\)\s*\{{", re.MULTILINE)
    if not start_re.search(text):
        return text
    lines = text.split("\n")
    start_idx = next(i for i, line in enumerate(lines) if start_re.match(line))
    depth = 0
    end_idx = None
    for i in range(start_idx, len(lines)):
        cleaned = re.sub(r"'[^']*'", "", lines[i])
        cleaned = cleaned.replace("\\\\", "")
        cleaned = re.sub(r"\\[{}]", "", cleaned)
        depth += cleaned.count("{") - cleaned.count("}")
        if depth == 0:
            end_idx = i
            break
    if end_idx is None:
        raise RuntimeError(f"Could not find matching closing brace for {func_name}()")
    return "\n".join(lines[:start_idx] + lines[end_idx + 1 :])


def patch_content(source: str) -> str:
    text = source.replace("\r\n", "\n").replace("\r", "\n")

    # Idempotency cleanup
    text = re.sub(
        r'^local ipreg_cc ipreg_rc ipreg_rn\n(?:.*\n){0,12}?fi\nfi\n',
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r'^local ipreg_rc ipreg_rn\nipreg_rc=.*\nipreg_rn=.*\nif \[\[ \$\{ipregistry\[countrycode\]\} == "CN" \]\];then\n(?:.*\n){5}fi\n',
        "",
        text,
        flags=re.MULTILINE,
    )
    for fn in (
        "_strip_ctrl",
        "_jstr",
        "_cleanup_all",
        "_init_work_root",
        "_mktemp_dir",
        "_mktemp_file",
        "_utf8_width",
        "_utf8_trunc",
        "_expand_ipv6",
        "_mask_prefix",
        "_mask_ptr",
        "_mask_text_ip",
        "db_provenance",
        "db_proxycheck",
        "db_dbip",
        "db_ipwhois",
        "_norm_org",
        "_show_provenance",
        "_emit_json_outputs",
        "show_progress_bar_",
        "kill_progress_bar",
        "_start_stage_bar",
        "_save_assoc",
        "_save_assoc_keys",
        "_load_assoc",
        "_probe_smtp_mx",
        "check_mail",
        "_dnsbl_classify",
        "_dnsbl_check_one",
        "_dnsbl_check_spamhaus",
        "check_dnsbl_parallel",
        "check_dnsbl",
        "Check_DNS_1",
        "Check_DNS_2",
        "Check_DNS_3",
        "show_type_lite",
        "_extract_tiktok_region",
        "MediaUnlockTest_InstagramAudio",
        "MediaUnlockTest_Meta",
        "MediaUnlockTest_Spotify",
        "_fmt_media_stat",
        "_fmt_media_reg",
        "_fmt_media_type",
        "_fmt_media_row",
    ):
        text = remove_bash_function_if_present(text, fn)
    text = re.sub(r'^Font_Gray="\\033\[90m"\n', "", text, flags=re.MULTILINE)
    text = re.sub(r'^Back_Gray="\\033\[100m"\n', "", text, flags=re.MULTILINE)
    text = re.sub(r"^smedia\[v4only\]=.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^sbasic\[(?:netblock|bgphist|rdns|lease|stable|now|asns|fcrdns_ok|fcrdns_no|noptr|ptr_dyn)\]=.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^sinfo\[l?(?:social|stage_db|stage_media|stage_mail)\]=.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^smail\[(?:skipped|proxy_skip|hits|v4only)\]=.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(r'^"            -S                             Skip email & DNSBL check.*\n', "", text, flags=re.MULTILINE)
    text = re.sub(r'^declare _WORK_ROOT=""\n', "", text, flags=re.MULTILINE)
    text = re.sub(r"^declare -a JSON_RESULTS=\(\)\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^declare mode_skip_mail=0\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^declare CONCURRENT_STAGE=0\n", "", text, flags=re.MULTILINE)
    text = re.sub(r'^declare iface=""\n', "", text, flags=re.MULTILINE)
    text = re.sub(r'^declare xproxy=""\n', "", text, flags=re.MULTILINE)
    text = re.sub(r'^declare -a services=\(.*\)\n', "", text, flags=re.MULTILINE)
    text = re.sub(r"^declare -A (?:smaildetail|prov|proxycheck|dbip|ipwhois|instagram_audio|meta|spotify)\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^db_provenance \$2\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^_show_provenance\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^MediaUnlockTest_(?:InstagramAudio|Meta|Spotify) \$2\n", "", text, flags=re.MULTILINE)
    text = re.sub(r'^basic_updates\+=".Info \|= \. \* \{ Provenance: .*?\n', "", text, flags=re.MULTILINE)
    text = re.sub(
        r'^media_updates\+=".Media \|= \. \* \{ (?:InstagramAudio|Meta|Spotify): .*?\n',
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(r"^_emit_json_outputs\n", "", text, flags=re.MULTILINE)
    text = re.sub(
        r"^# =+\n# Project:   IPQuality.*?\n# =+\n",
        "",
        text,
        count=1,
        flags=re.MULTILINE | re.DOTALL,
    )

    # 00. Insert AGPL-3.0 modification notice right after shebang (AGPLv3 Section 5(a))
    agpl_notice = (
        "# ==============================================================================\n"
        "# Project:   IPQuality (https://github.com/mihomoQ/IPQuality)\n"
        "# Upstream:  https://github.com/xykt/IPQuality (AGPL-3.0 commit 7eb9bd0, 2026-12-09)\n"
        "# Copyright: (C) 2023-2026 xykt (https://github.com/xykt)\n"
        "# Modified:  2026-12-24 by mihomoQ (ad-free, RDAP, ProxyCheck, media/mail/DNSBL)\n"
        "# License:   GNU Affero General Public License v3.0 (AGPL-3.0) - see LICENSE\n"
        "# ==============================================================================\n"
    )
    if not text.startswith("#!/bin/bash\n"):
        raise RuntimeError("ip.sh must start with #!/bin/bash")
    text = "#!/bin/bash\n" + agpl_notice + text[len("#!/bin/bash\n"):]

    # 0. Update script_version (never downgrade if upstream releases a newer date), GitHub URL, and hide noisy bash line in show_head
    def _bump_ver(m: re.Match[str]) -> str:
        up_ver = m.group(1)
        chosen = up_ver if up_ver > PATCH_VERSION else PATCH_VERSION
        return f'script_version="{chosen}"'

    text, ver_cnt = re.subn(
        r'^script_version="(v\d{4}-\d{2}-\d{2})"$',
        _bump_ver,
        text,
        count=1,
        flags=re.MULTILINE,
    )
    if ver_cnt != 1:
        raise RuntimeError("Could not find script_version=\"vYYYY-MM-DD\" in ip.sh")

    text = text.replace(
        'shead[git]="https://github.com/xykt/IPQuality"',
        f'shead[git]="{FORK_GIT_URL}"',
    )
    text = text.replace(
        'https://raw.githubusercontent.com/xykt/IPQuality/main/ref/upgrade_bash.sh',
        'https://raw.githubusercontent.com/mihomoQ/IPQuality/main/ref/upgrade_bash.sh',
    )
    text = re.sub(
        r'^"(?:Interactive Interface:|交互界面：)[^\n]*IP\.Check\.Place[^\n]*"\n',
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r'^"            -M                             Interactive interface[^\n]*"\n',
        "",
        text,
        flags=re.MULTILINE,
    )
    text = text.replace(
        'bash <(curl -sL https://IP.Check.Place) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-x proxy] [-y] [-E] [-M]',
        'bash <(curl -sL https://ba.sh/IPQuality) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-S] [-x proxy] [-y] [-E]',
    )
    text = text.replace(
        'bash <(curl -sL https://ba.sh/IPQuality) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-x proxy] [-y] [-E] [-M]',
        'bash <(curl -sL https://ba.sh/IPQuality) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-S] [-x proxy] [-y] [-E]',
    )
    text = text.replace(
        'bash <(curl -sL https://ba.sh/IPQuality) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-S] [-x proxy] [-y] [-E] [-M]',
        'bash <(curl -sL https://ba.sh/IPQuality) [-4] [-6] [-f] [-h] [-i iface] [-j] [-l language] [-n] [-o outputpath] [-p] [-S] [-x proxy] [-y] [-E]',
    )
    p_help_anchor = '"            -p                             Privacy mode - no generate report link     隐私模式：不生成报告链接"\n'
    s_help_line = '"            -S                             Skip email & DNSBL check                   跳过邮局与黑名单检测"\n'
    if p_help_anchor in text:
        text = text.replace(p_help_anchor, p_help_anchor + s_help_line, 1)
    text, en_bash_cnt = re.subn(
        r'^(shead\[ver\]="Version: \$script_version"\n)shead\[bash\]=".*"$',
        rf'\1shead[bash]="{FORK_BASH_EN}"',
        text,
        count=1,
        flags=re.MULTILINE,
    )
    text, cn_bash_cnt = re.subn(
        r'^(shead\[ver\]="脚本版本：\$script_version"\n)shead\[bash\]=".*"$',
        rf'\1shead[bash]="{FORK_BASH_CN}"',
        text,
        count=1,
        flags=re.MULTILINE,
    )
    if en_bash_cnt != 1 or cn_bash_cnt != 1:
        raise RuntimeError(f"Could not update EN/CN shead[bash] in ip.sh (en={en_bash_cnt}, cn={cn_bash_cnt})")
    if 'if [[ -n ${shead[bash]} ]];then\n' not in text:
        text = text.replace(
            'calc_padding "${shead[bash]}" 72\n'
            'echo -ne "\\r$PADDING${shead[bash]}\\n"\n',
            'if [[ -n ${shead[bash]} ]];then\n'
            'calc_padding "${shead[bash]}" 72\n'
            'echo -ne "\\r$PADDING${shead[bash]}\\n"\n'
            'fi\n',
            1,
        )

    # 0b. Define dark-gray font/badge colors and v4only media status labels (EN/CN)
    if 'Back_White="\\033[47m"\n' not in text:
        raise RuntimeError("Could not find Back_White definition in ip.sh")
    text = text.replace(
        'Back_White="\\033[47m"\n',
        'Back_White="\\033[47m"\nFont_Gray="\\033[90m"\nBack_Gray="\\033[100m"\n',
        1,
    )
    # 0b2. Make Section 4 N/A ("无" / "N/A") dark gray instead of green
    text = text.replace(
        'sfactor[na]="$Font_Green$Font_B N/A$Font_Suffix"\n',
        'sfactor[na]="$Font_Gray$Font_B N/A$Font_Suffix"\n',
    )
    text = text.replace(
        'sfactor[na]="$Font_Green$Font_B 无 $Font_Suffix"\n',
        'sfactor[na]="$Font_Gray$Font_B 无 $Font_Suffix"\n',
    )
    # 0b3. Clean Section 1 headings (drop database parenthetical since Section 1 merges Maxmind + RDAP/BGP + DNS)
    for old_b, new_b in [
        (
            'sbasic[title]="1. Basic Information (${Font_I}Maxmind Database$Font_Suffix)"\n',
            'sbasic[title]="1. Basic Information"\n',
        ),
        (
            'sbasic[title_lite]="1. Basic Information (${Font_I}IPinfo Database$Font_Suffix)"\n',
            'sbasic[title_lite]="1. Basic Information (Lite)"\n',
        ),
        (
            'sbasic[title]="一、基础信息（${Font_I}Maxmind 数据库$Font_Suffix）"\n',
            'sbasic[title]="一、基础信息"\n',
        ),
        (
            'sbasic[title_lite]="一、基础信息（${Font_I}IPinfo 数据库$Font_Suffix）"\n',
            'sbasic[title_lite]="一、基础信息 (Lite)"\n',
        ),
    ]:
        if old_b in text:
            text = text.replace(old_b, new_b, 1)
        elif new_b not in text:
            raise RuntimeError(f"Could not find sbasic title anchor: {old_b.strip()}")
    en_idc = 'smedia[idc]="  $Back_Yellow$Font_White IDC $Font_Suffix  "\n'
    cn_idc = 'smedia[idc]=" $Back_Yellow$Font_White 机房 $Font_Suffix  "\n'
    if en_idc not in text or cn_idc not in text:
        raise RuntimeError("Could not find smedia[idc] anchors in ip.sh")
    text = text.replace(en_idc, en_idc + 'smedia[v4only]=" $Back_Gray$Font_White v4Only $Font_Suffix"\n', 1)
    text = text.replace(cn_idc, cn_idc + 'smedia[v4only]="$Back_Gray$Font_White 仅IPv4 $Font_Suffix"\n', 1)

    # 0c. Define social platform & concurrent stage progress labels (EN/CN)
    en_sinfo_ai = 'sinfo[ai]="Checking AI provider "\n'
    en_sinfo_lai = "sinfo[lai]=21\n"
    cn_sinfo_ai = 'sinfo[ai]="正在检测AI服务商 "\n'
    cn_sinfo_lai = "sinfo[lai]=17\n"
    for anchor in (en_sinfo_ai, en_sinfo_lai, cn_sinfo_ai, cn_sinfo_lai):
        if anchor not in text:
            raise RuntimeError(f"Could not find sinfo anchor in ip.sh: {anchor.strip()}")
    text = text.replace(
        en_sinfo_ai,
        en_sinfo_ai
        + 'sinfo[social]="Checking social media "\n'
        + 'sinfo[stage_db]="Checking IP databases "\n'
        + 'sinfo[stage_media]="Checking media, social & AI "\n'
        + 'sinfo[stage_mail]="Checking email & DNSBL "\n',
        1,
    )
    text = text.replace(
        en_sinfo_lai,
        en_sinfo_lai
        + "sinfo[lsocial]=22\n"
        + "sinfo[lstage_db]=22\n"
        + "sinfo[lstage_media]=28\n"
        + "sinfo[lstage_mail]=23\n",
        1,
    )
    text = text.replace(
        cn_sinfo_ai,
        cn_sinfo_ai
        + 'sinfo[social]="正在检测社交平台 "\n'
        + 'sinfo[stage_db]="正在并发检测IP数据库 "\n'
        + 'sinfo[stage_media]="正在并发检测解锁服务 "\n'
        + 'sinfo[stage_mail]="正在并发检测邮局与黑名单 "\n',
        1,
    )
    text = text.replace(
        cn_sinfo_lai,
        cn_sinfo_lai
        + "sinfo[lsocial]=17\n"
        + "sinfo[lstage_db]=21\n"
        + "sinfo[lstage_media]=21\n"
        + "sinfo[lstage_mail]=25\n",
        1,
    )

    # 0c2. Strip hidden U+200B from smail[blocked] & add Batch B mail/DNSBL labels (EN/CN)
    text = text.replace("\u200b", "")
    en_mail_blk = 'smail[blacklisted]="$Font_Suffix${Font_Red}Blacklisted $Font_B"\n'
    cn_mail_blk = 'smail[blacklisted]="$Font_Suffix$Font_Red黑名单 $Font_B"\n'
    if en_mail_blk not in text or cn_mail_blk not in text:
        raise RuntimeError("Could not find smail[blacklisted] anchors in ip.sh")
    text = text.replace(
        en_mail_blk,
        en_mail_blk
        + 'smail[skipped]="${Font_Gray}Skipped (-S)$Font_Suffix"\n'
        + 'smail[proxy_skip]="${Font_Gray}Skipped (HTTP proxy)$Font_Suffix"\n'
        + 'smail[hits]="Listed: "\n'
        + 'smail[v4only]="${Font_Gray}IPv4 only$Font_Suffix"\n',
        1,
    )
    text = text.replace(
        cn_mail_blk,
        cn_mail_blk
        + 'smail[skipped]="${Font_Gray}已跳过 (-S)$Font_Suffix"\n'
        + 'smail[proxy_skip]="${Font_Gray}代理模式跳过$Font_Suffix"\n'
        + 'smail[hits]="命中列表："\n'
        + 'smail[v4only]="${Font_Gray}仅支持IPv4$Font_Suffix"\n',
        1,
    )

    # 0d. Update Section 5 title to include social platforms (EN/CN)
    for old_t, new_t in [
        (
            'smedia[title]="5. Accessibility check for media and AI services"\n',
            'smedia[title]="5. Accessibility check for media, social and AI services"\n',
        ),
        (
            'smedia[title]="五、流媒体及AI服务解锁检测"\n',
            'smedia[title]="五、流媒体、社交及AI服务解锁检测"\n',
        ),
    ]:
        if old_t in text:
            text = text.replace(old_t, new_t, 1)
        elif new_t not in text:
            raise RuntimeError(f"Could not find smedia[title] anchor: {old_t.strip()}")

    # 0e. Define Section 1 provenance labels (EN/CN, exact 24-col alignment)
    en_org_anchor = 'sbasic[org]="Organization:           "\n'
    cn_org_anchor = 'sbasic[org]="组织：                  "\n'
    if en_org_anchor not in text or cn_org_anchor not in text:
        raise RuntimeError("Could not find sbasic[org] anchors in ip.sh")
    text = text.replace(
        en_org_anchor,
        en_org_anchor
        + 'sbasic[netblock]="Netblock:               "\n'
        + 'sbasic[lease]="Lease"\n',
        1,
    )
    text = text.replace(
        cn_org_anchor,
        cn_org_anchor
        + 'sbasic[netblock]="网段归属：              "\n'
        + 'sbasic[lease]="租赁"\n',
        1,
    )

    # 0f. Fix install_dependencies missing return after ERRORcode=3, check_connectivity $CurlARG, and progress/concurrency helpers
    old_err3 = 'if [ $(id -u) -ne 0 ]&&! sudo -v >/dev/null 2>&1;then\nERRORcode=3\nfi\n'
    new_err3 = 'if [ $(id -u) -ne 0 ]&&! sudo -v >/dev/null 2>&1;then\nERRORcode=3\nreturn 1\nfi\n'
    if old_err3 in text:
        text = text.replace(old_err3, new_err3, 1)
    text = text.replace(
        'http_code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout "$timeout" "$url" 2>/dev/null)\n',
        'http_code=$(curl $CurlARG -s -o /dev/null -w "%{http_code}" --connect-timeout "$timeout" "$url" 2>/dev/null)\n',
    )
    text = replace_bash_function(text, "show_progress_bar", NEW_PROGRESS_FUNCS)

    # 1. Insert associative array & state declarations right after declare -A chatgpt
    if "declare -A chatgpt\n" not in text:
        raise RuntimeError("Could not find 'declare -A chatgpt' in ip.sh")
    text = text.replace(
        "declare -A chatgpt\n",
        f"declare -A chatgpt\n{NEW_DECLARATIONS}\n",
        1,
    )

    # 1b. Insert clean-room RDAP/BGP/PTR provenance functions right before db_maxmind()
    if "\ndb_maxmind(){\n" not in text:
        raise RuntimeError("Could not find db_maxmind() in ip.sh")
    text = text.replace(
        "\ndb_maxmind(){\n",
        f"\n{NEW_PROVENANCE_FUNCS}\ndb_maxmind(){{\n",
        1,
    )

    # 1b2. Preserve $CurlARG (especially -x proxy) on IPv6 in db_ipinfo & db_dbip, and skip unused iso3166 fetch in full mode
    old_ipinfo_curl = (
        'if [[ $IP == *:* ]];then\n'
        'local RESPONSE=$(curl -Ls -m 10 "https://ipinfo.io/widget/demo/$IP")\n'
        'else\n'
        'local RESPONSE=$(curl $CurlARG -Ls -m 10 "https://ipinfo.io/widget/demo/$IP")\n'
        'fi\n'
    )
    new_ipinfo_curl = (
        'local tmpcurlarg="$CurlARG"\n'
        'if [[ $IP == *:* && "$iface" == *:* ]];then\n'
        'tmpcurlarg="$usePROXY"\n'
        'fi\n'
        'local RESPONSE=$(curl $tmpcurlarg -Ls -m 10 "https://ipinfo.io/widget/demo/$IP")\n'
    )
    if old_ipinfo_curl in text:
        text = text.replace(old_ipinfo_curl, new_ipinfo_curl, 1)
    old_iso_block = (
        'local ISO3166=$(curl -sL -m 10 "${rawgithub}main/ref/iso3166.json")\n'
        'ipinfo[asn]=$(echo "$RESPONSE"|jq -r \'.data.asn.asn\'|sed \'s/^AS//\')\n'
        'ipinfo[org]=$(echo "$RESPONSE"|jq -r \'.data.asn.name\')\n'
        'ipinfo[city]=$(echo "$RESPONSE"|jq -r \'.data.city\')\n'
        'ipinfo[post]=$(echo "$RESPONSE"|jq -r \'.data.postal\')\n'
        'ipinfo[timezone]=$(echo "$RESPONSE"|jq -r \'.data.timezone\')\n'
        'local tmp_str=$(echo "$RESPONSE"|jq -r \'.data.loc\')\n'
        'ipinfo[lat]=$(echo "$tmp_str"|cut -d\',\' -f1)\n'
        'ipinfo[lon]=$(echo "$tmp_str"|cut -d\',\' -f2)\n'
        'ipinfo[countrycode]=$(echo "$RESPONSE"|jq -r \'.data.country\')\n'
        'ipinfo[country]=$(echo "$ISO3166"|jq --arg code "${ipinfo[countrycode]}" -r \'.[] | select(.["alpha-2"] == $code) | .name\')\n'
        'ipinfo[continent]=$(echo "$ISO3166"|jq --arg code "${ipinfo[countrycode]}" -r \'.[] | select(.["alpha-2"] == $code) | .region\')\n'
        'ipinfo[regcountrycode]=$(echo "$RESPONSE"|jq -r \'.data.abuse.country\')\n'
        'ipinfo[regcountry]=$(echo "$ISO3166"|jq --arg code "${ipinfo[regcountrycode]}" -r \'.[] | select(.["alpha-2"] == $code) | .name\')\n'
    )
    new_iso_block = (
        'local ISO3166=""\n'
        '[[ $mode_lite -eq 1 ]]&&ISO3166=$(curl $tmpcurlarg -sL -m 10 "${rawgithub}main/ref/iso3166.json")\n'
        'ipinfo[asn]=$(echo "$RESPONSE"|jq -r \'.data.asn.asn\'|sed \'s/^AS//\')\n'
        'ipinfo[org]=$(echo "$RESPONSE"|jq -r \'.data.asn.name\')\n'
        'ipinfo[city]=$(echo "$RESPONSE"|jq -r \'.data.city\')\n'
        'ipinfo[post]=$(echo "$RESPONSE"|jq -r \'.data.postal\')\n'
        'ipinfo[timezone]=$(echo "$RESPONSE"|jq -r \'.data.timezone\')\n'
        'local tmp_str=$(echo "$RESPONSE"|jq -r \'.data.loc\')\n'
        'ipinfo[lat]=$(echo "$tmp_str"|cut -d\',\' -f1)\n'
        'ipinfo[lon]=$(echo "$tmp_str"|cut -d\',\' -f2)\n'
        'ipinfo[countrycode]=$(echo "$RESPONSE"|jq -r \'.data.country\')\n'
        'ipinfo[regcountrycode]=$(echo "$RESPONSE"|jq -r \'.data.abuse.country\')\n'
        'if [[ -n $ISO3166 ]]&&printf \'%s\' "$ISO3166"|jq . >/dev/null 2>&1;then\n'
        'ipinfo[country]=$(printf \'%s\' "$ISO3166"|jq --arg code "${ipinfo[countrycode]}" -r \'.[] | select(.["alpha-2"] == $code) | .name\')\n'
        'ipinfo[continent]=$(printf \'%s\' "$ISO3166"|jq --arg code "${ipinfo[countrycode]}" -r \'.[] | select(.["alpha-2"] == $code) | .region\')\n'
        'ipinfo[regcountry]=$(printf \'%s\' "$ISO3166"|jq --arg code "${ipinfo[regcountrycode]}" -r \'.[] | select(.["alpha-2"] == $code) | .name\')\n'
        'fi\n'
    )
    if old_iso_block in text:
        text = text.replace(old_iso_block, new_iso_block, 1)

    # 1b3. Insert db_proxycheck() right before db_ipdata() (replaces broken db_dbip + fragile db_ipwhois)
    if "\ndb_ipdata(){\n" not in text:
        raise RuntimeError("Could not find db_ipdata() in ip.sh")
    text = text.replace(
        "\ndb_ipdata(){\n",
        f"\n{NEW_PROXYCHECK_FUNC}\ndb_ipdata(){{\n",
        1,
    )

    # 1c. Hook _show_provenance right after Organization line in both show_basic() and show_basic_lite()
    for basic_anchor in (
        'echo -ne "\\r$Font_Cyan${sbasic[asn]}${sbasic[noasn]}$Font_Suffix\\n"\nfi\n',
    ):
        cnt_hook = text.count(basic_anchor)
        if cnt_hook != 2:
            raise RuntimeError(f"Expected 2 show_basic/show_basic_lite org anchors, found {cnt_hook}")
        text = text.replace(basic_anchor, basic_anchor + "_show_provenance\n")

    # 1d. Fix broken check.place map shortlink -> direct Google Maps pin URL (drop unused radius requirement)
    text = replace_bash_function(text, "generate_googlemap_url", NEW_GOOGLEMAP_FUNC)

    # 1e. Normalize ipregistry CN-HK / CN-MO SARs to ISO 3166-1 HK / MO (real mainland provinces stay CN)
    ipreg_cc_anchor = "ipregistry[countrycode]=$(echo \"$RESPONSE\"|jq -r '.location.country.code')\n"
    if ipreg_cc_anchor not in text:
        raise RuntimeError("Could not find ipregistry[countrycode] anchor in ip.sh")
    ipreg_sar_patch = (
        'local ipreg_cc ipreg_rc ipreg_rn\n'
        'ipreg_cc="${ipregistry[countrycode]^^}"\n'
        'ipreg_rc=$(echo "$RESPONSE"|jq -r \'.location.region.code // empty\')\n'
        'ipreg_rn=$(echo "$RESPONSE"|jq -r \'.location.region.name // empty\')\n'
        'ipreg_rc="${ipreg_rc^^}"\n'
        'ipreg_rn="${ipreg_rn,,}"\n'
        'if [[ "$ipreg_cc" == "CN" ]];then\n'
        'if [[ "$ipreg_rc" == "CN-HK" || "$ipreg_rc" == "CN-91" || "$ipreg_rc" == "HK" || "$ipreg_rc" == "91" || "$ipreg_rn" == *"hong kong"* || "$ipreg_rn" == *"香港"* ]];then\n'
        'ipregistry[countrycode]="HK"\n'
        'elif [[ "$ipreg_rc" == "CN-MO" || "$ipreg_rc" == "CN-92" || "$ipreg_rc" == "MO" || "$ipreg_rc" == "92" || "$ipreg_rn" == *"macao"* || "$ipreg_rn" == *"macau"* || "$ipreg_rn" == *"澳门"* || "$ipreg_rn" == *"澳門"* ]];then\n'
        'ipregistry[countrycode]="MO"\n'
        'fi\n'
        'fi\n'
    )
    text = text.replace(ipreg_cc_anchor, ipreg_cc_anchor + ipreg_sar_patch, 1)

    # 1f. Harden DNS unlock helpers (skip on proxy, +time=1 +tries=1, public cross-check, 198.18/15 fake-IP)
    text = replace_bash_function(text, "Check_DNS_IP", NEW_CHECK_DNS_FUNCS)

    # 2a. Fix upstream bugs in TikTok, Disney+, Netflix, YouTube, and AmazonPV
    text = replace_bash_function(text, "MediaUnlockTest_TikTok", NEW_TIKTOK_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_DisneyPlus", NEW_DISNEY_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_Netflix", NEW_NETFLIX_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_YouTube_Premium", NEW_YOUTUBE_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_PrimeVideo_Region", NEW_AMAZON_FUNC)

    # 2b. Replace MediaUnlockTest_Reddit with fixed Reddit + InstagramAudio, Meta, Spotify
    text = replace_bash_function(text, "MediaUnlockTest_Reddit", NEW_MEDIA_FUNCS)

    # 2c. Replace OpenAITest cleanly (chatgpt.com trace/DNS, favicon 200-only override, empty country guard)
    text = replace_bash_function(text, "OpenAITest", NEW_OPENAI_FUNC)

    # 3. Replace mail/DNSBL (parallel ESMTP + 40 active IPv4 RBLs + direct Spamhaus fail-closed + hit list), show_type, show_score, factor renderers, show_media, show_mail
    text = replace_bash_function(text, "check_email_service", NEW_MAIL_DNSBL_FUNCS)
    text = replace_bash_function(text, "show_type", NEW_SHOW_TYPE_FUNCS)
    text = replace_bash_function(text, "show_score", NEW_SHOW_SCORE_FUNC)
    text = replace_bash_function(text, "format_factor", NEW_FORMAT_FACTOR)
    text = replace_bash_function(text, "show_factor", NEW_SHOW_FACTOR)
    text = replace_bash_function(text, "show_factor_lite", NEW_SHOW_FACTOR_LITE)
    text = replace_bash_function(text, "show_media", NEW_SHOW_MEDIA)
    text = replace_bash_function(text, "show_mail", NEW_SHOW_MAIL)
    text = replace_bash_function(text, "get_opts", NEW_GET_OPTS_FUNC)
    text = replace_bash_function(text, "read_ref", NEW_READ_REF)

    # 4. Neutralize show_ad() and standalone show_ad calls
    text = replace_bash_function(text, "show_ad", NEW_SHOW_AD)
    text = re.sub(r"^[ \t]*show_ad[ \t]*;?[ \t]*$", "ADLines=0", text, flags=re.MULTILINE)

    # 5. Replace check_IP() with safe stage concurrency (Stage 1a/1b DBs, Stage 2 Media/Social/AI, Stage 3 Mail+DNSBL / -S)
    text = replace_bash_function(text, "check_IP", NEW_CHECK_IP_FUNC)

    # 6. Sanitize untrusted strings in save_json() + strip ANSI before brackets for all Region fields
    for field_expr in (
        '${shead[bash]:-null}',
        '${shead[git]:-null}',
        '${shead[time_raw]:-null}',
        '${script_version:-null}',
        '${maxmind[asn]:-null}',
        '${maxmind[org]:-null}',
        '${maxmind[lat]:-null}',
        '${maxmind[lon]:-null}',
        '${maxmind[dms]:-null}',
        '${maxmind[map]:-null}',
        '${maxmind[city]:-null}',
        '${maxmind[post]:-null}',
        '${maxmind[subcode]:-null}',
        '${maxmind[sub]:-null}',
        '${maxmind[countrycode]:-null}',
        '${maxmind[country]:-null}',
        '${maxmind[continentcode]:-null}',
        '${maxmind[continent]:-null}',
        '${maxmind[regcountrycode]:-null}',
        '${maxmind[regcountry]:-null}',
        '${maxmind[timezone]:-null}',
        '${ipinfo[asn]:-null}',
        '${ipinfo[org]:-null}',
        '${ipinfo[lat]:-null}',
        '${ipinfo[lon]:-null}',
        '${ipinfo[dms]:-null}',
        '${ipinfo[map]:-null}',
        '${ipinfo[city]:-null}',
        '${ipinfo[post]:-null}',
        '${ipinfo[countrycode]:-null}',
        '${ipinfo[country]:-null}',
        '${ipinfo[continent]:-null}',
        '${ipinfo[regcountrycode]:-null}',
        '${ipinfo[regcountry]:-null}',
        '${ipinfo[timezone]:-null}',
        '${ip2location[score]:-null}',
        '${scamalytics[score]:-null}',
        '${ipapi[score]:-null}',
        '${abuseipdb[score]:-null}',
        '${ipqs[ipqs]:-null}',
        '${proxycheck[score]:-null}',
    ):
        old_s = f'\\"{field_expr}\\"'
        new_s = f'\\"$(_jstr "{field_expr}")\\"'
        if old_s in text:
            text = text.replace(old_s, new_s)

    # 6b. Replace DBIP / IPWHOIS JSON Score & Factor entries with ProxyCheck
    text, pc_score_cnt = re.subn(
        r'^score_updates\+=".Score \|= \. \+ \{ (?:DBIP|ProxyCheck): .*?\n',
        'score_updates+=".Score |= . + { ProxyCheck: \\"$(_jstr "${proxycheck[score]:-null}")\\" } | "\n',
        text,
        count=1,
        flags=re.MULTILINE,
    )
    if pc_score_cnt != 1:
        raise RuntimeError(f"Could not replace Score DBIP/ProxyCheck in save_json() (cnt={pc_score_cnt})")
    text = re.sub(
        r'^factor_updates\+=\$\(factor_bool "\$\{ipwhois\[[^\]]+\]\}" "IPWHOIS" "[^"]+"\)\n',
        "",
        text,
        flags=re.MULTILINE,
    )
    for fk, jf in (
        ("countrycode", "CountryCode"),
        ("proxy", "Proxy"),
        ("tor", "Tor"),
        ("vpn", "VPN"),
        ("server", "Server"),
        ("abuser", "Abuser"),
        ("robot", "Robot"),
    ):
        text, pc_fac_cnt = re.subn(
            rf'^factor_updates\+=\$\(factor_bool "\$\{{(?:dbip|proxycheck)\[{fk}\]\}}" "(?:DBIP|ProxyCheck)" "{jf}"\)\n',
            f'factor_updates+=$(factor_bool "${{proxycheck[{fk}]}}" "ProxyCheck" "{jf}")\n',
            text,
            count=1,
            flags=re.MULTILINE,
        )
        if pc_fac_cnt != 1:
            raise RuntimeError(f"Could not replace Factor {jf} DBIP/ProxyCheck in save_json() (cnt={pc_fac_cnt})")

    # 7. Replace media_updates block with _jstr-escaped serialization for all 10 services (prevents jq filter injection)
    old_media_json_re = re.compile(
        r'^(?:media_updates\+=".Media \|= \. \* \{ [^\n]+\n)+',
        re.MULTILINE,
    )
    new_media_json = (
        'media_updates+=".Media |= . * { TikTok: { Status: \\"$(_jstr "$(clean_ansi "${tiktok[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${tiktok[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${tiktok[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { DisneyPlus: { Status: \\"$(_jstr "$(clean_ansi "${disney[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${disney[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${disney[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { Netflix: { Status: \\"$(_jstr "$(clean_ansi "${netflix[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${netflix[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${netflix[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { Youtube: { Status: \\"$(_jstr "$(clean_ansi "${youtube[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${youtube[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${youtube[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { AmazonPrimeVideo: { Status: \\"$(_jstr "$(clean_ansi "${amazon[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${amazon[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${amazon[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { Reddit: { Status: \\"$(_jstr "$(clean_ansi "${reddit[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${reddit[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${reddit[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { ChatGPT: { Status: \\"$(_jstr "$(clean_ansi "${chatgpt[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${chatgpt[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${chatgpt[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { InstagramAudio: { Status: \\"$(_jstr "$(clean_ansi "${instagram_audio[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${instagram_audio[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${instagram_audio[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { Meta: { Status: \\"$(_jstr "$(clean_ansi "${meta[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${meta[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${meta[utype]:-null}")")\\" } } | "\n'
        'media_updates+=".Media |= . * { Spotify: { Status: \\"$(_jstr "$(clean_ansi "${spotify[ustatus]:-null}")")\\", Region: \\"$(_jstr "$(clean_ansi "${spotify[uregion]}"|tr -d \'[]\')")\\", Type: \\"$(_jstr "$(clean_ansi "${spotify[utype]:-null}")")\\" } } | "\n'
    )
    text, mjson_cnt = old_media_json_re.subn(lambda _: new_media_json, text, count=1)
    if mjson_cnt != 1:
        raise RuntimeError(f"Could not replace media_updates block in save_json() (cnt={mjson_cnt})")

    # 7b. Replace upstream mail_updates + final jq call in save_json() with jq --arg Provenance + Mail/DNSBL serialization
    old_mail_json_re = re.compile(
        r'^(?:if \[\[ \$\{smail\[local\]\} -eq 1 \]\];then\n.*?'
        r'ipjson=\$\(echo "\$ipjson"\|jq "\$head_updates\$basic_updates\$type_updates\$score_updates\$factor_updates\$media_updates\$mail_updates\."\)\n'
        r'|local _tmp_json _prov_nb[^\n]*\n.*?^fi\n(?=\}\n))',
        re.MULTILINE | re.DOTALL,
    )
    new_save_json_tail = (
        'local _tmp_json _prov_nb _prov_org\n'
        '_tmp_json=$(printf \'%s\' "$ipjson"|jq "$head_updates$basic_updates$type_updates$score_updates$factor_updates$media_updates.")\n'
        'if [ $? -eq 0 ]&&[ -n "$_tmp_json" ];then\n'
        'ipjson="$_tmp_json"\n'
        'fi\n'
        '_prov_nb=$(_mask_prefix "$(_strip_ctrl "${prov[prefix]}")")\n'
        '_prov_org=$(_mask_text_ip "$(_strip_ctrl "${prov[org]}")" "$IP")\n'
        '_tmp_json=$(printf \'%s\' "$ipjson"|jq --arg nb "$_prov_nb" --arg rir "$(_strip_ctrl "${prov[rir]}")" --arg org "$_prov_org" --arg yr "$(_strip_ctrl "${prov[reg_year]}")" --arg alloc "$(_strip_ctrl "${prov[alloc_type]}")" --arg lease "$(_strip_ctrl "${prov[lease]}")" \'.Info.Provenance = {Netblock:(if $nb=="" then "null" else $nb end), RIR:(if $rir=="" then "null" else $rir end), Org:(if $org=="" then "null" else $org end), RegYear:(if $yr=="" then "null" else $yr end), AllocType:(if $alloc=="" then "null" else $alloc end), Lease:(if $lease=="" then "null" else $lease end)}\')\n'
        'if [ $? -eq 0 ]&&[ -n "$_tmp_json" ];then\n'
        'ipjson="$_tmp_json"\n'
        'fi\n'
        'local _m_port="null" _m_skip="false" _m_svc_body="" _m_det_body="" _ms _msep="" _md _mb\n'
        'if [ "${smail[skipped]:-0}" -eq 1 ];then\n'
        '_m_skip="true"\n'
        'elif [ "${smail[proxy_skip]:-0}" -eq 1 ];then\n'
        '_m_port="null"\n'
        'elif [ "${smail[local]:-0}" -eq 1 ];then\n'
        '_m_port="true"\n'
        'else\n'
        '_m_port="false"\n'
        'fi\n'
        'for _ms in "${services[@]}";do\n'
        '_md="${smaildetail[$_ms]:-}"\n'
        'if [ "${smail[skipped]:-0}" -eq 1 ]||[ "${smail[proxy_skip]:-0}" -eq 1 ];then\n'
        '_md="skipped"; _mb="null"\n'
        'elif [ "$_md" = "ok" ]||[ "${smailstatus[$_ms]:-}" = "true" ];then\n'
        '_md="ok"; _mb="true"\n'
        'elif [ "$_md" = "rejected" ];then\n'
        '_mb="false"\n'
        'else\n'
        '_md="${_md:-unreachable}"; _mb="false"\n'
        'fi\n'
        '_m_svc_body+="${_msep}\\"${_ms}\\":${_mb}"\n'
        '_m_det_body+="${_msep}\\"${_ms}\\":\\"${_md}\\""\n'
        '_msep=","\n'
        'done\n'
        'local _m_svc_json="{${_m_svc_body}}" _m_det_json="{${_m_det_body}}"\n'
        'local _dt="null" _dc="null" _dm="null" _db="null"\n'
        '[[ "${smail[t]:-}" =~ ^[0-9]+$ ]]&&_dt="${smail[t]}"\n'
        '[[ "${smail[c]:-}" =~ ^[0-9]+$ ]]&&_dc="${smail[c]}"\n'
        '[[ "${smail[m]:-}" =~ ^[0-9]+$ ]]&&_dm="${smail[m]}"\n'
        '[[ "${smail[b]:-}" =~ ^[0-9]+$ ]]&&_db="${smail[b]}"\n'
        '_tmp_json=$(printf \'%s\' "$ipjson"|jq --argjson skipped "$_m_skip" --argjson port25 "$_m_port" --argjson svcs "$_m_svc_json" --argjson det "$_m_det_json" --argjson dt "$_dt" --argjson dc "$_dc" --argjson dm "$_dm" --argjson db "$_db" --arg bl "${smail[bl_hits]:-}" --arg mk "${smail[mk_hits]:-}" \'.Mail = ($svcs + {Skipped:$skipped, Port25:$port25, ProviderDetail:$det, DNSBlacklist:{Total:$dt, Clean:$dc, Marked:$dm, Blacklisted:$db, Hits:(if $bl=="" then [] else ($bl|split(",")) end), MarkedHits:(if $mk=="" then [] else ($mk|split(",")) end)}})\')\n'
        'if [ $? -eq 0 ]&&[ -n "$_tmp_json" ];then\n'
        'ipjson="$_tmp_json"\n'
        'fi\n'
    )
    if old_mail_json_re.search(text):
        text = old_mail_json_re.sub(lambda _: new_save_json_tail, text, count=1)
    elif 'local _m_port="null" _m_skip="false"' not in text:
        raise RuntimeError("Could not find save_json mail/jq tail anchor in ip.sh")

    # 8. Replace top-level startup entrypoint (parse opts before network calls, instant -h, parallel v4/v6 IP probe, guarded clear, merged JSON output)
    entry_marker = "\ngenerate_random_user_agent\n"
    entry_idx = text.rfind(entry_marker)
    if entry_idx == -1:
        raise RuntimeError("Could not find top-level entrypoint 'generate_random_user_agent' in ip.sh")
    text = text[: entry_idx + 1] + NEW_ENTRYPOINT + "\n"

    if not text.endswith("\n"):
        text += "\n"

    # Final safety guard: ensure zero sponsor/ad asset URLs remain anywhere in ip.sh
    if re.search(r"ref/(?:ad[^\s\"']*|sponsor)\.ans", text):
        raise RuntimeError("Sponsor/ad .ans reference still remains in ip.sh after patching!")

    return text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Patch upstream xykt/IPQuality ip.sh (no ads + Reddit fix + IGAudio + Meta + Spotify + 5+5 aligned layout)."
    )
    parser.add_argument(
        "script",
        type=Path,
        default=Path("ip.sh"),
        nargs="?",
        help="Path to ip.sh (default: ip.sh)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check whether ip.sh matches the deterministic patch without modifying it.",
    )
    args = parser.parse_args()

    original = args.script.read_bytes().decode("utf-8")
    patched = patch_content(original)

    if args.check:
        if original != patched:
            print(f"{args.script} is not up to date with patch_ipquality.py.", file=sys.stderr)
            return 1
        print(f"{args.script} matches patch_ipquality.py.")
        return 0

    args.script.write_bytes(patched.encode("utf-8"))
    print(f"Patched {args.script} successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
