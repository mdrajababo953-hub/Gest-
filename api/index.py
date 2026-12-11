# -*- coding: utf-8 -*-
import base64
import hashlib
import hmac
import json
import os
import random
import re
import string
import time
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ═══════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════
FALLBACK_APP_VERSION = "1.132.21"
FALLBACK_RELEASE_VERSION = "OB55"
FALLBACK_API_BASE = "https://100067.connect.garena.com"
FALLBACK_MAJOR_BASE = "https://loginbp.ppmainecoonghj.com"
API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

NAME_PREFIX = "Aʀɪʏᴀɴ"
SUPERSCRIPTS = "¹²³⁴⁵⁶⁷⁸⁹⁰"

AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

# Vercel Environment Variable থেকে ডিফল্ট প্রক্সি নেবে
DEFAULT_PROXY = os.environ.get("PROXY_URL", "").strip()

_XOR_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f4"
    "6c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e"
    "1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517"
    "ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918"
    "df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821"
    "be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd862"
    "49eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662"
    "ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce"
    "80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d"
    "4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a"
    "9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156"
    "555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c143965"
    "44a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec"
    "5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d5"
    "0e43"
)

COOKIE = (
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7Jix"
    "Xpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv"
)

_NEW_DEVICE_NAMES = [
    "samsung SM-S918B",
    "samsung SM-S908B",
    "OnePlus CPH2449",
    "Xiaomi 2210132G",
    "Google Pixel 7 Pro",
    "Nothing A065",
]

_NEW_ANDROID_OS = [
    "Android OS 11 / API-30 (RP1A.200720.012)",
    "Android OS 12 / API-31 (SP1A.210812.016)",
    "Android OS 13 / API-33 (TP1A.220624.014)",
    "Android OS 14 / API-34 (UP1A.231005.007)",
    "Android OS 15 / API-35 (AP3A.240905.015.A2)",
]

# Warm instance-এ ভার্সন ক্যাশ (সময় বাঁচানোর জন্য)
_VC_CACHE = None
_VC_CACHE_TS = 0.0


def _build_proxies(proxy_str):
    p = (proxy_str or "").strip()
    if not p:
        return None
    if "://" not in p:
        p = "http://" + p
    return {"http": p, "https": p}


def _make_name():
    need = max(1, 12 - len(NAME_PREFIX))
    return NAME_PREFIX + "".join(random.choice(SUPERSCRIPTS) for _ in range(need))


def _make_password():
    return "".join(random.choice(string.ascii_letters + string.digits) for _ in range(14))


def _gen_signature(payload):
    return hmac.new(API_HEX_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def _encrypt_bytes(raw_bytes):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw_bytes, AES.block_size))


def _encode_varint(n):
    if n < 0:
        return b""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _create_field(fn, v):
    fn = int(fn)
    if isinstance(v, bool):
        return _encode_varint((fn << 3) | 0) + _encode_varint(1 if v else 0)
    if isinstance(v, int):
        return _encode_varint((fn << 3) | 0) + _encode_varint(v)
    if isinstance(v, (str, bytes, bytearray)):
        ev = v.encode() if isinstance(v, str) else bytes(v)
        return _encode_varint((fn << 3) | 2) + _encode_varint(len(ev)) + ev
    if isinstance(v, dict):
        nested = _build_proto(v)
        return _encode_varint((fn << 3) | 2) + _encode_varint(len(nested)) + nested
    return b""


def _build_proto(d):
    return b"".join(_create_field(k, v) for k, v in d.items())


def _dec_varint(data, off):
    r, s = 0, 0
    while off < len(data):
        b = data[off]
        r |= (b & 0x7F) << s
        off += 1
        if not (b & 0x80):
            return r, off
        s += 7
    return None, off


def _extract_raw_fields(data):
    r, off, n = {}, 0, len(data)
    while off < n:
        h, off = _dec_varint(data, off)
        if h is None:
            break
        fn, wt = h >> 3, h & 7
        if wt == 0:
            v, off = _dec_varint(data, off)
            if v is not None:
                r[fn] = v
        elif wt == 2:
            ln, off = _dec_varint(data, off)
            if ln is None or off + ln > n:
                break
            r[fn] = bytes(data[off:off + ln])
            off += ln
        elif wt == 1:
            off += 8
        elif wt == 5:
            off += 4
        else:
            break
    return r


def _extract_major_login(ml_resp):
    if not ml_resp or len(ml_resp) <= 32:
        return None
    cands = [ml_resp[64:], ml_resp] if (len(ml_resp) > 64 and ml_resp[0] != 0x0A) else [ml_resp, ml_resp[64:]]
    for cand in cands:
        if not cand:
            continue
        rf = _extract_raw_fields(cand)
        jb = rf.get(8)
        if isinstance(jb, bytes) and len(jb) > 50:
            ub = rf.get(10)
            return {
                "account_id": rf.get(1) if isinstance(rf.get(1), int) else None,
                "jwt": jb.decode("utf-8", "ignore"),
                "url": ub.decode("utf-8", "ignore") if isinstance(ub, bytes) else None,
            }
    return None


def _build_field_14(open_id):
    ob = open_id.encode("utf-8")
    return bytes([ob[i] ^ _XOR_KEYSTREAM[i % 32] for i in range(len(ob))])


def _check_version_bd(proxies=None):
    global _VC_CACHE, _VC_CACHE_TS
    if _VC_CACHE and (time.time() - _VC_CACHE_TS) < 1800:
        return _VC_CACHE

    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={FALLBACK_APP_VERSION}&lang=bn"
        f"&device=android&channel=android&appstore=googleplay&region=BD"
        f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    try:
        r = requests.get(url, timeout=4, verify=False, proxies=proxies)
        if r.status_code == 200:
            j = r.json()
            su = (j.get("server_url") or "").strip().rstrip("/")
            if su:
                rel = j.get("latest_release_version") or FALLBACK_RELEASE_VERSION
                rv = j.get("remote_version") or FALLBACK_APP_VERSION
                gops = [u.strip().rstrip("/") for u in j.get("gop_url", "").split(";") if u.strip()]
                gop1 = gops[0] if gops else FALLBACK_API_BASE
                _VC_CACHE = (rel, rv, su, gop1, FALLBACK_APP_VERSION)
                _VC_CACHE_TS = time.time()
                return _VC_CACHE
    except Exception:
        pass
    return FALLBACK_RELEASE_VERSION, FALLBACK_APP_VERSION, FALLBACK_MAJOR_BASE, FALLBACK_API_BASE, FALLBACK_APP_VERSION


def _random_ip():
    a, b = random.choice([(42, 0), (59, 152), (103, 108), (103, 230), (118, 179), (27, 147)])
    return f"{a}.{b}.{random.randint(1, 254)}.{random.randint(2, 253)}"


def _build_majorlogin_payload(open_id, access_token, client_ver):
    ts_str = datetime.now(timezone(timedelta(hours=6))).strftime("%Y-%m-%d %H:%M:%S")
    chosen_device = random.choice(_NEW_DEVICE_NAMES)
    chosen_os = random.choice(_NEW_ANDROID_OS)
    ARIYAN_A9X = {
        3: ts_str,
        4: "free fire",
        5: 1,
        7: str(client_ver or FALLBACK_APP_VERSION),
        8: chosen_os,
        9: "Handheld",
        10: "WIFI",
        11: "WIFI",
        12: 1610,
        13: 720,
        14: "272",
        15: "ARM64 FP ASIMD AES | 5606 | 8",
        16: 7659,
        17: "Adreno (TM) 610",
        18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
        19: f"Google|{uuid.uuid4()}",
        20: _random_ip(),
        21: "en",
        22: str(open_id),
        23: "4",
        24: "Handheld",
        25: chosen_device,
        26: "BD",
        29: str(access_token),
        30: 1,
        41: "WIFI",
        42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 105308,
        61: 71075,
        62: 2425,
        64: 71203,
        65: 105308,
        66: 71203,
        67: 105308,
        73: 2,
        74: "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk",
        78: 3,
        79: 2,
        81: "64",
        83: "2019121229",
        85: 3,
        86: "OpenGLES2",
        87: 4095,
        88: 4,
        92: 10123,
        93: "android",
        94: "KqsHT/JBfwCTDMrgzKaDGNvGCbzfv1uZ2UygUeRU+Tgdrz78N42mIyaTLaKXIJ2Wx1WsVrUvLhxBcq2OO0dMoVwxYeruFFxb/8ByahXQZzVgE5Vq",
        95: 111207,
        96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1,
        99: "4",
        100: "4",
        102: bytes.fromhex("43014246555d055663"),
        103: 1,
        104: 49863,
        105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
        107: "1.7808b26c4b1c200c",
    }
    return _encrypt_bytes(_build_proto(ARIYAN_A9X))


def create_one_bd_account(vc, proxies=None):
    rel_ver, remote_v, major_base, api_base, appv = vc
    client_ver = remote_v or appv
    ua = f"GarenaMSDK/4.0.44(HONOR LGN-LX2 ;Android 15;bn;BD;app {appv} 2019118525;)"
    dev_id = f"02-{uuid.uuid4()}"
    password = _make_password()
    api_host = api_base.replace("https://", "").replace("http://", "").split("/")[0]

    session = requests.Session()
    session.verify = False
    if proxies:
        session.proxies.update(proxies)

    try:
        # 1) guest:register
        reg_payload = '{"app_id":100067,"client_type":2,"password":"%s","source":2}' % password
        rh = {
            "Connection": "Keep-Alive", "Accept": "application/json", "Accept-Encoding": "gzip",
            "Content-Type": "application/json; charset=utf-8", "Host": api_host,
            "User-Agent": ua, "Cookie": COOKIE, "Authorization": f"Signature {_gen_signature(reg_payload)}",
        }
        r = session.post(f"{api_base}/api/v2/oauth/guest:register", headers=rh, data=reg_payload, timeout=10)
        if r.status_code != 200 or r.json().get("code") != 0:
            return None, f"guest:register failed (HTTP {r.status_code})"
        uid = str(r.json()["data"]["uid"])

        # 2) token:grant
        tok_payload = (
            '{"client_id":100067,"client_secret":"%s","client_type":2,'
            '"device_id":"%s","password":"%s","response_type":"token","uid":%s}'
        ) % (API_HEX_KEY, dev_id, password, uid)
        th = dict(rh)
        th["Authorization"] = f"Signature {_gen_signature(tok_payload)}"
        r = session.post(f"{api_base}/api/v2/oauth/guest/token:grant", headers=th, data=tok_payload, timeout=10)
        if r.status_code != 200 or r.json().get("code") != 0:
            return None, f"token:grant failed (HTTP {r.status_code})"
        access_token = r.json()["data"]["access_token"]
        open_id = r.json()["data"]["open_id"]

        # 3) MajorRegister
        mh = {
            "User-Agent": ua, "Accept-Encoding": "deflate, gzip",
            "X-GA-SV": str(int(time.time())), "Authorization": f"Bearer {access_token}",
            "X-GA": "v1 1", "ReleaseVersion": str(rel_ver),
            "Content-Type": "application/octet-stream", "X-Unity-Version": "2018.4.12f1",
        }
        chosen_name = None
        for _ in range(3):
            cand_name = _make_name()
            proto = _build_proto({
                1: cand_name, 2: access_token, 3: open_id, 5: 102000007, 6: 4, 7: 1,
                13: 1, 14: _build_field_14(open_id), 15: "bn", 16: 1, 22: FIELD_22,
            })
            r = session.post(f"{major_base}/MajorRegister", headers=mh, data=_encrypt_bytes(proto), timeout=10)
            rf = _extract_raw_fields(r.content) if r.status_code == 200 else {}
            if r.status_code == 200 and 3 in rf:
                chosen_name = cand_name
                break
        if not chosen_name:
            return None, "MajorRegister failed"

        # 4) MajorLogin + ChooseRegion(BD)
        enc_login = _build_majorlogin_payload(open_id, access_token, client_ver)
        r = session.post(f"{major_base}/MajorLogin", headers=mh, data=enc_login, timeout=10)
        if r.status_code != 200:
            return None, f"MajorLogin failed (HTTP {r.status_code})"

        parsed = _extract_major_login(r.content)
        if parsed and parsed.get("jwt"):
            token = parsed["jwt"]
            surl = parsed.get("url")
            acc_id = parsed.get("account_id")
        else:
            m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", r.content)
            if not m:
                return None, "JWT not found in MajorLogin"
            token = m.group(0).decode("utf-8", errors="ignore")
            surl = None
            acc_id = None

        if not surl:
            ch_hdr = dict(mh)
            ch_hdr["Authorization"] = f"Bearer {token}"
            cr = session.post(f"{major_base}/ChooseRegion", headers=ch_hdr,
                              data=_encrypt_bytes(_build_proto({1: "BD"})), timeout=10)
            if cr.status_code != 200:
                return None, f"ChooseRegion failed (HTTP {cr.status_code})"
            time.sleep(0.25)
            r2 = session.post(f"{major_base}/MajorLogin", headers=mh, data=enc_login, timeout=10)
            p2 = _extract_major_login(r2.content) if r2.status_code == 200 else None
            if p2 and p2.get("url"):
                token = p2.get("jwt") or token
                surl = p2["url"]
                acc_id = p2.get("account_id") or acc_id
            else:
                return None, "MajorLogin after ChooseRegion failed"

        if not surl.startswith(("http://", "https://")):
            surl = "https://" + surl
        surl = surl.rstrip("/")

        # 5) GetLoginData (Verify)
        gld_hdr = dict(mh)
        gld_hdr["Authorization"] = f"Bearer {token}"
        gr = session.post(f"{surl}/GetLoginData", headers=gld_hdr, data=enc_login, timeout=10)
        if gr.status_code != 200 or not gr.content:
            return None, f"GetLoginData failed (HTTP {gr.status_code})"

        pb = token.split(".")[1]
        pb += "=" * ((4 - len(pb) % 4) % 4)
        jwt_info = json.loads(base64.urlsafe_b64decode(pb))
        lock_reg = jwt_info.get("lock_region") or jwt_info.get("noti_region") or "BD"

        return {
            "uid": uid,
            "password": password,
            "name": chosen_name,
            "region": lock_reg,
            "account_id": str(acc_id or jwt_info.get("account_id") or ""),
            "uid_pass": f"{uid}:{password}",
        }, None
    except Exception as e:
        return None, str(e)
    finally:
        session.close()


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, data):
        body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"ok": True})

    def _process(self, params):
        try:
            count = int(params.get("count", 1))
        except Exception:
            count = 1
        # Vercel timeout এড়াতে প্রতি কলে ১–৫ এর মধ্যে সীমিত
        count = max(1, min(count, 5))

        proxy_raw = params.get("proxy") or DEFAULT_PROXY
        proxies = _build_proxies(proxy_raw)

        vc = _check_version_bd(proxies=proxies)
        accounts = []
        errors = []

        attempts = 0
        max_attempts = max(2, count * 2)
        while len(accounts) < count and attempts < max_attempts:
            attempts += 1
            acc, err = create_one_bd_account(vc, proxies=proxies)
            if acc:
                accounts.append(acc)
            elif err:
                errors.append(err)

        self._send_json(200 if accounts else 502, {
            "success": len(accounts) > 0,
            "created": len(accounts),
            "requested": count,
            "proxy_enabled": bool(proxies),
            "accounts": accounts,
            "errors": errors if not accounts else [],
        })

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        params = {k: v[0] for k, v in qs.items() if v}
        self._process(params)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            params = json.loads(raw.decode("utf-8"))
            if not isinstance(params, dict):
                params = {}
        except Exception:
            params = {}
        self._process(params)
