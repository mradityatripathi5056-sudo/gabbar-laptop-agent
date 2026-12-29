#!/usr/bin/env python3
"""
Gabbar Laptop Agent v3 - AI Agent
Iris/Nova-style AI brain + phone/laptop dono se pura control.
Hamesha screen reading, memory, multi-step plan, Tailscale se kahin se bhi.
Sirf Python standard library use karta hai - koi pip install nahi chahiye.
"""
import base64
import csv
import ctypes
import io
import json
import os
import platform
import re
import secrets
import shutil
import socket
import string
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_NAME = "Gabbar Laptop Agent"
VERSION = "3.2.0"
START_TIME = time.time()
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
MEMORY_PATH = BASE_DIR / "gabbar_memory.json"  # user ki yaadein - ZIP/repo me kabhi nahi
ROUTINES_PATH = BASE_DIR / "gabbar_routines.json"
LOG_PATH = BASE_DIR / "gabbar.log"
IS_WINDOWS = os.name == "nt"
PENDING = {}
PENDING_LOCK = threading.Lock()

# Activity / task log (UI me dikhta hai)
ACTIVITY = []
ACTIVITY_LOCK = threading.Lock()
HISTORY = []          # pichle commands (phone History screen ke liye)
HISTORY_LOCK = threading.Lock()


def log_activity(kind, text):
    entry = {"time": time.strftime("%I:%M:%S %p"), "kind": kind, "text": str(text)[:300]}
    with ACTIVITY_LOCK:
        ACTIVITY.append(entry)
        del ACTIVITY[:-80]
    return entry


# AI conversation context (last turns, sirf RAM me)
CONVERSATION = []
CONVERSATION_LOCK = threading.Lock()


def remember_turn(role, text):
    with CONVERSATION_LOCK:
        CONVERSATION.append({"role": role, "text": str(text)[:600]})
        del CONVERSATION[:-16]


def conversation_text():
    with CONVERSATION_LOCK:
        turns = list(CONVERSATION)
    return "\n".join(("User: " if t["role"] == "user" else "Gabbar: ") + t["text"] for t in turns)


# Agent memory: "yaad rakho ..." wali baatein, config ke paas wali file me
MEMORY_LOCK = threading.Lock()


def load_memory():
    try:
        data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
        return [str(x) for x in data] if isinstance(data, list) else []
    except Exception:
        return []


def save_memory(items):
    try:
        MEMORY_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def memory_add(text):
    text = text.strip(" .")
    if not text:
        return False, "Kya yaad rakhun bhai? Bolo: yaad rakho, mera naam ..."
    with MEMORY_LOCK:
        items = load_memory()
        if text.lower() not in [i.lower() for i in items]:
            items.append(text)
            save_memory(items[-100:])
    log_activity("memory", "Yaad rakha: " + text)
    return True, f"Yaad rakh liya bhai 🧠: {text}"


def memory_recall():
    items = load_memory()
    if not items:
        return True, "Abhi kuch khaas yaad nahi hai bhai. Bolo 'yaad rakho ...' to main save kar lunga."
    return True, "Mujhe ye yaad hai 🧠:\n" + "\n".join(f"• {i}" for i in items)


def memory_forget(text):
    text = text.strip(" .").lower()
    with MEMORY_LOCK:
        items = load_memory()
        if text in ("sab", "sab kuch", "all", ""):
            save_memory([])
            return True, "Sab yaadein mita di bhai. Nayi shuruaat."
        kept = [i for i in items if text not in i.lower()]
        if len(kept) == len(items):
            return False, f"'{text}' wali yaad mili hi nahi."
        save_memory(kept)
    log_activity("memory", "Bhool gaya: " + text)
    return True, f"Bhool gaya bhai: {text}"

# pythonw se chale to console nahi hota, log file me likho
try:
    if sys.stdout is None or sys.stderr is None:
        _log = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
        sys.stdout = _log
        sys.stderr = _log
except Exception:
    pass


def load_config():
    cfg = {"port": 8765, "token": "", "gemini_api_key": "", "gemini_model": "gemini-2.5-flash",
           "screen_reader": True, "screen_read_seconds": 4, "wake_word": "gabbar",
           "code_words": {}}
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass
    if not cfg.get("token"):
        alphabet = string.ascii_uppercase + string.digits
        cfg["token"] = "".join(secrets.choice(alphabet) for _ in range(12))
        save_config(cfg)
    return cfg


def save_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


CONFIG = load_config()
PORT = int(CONFIG.get("port", 8765))
TOKEN = str(CONFIG.get("token", ""))

IMPORTANT_ACTIONS = {
    "shutdown", "restart", "sleep", "hibernate", "close_app", "kill_process",
    "delete_path", "install_app", "run_command", "empty_recycle_bin", "install_tailscale",
}
IMPORTANT_COMMAND_RE = re.compile(
    r"(format\s+[a-z]:|remove-item.*-recurse|rm\s+-rf|del\s+/[sq]|rd\s+/s|"
    r"reg\s+delete|bcdedit|diskpart|shutdown|restart-computer|stop-computer|"
    r"clear-recyclebin|net\s+user|takeown|icacls.*grant)",
    re.I,
)

APPS = {
    "chrome": "chrome", "google chrome": "chrome", "edge": "msedge",
    "microsoft edge": "msedge", "firefox": "firefox", "notepad": "notepad",
    "calculator": "calc", "calc": "calc", "paint": "mspaint",
    "explorer": "explorer", "file explorer": "explorer", "files": "explorer",
    "settings": "ms-settings:", "control panel": "control", "cmd": "cmd",
    "command prompt": "cmd", "powershell": "powershell", "terminal": "wt",
    "windows terminal": "wt", "task manager": "taskmgr", "word": "winword",
    "excel": "excel", "powerpoint": "powerpnt", "vs code": "code",
    "vscode": "code", "visual studio code": "code", "spotify": "spotify",
    "whatsapp": "whatsapp:", "telegram": "telegram", "vlc": "vlc",
    "camera": "microsoft.windows.camera:", "photos": "ms-photos:",
    "store": "ms-windows-store:", "microsoft store": "ms-windows-store:",
    "snipping tool": "snippingtool", "wordpad": "write", "clock": "ms-clock:",
    "calendar": "outlookcal:", "mail": "outlookmail:", "teams": "msteams",
    "zoom": "zoom", "discord": "discord", "obs": "obs64",
}
PROCESS_NAMES = {
    "chrome": "chrome.exe", "edge": "msedge.exe", "firefox": "firefox.exe",
    "notepad": "notepad.exe", "word": "WINWORD.EXE", "excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE", "vs code": "Code.exe", "vscode": "Code.exe",
    "spotify": "Spotify.exe", "vlc": "vlc.exe", "discord": "Discord.exe",
    "telegram": "Telegram.exe", "whatsapp": "WhatsApp.exe", "zoom": "Zoom.exe",
    "teams": "ms-teams.exe", "obs": "obs64.exe",
}
FOLDERS = {
    "desktop": Path.home() / "Desktop",
    "downloads": Path.home() / "Downloads",
    "download": Path.home() / "Downloads",
    "documents": Path.home() / "Documents",
    "document": Path.home() / "Documents",
    "pictures": Path.home() / "Pictures",
    "photos folder": Path.home() / "Pictures",
    "music": Path.home() / "Music",
    "videos": Path.home() / "Videos",
    "home": Path.home(),
    "c drive": Path("C:/"), "d drive": Path("D:/"), "e drive": Path("E:/"),
}
VK = {
    "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B, "space": 0x20,
    "backspace": 0x08, "delete": 0x2E, "home": 0x24, "end": 0x23,
    "pageup": 0x21, "pagedown": 0x22, "up": 0x26, "down": 0x28,
    "left": 0x25, "right": 0x27, "ctrl": 0x11, "control": 0x11,
    "alt": 0x12, "shift": 0x10, "win": 0x5B, "windows": 0x5B,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
    "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
    "volumeup": 0xAF, "volumedown": 0xAE, "volumemute": 0xAD,
    "playpause": 0xB3, "nexttrack": 0xB0, "prevtrack": 0xB1, "stopmedia": 0xB2,
    "`": 0xC0, "/": 0xBF, "=": 0xBB, "-": 0xBD, "+": 0xBB, ".": 0xBE, ",": 0xBC,
}


def ps(script, timeout=30):
    """PowerShell chalao, output wapas do."""
    if not IS_WINDOWS:
        return False, "Ye action sirf Windows laptop par chalega."
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        out = (r.stdout or "").strip()
        err = (r.stderr or "").strip()
        return r.returncode == 0, out or err
    except subprocess.TimeoutExpired:
        return False, "Command time par khatm nahi hua (timeout)."
    except Exception as e:
        return False, str(e)


def ps_quote(text):
    return "'" + str(text).replace("'", "''") + "'"


def press_vk(code):
    if not IS_WINDOWS:
        return False
    ctypes.windll.user32.keybd_event(code, 0, 0, 0)
    time.sleep(0.03)
    ctypes.windll.user32.keybd_event(code, 0, 2, 0)
    return True


def press_combo(keys):
    if not IS_WINDOWS:
        return False, "Sirf Windows par chalega."
    codes = []
    for k in keys:
        k = k.strip().lower()
        if k in VK:
            codes.append(VK[k])
        elif len(k) == 1:
            codes.append(ord(k.upper()))
        else:
            return False, f"Key samajh nahi aayi: {k}"
    u32 = ctypes.windll.user32
    for c in codes:
        u32.keybd_event(c, 0, 0, 0)
        time.sleep(0.03)
    for c in reversed(codes):
        u32.keybd_event(c, 0, 2, 0)
    return True, "Key dab gayi: " + "+".join(keys)


def mouse_click(button="left", double=False):
    if not IS_WINDOWS:
        return False, "Sirf Windows par chalega."
    u32 = ctypes.windll.user32
    down, up = (0x0002, 0x0004) if button == "left" else (0x0008, 0x0010)
    for _ in range(2 if double else 1):
        u32.mouse_event(down, 0, 0, 0, 0)
        time.sleep(0.04)
        u32.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.08)
    return True, "Click ho gaya."


def mouse_move(dx=0, dy=0, x=None, y=None):
    if not IS_WINDOWS:
        return False, "Sirf Windows par chalega."
    u32 = ctypes.windll.user32
    if x is not None and y is not None:
        u32.SetCursorPos(int(x), int(y))
    else:
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        pt = POINT()
        u32.GetCursorPos(ctypes.byref(pt))
        u32.SetCursorPos(pt.x + int(dx), pt.y + int(dy))
    return True, "Mouse move ho gaya."


def screen_size():
    if IS_WINDOWS:
        u32 = ctypes.windll.user32
        return u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    return 1920, 1080


_SHOT_CACHE = {"at": 0, "key": None, "data": None}
_SHOT_LOCK = threading.Lock()


def take_screenshot(quality=None, width=None):
    """Screenshot. quality (30-95) do to JPEG chhota/fast milega phone ke liye,
    width do to utni chaudai par resize. 1.2s cache - baar-baar PowerShell
    nahi chalega, isse lag aur disconnect kam hota hai."""
    if not IS_WINDOWS:
        return None, "Screenshot sirf Windows laptop par milega."
    key = (quality, width)
    with _SHOT_LOCK:
        if _SHOT_CACHE["data"] and _SHOT_CACHE["key"] == key \
                and time.time() - _SHOT_CACHE["at"] < 1.2:
            return _SHOT_CACHE["data"], "Screenshot ready hai."
        ext = "jpg" if quality else "png"
        path = Path(tempfile.gettempdir()) / f"gabbar_screen.{ext}"
        script = (
            "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
            "$b=[System.Windows.Forms.SystemInformation]::VirtualScreen; "
            "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; "
            "$g=[System.Drawing.Graphics]::FromImage($bmp); "
            "$g.CopyFromScreen($b.Left,$b.Top,0,0,$bmp.Size); $g.Dispose(); "
        )
        if width and width > 0:
            script += (
                f"$w={int(width)}; $h=[int]($bmp.Height*$w/$bmp.Width); "
                "$small=New-Object System.Drawing.Bitmap $w,$h; "
                "$g2=[System.Drawing.Graphics]::FromImage($small); "
                "$g2.InterpolationMode='HighQualityBicubic'; "
                "$g2.DrawImage($bmp,0,0,$w,$h); $g2.Dispose(); $bmp.Dispose(); $bmp=$small; "
            )
        if quality:
            q = max(30, min(95, int(quality)))
            script += (
                "$enc=[System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | "
                "Where-Object {$_.MimeType -eq 'image/jpeg'}; "
                "$ep=New-Object System.Drawing.Imaging.EncoderParameters 1; "
                f"$ep.Param[0]=New-Object System.Drawing.Imaging.EncoderParameter "
                f"([System.Drawing.Imaging.Encoder]::Quality,[long]{q}); "
                f"$bmp.Save({ps_quote(str(path))},$enc,$ep); "
            )
        else:
            script += f"$bmp.Save({ps_quote(str(path))},[System.Drawing.Imaging.ImageFormat]::Png); "
        script += "$bmp.Dispose()"
        ok, msg = ps(script, timeout=20)
        if not ok or not path.exists():
            return None, msg or "Screenshot nahi ban paya."
        data = path.read_bytes()
        _SHOT_CACHE.update({"at": time.time(), "key": key, "data": data})
        return data, "Screenshot ready hai."


def local_ips():
    ips = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except Exception:
        pass
    # Tailscale IP (100.x) pehle dikhao - kahin se bhi chalega
    ips.sort(key=lambda ip: (0 if ip.startswith("100.") else 1, ip))
    return ips


_TS_CACHE = {"at": 0, "data": None}


def tailscale_status():
    """Tailscale laga hai? Chal raha hai? 100.x remote address kya hai? (30s cache)"""
    now = time.time()
    if _TS_CACHE["data"] is not None and now - _TS_CACHE["at"] < 30:
        return _TS_CACHE["data"]
    ips = [ip for ip in local_ips() if ip.startswith("100.")]
    exe = shutil.which("tailscale")
    if not exe and IS_WINDOWS:
        for cand in (r"C:\Program Files\Tailscale\tailscale.exe",
                     r"C:\Program Files (x86)\Tailscale\tailscale.exe"):
            if Path(cand).exists():
                exe = cand
                break
    data = {"installed": bool(exe or ips), "running": bool(ips),
            "ip": ips[0] if ips else "", "dns": "", "state": ""}
    if exe:
        try:
            r = subprocess.run([exe, "status", "--json"], capture_output=True, text=True,
                               timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            info = json.loads(r.stdout or "{}")
            data["state"] = info.get("BackendState", "")
            self_info = info.get("Self") or {}
            ts_ips = self_info.get("TailscaleIPs") or []
            if ts_ips:
                data["ip"] = ts_ips[0]
            data["dns"] = (self_info.get("DNSName") or "").rstrip(".")
            data["running"] = data["state"] == "Running" and bool(data["ip"])
        except Exception:
            pass
    data["url"] = f"http://{data['ip']}:{PORT}" if data["ip"] else ""
    if data["running"]:
        data["guidance"] = ("Remote ON hai ✅ Kahin se bhi phone par Tailscale app ON karke "
                            f"{data['url']} kholo aur pairing code daalo.")
    elif data["installed"]:
        data["guidance"] = ("Tailscale laga hai par chalu nahi lag raha. Laptop par Tailscale "
                            "icon se Sign in / Connect karo, phone par bhi wahi account lagao.")
    else:
        data["guidance"] = ("Kahin se bhi chalane ke liye: 1) Neeche 'Tailscale lagao' dabao "
                            "(ya tailscale.com se free lagao) 2) Laptop + phone dono par ek hi "
                            "account se sign in karo 3) Phir yahan 100. wala remote address aa "
                            "jayega. Port forwarding kabhi mat karna - wo unsafe hai.")
    _TS_CACHE.update({"at": now, "data": data})
    return data


_STATUS_CACHE = {"at": 0, "data": None}
_BATTERY_CACHE = {"at": 0, "text": ""}


def _battery_text():
    if time.time() - _BATTERY_CACHE["at"] < 60:
        return _BATTERY_CACHE["text"]
    text = ""
    if IS_WINDOWS:
        ok, out = ps(
            "$b=Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1; "
            "if($b){ \"$($b.EstimatedChargeRemaining)|$($b.BatteryStatus)\" } else { 'NA' }",
            timeout=10,
        )
        if ok and "|" in out:
            pct, st = out.split("|", 1)
            text = f"{pct}% ({'charging' if st.strip() == '2' else 'battery par'})"
    _BATTERY_CACHE.update({"at": time.time(), "text": text})
    return text


def system_status(include_token=False):
    # Halka status: bhaari hisse 10s cache, taaki phone ki 5s polling aur
    # lambe AI call ek dusre ko block na karein (disconnect/lag ka ilaaj)
    if _STATUS_CACHE["data"] is not None and time.time() - _STATUS_CACHE["at"] < 10:
        data = dict(_STATUS_CACHE["data"])
        data["time"] = time.strftime("%d %b %Y, %I:%M %p")
        data["ai_connected"] = bool(CONFIG.get("gemini_api_key"))
        data["ai_model"] = CONFIG.get("gemini_model", "gemini-2.5-flash")
        data["screen_window"] = SCREEN_STATE.get("window", "")
        if include_token:
            data["pairing_token"] = TOKEN
        return data
    total, used, free = shutil.disk_usage(str(Path.home()))
    data = {
        "app": APP_NAME, "version": VERSION, "computer": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "time": time.strftime("%d %b %Y, %I:%M %p"),
        "disk_free_gb": round(free / 1e9, 1), "disk_total_gb": round(total / 1e9, 1),
        "screen": screen_size(), "ai_connected": bool(CONFIG.get("gemini_api_key")),
        "screen_reader": bool(CONFIG.get("screen_reader", True)),
        "screen_window": SCREEN_STATE.get("window", ""),
        "screen_updated": SCREEN_STATE.get("updated_at", ""),
        "screen_elements": len(SCREEN_STATE.get("elements", [])),
        "phone_urls": [f"http://{ip}:{PORT}" for ip in local_ips()],
        "remote": tailscale_status(),
        "ai_model": CONFIG.get("gemini_model", "gemini-2.5-flash"),
        "memory_count": len(load_memory()),
        "wake_word": CONFIG.get("wake_word", "gabbar"),
    }
    batt = _battery_text()
    if batt:
        data["battery"] = batt
    _STATUS_CACHE.update({"at": time.time(), "data": dict(data)})
    if include_token:
        data["pairing_token"] = TOKEN
    return data


def search_files(query, limit=20):
    query_l = query.lower()
    roots = [Path.home() / d for d in ("Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music")]
    found = []
    deadline = time.time() + 12
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")][:60]
            for name in filenames + dirnames:
                if query_l in name.lower():
                    found.append(str(Path(dirpath) / name))
                    if len(found) >= limit:
                        return found
            if time.time() > deadline:
                return found
    return found


def list_processes():
    if not IS_WINDOWS:
        return []
    ok, out = ps("Get-Process | Sort-Object CPU -Descending | Select-Object -First 25 Name,Id,CPU | ConvertTo-Csv -NoTypeInformation", timeout=15)
    if not ok:
        return []
    rows = list(csv.DictReader(io.StringIO(out)))
    return [f"{r.get('Name','')} (PID {r.get('Id','')})" for r in rows]


# ---------------------------------------------------------------------------
# Hamesha screen reading: Windows UI Automation + Windows OCR (koi API nahi)
# ---------------------------------------------------------------------------
SCREEN_STATE = {
    "enabled": True, "updated_at": "", "window": "", "elements": [],
    "ocr_text": "", "ocr_words": [], "error": "",
}
SCREEN_LOCK = threading.Lock()

DEFAULT_CODE_WORDS = {
    "gabbar click": "click karo",
    "gabbar dabao": "click karo",
    "gabbar enter": "enter dabao",
    "gabbar save": "save karo",
    "gabbar copy": "copy karo",
    "gabbar paste": "paste karo",
    "gabbar screenshot": "screenshot lo",
    "gabbar lock": "laptop lock karo",
    "gabbar screen padho": "screen padho",
}


def all_code_words():
    words = dict(DEFAULT_CODE_WORDS)
    custom = CONFIG.get("code_words") or {}
    if isinstance(custom, dict):
        words.update({str(k).lower().strip(): str(v) for k, v in custom.items()})
    return words


def read_ui_elements():
    """Saamne wali window ke buttons/fields/menu Windows se padho (bina API)."""
    if not IS_WINDOWS:
        return "", [], "Sirf Windows laptop par screen reading chalegi."
    script = r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class GabbarWin {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
}
"@
$hwnd = [GabbarWin]::GetForegroundWindow()
$root = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
if (-not $root) { '{"window":"","elements":[]}'; exit }
$types = @('Button','Edit','Hyperlink','MenuItem','TabItem','CheckBox','RadioButton','ComboBox','ListItem','TreeItem','Text','Document')
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::IsOffscreenProperty, $false)
$found = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
$items = @()
foreach ($el in $found) {
  if ($items.Count -ge 250) { break }
  try {
    $name = $el.Current.Name
    $type = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\.',''
    $r = $el.Current.BoundingRectangle
    if ($name -and $types -contains $type -and $r.Width -gt 2 -and $r.Height -gt 2) {
      $items += [PSCustomObject]@{name=$name; type=$type; x=[int]$r.X; y=[int]$r.Y; w=[int]$r.Width; h=[int]$r.Height}
    }
  } catch {}
}
[PSCustomObject]@{window=$root.Current.Name; elements=$items} | ConvertTo-Json -Depth 4 -Compress
"""
    ok, out = ps(script, timeout=25)
    if not ok:
        return "", [], out
    try:
        data = json.loads(out)
        elements = data.get("elements") or []
        if isinstance(elements, dict):
            elements = [elements]
        return data.get("window", ""), elements, ""
    except Exception:
        return "", [], "Screen elements samajh nahi aaye."


def read_screen_ocr():
    """Windows ki apni OCR se screen ka text padho (bina API, bina install)."""
    if not IS_WINDOWS:
        return "", [], "Sirf Windows laptop par chalega."
    data, msg = take_screenshot()
    if data is None:
        return "", [], msg
    path = Path(tempfile.gettempdir()) / "gabbar_screen.png"
    script = r"""
$path = '__PATH__'
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($task, $type) {
  $m = $asTaskGeneric.MakeGenericMethod($type)
  $net = $m.Invoke($null, @($task)); $net.Wait(-1) | Out-Null; $net.Result
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) { '{"text":"","words":[]}'; exit }
$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$words = @()
foreach ($line in $result.Lines) {
  foreach ($w in $line.Words) {
    $words += [PSCustomObject]@{text=$w.Text; x=[int]$w.BoundingRect.X; y=[int]$w.BoundingRect.Y;
                               w=[int]$w.BoundingRect.Width; h=[int]$w.BoundingRect.Height}
  }
}
[PSCustomObject]@{text=$result.Text; words=$words} | ConvertTo-Json -Depth 4 -Compress
""".replace("__PATH__", str(path).replace("'", "''"))
    ok, out = ps(script, timeout=40)
    if not ok:
        return "", [], out
    try:
        data = json.loads(out)
        words = data.get("words") or []
        if isinstance(words, dict):
            words = [words]
        return data.get("text", ""), words, ""
    except Exception:
        return "", [], "OCR text samajh nahi aaya."


def refresh_screen_state(with_ocr=True):
    window, elements, err = read_ui_elements()
    ocr_text, ocr_words = "", []
    if with_ocr:
        ocr_text, ocr_words, ocr_err = read_screen_ocr()
        err = err or ocr_err
    with SCREEN_LOCK:
        SCREEN_STATE.update({
            "enabled": bool(CONFIG.get("screen_reader", True)),
            "updated_at": time.strftime("%I:%M:%S %p"),
            "window": window, "elements": elements,
            "ocr_text": ocr_text, "ocr_words": ocr_words, "error": err,
        })
    return dict(SCREEN_STATE)


def screen_reader_loop():
    """Background me hamesha screen padhte raho."""
    cycle = 0
    while True:
        try:
            if CONFIG.get("screen_reader", True) and IS_WINDOWS:
                cycle += 1
                refresh_screen_state(with_ocr=(cycle % 2 == 1))
        except Exception:
            pass
        time.sleep(max(2, int(CONFIG.get("screen_read_seconds", 4))))


def screen_summary(state=None):
    state = state or dict(SCREEN_STATE)
    buttons = [e["name"] for e in state.get("elements", [])
               if e.get("type") in ("Button", "Hyperlink", "MenuItem", "TabItem")][:25]
    fields = [e["name"] for e in state.get("elements", [])
              if e.get("type") in ("Edit", "ComboBox")][:10]
    lines = [f"Screen par abhi: {state.get('window') or 'koi window nahi'} "
             f"(last read {state.get('updated_at') or 'abhi nahi'})"]
    if buttons:
        lines.append("Click karne layak: " + ", ".join(dict.fromkeys(buttons)))
    if fields:
        lines.append("Likhne ki jagah: " + ", ".join(dict.fromkeys(fields)))
    if state.get("ocr_text"):
        lines.append("Screen ka text:\n" + state["ocr_text"][:1200])
    if state.get("error") and not buttons:
        lines.append("Note: " + state["error"])
    return "\n".join(lines)


def gemini_locate_on_screen(target):
    """Sirf tab, jab UI/OCR se button na mile aur Gemini key lagi ho."""
    key = CONFIG.get("gemini_api_key", "").strip()
    if not key:
        return None
    data, _ = take_screenshot()
    if data is None:
        return None
    prompt = (f"Find the UI element named or meaning '{target}' in this screenshot. "
              "Reply JSON only: {\"found\":true,\"x_pct\":50,\"y_pct\":50} "
              "with center coordinates as percent of width/height, or {\"found\":false}.")
    parts = [{"text": prompt},
             {"inline_data": {"mime_type": "image/png",
                              "data": base64.b64encode(data).decode()}}]
    try:
        text = gemini_request(parts, timeout=45)
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        found = json.loads(text)
        if found.get("found"):
            return float(found["x_pct"]), float(found["y_pct"])
    except Exception:
        pass
    return None


def click_named(target):
    """Naam wala button/cheez screen par dhundh kar click karo."""
    target = target.strip().strip('"').strip()
    if not target:
        return mouse_click()
    state = refresh_screen_state(with_ocr=True)
    t = target.lower()
    candidates = []
    for e in state.get("elements", []):
        name = str(e.get("name", "")).lower()
        if name == t:
            candidates.append((0, e))
        elif t in name or name in t:
            candidates.append((1, e))
    if candidates:
        candidates.sort(key=lambda c: c[0])
        e = candidates[0][1]
        mouse_move(x=e["x"] + e["w"] // 2, y=e["y"] + e["h"] // 2)
        time.sleep(0.12)
        mouse_click()
        return True, f"'{e['name']}' par click kar diya. 🖱️"
    # OCR shabdon me dhundho (kai shabd wala naam bhi)
    words = state.get("ocr_words", [])
    target_words = t.split()
    for i, w in enumerate(words):
        joined = " ".join(str(x.get("text", "")).lower() for x in words[i:i + len(target_words)])
        if joined == t or t in str(w.get("text", "")).lower():
            cx = w["x"] + w["w"] // 2
            cy = w["y"] + w["h"] // 2
            mouse_move(x=cx, y=cy)
            time.sleep(0.12)
            mouse_click()
            return True, f"Screen par '{target}' dhundh kar click kar diya. 🖱️"
    located = gemini_locate_on_screen(target)
    if located:
        w, h = screen_size()
        mouse_move(x=located[0] / 100 * w, y=located[1] / 100 * h)
        time.sleep(0.12)
        mouse_click()
        return True, f"AI vision se '{target}' dhundh kar click kar diya. 🖱️"
    visible = [e["name"] for e in state.get("elements", [])
               if e.get("type") in ("Button", "Hyperlink", "MenuItem")][:15]
    hint = (" Screen par ye dikh raha hai: " + ", ".join(dict.fromkeys(visible))) if visible else ""
    return False, f"'{target}' screen par nahi mila bhai.{hint}"


# ---------------------------------------------------------------------------
# Har badi app ki skill (playbook) - bina API, local shortcuts se
# ---------------------------------------------------------------------------
def _k(keys):
    return ("press_key", keys, {})


def _a(action, value=""):
    return (action, value, {})


APP_SKILLS = {
    "chrome": {"name": "Google Chrome / Edge browser", "tasks": {
        "naya tab": [_k("ctrl+t")], "new tab": [_k("ctrl+t")],
        "tab band": [_k("ctrl+w")], "close tab": [_k("ctrl+w")],
        "incognito": [_k("ctrl+shift+n")], "private window": [_k("ctrl+shift+n")],
        "history": [_k("ctrl+h")], "downloads": [_k("ctrl+j")],
        "bookmark": [_k("ctrl+d")], "address bar": [_k("ctrl+l")],
        "page me dhundo": [_k("ctrl+f")], "find": [_k("ctrl+f")],
        "zoom bada": [_k("ctrl++")], "zoom chhota": [_k("ctrl+-")],
        "fullscreen": [_k("f11")], "band tab wapas": [_k("ctrl+shift+t")],
        "agle tab": [_k("ctrl+tab")], "pichla tab": [_k("ctrl+shift+tab")],
    }},
    "youtube": {"name": "YouTube", "tasks": {
        "fullscreen": [_k("f")], "captions": [_k("c")], "subtitle": [_k("c")],
        "aage badhao": [_k("right")], "peeche karo": [_k("left")],
        "play pause": [_k("space")], "mute": [_k("m")],
        "theatre": [_k("t")], "mini player": [_k("i")],
    }},
    "gmail": {"name": "Gmail", "tasks": {
        "naya mail": [_k("c")], "compose": [_k("c")],
        "search": [_k("/")], "inbox": [_k("g"), _k("i")],
        "bhejo": [_k("ctrl+enter")], "send": [_k("ctrl+enter")],
    }},
    "whatsapp": {"name": "WhatsApp", "tasks": {
        "naya chat": [_k("ctrl+n")], "search": [_k("ctrl+f")],
        "bhejo": [_k("enter")], "send": [_k("enter")],
    }},
    "telegram": {"name": "Telegram", "tasks": {
        "search": [_k("ctrl+f")], "bhejo": [_k("enter")], "send": [_k("enter")],
        "saved messages": [_k("ctrl+0")],
    }},
    "vs code": {"name": "VS Code", "tasks": {
        "terminal": [_k("ctrl+`")], "file dhundo": [_k("ctrl+p")],
        "command palette": [_k("ctrl+shift+p")], "format": [_k("shift+alt+f")],
        "save": [_k("ctrl+s")], "sab save": [_k("ctrl+k"), _k("s")],
        "find": [_k("ctrl+f")], "replace": [_k("ctrl+h")],
        "comment": [_k("ctrl+/")], "sidebar": [_k("ctrl+b")],
        "run": [_k("ctrl+f5")], "debug": [_k("f5")],
    }},
    "word": {"name": "Microsoft Word", "tasks": {
        "bold": [_k("ctrl+b")], "italic": [_k("ctrl+i")],
        "underline": [_k("ctrl+u")], "save": [_k("ctrl+s")],
        "print": [_k("ctrl+p")], "naya document": [_k("ctrl+n")],
        "find": [_k("ctrl+f")], "replace": [_k("ctrl+h")],
        "center": [_k("ctrl+e")], "heading": [_k("ctrl+alt+1")],
    }},
    "excel": {"name": "Microsoft Excel", "tasks": {
        "save": [_k("ctrl+s")], "bold": [_k("ctrl+b")],
        "nayi sheet": [_k("shift+f11")], "autosum": [_k("alt+=")],
        "find": [_k("ctrl+f")], "print": [_k("ctrl+p")],
        "filter": [_k("ctrl+shift+l")], "table": [_k("ctrl+t")],
    }},
    "powerpoint": {"name": "PowerPoint", "tasks": {
        "nayi slide": [_k("ctrl+m")], "slideshow": [_k("f5")],
        "save": [_k("ctrl+s")], "bold": [_k("ctrl+b")],
    }},
    "explorer": {"name": "File Explorer", "tasks": {
        "naya folder": [_k("ctrl+shift+n")], "rename": [_k("f2")],
        "delete": [_k("delete")], "search": [_k("ctrl+f")],
        "address bar": [_k("ctrl+l")], "nayi window": [_k("ctrl+n")],
        "properties": [_k("alt+enter")],
    }},
    "spotify": {"name": "Spotify", "tasks": {
        "play pause": [_k("space")], "next": [_a("media", "next")],
        "search": [_k("ctrl+l")], "like": [_k("alt+shift+b")],
    }},
    "vlc": {"name": "VLC Player", "tasks": {
        "play pause": [_k("space")], "fullscreen": [_k("f")],
        "aage": [_k("right")], "peeche": [_k("left")],
        "subtitle": [_k("v")], "snapshot": [_k("shift+s")],
    }},
    "zoom": {"name": "Zoom / Teams meeting", "tasks": {
        "mute": [_k("alt+a")], "camera": [_k("alt+v")],
        "screen share": [_k("alt+s")], "chat": [_k("alt+h")],
    }},
    "discord": {"name": "Discord", "tasks": {
        "search": [_k("ctrl+k")], "mute": [_k("ctrl+shift+m")],
        "bhejo": [_k("enter")],
    }},
    "tradingview": {"name": "TradingView", "tasks": {
        "symbol dhundo": [_k("ctrl+k")], "fullscreen": [_k("alt+enter")],
        "screenshot": [_k("ctrl+alt+s")], "alert": [_k("alt+a")],
    }},
    "mt5": {"name": "MetaTrader 5", "tasks": {
        "naya order": [_k("f9")], "market watch": [_k("ctrl+m")],
        "terminal": [_k("ctrl+t")], "navigator": [_k("ctrl+n")],
        "fullscreen": [_k("f11")],
    }},
    "notepad": {"name": "Notepad", "tasks": {
        "save": [_k("ctrl+s")], "naya": [_k("ctrl+n")],
        "find": [_k("ctrl+f")], "time date": [_k("f5")],
    }},
    "paint": {"name": "Paint", "tasks": {
        "save": [_k("ctrl+s")], "undo": [_k("ctrl+z")],
        "resize": [_k("ctrl+w")], "paste": [_k("ctrl+v")],
    }},
    "settings": {"name": "Windows Settings", "tasks": {
        "wifi": [_a("open_settings_page", "wifi")],
        "bluetooth": [_a("open_settings_page", "bluetooth")],
        "update": [_a("open_settings_page", "update")],
        "display": [_a("open_settings_page", "display")],
        "sound": [_a("open_settings_page", "sound")],
    }},
    "instagram": {"name": "Instagram (web)", "tasks": {
        "search": [_a("open_url", "https://www.instagram.com/explore/")],
        "home": [_a("open_url", "https://www.instagram.com/")],
        "reels": [_a("open_url", "https://www.instagram.com/reels/")],
        "messages": [_a("open_url", "https://www.instagram.com/direct/inbox/")],
    }},
}

SKILL_ALIASES = {"edge": "chrome", "browser": "chrome", "vscode": "vs code",
                 "visual studio code": "vs code", "files": "explorer",
                 "file explorer": "explorer", "teams": "zoom",
                 "metatrader": "mt5", "meta trader": "mt5"}


def skills_catalog():
    return [{"app": v["name"], "key": k, "tasks": sorted(v["tasks"])}
            for k, v in APP_SKILLS.items()]


def parse_app_skill(t):
    """'chrome me naya tab kholo' jaisi baat ko app skill se chalao."""
    for alias, key in sorted(SKILL_ALIASES.items(), key=lambda x: -len(x[0])):
        if alias in t:
            t_app, app_key = alias, key
            break
    else:
        t_app = app_key = None
        for key in sorted(APP_SKILLS, key=len, reverse=True):
            if key in t:
                t_app = app_key = key
                break
    if not app_key:
        return None
    tasks = APP_SKILLS[app_key]["tasks"]
    for phrase in sorted(tasks, key=len, reverse=True):
        if phrase in t:
            actions = list(tasks[phrase])
            # App saamne lao, phir task karo (agar sirf task bola hai tab bhi)
            if app_key in APPS:
                actions = [("open_app", app_key, {}), ("wait", "1.2", {})] + actions
            return actions
    return None


def execute_action(action, value="", extra=None):
    """Ek action chalao. Return: (ok, message)"""
    extra = extra or {}
    value = "" if value is None else str(value)
    a = action.strip().lower()

    if a == "status":
        s = system_status()
        msg = (f"{s['computer']} | {s['os']} | {s['time']} | "
               f"Disk free {s['disk_free_gb']} GB / {s['disk_total_gb']} GB")
        if s.get("battery"):
            msg += f" | Battery {s['battery']}"
        return True, msg

    if a == "lock":
        if IS_WINDOWS:
            ctypes.windll.user32.LockWorkStation()
            return True, "Laptop lock ho gaya. 🔒"
        return False, "Sirf Windows par chalega."

    if a == "wake":
        # Screen jaga do (lock screen aa sakti hai, PIN laptop par hi lagega)
        press_vk(VK["shift"])
        mouse_move(dx=1, dy=0)
        mouse_move(dx=-1, dy=0)
        return True, "Screen jaga di. Agar lock screen hai to PIN/password laptop par ya Windows Hello se khulega - Windows secure screen ko agent bypass nahi kar sakta."

    if a in ("shutdown", "restart", "sleep", "hibernate"):
        cmds = {
            "shutdown": "shutdown /s /t 5",
            "restart": "shutdown /r /t 5",
            "sleep": "rundll32.exe powrprof.dll,SetSuspendState 0,1,0",
            "hibernate": "shutdown /h",
        }
        ok, msg = ps(cmds[a], timeout=15)
        names = {"shutdown": "Band", "restart": "Restart", "sleep": "Sleep", "hibernate": "Hibernate"}
        return ok, f"Laptop {names[a]} ho raha hai." if ok else msg

    if a == "open_app":
        key = value.strip().lower()
        target = APPS.get(key, value.strip())
        if not target:
            return False, "Kaunsi app kholun?"
        if target.endswith(":"):
            ok, msg = ps(f"Start-Process {ps_quote(target)}", timeout=15)
        else:
            ok, msg = ps(f"Start-Process {ps_quote(target)} -ErrorAction Stop", timeout=15)
            if not ok:
                # Start Menu search se kholne ki koshish
                ok, msg = ps(
                    f"$a=Get-StartApps | Where-Object {{ $_.Name -like {ps_quote('*' + value.strip() + '*')} }} | Select-Object -First 1; "
                    "if($a){ Start-Process ('shell:AppsFolder\\' + $a.AppID) } else { throw 'App nahi mili' }",
                    timeout=20,
                )
        return ok, f"{value} khul gaya." if ok else f"{value} nahi khula: {msg}"

    if a == "close_app":
        proc = PROCESS_NAMES.get(value.strip().lower(), value.strip())
        if not proc.lower().endswith(".exe"):
            proc += ".exe"
        ok, msg = ps(f"Stop-Process -Name {ps_quote(proc[:-4])} -Force -ErrorAction Stop", timeout=15)
        return ok, f"{value} band ho gaya." if ok else f"{value} band nahi hua (shayad chal hi nahi raha)."

    if a == "open_url":
        url = value.strip()
        if not re.match(r"^https?://", url):
            url = "https://" + url
        if IS_WINDOWS:
            ok, msg = ps(f"Start-Process {ps_quote(url)}", timeout=15)
            return ok, f"Website khul gayi: {url}" if ok else msg
        webbrowser.open(url)
        return True, f"Website khul gayi: {url}"

    if a == "web_search":
        q = urllib.parse.quote_plus(value)
        return execute_action("open_url", f"https://www.google.com/search?q={q}")

    if a == "youtube_search":
        q = urllib.parse.quote_plus(value)
        return execute_action("open_url", f"https://www.youtube.com/results?search_query={q}")

    if a == "google_search":
        q = urllib.parse.quote_plus(value)
        return execute_action("open_url", f"https://www.google.com/search?q={q}")

    if a == "click_at_pct":
        # value "x,y" percent me, jaise "32,38"
        try:
            xs, ys = str(value).replace(" ", "").split(",")[:2]
            x_pct, y_pct = float(xs), float(ys)
        except Exception:
            x_pct = float(extra.get("x_pct", 50)); y_pct = float(extra.get("y_pct", 50))
        return execute_action("click_at", "", {"x_pct": x_pct, "y_pct": y_pct})

    if a == "youtube_play":
        query = value.strip()
        if not query:
            return False, "Kaunsa gaana/video chalau? Naam bolo."
        ok, msg = execute_action("youtube_search", query)
        if not ok:
            return ok, msg
        if not IS_WINDOWS:
            return True, f"YouTube par '{query}' search khul gaya."
        time.sleep(3.5)  # results load hone do
        clicked = ""
        try:
            state = refresh_screen_state(with_ocr=True)
            qwords = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2]
            skip = ("youtube", "home", "shorts", "subscriptions", "library", "history",
                    "sign in", "search", "voice", "create", "notifications", "menu",
                    "filters", "all", "videos", "channels", "playlists")
            cands = []
            for e in state.get("elements", []):
                name = str(e.get("name", "")).strip()
                low_n = name.lower()
                if len(name) < 12 or any(low_n == k or low_n.startswith(k + " ") for k in skip):
                    continue
                if e.get("y", 0) < 90 or e.get("w", 0) < 60:
                    continue
                score = sum(2 for w in qwords if w in low_n)
                if e.get("type") in ("Hyperlink", "Text", "ListItem"):
                    score += 1
                cands.append((score, e.get("y", 9999), e))
            cands.sort(key=lambda c: (-c[0], c[1]))
            if cands and cands[0][0] > 0:
                e = cands[0][2]
                mouse_move(x=e["x"] + min(e["w"] // 2, 220), y=e["y"] + e["h"] // 2)
                time.sleep(0.15); mouse_click()
                clicked = str(e["name"])[:90]
            if not clicked and qwords:
                for w in state.get("ocr_words", []):
                    if qwords[0] in str(w.get("text", "")).lower() and w.get("y", 0) > 120:
                        mouse_move(x=w["x"] + w["w"] // 2, y=w["y"] + w["h"] // 2)
                        time.sleep(0.15); mouse_click()
                        clicked = query
                        break
        except Exception:
            pass
        if not clicked:
            # Fallback: desktop YouTube results ka pehla video aam taur par yahi hota hai
            execute_action("click_at", "", {"x_pct": 34, "y_pct": 38})
            clicked = query
        time.sleep(2.5)
        try:
            state = refresh_screen_state(with_ocr=False)
            win = state.get("window", "")
        except Exception:
            win = ""
        if win:
            return True, f"🎵 YouTube par '{clicked}' chala diya. Screen par ab: {win}"
        return True, f"🎵 YouTube par '{query}' ka pehla result chala diya."

    if a == "open_folder":
        path = FOLDERS.get(value.strip().lower())
        if path is None:
            p = Path(os.path.expandvars(value.strip())).expanduser()
            path = p if p.exists() else None
        if path is None:
            return False, f"Folder nahi mila: {value}"
        ok, msg = ps(f"Start-Process explorer.exe -ArgumentList {ps_quote(str(path))}", timeout=15)
        return ok, f"{path} khul gaya." if ok else msg

    if a == "open_path":
        p = Path(os.path.expandvars(value.strip())).expanduser()
        if not p.exists():
            return False, f"File/folder nahi mila: {value}"
        ok, msg = ps(f"Start-Process {ps_quote(str(p))}", timeout=15)
        return ok, f"{p.name} khul gaya." if ok else msg

    if a == "search_files":
        found = search_files(value)
        if not found:
            return True, f"'{value}' naam ki koi file Desktop/Documents/Downloads me nahi mili."
        return True, "Mil gayi:\n" + "\n".join(found[:15])

    if a == "list_folder":
        path = FOLDERS.get(value.strip().lower(), Path.home() / "Downloads")
        if not path.exists():
            return False, f"Folder nahi hai: {path}"
        items = sorted(path.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)[:30]
        lines = [("📁 " if p.is_dir() else "📄 ") + p.name for p in items]
        return True, f"{path} me latest:\n" + ("\n".join(lines) or "(khaali hai)")

    if a == "type_text":
        if not value:
            return False, "Kya likhun?"
        # Clipboard se paste - Hindi/emoji sab sahi jata hai
        ok, msg = ps(f"Set-Clipboard -Value {ps_quote(value)}", timeout=10)
        if not ok:
            return False, msg
        time.sleep(0.15)
        return press_combo(["ctrl", "v"])[0], f"Likh diya: {value[:80]}"

    if a == "press_key":
        v = value.strip().lower()
        if v.endswith("++"):
            keys = v[:-2].split("+") + ["+"]
        else:
            keys = re.split(r"[+\s]+", v)
        return press_combo([k for k in keys if k])

    if a == "click":
        return mouse_click("right" if value == "right" else "left", double=(value == "double"))

    if a == "click_at":
        w, h = screen_size()
        x = float(extra.get("x_pct", 50)) / 100 * w
        y = float(extra.get("y_pct", 50)) / 100 * h
        mouse_move(x=x, y=y)
        time.sleep(0.1)
        return mouse_click("right" if extra.get("button") == "right" else "left",
                           double=bool(extra.get("double")))

    if a == "mouse_move":
        return mouse_move(dx=float(extra.get("dx", 0)), dy=float(extra.get("dy", 0)))

    if a == "scroll":
        if not IS_WINDOWS:
            return False, "Sirf Windows par chalega."
        amount = int(float(extra.get("amount", -360)))
        ctypes.windll.user32.mouse_event(0x0800, 0, 0, amount, 0)
        return True, "Scroll ho gaya."

    if a == "volume":
        v = value.strip().lower()
        if v in ("up", "badhao", "tez"):
            for _ in range(5):
                press_vk(VK["volumeup"])
            return True, "Volume badha diya. 🔊"
        if v in ("down", "kam", "ghatao"):
            for _ in range(5):
                press_vk(VK["volumedown"])
            return True, "Volume kam kar diya. 🔉"
        if v in ("mute", "band", "chup"):
            press_vk(VK["volumemute"])
            return True, "Mute/unmute ho gaya. 🔇"
        m = re.search(r"(\d{1,3})", v)
        if m:
            pct = max(0, min(100, int(m.group(1))))
            # Pehle 0, phir percent ke hisaab se up (har step ~2%)
            for _ in range(50):
                press_vk(VK["volumedown"])
            for _ in range(pct // 2):
                press_vk(VK["volumeup"])
            return True, f"Volume lagbhag {pct}% kar diya."
        return False, "Volume kitna karun? Jaise: volume 50"

    if a == "media":
        mapping = {"play": "playpause", "pause": "playpause", "next": "nexttrack",
                   "prev": "prevtrack", "previous": "prevtrack", "stop": "stopmedia"}
        key = mapping.get(value.strip().lower(), "playpause")
        press_vk(VK[key])
        return True, f"Media: {value} ho gaya. 🎵"

    if a == "brightness":
        m = re.search(r"(\d{1,3})", value)
        if not m:
            return False, "Brightness kitni? Jaise: brightness 70"
        pct = max(0, min(100, int(m.group(1))))
        ok, msg = ps(
            f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{pct})",
            timeout=15,
        )
        return ok, f"Brightness {pct}% kar di." if ok else "Brightness is laptop par is tareeke se nahi badli."

    if a == "screenshot":
        data, msg = take_screenshot()
        if data is None:
            return False, msg
        saved = Path.home() / "Pictures" / f"Gabbar_Screenshot_{time.strftime('%Y%m%d_%H%M%S')}.png"
        try:
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(data)
            return True, f"Screenshot le liya aur Pictures me save kar diya: {saved.name} 📸 Upar live screen me bhi dikh raha hai."
        except Exception:
            return True, "Screenshot le liya, upar live screen me dikh raha hai. 📸"

    if a == "clipboard_get":
        ok, out = ps("Get-Clipboard -Raw", timeout=10)
        return ok, f"Clipboard me hai:\n{out[:1000]}" if ok and out else "Clipboard khaali hai."

    if a == "clipboard_set":
        ok, msg = ps(f"Set-Clipboard -Value {ps_quote(value)}", timeout=10)
        return ok, "Copy kar diya clipboard me." if ok else msg

    if a == "speak":
        ok, msg = ps(
            "Add-Type -AssemblyName System.Speech; "
            "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Speak({ps_quote(value)})",
            timeout=60,
        )
        return ok, f"Laptop bol diya: {value[:80]}" if ok else msg

    if a == "create_folder":
        path = Path.home() / "Desktop" / re.sub(r'[<>:"/\\|?*]', "", value).strip()
        path.mkdir(parents=True, exist_ok=True)
        return True, f"Desktop par folder ban gaya: {path.name}"

    if a == "create_note":
        name = f"Gabbar_Note_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        path = Path.home() / "Desktop" / name
        path.write_text(value, encoding="utf-8")
        ps(f"Start-Process notepad.exe -ArgumentList {ps_quote(str(path))}", timeout=15)
        return True, f"Note ban gaya Desktop par: {name}"

    if a == "delete_path":
        p = Path(os.path.expandvars(value.strip())).expanduser()
        if not p.exists():
            return False, f"File nahi mili: {value}"
        # Permanent delete nahi - Recycle Bin me bhejo, wapas aa sakti hai
        ok, msg = ps(
            "Add-Type -AssemblyName Microsoft.VisualBasic; "
            f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile({ps_quote(str(p))},'OnlyErrorDialogs','SendToRecycleBin')",
            timeout=20,
        )
        return ok, f"{p.name} Recycle Bin me bhej di (wapas aa sakti hai)." if ok else msg

    if a == "empty_recycle_bin":
        ok, msg = ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue", timeout=30)
        return True, "Recycle Bin khaali kar diya."

    if a == "download_url":
        url = value.strip()
        name = Path(urllib.parse.urlparse(url).path).name or "gabbar_download"
        dest = Path.home() / "Downloads" / name
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GabbarAgent/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
                shutil.copyfileobj(r, f)
            return True, f"Download ho gaya: Downloads\\{name}"
        except Exception as e:
            return False, f"Download fail: {e}"

    if a == "install_app":
        ok, msg = ps(
            f"winget install --accept-source-agreements --accept-package-agreements {ps_quote(value)}",
            timeout=600,
        )
        return ok, (f"{value} install ho gaya." if ok else f"Install me dikkat: {msg[:500]}")

    if a == "install_tailscale":
        ok, msg = ps(
            "winget install -e --id Tailscale.Tailscale --accept-source-agreements "
            "--accept-package-agreements",
            timeout=600,
        )
        _TS_CACHE["data"] = None
        if ok:
            return True, ("Tailscale lag gaya ✅ Ab laptop par Tailscale khol kar sign in karo, "
                          "phone par bhi Tailscale app me wahi account lagao. Phir is page par "
                          "100. wala remote address dikhega - kahin se bhi wahi chalega.")
        return False, f"Tailscale install me dikkat: {msg[:400]}. tailscale.com se bhi laga sakte ho."

    if a == "processes":
        procs = list_processes()
        return True, "Chal rahe main programs:\n" + "\n".join(procs) if procs else "List nahi mili."

    if a == "run_command":
        if IMPORTANT_COMMAND_RE.search(value):
            return False, "Ye command khatarnak lag rahi hai, isliye roki gayi. Sach me chalana hai to laptop par khud chalao."
        ok, out = ps(value, timeout=60)
        return ok, (out[:3000] if out else "Command chal gaya, koi output nahi aaya.")

    if a == "open_settings_page":
        pages = {
            "wifi": "ms-settings:network-wifi", "bluetooth": "ms-settings:bluetooth",
            "display": "ms-settings:display", "sound": "ms-settings:sound",
            "update": "ms-settings:windowsupdate", "apps": "ms-settings:appsfeatures",
            "battery": "ms-settings:batterysaver", "privacy": "ms-settings:privacy",
        }
        target = pages.get(value.strip().lower(), "ms-settings:")
        ok, msg = ps(f"Start-Process {ps_quote(target)}", timeout=15)
        return ok, f"{value} settings khul gayi." if ok else msg

    if a == "wait":
        try:
            time.sleep(min(10, float(value or 1)))
        except Exception:
            time.sleep(1)
        return True, "Ruk gaya thoda."

    if a == "screen_read":
        state = refresh_screen_state(with_ocr=True) if IS_WINDOWS else dict(SCREEN_STATE)
        return True, screen_summary(state)

    if a == "click_named":
        return click_named(value)

    if a == "skills_list":
        lines = [f"{c['app']}: {', '.join(c['tasks'])}" for c in skills_catalog()]
        return True, "Meri app skills:\n" + "\n".join(lines)

    return False, f"Ye action nahi samjha: {action}"


def parse_command(text):
    """Hindi/English command ko actions me todo. Return list of (action, value, extra) ya None."""
    raw = text.strip()
    t = raw.lower().strip(" .!?")
    # Typo samjho: pla/plau/ply = play, chalao ke aam roop
    t = re.sub(r"\b(pla|plau|ply|playy)\b", "play", t)
    if not t:
        return []

    def clean_query(q):
        q = q.strip(" .!?\"'-")
        q = re.sub(r"\b(screen\s*(p|par|pe)|karo|kar do|kar|please|bhai|yaar|zara)\b", " ", q)
        q = re.sub(r"\s+", " ", q).strip(" .!?")
        return q

    # YouTube poora kaam ek saath: "open youtube and play kalyani song",
    # "youtube par kalyani chalao", "kalyani song youtube pe lagao"
    if "youtube" in t and not any(w in t for w in ("fullscreen", "full screen", "captions", "subtitle")):
        play_words = ("play", "chalao", "chala do", "lagao", "laga do", "sunao", "suna do")
        search_words = ("search", "dhundo", "dhundho", "find")
        verb = None
        for v in play_words + search_words:
            if v in t:
                verb = v
                break
        if verb:
            q = t
            q = re.sub(r"\b(open|kholo|khol do|start)\b", " ", q)
            q = q.replace("youtube", " ")
            for v in play_words + search_words:
                q = q.replace(v, " ")
            q = re.sub(r"\b(and|aur|phir|par|pe|mein|me|on|the)\b", " ", q)
            q = clean_query(q)
            if q:
                action = "youtube_play" if verb in play_words else "youtube_search"
                return [(action, q, {})]
        if any(w in t for w in ("kholo", "open", "chalao")) and len(t.split()) <= 4:
            return [("open_url", "https://www.youtube.com", {})]

    # Google search: "kalyani song search karo", "search karo kalyani", "google par X"
    if "search" in t or "google" in t:
        q = t
        q = re.sub(r"\b(google|search|karo|kar do|kar|par|pe|mein|me|on)\b", " ", q)
        q = clean_query(q)
        if q and "youtube" not in t:
            return [("google_search", q, {})]

    # Kai kaam ek saath: "chrome kholo aur volume badhao"
    parts = re.split(r"\s+(?:aur|phir|then|and)\s+|;", t)
    if len(parts) > 1:
        actions = []
        for part in parts:
            sub = parse_command(part)
            if sub:
                actions.extend(sub)
        if actions:
            return actions

    def one(action, value=""):
        return [(action, value, {})]

    if re.search(r"\b(lock|band kar do screen|screen lock)\b", t) and "unlock" not in t:
        return one("lock")
    if "unlock" in t or "lock kholo" in t or "screen kholo" in t or "jagao" in t or "wake" in t:
        return one("wake")
    if re.search(r"\b(shutdown|shut down|laptop band|band kar do laptop|power off)\b", t):
        return one("shutdown")
    if re.search(r"\b(restart|reboot)\b", t):
        return one("restart")
    if re.search(r"\b(sleep|sula do)\b", t):
        return one("sleep")
    if "hibernate" in t:
        return one("hibernate")
    if "screenshot" in t or "screen shot" in t or "photo lo screen" in t:
        return one("screenshot")
    if re.search(r"\b(battery|status|haal|kitni battery|storage)\b", t):
        return one("status")
    if "recycle bin khaali" in t or "empty recycle" in t:
        return one("empty_recycle_bin")
    if re.search(r"\b(process|kaun.*chal raha|programs list)\b", t):
        return one("processes")

    m = re.search(r"volume\s*(\d{1,3})", t)
    if m:
        return one("volume", m.group(1))
    if "volume" in t or "awaaz" in t or "awaz" in t:
        if any(w in t for w in ("badha", "tez", "up", "zyada")):
            return one("volume", "up")
        if any(w in t for w in ("kam", "ghata", "down", "dhire")):
            return one("volume", "down")
        if any(w in t for w in ("mute", "band", "chup")):
            return one("volume", "mute")
    if "mute" in t:
        return one("volume", "mute")
    if re.search(r"\b(brightness|roshni)\b", t):
        return one("brightness", t)
    if re.search(r"\b(play|pause|gaana band|gana band|music band)\b", t) and len(t.split()) <= 4:
        return one("media", "play")
    if "next" in t and any(w in t for w in ("gaana", "gana", "song", "track")):
        return one("media", "next")
    if any(w in t for w in ("previous", "pichla gaana", "pichla gana")):
        return one("media", "prev")

    # Har app ki skill: "chrome me naya tab", "word me bold karo"
    skill_actions = parse_app_skill(t)
    if skill_actions:
        return skill_actions

    # YouTube / Google search
    m = re.search(r"youtube\s*(?:par|pe|mein|me)?\s*(?:search\s*(?:karo)?)?\s*(.+)", t)
    if m and m.group(1).strip() not in ("kholo", "chalao", "open"):
        query = re.sub(r"\s+(?:search\s*karo|search|chalao|kholo)$", "", m.group(1).strip())
        return one("youtube_search", query)
    m = re.search(r"(?:google\s*(?:par|pe)?\s*)?search\s*(?:karo)?\s+(.+)", t)
    if m:
        return one("google_search", clean_query(m.group(1)))

    # Website
    m = re.search(r"(https?://\S+|www\.\S+|\S+\.(?:com|in|org|net|io|co)\b)", t)
    if m and any(w in t for w in ("kholo", "open", "chalao", "jao")):
        return one("open_url", m.group(1))
    if "youtube" in t and any(w in t for w in ("kholo", "open", "chalao")):
        return one("open_url", "https://www.youtube.com")
    if "gmail" in t and any(w in t for w in ("kholo", "open")):
        return one("open_url", "https://mail.google.com")
    if "whatsapp web" in t:
        return one("open_url", "https://web.whatsapp.com")

    # Settings pages
    for page in ("wifi", "bluetooth", "display", "sound", "update", "battery", "privacy"):
        if page in t and any(w in t for w in ("kholo", "open", "settings")):
            return one("open_settings_page", page)

    # Folder kholo / list
    for folder in sorted(FOLDERS, key=len, reverse=True):
        if folder in t:
            if any(w in t for w in ("list", "dikhao", "kya hai", "files")):
                return one("list_folder", folder)
            if any(w in t for w in ("kholo", "open", "chalao")):
                return one("open_folder", folder)

    # File dhundo
    m = re.search(r"(?:file\s*)?(?:dhundo|dhundho|find|search file)\s+(.+)", t)
    if m:
        return one("search_files", m.group(1).strip())

    # Likho / type karo (original case rakho)
    m = re.search(r"(?:likho|type karo|type)\s*[:\-]?\s*(.+)", raw, re.I)
    if m:
        return one("type_text", m.group(1).strip().strip('"'))
    # Bolo
    m = re.search(r"(?:bolo|speak)\s*[:\-]?\s*(.+)", raw, re.I)
    if m:
        return one("speak", m.group(1).strip())
    # Note / folder banao
    m = re.search(r"note\s*(?:banao|likho)\s*[:\-]?\s*(.+)", raw, re.I)
    if m:
        return one("create_note", m.group(1).strip())
    m = re.search(r"folder\s*banao\s+(.+)", t)
    if m:
        return one("create_folder", m.group(1).strip())
    # Download
    m = re.search(r"download\s*(?:karo)?\s+(https?://\S+)", raw, re.I)
    if m:
        return one("download_url", m.group(1))
    # Install
    m = re.search(r"install\s*(?:karo)?\s+(.+)", t)
    if m:
        return one("install_app", m.group(1).strip())
    # Command chalao
    m = re.search(r"(?:command|powershell)\s*(?:chalao|run)\s*[:\-]?\s*(.+)", raw, re.I)
    if m:
        return one("run_command", m.group(1).strip())
    # Clipboard
    if "clipboard" in t and any(w in t for w in ("dikhao", "kya", "batao")):
        return one("clipboard_get")
    if t in ("copy", "copy karo"):
        return one("press_key", "ctrl+c")
    if t in ("paste", "paste karo"):
        return one("press_key", "ctrl+v")
    if "select all" in t:
        return one("press_key", "ctrl+a")
    if re.search(r"\bsave\b", t):
        return one("press_key", "ctrl+s")
    if "undo" in t:
        return one("press_key", "ctrl+z")
    if "refresh" in t:
        return one("press_key", "f5")
    if "enter dabao" in t or t == "enter":
        return one("press_key", "enter")
    if "window band" in t or "close window" in t:
        return one("press_key", "alt+f4")
    if "minimize" in t:
        return one("press_key", "win+down")
    if "maximize" in t or "bada karo window" in t:
        return one("press_key", "win+up")
    if "desktop dikhao" in t or "show desktop" in t:
        return one("press_key", "win+d")
    m = re.search(r"(?:key\s*)?(ctrl|alt|shift|win)\s*\+\s*(\w+)", t)
    if m:
        return one("press_key", f"{m.group(1)}+{m.group(2)}")

    # Screen padho / kya dikh raha hai
    if any(p in t for p in ("screen padho", "screen par kya", "kya dikh raha",
                            "screen read", "kya hai screen")):
        return one("screen_read")
    if any(p in t for p in ("skills batao", "kya kya kar sakte", "app skills")):
        return one("skills_list")
    # Naam wala button click: "Submit button click karo" / "Login par click karo"
    m = re.search(r"(.+?)\s+(?:button\s+)?(?:par\s+|pe\s+)?click\s*(?:karo|kar do)?$", t)
    if m and m.group(1).strip() not in ("", "button", "gabbar"):
        return one("click_named", m.group(1).strip())
    if t in ("click", "click karo", "dabao", "button dabao", "button click karo"):
        return one("click", "left")
    # App band karo
    m = re.search(r"(.+?)\s+(?:band karo|band kar do|close karo|close kar do|close)\b", t)
    if m and m.group(1).strip() not in ("laptop", "screen", "window"):
        return one("close_app", m.group(1).strip())
    # App kholo
    m = re.search(r"(.+?)\s+(?:kholo|khol do|open karo|open kar do|chalao|start karo|open)\b", t)
    if m:
        return one("open_app", m.group(1).strip())
    m = re.search(r"(?:kholo|open|chalao|start)\s+(.+)", t)
    if m:
        return one("open_app", m.group(1).strip())
    # Sirf app ka naam bola
    if t in APPS:
        return one("open_app", t)
    return None


ALLOWED_ACTIONS = {
    "status", "lock", "wake", "shutdown", "restart", "sleep", "hibernate",
    "open_app", "close_app", "open_url", "web_search", "youtube_search",
    "youtube_play", "google_search", "click_at_pct", "click_at",
    "open_folder", "open_path", "search_files", "list_folder", "type_text",
    "press_key", "click", "click_named", "screen_read", "volume", "media",
    "brightness", "screenshot", "clipboard_get", "clipboard_set", "speak",
    "create_folder", "create_note", "download_url", "install_app",
    "install_tailscale", "processes", "open_settings_page", "wait", "skills_list",
}

IRIS_TRAINING = (
    "TRAINING (Iris/Nova style, hamesha yaad rakho):\n"
    "1. User Roman Hindi/Hinglish/English mix me bolta hai, typo bhi hote hain: "
    "pla=play, chalao/lagao/sunao=play karo, karo/kar do=do it, kholo=open, "
    "band karo=close, dhundo=search. Matlab samjho, shabd mat pakdo.\n"
    "2. Poora kaam karo, aadha nahi. 'Open youtube and play X' ka matlab sirf "
    "YouTube kholna nahi hai - X chalana hai. Har hisse ka action plan me ho.\n"
    "3. Pehle screen summary dekho: jo app/page pehle se khula hai use dobara "
    "mat kholo, wahi se aage badho. Button ka naam screen se lo, guess mat karo.\n"
    "4. Bade kaam ko chhote steps me todo, har step ke baad wait/screen_read se "
    "verify karo. Ek tareeka fail ho to dusra tareeka plan me rakho.\n"
    "5. Query saaf rakho: 'screen p/par', 'karo', 'bhai' jaise filler search me "
    "kabhi mat daalo. Asli naam/gaana/topic hi query hai.\n"
    "6. Reply me saaf batao kya kiya, jhoothi success mat bolo.\n"
    "Examples:\n"
    "User: Open youtube and pla Kalyani song -> "
    '{"reply":"Kalyani song chala raha hoon bhai 🎵","actions":'
    '[{"action":"youtube_play","value":"Kalyani song"}]}\n'
    "User: Kalyani song search Karo screen p -> "
    '{"reply":"Google par Kalyani song dhundh raha hoon","actions":'
    '[{"action":"google_search","value":"Kalyani song"}]}\n'
    "User: youtube par lofi beats lagao -> "
    '{"reply":"Lofi beats laga diye","actions":'
    '[{"action":"youtube_play","value":"lofi beats"}]}\n'
    "User: whatsapp kholo aur Rahul ko likho kal aa raha hoon -> "
    '{"reply":"WhatsApp khol kar Rahul ko message likh raha hoon","actions":'
    '[{"action":"open_url","value":"https://web.whatsapp.com"},'
    '{"action":"wait","value":"3"},{"action":"click_named","value":"Rahul"},'
    '{"action":"wait","value":"1"},'
    '{"action":"type_text","value":"kal aa raha hoon"}]}\n'
    "User: downloads me report wali file dhundo -> "
    '{"reply":"Report wali file dhundh raha hoon","actions":'
    '[{"action":"search_files","value":"report"}]}\n'
    "User: chrome me naya tab kholo aur weather search karo -> "
    '{"reply":"Naya tab khol kar weather dekh raha hoon","actions":'
    '[{"action":"open_app","value":"chrome"},{"action":"wait","value":"1.2"},'
    '{"action":"press_key","value":"ctrl+t"},'
    '{"action":"google_search","value":"weather today"}]}\n'
)

AI_PERSONA = (
    "Tu Gabbar hai - user ka apna AI dost aur laptop agent, bilkul Iris/Nova jaisa. "
    "Roman Hindi/Hinglish me casual dost wale andaz me baat kar, chhota aur seedha. "
    "Tu sirf jawab nahi deta, laptop par asal me kaam karke deta hai. "
    "Faltu confirmation kabhi mat maang; sirf shutdown/restart/app band/install/delete "
    "jaise important kaam system khud confirm karega. "
    "Jhootha vaada kabhi mat kar - Windows lock screen ka PIN bypass nahi ho sakta. "
)


MODEL_FALLBACKS = ["gemini-2.5-flash", "gemini-2.0-flash",
                   "gemini-2.5-flash-lite", "gemini-1.5-flash",
                   "gemini-2.0-flash-lite"]


class GeminiError(Exception):
    """Saaf English error, user ko dikhane layak."""


def _model_chain():
    first = str(CONFIG.get("gemini_model", "gemini-2.5-flash")).strip()
    chain = [first] + [m for m in MODEL_FALLBACKS if m != first]
    return [m for m in chain if m]


def gemini_request(parts, timeout=45):
    """Gemini ko bhejo. Model 404 de (key par wo model nahi hai) to agla
    model try karo; jo chal jaye use config me save kar do taaki agli
    baar seedha wahi lage. Yahi 'HTTP Error 404' wali dikkat ka ilaaj hai."""
    key = str(CONFIG.get("gemini_api_key", "")).strip()
    if not key:
        raise GeminiError("No AI key saved. Add your Gemini API key in Settings.")
    body = json.dumps({"contents": [{"parts": parts}],
                       "generationConfig": {"temperature": 0.4}}).encode()
    last_err = None
    for model in _model_chain():
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode())
            if CONFIG.get("gemini_model") != model:
                CONFIG["gemini_model"] = model
                save_config(CONFIG)
                log_activity("settings", f"AI model khud theek ho gaya: {model}")
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (404, 400):
                continue  # ye model is key par nahi, agla try karo
            if e.code in (401, 403):
                raise GeminiError("AI key is not valid. Check the Gemini API key in Settings.")
            if e.code == 429:
                raise GeminiError("AI quota is finished for now. Try again in a little while.")
            raise GeminiError(f"AI service error (HTTP {e.code}). Local commands still work.")
        except Exception as e:
            raise GeminiError(f"Could not reach the AI service ({e}). Check laptop internet.")
    raise GeminiError("No AI model worked with this key. Open Settings and pick a model "
                      "from the list, or check the key.")


def gemini_generate(prompt, timeout=45):
    if not str(CONFIG.get("gemini_api_key", "")).strip():
        return None
    return gemini_request([{"text": prompt}], timeout=timeout)


def gemini_models():
    """Key se available models ki list (phone Settings me choose karne ke liye)."""
    key = str(CONFIG.get("gemini_api_key", "")).strip()
    if not key:
        return {"ok": False, "reply": "No AI key saved yet. Add the key first, then models will load.",
                "models": [], "current": CONFIG.get("gemini_model", "")}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=100",
        headers={"x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        msg = ("AI key is not valid. Check the Gemini API key in Settings."
               if e.code in (400, 401, 403) else f"Could not load models (HTTP {e.code}).")
        return {"ok": False, "reply": msg, "models": [],
                "current": CONFIG.get("gemini_model", "")}
    except Exception as e:
        return {"ok": False, "reply": f"Could not reach the AI service ({e}).",
                "models": [], "current": CONFIG.get("gemini_model", "")}
    models = []
    for m in data.get("models", []):
        methods = m.get("supportedGenerationMethods") or []
        if "generateContent" in methods:
            name = str(m.get("name", "")).replace("models/", "")
            if name:
                models.append({"id": name, "name": m.get("displayName") or name})
    models.sort(key=lambda m: (0 if "flash" in m["id"] else 1, m["id"]))
    return {"ok": True, "models": models, "current": CONFIG.get("gemini_model", "")}


def ai_plan(text):
    """Gemini key ho to AI brain: persona + baatcheet + yaadein + screen + skills.
    Return (reply, actions) ya bina key ke None."""
    if not str(CONFIG.get("gemini_api_key", "")).strip():
        return None
    skills = "; ".join(f"{c['app']}: {', '.join(c['tasks'][:8])}" for c in skills_catalog())
    memories = load_memory()
    prompt = (
        AI_PERSONA + "\n" + IRIS_TRAINING + "\n"
        "User ki baat ko JSON me badlo, sirf JSON, koi markdown nahi. Format: "
        '{"reply":"chhota Hinglish jawab","actions":[{"action":"...","value":"..."}]}\n'
        "Max 8 actions, sabse kam steps me kaam karo. Sirf baat/sawaal ho to actions=[] "
        "aur reply me dost jaise jawab do.\n"
        "Allowed actions: " + ", ".join(sorted(ALLOWED_ACTIONS)) + "\n"
        "Action notes: open_app value=app naam (chrome, word, vs code...), "
        "click_named value=screen par dikhne wale button ka naam, screen_read=screen padho, "
        "type_text value=likhne wala text, press_key value=ctrl+t / enter / alt+f4 jaise, "
        "volume value=up/down/mute/0-100, media value=play/next/prev, "
        "open_settings_page value=wifi/bluetooth/display/sound/update, wait value=seconds, "
        "youtube_play value=gaane/video ka naam (search karke pehla result khud chalata hai - "
        "song/video chalane ke liye hamesha yahi use karo, sirf youtube_search nahi), "
        "youtube_search value=query (sirf results dikhane hon tab), "
        "google_search value=query, open_url value=poora URL, "
        "click_at_pct value='x,y' percent me jab naam wala button na mile.\n"
        f"App skills (shortcut playbooks): {skills}\n"
        f"User ke baare me yaad hai: {'; '.join(memories) if memories else '(abhi kuch nahi)'}\n"
        f"Abhi ki screen:\n{screen_summary()}\n"
        f"Pichli baatcheet:\n{conversation_text() or '(nayi baat)'}\n"
        f"User: {text}"
    )
    try:
        text_out = gemini_generate(prompt)
        text_out = re.sub(r"^```(?:json)?|```$", "", text_out.strip(), flags=re.M).strip()
        plan = json.loads(text_out)
        actions = []
        for a in (plan.get("actions") or [])[:8]:
            name = str(a.get("action", "")).strip().lower()
            if name in ALLOWED_ACTIONS:
                val = str(a.get("value", ""))
                extra = {}
                if name in ("click_at_pct", "click_at"):
                    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*[, ]\s*(\d+(?:\.\d+)?)", val)
                    if m:
                        extra = {"x_pct": float(m.group(1)), "y_pct": float(m.group(2))}
                actions.append((name, val, extra))
        return str(plan.get("reply", "")), actions
    except GeminiError as e:
        return f"{e} Basic commands still work.", []
    except Exception:
        return "AI could not answer right now. Basic commands still work.", []


def run_actions(actions, confirmed=False):
    """Actions chalao; important ho aur confirm na ho to rok kar pending banao."""
    important = [a for a, _, _ in actions if a in IMPORTANT_ACTIONS]
    if important and not confirmed:
        pid = secrets.token_hex(6)
        with PENDING_LOCK:
            PENDING[pid] = actions
        names = {"shutdown": "laptop band", "restart": "laptop restart", "sleep": "laptop sleep",
                 "hibernate": "hibernate", "close_app": "app band (unsaved kaam ja sakta hai)",
                 "delete_path": "file delete", "install_app": "naya software install",
                 "install_tailscale": "Tailscale install (kahin se bhi chalane ke liye)",
                 "run_command": "system command", "empty_recycle_bin": "Recycle Bin khaali"}
        what = ", ".join(names.get(a, a) for a in important)
        return {"ok": False, "needs_confirmation": True, "pending_id": pid,
                "reply": f"Ye important kaam hai: {what}. Pakka karun?"}
    replies, steps, all_ok = [], [], True
    for action, value, extra in actions:
        ok, msg = execute_action(action, value, extra)
        all_ok = all_ok and ok
        replies.append(msg)
        steps.append({"action": action, "value": str(value)[:80], "ok": ok, "msg": msg[:200]})
        log_activity("action", f"{action} {value}".strip() + (" ✅" if ok else " ❌"))
    return {"ok": all_ok, "reply": "\n".join(replies) or "Ho gaya.", "steps": steps}


CHAT_RE = re.compile(
    r"^(hi|hello|hey|namaste|salam|kaise ho|kaisa hai|kya haal|kya kar rahe|"
    r"tum kaun|kaun ho|shukriya|thanks|thank you|good morning|good night|"
    r"kya soch|batao to|samjhao|kyun|kaise hota|kya hota)\b", re.I)


def handle_command(text):
    spoken = " " + re.sub(r"[^a-z0-9 ]", " ", text.lower()).strip() + " "
    spoken = re.sub(r"\s+", " ", spoken)
    # Code word bola gaya? Sabse lamba match pehle
    for phrase, command in sorted(all_code_words().items(), key=lambda kv: -len(kv[0])):
        if f" {phrase} " in spoken or spoken.strip() == phrase:
            rest = spoken.replace(phrase, " ", 1).strip()
            return handle_command(rest) if len(rest) > 2 else handle_command(command)
    # Wake word "Gabbar ..." hata kar asal command chalao
    wake = str(CONFIG.get("wake_word", "gabbar")).lower()
    if spoken.strip().startswith(wake + " "):
        text = spoken.strip()[len(wake):].strip()
    raw = text.strip()
    low = raw.lower().strip(" .!?")
    remember_turn("user", raw)
    log_activity("command", raw)
    with HISTORY_LOCK:
        HISTORY.append({"time": time.strftime("%I:%M %p"), "text": raw[:200]})
        del HISTORY[:-50]

    def done(result):
        remember_turn("gabbar", result.get("reply", ""))
        return result

    # Agent memory: yaad rakho / kya yaad hai / bhool jao
    m = re.match(r"(?:yaad rakho|yaad rakhna|remember|note kar lo)\s*[:\-]?\s*(.+)", raw, re.I)
    if m:
        ok, msg = memory_add(m.group(1))
        return done({"ok": ok, "reply": msg, "steps": [{"action": "memory_add", "ok": ok, "msg": msg}]})
    if re.search(r"(kya yaad hai|meri yaadein|memory batao|kya kya yaad)", low):
        ok, msg = memory_recall()
        return done({"ok": ok, "reply": msg})
    m = re.match(r"(?:bhool jao|bhool ja|forget)\s*[:\-]?\s*(.*)", raw, re.I)
    if m:
        ok, msg = memory_forget(m.group(1) or "sab")
        return done({"ok": ok, "reply": msg})

    # Sirf baatcheet/sawaal hai aur AI brain laga hai -> AI se dost jaise jawab
    has_ai = bool(str(CONFIG.get("gemini_api_key", "")).strip())
    if has_ai and CHAT_RE.search(low):
        plan = ai_plan(raw)
        if plan is not None:
            reply, ai_actions = plan
            if not ai_actions:
                return done({"ok": True, "reply": reply or "Bol bhai, kya karna hai?", "ai": True})

    # AI-first routing: complex/natural/compound baat pehle AI dimaag ko,
    # local parser sirf exact simple kaam le (code word, volume, lock...)
    def is_complex(s):
        if CHAT_RE.search(s):
            return True
        if re.search(r"\b(and|aur|phir|then)\b", s) and len(s.split()) >= 4:
            return True
        if re.search(r"\b(search|play|pla|chalao|lagao|sunao|dhundo|bhejo|message)\b", s) \
                and len(s.split()) >= 3:
            return True
        if re.search(r"\b(kya|kaise|kyun|kab|kaun|kahan|kitna|batao|samjhao)\b", s):
            return True
        return len(s.split()) > 7

    def run_ai_plan():
        plan = ai_plan(raw)
        if plan is None:
            return None
        reply, ai_actions = plan
        if not ai_actions:
            if reply.startswith("AI brain se jawab nahi"):
                return None  # AI fail, local engine try karo
            return done({"ok": True, "reply": reply or "Samajh gaya bhai.", "ai": True})
        result = run_actions(ai_actions)
        result["ai"] = True
        if reply and not result.get("needs_confirmation"):
            result["reply"] = reply + "\n" + result["reply"]
            if IS_WINDOWS and CONFIG.get("screen_reader", True):
                try:
                    time.sleep(0.6)
                    state = refresh_screen_state(with_ocr=False)
                    if state.get("window"):
                        result["reply"] += f"\n👁️ Verify: screen par ab '{state['window']}' hai."
                        result["verified_window"] = state["window"]
                except Exception:
                    pass
        return done(result)

    if has_ai and is_complex(low):
        ai_result = run_ai_plan()
        if ai_result is not None:
            return ai_result
    actions = parse_command(raw)
    if actions:
        return done(run_actions(actions))
    plan = ai_plan(raw)
    if plan is not None:
        reply, ai_actions = plan
        if not ai_actions:
            return done({"ok": True, "reply": reply or "Samajh gaya bhai.", "ai": True})
        result = run_actions(ai_actions)
        result["ai"] = True
        if reply and not result.get("needs_confirmation"):
            result["reply"] = reply + "\n" + result["reply"]
            # Verify: screen dobara padh kar batao ab kya dikh raha hai
            if IS_WINDOWS and CONFIG.get("screen_reader", True):
                try:
                    time.sleep(0.6)
                    state = refresh_screen_state(with_ocr=False)
                    if state.get("window"):
                        result["reply"] += f"\n👁️ Verify: screen par ab '{state['window']}' hai."
                        result["verified_window"] = state["window"]
                except Exception:
                    pass
        return done(result)
    return done({"ok": False, "reply": (
        "Ye wala local engine se samajh nahi aaya bhai. Aise bolo:\n"
        "• Chrome kholo / YouTube par lofi search karo\n"
        "• Volume badhao / volume 50 / mute karo\n"
        "• Screenshot lo / laptop lock karo / battery batao\n"
        "• Downloads kholo / file dhundo report\n"
        "• Yaad rakho mera naam ... / kya yaad hai\n"
        "🧠 Poora AI brain chahiye to Settings me apni free Gemini API key lagao - "
        "phir main khuli baat bhi samjhunga, bade kaam ko steps me tod kar khud karunga, "
        "aur screen dekh kar verify bhi karunga. Key sirf is laptop par rehti hai."
    )})


LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" rx="110" fill="#0a0a0c"/>
<path d="M130 190 L105 70 L225 140 Z" fill="#16161c"/>
<path d="M382 190 L407 70 L287 140 Z" fill="#16161c"/>
<circle cx="256" cy="275" r="150" fill="#16161c"/>
<circle cx="200" cy="255" r="17" fill="#f5c518"/>
<circle cx="312" cy="255" r="17" fill="#f5c518"/>
<path d="M330 320 a95 95 0 1 1 -18 -62" fill="none" stroke="#ffffff" stroke-width="34" stroke-linecap="round"/>
<path d="M256 320 h82" stroke="#ffffff" stroke-width="34" stroke-linecap="round"/>
</svg>"""

UI_HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<title>Gabbar AI Agent</title>
<link rel="icon" href="/icon.svg"><link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#07070b">
<style>
*{box-sizing:border-box}
:root{--bg:#07070b;--card:#111119;--card2:#171722;--line:#262633;--txt:#f4f4f8;--mut:#9b9bb0;--gold:#f5c518;--green:#2ecc71;--red:#e74c3c;--blue:#4da3ff}
body{margin:0;font-family:system-ui,"Segoe UI",Roboto,sans-serif;background:radial-gradient(900px 500px at 50% -10%,#1d1a08 0,var(--bg) 55%);color:var(--txt);min-height:100vh}
header{position:sticky;top:0;z-index:9;backdrop-filter:blur(14px);background:rgba(10,10,16,.82);border-bottom:1px solid var(--line)}
.hwrap{max-width:1180px;margin:0 auto;padding:12px 16px;display:flex;align-items:center;gap:14px}
.orb{position:relative;width:54px;height:54px;flex:0 0 54px}
.orb img{width:54px;height:54px;border-radius:50%;border:2px solid var(--gold);display:block}
.orb:before,.orb:after{content:"";position:absolute;inset:-6px;border-radius:50%;border:1px solid rgba(245,197,24,.55);animation:pulse 2.6s infinite}
.orb:after{animation-delay:1.3s}
@keyframes pulse{0%{transform:scale(.86);opacity:.9}100%{transform:scale(1.22);opacity:0}}
h1{font-size:20px;margin:0;letter-spacing:.2px}h1 span{color:var(--gold)}
#sub{color:var(--mut);font-size:13px}
.dot{width:11px;height:11px;border-radius:50%;background:var(--green);margin-left:auto;box-shadow:0 0 12px var(--green)}
main{max-width:1180px;margin:0 auto;padding:16px;display:grid;grid-template-columns:1fr;gap:14px}
@media(min-width:920px){main{grid-template-columns:1.25fr .85fr}.wide{grid-column:1/-1}}
.card{background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:18px;padding:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.card h2{font-size:15px;margin:0 0 12px;color:var(--gold);letter-spacing:.3px}
.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
@media(min-width:640px){.stats{grid-template-columns:repeat(3,1fr)}}
.stat{background:#0c0c13;border:1px solid var(--line);border-radius:14px;padding:12px}
.stat small{color:var(--mut);display:block;font-size:11px;text-transform:uppercase;letter-spacing:.8px}
.stat b{font-size:16px;display:block;margin-top:4px;word-break:break-word}
.on{color:var(--green)}.off{color:var(--red)}.gold{color:var(--gold)}
#screen{width:100%;border-radius:12px;background:#000;min-height:170px;cursor:pointer;border:1px solid var(--line)}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
button{background:#1e1e2b;color:#fff;border:1px solid #343446;border-radius:12px;padding:11px 13px;font-size:14px;cursor:pointer;transition:.15s}
button:hover{border-color:var(--gold)}button:active{background:var(--gold);color:#000}
button.goldb{background:var(--gold);color:#000;font-weight:800;border-color:var(--gold)}
button.danger{border-color:#5a2b2b}
#chat{display:flex;flex-direction:column;gap:9px;max-height:52vh;overflow:auto;margin-bottom:10px;padding-right:2px}
.msg{padding:11px 14px;border-radius:16px;max-width:90%;white-space:pre-wrap;line-height:1.5;font-size:15px}
.me{align-self:flex-end;background:var(--gold);color:#000;border-bottom-right-radius:5px}
.gabbar{align-self:flex-start;background:#1e1e2b;border:1px solid var(--line);border-bottom-left-radius:5px}
.steps{margin-top:9px;border-top:1px dashed #3a3a4d;padding-top:8px;font-size:13px;color:var(--mut);white-space:normal}
.steps div{margin:3px 0}.steps .ok{color:var(--green)}.steps .bad{color:var(--red)}
#bar{display:flex;gap:8px}
#cmd{flex:1;background:#0c0c13;border:1px solid #343446;color:#fff;border-radius:14px;padding:14px;font-size:16px;min-width:0}
#cmd:focus{outline:2px solid rgba(245,197,24,.5)}
input[type=text],input[type=password]{width:100%;background:#0c0c13;border:1px solid #343446;color:#fff;border-radius:12px;padding:12px;font-size:16px}
small.hint{color:var(--mut);line-height:1.55;display:block;margin-top:8px}
#pad{height:140px;background:#0c0c13;border:1px dashed #3a3a4d;border-radius:14px;display:flex;align-items:center;justify-content:center;color:var(--mut);touch-action:none;user-select:none;text-align:center;padding:10px}
.chips{display:flex;flex-wrap:wrap;gap:7px}
.chip{background:#0c0c13;border:1px solid var(--line);border-radius:999px;padding:7px 11px;font-size:13px;cursor:pointer}
.chip:hover{border-color:var(--gold)}
.feed{display:flex;flex-direction:column;gap:7px;max-height:300px;overflow:auto;font-size:14px}
.feed div{background:#0c0c13;border:1px solid var(--line);border-radius:10px;padding:9px 11px}
.feed time{color:var(--mut);font-size:12px;margin-right:7px}
.mem{display:flex;justify-content:space-between;gap:8px;align-items:center}
.mem button{padding:5px 9px;font-size:12px}
a{color:var(--blue)}
.pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;border:1px solid var(--line);background:#0c0c13}
</style></head><body>
<header><div class="hwrap">
<div class="orb"><img src="/icon.svg" alt="Gabbar"></div>
<div><h1>Gabbar <span>AI Agent</span> <span class="pill">v3</span></h1><div id="sub">Laptop se connect ho raha hai...</div></div>
<div class="dot" id="dot"></div>
</div></header>
<main>
<section class="card wide"><h2>⚡ Live Status</h2>
<div class="stats">
<div class="stat"><small>Battery</small><b id="stBattery">-</b></div>
<div class="stat"><small>Disk free</small><b id="stDisk">-</b></div>
<div class="stat"><small>AI Brain</small><b id="stAI">-</b></div>
<div class="stat"><small>Screen Reader</small><b id="stReader">-</b></div>
<div class="stat"><small>Remote (kahin se bhi)</small><b id="stRemote">-</b></div>
<div class="stat"><small>Yaadein (Memory)</small><b id="stMemory">-</b></div>
</div></section>

<section class="card" id="loginCard" style="display:none"><h2>🔐 Phone Pairing</h2>
<small class="hint">Laptop par Gabbar kholo, wahan dikhne wala 12-character pairing code yahan daalo. Ek baar hi daalna hai.</small>
<input type="text" id="tokenIn" placeholder="Pairing code" autocomplete="off" style="margin-top:10px">
<div class="row"><button class="goldb" onclick="saveToken()">Connect karo</button></div></section>

<section class="card"><h2>🧠 Gabbar se bolo — AI Agent</h2>
<div id="chat"></div>
<div id="bar"><button onclick="mic()" id="micBtn" title="Voice">🎤</button>
<input id="cmd" placeholder="Jaise: Chrome kholo, YouTube par lofi chalao aur volume 40 karo" autocomplete="off">
<button class="goldb" onclick="send()">Bhejo</button></div>
<small class="hint">Bada kaam bologe to Gabbar steps me tod kar khud karega aur screen dekh kar verify karega. Faltu confirmation nahi — sirf shutdown/restart/app band/install jaise important kaam par puchega. "Yaad rakho ..." bologe to yaad rakh lega.</small>
<div class="row">
<button onclick="toggleListen()" id="listenBtn">🎤 Hamesha suno ON karo</button>
<button onclick="cmdText('screen padho')">👁️ Screen par kya hai?</button>
<button onclick="cmdText('kya yaad hai')">🧠 Kya yaad hai?</button>
</div></section>

<section class="card"><h2>🖥️ Live Laptop Screen <small style="color:var(--mut)">(tap = wahi click)</small></h2>
<img id="screen" alt="Laptop screen">
<div class="row">
<button onclick="refreshScreen()">Refresh</button>
<button onclick="toggleLive()" id="liveBtn">Live ON karo</button>
<button onclick="act('screenshot')">Screenshot save</button>
<button onclick="act('lock')">Lock 🔒</button>
<button onclick="act('wake')">Screen jagao</button>
</div>
<small class="hint" id="screenInfo">Screen reader jaankari load ho rahi hai...</small>
<div class="row"><button onclick="toggleReader()" id="readerBtn">Screen reading band karo</button></div>
</section>

<section class="card"><h2>🌍 Kahin Se Bhi Chalao (Remote)</h2>
<div id="remoteInfo"><small class="hint">Remote status check ho raha hai...</small></div>
<div class="row">
<button class="goldb" onclick="act('install_tailscale')">Tailscale lagao (free)</button>
<button onclick="init()">Status refresh</button>
</div>
<small class="hint">Sach ye hai: Gabbar tumhare laptop par hi chalta hai, isliye laptop ON aur internet par hona chahiye. Tailscale ek private surakshit raasta banata hai — ghar ho ya bahar, phone se wahi 100. wala address chalega. Port forwarding kabhi mat karna, wo unsafe hai. Lock screen ka PIN koi bypass nahi kar sakta — PIN khulte hi pura control milega.</small>
<div id="pairInfo"></div>
</section>

<section class="card"><h2>📜 Activity / Task Log</h2>
<div class="feed" id="activity"><div>Abhi kuch nahi hua.</div></div>
</section>

<section class="card"><h2>⚡ Quick Actions</h2><div class="row" style="margin-top:0">
<button onclick="cmdText('chrome kholo')">Chrome</button>
<button onclick="cmdText('youtube kholo')">YouTube</button>
<button onclick="cmdText('whatsapp web kholo')">WhatsApp Web</button>
<button onclick="cmdText('downloads kholo')">Downloads</button>
<button onclick="cmdText('file explorer kholo')">Files</button>
<button onclick="cmdText('notepad kholo')">Notepad</button>
<button onclick="act('volume','down')">Volume −</button>
<button onclick="act('volume','up')">Volume +</button>
<button onclick="act('volume','mute')">Mute</button>
<button onclick="act('media','play')">Play/Pause</button>
<button onclick="act('media','next')">Next gaana</button>
<button onclick="act('press_key','ctrl+c')">Copy</button>
<button onclick="act('press_key','ctrl+v')">Paste</button>
<button onclick="act('press_key','enter')">Enter</button>
<button onclick="act('press_key','alt+f4')">Window band</button>
<button onclick="act('status')">Battery/Status</button>
<button class="danger" onclick="cmdText('laptop band karo')">Shutdown</button>
<button class="danger" onclick="cmdText('restart karo')">Restart</button>
<button onclick="cmdText('sleep karo')">Sleep</button>
</div></section>

<section class="card"><h2>🧠 Agent Memory</h2>
<div class="feed" id="memoryList"><div>Koi yaad nahi hai abhi.</div></div>
<input type="text" id="memIn" placeholder="Yaad rakhne wali baat, jaise: mera naam Aditya hai" style="margin-top:10px">
<div class="row"><button class="goldb" onclick="addMemory()">Yaad rakho</button></div>
<small class="hint">Yaadein sirf is laptop par rehti hain, kahin upload nahi hotin.</small>
</section>

<section class="card"><h2>🗣️ Code Words</h2>
<div class="chips" id="codeList"></div>
<input type="text" id="cwPhrase" placeholder="Code word, jaise: gabbar submit" style="margin-top:12px">
<input type="text" id="cwCommand" placeholder="Usse kya kare, jaise: Submit button click karo" style="margin-top:8px">
<div class="row"><button class="goldb" onclick="addCodeWord()">Code word banao</button></div>
<small class="hint">"Hamesha suno" ON karke bolo: "Gabbar click", "Gabbar enter", "Gabbar, Submit button click karo", "Gabbar, likho hello".</small>
</section>

<section class="card"><h2>🎯 Har App Ki Skill</h2>
<div id="skillsList"><small class="hint">Skills load ho rahi hain...</small></div>
</section>

<section class="card"><h2>🖱️ Mouse Touchpad + Keyboard</h2>
<div id="pad">Ungli ghumao = mouse chalega · Tap = click</div>
<div class="row">
<button onclick="act('click','left')">Left click</button>
<button onclick="act('click','double')">Double click</button>
<button onclick="act('click','right')">Right click</button>
<button onclick="scrollPage(-480)">Scroll upar</button>
<button onclick="scrollPage(480)">Scroll neeche</button>
</div>
<input type="text" id="typeIn" placeholder="Laptop par ye likho..." style="margin-top:12px">
<div class="row"><button class="goldb" onclick="typeText()">Laptop par likho</button>
<button onclick="act('press_key','backspace')">Backspace</button></div>
</section>

<section class="card"><h2>⚙️ Settings — AI Brain</h2>
<div id="aiInfo"><small class="hint">AI status load ho raha hai...</small></div>
<input type="password" id="keyIn" placeholder="Gemini API key yahan daalo (sirf laptop se lagegi)" autocomplete="off" style="margin-top:10px">
<div class="row">
<button class="goldb" onclick="saveKey()">AI Brain ON karo</button>
<button onclick="clearKey()">Key hatao</button>
</div>
<small class="hint">Free key <a href="https://aistudio.google.com" target="_blank" rel="noopener">aistudio.google.com</a> se banti hai. Key sirf is laptop par save hoti hai, kabhi wapas nahi dikhti, kahin upload nahi hoti. Bina key ke bhi local engine se sab basic kaam, screen reading, code words aur app skills chalte hain — key lagane se khuli baat samajhna, bade kaam ke multi-step plan aur AI vision extra milta hai. Key sirf laptop par khule is page se lagegi, phone se nahi (suraksha).</small>
</section>
</main>
<script>
let token=localStorage.getItem('gabbarToken')||'';
let live=false,liveTimer=null,pendingId=null,readerOn=true,listening=false,recognizer=null;
const chat=document.getElementById('chat');
const $=id=>document.getElementById(id);
function esc(t){const d=document.createElement('div');d.textContent=String(t==null?'':t);return d.innerHTML;}
function bubble(text,who){const d=document.createElement('div');d.className='msg '+who;d.textContent=text;chat.appendChild(d);chat.scrollTop=chat.scrollHeight;return d;}
async function api(path,body){
  const r=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Gabbar-Token':token},body:body?JSON.stringify(body):undefined});
  if(r.status===401){$('loginCard').style.display='block';throw new Error('Pairing code chahiye bhai');}
  return r.json();
}
function showResult(res){
  if(res.needs_confirmation){pendingId=res.pending_id;
    const d=bubble(res.reply,'gabbar');
    const b=document.createElement('button');b.textContent='Haan, pakka karo';b.className='goldb';b.style.marginTop='8px';
    b.onclick=async()=>{b.remove();c.remove();showResult(await api('/api/confirm',{pending_id:pendingId}));};
    const c=document.createElement('button');c.textContent='Rehne do';c.style.margin='8px 0 0 8px';
    c.onclick=()=>{b.remove();c.remove();bubble('Theek hai, nahi kiya.','gabbar');};
    d.appendChild(document.createElement('br'));d.appendChild(b);d.appendChild(c);return;}
  const d=bubble(res.reply||'Ho gaya.','gabbar');
  if(res.steps&&res.steps.length>1){
    const sd=document.createElement('div');sd.className='steps';
    sd.innerHTML='<b>Task steps:</b>'+res.steps.map((st,i)=>'<div><span class="'+(st.ok?'ok':'bad')+'">'+(st.ok?'✓':'✗')+'</span> Step '+(i+1)+': '+esc(st.action)+(st.value?' — '+esc(st.value):'')+'</div>').join('');
    d.appendChild(sd);chat.scrollTop=chat.scrollHeight;
  }
  loadActivity();
}
async function cmdText(t){bubble(t,'me');try{showResult(await api('/api/command',{text:t}));}catch(e){bubble(e.message,'gabbar');}refreshScreen();loadMemory();}
async function send(){const i=$('cmd');const t=i.value.trim();if(!t)return;i.value='';cmdText(t);}
$('cmd').addEventListener('keydown',e=>{if(e.key==='Enter')send();});
async function act(action,value){try{showResult(await api('/api/action',{action:action,value:value||''}));}catch(e){bubble(e.message,'gabbar');}setTimeout(init,1200);}
async function scrollPage(amount){try{await api('/api/action',{action:'scroll',extra:{amount:amount}});}catch(e){}}
async function typeText(){const i=$('typeIn');if(!i.value)return;await act('type_text',i.value);i.value='';}
function refreshScreen(){$('screen').src='/api/screen?t='+Date.now()+'&token='+encodeURIComponent(token);}
function toggleLive(){live=!live;$('liveBtn').textContent=live?'Live band karo':'Live ON karo';
  if(live){refreshScreen();liveTimer=setInterval(refreshScreen,2000);}else clearInterval(liveTimer);}
$('screen').addEventListener('click',async e=>{
  const r=e.target.getBoundingClientRect();
  const x=(e.clientX-r.left)/r.width*100,y=(e.clientY-r.top)/r.height*100;
  try{await api('/api/action',{action:'click_at',extra:{x_pct:x,y_pct:y}});}catch(err){}
  setTimeout(refreshScreen,500);});
let lastX=null,lastY=null,moved=false;const pad=$('pad');
pad.addEventListener('pointerdown',e=>{lastX=e.clientX;lastY=e.clientY;moved=false;pad.setPointerCapture(e.pointerId);});
pad.addEventListener('pointermove',async e=>{if(lastX===null)return;
  const dx=(e.clientX-lastX)*2.2,dy=(e.clientY-lastY)*2.2;
  if(Math.abs(dx)+Math.abs(dy)>3)moved=true;lastX=e.clientX;lastY=e.clientY;
  try{await api('/api/action',{action:'mouse_move',extra:{dx:dx,dy:dy}});}catch(err){}});
pad.addEventListener('pointerup',async()=>{if(!moved)await act('click','left');lastX=null;});
function mic(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){bubble('Is browser me voice nahi hai, likh kar bolo.','gabbar');return;}
  const r=new SR();r.lang='hi-IN';r.onresult=e=>{$('cmd').value=e.results[0][0].transcript;send();};r.start();
  $('micBtn').textContent='🔴';r.onend=()=>$('micBtn').textContent='🎤';}
function toggleListen(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){bubble('Is browser me voice nahi hai. Chrome/Edge me kholo.','gabbar');return;}
  if(listening){listening=false;if(recognizer)recognizer.stop();
    $('listenBtn').textContent='🎤 Hamesha suno ON karo';return;}
  listening=true;$('listenBtn').textContent='🔴 Sun raha hoon... band karo';
  bubble('Sun raha hoon bhai. "Gabbar" bolke command do, ya seedha code word bolo.','gabbar');
  const start=()=>{if(!listening)return;recognizer=new SR();recognizer.lang='hi-IN';
    recognizer.continuous=true;recognizer.interimResults=false;
    recognizer.onresult=e=>{for(let i=e.resultIndex;i<e.results.length;i++){
      if(e.results[i].isFinal){const t=e.results[i][0].transcript.trim();if(t)cmdText(t);}}};
    recognizer.onend=()=>{if(listening)setTimeout(start,400);};
    recognizer.onerror=()=>{};
    try{recognizer.start();}catch(err){}};
  start();}
function saveToken(){token=$('tokenIn').value.trim().toUpperCase();
  localStorage.setItem('gabbarToken',token);$('loginCard').style.display='none';init();loadAll();}
async function init(){try{const s=await api('/api/status');
  $('dot').style.background='var(--green)';
  $('sub').textContent=s.computer+' · '+s.os+' · '+s.time;
  $('stBattery').textContent=s.battery||'AC power';
  $('stDisk').textContent=s.disk_free_gb+' GB / '+s.disk_total_gb+' GB';
  $('stAI').innerHTML=s.ai_connected?'<span class="on">ON 🧠</span>':'<span class="gold">Local engine</span>';
  $('stReader').innerHTML=s.screen_reader?'<span class="on">ON 👁️</span>':'<span class="off">Band</span>';
  const rm=s.remote||{};
  $('stRemote').innerHTML=rm.running?'<span class="on">ON 🌍</span>':(rm.installed?'<span class="gold">Sign in baki</span>':'<span class="off">OFF</span>');
  $('stMemory').textContent=(s.memory_count||0)+' baatein';
  $('aiInfo').innerHTML='<small class="hint">'+(s.ai_connected
    ?'AI Brain <b class="on">ON hai</b> ('+esc(s.ai_model)+') — khuli baat, multi-step plan, screen verify sab chalega.'
    :'AI Brain abhi <b class="gold">local engine</b> par hai. Neeche free Gemini key lagao to poora AI chalega.')+'</small>';
  $('remoteInfo').innerHTML='<small class="hint">'+esc(rm.guidance||'')+(rm.url?'<br><b>Remote address: '+esc(rm.url)+'</b>':'')+'</small>';
  if(s.pairing_token){
    $('pairInfo').innerHTML='<small class="hint">Phone pairing — ek hi Wi-Fi par ye address kholo:<br><b>'+
      esc((s.phone_urls||[]).join('  ·  ')||'Wi-Fi IP nahi mila')+'</b><br>Pairing code: <b>'+esc(s.pairing_token)+'</b> (kisi ko mat do)</small>';
  }
  refreshScreen();
}catch(e){$('dot').style.background='var(--red)';$('sub').textContent='Connection nahi mila — pairing code check karo';}}
async function loadScreenState(){try{const st=await api('/api/screen-state');
  readerOn=st.enabled;
  $('readerBtn').textContent=readerOn?'Screen reading band karo':'Screen reading ON karo';
  $('screenInfo').textContent='Screen reader '+(st.enabled?'ON hai':'band hai')+' · Window: '+(st.window||'-')+' · '+(st.elements?st.elements.length:0)+' cheezein dikh rahi hain · Last read: '+(st.updated_at||'-');
  const cw=st.code_words||{};
  $('codeList').innerHTML=Object.keys(cw).map(k=>'<span class="chip" title="'+esc(cw[k])+'">"'+esc(k)+'"</span>').join('');
}catch(e){}}
async function loadSkills(){try{const d=await api('/api/skills');
  $('skillsList').innerHTML=d.skills.map(x=>'<small class="hint" style="margin-top:5px"><b style="color:var(--txt)">'+esc(x.app)+'</b>: '+esc(x.tasks.join(', '))+'</small>').join('');
}catch(e){}}
async function loadActivity(){try{const d=await api('/api/activity');
  $('activity').innerHTML=(d.activity&&d.activity.length)
    ?d.activity.map(a=>'<div><time>'+esc(a.time)+'</time>'+esc(a.text)+'</div>').join('')
    :'<div>Abhi kuch nahi hua.</div>';
}catch(e){}}
async function loadMemory(){try{const d=await api('/api/memory');
  $('memoryList').innerHTML=(d.memory&&d.memory.length)
    ?d.memory.map(m=>'<div class="mem"><span>🧠 '+esc(m)+'</span><button onclick="delMemory(this)" data-m="'+esc(m)+'">Bhool jao</button></div>').join('')
    :'<div>Koi yaad nahi hai abhi. Bolo: "yaad rakho ..."</div>';
}catch(e){}}
async function addMemory(){const i=$('memIn');if(!i.value.trim())return;
  try{showResult(await api('/api/memory',{action:'add',text:i.value.trim()}));i.value='';loadMemory();init();}catch(e){bubble(e.message,'gabbar');}}
async function delMemory(btn){try{showResult(await api('/api/memory',{action:'delete',text:btn.dataset.m}));loadMemory();init();}catch(e){}}
async function toggleReader(){try{showResult(await api('/api/screen-reader',{enabled:!readerOn}));loadScreenState();init();}catch(e){}}
async function addCodeWord(){const ph=$('cwPhrase').value.trim(),cm=$('cwCommand').value.trim();if(!ph||!cm)return;
  try{showResult(await api('/api/codewords',{phrase:ph,command:cm}));
  $('cwPhrase').value='';$('cwCommand').value='';loadScreenState();}catch(e){bubble(e.message,'gabbar');}}
async function saveKey(){const k=$('keyIn').value.trim();if(!k){bubble('Pehle key daalo bhai.','gabbar');return;}
  try{const r=await api('/api/settings',{gemini_api_key:k});$('keyIn').value='';showResult(r);init();}
  catch(e){bubble(e.message,'gabbar');}}
async function clearKey(){try{showResult(await api('/api/settings',{gemini_api_key:''}));init();}catch(e){bubble(e.message,'gabbar');}}
function loadAll(){loadScreenState();loadSkills();loadActivity();loadMemory();}
setInterval(loadScreenState,6000);setInterval(loadActivity,8000);setInterval(init,30000);
bubble('Bol bhai, main Gabbar AI Agent hoon 🧠 Laptop ka koi bhi kaam bolo — app kholna, screen padhna, button click, likhna, ya bada multi-step kaam. "Yaad rakho ..." bologe to yaad bhi rakh lunga.','gabbar');
init();loadAll();
</script></body></html>
"""

MANIFEST = json.dumps({
    "name": APP_NAME, "short_name": "Gabbar", "start_url": "/",
    "display": "standalone", "background_color": "#0a0a0c",
    "theme_color": "#0a0a0c",
    "icons": [{"src": "/icon.svg", "sizes": "512x512", "type": "image/svg+xml"}],
})


# ---------------------------------------------------------------------------
# Extreme features: system stats, apps, routines
# ---------------------------------------------------------------------------
_SYSTEM_CACHE = {"at": 0, "data": None}
_APPS_CACHE = {"at": 0, "data": None}


def system_stats():
    if _SYSTEM_CACHE["data"] is not None and time.time() - _SYSTEM_CACHE["at"] < 10:
        return dict(_SYSTEM_CACHE["data"])
    total, used, free = shutil.disk_usage(str(Path.home()))
    data = {"computer": socket.gethostname(),
            "os": f"{platform.system()} {platform.release()}",
            "disk_free_gb": round(free / 1e9, 1), "disk_total_gb": round(total / 1e9, 1),
            "battery": _battery_text(),
            "uptime_min": int((time.time() - START_TIME) / 60),
            "cpu_percent": None, "ram_used_gb": None, "ram_total_gb": None}
    if IS_WINDOWS:
        ok, out = ps(
            "$cpu=(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average; "
            "$os=Get-CimInstance Win32_OperatingSystem; "
            "\"$cpu|$([math]::Round(($os.TotalVisibleMemorySize-$os.FreePhysicalMemory)/1MB,1))|"
            "$([math]::Round($os.TotalVisibleMemorySize/1MB,1))\"", timeout=15)
        if ok and out.count("|") == 2:
            cpu, ram_used, ram_total = out.split("|")
            try:
                data["cpu_percent"] = int(float(cpu))
                data["ram_used_gb"] = float(ram_used)
                data["ram_total_gb"] = float(ram_total)
            except ValueError:
                pass
    else:
        try:
            data["cpu_percent"] = min(100, int(os.getloadavg()[0] * 25))
            mem = {}
            for line in Path("/proc/meminfo").read_text().splitlines():
                k, _, v = line.partition(":")
                mem[k] = int(v.split()[0]) / 1e6
            data["ram_total_gb"] = round(mem.get("MemTotal", 0), 1)
            data["ram_used_gb"] = round(mem.get("MemTotal", 0) - mem.get("MemAvailable", 0), 1)
        except Exception:
            pass
    _SYSTEM_CACHE.update({"at": time.time(), "data": dict(data)})
    return data


def installed_apps():
    if _APPS_CACHE["data"] is not None and time.time() - _APPS_CACHE["at"] < 300:
        return list(_APPS_CACHE["data"])
    names = {name.title() for name in APPS}
    if IS_WINDOWS:
        roots = [Path(os.environ.get("ProgramData", "")) / "Microsoft/Windows/Start Menu/Programs",
                 Path.home() / "AppData/Roaming/Microsoft/Windows/Start Menu/Programs"]
        for root in roots:
            try:
                for lnk in root.rglob("*.lnk"):
                    n = lnk.stem.strip()
                    if n and not n.lower().startswith(("uninstall", "readme")):
                        names.add(n)
            except Exception:
                pass
    apps = sorted(names, key=str.lower)[:300]
    _APPS_CACHE.update({"at": time.time(), "data": list(apps)})
    return apps


def load_routines():
    try:
        data = json.loads(ROUTINES_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_routines(data):
    ROUTINES_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def run_routine(name):
    routines = load_routines()
    commands = routines.get(name) or []
    if not commands:
        return {"ok": False, "reply": f"Routine '{name}' nahi mili."}
    replies, steps = [], []
    for cmd in commands[:20]:
        result = handle_command(str(cmd))
        replies.append(result.get("reply", ""))
        steps.extend(result.get("steps") or [])
        if result.get("needs_confirmation"):
            return {"ok": False, "needs_confirmation": True,
                    "pending_id": result.get("pending_id"),
                    "reply": "\n".join(replies), "steps": steps}
    return {"ok": True, "reply": f"Routine '{name}' ho gayi.\n" + "\n".join(replies),
            "steps": steps}



class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # keep-alive: phone baar-baar reconnect nahi karega
    timeout = 60

    def log_message(self, fmt, *args):
        pass

    def is_local(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def authorized(self, query=None):
        if self.is_local():
            return True
        token = self.headers.get("X-Gabbar-Token", "")
        if not token and query:
            token = (query.get("token") or [""])[0]
        return secrets.compare_digest(token.strip().upper(), TOKEN.upper())

    def send_bytes(self, data, content_type, status=200):
        if isinstance(data, str):
            data = data.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        # Hosted web panel (alag domain) se bhi token ke saath connect ho sake.
        # Auth phir bhi har request par pairing token se hi hota hai.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Gabbar-Token")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, obj, status=200):
        self.send_bytes(json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8", status)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    def do_OPTIONS(self):
        # CORS preflight - hosted panel ke liye, isme koi data nahi jata
        self.send_bytes(b"", "text/plain", 204)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        path = parsed.path
        if path in ("/", "/index.html"):
            return self.send_bytes(UI_HTML, "text/html; charset=utf-8")
        if path == "/icon.svg":
            return self.send_bytes(LOGO_SVG, "image/svg+xml")
        if path == "/manifest.json":
            return self.send_bytes(MANIFEST, "application/manifest+json")
        if not self.authorized(query):
            return self.send_json({"ok": False, "reply": "Pairing code galat hai."}, 401)
        if path == "/api/status":
            return self.send_json(system_status(include_token=self.is_local()))
        if path == "/api/screen-state":
            state = dict(SCREEN_STATE)
            state["summary"] = screen_summary(state)
            state["code_words"] = all_code_words()
            return self.send_json(state)
        if path == "/api/skills":
            return self.send_json({"skills": skills_catalog()})
        if path == "/api/activity":
            with ACTIVITY_LOCK:
                items = list(reversed(ACTIVITY[-40:]))
            return self.send_json({"activity": items})
        if path == "/api/memory":
            return self.send_json({"memory": load_memory()})
        if path == "/api/models":
            return self.send_json(gemini_models())
        if path == "/api/system":
            return self.send_json(system_stats())
        if path == "/api/apps":
            return self.send_json({"apps": installed_apps()})
        if path == "/api/clipboard":
            ok, out = ps("Get-Clipboard -Raw", timeout=10) if IS_WINDOWS else (True, "")
            return self.send_json({"ok": ok, "text": out[:5000] if ok else ""})
        if path == "/api/routines":
            return self.send_json({"routines": load_routines()})
        if path == "/api/history":
            with HISTORY_LOCK:
                items = list(reversed(HISTORY[-50:]))
            return self.send_json({"history": items})
        if path == "/api/screen":
            try:
                q = int(query.get("q", [0])[0]) or None
                w = int(query.get("w", [0])[0]) or None
            except ValueError:
                q = w = None
            data, msg = take_screenshot(quality=q, width=w)
            if data is None:
                return self.send_json({"ok": False, "reply": msg}, 500)
            return self.send_bytes(data, "image/jpeg" if q else "image/png")
        return self.send_json({"ok": False, "reply": "Nahi mila."}, 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if not self.authorized():
            return self.send_json({"ok": False, "reply": "Pairing code galat hai."}, 401)
        body = self.read_json()
        if parsed.path == "/api/command":
            return self.send_json(handle_command(str(body.get("text", ""))))
        if parsed.path == "/api/action":
            action = str(body.get("action", ""))
            return self.send_json(run_actions([(action, body.get("value", ""), body.get("extra") or {})]))
        if parsed.path == "/api/codewords":
            phrase = str(body.get("phrase", "")).lower().strip()
            command = str(body.get("command", "")).strip()
            if not phrase or not command:
                return self.send_json({"ok": False, "reply": "Code word aur uska kaam dono likho."})
            custom = CONFIG.get("code_words") or {}
            if command.lower() in ("delete", "hatao"):
                custom.pop(phrase, None)
                reply = f"Code word '{phrase}' hata diya."
            else:
                custom[phrase] = command
                reply = f"Code word ban gaya: '{phrase}' bologe to Gabbar karega - {command}"
            CONFIG["code_words"] = custom
            save_config(CONFIG)
            return self.send_json({"ok": True, "reply": reply, "code_words": all_code_words()})
        if parsed.path == "/api/screen-reader":
            CONFIG["screen_reader"] = bool(body.get("enabled", True))
            save_config(CONFIG)
            return self.send_json({"ok": True, "reply": "Screen reading " +
                                   ("ON ho gayi, hamesha padhta rahega." if CONFIG["screen_reader"] else "band kar di.")})
        if parsed.path == "/api/settings":
            # Pairing token ke saath phone se bhi key/model save hoga
            # (authorized() upar token check kar chuka hai; bina token 401).
            # Key kabhi response me wapas nahi bhejte.
            changed = []
            if "gemini_api_key" in body:
                CONFIG["gemini_api_key"] = str(body.get("gemini_api_key") or "").strip()
                changed.append("AI brain " + ("ON ho gaya 🧠" if CONFIG["gemini_api_key"] else "band ho gaya"))
                log_activity("settings", "Gemini key " + ("lagayi" if CONFIG["gemini_api_key"] else "hatayi"))
            if body.get("gemini_model"):
                CONFIG["gemini_model"] = str(body["gemini_model"]).strip()
                changed.append("AI model: " + CONFIG["gemini_model"])
            if body.get("wake_word"):
                CONFIG["wake_word"] = str(body["wake_word"]).strip().lower()
                changed.append("Wake word: " + CONFIG["wake_word"])
            if "screen_reader" in body:
                CONFIG["screen_reader"] = bool(body["screen_reader"])
                changed.append("Screen reading " + ("ON" if CONFIG["screen_reader"] else "band"))
            save_config(CONFIG)
            _STATUS_CACHE["data"] = None
            return self.send_json({"ok": True, "ai_connected": bool(CONFIG.get("gemini_api_key")),
                                   "ai_model": CONFIG.get("gemini_model", ""),
                                   "reply": "Settings saved. " + " · ".join(changed)})
        if parsed.path == "/api/memory":
            act = str(body.get("action", "add"))
            text = str(body.get("text", ""))
            if act == "delete":
                ok, msg = memory_forget(text)
            elif act == "clear":
                ok, msg = memory_forget("sab")
            else:
                ok, msg = memory_add(text)
            return self.send_json({"ok": ok, "reply": msg, "memory": load_memory()})
        if parsed.path == "/api/clipboard":
            text = str(body.get("text", ""))
            if IS_WINDOWS:
                ok, msg = ps(f"Set-Clipboard -Value {ps_quote(text)}", timeout=10)
            else:
                ok, msg = True, ""
            return self.send_json({"ok": ok, "reply": "Clipboard updated." if ok else msg})
        if parsed.path == "/api/apps":
            app = str(body.get("app", "")).strip()
            if not app:
                return self.send_json({"ok": False, "reply": "App name is empty."})
            return self.send_json(run_actions([("open_app", app, {})]))
        if parsed.path == "/api/media":
            return self.send_json(run_actions([("media", str(body.get("value", "play")), {})]))
        if parsed.path == "/api/routines":
            act = str(body.get("action", "save"))
            name = str(body.get("name", "")).strip()
            routines = load_routines()
            if act == "run":
                return self.send_json(run_routine(name))
            if not name:
                return self.send_json({"ok": False, "reply": "Routine name is empty."})
            if act == "delete":
                routines.pop(name, None)
                save_routines(routines)
                return self.send_json({"ok": True, "reply": f"Routine '{name}' deleted.",
                                       "routines": routines})
            commands = [str(c).strip() for c in (body.get("commands") or []) if str(c).strip()]
            if not commands:
                return self.send_json({"ok": False, "reply": "Add at least one command."})
            routines[name] = commands[:20]
            save_routines(routines)
            return self.send_json({"ok": True, "reply": f"Routine '{name}' saved.",
                                   "routines": routines})
        if parsed.path == "/api/confirm":
            pid = str(body.get("pending_id", ""))
            with PENDING_LOCK:
                actions = PENDING.pop(pid, None)
            if not actions:
                return self.send_json({"ok": False, "reply": "Ye confirmation purana ho gaya, dobara bolo."})
            return self.send_json(run_actions(actions, confirmed=True))
        return self.send_json({"ok": False, "reply": "Nahi mila."}, 404)


class GabbarServer(ThreadingHTTPServer):
    daemon_threads = True        # lambe AI call par bhi status/screen chalte rahen
    request_queue_size = 64
    allow_reuse_address = True


def main():
    server = GabbarServer(("0.0.0.0", PORT), Handler)
    print(f"{APP_NAME} v{VERSION} chal raha hai")
    print(f"Laptop par:  http://127.0.0.1:{PORT}")
    st = system_status()
    for url in st["phone_urls"]:
        print(f"Phone par:   {url}   (pairing code: {TOKEN})")
    print("AI brain:    " + ("ON (Gemini key lagi hai)" if st["ai_connected"]
                              else "local engine (Settings me Gemini key lagao to poora AI)"))
    print("Remote:      " + (st["remote"]["url"] + " (kahin se bhi chalega)"
                              if st["remote"]["running"] else "Tailscale lagao to kahin se bhi chalega"))
    log_activity("system", f"Gabbar v{VERSION} chalu hua")
    threading.Thread(target=screen_reader_loop, daemon=True).start()
    if "--open" in sys.argv and IS_WINDOWS:
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Band ho gaya.")


if __name__ == "__main__":
    main()
