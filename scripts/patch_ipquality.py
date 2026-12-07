#!/usr/bin/env python3
"""Deterministically patch upstream xykt/IPQuality ip.sh:
1. Remove all sponsor ads (disable show_ad, no ad*.ans / sponsor.ans fetches)
2. Fix MediaUnlockTest_Reddit (TLS 1.3 + HTTP/2, clean headers, IPv6 CNAME fix, 200-block guard)
3. Add MediaUnlockTest_InstagramAudio (licensed music should_mute_audio + region + GraphQL fallback)
4. Add MediaUnlockTest_Meta (Facebook/Meta GeoIP country with CN/送中 detection)
5. Optimize show_media() into a crisp 5+4 two-row layout strictly within 72 columns
6. Include InstagramAudio and Meta in JSON output (save_json)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATCH_MARKER = "# >>> IPQ_CUSTOM_PATCH"

NEW_DECLARATIONS = """declare -A instagram_audio
declare -A meta"""

NEW_REDDIT_AND_META_FUNCS = r"""function MediaUnlockTest_Reddit(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Reddit $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-7-${sinfo[lmedia]}))&
bar_pid="$!"&&disown "$bar_pid"
trap "kill_progress_bar" RETURN
reddit=()
local checkunlockurl="reddit.com"
local result1=$(Check_DNS_1 $checkunlockurl)
local result2=$(Check_DNS_2 $checkunlockurl)
local resultunlocktype=$(Get_Unlock_Type $result1 $result2)
local resp http_code html region=""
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
resp=$(curl $CurlARG -$1 -sL --http2 --tlsv1.3 --user-agent "$UA_Browser" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' -H 'Accept-Language: en-US,en;q=0.9' --compressed --max-time 10 $resolve_opt --write-out '\n%{http_code}' "https://www.reddit.com/svc/shreddit/reddit-chat" 2>/dev/null)
http_code=$(printf '%s' "$resp"|tail -n 1|tr -d '\r')
html=$(printf '%s' "$resp"|sed '$d')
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
403)reddit[ustatus]="${smedia[no]}"
reddit[uregion]="${smedia[nodata]}"
reddit[utype]="${smedia[nodata]}"
;;
200)reddit[ustatus]="${smedia[yes]}"
if [[ "$region" =~ ^[A-Za-z]{2}$ ]];then
region="${region^^}"
reddit[uregion]="  [$region]   "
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
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}InstagramAudio $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-15-${sinfo[lmedia]}))&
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
if [[ "$region" =~ ^[A-Z]{2}$ ]];then
reg_cell="  [$region]   "
fi
if [ "$found" -eq 1 ];then
if [ "$mute" = "false" ];then
instagram_audio[ustatus]="${smedia[yes]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="$resultunlocktype"
else
instagram_audio[ustatus]="${smedia[no]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
fi
elif [ "$saw_blocked" -eq 1 ];then
instagram_audio[ustatus]="${smedia[no]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
else
instagram_audio[ustatus]="${smedia[bad]}"
instagram_audio[uregion]="$reg_cell"
instagram_audio[utype]="${smedia[nodata]}"
fi
}
function MediaUnlockTest_Meta(){
local temp_info="$Font_Cyan$Font_B${sinfo[media]}${Font_I}Meta $Font_Suffix"
((ibar_step+=3))
show_progress_bar "$temp_info" $((40-5-${sinfo[lmedia]}))&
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
meta[uregion]="  [CN]   "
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
}"""

NEW_SHOW_MEDIA = r"""show_media(){
echo -ne "\r${smedia[title]}\n"
echo -ne "\r$Font_Cyan${smedia[meida]}$Font_I TikTok       Disney+      Netflix      Youtube      AmazonPV $Font_Suffix\n"
echo -ne "\r$Font_Cyan${smedia[status]}${tiktok[ustatus]}    ${disney[ustatus]}    ${netflix[ustatus]}    ${youtube[ustatus]}    ${amazon[ustatus]}$Font_Suffix\n"
echo -ne "\r$Font_Cyan${smedia[region]}$Font_Green${tiktok[uregion]}    ${disney[uregion]}    ${netflix[uregion]}    ${youtube[uregion]}    ${amazon[uregion]}$Font_Suffix\n"
echo -ne "\r$Font_Cyan${smedia[type]}${tiktok[utype]}    ${disney[utype]}    ${netflix[utype]}    ${youtube[utype]}    ${amazon[utype]}$Font_Suffix\n"
echo -ne "\r\n"
echo -ne "\r$Font_Cyan${smedia[meida]}$Font_I  ChatGPT        Reddit       InstagramAudio      Meta    $Font_Suffix\n"
echo -ne "\r$Font_Cyan${smedia[status]}  ${chatgpt[ustatus]}     ${reddit[ustatus]}        ${instagram_audio[ustatus]}      ${meta[ustatus]}   $Font_Suffix\n"
echo -ne "\r$Font_Cyan${smedia[region]}$Font_Green  ${chatgpt[uregion]}     ${reddit[uregion]}        ${instagram_audio[uregion]}      ${meta[uregion]}   $Font_Suffix\n"
echo -ne "\r$Font_Cyan${smedia[type]}  ${chatgpt[utype]}     ${reddit[utype]}        ${instagram_audio[utype]}      ${meta[utype]}   $Font_Suffix\n"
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

    # In xykt/IPQuality, top-level functions end with a lone '}' at column 0,
    # except nested functions inside show_ad() also end with '}'. Track brace depth safely
    # OR find the next top-level function / top-level closing brace!
    # Notice: in ip.sh, nested functions (print_pair/print_block inside show_ad) are defined at col 0 too,
    # so we track simple brace balance across non-quoted lines? Even simpler & exact:
    # count '{' and '}' on lines while handling nested functions!
    # Wait: bash scripts have ${var} and { ... }, which are balanced on each line, so brace depth works!
    depth = 0
    end_idx = None
    for i in range(start_idx, len(lines)):
        line = lines[i]
        # Strip escaped braces \{ and \} and single-quoted strings to avoid regex brace noise
        cleaned = re.sub(r"'[^']*'", "", line)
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

    # Make idempotent: remove our previously injected functions/declarations/lines if re-running
    text = remove_bash_function_if_present(text, "MediaUnlockTest_InstagramAudio")
    text = remove_bash_function_if_present(text, "MediaUnlockTest_Meta")
    text = re.sub(r"^declare -A instagram_audio\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^declare -A meta\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^MediaUnlockTest_InstagramAudio \$2\n", "", text, flags=re.MULTILINE)
    text = re.sub(r"^MediaUnlockTest_Meta \$2\n", "", text, flags=re.MULTILINE)
    text = re.sub(r'^media_updates\+=".Media \|= \. \* \{ (?:InstagramAudio|Meta): .*?\n', "", text, flags=re.MULTILINE)

    # 1. Insert associative array declarations right after declare -A chatgpt
    if "declare -A chatgpt\n" not in text:
        raise RuntimeError("Could not find 'declare -A chatgpt' in ip.sh")
    text = text.replace(
        "declare -A chatgpt\n",
        f"declare -A chatgpt\n{NEW_DECLARATIONS}\n",
        1,
    )

    # 2. Replace MediaUnlockTest_Reddit with fixed Reddit + new InstagramAudio & Meta functions
    text = replace_bash_function(text, "MediaUnlockTest_Reddit", NEW_REDDIT_AND_META_FUNCS)

    # 3. Replace show_media with 5+4 layout (<= 72 cols)
    text = replace_bash_function(text, "show_media", NEW_SHOW_MEDIA)

    # 4. Neutralize show_ad() and standalone show_ad calls
    text = replace_bash_function(text, "show_ad", NEW_SHOW_AD)
    text = re.sub(r"^[ \t]*show_ad[ \t]*;?[ \t]*$", "ADLines=0", text, flags=re.MULTILINE)

    # 5. Add InstagramAudio and Meta calls inside check_IP() right after MediaUnlockTest_Reddit $2
    reddit_call = "MediaUnlockTest_Reddit $2\n"
    if reddit_call not in text:
        raise RuntimeError("Could not find 'MediaUnlockTest_Reddit $2' call in ip.sh")
    text = text.replace(
        reddit_call,
        "MediaUnlockTest_Reddit $2\nMediaUnlockTest_InstagramAudio $2\nMediaUnlockTest_Meta $2\n",
        1,
    )

    # 6. Add InstagramAudio and Meta fields to save_json()
    json_status_anchor = 'media_updates+=".Media |= . * { ChatGPT: { Status: \\"$(clean_ansi "${chatgpt[ustatus]:-null}")\\" } } | "\n'
    json_region_anchor = 'media_updates+=".Media |= . * { ChatGPT: { Region: \\"$(clean_ansi "${chatgpt[uregion]//[][]/}")\\" } } | "\n'
    json_type_anchor = 'media_updates+=".Media |= . * { ChatGPT: { Type: \\"$(clean_ansi "${chatgpt[utype]:-null}")\\" } } | "\n'

    for anchor, addition in [
        (
            json_status_anchor,
            'media_updates+=".Media |= . * { InstagramAudio: { Status: \\"$(clean_ansi "${instagram_audio[ustatus]:-null}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Meta: { Status: \\"$(clean_ansi "${meta[ustatus]:-null}")\\" } } | "\n',
        ),
        (
            json_region_anchor,
            'media_updates+=".Media |= . * { InstagramAudio: { Region: \\"$(clean_ansi "${instagram_audio[uregion]//[][]/}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Meta: { Region: \\"$(clean_ansi "${meta[uregion]//[][]/}")\\" } } | "\n',
        ),
        (
            json_type_anchor,
            'media_updates+=".Media |= . * { InstagramAudio: { Type: \\"$(clean_ansi "${instagram_audio[utype]:-null}")\\" } } | "\n'
            'media_updates+=".Media |= . * { Meta: { Type: \\"$(clean_ansi "${meta[utype]:-null}")\\" } } | "\n',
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
        description="Patch upstream xykt/IPQuality ip.sh (no ads + Reddit fix + InstagramAudio + Meta + 5+4 layout)."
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
