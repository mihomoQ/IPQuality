#!/usr/bin/env python3
"""Verify patched ip.sh: syntax, idempotency, zero ads, 72-col 5+5 layout alignment, red CN, JSON, and live probes."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True

from patch_ipquality import patch_content

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def display_width(text: str) -> int:
    clean = ANSI_RE.sub("", text)
    width = 0
    for ch in clean:
        if ch in ("\r", "\n"):
            continue
        eaw = unicodedata.east_asian_width(ch)
        width += 2 if eaw in ("W", "F") else 1
    return width


def find_bash() -> str:
    env_bash = os.environ.get("BASH_BIN")
    if env_bash and Path(env_bash).is_file():
        return env_bash
    for candidate in (
        shutil.which("bash"),
        r"D:\Software\Git\bin\bash.exe",
        r"C:\Program Files\Git\bin\bash.exe",
    ):
        if candidate and Path(candidate).is_file():
            if candidate.lower().endswith(r"\system32\bash.exe"):
                continue
            return candidate
    raise RuntimeError("Could not locate a working bash executable.")


def run_bash(bash_bin: str, args: list[str], stdin_data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [bash_bin, *args],
        input=stdin_data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def verify_static(script_path: Path, bash_bin: str) -> str:
    raw = script_path.read_bytes()
    if b"\r" in raw:
        raise AssertionError(f"{script_path} contains CR bytes; must be pure LF.")
    text = raw.decode("utf-8")

    # 1. Idempotency
    if patch_content(text) != text:
        raise AssertionError("patch_ipquality.py is not idempotent on ip.sh")

    # 2. Zero ad references
    if re.search(r"ref/(?:ad[^\s\"']*|sponsor)\.ans", text):
        raise AssertionError("Found sponsor/ad .ans reference in ip.sh")
    if re.search(r"^[ \t]*show_ad[ \t]*;?[ \t]*$", text, re.MULTILINE):
        raise AssertionError("Found active standalone show_ad call in ip.sh")

    # 3. Required functions, header metadata & bug-fix assertions present
    if 'shead[git]="https://github.com/mihomoQ/IPQuality"' not in text:
        raise AssertionError("shead[git] was not updated to https://github.com/mihomoQ/IPQuality")
    if 'shead[git]="https://github.com/xykt/IPQuality"' in text:
        raise AssertionError("Upstream xykt/IPQuality shead[git] still present!")
    if 'script_version="v2026-12-11"' not in text:
        # Allow future upstream dates > v2026-12-11
        m_ver = re.search(r'^script_version="(v\d{4}-\d{2}-\d{2})"$', text, re.MULTILINE)
        if not m_ver or m_ver.group(1) < "v2026-12-11":
            raise AssertionError(f"script_version too old or missing: {m_ver.group(1) if m_ver else None}")
    if 'shead[bash]="bash <(curl -sL https://ba.sh/IPQuality)"' not in text:
        raise AssertionError("CN shead[bash] short link missing")
    if 'shead[bash]="bash <(curl -sL https://ba.sh/IPQuality) -E"' not in text:
        raise AssertionError("EN shead[bash] short link missing")
    for fn in (
        "MediaUnlockTest_Netflix",
        "MediaUnlockTest_PrimeVideo_Region",
        "MediaUnlockTest_Reddit",
        "MediaUnlockTest_InstagramAudio",
        "MediaUnlockTest_Meta",
        "MediaUnlockTest_Spotify",
        "show_media",
    ):
        if f"{fn}()" not in text:
            raise AssertionError(f"Missing function {fn}() in ip.sh")
    if '[[ $Ftmpresult == *"Please wait..."* ]]&&STmpresult=' in text:
        raise AssertionError("TikTok STmpresult fallback bug was not fixed!")
    if '[[ -z $tmpresult || $tmpresult == "curl"* ]]' not in text:
        raise AssertionError("AmazonPV empty-response Failed fix missing!")
    if 'smedia[v4only]' not in text or 'Back_Gray="\\033[100m"' not in text:
        raise AssertionError("IPv4-only dark-gray badge support missing!")
    if 'sinfo[social]="正在检测社交平台 "' not in text or 'sinfo[social]="Checking social media "' not in text:
        raise AssertionError("Social progress bar labels missing!")
    if 'smedia[title]="五、流媒体、社交及AI服务解锁检测"' not in text:
        raise AssertionError("Updated Section 5 CN title missing!")
    if 'signup/public/v1/account?validate=1' not in text:
        raise AssertionError("Spotify validate=1 GET endpoint missing!")

    # 4. Syntax check
    res = run_bash(bash_bin, ["-n", str(script_path)])
    if res.returncode != 0:
        raise AssertionError(f"bash -n failed:\n{res.stderr.decode('utf-8', 'replace')}")

    print("[PASS] Static checks, zero ads, idempotency, bash -n")
    return text


def build_sourceable_prefix(text: str) -> str:
    marker = "\ngenerate_random_user_agent\n"
    idx = text.rfind(marker)
    if idx == -1:
        raise AssertionError("Could not locate top-level entrypoint 'generate_random_user_agent' in ip.sh")
    return text[:idx] + "\n"


def verify_layout_and_json(text: str, bash_bin: str) -> None:
    prefix = build_sourceable_prefix(text)

    for lang in ("cn", "en"):
        driver = prefix + f"""
YY="{lang}"
set_language
IP="68.77.1.1"
IPhide="68.77.*.*"
tiktok=([ustatus]="${{smedia[yes]}}" [uregion]=" [ALISG] " [utype]="${{smedia[dns]}}")
disney=([ustatus]="${{smedia[yes]}}" [uregion]="  [HK]   " [utype]="${{smedia[dns]}}")
netflix=([ustatus]="${{smedia[org]}}" [uregion]="  [US]   " [utype]="${{smedia[dns]}}")
youtube=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
amazon=([ustatus]="${{smedia[v4only]}}" [uregion]="${{smedia[nodata]}}" [utype]="${{smedia[nodata]}}")
chatgpt=([ustatus]="${{smedia[no]}}" [uregion]="  [HK]   " [utype]="${{smedia[nodata]}}")
reddit=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
instagram_audio=([ustatus]="${{smedia[cn]}}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${{smedia[nodata]}}")
meta=([ustatus]="${{smedia[cn]}}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${{smedia[nodata]}}")
spotify=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
show_head
show_media
"""
        res = run_bash(bash_bin, ["-s"], stdin_data=driver.encode("utf-8"))
        if res.returncode != 0:
            raise AssertionError(f"show_media ({lang}) failed:\n{res.stderr.decode('utf-8', 'replace')}")
        out = res.stdout.decode("utf-8")

        # Verify red ANSI escape wraps [CN] and blocked region [HK], while unlocked [HK] stays green
        if "\x1b[31m[CN]\x1b[0m" not in out:
            raise AssertionError(f"Expected red [CN] ANSI sequence in show_media ({lang}) output")
        if "\x1b[31m[HK]\x1b[0m" not in out or "\x1b[32m[HK]\x1b[0m" not in out:
            raise AssertionError(f"Expected red [HK] for Block and green [HK] for Yes in show_media ({lang}) output")
        if lang == "cn":
            if "\x1b[42m\x1b[37m 原生 \x1b[0m" not in out or "\x1b[43m\x1b[37m DNS \x1b[0m" not in out:
                raise AssertionError("Expected green 原生 and yellow DNS background badges in cn show_media")
            if "\x1b[100m\x1b[37m 仅IPv4 \x1b[0m" not in out:
                raise AssertionError("Expected dark-gray 仅IPv4 badge in cn show_media")
            if "bash <(curl -sL https://ba.sh/IPQuality)" not in out:
                raise AssertionError("Expected CN ba.sh/ipquality short link in show_head")
        else:
            if "\x1b[42m\x1b[37m Native \x1b[0m" not in out or "\x1b[43m\x1b[37m ViaDNS \x1b[0m" not in out:
                raise AssertionError("Expected green Native and yellow ViaDNS background badges in en show_media")
            if "\x1b[100m\x1b[37m v4Only \x1b[0m" not in out:
                raise AssertionError("Expected dark-gray v4Only badge in en show_media")
            if "bash <(curl -sL https://ba.sh/IPQuality) -E" not in out:
                raise AssertionError("Expected EN ba.sh/ipquality -E short link in show_head")

        lines = [line.lstrip("\r") for line in out.splitlines()]
        divider_cols = set()
        for lineno, line in enumerate(lines, start=1):
            w = display_width(line)
            if w > 72:
                raise AssertionError(
                    f"show_media ({lang}) line {lineno} exceeds 72 columns (width={w}): {ANSI_RE.sub('', line)!r}"
                )
            plain_line = ANSI_RE.sub("", line)
            if "|" in plain_line:
                divider_cols.add(display_width(plain_line.split("|", 1)[0]))
        if divider_cols != {35}:
            raise AssertionError(f"Expected centered divider '|' at col 35 on all 5 rows ({lang}), got {divider_cols}")
        plain = "\n".join(ANSI_RE.sub("", l) for l in lines)
        for token in ("TikTok", "Disney+", "Netflix", "Youtube", "AmazonPV", "ChatGPT", "Reddit", "IGAudio", "Meta", "Spotify", "[ALISG]"):
            if token not in plain:
                raise AssertionError(f"Missing token {token} in show_media ({lang})")
        print(f"[PASS] Layout & red [CN] + [ALISG] + type badges check ({lang}, max width={max(display_width(l) for l in lines)}/72):")
        for l in plain.splitlines():
            if "|" in l or lang == "cn":
                print("  " + l)

    # Verify show_ad produces zero output and ADLines=0
    ad_driver = prefix + 'ADLines=99; show_ad; printf "%s" "$ADLines"'
    ad_res = run_bash(bash_bin, ["-s"], stdin_data=ad_driver.encode("utf-8"))
    if ad_res.returncode != 0 or ad_res.stdout != b"0" or ad_res.stderr != b"":
        raise AssertionError(f"show_ad check failed: rc={ad_res.returncode} out={ad_res.stdout!r} err={ad_res.stderr!r}")
    print("[PASS] show_ad no-op check (ADLines=0, 0 output)")

    # Verify save_json cleanly strips red [CN] ANSI to pure "CN" and includes Spotify/Meta/InstagramAudio
    jq_check = run_bash(bash_bin, ["-c", "command -v jq >/dev/null 2>&1"])
    if jq_check.returncode == 0:
        json_driver = prefix + """
YY="en"
set_language
ipjson='{"Head":{},"Info":{},"Type":{},"Score":{},"Factor":{},"Media":{},"Mail":{}}'
IP="1.1.1.1"
IPhide="1.1.*.*"
tiktok=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
disney=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
netflix=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
youtube=([ustatus]="${smedia[cn]}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${smedia[nodata]}")
amazon=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
reddit=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
instagram_audio=([ustatus]="${smedia[no]}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${smedia[nodata]}")
meta=([ustatus]="${smedia[cn]}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${smedia[nodata]}")
spotify=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
chatgpt=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
smail[local]=0
save_json
printf '%s' "$ipjson"
"""
        jres = run_bash(bash_bin, ["-s"], stdin_data=json_driver.encode("utf-8"))
        if jres.returncode != 0:
            raise AssertionError(f"save_json failed:\n{jres.stderr.decode('utf-8', 'replace')}")
        parsed = json.loads(jres.stdout.decode("utf-8"))
        media = parsed.get("Media", {})
        assert media.get("Reddit", {}).get("Region") == "US", f"Bad Reddit JSON: {media.get('Reddit')}"
        assert media.get("InstagramAudio", {}).get("Region") == "CN", f"ANSI leak in InstagramAudio JSON: {media.get('InstagramAudio')}"
        assert media.get("Meta", {}).get("Region") == "CN", f"ANSI leak in Meta JSON: {media.get('Meta')}"
        assert media.get("Youtube", {}).get("Region") == "CN", f"ANSI leak in Youtube JSON: {media.get('Youtube')}"
        assert media.get("Spotify", {}).get("Status") == "Yes" and media.get("Spotify", {}).get("Region") == "US", f"Bad Spotify JSON: {media.get('Spotify')}"
        print("[PASS] save_json check (clean pure 'CN' without ANSI leak + Spotify/Meta/InstagramAudio)")
    else:
        print("[SKIP] jq not installed locally; save_json will be verified in Linux CI")


def verify_mock_status_rules(text: str, bash_bin: str) -> None:
    """Mock curl to verify unified China/Block/Failed status rules on IGAudio, Netflix, AmazonPV."""
    prefix = build_sourceable_prefix(text)
    driver = prefix + r"""
YY="en"
set_language
show_progress_bar(){ :; }
kill_progress_bar(){ :; }
Check_DNS_1(){ echo 1; }
Check_DNS_2(){ echo 1; }
Check_DNS_3(){ echo 1; }

# 1. IGAudio muted in CN -> China + red [CN]
curl(){ printf '{"PolarisSiteData",[],{"country_code":"CN"},"music_consumption_info":{"should_mute_audio":true}}\n200\nhttps://www.instagram.com/p/DgYNo9lBlfi/'; }
MediaUnlockTest_InstagramAudio 4
printf 'IG_CN=%s|%s|%s\n' "$(clean_ansi "${instagram_audio[ustatus]}")" "$(clean_ansi "${instagram_audio[uregion]}")" "$([[ "${instagram_audio[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

# 2. IGAudio muted in RU -> Block + [RU]
curl(){ printf '{"PolarisSiteData",[],{"country_code":"RU"},"music_consumption_info":{"should_mute_audio":true}}\n200\nhttps://www.instagram.com/p/DgYNo9lBlfi/'; }
MediaUnlockTest_InstagramAudio 4
printf 'IG_RU=%s|%s\n' "$(clean_ansi "${instagram_audio[ustatus]}")" "$(clean_ansi "${instagram_audio[uregion]}")"

# 3. Netflix both 403 -> Block (not Failed!)
curl(){ printf 'Forbidden\n403'; }
MediaUnlockTest_Netflix 4
printf 'NF_403=%s\n' "$(clean_ansi "${netflix[ustatus]}")"

# 4. Netflix 1st 404 + 2nd 200 with region only on 2nd -> Yes|[JP]
curl(){
  if [[ "$*" == *"81280792"* ]]; then printf 'Oh no!\n404'
  else printf '{"id":"JP","countryName":"Japan"}\n200'
  fi
}
MediaUnlockTest_Netflix 4
printf 'NF_MIX=%s|%s\n' "$(clean_ansi "${netflix[ustatus]}")" "$(clean_ansi "${netflix[uregion]}")"

# 5. Netflix both 404 -> NF.Only|[US]
curl(){ printf '{"id":"US","countryName":"United States"} Oh no!\n404'; }
MediaUnlockTest_Netflix 4
printf 'NF_404=%s|%s\n' "$(clean_ansi "${netflix[ustatus]}")" "$(clean_ansi "${netflix[uregion]}")"

# 6. AmazonPV IPv4 empty output (network drop) -> Failed (not Block!)
curl(){ :; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_V4_EMPTY=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

# 6b. AmazonPV IPv6 no AAAA (curl rc=6) -> v4 Only
curl(){ echo "curl: (6) Could not resolve host: www.primevideo.com"; return 6; }
dig(){ :; }
MediaUnlockTest_PrimeVideo_Region 6
printf 'AMZ_V6_NOAAAA=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

# 6c. AmazonPV IPv6 with DNS64 AAAA present but timeout (rc=28) -> Failed
curl(){ echo "curl: (28) Operation timed out"; return 28; }
dig(){ echo "64:ff9b::1.2.3.4"; }
MediaUnlockTest_PrimeVideo_Region 6
printf 'AMZ_V6_DNS64_TIMEOUT=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

# 6d. AmazonPV IPv6 with DNS64 working -> Yes|[US]
curl(){ printf '{"currentTerritory":"US"}'; return 0; }
MediaUnlockTest_PrimeVideo_Region 6
printf 'AMZ_V6_DNS64_OK=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

# 6e. TikTok IPv6 no AAAA (curl rc=6) -> v4Only
curl(){ echo "curl: (6) Could not resolve host: www.tiktok.com"; return 6; }
dig(){ :; }
MediaUnlockTest_TikTok 6
printf 'TT_V6_NOAAAA=%s\n' "$(clean_ansi "${tiktok[ustatus]}")"

# 6f. TikTok HTML containing cluster sg-tiktok & ALISG before webapp.app-context JP -> Yes|[JP] (NOT sg-tik / ALISG!)
curl(){ printf '{"region":"sg-tiktok"}\n{"idc":"my3","region":"ALISG"}\n{"__DEFAULT_SCOPE__":{"webapp.app-context":{"language":"en","region":"JP","appId":1180}}}\n200\nhttps://www.tiktok.com/explore'; return 0; }
MediaUnlockTest_TikTok 4
printf 'TT_APP_CTX=%s|%s\n' "$(clean_ansi "${tiktok[ustatus]}")" "$(clean_ansi "${tiktok[uregion]}")"

# 6g. TikTok HK redirect to /hk/notfound -> Block|[HK]
curl(){ printf 'Not Found\n200\nhttps://www.tiktok.com/hk/notfound'; return 0; }
MediaUnlockTest_TikTok 4
printf 'TT_HK_BLOCK=%s|%s\n' "$(clean_ansi "${tiktok[ustatus]}")" "$(clean_ansi "${tiktok[uregion]}")"

# 6h. TikTok HK redirect to /hk/about -> Block|[HK]
curl(){ printf 'We have discontinued operating TikTok in Hong Kong.\n200\nhttps://www.tiktok.com/hk/about'; return 0; }
MediaUnlockTest_TikTok 4
printf 'TT_HK_ABOUT=%s|%s\n' "$(clean_ansi "${tiktok[ustatus]}")" "$(clean_ansi "${tiktok[uregion]}")"

# 7. Spotify validate=1 US launched -> Yes|[US]|Native
curl(){ printf '{"status":1,"country":"US","is_country_launched":true,"allowed_calling_codes":[{"country_code":"AE"}]}\n200'; }
MediaUnlockTest_Spotify 4
printf 'SP_US=%s|%s|%s\n' "$(clean_ansi "${spotify[ustatus]}")" "$(clean_ansi "${spotify[uregion]}")" "$(clean_ansi "${spotify[utype]}")"

# 8. Spotify validate=1 CN unlaunched -> China|[CN]|RED
curl(){ printf '{"status":1,"country":"CN","is_country_launched":false}\n200'; }
MediaUnlockTest_Spotify 4
printf 'SP_CN=%s|%s|%s\n' "$(clean_ansi "${spotify[ustatus]}")" "$(clean_ansi "${spotify[uregion]}")" "$([[ "${spotify[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

# 9. Spotify validate=1 RU unlaunched -> Block|[RU]
curl(){ printf '{"status":1,"country":"RU","is_country_launched":false}\n200'; }
MediaUnlockTest_Spotify 4
printf 'SP_RU=%s|%s\n' "$(clean_ansi "${spotify[ustatus]}")" "$(clean_ansi "${spotify[uregion]}")"

# 10. Spotify HTTP 403 -> Block
curl(){ printf 'Forbidden\n403'; }
MediaUnlockTest_Spotify 4
printf 'SP_403=%s\n' "$(clean_ansi "${spotify[ustatus]}")"

# 11. Spotify network drop -> Failed
curl(){ printf '\n000'; }
MediaUnlockTest_Spotify 4
printf 'SP_ERR=%s\n' "$(clean_ansi "${spotify[ustatus]}")"

# 12. ChatGPT HK residential (unsupported_country + 403 + ios without VPN) -> Block|[HK] (NOT APPOnly!)
curl(){
  if [[ "$*" == *"cookie_requirements"* ]]; then printf '{"error":{"code":"unsupported_country"}}'
  elif [[ "$*" == *"ios.chat.openai.com"* ]]; then printf '{"cf_details":"Request is not allowed.","type":"dc"}'
  elif [[ "$*" == *"favicon.ico"* ]]; then printf '403'
  elif [[ "$*" == *"cdn-cgi/trace"* ]]; then printf 'loc=HK\n'
  fi
}
OpenAITest 4
printf 'GPT_HK=%s|%s\n' "$(clean_ansi "${chatgpt[ustatus]}")" "$(clean_ansi "${chatgpt[uregion]}")"

# 13. ChatGPT CN (unsupported_country + 403 + loc=CN) -> China|[CN]|RED
curl(){
  if [[ "$*" == *"cookie_requirements"* ]]; then printf '{"error":{"code":"unsupported_country"}}'
  elif [[ "$*" == *"ios.chat.openai.com"* ]]; then printf '{"cf_details":"Request is not allowed."}'
  elif [[ "$*" == *"favicon.ico"* ]]; then printf '403'
  elif [[ "$*" == *"cdn-cgi/trace"* ]]; then printf 'loc=CN\n'
  fi
}
OpenAITest 4
printf 'GPT_CN=%s|%s|%s\n' "$(clean_ansi "${chatgpt[ustatus]}")" "$(clean_ansi "${chatgpt[uregion]}")" "$([[ "${chatgpt[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

# 14. ChatGPT US datacenter (supported country + ios VPN) -> WebOnly|[US]
curl(){
  if [[ "$*" == *"cookie_requirements"* ]]; then printf '{"cookie_consent_required":false}'
  elif [[ "$*" == *"ios.chat.openai.com"* ]]; then printf 'Please turn off your VPN'
  elif [[ "$*" == *"cdn-cgi/trace"* ]]; then printf 'loc=US\n'
  fi
}
OpenAITest 4
printf 'GPT_WEB=%s|%s\n' "$(clean_ansi "${chatgpt[ustatus]}")" "$(clean_ansi "${chatgpt[uregion]}")"

# 15. Disney+ /devices 403 ERROR -> Block (not Failed!)
curl(){ printf '<html>403 ERROR</html>'; return 0; }
MediaUnlockTest_DisneyPlus 4
printf 'DP_403=%s\n' "$(clean_ansi "${disney[ustatus]}")"

# 16. AmazonPV CN -> China|[CN]|RED (not Yes|[CN]!), RU/IR embargo -> Block|[IR]
curl(){ printf '{"currentTerritory":"CN"}'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_CN=%s|%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")" "$([[ "${amazon[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

curl(){ printf '{"currentTerritory":"IR"}'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_IR=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

# 17. YouTube countryCode fallback + premiumPurchaseButton + RU NoPrem|[RU] + CN China|[CN]|RED
curl(){ printf '{"countryCode":"DE"} premiumPurchaseButton'; return 0; }
MediaUnlockTest_YouTube_Premium 4
printf 'YT_FALLBACK=%s|%s\n' "$(clean_ansi "${youtube[ustatus]}")" "$(clean_ansi "${youtube[uregion]}")"

curl(){ printf '{"contentRegion":"RU"} Premium is not available in your country'; return 0; }
MediaUnlockTest_YouTube_Premium 4
printf 'YT_RU=%s|%s\n' "$(clean_ansi "${youtube[ustatus]}")" "$(clean_ansi "${youtube[uregion]}")"

curl(){ printf '{"contentRegion":"CN"}'; return 0; }
MediaUnlockTest_YouTube_Premium 4
printf 'YT_CN=%s|%s|%s\n' "$(clean_ansi "${youtube[ustatus]}")" "$(clean_ansi "${youtube[uregion]}")" "$([[ "${youtube[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

# 18. Netflix requestCountry fallback on 404 -> NF.Only|[SG]
curl(){ printf '{"requestCountry":{"id":"SG"}} Oh no!\n404'; return 0; }
MediaUnlockTest_Netflix 4
printf 'NF_REQCC=%s|%s\n' "$(clean_ansi "${netflix[ustatus]}")" "$(clean_ansi "${netflix[uregion]}")"

# 19. Reddit 2-tier TLS 1.3: --tlsv1.3 --tls-max 1.3 200 -> Yes|[US], fallback without --tls-max -> Yes|[JP], 403 -> Block, 200 block page -> Block
curl(){
  if [[ "$*" == *"--tlsv1.3"* && "$*" == *"--tls-max 1.3"* ]]; then printf '<div country="US">ok</div>\n200'
  else printf 'BadFlags\n403'
  fi
}
MediaUnlockTest_Reddit 4
printf 'RD_YES=%s|%s\n' "$(clean_ansi "${reddit[ustatus]}")" "$(clean_ansi "${reddit[uregion]}")"

curl(){
  if [[ "$*" == *"--tls-max 1.3"* ]]; then printf '\n000'
  elif [[ "$*" == *"--tlsv1.3"* ]]; then printf '<div country="JP">ok</div>\n200'
  else printf 'Forbidden\n403'
  fi
}
MediaUnlockTest_Reddit 4
printf 'RD_FALLBACK=%s|%s\n' "$(clean_ansi "${reddit[ustatus]}")" "$(clean_ansi "${reddit[uregion]}")"

curl(){ printf 'Forbidden\n403'; return 0; }
MediaUnlockTest_Reddit 4
printf 'RD_BLOCK=%s\n' "$(clean_ansi "${reddit[ustatus]}")"

curl(){ printf 'Whoa there, pardner!\n200'; return 0; }
MediaUnlockTest_Reddit 4
printf 'RD_200BLK=%s\n' "$(clean_ansi "${reddit[ustatus]}")"
"""
    res = run_bash(bash_bin, ["-s"], stdin_data=driver.encode("utf-8"))
    if res.returncode != 0:
        raise AssertionError(f"Mock rule test failed:\n{res.stderr.decode('utf-8', 'replace')}")
    got = dict(line.split("=", 1) for line in res.stdout.decode("utf-8").splitlines() if "=" in line)
    expected = {
        "IG_CN": "China|[CN]|RED",
        "IG_RU": "Block|[RU]",
        "NF_403": "Block",
        "NF_MIX": "Yes|[JP]",
        "NF_404": "NF.Only|[US]",
        "AMZ_V4_EMPTY": "Failed",
        "AMZ_V6_NOAAAA": "v4Only",
        "AMZ_V6_DNS64_TIMEOUT": "Failed",
        "AMZ_V6_DNS64_OK": "Yes|[US]",
        "TT_V6_NOAAAA": "v4Only",
        "TT_APP_CTX": "Yes|[JP]",
        "TT_HK_BLOCK": "Block|[HK]",
        "TT_HK_ABOUT": "Block|[HK]",
        "SP_US": "Yes|[US]|Native",
        "SP_CN": "China|[CN]|RED",
        "SP_RU": "Block|[RU]",
        "SP_403": "Block",
        "SP_ERR": "Failed",
        "GPT_HK": "Block|[HK]",
        "GPT_CN": "China|[CN]|RED",
        "GPT_WEB": "WebOnly|[US]",
        "DP_403": "Block",
        "AMZ_CN": "China|[CN]|RED",
        "AMZ_IR": "Block|[IR]",
        "YT_FALLBACK": "Yes|[DE]",
        "YT_RU": "NoPrem.|[RU]",
        "YT_CN": "China|[CN]|RED",
        "NF_REQCC": "NF.Only|[SG]",
        "RD_YES": "Yes|[US]",
        "RD_FALLBACK": "Yes|[JP]",
        "RD_BLOCK": "Block",
        "RD_200BLK": "Block",
    }
    for k, exp in expected.items():
        if got.get(k) != exp:
            raise AssertionError(f"Mock test {k} mismatch: expected {exp!r}, got {got.get(k)!r}")
    print("[PASS] Mock status rule tests (IGAudio CN/RU, Netflix 403/404/mix, AmazonPV empty->Failed, Spotify US/CN/RU/403/err)")


def verify_live_functions(text: str, bash_bin: str) -> None:
    prefix = build_sourceable_prefix(text)
    driver = prefix + """
YY="en"
set_language
generate_random_user_agent
show_progress_bar(){ :; }
kill_progress_bar(){ :; }
Check_DNS_1(){ echo 1; }
Check_DNS_2(){ echo 1; }
Check_DNS_3(){ echo 1; }
MediaUnlockTest_TikTok 4
MediaUnlockTest_YouTube_Premium 4
MediaUnlockTest_Reddit 4
MediaUnlockTest_InstagramAudio 4
MediaUnlockTest_Meta 4
MediaUnlockTest_Spotify 4
printf 'TIKTOK=%s|%s|%s\n' "$(clean_ansi "${tiktok[ustatus]}")" "$(clean_ansi "${tiktok[uregion]}")" "$(clean_ansi "${tiktok[utype]}")"
printf 'YOUTUBE=%s|%s|%s\n' "$(clean_ansi "${youtube[ustatus]}")" "$(clean_ansi "${youtube[uregion]}")" "$(clean_ansi "${youtube[utype]}")"
printf 'REDDIT=%s|%s|%s\n' "$(clean_ansi "${reddit[ustatus]}")" "$(clean_ansi "${reddit[uregion]}")" "$(clean_ansi "${reddit[utype]}")"
printf 'IGAUDIO=%s|%s|%s\n' "$(clean_ansi "${instagram_audio[ustatus]}")" "$(clean_ansi "${instagram_audio[uregion]}")" "$(clean_ansi "${instagram_audio[utype]}")"
printf 'META=%s|%s|%s\n' "$(clean_ansi "${meta[ustatus]}")" "$(clean_ansi "${meta[uregion]}")" "$(clean_ansi "${meta[utype]}")"
printf 'SPOTIFY=%s|%s|%s\n' "$(clean_ansi "${spotify[ustatus]}")" "$(clean_ansi "${spotify[uregion]}")" "$(clean_ansi "${spotify[utype]}")"
"""
    res = run_bash(bash_bin, ["-s"], stdin_data=driver.encode("utf-8"))
    if res.returncode != 0:
        raise AssertionError(f"Live probe execution failed:\n{res.stderr.decode('utf-8', 'replace')}")
    out = res.stdout.decode("utf-8").strip()
    print("[LIVE] Actual probe results:")
    for line in out.splitlines():
        print("  " + line)

    results = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            results[k] = v.split("|")

    tt_r = results.get("TIKTOK", [])
    if not tt_r or tt_r[0] not in ("Yes", "IDC", "Block", "China"):
        raise AssertionError(f"Live TikTok check unexpected result: {tt_r}")
    if tt_r[0] in ("Yes", "IDC") and not re.match(r"^\[[A-Z]{2}\]$", tt_r[1]):
        raise AssertionError(f"Live TikTok check must return 2-letter ISO region (not sg-tik/ALISG): {tt_r}")

    yt_r = results.get("YOUTUBE", [])
    if not yt_r or yt_r[0] not in ("Yes", "NoPrem.", "China"):
        raise AssertionError(f"Live YouTube check unexpected result: {yt_r}")
    if yt_r[0] == "Yes" and not re.match(r"^\[[A-Z]{2}\]$", yt_r[1]):
        raise AssertionError(f"Live YouTube check missing 2-letter region: {yt_r}")

    meta_r = results.get("META", [])
    if not meta_r or meta_r[0] not in ("Yes", "China", "Block"):
        raise AssertionError(f"Live Meta check unexpected result: {meta_r}")
    if meta_r[0] == "Yes" and not re.match(r"^\[[A-Z]{2}\]$", meta_r[1]):
        raise AssertionError(f"Live Meta check missing 2-letter region: {meta_r}")

    reddit_r = results.get("REDDIT", [])
    if not reddit_r or reddit_r[0] not in ("Yes", "Block"):
        raise AssertionError(f"Live Reddit check unexpected result: {reddit_r}")

    ig_r = results.get("IGAUDIO", [])
    if not ig_r or ig_r[0] not in ("Yes", "Block", "Failed"):
        raise AssertionError(f"Live InstagramAudio check unexpected result: {ig_r}")

    sp_r = results.get("SPOTIFY", [])
    if not sp_r or sp_r[0] not in ("Yes", "Block", "China"):
        raise AssertionError(f"Live Spotify check unexpected result: {sp_r}")
    if sp_r[0] == "Yes" and not re.match(r"^\[[A-Z]{2}\]$", sp_r[1]):
        raise AssertionError(f"Live Spotify check missing 2-letter region: {sp_r}")

    print("[PASS] Live function probe checks completed")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify patched ip.sh.")
    parser.add_argument("script", type=Path, default=Path("ip.sh"), nargs="?")
    parser.add_argument("--live", action="store_true", help="Run live network checks for Reddit, IGAudio, Meta, Spotify")
    args = parser.parse_args()

    bash_bin = find_bash()
    text = verify_static(args.script, bash_bin)
    verify_layout_and_json(text, bash_bin)
    verify_mock_status_rules(text, bash_bin)
    if args.live:
        verify_live_functions(text, bash_bin)
    print("All IPQuality verifications passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
