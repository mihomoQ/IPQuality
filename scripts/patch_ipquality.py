#!/usr/bin/env python3
"""Deterministically patch upstream xykt/IPQuality ip.sh:
1. Remove all sponsor ads (disable show_ad, no ad*.ans / sponsor.ans fetches)
2. Fix upstream MediaUnlockTest_Netflix (403/404 status handling, -z region fallback, empty-region guard),
   MediaUnlockTest_PrimeVideo_Region (IPv6 no-AAAA -> v4 Only while preserving DNS64, timeout -> Failed),
   and MediaUnlockTest_TikTok (STmpresult fallback typo, IPv6 no-AAAA -> v4 Only while preserving DNS64)
3. Fix MediaUnlockTest_Reddit (3-tier Yes/Limited/Block grading matching upstream + clean headers, IPv6 CNAME fix, 200-block guard)
4. Add MediaUnlockTest_InstagramAudio (licensed music should_mute_audio + region + GraphQL fallback,
   unified CN status when muted in CN)
5. Add MediaUnlockTest_Meta (Facebook/Meta GeoIP country with CN/送中 red highlight)
6. Add MediaUnlockTest_Spotify (Spotify availability & region check via spclient validate GET API)
7. Render [CN] in red while sanitizing ANSI before stripping brackets in save_json()
8. Optimize show_media() into a slim 5x2 dual-column layout (5 rows, 71/72 cols, centered divider)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATCH_VERSION = "v2026-12-10"
FORK_GIT_URL = "https://github.com/mihomoQ/IPQuality"

NEW_DECLARATIONS = """declare -A instagram_audio
declare -A meta
declare -A spotify"""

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
STmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -m 10 -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8" -H "Accept-Encoding: gzip" -H "Accept-Language: en" "https://www.tiktok.com/" 2>/dev/null|gunzip 2>/dev/null)
SRegion=$(_extract_tiktok_region "$STmpresult")
if [ -z "$SRegion" ];then
STmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sSL -m 10 -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8" -H "Accept-Encoding: gzip" -H "Accept-Language: en" "https://www.tiktok.com/explore" 2>/dev/null|gunzip 2>/dev/null)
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
disney[ustatus]="${smedia[bad]}"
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
local PreDisneyCookie=$(echo "$Media_Cookie"|sed -n '1p')
local disneycookie=$(echo "$PreDisneyCookie"|sed "s/DISNEYASSERTION/$assertion/g")
local TokenContent
TokenContent=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -sS --max-time 10 -X POST "https://disney.api.edge.bamgrid.com/token" -H "authorization: Bearer ZGlzbmV5JmJyb3dzZXImMS4wLjA.Cu56AgSfBTDag5NiRA81oLHkDZfu5L3CKadnefEAY84" -d "$disneycookie" 2>&1)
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
local fakecontent=$(echo "$Media_Cookie"|sed -n '8p')
local refreshToken=$(printf '%s' "$TokenContent"|jq -r '.refresh_token // empty')
if [ -z "$refreshToken" ];then
disney[ustatus]="${smedia[bad]}"
disney[uregion]="${smedia[nodata]}"
disney[utype]="${smedia[nodata]}"
return
fi
local disneycontent=$(echo "$fakecontent"|sed "s/ILOVEDISNEY/$refreshToken/g")
local tmpresult
tmpresult=$(curl $CurlARG -$1 --user-agent "$UA_Browser" -X POST -sSL --max-time 10 "https://disney.api.edge.bamgrid.com/graph/v1/device/graphql" -H "authorization: ZGlzbmV5JmJyb3dzZXImMS4wLjA.Cu56AgSfBTDag5NiRA81oLHkDZfu5L3CKadnefEAY84" -d "$disneycontent" 2>&1)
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
local region
region=$(grep -oE '"contentRegion":"[A-Za-z]{2}"' <<<"$tmpresult"|head -n 1|sed -E 's/.*"([A-Za-z]{2})"/\1/')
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
elif [[ "$result" =~ ^(CU|IR|KP|SY)$ ]];then
amazon[ustatus]="${smedia[no]}"
amazon[uregion]="  [$result]   "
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
local resp http_code1="" http_code2="" html="" region=""
local resolve_opt=""
if [ "$1" = "6" ];then
local dual_ipv6
dual_ipv6=$(dig AAAA reddit.com +short|grep -m1 ':')
[[ -z $dual_ipv6 ]]&&dual_ipv6=$(dig AAAA dualstack.reddit.map.fastly.net +short|grep -m1 ':')
if [ -n "$dual_ipv6" ];then
resolve_opt="--resolve www.reddit.com:443:[$dual_ipv6]"
else
reddit[ustatus]="${smedia[bad]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
return
fi
fi
resp=$(curl $CurlARG -$1 -sL --http2 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 $resolve_opt --write-out '\n%{http_code}' "https://www.reddit.com/svc/shreddit/reddit-chat" 2>/dev/null)
http_code1=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
if [ "$http_code1" = "200" ]&&grep -qiE "blocked by network security|Whoa there, pardner" <<<"$html";then
http_code1="403"
fi
if [ "$http_code1" = "000" ]||[ -z "$http_code1" ];then
reddit[ustatus]="${smedia[bad]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
return
fi
if [ "$http_code1" != "200" ];then
resp=$(curl $CurlARG -$1 -sL --http2 --tlsv1.3 --tls-max 1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 $resolve_opt --write-out '\n%{http_code}' "https://www.reddit.com/svc/shreddit/reddit-chat" 2>/dev/null)
http_code2=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
if [ -z "$http_code2" ]||[ "$http_code2" = "000" ];then
resp=$(curl $CurlARG -$1 -sL --http2 --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 $resolve_opt --write-out '\n%{http_code}' "https://www.reddit.com/svc/shreddit/reddit-chat" 2>/dev/null)
http_code2=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
fi
if [ "$http_code2" = "200" ]&&grep -qiE "blocked by network security|Whoa there, pardner" <<<"$html";then
http_code2="403"
fi
fi
if [ "$http_code1" = "200" ]||[ "$http_code2" = "200" ];then
region=$(grep -oE 'country="[^"]+"' <<<"$html"|sed -n 's/^country="\([^"]*\)"$/\1/p'|grep -m1 .)
local reg_cell="${smedia[nodata]}"
if [[ "$region" =~ ^[A-Za-z]{2}$ ]];then
region="${region^^}"
if [ "$region" = "CN" ];then
reg_cell="  $Font_Red[CN]$Font_Green   "
else
reg_cell="  [$region]   "
fi
fi
if [ "$http_code1" = "200" ];then
reddit[ustatus]="${smedia[yes]}"
else
reddit[ustatus]="${smedia[limited]}"
fi
reddit[uregion]="$reg_cell"
reddit[utype]="$resultunlocktype"
elif [ "$http_code2" = "403" ];then
reddit[ustatus]="${smedia[no]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
else
reddit[ustatus]="${smedia[bad]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
fi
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
local sc pk resp http_code html mute="" region="" effective_url
local found=0
local saw_blocked=0
local -a ig_posts=("DgYNo9lBlfi:4042040655068157922" "DgdXP7MBPFz:4043490289862898035")
local item
for item in "${ig_posts[@]}";do
sc="${item%%:*}"
resp=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}\n%{url_effective}' "https://www.instagram.com/p/${sc}/" 2>/dev/null)
effective_url=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
http_code=$(printf '%s' "$resp"|tail -n 2|head -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d'|sed '$d')
if [ -z "$region" ]&&[ -n "$html" ];then
region=$(grep -oE '"PolarisSiteData",\[\],\{"country_code":"[A-Z]{2}"' <<<"$html"|head -n 1|sed -E 's/.*"country_code":"([A-Z]{2})"/\1/')
fi
if [ "$http_code" = "403" ]||[ "$http_code" = "451" ];then
saw_blocked=1
break
fi
if [[ "$effective_url" == *"/accounts/login"* ]]||[ "$http_code" = "429" ];then
continue
fi
if [ "$http_code" = "200" ];then
mute=$(grep -oE '"music_consumption_info":\{[^}]*"should_mute_audio":(true|false)' <<<"$html"|head -n 1|sed -E 's/.*"should_mute_audio":(true|false).*/\1/')
if [ "$mute" = "false" ]||[ "$mute" = "true" ];then
found=1
break
fi
fi
done
if [ "$found" -eq 0 ]&&[ "$saw_blocked" -eq 0 ];then
local cj home_html lsd csrf gql_resp
cj=$(mktemp)
home_html=$(curl $CurlARG -$1 -sL --tlsv1.3 -c "$cj" --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 "https://www.instagram.com/" 2>/dev/null)
if [ -z "$region" ]&&[ -n "$home_html" ];then
region=$(grep -oE '"PolarisSiteData",\[\],\{"country_code":"[A-Z]{2}"' <<<"$home_html"|head -n 1|sed -E 's/.*"country_code":"([A-Z]{2})"/\1/')
fi
lsd=$(grep -oE '"LSD",\[\],\{"token":"[^"]+"' <<<"$home_html"|head -n 1|sed -E 's/.*"token":"([^"]+)"/\1/')
if [ -n "$lsd" ];then
for item in "${ig_posts[@]}";do
sc="${item%%:*}"
pk="${item##*:}"
curl $CurlARG -$1 -s --tlsv1.3 -b "$cj" -c "$cj" --user-agent "$UA_Browser" -H 'Accept: */*' -H 'X-IG-App-ID: 936619743392459' -H 'X-ASBD-ID: 129477' -H 'X-IG-WWW-Claim: 0' -H 'Origin: https://www.instagram.com' -H "Referer: https://www.instagram.com/p/${sc}/" --max-time 10 "https://www.instagram.com/api/v1/web/get_ruling_for_content/?content_type=MEDIA&target_id=${pk}" >/dev/null 2>&1
csrf=$(awk '$6=="csrftoken"{print $7}' "$cj"|tail -n 1)
gql_resp=$(curl $CurlARG -$1 -s --tlsv1.3 -X POST -b "$cj" --user-agent "$UA_Browser" -H 'Accept: */*' -H 'Content-Type: application/x-www-form-urlencoded' -H 'X-IG-App-ID: 936619743392459' -H 'X-ASBD-ID: 129477' -H 'X-IG-WWW-Claim: 0' -H 'X-FB-Friendly-Name: PolarisLoggedOutDesktopWWWPostRootContentQuery' -H "X-CSRFToken: ${csrf}" -H "X-FB-LSD: ${lsd}" -H 'X-Requested-With: XMLHttpRequest' -H 'Origin: https://www.instagram.com' -H "Referer: https://www.instagram.com/p/${sc}/" -H 'Sec-Fetch-Site: same-origin' -H 'Sec-Fetch-Mode: cors' -H 'Sec-Fetch-Dest: empty' --data-urlencode "lsd=${lsd}" --data-urlencode 'fb_api_caller_class=RelayModern' --data-urlencode 'fb_api_req_friendly_name=PolarisLoggedOutDesktopWWWPostRootContentQuery' --data-urlencode 'server_timestamps=true' --data-urlencode "variables={\"media_id\":\"${pk}\"}" --data-urlencode 'doc_id=27130156389949648' --compressed --max-time 10 "https://www.instagram.com/api/graphql" 2>/dev/null)
mute=$(grep -oE '"music_consumption_info":\{[^}]*"should_mute_audio":(true|false)' <<<"$gql_resp"|head -n 1|sed -E 's/.*"should_mute_audio":(true|false).*/\1/')
if [ "$mute" = "false" ]||[ "$mute" = "true" ];then
found=1
break
fi
done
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
if [ "$mute" = "false" ];then
instagram_audio[ustatus]="${smedia[yes]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="$resultunlocktype"
elif [ "$region" = "CN" ];then
instagram_audio[ustatus]="${smedia[cn]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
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
local checkunlockurl="www.facebook.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result3=$(Check_DNS_3 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result3)
local resp http_code html region=""
resp=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}' "https://www.facebook.com/business/" 2>/dev/null)
http_code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
if [ "$http_code" = "200" ];then
region=$(grep -oE '"country":"[A-Z]{2}","salesRegion"' <<<"$html"|head -n 1|sed -E 's/.*"country":"([A-Z]{2})".*/\1/')
fi
if [ -z "$region" ]&&[ "$http_code" != "403" ]&&[ "$http_code" != "451" ];then
local resp2 code2 html2
resp2=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}' "https://www.meta.com/about/" 2>/dev/null)
code2=$(printf '%s' "$resp2"|tail -n 1|tr -d '\r')
html2=$(printf '%s' "$resp2"|sed '$d')
if [ "$code2" = "200" ];then
region=$(grep -oE 'DollyLocalizationConfig",\[\],\{"?country"?:"[A-Z]{2}"' <<<"$html2"|head -n 1|sed -E 's/.*"?country"?:"([A-Z]{2})".*/\1/')
[[ -z "$http_code" || "$http_code" == "000" ]]&&http_code="$code2"
fi
fi
if [ -z "$region" ]&&[ "$http_code" != "403" ]&&[ "$http_code" != "451" ];then
local resp3 code3 html3
resp3=$(curl $CurlARG -$1 -sL --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' --compressed --max-time 10 --write-out '\n%{http_code}' "https://www.whatsapp.com/" 2>/dev/null)
code3=$(printf '%s' "$resp3"|tail -n 1|tr -d '\r')
html3=$(printf '%s' "$resp3"|sed '$d')
if [ "$code3" = "200" ];then
region=$(grep -oE '"?ipCountry"?:"[A-Z]{2}"' <<<"$html3"|head -n 1|sed -E 's/.*"?"?ipCountry"?:"([A-Z]{2})".*/\1/')
[[ -z "$http_code" || "$http_code" == "000" ]]&&http_code="$code3"
fi
fi
if [ "$http_code" = "403" ]||[ "$http_code" = "451" ];then
meta[ustatus]="${smedia[no]}"
meta[uregion]="${smedia[nodata]}"
meta[utype]="${smedia[nodata]}"
elif [[ "$region" == "CN" ]];then
meta[ustatus]="${smedia[cn]}"
meta[uregion]="  $Font_Red[CN]$Font_Green   "
meta[utype]="${smedia[nodata]}"
elif [[ "$region" =~ ^[A-Z]{2}$ ]];then
meta[ustatus]="${smedia[yes]}"
meta[uregion]="  [$region]   "
meta[utype]="$resultunlocktype"
elif [ "$http_code" = "200" ];then
meta[ustatus]="${smedia[yes]}"
meta[uregion]="${smedia[nodata]}"
meta[utype]="$resultunlocktype"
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

NEW_SHOW_MEDIA = r"""_fmt_media_stat(){
local raw="$1"
local plain
plain=$(clean_ansi "$raw")
if [ "$YY" = "en" ];then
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
if [ "$YY" = "en" ];then slot=7;else slot=8;fi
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
if [ "$YY" = "en" ];then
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
if [ "$YY" = "en" ];then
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
if [ "$YY" = "en" ];then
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
    for fn in (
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
    text = re.sub(r'^Back_Gray="\\033\[100m"\n', "", text, flags=re.MULTILINE)
    text = re.sub(r"^smedia\[v4only\]=.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^sinfo\[l?social\]=.*\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^declare -A (?:instagram_audio|meta|spotify)\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^MediaUnlockTest_(?:InstagramAudio|Meta|Spotify) \$2\n", "", text, flags=re.MULTILINE)
    text = re.sub(
        r'^media_updates\+=".Media \|= \. \* \{ (?:InstagramAudio|Meta|Spotify): .*?\n',
        "",
        text,
        flags=re.MULTILINE,
    )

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
    text = re.sub(
        r'^shead\[bash\]=".*"$',
        'shead[bash]=""',
        text,
        flags=re.MULTILINE,
    )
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

    # 0b. Define dark-gray badge background and v4only media status labels (EN/CN)
    if 'Back_White="\\033[47m"\n' not in text:
        raise RuntimeError("Could not find Back_White definition in ip.sh")
    text = text.replace(
        'Back_White="\\033[47m"\n',
        'Back_White="\\033[47m"\nBack_Gray="\\033[100m"\n',
        1,
    )
    en_idc = 'smedia[idc]="  $Back_Yellow$Font_White IDC $Font_Suffix  "\n'
    cn_idc = 'smedia[idc]=" $Back_Yellow$Font_White 机房 $Font_Suffix  "\n'
    if en_idc not in text or cn_idc not in text:
        raise RuntimeError("Could not find smedia[idc] anchors in ip.sh")
    text = text.replace(en_idc, en_idc + 'smedia[v4only]=" $Back_Gray$Font_White v4Only $Font_Suffix"\n', 1)
    text = text.replace(cn_idc, cn_idc + 'smedia[v4only]="$Back_Gray$Font_White 仅IPv4 $Font_Suffix"\n', 1)

    # 0c. Define social platform progress labels (EN/CN) for Reddit, IGAudio, Meta
    en_sinfo_ai = 'sinfo[ai]="Checking AI provider "\n'
    en_sinfo_lai = "sinfo[lai]=21\n"
    cn_sinfo_ai = 'sinfo[ai]="正在检测AI服务商 "\n'
    cn_sinfo_lai = "sinfo[lai]=17\n"
    for anchor in (en_sinfo_ai, en_sinfo_lai, cn_sinfo_ai, cn_sinfo_lai):
        if anchor not in text:
            raise RuntimeError(f"Could not find sinfo anchor in ip.sh: {anchor.strip()}")
    text = text.replace(en_sinfo_ai, en_sinfo_ai + 'sinfo[social]="Checking social media "\n', 1)
    text = text.replace(en_sinfo_lai, en_sinfo_lai + "sinfo[lsocial]=22\n", 1)
    text = text.replace(cn_sinfo_ai, cn_sinfo_ai + 'sinfo[social]="正在检测社交平台 "\n', 1)
    text = text.replace(cn_sinfo_lai, cn_sinfo_lai + "sinfo[lsocial]=17\n", 1)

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

    # 1. Insert associative array declarations right after declare -A chatgpt
    if "declare -A chatgpt\n" not in text:
        raise RuntimeError("Could not find 'declare -A chatgpt' in ip.sh")
    text = text.replace(
        "declare -A chatgpt\n",
        f"declare -A chatgpt\n{NEW_DECLARATIONS}\n",
        1,
    )

    # 2a. Fix upstream bugs in TikTok, Disney+, Netflix, YouTube, and AmazonPV
    text = replace_bash_function(text, "MediaUnlockTest_TikTok", NEW_TIKTOK_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_DisneyPlus", NEW_DISNEY_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_Netflix", NEW_NETFLIX_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_YouTube_Premium", NEW_YOUTUBE_FUNC)
    text = replace_bash_function(text, "MediaUnlockTest_PrimeVideo_Region", NEW_AMAZON_FUNC)

    # 2b. Replace MediaUnlockTest_Reddit with fixed Reddit + InstagramAudio, Meta, Spotify
    text = replace_bash_function(text, "MediaUnlockTest_Reddit", NEW_MEDIA_FUNCS)

    # 2c. Surgically patch OpenAITest (keep upstream flow, fix HK/CN unsupported_country falsely reporting APPOnly, pass -$1 to cdn-cgi/trace)
    old_trace = 'local countryCode="$(curl $CurlARG --max-time 10 -sS https://chat.openai.com/cdn-cgi/trace 2>&1|grep "loc="|awk -F= \'{print $2}\')"'
    new_trace = 'local countryCode="$(curl $CurlARG -$1 --max-time 10 -sS https://chat.openai.com/cdn-cgi/trace 2>&1|grep "loc="|awk -F= \'{print $2}\'|tr -d \'\\r\')"'
    if old_trace in text:
        text = text.replace(old_trace, new_trace, 1)
    elif new_trace not in text:
        raise RuntimeError("Could not find OpenAITest cdn-cgi/trace anchor in ip.sh")
    old_openai_branches = (
        'elif [ -n "$result2" ]&&[ -n "$result1" ];then\n'
        'chatgpt[ustatus]="${smedia[no]}"\n'
        'chatgpt[uregion]="${smedia[nodata]}"\n'
        'chatgpt[utype]="${smedia[nodata]}"\n'
        'elif [ -z "$result1" ]&&[ -n "$result2" ]&&[[ $tmpresult1 != "curl"* ]];then\n'
        'chatgpt[ustatus]="${smedia[web]}"\n'
        'chatgpt[uregion]="  [$countryCode]   "\n'
        'chatgpt[utype]="$resultunlocktype"\n'
        'elif [ -n "$result1" ]&&[ -z "$result2" ];then\n'
        'chatgpt[ustatus]="${smedia[app]}"\n'
        'chatgpt[uregion]="  [$countryCode]   "\n'
        'chatgpt[utype]="$resultunlocktype"\n'
    )
    new_openai_branches = (
        'elif [ -n "$result1" ];then\n'
        'countryCode="${countryCode^^}"\n'
        'if [ "$countryCode" = "CN" ];then\n'
        'chatgpt[ustatus]="${smedia[cn]}"\n'
        'chatgpt[uregion]="  $Font_Red[CN]$Font_Green   "\n'
        'elif [[ "$countryCode" =~ ^[A-Z]{2}$ ]];then\n'
        'chatgpt[ustatus]="${smedia[no]}"\n'
        'chatgpt[uregion]="  [$countryCode]   "\n'
        'else\n'
        'chatgpt[ustatus]="${smedia[no]}"\n'
        'chatgpt[uregion]="${smedia[nodata]}"\n'
        'fi\n'
        'chatgpt[utype]="${smedia[nodata]}"\n'
        'elif [ -z "$result1" ]&&[ -n "$result2" ]&&[[ $tmpresult1 != "curl"* ]];then\n'
        'chatgpt[ustatus]="${smedia[web]}"\n'
        'chatgpt[uregion]="  [$countryCode]   "\n'
        'chatgpt[utype]="$resultunlocktype"\n'
    )
    if old_openai_branches in text:
        text = text.replace(old_openai_branches, new_openai_branches, 1)
    elif new_openai_branches not in text:
        raise RuntimeError("Could not find OpenAITest status branches in ip.sh")

    # 3. Replace show_media with 5+5 aligned grid (<= 72 cols)
    text = replace_bash_function(text, "show_media", NEW_SHOW_MEDIA)

    # 4. Neutralize show_ad() and standalone show_ad calls
    text = replace_bash_function(text, "show_ad", NEW_SHOW_AD)
    text = re.sub(r"^[ \t]*show_ad[ \t]*;?[ \t]*$", "ADLines=0", text, flags=re.MULTILINE)

    # 5. Add new calls inside check_IP() right after MediaUnlockTest_Reddit $2
    reddit_call = "MediaUnlockTest_Reddit $2\n"
    if reddit_call not in text:
        raise RuntimeError("Could not find 'MediaUnlockTest_Reddit $2' call in ip.sh")
    text = text.replace(
        reddit_call,
        "MediaUnlockTest_Reddit $2\n"
        "MediaUnlockTest_InstagramAudio $2\n"
        "MediaUnlockTest_Meta $2\n"
        "MediaUnlockTest_Spotify $2\n",
        1,
    )

    # 6. Sanitize ANSI before stripping brackets for all Region fields in save_json()
    text = text.replace(
        'media_updates+=".Media |= . * { TikTok: { Region: \\"$(clean_ansi "${tiktok[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { TikTok: { Region: \\"$(clean_ansi "${tiktok[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )
    text = text.replace(
        'media_updates+=".Media |= . * { DisneyPlus: { Region: \\"$(clean_ansi "${disney[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { DisneyPlus: { Region: \\"$(clean_ansi "${disney[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )
    text = text.replace(
        'media_updates+=".Media |= . * { Netflix: { Region: \\"$(clean_ansi "${netflix[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { Netflix: { Region: \\"$(clean_ansi "${netflix[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )
    text = text.replace(
        'media_updates+=".Media |= . * { Youtube: { Region: \\"$(clean_ansi "${youtube[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { Youtube: { Region: \\"$(clean_ansi "${youtube[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )
    text = text.replace(
        'media_updates+=".Media |= . * { AmazonPrimeVideo: { Region: \\"$(clean_ansi "${amazon[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { AmazonPrimeVideo: { Region: \\"$(clean_ansi "${amazon[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )
    text = text.replace(
        'media_updates+=".Media |= . * { Reddit: { Region: \\"$(clean_ansi "${reddit[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { Reddit: { Region: \\"$(clean_ansi "${reddit[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )

    # 7. Add InstagramAudio, Meta, and Spotify fields to save_json() (and sanitize ANSI before stripping brackets for ChatGPT too)
    text = text.replace(
        'media_updates+=".Media |= . * { ChatGPT: { Region: \\"$(clean_ansi "${chatgpt[uregion]//[][]/}")\\" } } | "\n',
        'media_updates+=".Media |= . * { ChatGPT: { Region: \\"$(clean_ansi "${chatgpt[uregion]}"|tr -d \'[]\')\\" } } | "\n',
    )
    json_status_anchor = 'media_updates+=".Media |= . * { ChatGPT: { Status: \\"$(clean_ansi "${chatgpt[ustatus]:-null}")\\" } } | "\n'
    json_region_anchor = 'media_updates+=".Media |= . * { ChatGPT: { Region: \\"$(clean_ansi "${chatgpt[uregion]}"|tr -d \'[]\')\\" } } | "\n'
    json_type_anchor = 'media_updates+=".Media |= . * { ChatGPT: { Type: \\"$(clean_ansi "${chatgpt[utype]:-null}")\\" } } | "\n'

    for anchor, addition in [
        (
            json_status_anchor,
            'media_updates+=".Media |= . * { InstagramAudio: { Status: \\"$(clean_ansi "${instagram_audio[ustatus]:-null}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Meta: { Status: \\"$(clean_ansi "${meta[ustatus]:-null}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Spotify: { Status: \\"$(clean_ansi "${spotify[ustatus]:-null}")\\" } } | "\n',
        ),
        (
            json_region_anchor,
            'media_updates+=".Media |= . * { InstagramAudio: { Region: \\"$(clean_ansi "${instagram_audio[uregion]}"|tr -d \'[]\')\\" } } | "\n'
            'media_updates+=".Media |= . * { Meta: { Region: \\"$(clean_ansi "${meta[uregion]}"|tr -d \'[]\')\\" } } | "\n'
            'media_updates+=".Media |= . * { Spotify: { Region: \\"$(clean_ansi "${spotify[uregion]}"|tr -d \'[]\')\\" } } | "\n',
        ),
        (
            json_type_anchor,
            'media_updates+=".Media |= . * { InstagramAudio: { Type: \\"$(clean_ansi "${instagram_audio[utype]:-null}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Meta: { Type: \\"$(clean_ansi "${meta[utype]:-null}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Spotify: { Type: \\"$(clean_ansi "${spotify[utype]:-null}")\\" } } | "\n',
        ),
    ]:
        if anchor not in text:
            raise RuntimeError(f"Could not find JSON anchor in save_json(): {anchor.strip()}")
        text = text.replace(anchor, anchor + addition, 1)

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
