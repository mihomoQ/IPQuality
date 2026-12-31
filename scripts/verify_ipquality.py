#!/usr/bin/env python3
"""Verify ip.sh: syntax, AGPL-3.0 hygiene, zero ads/dead code, 72-col layout, red CN, JSON, and live probes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True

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

    # 1. Zero ad references, dead code & strict AGPL-3.0 baseline hygiene (zero XYCS-1.0 contamination)
    if re.search(r"ref/(?:ad[^\s\"']*|sponsor)\.ans", text):
        raise AssertionError("Found sponsor/ad .ans reference in ip.sh")
    for dead_tok in ("show_ad(", "read_ref(", "is_private_ipv4(", "is_private_ipv6(", "get_sorted_mx_records(", "ADLines", "IATA_Database", "Media_Cookie", "ipqs["):
        if dead_tok in text:
            raise AssertionError(f"Dead code token still present in ip.sh: {dead_tok}")
    if "XYCS-1.0" in text or "Sponsorship Preservation" in text:
        raise AssertionError("Found XYCS-1.0 text in ip.sh; must remain strictly on AGPL-3.0 baseline!")
    if "GNU Affero General Public License v3.0 (AGPL-3.0)" not in text:
        raise AssertionError("Missing AGPL-3.0 modification notice header in ip.sh!")
    if "https://Check.Place" in text or "https://IP.Check.Place" in text or "xykt/IPQuality/main/" in text or "xykt/IPQuality/raw/" in text or "xykt/IPQuality@" in text:
        raise AssertionError("Mutable upstream Check.Place / xykt URL still present in ip.sh!")
    if re.search(r"hits\.xykt\.de|xy系列脚本|xy scripts|stail\[thanks\]", text, re.I):
        raise AssertionError("Legacy xykt counter endpoint or footer text still present in ip.sh!")
    if text.count("https://hits.aa.jp.eu.org/hit") != 1:
        raise AssertionError("Expected exactly one https://hits.aa.jp.eu.org/hit counter endpoint in ip.sh!")
    m_counter = re.search(r"^countRunTimes\(\)\{(.*?)^\}", text, re.M | re.S)
    if not m_counter:
        raise AssertionError("Cannot locate countRunTimes() in ip.sh!")
    for tok in ("-X POST", "--connect-timeout 2", "--max-time 3", "--max-filesize 128", "X-IPQuality: 1"):
        if tok not in m_counter.group(1):
            raise AssertionError(f"Missing counter safeguard {tok!r} in countRunTimes()!")
    repo_root = script_path.resolve().parent
    lic_path = repo_root / "LICENSE"
    if not lic_path.is_file():
        raise AssertionError("Missing verbatim GNU AGPLv3 LICENSE file in repository root!")
    lic_norm = lic_path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(lic_norm).hexdigest() != "8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef":
        raise AssertionError("LICENSE does not match verbatim GNU AGPLv3 SHA-256!")
    for forbidden_rel in (
        "res",
        "README_EN.md",
        ".github/FUNDING.yml",
        "scripts/sync_upstream.sh",
        "scripts/patch_ipquality.py",
        "ref/sponsor.ans",
        "ref/cookies.txt",
        "ref/dnsbl.list",
        "ref/iata-icao.csv",
    ):
        if (repo_root / forbidden_rel).exists():
            raise AssertionError(f"Unused/forbidden legacy path still exists: {forbidden_rel}")

    # 3. Required functions, header metadata & bug-fix assertions present
    if 'shead[git]="https://github.com/mihomoQ/IPQuality"' not in text:
        raise AssertionError("shead[git] was not updated to https://github.com/mihomoQ/IPQuality")
    if 'shead[git]="https://github.com/xykt/IPQuality"' in text:
        raise AssertionError("Upstream xykt/IPQuality shead[git] still present!")
    if 'script_version="v2026-12-24"' not in text:
        # Allow future upstream dates > v2026-12-24
        m_ver = re.search(r'^script_version="(v\d{4}-\d{2}-\d{2})"$', text, re.MULTILINE)
        if not m_ver or m_ver.group(1) < "v2026-12-24":
            raise AssertionError(f"script_version too old or missing: {m_ver.group(1) if m_ver else None}")
    if 'meta.com/about/' in text:
        raise AssertionError("Removed meta.com/about/ fallback still present in ip.sh")
    if 'shead[bash]="bash <(curl -sL https://ba.sh/IPQuality)"' not in text:
        raise AssertionError("CN shead[bash] short link missing")
    if 'shead[bash]="bash <(curl -sL https://ba.sh/IPQuality) -E"' not in text:
        raise AssertionError("EN shead[bash] short link missing")
    for fn in (
        "db_provenance",
        "db_proxycheck",
        "db_maxmind",
        "db_scamalytics",
        "db_ipapi",
        "db_abuseipdb",
        "db_ip2location",
        "db_ipdata",
        "_show_provenance",
        "MediaUnlockTest_Netflix",
        "MediaUnlockTest_PrimeVideo_Region",
        "MediaUnlockTest_Reddit",
        "MediaUnlockTest_InstagramAudio",
        "MetaAITest",
        "MediaUnlockTest_Spotify",
        "ClaudeTest",
        "GeminiTest",
        "GrokTest",
        "WebTest_Wikipedia",
        "show_media",
    ):
        if f"{fn}()" not in text:
            raise AssertionError(f"Missing function {fn}() in ip.sh")
    if "db_dbip()" in text or "db_ipwhois()" in text or 'DBIP:' in text or '"IPWHOIS"' in text or "ipinfo.check.place" in text:
        raise AssertionError("Removed db_dbip()/db_ipwhois()/DBIP/IPWHOIS/ipinfo.check.place still present in ip.sh!")
    if 'declare -a services=("Gmail" "Outlook" "Yahoo" "Apple" "QQ" "GMX" "163" "Proton" "Fastmail" "Zoho" "Yandex")' not in text:
        raise AssertionError("Updated 11-provider modern mail service list missing in ip.sh!")
    if 'https://www.meta.ai/' not in text or 'https://api-by-xycs-1-license.check.place/' not in text:
        raise AssertionError("MetaAI probe or temporary upstream proxy URL missing!")
    if '[[ $Ftmpresult == *"Please wait..."* ]]&&STmpresult=' in text:
        raise AssertionError("TikTok STmpresult fallback bug was not fixed!")
    if '[[ -z $tmpresult || $tmpresult == "curl"* ]]' not in text:
        raise AssertionError("AmazonPV empty-response Failed fix missing!")
    if 'smedia[v4only]' not in text or 'Back_Gray="\\033[100m"' not in text or 'Font_Gray="\\033[90m"' not in text:
        raise AssertionError("Dark-gray font/badge support missing!")
    if 'sfactor[na]="$Font_Gray$Font_B 无 $Font_Suffix"' not in text or 'sfactor[na]="$Font_Gray$Font_B N/A$Font_Suffix"' not in text:
        raise AssertionError("Dark-gray sfactor[na] missing!")
    if 'sbasic[title]="一、基础信息"' not in text or 'sbasic[title]="1. Basic Information"' not in text:
        raise AssertionError("Clean Section 1 heading missing!")
    if 'zen.spamhaus.org' not in text or '_dnsbl_check_spamhaus' not in text:
        raise AssertionError("Curated DNSBL with direct Spamhaus check missing!")
    if 'ref/dnsbl.list' in text:
        raise AssertionError("Stale upstream ref/dnsbl.list download still present!")
    if 'nc -s $IP -p25' in text:
        raise AssertionError("Legacy nc -s $IP -p25 probe still present!")
    if '\u200b' in text:
        raise AssertionError("Hidden U+200B zero-width space found in ip.sh!")
    if 'Skip email & DNSBL check' not in text or 'mode_skip_mail' not in text:
        raise AssertionError("-S skip mail/DNSBL option missing!")
    if 'socks5h://' not in text or '_save_assoc' not in text or 'CONCURRENT_STAGE' not in text:
        raise AssertionError("Batch B proxy normalization or stage concurrency missing!")
    if 'routing-history' in text or 'Reverse DNS:' in text or '反向解析：' in text or '_mask_ptr' in text:
        raise AssertionError("Removed BGP routing-history / Reverse DNS / _mask_ptr still present in ip.sh!")
    if 'dig $fam +noall +comments +answer' not in text or 'auth.spamrats.com' not in text or 'bl.ipv6.spameatingmonkey.net' not in text:
        raise AssertionError("Spamhaus protocol-aware fallback or expanded IPv4/IPv6 DNSBLs missing!")
    rbl_blocks = [b for b in re.findall(r'rbl_zones=\((.*?)\)', text, re.S) if b.strip()]
    if len(rbl_blocks) != 2:
        raise AssertionError(f"Expected 2 rbl_zones blocks (IPv4 + IPv6), got {len(rbl_blocks)}")
    v4_list = re.findall(r'"([^"]+)"', rbl_blocks[0])
    v6_list = re.findall(r'"([^"]+)"', rbl_blocks[1])
    if len(v4_list) != 50 or len(set(v4_list)) != 50:
        raise AssertionError(f"Expected 50 unique IPv4 rbl_zones (+ Spamhaus = 51), got count={len(v4_list)} unique={len(set(v4_list))}")
    if len(v6_list) != 6 or len(set(v6_list)) != 6:
        raise AssertionError(f"Expected 6 unique IPv6 rbl_zones (+ Spamhaus = 7), got count={len(v6_list)} unique={len(set(v6_list))}")
    for retired in ("0spam-killlist.fusionzero.com", "access.redhawk.org", "blackholes.five-ten-sg.com", "dev.null.dk", "bsb.empty.us", "rbl.iprange.net", "ipv6.blacklist.woody.ch"):
        if retired in v4_list or retired in v6_list:
            raise AssertionError(f"Retired MultiRBL R.I.P. zone still present: {retired}")
    if "bl.suomispam.net" in v6_list:
        raise AssertionError("bl.suomispam.net failed IPv6 RFC 5782 check and must not be in IPv6 rbl_zones!")
    if '${Font_Black}+${Font_Suffix}' not in text:
        raise AssertionError("Single-line 72-col upstream-style mail pill format missing!")
    if '_jstr "$(clean_ansi "${tiktok[uregion]}"' not in text:
        raise AssertionError("Media fields in save_json() must be escaped via _jstr!")
    if 'echo "https://maps.google.com/?q=$lat,$lon"' not in text:
        raise AssertionError("Direct Google Maps URL fix missing!")
    if '"CN-HK"' not in text or '"CN-MO"' not in text:
        raise AssertionError("ipregistry HK/MO normalization missing!")
    if 'sinfo[social]="正在检测社交平台 "' not in text or 'sinfo[social]="Checking social media "' not in text:
        raise AssertionError("Social progress bar labels missing!")
    if 'smedia[title]="五、流媒体、社交及AI服务解锁检测"' not in text:
        raise AssertionError("Updated Section 5 CN title missing!")
    if 'signup/public/v1/account?validate=1' not in text:
        raise AssertionError("Spotify validate=1 GET endpoint missing!")
    if "facebookexternalhit" in text:
        raise AssertionError("Forbidden crawler UA facebookexternalhit found in ip.sh!")
    if 'https://ba.sh/IPQuality) [-4]' not in text:
        raise AssertionError("shelp_lines parameter URL not updated to ba.sh/IPQuality!")
    if '.Info.Provenance = {' not in text or '--arg nb "$_prov_nb"' not in text:
        raise AssertionError("jq --arg safe Provenance serialization missing!")
    if '198.18.0.0' not in text or '@1.1.1.1' not in text:
        raise AssertionError("Hardened Check_DNS_* helpers missing!")
    if 'https://chatgpt.com/cdn-cgi/trace' not in text or '[ "$code" = "200" ]&&r1=""' not in text:
        raise AssertionError("Hardened OpenAITest checks missing!")
    if '_emit_json_outputs' not in text or '[ -t 1 ]&&clear' not in text:
        raise AssertionError("Safe JSON / clear guard missing!")

    # 4. Syntax check + instant -h check (zero network)
    res = run_bash(bash_bin, ["-n", str(script_path)])
    if res.returncode != 0:
        raise AssertionError(f"bash -n failed:\n{res.stderr.decode('utf-8', 'replace')}")
    hres = subprocess.run([bash_bin, str(script_path), "-h"], capture_output=True, timeout=5)
    if hres.returncode != 0:
        raise AssertionError(f"ip.sh -h failed: rc={hres.returncode}")
    hout = hres.stdout.decode("utf-8", "replace")
    if "-S" not in hout or "https://ba.sh/IPQuality" not in hout:
        raise AssertionError(f"Unexpected ip.sh -h output:\n{hout}")

    print("[PASS] Static checks, zero ads/dead code, AGPL-3.0 hygiene, bash -n, instant -h")
    return text


def build_sourceable_prefix(text: str) -> str:
    marker = "\ngenerate_random_user_agent\n"
    idx = text.rfind(marker)
    if idx == -1:
        raise AssertionError("Could not locate top-level entrypoint 'generate_random_user_agent' in ip.sh")
    return text[:idx] + "\n"


def verify_layout_and_json(text: str, bash_bin: str, require_jq: bool = False) -> None:
    prefix = build_sourceable_prefix(text)

    for lang in ("cn", "en"):
        driver = prefix + f"""
YY="{lang}"
set_language
IP="185.233.10.20"
IPhide="185.233.*.*"
fullIP=0
maxmind=([asn]="15924" [org]="Vodafone Net Iletisim Hizmetleri AS" [dms]="null" [map]="null" [countrycode]="TR" [country]="Turkey" [regcountrycode]="DE" [regcountry]="Germany" [timezone]="Europe/Istanbul")
prov=([prefix]="185.233.10.0/24" [rir]="RIPE" [org]="IPXO Suballoc" [reg_year]="2024" [lease]="IPXO")
ip2location=([countrycode]="HK" [proxy]="false" [score]="3" [risk]="${{sscore[low]}}")
ipapi=([countrycode]="HK" [proxy]="false")
ipregistry=([countrycode]="CN" [proxy]="false")
ipdata=([countrycode]="HK" [proxy]="null")
scamalytics=([countrycode]="HK" [proxy]="false" [score]="0" [risk]="${{sscore[low]}}")
ipinfo=([countrycode]="HK" [proxy]="false")
proxycheck=([countrycode]="HK" [proxy]="false" [tor]="false" [vpn]="false" [server]="true" [score]="33" [risk]="${{sscore[medium]}}")
tiktok=([ustatus]="${{smedia[yes]}}" [uregion]=" [ALISG] " [utype]="${{smedia[dns]}}")
disney=([ustatus]="${{smedia[yes]}}" [uregion]="  [HK]   " [utype]="${{smedia[dns]}}")
netflix=([ustatus]="${{smedia[org]}}" [uregion]="  [US]   " [utype]="${{smedia[dns]}}")
youtube=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
amazon=([ustatus]="${{smedia[v4only]}}" [uregion]="${{smedia[nodata]}}" [utype]="${{smedia[nodata]}}")
spotify=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
instagram_audio=([ustatus]="${{smedia[cn]}}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${{smedia[nodata]}}")
chatgpt=([ustatus]="${{smedia[no]}}" [uregion]="  [HK]   " [utype]="${{smedia[nodata]}}")
claude=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
gemini=([ustatus]="${{smedia[captcha]}}" [uregion]="  [US]   " [utype]="${{smedia[nodata]}}")
metaai=([ustatus]="${{smedia[cn]}}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${{smedia[nodata]}}")
grok=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
reddit=([ustatus]="${{smedia[yes]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
wikipedia=([ustatus]="${{smedia[readonly]}}" [uregion]="  [US]   " [utype]="${{smedia[native]}}")
show_head
show_basic
show_type
show_score
show_factor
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
                raise AssertionError("Expected CN ba.sh/IPQuality short link in show_head")
            if "租赁:IPXO" not in out or "185.233.*.*/24" not in out:
                raise AssertionError("Expected masked netblock and IPXO lease badge in cn show_basic")
            if "路由历史" in out or "反向解析" in out:
                raise AssertionError("Removed BGP history or Reverse DNS still rendered in cn show_basic!")
            if "\x1b[90m\x1b[1m 无 \x1b[0m" not in out:
                raise AssertionError("Expected dark-gray 无 in cn show_factor")
            if "\x1b[33m[CN]\x1b[0m" not in out:
                raise AssertionError("Expected yellow minority drifted [CN] in cn show_factor")
        else:
            if "\x1b[42m\x1b[37m Native \x1b[0m" not in out or "\x1b[43m\x1b[37m ViaDNS \x1b[0m" not in out:
                raise AssertionError("Expected green Native and yellow ViaDNS background badges in en show_media")
            if "\x1b[100m\x1b[37m v4Only \x1b[0m" not in out:
                raise AssertionError("Expected dark-gray v4Only badge in en show_media")
            if "bash <(curl -sL https://ba.sh/IPQuality) -E" not in out:
                raise AssertionError("Expected EN ba.sh/IPQuality -E short link in show_head")
            if "Lease:IPXO" not in out or "185.233.*.*/24" not in out:
                raise AssertionError("Expected masked netblock and IPXO lease badge in en show_basic")
            if "BGP History" in out or "Reverse DNS" in out:
                raise AssertionError("Removed BGP History or Reverse DNS still rendered in en show_basic!")
            if "\x1b[90m\x1b[1m N/A\x1b[0m" not in out:
                raise AssertionError("Expected dark-gray N/A in en show_factor")
            if "\x1b[33m[CN]\x1b[0m" not in out:
                raise AssertionError("Expected yellow minority drifted [CN] in en show_factor")

        lines = [line.lstrip("\r") for line in out.splitlines()]
        for lineno, line in enumerate(lines, start=1):
            w = display_width(line)
            if w > 72:
                raise AssertionError(
                    f"show_media ({lang}) line {lineno} exceeds 72 columns (width={w}): {ANSI_RE.sub('', line)!r}"
                )
        plain = "\n".join(ANSI_RE.sub("", l) for l in lines)
        svc_prefix = "服务商： " if lang == "cn" else "Service: "
        svc_rows = [l for l in plain.splitlines() if l.startswith(svc_prefix)]
        if len(svc_rows) != 2:
            raise AssertionError(f"Expected 2 horizontal 7-column service rows ({lang}), got {len(svc_rows)}: {svc_rows!r}")
        for token in ("TikTok", "Disney+", "Netflix", "YouTube", "AmazonPV", "Spotify", "IGAudio", "ChatGPT", "Claude", "Gemini", "MetaAI", "Grok", "Reddit", "Wikipedia", "[ALISG]"):
            if token not in plain:
                raise AssertionError(f"Missing token {token} in show_media ({lang})")
        print(f"[PASS] 7x2 Layout & red [CN] + [ALISG] + type badges check ({lang}, max width={max(display_width(l) for l in lines)}/72):")
        for l in plain.splitlines():
            if lang == "cn" or any(l.startswith(p) for p in ("Service:", "Status:", "Region:", "Type:")):
                print("  " + l)

    # Verify non-CN/EN language (-l jp) renders Section 5 badges properly within 72 cols + Section 2/3 & CJK/lease 72-col caps
    extra_layout_driver = prefix + r"""
YY="jp"
set_language
IP="2606:4700:abcd:1234::1"
IPhide="2606:4700:abcd:*:*:*:*:*"
fullIP=0
tiktok=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
disney=([ustatus]="${smedia[no]}" [uregion]="  [HK]   " [utype]="${smedia[nodata]}")
netflix=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[dns]}")
youtube=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
amazon=([ustatus]="${smedia[v4only]}" [uregion]="${smedia[nodata]}" [utype]="${smedia[nodata]}")
spotify=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
instagram_audio=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
chatgpt=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
claude=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
gemini=([ustatus]="${smedia[captcha]}" [uregion]="  [JP]   " [utype]="${smedia[nodata]}")
metaai=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
grok=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
reddit=([ustatus]="${smedia[yes]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
wikipedia=([ustatus]="${smedia[readonly]}" [uregion]="  [JP]   " [utype]="${smedia[native]}")
show_media
YY="cn"
set_language
prov=([prefix]="2606:4700:abcd:1234::/48" [rir]="APNIC" [org]="" [reg_year]="2026" [lease]="IPv4.Global")
_show_provenance
prov=([prefix]="38.240.1.0/24" [rir]="ARIN" [org]="中国电信股份有限公司江苏省分公司互联网数据中心网络运行维护中心" [reg_year]="2026" [lease]="")
IP="38.240.1.1"
_show_provenance
prov=([prefix]="185.233.10.0/24" [rir]="RIPE" [org]=$'LLC "Selectel" \x1b[31mINJ\x1b[0m' [reg_year]="2024" [lease]="")
IP="185.233.10.20"
_show_provenance
ipinfo=([susetype]="${stype[isp]}" [scomtype]="${stype[isp]}")
ipregistry=([susetype]="${stype[isp]}" [scomtype]="${stype[isp]}")
ipapi=()
ip2location=([susetype]="${stype[isp]}" [scomtype]="${stype[isp]}")
abuseipdb=([susetype]="${stype[isp]}")
show_type
ip2location=([score]="null" [risk]="")
scamalytics=([score]="null" [risk]="")
ipapi=([score]="" [scorenum]="null" [risk]="")
abuseipdb=([score]="null" [risk]="")
proxycheck=([score]="100" [risk]="${sscore[veryhigh]}")
show_score
proxycheck=([score]="0" [risk]="${sscore[low]}")
show_score
mode_lite=1
proxycheck=([countrycode]="TR" [proxy]="false" [tor]="false" [vpn]="false" [server]="true")
ipregistry=([countrycode]="TR" [proxy]="false")
ipinfo=([countrycode]="TR" [proxy]="false")
show_factor_lite
mode_lite=0
smail[local]=1; smail[remote]=1; smail[skipped]=0; smail[proxy_skip]=0
for _s in "${services[@]}"; do smail[$_s]="${Font_Black}+${Font_Suffix}${Back_Green}${Font_White}${Font_B}${_s}${Font_Suffix}"; done
smail[GMX]="${Font_Black}!${Font_Suffix}${Back_Yellow}${Font_White}${Font_B}GMX${Font_Suffix}"
smail[Apple]="${Font_Black}-${Font_Suffix}${Back_Red}${Font_White}${Font_B}Apple${Font_Suffix}"
smail[t]=40; smail[c]=37; smail[m]=1; smail[b]=2
smail[sdnsbl]="$Font_Cyan${smail[dnsbl]}  ${smail[available]}40   ${smail[clean]}37   ${smail[marked]}1   ${smail[blacklisted]}2$Font_Suffix"
smail[bl_hits]="zen.spamhaus.org(SBL/XBL),bl.spamcop.net,b.barracudacentral.org,dnsbl-1.uceprotect.net"
smail[mk_hits]="dyna.spamrats.com,torexit.dan.me.uk"
show_mail 4
show_mail 6
YY="en"
set_language
proxycheck=([score]="100" [risk]="${sscore[veryhigh]}")
show_score
proxycheck=([score]="0" [risk]="${sscore[low]}")
show_score
smail[local]=1; smail[remote]=1; smail[skipped]=0; smail[proxy_skip]=0
for _s in "${services[@]}"; do smail[$_s]="${Font_Black}+${Font_Suffix}${Back_Green}${Font_White}${Font_B}${_s}${Font_Suffix}"; done
smail[GMX]="${Font_Black}!${Font_Suffix}${Back_Yellow}${Font_White}${Font_B}GMX${Font_Suffix}"
smail[Apple]="${Font_Black}-${Font_Suffix}${Back_Red}${Font_White}${Font_B}Apple${Font_Suffix}"
smail[sdnsbl]="$Font_Cyan${smail[dnsbl]}  ${smail[available]}40   ${smail[clean]}37   ${smail[marked]}1   ${smail[blacklisted]}2$Font_Suffix"
show_mail 4
smail[skipped]=1
show_mail 4
"""
    el_res = run_bash(bash_bin, ["-s"], stdin_data=extra_layout_driver.encode("utf-8"))
    if el_res.returncode != 0:
        raise AssertionError(f"Extra layout check failed:\n{el_res.stderr.decode('utf-8', 'replace')}")
    el_out = el_res.stdout.decode("utf-8")
    if "Yes" not in el_out or "Native" not in el_out or "ViaDNS" not in el_out:
        raise AssertionError("Non-CN/EN (-l jp) Section 5 badges rendered blank!")
    if "ull|" in el_out:
        raise AssertionError("Section 3 show_score rendered 'ull|' on null score!")
    if "\x1b[31mINJ" in el_out:
        raise AssertionError("Unsanitized terminal escape leaked from prov[org]!")
    if "IPv4.Global" not in el_out:
        raise AssertionError("Lease badge missing from extra layout test!")
    if "ProxyCheck：" not in el_out:
        raise AssertionError("ProxyCheck score row missing in extra layout test!")
    el_plain_lines = [ANSI_RE.sub("", line.lstrip("\r")) for line in el_out.splitlines()]
    expected_mail_tail = "+Gmail+Outlook+Yahoo-Apple+QQ!GMX+163+Proton+Fastmail+Zoho+Yandex"
    cn_mail_lines = [l for l in el_plain_lines if l.startswith("通信：")]
    en_mail_lines = [l for l in el_plain_lines if l.startswith("Conn: ")]
    if not cn_mail_lines or any(l != f"通信：{expected_mail_tail}" or display_width(l) != 71 for l in cn_mail_lines):
        raise AssertionError(f"CN show_mail provider line must be single-line exact 71 cols, got: {cn_mail_lines!r}")
    if not en_mail_lines or any(l != f"Conn: {expected_mail_tail}" or display_width(l) != 71 for l in en_mail_lines):
        raise AssertionError(f"EN show_mail provider line must be single-line exact 71 cols, got: {en_mail_lines!r}")
    for lineno, line in enumerate(el_out.splitlines(), start=1):
        w = display_width(line.lstrip("\r"))
        if w > 72:
            raise AssertionError(
                f"Extra layout line {lineno} exceeds 72 cols (width={w}): {ANSI_RE.sub('', line)!r}"
            )
    print("[PASS] Extra layout checks (-l jp, CJK/lease 72-col cap, ctrl-char strip, 1-line 72-col show_mail CN/EN, Section 2/3 guards)")

    # Verify real Check_DNS_1/2/3 behavior (proxy skip, 198.18/15, Cloudflare 2-A no-false-ViaDNS, wildcard public cross-check)
    dns_driver = prefix + r"""
printf 'DNS_FAKE=%s\n' "$(Check_DNS_IP 198.18.0.1 8.8.8.8)"
usePROXY=" -x socks5://127.0.0.1:1080"
dig(){ echo "SHOULD_NOT_CALL"; }
printf 'DNS_PROXY=%s%s%s\n' "$(Check_DNS_1 example.com)" "$(Check_DNS_2 example.com)" "$(Check_DNS_3 example.com)"
usePROXY=""
dig(){
  if [[ "$*" == *"@1.1.1.1"* && "$*" == *"cf.example"* ]]; then printf '104.18.1.1\n172.64.1.1\n'
  elif [[ "$*" == *"cf.example"* ]]; then printf '104.18.1.1\n172.64.1.1\n'
  elif [[ "$*" == *"@1.1.1.1"* && "$*" == *"nf.example"* ]]; then printf '54.1.1.1\n54.1.1.2\n54.1.1.3\n'
  elif [[ "$*" == *"nf.example"* ]]; then printf '198.51.100.9\n'
  elif [[ "$*" == *"@1.1.1.1"* && "$*" == *"wild.example"* ]]; then printf ';; flags: qr; QUERY: 1, ANSWER: 1, AUTHORITY: 0\n'
  elif [[ "$*" == *"wild.example"* ]]; then printf ';; flags: qr; QUERY: 1, ANSWER: 1, AUTHORITY: 0\n'
  elif [[ "$*" == *"@1.1.1.1"* && "$*" == *"hijack.example"* ]]; then printf ';; flags: qr; QUERY: 1, ANSWER: 0, AUTHORITY: 1\n'
  elif [[ "$*" == *"hijack.example"* ]]; then printf ';; flags: qr; QUERY: 1, ANSWER: 1, AUTHORITY: 0\n'
  fi
}
printf 'DNS2_CF2=%s\n' "$(Check_DNS_2 cf.example)"
printf 'DNS2_NF1=%s\n' "$(Check_DNS_2 nf.example)"
printf 'DNS3_WILD=%s\n' "$(Check_DNS_3 wild.example)"
printf 'DNS3_HIJACK=%s\n' "$(Check_DNS_3 hijack.example)"
"""
    d_res = run_bash(bash_bin, ["-s"], stdin_data=dns_driver.encode("utf-8"))
    if d_res.returncode != 0:
        raise AssertionError(f"Check_DNS test failed:\n{d_res.stderr.decode('utf-8', 'replace')}")
    dgot = dict(line.split("=", 1) for line in d_res.stdout.decode("utf-8").splitlines() if "=" in line)
    dexp = {
        "DNS_FAKE": "0",
        "DNS_PROXY": "111",
        "DNS2_CF2": "1",
        "DNS2_NF1": "0",
        "DNS3_WILD": "1",
        "DNS3_HIJACK": "0",
    }
    for k, exp in dexp.items():
        if dgot.get(k) != exp:
            raise AssertionError(f"Check_DNS test {k} mismatch: expected {exp!r}, got {dgot.get(k)!r}")
    print("[PASS] Check_DNS_1/2/3 tests (fake-IP, proxy skip, Cloudflare 2-A native, wildcard cross-check)")

    # Verify save_json cleanly strips red [CN] ANSI to pure "CN" and includes Spotify/Meta/InstagramAudio
    jq_check = run_bash(bash_bin, ["-c", "command -v jq >/dev/null 2>&1"])
    if jq_check.returncode == 0:
        json_driver = prefix + r"""
YY="en"
set_language
ipjson='{"Head":{},"Info":{},"Type":{},"Score":{},"Factor":{},"Media":{},"Mail":{}}'
IP="1.1.1.1"
IPhide="1.1.*.*"
fullIP=0
maxmind=([asn]="13335" [org]='Cloudflare "Inc" \ Edge' [city]='San "Jose"' [countrycode]="US" [regcountrycode]="US")
prov=([prefix]="1.1.1.0/24" [rir]="APNIC" [org]='LLC "Selectel" \ $(evil) | .' [reg_year]="2011" [alloc_type]="allocated" [lease]="")
proxycheck=([countrycode]="US" [score]="33" [proxy]="false" [tor]="false" [vpn]="false" [server]="true")
ipinfo=([countrycode]='a"')
tiktok=([ustatus]="${smedia[yes]}" [uregion]='  [US"\(1+1)]   ' [utype]="${smedia[native]}")
disney=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
netflix=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
youtube=([ustatus]="${smedia[cn]}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${smedia[nodata]}")
amazon=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
spotify=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
instagram_audio=([ustatus]="${smedia[no]}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${smedia[nodata]}")
chatgpt=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
claude=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
gemini=([ustatus]="${smedia[captcha]}" [uregion]="  [US]   " [utype]="${smedia[nodata]}")
metaai=([ustatus]="${smedia[cn]}" [uregion]="  $Font_Red[CN]$Font_Green   " [utype]="${smedia[nodata]}")
grok=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
reddit=([ustatus]="${smedia[yes]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
wikipedia=([ustatus]="${smedia[readonly]}" [uregion]="  [US]   " [utype]="${smedia[native]}")
smail[local]=1
smail[remote]=1
smail[t]=40; smail[c]=38; smail[m]=1; smail[b]=1
smail[bl_hits]="zen.spamhaus.org(SBL)"
smail[mk_hits]="dyna.spamrats.com"
smailstatus=([Gmail]="true" [GMX]="false")
smaildetail=([Gmail]="ok" [GMX]="rejected")
save_json
printf '%s' "$ipjson"
"""
        jres = run_bash(bash_bin, ["-s"], stdin_data=json_driver.encode("utf-8"))
        if jres.returncode != 0:
            raise AssertionError(f"save_json failed:\n{jres.stderr.decode('utf-8', 'replace')}")
        parsed = json.loads(jres.stdout.decode("utf-8"))
        media = parsed.get("Media", {})
        assert media.get("TikTok", {}).get("Region") == 'US"\\(1+1)', f"Media jq-escape failed: {media.get('TikTok')}"
        assert media.get("Reddit", {}).get("Region") == "US", f"Bad Reddit JSON: {media.get('Reddit')}"
        assert media.get("InstagramAudio", {}).get("Region") == "CN", f"ANSI leak in InstagramAudio JSON: {media.get('InstagramAudio')}"
        assert media.get("MetaAI", {}).get("Region") == "CN", f"ANSI leak in MetaAI JSON: {media.get('MetaAI')}"
        assert media.get("Youtube", {}).get("Region") == "CN", f"ANSI leak in Youtube JSON: {media.get('Youtube')}"
        assert media.get("Spotify", {}).get("Status") == "Yes" and media.get("Spotify", {}).get("Region") == "US", f"Bad Spotify JSON: {media.get('Spotify')}"
        assert media.get("Claude", {}).get("Status") == "Yes" and media.get("Gemini", {}).get("Status") == "CAPTCHA", f"Bad Claude/Gemini JSON: {media}"
        assert media.get("Grok", {}).get("Status") == "Yes" and media.get("Wikipedia", {}).get("Status") == "RdOnly", f"Bad Grok/Wikipedia JSON: {media}"
        assert parsed.get("Factor", {}).get("CountryCode", {}).get("IPinfo") is None, f"Untrusted 2-char CC leaked into Factor JSON: {parsed.get('Factor')}"
        prov_j = parsed.get("Info", {}).get("Provenance", {})
        assert prov_j.get("RIR") == "APNIC", f"Bad Provenance JSON: {prov_j}"
        assert "PTR" not in prov_j and "FCrDNS" not in prov_j and "BGPOrigins" not in prov_j, f"Removed PTR/BGP fields leaked into JSON: {prov_j}"
        assert prov_j.get("Org") == 'LLC "Selectel" \\ $(evil) | .', f"Quotes/backslash mangled in Provenance.Org: {prov_j}"
        assert prov_j.get("AllocType") == "allocated", f"Bad AllocType: {prov_j}"
        assert parsed.get("Info", {}).get("Organization") == 'Cloudflare "Inc" \\ Edge', f"Bad escaped Organization: {parsed.get('Info')}"
        assert parsed.get("Score", {}).get("ProxyCheck") == "33", f"Bad Score.ProxyCheck: {parsed.get('Score')}"
        assert "DBIP" not in parsed.get("Score", {}), f"Removed DBIP still in Score JSON: {parsed.get('Score')}"
        assert parsed.get("Factor", {}).get("Server", {}).get("ProxyCheck") is True, f"Bad Factor.Server.ProxyCheck: {parsed.get('Factor')}"
        assert "DBIP" not in parsed.get("Factor", {}).get("Proxy", {}) and "IPWHOIS" not in parsed.get("Factor", {}).get("Proxy", {}), f"Removed DBIP/IPWHOIS still in Factor JSON: {parsed.get('Factor')}"
        mail_j = parsed.get("Mail", {})
        assert mail_j.get("Port25") is True and mail_j.get("Skipped") is False, f"Bad Mail JSON: {mail_j}"
        assert mail_j.get("Gmail") is True and mail_j.get("GMX") is False and "Proton" in mail_j and "Yandex" in mail_j, f"Bad Mail provider bools: {mail_j}"
        assert mail_j.get("ProviderDetail", {}).get("GMX") == "rejected", f"Bad ProviderDetail: {mail_j}"
        dbl_j = mail_j.get("DNSBlacklist", {})
        assert dbl_j.get("Hits") == ["zen.spamhaus.org(SBL)"] and dbl_j.get("MarkedHits") == ["dyna.spamrats.com"], f"Bad DNSBL Hits JSON: {dbl_j}"
        print("[PASS] save_json check (clean pure 'CN', jq --arg safe quotes/backslashes + Provenance + Mail/DNSBL Hits + Spotify/Meta/InstagramAudio)")

        # Verify db_provenance RDAP NIR/ALLOCATION/admin fallback + RIPEstat network-info prefix fallback
        prov_driver = prefix + r"""
show_progress_bar(){ :; }
kill_progress_bar(){ :; }
IP="130.17.208.1"
curl(){
  if [[ "$*" == *"network-info"* ]]; then
    printf '{"data":{"prefix":"130.17.208.0/20","asns":["5650"]}}'
  elif [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.registro.br","type":"ALLOCATION","cidr0_cidrs":[{"v4prefix":"130.17.208.0","length":20}],"events":[{"eventAction":"registration","eventDate":"2024-01-01T00:00:00Z"}],"entities":[{"roles":["administrative"],"handle":"ADM-1","vcardArray":["vcard",[["fn",{},"text","Belarus Telecom LLC"]]]}]}'
  fi
}
db_provenance 4
printf 'RDAP_NIR=%s|%s|%s|%s|%s\n' "${prov[rir]}" "${prov[org]}" "${prov[lease]}" "${prov[alloc_type]}" "${prov[prefix]}"

IP="185.158.248.10"
curl(){
  if [[ "$*" == *"network-info"* ]]; then
    printf '{"data":{"prefix":"185.158.248.0/24","asns":["15924"]}}'
  fi
}
db_provenance 4
printf 'NET_FALLBACK=%s\n' "${prov[prefix]}"

IP="2001:8b0:fc63::1"
curl(){
  if [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.ripe.net","name":"UNSPECIFIED-NETNAME","type":"ASSIGNED","cidr0_cidrs":[{"v6prefix":"2001:8b0:fc63::","length":48}],"events":[{"eventAction":"registration","eventDate":"2026-01-01T00:00:00Z"}],"entities":[{"roles":["registrant"],"handle":"AA","vcardArray":["vcard",[["kind",{},"text","individual"],["fn",{},"text","AA"]]]},{"roles":["administrative","technical"],"handle":"AAUK","vcardArray":["vcard",[["kind",{},"text","individual"],["fn",{},"text","Unspecified contact details"]]]},{"roles":["abuse"],"handle":"AAIS1-RIPE","vcardArray":["vcard",[["kind",{},"text","group"],["fn",{},"text","AAISP Support"]]],"entities":[{"roles":["administrative"],"handle":"REVK","vcardArray":["vcard",[["kind",{},"text","individual"],["fn",{},"text","Rev Adrian Kennard"]]]}]}]}'
  fi
}
db_provenance 6
printf 'RDAP_REDACTED=%s|%s|%s|%s\n' "${prov[rir]}" "${prov[prefix]}" "${prov[org]}" "${prov[reg_year]}"

IP="202.96.128.86"
curl(){
  if [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.apnic.net","name":"CHINANET-GD","type":"ALLOCATED PORTABLE","cidr0_cidrs":[{"v4prefix":"202.96.128.0","length":17}],"entities":[{"roles":["technical"],"handle":"IC83-AP","vcardArray":["vcard",[["kind",{},"text","individual"],["fn",{},"text","IPMASTER CHINANET-GD"]]]},{"roles":["administrative"],"handle":"CH93-AP","vcardArray":["vcard",[["kind",{},"text","individual"],["fn",{},"text","Chinanet Hostmaster"]]]}]}'
  fi
}
db_provenance 4
printf 'RDAP_SKIP_INDIV=%s\n' "${prov[org]}"

IP="198.51.100.10"
curl(){
  if [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.arin.net","name":"NAMECHEAP-NET","type":"DIRECT ALLOCATION","cidr0_cidrs":[{"v4prefix":"198.51.100.0","length":24}],"entities":[{"roles":["registrant"],"handle":"NC-1","vcardArray":["vcard",[["fn",{},"text","Namecheap, Inc."]]]}]}'
  fi
}
db_provenance 4
printf 'RDAP_KEEP_NC=%s\n' "${prov[org]}"

curl(){
  if [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.arin.net","name":"NOCIX-NET","type":"DIRECT ALLOCATION","cidr0_cidrs":[{"v4prefix":"198.51.100.0","length":24}],"entities":[{"roles":["registrant"],"handle":"NX-1","vcardArray":["vcard",[["fn",{},"text","Nocix LLC"]]]}]}'
  fi
}
db_provenance 4
printf 'RDAP_KEEP_NOCIX=%s\n' "${prov[org]}"

curl(){
  if [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.ripe.net","name":"UA-HOSTMASTER","type":"ASSIGNED PI","cidr0_cidrs":[{"v4prefix":"198.51.100.0","length":24}],"entities":[{"roles":["registrant"],"handle":"HM-1","vcardArray":["vcard",[["fn",{},"text","Hostmaster LLC"]]]}]}'
  fi
}
db_provenance 4
printf 'RDAP_KEEP_HM=%s\n' "${prov[org]}"

curl(){
  if [[ "$*" == *"rdap.org"* ]]; then
    printf '{"objectClassName":"ip network","port43":"whois.ripe.net","name":"  Unspecified contact details  ","type":"ASSIGNED","cidr0_cidrs":[{"v4prefix":"198.51.100.0","length":24}],"entities":[{"roles":["administrative"],"handle":"HM-ROLE","vcardArray":["vcard",[["fn",{},"text","  Hostmaster  "]]]}]}'
  fi
}
db_provenance 4
printf 'RDAP_TRIM_STRIP=%s\n' "${prov[org]}"
"""
        pres = run_bash(bash_bin, ["-s"], stdin_data=prov_driver.encode("utf-8"))
        if pres.returncode != 0:
            raise AssertionError(f"db_provenance jq test failed:\n{pres.stderr.decode('utf-8', 'replace')}")
        pgot = dict(line.split("=", 1) for line in pres.stdout.decode("utf-8").splitlines() if "=" in line)
        assert pgot.get("RDAP_NIR") == "LACNIC|Belarus Telecom LLC||allocated|130.17.208.0/20", f"Unexpected NIR/lease/alloc: {pgot}"
        assert pgot.get("NET_FALLBACK") == "185.158.248.0/24", f"Expected RIPEstat prefix fallback: {pgot}"
        assert pgot.get("RDAP_REDACTED") == "RIPE|2001:8b0:fc63::/48||2026", f"Placeholder RDAP contact was not stripped: {pgot}"
        assert pgot.get("RDAP_SKIP_INDIV") == "CHINANET-GD", f"Individual admin/tech contact should not override netname: {pgot}"
        assert pgot.get("RDAP_KEEP_NC") == "Namecheap, Inc.", f"False-positive placeholder strip on Namecheap: {pgot}"
        assert pgot.get("RDAP_KEEP_NOCIX") == "Nocix LLC", f"False-positive placeholder strip on Nocix: {pgot}"
        assert pgot.get("RDAP_KEEP_HM") == "Hostmaster LLC", f"False-positive placeholder strip on Hostmaster LLC: {pgot}"
        assert pgot.get("RDAP_TRIM_STRIP") == "", f"Whitespace-padded placeholder was not stripped: {pgot}"
        print("[PASS] db_provenance jq tests (RDAP NIR/ALLOCATION/admin fallback, redacted placeholder strip + non-placeholder guard, RIPEstat prefix fallback)")

        # Verify ipregistry CN-HK / bare 91 / Chinese SAR -> HK/MO, mainland CN-GD -> CN, and radius-free Google Maps URL
        sar_driver = prefix + r"""
show_progress_bar(){ :; }
kill_progress_bar(){ :; }
YY="cn"; set_language
IP="203.186.1.1"
curl(){
  if [[ "$*" == *"api.ipregistry.co"* ]]; then
    printf '{"connection":{"type":"isp"},"company":{"type":"isp"},"location":{"country":{"code":"cn"},"region":{"code":"91","name":"香港"}},"security":{"is_proxy":false,"is_tor":false,"is_tor_exit":false,"is_vpn":false,"is_cloud_provider":false,"is_abuser":false}}'
  fi
}
db_ipregistry 4
printf 'IPREG_HK=%s\n' "${ipregistry[countrycode]}"

curl(){
  if [[ "$*" == *"api.ipregistry.co"* ]]; then
    printf '{"connection":{"type":"isp"},"company":{"type":"isp"},"location":{"country":{"code":"CN"},"region":{"code":"CN-GD","name":"Guangdong"}},"security":{"is_proxy":false,"is_tor":false,"is_tor_exit":false,"is_vpn":false,"is_cloud_provider":false,"is_abuser":false}}'
  fi
}
db_ipregistry 4
printf 'IPREG_CN=%s\n' "${ipregistry[countrycode]}"
printf 'MAP_URL=%s\n' "$(generate_googlemap_url 22.2842 114.1759 "")"
"""
        sres = run_bash(bash_bin, ["-s"], stdin_data=sar_driver.encode("utf-8"))
        if sres.returncode != 0:
            raise AssertionError(f"ipregistry/map test failed:\n{sres.stderr.decode('utf-8', 'replace')}")
        sgot = dict(line.split("=", 1) for line in sres.stdout.decode("utf-8").splitlines() if "=" in line)
        assert sgot.get("IPREG_HK") == "HK", f"Expected cn/91/香港 -> HK: {sgot}"
        assert sgot.get("IPREG_CN") == "CN", f"Expected CN-GD -> CN: {sgot}"
        assert sgot.get("MAP_URL") == "https://maps.google.com/?q=22.2842,114.1759", f"Unexpected map URL: {sgot}"
        print("[PASS] ipregistry SAR normalization & radius-free Google Maps URL tests")

        # Verify db_proxycheck jq parsing across Tor, Hosting, Residential, IPv6 shorthand mismatch, and denied rate-limit
        pc_driver = prefix + r"""
show_progress_bar(){ :; }
kill_progress_bar(){ :; }
YY="en"; set_language
IP="185.220.101.1"
curl(){ printf '{"status":"ok","185.220.101.1":{"isocode":"DE","proxy":"yes","type":"TOR","risk":100}}'; }
db_proxycheck 4
printf 'PC_TOR=%s|%s|%s|%s|%s|%s|%s\n' "${proxycheck[countrycode]}" "${proxycheck[score]}" "${proxycheck[proxy]}" "${proxycheck[tor]}" "${proxycheck[vpn]}" "${proxycheck[server]}" "$(clean_ansi "${proxycheck[risk]}")"

IP="45.33.32.156"
curl(){ printf '{"status":"ok","45.33.32.156":{"isocode":"US","proxy":"no","vpn":"no","type":"Hosting","risk":33}}'; }
db_proxycheck 4
printf 'PC_HOST=%s|%s|%s|%s|%s|%s|%s\n' "${proxycheck[countrycode]}" "${proxycheck[score]}" "${proxycheck[proxy]}" "${proxycheck[tor]}" "${proxycheck[vpn]}" "${proxycheck[server]}" "$(clean_ansi "${proxycheck[risk]}")"

IP="68.76.1.1"
curl(){ printf '{"status":"ok","68.76.1.1":{"isocode":"US","proxy":"no","vpn":"no","type":"Wireless","risk":0}}'; }
db_proxycheck 4
printf 'PC_RES=%s|%s|%s|%s|%s|%s|%s\n' "${proxycheck[countrycode]}" "${proxycheck[score]}" "${proxycheck[proxy]}" "${proxycheck[tor]}" "${proxycheck[vpn]}" "${proxycheck[server]}" "$(clean_ansi "${proxycheck[risk]}")"

IP="2606:4700:4700:0:0:0:0:1111"
curl(){ [[ "$*" == *"-6"* && "$*" == *"-K -"* ]] || { echo "MISSING_FLAGS"; return 1; }; printf '{"status":"ok","2606:4700:4700::1111":{"isocode":"CA","proxy":"no","vpn":"yes","type":"VPN","risk":66}}'; }
db_proxycheck 6
printf 'PC_V6VPN=%s|%s|%s|%s|%s|%s|%s\n' "${proxycheck[countrycode]}" "${proxycheck[score]}" "${proxycheck[proxy]}" "${proxycheck[tor]}" "${proxycheck[vpn]}" "${proxycheck[server]}" "$(clean_ansi "${proxycheck[risk]}")"

IP="198.51.100.9"
curl(){ printf '{"status":"ok","198.51.100.9":{"isocode":"NL","proxy":"yes","vpn":"no","type":"Scraper","risk":75}}'; }
db_proxycheck 4
printf 'PC_SCRAPER=%s|%s|%s|%s\n' "${proxycheck[proxy]}" "${proxycheck[robot]}" "${proxycheck[score]}" "$(clean_ansi "${proxycheck[risk]}")"

IP="1.2.3.4"
curl(){ printf '{"status":"denied","message":"Exhausted daily queries."}'; }
db_proxycheck 4
printf 'PC_DENIED=%s|%s|%s\n' "${proxycheck[countrycode]}" "${proxycheck[score]}" "${proxycheck[proxy]}"
"""
        pcres = run_bash(bash_bin, ["-s"], stdin_data=pc_driver.encode("utf-8"))
        if pcres.returncode != 0:
            raise AssertionError(f"db_proxycheck jq test failed:\n{pcres.stderr.decode('utf-8', 'replace')}")
        pcgot = dict(line.split("=", 1) for line in pcres.stdout.decode("utf-8").splitlines() if "=" in line)
        assert pcgot.get("PC_TOR") == "DE|100|true|true|false||VeryHigh", f"Bad PC_TOR: {pcgot}"
        assert pcgot.get("PC_HOST") == "US|33|false|false|false|true|Medium", f"Bad PC_HOST: {pcgot}"
        assert pcgot.get("PC_RES") == "US|0|false|false|false|false|Low", f"Bad PC_RES: {pcgot}"
        assert pcgot.get("PC_V6VPN") == "CA|66|false|false|true||High", f"Bad PC_V6VPN: {pcgot}"
        assert pcgot.get("PC_SCRAPER") == "true|true|75|High", f"Bad PC_SCRAPER: {pcgot}"
        assert pcgot.get("PC_DENIED") == "||", f"Bad PC_DENIED: {pcgot}"
        print("[PASS] db_proxycheck jq tests (Tor/Hosting/Res/IPv6-VPN+-6+-K/Scraper->robot/denied rate-limit)")
    else:
        if require_jq or os.environ.get("CI") == "true":
            raise AssertionError("jq is required in CI / --require-jq mode to verify save_json and db_provenance jq filters!")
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
curl(){ printf '{"currentTerritory":"US"}\n200\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 6
printf 'AMZ_V6_DNS64_OK=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

# 6d2. AmazonPV hardened classification: 503 empty, 503 with stale territory, DVWebNode ATVServiceRestricted, URL ServiceRestricted, CAPTCHA body, WAF header 202, 429, 200 unknown, 200 maintenance, offsite captive portal
curl(){ printf 'Service Unavailable\n503\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_503_EMPTY=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

curl(){ printf '{"currentTerritory":"US"}\n503\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_503_TERR=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

curl(){ printf '{"currentTerritory":"US","pageType":"ATVServiceRestricted"}\n200\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_DV_RESTRICT=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

curl(){ printf '{"currentTerritory":"DE"}\n200\nhttps://www.primevideo.com/region/eu/ServiceRestricted?ref=foo'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_URL_RESTRICT=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

curl(){ printf '<form action="/errors/validateCaptcha">Type the characters you see</form>\n200\nhttps://www.primevideo.com/errors/validateCaptcha'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_CAPTCHA=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

curl(){
  local df="" prev="" a
  for a in "$@"; do if [ "$prev" = "-D" ]; then df="$a"; break; fi; prev="$a"; done
  [ -n "$df" ] && printf 'HTTP/2 202\r\nX-Amzn-Waf-Action: Challenge\r\n\r\n' >"$df"
  printf '<html>challenge</html>\n202\nhttps://www.primevideo.com/'
}
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_WAF_HDR=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

curl(){ printf 'Too Many Requests\n429\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_429=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

curl(){ printf '<html>unexpected splash page</html>\n200\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_200_UNKNOWN=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

curl(){ printf '{"currentTerritory":"US"} Website Temporarily Unavailable\n200\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_200_MAINT=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

curl(){ printf '{"currentTerritory":"US"}\n200\nhttps://portal.example.com/login'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_OFFSITE=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

curl(){ printf '{"currentTerritory":"US"}\n200\nhttps://www.amazon.com.example.org/login'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_SPOOF_HOST=%s\n' "$(clean_ansi "${amazon[ustatus]}")"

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
curl(){ printf '{"currentTerritory":"CN"}\n200\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_CN=%s|%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")" "$([[ "${amazon[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

curl(){ printf '{"currentTerritory":"IR"}\n200\nhttps://www.primevideo.com/'; return 0; }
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

curl(){
  if [[ "$*" == *"--tls-max 1.3"* ]]; then printf 'Forbidden\n403'
  else printf '<div country="SG">ok</div>\n200'
  fi
}
MediaUnlockTest_Reddit 4
printf 'RD_403_RECOVER=%s|%s\n' "$(clean_ansi "${reddit[ustatus]}")" "$(clean_ansi "${reddit[uregion]}")"

dig(){ :; }
MediaUnlockTest_Reddit 6
printf 'RD_V6_NOAAAA=%s\n' "$(clean_ansi "${reddit[ustatus]}")"

# 20. MetaAI (upstream www.meta.ai + instagram.com): isAllowed true+IG JP, isAllowed false+HK, IG CN->China, KadabraRootContainer 200, tosRegion RO ignored, tosRegion US fallback, executeChallenge->CAPTCHA, rc=28->Failed
_has_ipv6_aaaa(){ return 0; }
curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"tosRegion":"RO"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"JP"}}'
  fi
}
MetaAITest 4
printf 'METAAI_JP=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"tosRegion":"RO"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"HK"}}'
  fi
}
MetaAITest 4
printf 'METAAI_HK_OPEN=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":false,"tosRegion":"RO","AbraGeoBlockedErrorRoot":1}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"HK"}}'
  fi
}
MetaAITest 4
printf 'METAAI_HK=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":false}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"CN"}}'
  fi
}
MetaAITest 4
printf 'METAAI_CN=%s|%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")" "$([[ "${metaai[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '<html>KadabraRootContainer \"isAllowed\":true,\"blockReason\":null,\"tosRegion\":\"US\"</html>\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf ''
  fi
}
MetaAITest 4
printf 'METAAI_TOS_US=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '<html>KadabraRootContainer \"isAllowed\":true,\"blockReason\":null,\"tosRegion\":\"RO\"</html>\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf ''
  fi
}
MetaAITest 4
printf 'METAAI_NO_RO=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '<script>executeChallenge()</script>\n403'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"US"}}'
  fi
}
MetaAITest 4
printf 'METAAI_CHAL=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){ printf '<html>ok</html>\n200'; return 28; }
MetaAITest 4
printf 'METAAI_RC28=%s\n' "$(clean_ansi "${metaai[ustatus]}")"

# 20b. MetaAI CN veto, Legal /cn/legal/ veto, parent IGAudio CN merge, no blank-region Yes, no bare-root Yes, LOGIN_REQUIRED->Limited (non-CN), non-200/503 rejected
curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"blockReason":null,"tosRegion":"US"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"CN"}}'
  fi
}
MetaAITest 4
printf 'METAAI_ALLOW_VS_IG_CN=%s|%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")" "$(clean_ansi "${metaai[utype]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"blockReason":null,"tosRegion":"ROW"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"CN"}}'
  fi
}
MetaAITest 4
printf 'METAAI_ALLOW_RO_VS_IG_CN=%s|%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")" "$(clean_ansi "${metaai[utype]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"blockReason":null,"tosRegion":"ROW"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"HK"}}'
  elif [[ "$*" == *"meta.com/legal"* ]]; then printf '302|https://www.meta.com/cn/legal/'
  fi
}
MetaAITest 4
printf 'METAAI_LEGAL_CN=%s|%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")" "$(clean_ansi "${metaai[utype]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"blockReason":null,"tosRegion":"ROW"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"HK"}}'
  elif [[ "$*" == *"meta.com/legal"* ]]; then printf '302|https://www.meta.com/zh-hk/legal/'
  fi
}
MetaAITest 4
printf 'METAAI_LEGAL_HK=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true,"blockReason":null,"tosRegion":"ROW"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"JP"}}'
  elif [[ "$*" == *"meta.com/legal"* ]]; then printf '200|'
  fi
}
MetaAITest 4
instagram_audio=([uregion]="  $Font_Red[CN]$Font_Green   ")
_meta_join_ig
printf 'METAAI_JOIN_IG_CN=%s|%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")" "$(clean_ansi "${metaai[utype]}")"
instagram_audio=()

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '<html>KadabraRootContainer</html>\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"JP"}}'
  fi
}
MetaAITest 4
printf 'METAAI_BARE_ROOT=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":false,"blockReason":"LOGIN_REQUIRED","tosRegion":"RO"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"US"}}'
  fi
}
MetaAITest 4
printf 'METAAI_LOGIN=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":false,"blockReason":"LOGIN_REQUIRED","tosRegion":"US"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"CN"}}'
  fi
}
MetaAITest 4
printf 'METAAI_LOGIN_VS_IG_CN=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true}\n403'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"US"}}'
  fi
}
MetaAITest 4
printf 'METAAI_403_STALE_ALLOW=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":true}\n503'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"CN"}}'
  fi
}
MetaAITest 4
printf 'METAAI_503_IG_CN=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

curl(){
  if [[ "$*" == *"www.meta.ai"* ]]; then printf '{"isAllowed":false,"blockReason":"GEO_RESTRICTED"}\n200'
  elif [[ "$*" == *"instagram.com"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"HK"}}'
  fi
}
MetaAITest 4
printf 'METAAI_GEOBLK_REASON=%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")"

# 21. IGAudio: CN + mute=false -> China|[CN]|RED (CN priority), login-page DE does not pollute 2nd valid post JP
curl(){ printf '{"PolarisSiteData",[],{"country_code":"CN"},"music_consumption_info":{"should_mute_audio":false}}\n200\nhttps://www.instagram.com/p/DgYNo9lBlfi/'; return 0; }
MediaUnlockTest_InstagramAudio 4
printf 'IG_CN_UNMUTED=%s|%s|%s\n' "$(clean_ansi "${instagram_audio[ustatus]}")" "$(clean_ansi "${instagram_audio[uregion]}")" "$([[ "${instagram_audio[uregion]}" == *"$Font_Red[CN]"* ]] && echo RED || echo NORED)"

curl(){
  if [[ "$*" == *"DgYNo9lBlfi"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"DE"}}\n200\nhttps://www.instagram.com/accounts/login/'
  elif [[ "$*" == *"DgdXP7MBPFz"* ]]; then printf '{"PolarisSiteData",[],{"country_code":"JP"},"music_consumption_info":{"should_mute_audio":false}}\n200\nhttps://www.instagram.com/p/DgdXP7MBPFz/'
  fi
}
MediaUnlockTest_InstagramAudio 4
printf 'IG_NOLOGIN_POLLUTE=%s|%s\n' "$(clean_ansi "${instagram_audio[ustatus]}")" "$(clean_ansi "${instagram_audio[uregion]}")"

# 22. SWIP org diff yellow highlight vs same-org green + Section 4 tied regions stay green
IP="69.5.52.255"; fullIP=0
maxmind=([org]="Atlas Networks Corporation")
prov=([prefix]="69.5.52.0/23" [rir]="ARIN" [org]="SolaDrive LLC" [reg_year]="2026" [lease]="")
swip_out=$(_show_provenance)
printf 'SWIP_YELLOW=%s\n' "$([[ "$swip_out" == *$'\033[33mSolaDrive LLC'* ]] && echo YES || echo NO)"

maxmind=([org]="AT&T Enterprises, LLC")
prov=([prefix]="68.76.0.0/15" [rir]="ARIN" [org]="AT&T Services, Inc." [reg_year]="2002" [lease]="")
att_out=$(_show_provenance)
printf 'ATT_GREEN=%s\n' "$([[ "$att_out" != *$'\033[33m'* && "$att_out" == *'AT&T Services'* ]] && echo YES || echo NO)"

mode_lite=0
tie_out=$(format_factor "US" "US" "DE" "DE" "" "" "")
printf 'FACTOR_TIE=%s\n' "$([[ "$tie_out" != *$'\033[33m'* ]] && echo ALLGREEN || echo DRIFT)"

# 23. Batch A regressions: IPv6 prefix/text masking & canonical IPv6 expansion
fullIP=0
printf 'MASK_V6_32=%s\n' "$(_mask_prefix '2606:4700::/32')"
printf 'MASK_V6_32Z=%s\n' "$(_mask_prefix '2001::/32')"
printf 'MASK_V6_48=%s\n' "$(_mask_prefix '2606:4700:abcd:1234::/48')"
printf 'EXP_V6_EQ=%s\n' "$([[ "$(_expand_ipv6 '2001:0db8::0001')" == "$(_expand_ipv6 '2001:db8::1')" ]] && echo YES || echo NO)"
printf 'MASK_ORG_IP=%s\n' "$(_mask_text_ip 'NET-185-233-10-0-1' '185.233.10.20')"
printf 'MAP_NORAD=%s\n' "$(generate_googlemap_url 22.2842 114.1759 '')"

# 25. Claude, Gemini, Grok, Wikipedia probes + partial-curl/bogus-200/last-cookie/ISO3 BEL regressions
curl(){
  if [[ "$*" == *"api.anthropic.com/v1/models"* ]]; then printf '{"type":"error"}\n401'
  elif [[ "$*" == *"claude.ai/cdn-cgi/trace"* ]]; then printf 'loc=JP\n'
  else printf 'https://claude.ai/'
  fi
}
ClaudeTest 4
printf 'CLAUDE_OK=%s|%s\n' "$(clean_ansi "${claude[ustatus]}")" "$(clean_ansi "${claude[uregion]}")"

curl(){
  if [[ "$*" == *"api.anthropic.com/v1/models"* ]]; then printf '{"type":"error"}\n401'
  elif [[ "$*" == *"claude.ai/cdn-cgi/trace"* ]]; then printf 'loc=HK\n'
  else printf 'https://claude.ai/app-unavailable-in-region'
  fi
}
ClaudeTest 4
printf 'CLAUDE_HK=%s|%s\n' "$(clean_ansi "${claude[ustatus]}")" "$(clean_ansi "${claude[uregion]}")"

curl(){ printf '{"type":"error"}\n200'; return 28; }
ClaudeTest 4
printf 'CLAUDE_RC28=%s\n' "$(clean_ansi "${claude[ustatus]}")"

curl(){
  if [[ "$*" == *"api.anthropic.com/v1/models"* ]]; then printf '<html>captive portal</html>\n200'
  elif [[ "$*" == *"claude.ai/cdn-cgi/trace"* ]]; then printf 'loc=US\n'
  else printf 'https://claude.ai/'
  fi
}
ClaudeTest 4
printf 'CLAUDE_BOGUS200=%s\n' "$(clean_ansi "${claude[ustatus]}")"

curl(){
  if [[ "$*" == *"K4WWud"* ]]; then printf ')]}'\''\n[["wrb.fr","K4WWud","[[\\"Tokyo, Japan\\",\\"SWML_DESCRIPTION\\"]]"]]\n'
  else printf '<html>,2,1,200,"JPN"</html>\n200\nhttps://gemini.google.com/app?hl=en'
  fi
}
GeminiTest 4
printf 'GEMINI_JP=%s|%s\n' "$(clean_ansi "${gemini[ustatus]}")" "$(clean_ansi "${gemini[uregion]}")"

curl(){
  if [[ "$*" == *"K4WWud"* ]]; then printf ')]}'\''\n[["wrb.fr","K4WWud","[[\\"Hong Kong\\",\\"SWML_DESCRIPTION\\"]]"]]\n'
  else printf '<html>,2,1,200,"HKG"</html>\n200\nhttps://gemini.google.com/app?hl=en'
  fi
}
GeminiTest 4
printf 'GEMINI_HK_OPEN=%s|%s\n' "$(clean_ansi "${gemini[ustatus]}")" "$(clean_ansi "${gemini[uregion]}")"

curl(){
  if [[ "$*" == *"K4WWud"* ]]; then printf ''
  elif [[ "$*" == *"www.google.com/?hl=en"* ]]; then printf '<span class="O3yKUb">Hong Kong</span>'
  else printf '<html>WIZ_global_data</html>\n200\nhttps://gemini.google.com/app?hl=en'
  fi
}
GeminiTest 4
printf 'GEMINI_SEARCH_FB=%s|%s\n' "$(clean_ansi "${gemini[ustatus]}")" "$(clean_ansi "${gemini[uregion]}")"

curl(){
  if [[ "$*" == *"K4WWud"* ]]; then printf ''
  else printf '<html>captive portal</html>\n200\nhttps://gemini.google.com/app?hl=en'
  fi
}
GeminiTest 4
printf 'GEMINI_BOGUS=%s\n' "$(clean_ansi "${gemini[ustatus]}")"

curl(){
  if [[ "$*" == *"K4WWud"* ]]; then printf ''
  else printf '<html>sorry</html>\n429\nhttps://www.google.com/sorry/index'
  fi
}
GeminiTest 4
printf 'GEMINI_CAP=%s\n' "$(clean_ansi "${gemini[ustatus]}")"

curl(){
  if [[ "$*" == *"api.x.ai/v1/models"* ]]; then printf '401'
  elif [[ "$*" == *"grok.com/cdn-cgi/trace"* ]]; then printf 'loc=JP\n'
  fi
}
GrokTest 4
printf 'GROK_JP=%s|%s\n' "$(clean_ansi "${grok[ustatus]}")" "$(clean_ansi "${grok[uregion]}")"

curl(){
  local df="" prev="" a
  for a in "$@"; do if [ "$prev" = "-D" ]; then df="$a"; break; fi; prev="$a"; done
  [ -n "$df" ] && printf 'HTTP/2 302\r\nset-cookie: GeoIP=US:CA::37.0:-122.0:v4\r\n\r\nHTTP/2 200\r\nset-cookie: GeoIP=JP:11::35.91:139.66:v4\r\n\r\n' >"$df"
  printf '{"batchcomplete":"","query":{"userinfo":{"id":0,"name":"1.2.3.4","anon":""}}}\n200'
}
WebTest_Wikipedia 4
printf 'WIKI_OK=%s|%s\n' "$(clean_ansi "${wikipedia[ustatus]}")" "$(clean_ansi "${wikipedia[uregion]}")"

curl(){
  local df="" prev="" a
  for a in "$@"; do if [ "$prev" = "-D" ]; then df="$a"; break; fi; prev="$a"; done
  [ -n "$df" ] && printf 'HTTP/2 200\r\nset-cookie: GeoIP=US:CA::37.0:-122.0:v4\r\n\r\n' >"$df"
  printf '{"batchcomplete":"","query":{"userinfo":{"id":0,"name":"1.2.3.4","anon":"","blockid":999,"blockedby":"Steward"}}}\n200'
}
WebTest_Wikipedia 4
printf 'WIKI_RO=%s|%s\n' "$(clean_ansi "${wikipedia[ustatus]}")" "$(clean_ansi "${wikipedia[uregion]}")"

curl(){
  local df="" prev="" a
  for a in "$@"; do if [ "$prev" = "-D" ]; then df="$a"; break; fi; prev="$a"; done
  if [[ "$*" == *"api.php"* ]]; then
    [ -n "$df" ] && printf 'HTTP/2 403\r\nset-cookie: GeoIP=SG:01::1.2:103.8:v4\r\n\r\n' >"$df"
    printf 'Forbidden\n403'
  else
    printf '200'
  fi
}
WebTest_Wikipedia 4
printf 'WIKI_403_RO=%s|%s\n' "$(clean_ansi "${wikipedia[ustatus]}")" "$(clean_ansi "${wikipedia[uregion]}")"

curl(){
  local df="" prev="" a
  for a in "$@"; do if [ "$prev" = "-D" ]; then df="$a"; break; fi; prev="$a"; done
  if [[ "$*" == *"api.php"* ]]; then
    [ -n "$df" ] && printf 'HTTP/2 403\r\nset-cookie: GeoIP=CN:11::39.9:116.4:v4\r\n\r\n' >"$df"
    printf 'Forbidden\n403'
  else
    printf '403'
  fi
}
WebTest_Wikipedia 4
printf 'WIKI_403_BLK=%s|%s\n' "$(clean_ansi "${wikipedia[ustatus]}")" "$(clean_ansi "${wikipedia[uregion]}")"
printf 'ISO3_BEL=%s\n' "$(_iso2_from_code3 BEL)"

# 26. Batch A regressions: ChatGPT favicon 000 stays Block & empty trace doesn't emit [], AmazonPV isServiceRestricted, YouTube GL + sorry, Reddit 451/429
curl(){
  if [[ "$*" == *"cookie_requirements"* ]]; then printf '{"error":{"code":"unsupported_country"}}'
  elif [[ "$*" == *"ios.chat.openai.com"* ]]; then printf 'ok'
  elif [[ "$*" == *"favicon.ico"* ]]; then printf '000'
  elif [[ "$*" == *"cdn-cgi/trace"* ]]; then printf ''
  fi
}
OpenAITest 4
printf 'GPT_FAV000=%s|%s\n' "$(clean_ansi "${chatgpt[ustatus]}")" "$(clean_ansi "${chatgpt[uregion]}")"

curl(){ printf '{"currentTerritory":"RU","isServiceRestricted":true}\n200\nhttps://www.primevideo.com/'; return 0; }
MediaUnlockTest_PrimeVideo_Region 4
printf 'AMZ_RESTRICT=%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")"

curl(){ printf '{"INNERTUBE_CONTEXT_GL":"TW"} ad-free'; return 0; }
MediaUnlockTest_YouTube_Premium 4
printf 'YT_GL=%s|%s\n' "$(clean_ansi "${youtube[ustatus]}")" "$(clean_ansi "${youtube[uregion]}")"

curl(){ printf 'https://www.google.com/sorry/index'; return 0; }
MediaUnlockTest_YouTube_Premium 4
printf 'YT_SORRY=%s\n' "$(clean_ansi "${youtube[ustatus]}")"

curl(){ printf 'Unavailable For Legal Reasons\n451'; return 0; }
MediaUnlockTest_Reddit 4
printf 'RD_451=%s\n' "$(clean_ansi "${reddit[ustatus]}")"

curl(){ printf 'Too Many Requests\n429'; return 0; }
MediaUnlockTest_Reddit 4
printf 'RD_429=%s\n' "$(clean_ansi "${reddit[ustatus]}")"

# 27. Batch A regressions: Check_DNS_IP 198.18/15 + proxy skip + Check_DNS_2/3 public cross-check + dual-stack _emit_json_outputs
printf 'DNS_FAKEIP=%s\n' "$(Check_DNS_IP 198.18.0.1 8.8.8.8)"
usePROXY=" -x socks5://127.0.0.1:1080"
printf 'DNS_PROXY=%s%s%s\n' "$(Check_DNS_1 example.com)" "$(Check_DNS_2 example.com)" "$(Check_DNS_3 example.com)"
usePROXY=""
JSON_RESULTS=('{"v":4}' '{"v":6}')
mode_json=1
mode_output=0
printf 'JSON_ARR=%s\n' "$(_emit_json_outputs | tr -d '\n ')"

# 28. Batch B regressions: ESMTP 3-state (+/!/-), HTTP proxy skip, SOCKS5h norm, DNSBL fail-closed & Spamhaus direct NS, _save_assoc hostile payload
xproxy=""; usePROXY=""; useNIC=""; mode_skip_mail=0
OPTIND=1; get_opts -S -x SOCKS5://127.0.0.1:1080 -4
printf 'OPT_S_SOCKS=%s|%s|%s\n' "$mode_skip_mail" "$xproxy" "$IPV6check"
xproxy=""; usePROXY=""; CurlARG=""; mode_skip_mail=0; IPV4check=1; IPV6check=1

# 28b. ESMTP 3-state parallel check_mail + 72-col show_mail wrap
dig(){
  if [[ "$*" == *"MX "* ]]; then printf '10 mx.%s.\n' "${!#}"; fi
}
curl(){
  if [[ "$*" == *"-V"* ]]; then printf 'Protocols: dict file ftp http https smtp smtps\n'; return 0; fi
  if [[ "$*" == *"mx.gmail.com"* ]]; then printf '< 220 mx.google.com ESMTP\n< 250-OK\n< 250 OK\n'
  elif [[ "$*" == *"mx.gmx.com"* ]]; then printf '< 554-Bad DNS PTR resource record\n'
  else return 28
  fi
}
check_mail 4
printf 'MAIL_3ST=%s|%s|%s|%s|%s\n' "${smail[local]}" "${smail[remote]}" "${smaildetail[Gmail]}" "${smaildetail[GMX]}" "${smaildetail[Apple]}"
printf 'MAIL_PILL_OK=%s\n' "$([[ "${smail[Gmail]}" == "${Font_Black}+${Font_Suffix}${Back_Green}${Font_White}${Font_B}Gmail${Font_Suffix}" && "${smail[GMX]}" == "${Font_Black}!${Font_Suffix}${Back_Yellow}${Font_White}${Font_B}GMX${Font_Suffix}" && "${smail[Apple]}" == "${Font_Black}-${Font_Suffix}${Back_Red}${Font_White}${Font_B}Apple${Font_Suffix}" ]] && echo YES || echo NO)"

xproxy="http://127.0.0.1:8080"
check_mail 4
printf 'MAIL_HTTP_SKIP=%s|%s\n' "${smail[proxy_skip]}" "${smaildetail[Gmail]}"
xproxy=""

# 28c. DNSBL fail-closed classifier + Spamhaus direct-NS-first & 40-zone parallel aggregation
printf 'DBL_NX=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 1\n' 0 'bl.spamcop.net' 0)"
printf 'DBL_NODATA=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 1\n' 0 'bl.spamcop.net' 0)"
printf 'DBL_SF=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- opcode: QUERY, status: SERVFAIL, id: 1\n' 0 'bl.spamcop.net' 0)"
printf 'DBL_RF=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- opcode: QUERY, status: REFUSED, id: 1\n' 0 'bl.spamcop.net' 0)"
printf 'DBL_255=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.2\nx. 60 IN A 127.255.255.254\n' 0 'bl.spamcop.net' 0)"
printf 'DBL_PARK=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 65.21.178.24\n' 0 'rbl.megarbl.net' 0)"
printf 'DBL_WL1=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.1\n' 0 'bl.example' 0)"
printf 'DBL_0SPAM1=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.1\n' 0 'bl.0spam.org' 0)"
printf 'DBL_0SPAMC=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.2.0\n' 0 'bl.0spam.org' 0)"
printf 'DBL_SPF2=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.2\n' 0 'dnsbl.spfbl.net' 0)"
printf 'DBL_SPF4=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.4\n' 0 'dnsbl.spfbl.net' 0)"
printf 'DBL_SUOMI2=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.2\n' 0 'bl.suomispam.net' 0)"
printf 'DBL_SUOMI3=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.3\n' 0 'bl.suomispam.net' 0)"
printf 'DBL_BL2=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.2\n' 0 'bl.spamcop.net' 0)"
printf 'DBL_BL43=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.43\n' 0 'auth.spamrats.com' 0)"
printf 'DBL_MK10=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.10\n' 0 'rbl.blockedservers.com' 0)"
printf 'DBL_SH_DROP=%s\n' "$(_dnsbl_classify $';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.9\n' 0 'zen.spamhaus.org' 1)"

dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"-4"*"@a.gns.spamhaus.org"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\n1.2.3.4.zen.spamhaus.org. 60 IN A 127.0.0.11\n'
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
printf 'DBL_SH_PBL=%s\n' "$(_dnsbl_check_spamhaus '1.2.3.4')"

dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"-4"*"@a.gns.spamhaus.org"* ]]; then return 9
  elif [[ "$*" == *"@a.gns.spamhaus.org"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\n1.2.3.4.zen.spamhaus.org. 60 IN A 127.0.0.2\n1.2.3.4.zen.spamhaus.org. 60 IN A 127.0.0.4\n'
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
printf 'DBL_SH_SBL=%s\n' "$(_dnsbl_check_spamhaus '1.2.3.4')"

dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"@a.gns.spamhaus.org"* ]]; then printf ';; ->>HEADER<<- status: REFUSED\n'
  elif [[ "$*" == *"2.0.0.127.zen.spamhaus.org"* ]]; then printf ''
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
printf 'DBL_SH_FAIL=%s\n' "$(_dnsbl_check_spamhaus '1.2.3.4')"

dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"@a.gns.spamhaus.org"* ]]; then printf ';; ->>HEADER<<- status: REFUSED\n'
  elif [[ "$*" == *"2.0.0.127.zen.spamhaus.org"* ]]; then printf '127.0.0.2\n'
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
printf 'DBL_SH_FBOK=%s\n' "$(_dnsbl_check_spamhaus '1.2.3.4')"

dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"zen.spamhaus.org"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.9\n'
  elif [[ "$*" == *"bl.0spam.org"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.1\n'
  elif [[ "$*" == *"dyna.spamrats.com"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.36\n'
  elif [[ "$*" == *"b.barracudacentral.org"* ]]; then printf ';; ->>HEADER<<- status: SERVFAIL\n'
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
check_dnsbl_parallel "1.2.3.4"
printf 'DBL_AGG=%s|%s|%s|%s|%s|%s\n' "${smail[t]}" "${smail[c]}" "${smail[m]}" "${smail[b]}" "${smail[bl_hits]}" "${smail[mk_hits]}"

printf 'REV_V6=%s\n' "$(_rev_ipv6 '2001:8b0:fc63::1')"
printf 'REV_V6_TEST=%s\n' "$(_rev_ipv6 '::ffff:7f00:2')"
printf 'REV_V6_MAPPED=%s\n' "$(_rev_ipv6 '::ffff:127.0.0.2')"
printf 'REV_V6_BAD=%s\n' "$(_rev_ipv6 '2001:db8::12345' || echo INVALID)"
dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"@a.gns.spamhaus.org"* ]]; then return 9
  elif [[ "$*" == *"2.0.0.0.0.0.f.7.f.f.f.f.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.zen.spamhaus.org"* ]]; then printf '127.0.0.2\n127.0.0.4\n'
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
printf 'DBL_SH_V6_FBOK=%s\n' "$(_dnsbl_check_spamhaus "$(_rev_ipv6 '2001:8b0:fc63::1')" 6)"
dig(){
  if [[ "$*" == *"NS zen.spamhaus.org"* ]]; then printf 'a.gns.spamhaus.org.\n'
  elif [[ "$*" == *"-6"*"zen.spamhaus.org"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.2\n'
  elif [[ "$*" == *"torexit.dan.me.uk"* ]]; then printf ';; ->>HEADER<<- status: NOERROR\nx. 60 IN A 127.0.0.100\n'
  elif [[ "$*" == *"all.s5h.net"* ]]; then printf ';; ->>HEADER<<- status: SERVFAIL\n'
  else printf ';; ->>HEADER<<- status: NXDOMAIN\n'
  fi
}
check_dnsbl_parallel "2001:8b0:fc63::1"
printf 'DBL_AGG_V6=%s|%s|%s|%s|%s|%s\n' "${smail[t]}" "${smail[c]}" "${smail[m]}" "${smail[b]}" "${smail[bl_hits]}" "${smail[mk_hits]}"

# 28d. _save_assoc / _load_assoc hostile injection safety
_init_work_root
_sf=$(mktemp "${_WORK_ROOT}/XXXXXX")
declare -A prov=([org]='LLC "Selectel" $(echo PWNED) `id` $HOME' [rir]='RIPE')
_save_assoc "$_sf" prov
prov=()
_load_assoc "$_sf" prov
rm -f "$_sf"
printf 'ASSOC_SAFE=%s\n' "$([[ "${prov[org]}" == 'LLC "Selectel" $(echo PWNED) `id` $HOME' && "${prov[rir]}" == "RIPE" ]] && echo OK || echo FAIL)"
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
        "AMZ_503_EMPTY": "Failed|",
        "AMZ_503_TERR": "Failed|",
        "AMZ_DV_RESTRICT": "Block|[US]",
        "AMZ_URL_RESTRICT": "Block|[DE]",
        "AMZ_CAPTCHA": "CAPTCHA",
        "AMZ_WAF_HDR": "CAPTCHA",
        "AMZ_429": "Limited",
        "AMZ_200_UNKNOWN": "Failed",
        "AMZ_200_MAINT": "Failed|",
        "AMZ_OFFSITE": "Failed",
        "AMZ_SPOOF_HOST": "Failed",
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
        "RD_403_RECOVER": "Yes|[SG]",
        "RD_V6_NOAAAA": "v4Only",
        "METAAI_JP": "Yes|[JP]",
        "METAAI_HK_OPEN": "Yes|[HK]",
        "METAAI_HK": "Block|[HK]",
        "METAAI_CN": "China|[CN]|RED",
        "METAAI_TOS_US": "Yes|[US]",
        "METAAI_NO_RO": "Failed|",
        "METAAI_CHAL": "CAPTCHA|[US]",
        "METAAI_RC28": "Failed",
        "METAAI_ALLOW_VS_IG_CN": "China|[CN]|",
        "METAAI_ALLOW_RO_VS_IG_CN": "China|[CN]|",
        "METAAI_LEGAL_CN": "China|[CN]|",
        "METAAI_LEGAL_HK": "Yes|[HK]",
        "METAAI_JOIN_IG_CN": "China|[CN]|",
        "METAAI_BARE_ROOT": "Failed|[JP]",
        "METAAI_LOGIN": "Limited|[US]",
        "METAAI_LOGIN_VS_IG_CN": "China|[CN]",
        "METAAI_403_STALE_ALLOW": "Block|[US]",
        "METAAI_503_IG_CN": "Failed|",
        "METAAI_GEOBLK_REASON": "Block|[HK]",
        "IG_CN_UNMUTED": "China|[CN]|RED",
        "IG_NOLOGIN_POLLUTE": "Yes|[JP]",
        "SWIP_YELLOW": "YES",
        "ATT_GREEN": "YES",
        "FACTOR_TIE": "ALLGREEN",
        "MASK_V6_32": "2606:4700::/32",
        "MASK_V6_32Z": "2001::/32",
        "MASK_V6_48": "2606:4700:*::/48",
        "EXP_V6_EQ": "YES",
        "MASK_ORG_IP": "NET-185-233-*-*-1",
        "MAP_NORAD": "https://maps.google.com/?q=22.2842,114.1759",
        "CLAUDE_OK": "Yes|[JP]",
        "CLAUDE_HK": "Block|[HK]",
        "CLAUDE_RC28": "Failed",
        "CLAUDE_BOGUS200": "Failed",
        "GEMINI_JP": "Yes|[JP]",
        "GEMINI_HK_OPEN": "Yes|[HK]",
        "GEMINI_SEARCH_FB": "Yes|[HK]",
        "GEMINI_BOGUS": "Failed",
        "GEMINI_CAP": "CAPTCHA",
        "GROK_JP": "Yes|[JP]",
        "WIKI_OK": "Yes|[JP]",
        "WIKI_RO": "RdOnly|[US]",
        "WIKI_403_RO": "RdOnly|[SG]",
        "WIKI_403_BLK": "Block|[CN]",
        "ISO3_BEL": "BE",
        "GPT_FAV000": "Block|",
        "AMZ_RESTRICT": "Block|[RU]",
        "YT_GL": "Yes|[TW]",
        "YT_SORRY": "Limited",
        "RD_451": "Block",
        "RD_429": "Limited",
        "DNS_FAKEIP": "0",
        "DNS_PROXY": "111",
        "JSON_ARR": '[{"v":4},{"v":6}]',
        "OPT_S_SOCKS": "1|socks5h://127.0.0.1:1080|0",
        "MAIL_3ST": "1|1|ok|rejected|unreachable",
        "MAIL_PILL_OK": "YES",
        "MAIL_HTTP_SKIP": "1|skipped",
        "DBL_NX": "Clean|bl.spamcop.net",
        "DBL_NODATA": "Skip|bl.spamcop.net",
        "DBL_SF": "Skip|bl.spamcop.net",
        "DBL_RF": "Skip|bl.spamcop.net",
        "DBL_255": "Skip|bl.spamcop.net",
        "DBL_PARK": "Skip|rbl.megarbl.net",
        "DBL_WL1": "Skip|bl.example",
        "DBL_0SPAM1": "Blacklisted|bl.0spam.org",
        "DBL_0SPAMC": "Marked|bl.0spam.org",
        "DBL_SPF2": "Blacklisted|dnsbl.spfbl.net",
        "DBL_SPF4": "Marked|dnsbl.spfbl.net",
        "DBL_SUOMI2": "Blacklisted|bl.suomispam.net",
        "DBL_SUOMI3": "Marked|bl.suomispam.net",
        "DBL_BL2": "Blacklisted|bl.spamcop.net",
        "DBL_BL43": "Blacklisted|auth.spamrats.com",
        "DBL_MK10": "Marked|rbl.blockedservers.com",
        "DBL_SH_DROP": "Blacklisted|zen.spamhaus.org(DROP)",
        "DBL_SH_PBL": "Marked|zen.spamhaus.org(PBL)",
        "DBL_SH_SBL": "Blacklisted|zen.spamhaus.org(SBL/XBL)",
        "DBL_SH_FAIL": "Skip|zen.spamhaus.org",
        "DBL_SH_FBOK": "Clean|zen.spamhaus.org",
        "DBL_AGG": "50|47|1|2|zen.spamhaus.org(DROP),bl.0spam.org|dyna.spamrats.com",
        "REV_V6": "1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.3.6.c.f.0.b.8.0.1.0.0.2",
        "REV_V6_TEST": "2.0.0.0.0.0.f.7.f.f.f.f.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0",
        "REV_V6_MAPPED": "2.0.0.0.0.0.f.7.f.f.f.f.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0",
        "REV_V6_BAD": "INVALID",
        "DBL_SH_V6_FBOK": "Clean|zen.spamhaus.org",
        "DBL_AGG_V6": "6|4|1|1|zen.spamhaus.org(SBL)|torexit.dan.me.uk",
        "ASSOC_SAFE": "OK",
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
MediaUnlockTest_PrimeVideo_Region 4
MediaUnlockTest_Reddit 4
MediaUnlockTest_InstagramAudio 4
MetaAITest 4
_meta_join_ig
MediaUnlockTest_Spotify 4
ClaudeTest 4
GeminiTest 4
GrokTest 4
WebTest_Wikipedia 4
get_ipv4
IP="$IPV4"
db_maxmind 4
db_scamalytics 4
db_ip2location 4
printf 'TIKTOK=%s|%s|%s\n' "$(clean_ansi "${tiktok[ustatus]}")" "$(clean_ansi "${tiktok[uregion]}")" "$(clean_ansi "${tiktok[utype]}")"
printf 'YOUTUBE=%s|%s|%s\n' "$(clean_ansi "${youtube[ustatus]}")" "$(clean_ansi "${youtube[uregion]}")" "$(clean_ansi "${youtube[utype]}")"
printf 'AMAZONPV=%s|%s|%s\n' "$(clean_ansi "${amazon[ustatus]}")" "$(clean_ansi "${amazon[uregion]}")" "$(clean_ansi "${amazon[utype]}")"
printf 'REDDIT=%s|%s|%s\n' "$(clean_ansi "${reddit[ustatus]}")" "$(clean_ansi "${reddit[uregion]}")" "$(clean_ansi "${reddit[utype]}")"
printf 'IGAUDIO=%s|%s|%s\n' "$(clean_ansi "${instagram_audio[ustatus]}")" "$(clean_ansi "${instagram_audio[uregion]}")" "$(clean_ansi "${instagram_audio[utype]}")"
printf 'METAAI=%s|%s|%s\n' "$(clean_ansi "${metaai[ustatus]}")" "$(clean_ansi "${metaai[uregion]}")" "$(clean_ansi "${metaai[utype]}")"
printf 'SPOTIFY=%s|%s|%s\n' "$(clean_ansi "${spotify[ustatus]}")" "$(clean_ansi "${spotify[uregion]}")" "$(clean_ansi "${spotify[utype]}")"
printf 'CLAUDE=%s|%s|%s\n' "$(clean_ansi "${claude[ustatus]}")" "$(clean_ansi "${claude[uregion]}")" "$(clean_ansi "${claude[utype]}")"
printf 'GEMINI=%s|%s|%s\n' "$(clean_ansi "${gemini[ustatus]}")" "$(clean_ansi "${gemini[uregion]}")" "$(clean_ansi "${gemini[utype]}")"
printf 'GROK=%s|%s|%s\n' "$(clean_ansi "${grok[ustatus]}")" "$(clean_ansi "${grok[uregion]}")" "$(clean_ansi "${grok[utype]}")"
printf 'WIKI=%s|%s|%s\n' "$(clean_ansi "${wikipedia[ustatus]}")" "$(clean_ansi "${wikipedia[uregion]}")" "$(clean_ansi "${wikipedia[utype]}")"
printf 'DB_PROXY=%s|%s|%s|%s\n' "${mode_lite}" "${maxmind[countrycode]}" "${ip2location[score]:-NA}" "${scamalytics[score]:-NA}"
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
    if not yt_r or yt_r[0] not in ("Yes", "NoPrem.", "China", "Limited"):
        raise AssertionError(f"Live YouTube check unexpected result: {yt_r}")
    if yt_r[0] == "Yes" and not re.match(r"^\[[A-Z]{2}\]$", yt_r[1]):
        raise AssertionError(f"Live YouTube check missing 2-letter region: {yt_r}")

    amz_r = results.get("AMAZONPV", [])
    if not amz_r or amz_r[0] not in ("Yes", "Block", "China", "CAPTCHA", "Limited", "Failed"):
        raise AssertionError(f"Live AmazonPV check unexpected result: {amz_r}")
    if amz_r[0] == "Yes" and not re.match(r"^\[[A-Z]{2}\]$", amz_r[1]):
        raise AssertionError(f"Live AmazonPV check missing 2-letter region: {amz_r}")

    meta_r = results.get("METAAI", [])
    if not meta_r or meta_r[0] not in ("Yes", "China", "Block", "CAPTCHA", "Limited", "Failed"):
        raise AssertionError(f"Live MetaAI check unexpected result: {meta_r}")
    if meta_r[0] == "Yes" and (not re.match(r"^\[[A-Z]{2}\]$", meta_r[1]) or meta_r[1] == "[CN]"):
        raise AssertionError(f"Live MetaAI check missing/invalid non-CN 2-letter region: {meta_r}")
    ig_r_check = results.get("IGAUDIO", [])
    if len(ig_r_check) >= 2 and ig_r_check[1] == "[CN]" and meta_r[0] == "Yes":
        raise AssertionError(f"Live MetaAI contradicts IGAudio CN: {meta_r} vs {ig_r_check}")

    reddit_r = results.get("REDDIT", [])
    if not reddit_r or reddit_r[0] not in ("Yes", "Block", "Limited"):
        raise AssertionError(f"Live Reddit check unexpected result: {reddit_r}")

    ig_r = results.get("IGAUDIO", [])
    if not ig_r or ig_r[0] not in ("Yes", "Block", "China", "Failed"):
        raise AssertionError(f"Live InstagramAudio check unexpected result: {ig_r}")

    sp_r = results.get("SPOTIFY", [])
    if not sp_r or sp_r[0] not in ("Yes", "Block", "China"):
        raise AssertionError(f"Live Spotify check unexpected result: {sp_r}")
    if sp_r[0] == "Yes" and not re.match(r"^\[[A-Z]{2}\]$", sp_r[1]):
        raise AssertionError(f"Live Spotify check missing 2-letter region: {sp_r}")

    cl_r = results.get("CLAUDE", [])
    if not cl_r or cl_r[0] not in ("Yes", "Block", "China", "CAPTCHA", "Limited", "Failed"):
        raise AssertionError(f"Live Claude check unexpected result: {cl_r}")

    gm_r = results.get("GEMINI", [])
    if not gm_r or gm_r[0] not in ("Yes", "Block", "China", "CAPTCHA", "Limited", "Failed"):
        raise AssertionError(f"Live Gemini check unexpected result: {gm_r}")

    gk_r = results.get("GROK", [])
    if not gk_r or gk_r[0] not in ("Yes", "Block", "China", "CAPTCHA", "Limited", "Failed"):
        raise AssertionError(f"Live Grok check unexpected result: {gk_r}")

    wk_r = results.get("WIKI", [])
    if not wk_r or wk_r[0] not in ("Yes", "RdOnly", "Block", "Limited", "Failed"):
        raise AssertionError(f"Live Wikipedia check unexpected result: {wk_r}")

    db_r = results.get("DB_PROXY", [])
    if not db_r or db_r[0] != "0" or not re.match(r"^[A-Z]{2}$", db_r[1]):
        raise AssertionError(f"Live upstream proxy DB check failed (expected mode_lite=0 & valid 2-letter CC): {db_r}")

    print("[PASS] Live function probe checks completed")


def verify_counter(text: str, bash_bin: str) -> None:
    prefix = build_sourceable_prefix(text)
    stub = r"""
exec 3>&2
mode_lite=1
get_ipv4(){ IPV4=192.0.2.1; }
get_ipv6(){ IPV6=2001:db8::1; }
save_json(){ ipjson="{\"v\":$ver}"; }
curl(){
  [[ "$*" == *"-X POST"* && "$*" == *"X-IPQuality: 1"* && "$*" == *"https://hits.aa.jp.eu.org/hit"* ]] || { echo unexpected >&3; return 7; }
  echo hit >&3
  echo noise >&2
  printf '%s' "$reply"
  return "$rc"
}
"""
    names = re.findall(
        r"^(?:function )?((?:db_|MediaUnlockTest_|WebTest_|show_)\w+|\w+Test|_load_iso3166|_meta_join_ig)\(\)",
        text,
        re.M,
    )
    stub += "".join(f"{n}(){{ :; }}\n" for n in names if n != "show_tail")

    good = "[12,345]:200"
    cases = [
        ([], good, 0, 1),
        (["-E"], good, 0, 1),
        (["-p"], good, 0, 0),
        (["-j"], good, 0, 0),
        (["-p", "-j"], good, 0, 0),
        ([], good, 28, 1),
        ([], "", 6, 1),
        ([], "html:200", 0, 1),
        ([], "[null,345]:200", 0, 1),
        ([], "[12,345]:302", 0, 1),
        ([], "[12,345]:429", 0, 1),
        ([], "[345,12]:200", 0, 1),
    ]
    for serial in (False, True):
        setup = "mktemp(){ return 1; }\n" if serial else ""
        for flags, reply, rc, hits in cases:
            opts = f"reply='{reply}'; rc={rc}\n"
            driver = prefix + stub + setup + opts + text[len(prefix):]
            result = run_bash(bash_bin, ["-s", "--", "-n", "-S", *flags], stdin_data=driver.encode("utf-8"))
            if result.returncode != 0:
                raise AssertionError(f"Counter test failed (serial={serial}, flags={flags}, reply={reply}): rc={result.returncode}\n{result.stderr.decode('utf-8','replace')}")
            if result.stderr != b"hit\n" * hits:
                raise AssertionError(f"Counter hit count mismatch (serial={serial}, flags={flags}, reply={reply}): expected {hits} hits, got {result.stderr!r}")
            if "-j" in flags:
                parsed = json.loads(result.stdout.decode("utf-8"))
                if parsed != [{"v": 4}, {"v": 6}]:
                    raise AssertionError(f"Counter -j JSON mismatch: {parsed}")
                continue
            tail = "=" * 72
            if hits and not rc and reply == good:
                tail += "\n" + ("IP Checks Today: 12; Total: 345. Thanks for using IPQuality!" if "-E" in flags else "今日IP检测量：12；总检测量：345。感谢使用IPQuality！")
            out = ANSI_RE.sub("", result.stdout.decode("utf-8")).replace("\r", "").strip()
            if out != tail + "\n\n" + tail:
                raise AssertionError(f"Counter footer mismatch (serial={serial}, flags={flags}, reply={reply}):\nexpected:\n{tail + chr(10) + chr(10) + tail}\ngot:\n{out}")
            for line in out.splitlines():
                if display_width(line) > 72:
                    raise AssertionError(f"Counter footer exceeds 72 cols ({display_width(line)}): {line!r}")

    # Verify -o .json / -p -o .json / -o .txt / IPv6-only / neither-stack behavior
    with tempfile.TemporaryDirectory() as td:
        td_posix = Path(td).as_posix()
        for name, extra_flags, override_ips, exp_hits, check_file in [
            ("o_json", ["-o", f"{td_posix}/out.json"], "", 1, f"{td_posix}/out.json"),
            ("p_o_json", ["-p", "-o", f"{td_posix}/out_p.json"], "", 0, f"{td_posix}/out_p.json"),
            ("o_txt", ["-o", f"{td_posix}/out.txt"], "", 1, f"{td_posix}/out.txt"),
            ("v6_only", [], "get_ipv4(){ IPV4=''; IPV4work=0; }\n", 1, None),
            ("no_stack", [], "get_ipv4(){ IPV4=''; IPV4work=0; }\nget_ipv6(){ IPV6=''; IPV6work=0; }\n", 0, None),
        ]:
            driver = prefix + stub + override_ips + f"reply='{good}'; rc=0\n" + text[len(prefix):]
            result = run_bash(bash_bin, ["-s", "--", "-n", "-S", *extra_flags], stdin_data=driver.encode("utf-8"))
            if result.returncode != 0:
                raise AssertionError(f"Counter extra case {name} failed: rc={result.returncode}\n{result.stderr.decode('utf-8','replace')}")
            if result.stderr != b"hit\n" * exp_hits:
                raise AssertionError(f"Counter extra case {name} expected {exp_hits} hits, got {result.stderr!r}")
            if check_file:
                f_data = Path(check_file).read_text(encoding="utf-8")
                if check_file.endswith(".json"):
                    if json.loads(f_data) != [{"v": 4}, {"v": 6}]:
                        raise AssertionError(f"Counter extra case {name} invalid JSON file: {f_data!r}")
                else:
                    if "\x1b[" in f_data or "今日IP检测量：12；总检测量：345。感谢使用IPQuality！" not in f_data:
                        raise AssertionError(f"Counter extra case {name} unexpected txt output: {f_data!r}")

    print("[PASS] Counter privacy (-p/-j), dual-stack single-hit, file export & fallback tests")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify patched ip.sh.")
    parser.add_argument("script", type=Path, default=Path("ip.sh"), nargs="?")
    parser.add_argument("--live", action="store_true", help="Run live network checks for Reddit, IGAudio, Meta, Spotify")
    parser.add_argument("--require-jq", action="store_true", help="Fail instead of skipping jq-dependent JSON/provenance tests")
    args = parser.parse_args()

    bash_bin = find_bash()
    text = verify_static(args.script, bash_bin)
    verify_layout_and_json(text, bash_bin, require_jq=args.require_jq)
    verify_mock_status_rules(text, bash_bin)
    verify_counter(text, bash_bin)
    if args.live:
        verify_live_functions(text, bash_bin)
    print("All IPQuality verifications passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
