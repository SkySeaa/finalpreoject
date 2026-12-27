import ctypes
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import numpy as np
import pyautogui
import sounddevice as sd
import speech_recognition as sr
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from PyQt5.QtCore import QThread, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

pyautogui.FAILSAFE = True
SAMPLE_RATE = 16000
BLOCK_SIZE = 1024
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".sesli_kontrol_config.json")

THEMES: dict[str, dict[str, str]] = {
    "Mor": {
        "primary": "#8B5CF6",
        "bright": "#C084FC",
        "soft": "#D8B4FE",
        "btn_bg": "#2E1065",
        "btn_hover": "#4C1D95",
        "btn_fg": "#E9D5FF",
    },
    "Mavi": {
        "primary": "#3B82F6",
        "bright": "#60A5FA",
        "soft": "#93C5FD",
        "btn_bg": "#172554",
        "btn_hover": "#1E3A8A",
        "btn_fg": "#DBEAFE",
    },
    "Sarı": {
        "primary": "#EAB308",
        "bright": "#FACC15",
        "soft": "#FEF08A",
        "btn_bg": "#422006",
        "btn_hover": "#713F12",
        "btn_fg": "#FEF9C3",
    },
    "Yeşil": {
        "primary": "#22C55E",
        "bright": "#4ADE80",
        "soft": "#86EFAC",
        "btn_bg": "#052E16",
        "btn_hover": "#14532D",
        "btn_fg": "#DCFCE7",
    },
    "Kırmızı": {
        "primary": "#EF4444",
        "bright": "#F87171",
        "soft": "#FCA5A5",
        "btn_bg": "#450A0A",
        "btn_hover": "#7F1D1D",
        "btn_fg": "#FEE2E2",
    },
    "Turuncu": {
        "primary": "#F97316",
        "bright": "#FB923C",
        "soft": "#FDBA74",
        "btn_bg": "#431407",
        "btn_hover": "#7C2D12",
        "btn_fg": "#FFEDD5",
    },
}

WEB_FALLBACK_URLS: dict[str, str] = {
    "whatsapp": "https://web.whatsapp.com",
    "wp": "https://web.whatsapp.com",
    "prime": "https://www.primevideo.com",
    "prime video": "https://www.primevideo.com",
    "amazon prime": "https://www.primevideo.com",
    "discord": "https://discord.com/app",
    "spotify": "https://open.spotify.com",
    "netflix": "https://www.netflix.com",
    "youtube": "https://www.youtube.com",
    "teams": "https://teams.microsoft.com",
    "chatgpt": "https://chatgpt.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "instagram": "https://www.instagram.com",
    "tiktok": "https://www.tiktok.com",
    "x": "https://x.com",
    "twitter": "https://x.com",
}


class ActionStep(BaseModel):
    tool: str = Field(
        description=(
            "Eylem: 'open_app', 'close_app', 'open_path', 'open_url', 'youtube_play', "
            "'spotify_play', 'media_action', 'brightness', 'volume', 'wallpaper', "
            "'hotkey', 'screenshot', 'chat_message', 'exit'"
        )
    )
    target: str = Field(default="", description="Uygulama/program/dosya/klasör adı, URL, görsel yolu veya tuş")
    query: str = Field(default="", description="Şarkı/video/dosya arama sorgusu")
    recipient: str = Field(default="", description="Mesaj alıcısı veya kişi/kanal")
    message: str = Field(default="", description="Mesaj metni")
    send: bool = Field(default=False, description="Mesaj Enter ile gönderilsin mi")
    amount: int = Field(default=15, description="Parlaklık veya ses değişim adımı")
    wait: float = Field(default=0.0, description="Adım öncesi bekleme (saniye)")


class CommandPlan(BaseModel):
    summary: str = Field(description="Kısa Türkçe durum özeti")
    steps: list[ActionStep] = Field(default_factory=list, description="Sırayla çalıştırılacak adımlar")


SYSTEM_INSTRUCTION = """
Sen bir Windows bilgisayar sesli kontrol planlayıcısısın.
Kullanıcının Türkçe komutunu net ve yerel sisteme uygun adımlara çevir.

Kurallar:
- 'aç' kelimesi tek başına YouTube demek değildir. Sadece YouTube/video/bölüm/oynat/izle bağlamında 'youtube_play' kullan.
- Spotify'da bir şarkı/müzik/sanatçı açma veya çalma istendiğinde 'spotify_play', query='<şarkı ve sanatçı>' kullan.
- Bilgisayardaki herhangi bir dosya, klasör veya belge açılmak istendiğinde 'open_path', target='<dosya veya klasör adı>' kullan.
- Uygulama/program açmak için 'open_app', target='<uygulama>'. (PC'de yoksa sistem otomatik tarayıcıda açar.)
- Uygulama/program kapatmak için 'close_app', target='<uygulama>'.
- Açık videoyu/medyayı oynatmak/duraklatmak/tam ekran yapmak için 'media_action', target='toggle' | 'pause' | 'play' | 'fullscreen'.
- Parlaklık için 'brightness', target='up' | 'down' | 'settings', amount=15.
- Ses için 'volume', target='up' | 'down' | 'mute', amount=6.
- Arka plan / duvar kağıdı için 'wallpaper', target='<dosya yolu veya settings>'.
- Mesaj yazma/gönderme için 'chat_message', target='<platform>', recipient='<kişi>', message='<mesaj>', send=<bool>.
- Çıkış için 'exit'.
"""


def load_config() -> dict:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    cfg = {"api_key": env_key, "theme": "Mor"}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not env_key:
                    cfg["api_key"] = str(data.get("api_key", "")).strip()
                if data.get("theme") in THEMES:
                    cfg["theme"] = str(data["theme"])
        except Exception:
            pass
    return cfg


def save_config(api_key: str, theme: str) -> None:
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump({"api_key": api_key.strip(), "theme": theme}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def copy_to_clipboard(text: str) -> bool:
    try:
        import tkinter as tk

        r = tk.Tk()
        r.withdraw()
        r.clipboard_clear()
        r.clipboard_append(text)
        r.update()
        r.destroy()
        return True
    except Exception:
        return False


def paste_text(text: str) -> None:
    if not text:
        return
    if copy_to_clipboard(text):
        pyautogui.hotkey("ctrl", "v")
    else:
        pyautogui.write(text, interval=0.02)


def open_target(target: str) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Şu an Windows için yapılandırıldı."
    try:
        os.startfile(target)
        return True, f"Açıldı: {target}"
    except Exception as e:
        return False, f"Açılamadı ({target}): {e}"


def resolve_browser_fallback_url(name: str) -> str:
    clean = name.lower().strip()
    if clean in WEB_FALLBACK_URLS:
        return WEB_FALLBACK_URLS[clean]
    for key, url in WEB_FALLBACK_URLS.items():
        if key in clean:
            return url
    return "https://www.google.com/search?q=" + urllib.parse.quote(clean)


def focus_window_by_title(title_keyword: str) -> bool:
    if os.name != "nt":
        return False
    kw = title_keyword.lower().strip()
    ps = (
        "$wshell = New-Object -ComObject wscript.shell; "
        f"$p = Get-Process | Where-Object {{ $_.MainWindowTitle -like '*{kw}*' }} | Select-Object -First 1; "
        "if ($p) { [void]$wshell.AppActivate($p.Id); 'OK' }"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=3)
        return "OK" in (r.stdout or "")
    except Exception:
        return False


def get_first_youtube_video_url(query: str) -> str | None:
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if ids:
            return f"https://www.youtube.com/watch?v={ids[0]}"
    except Exception:
        return None
    return None


APP_CACHE: dict[str, tuple[str, list[str]]] = {}


def find_local_app(app_name: str) -> tuple[str | None, list[str]]:
    name = app_name.lower().strip()
    if not name:
        return None, []
    if name in APP_CACHE:
        p, args = APP_CACHE[name]
        if os.path.exists(p):
            return p, args

    local_app = os.path.expandvars(r"%LOCALAPPDATA%")
    app_data = os.path.expandvars(r"%APPDATA%")
    prog_files = os.path.expandvars(r"%ProgramFiles%")
    prog_x86 = os.path.expandvars(r"%ProgramFiles(x86)%")

    if name == "discord":
        upd = os.path.join(local_app, "Discord", "Update.exe")
        if os.path.exists(upd):
            APP_CACHE[name] = (upd, ["--processStart", "Discord.exe"])
            return upd, ["--processStart", "Discord.exe"]

    if name == "spotify":
        for p in [
            os.path.join(app_data, "Spotify", "Spotify.exe"),
            os.path.join(local_app, "Microsoft", "WindowsApps", "Spotify.exe"),
            os.path.join(prog_files, "Spotify", "Spotify.exe"),
            os.path.join(prog_x86, "Spotify", "Spotify.exe"),
        ]:
            if os.path.exists(p):
                APP_CACHE[name] = (p, [])
                return p, []

    if name in ("whatsapp", "wp"):
        for p in [
            os.path.join(local_app, "WhatsApp", "WhatsApp.exe"),
            os.path.join(local_app, "Microsoft", "WindowsApps", "WhatsApp.exe"),
        ]:
            if os.path.exists(p):
                APP_CACHE[name] = (p, [])
                return p, []

    if name == "steam":
        for p in [
            os.path.join(prog_x86, "Steam", "steam.exe"),
            os.path.join(prog_files, "Steam", "steam.exe"),
        ]:
            if os.path.exists(p):
                APP_CACHE[name] = (p, [])
                return p, []

    if name in ("minecraft", "mc"):
        for p in [
            os.path.join(local_app, "Microsoft", "WindowsApps", "Minecraft.exe"),
            os.path.join(prog_x86, "Minecraft Launcher", "MinecraftLauncher.exe"),
            os.path.join(prog_files, "Minecraft Launcher", "MinecraftLauncher.exe"),
        ]:
            if os.path.exists(p):
                APP_CACHE[name] = (p, [])
                return p, []

    if name == "teams":
        for p in [
            os.path.join(local_app, "Microsoft", "WindowsApps", "ms-teams.exe"),
            os.path.join(local_app, "Microsoft", "Teams", "current", "Teams.exe"),
        ]:
            if os.path.exists(p):
                APP_CACHE[name] = (p, [])
                return p, []

    direct_sys = {
        "not defteri": r"C:\Windows\System32\notepad.exe",
        "notepad": r"C:\Windows\System32\notepad.exe",
        "hesap makinesi": r"C:\Windows\System32\calc.exe",
        "calc": r"C:\Windows\System32\calc.exe",
        "paint": r"C:\Windows\System32\mspaint.exe",
        "dosya gezgini": r"C:\Windows\explorer.exe",
        "cmd": r"C:\Windows\System32\cmd.exe",
        "komut istemi": r"C:\Windows\System32\cmd.exe",
        "terminal": r"C:\Windows\System32\cmd.exe",
        "denetim masası": r"C:\Windows\System32\control.exe",
    }
    if name in direct_sys and os.path.exists(direct_sys[name]):
        APP_CACHE[name] = (direct_sys[name], [])
        return direct_sys[name], []

    roots = [
        os.path.join(app_data, r"Microsoft\Windows\Start Menu\Programs"),
        r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
        os.path.join(local_app, "Programs"),
        prog_files,
        prog_x86,
    ]
    skip = {"unins", "uninstall", "setup", "installer", "crash", "helper", "vc_redist", "webview"}
    for root in roots:
        if not root or not os.path.exists(root):
            continue
        for cur, _, files in os.walk(root):
            if cur.count(os.sep) - root.count(os.sep) > 3:
                continue
            for fn in files:
                low = fn.lower()
                if (low.endswith(".lnk") or low.endswith(".exe")) and not any(s in low for s in skip):
                    if name in os.path.splitext(low)[0]:
                        full = os.path.join(cur, fn)
                        APP_CACHE[name] = (full, [])
                        return full, []

    found = shutil.which(name) or shutil.which(f"{name}.exe")
    if found:
        APP_CACHE[name] = (found, [])
        return found, []
    return None, []


def close_local_app(app_name: str) -> str:
    low = app_name.lower().strip()
    if not low or low in ("pencere", "pencereyi", "bu pencereyi", "aktif pencereyi", "uygulamayı"):
        pyautogui.hotkey("alt", "f4")
        return "Aktif pencere kapatıldı."

    alias_proc = {
        "discord": "Discord.exe",
        "spotify": "Spotify.exe",
        "whatsapp": "WhatsApp.exe",
        "steam": "steam.exe",
        "minecraft": "Minecraft.exe",
        "teams": "ms-teams.exe",
        "not defteri": "notepad.exe",
        "notepad": "notepad.exe",
        "hesap makinesi": "CalculatorApp.exe",
        "paint": "mspaint.exe",
        "chrome": "chrome.exe",
        "edge": "msedge.exe",
        "tarayıcı": "chrome.exe",
    }
    proc_name = alias_proc.get(low)
    if not proc_name:
        exe, _ = find_local_app(low)
        if exe and exe.lower().endswith(".exe"):
            proc_name = os.path.basename(exe)
        else:
            proc_name = f"{low}.exe" if not low.endswith(".exe") else low

    if os.name == "nt":
        try:
            r = subprocess.run(
                ["taskkill", "/IM", proc_name, "/F"],
                capture_output=True,
                text=True,
                timeout=4,
            )
            if r.returncode == 0:
                return f"{app_name.title()} kapatıldı."
        except Exception:
            pass

    pyautogui.hotkey("alt", "f4")
    return f"{app_name} kapatma komutu gönderildi."


def find_any_local_file(query_text: str) -> str | None:
    raw = query_text.lower().strip()
    if os.path.exists(raw):
        return raw

    cleaned = re.sub(
        r"\b(bilgisayarımdaki|bilgisayardaki|klasöründeki|klasördeki|dosyasındaki|dosyadaki|"
        r"klasörünü|klasörü|dosyasını|dosyayı|dizinini|dizini|belgesini|belgeyi|resmini|resmi|"
        r"şu|bu|bir|aç|göster|bul)\b",
        " ",
        raw,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None

    home = os.path.expanduser("~")
    onedrive = os.environ.get("OneDrive", "")

    folder_aliases = {
        "indirilenler": [os.path.join(home, "Downloads"), os.path.join(home, "İndirilenler"), os.path.join(onedrive, "Downloads")],
        "downloads": [os.path.join(home, "Downloads"), os.path.join(home, "İndirilenler")],
        "masaüstü": [os.path.join(home, "Desktop"), os.path.join(home, "Masaüstü"), os.path.join(onedrive, "Desktop")],
        "desktop": [os.path.join(home, "Desktop"), os.path.join(home, "Masaüstü")],
        "belgeler": [os.path.join(home, "Documents"), os.path.join(home, "Belgeler"), os.path.join(onedrive, "Documents")],
        "documents": [os.path.join(home, "Documents"), os.path.join(home, "Belgeler")],
        "resimler": [os.path.join(home, "Pictures"), os.path.join(home, "Resimler")],
        "videolar": [os.path.join(home, "Videos"), os.path.join(home, "Videolar")],
        "müzik": [os.path.join(home, "Music"), os.path.join(home, "Müzik")],
        "c": ["C:\\"],
        "c sürücüsü": ["C:\\"],
        "d": ["D:\\"],
        "d sürücüsü": ["D:\\"],
    }
    if cleaned in folder_aliases:
        for p in folder_aliases[cleaned]:
            if p and os.path.exists(p):
                return p

    m_sub = re.search(r"(.+?)\s+(?:klasöründeki|klasördeki|dosyasındaki|dosyadaki)\s+(.+)", raw)
    if m_sub:
        f_hint = re.sub(r"\b(bilgisayarımdaki|bilgisayardaki)\b", "", m_sub.group(1)).strip()
        file_hint = re.sub(r"\b(şu|bu|dosyasını|dosyayı|klasörünü|klasörü|aç)\b", "", m_sub.group(2)).strip()
        sub_root = find_any_local_file(f_hint) if f_hint and f_hint != cleaned else None
        search_roots = [sub_root] if (sub_root and os.path.isdir(sub_root)) else [
            os.path.join(home, "Desktop"),
            os.path.join(home, "Documents"),
            os.path.join(home, "Downloads"),
            home,
        ]
        target_tokens = [t for t in re.findall(r"[a-z0-9ğüşıöç]+", file_hint) if len(t) > 1]
    else:
        search_roots = [
            os.path.join(home, "Desktop"),
            os.path.join(home, "Documents"),
            os.path.join(home, "Downloads"),
            os.path.join(home, "Pictures"),
            os.path.join(home, "Videos"),
            home,
            "C:\\",
            "D:\\",
        ]
        target_tokens = [t for t in re.findall(r"[a-z0-9ğüşıöç]+", cleaned) if len(t) > 1]

    if not target_tokens:
        return None

    skip_dirs = {
        "Windows",
        "Program Files",
        "Program Files (x86)",
        "AppData",
        "$RECYCLE.BIN",
        "System Volume Information",
        "node_modules",
        ".git",
    }
    best_path: str | None = None
    best_score = 0
    scanned_items = 0
    max_scanned = 25000

    for root in search_roots:
        if not root or not os.path.exists(root):
            continue
        if os.path.isfile(root):
            return root
        try:
            for cur, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
                if cur.count(os.sep) - root.count(os.sep) > 5:
                    dirs[:] = []
                    continue

                for name_item in [*files, *dirs]:
                    scanned_items += 1
                    if scanned_items > max_scanned:
                        return best_path if best_score > 0 else None

                    low = name_item.lower()
                    score = sum(1 for tok in target_tokens if tok in low)
                    if score > 0:
                        if score == len(target_tokens):
                            score += 10
                        if score > best_score:
                            best_score = score
                            best_path = os.path.join(cur, name_item)
                            if score >= len(target_tokens) + 10:
                                return best_path
        except OSError:
            continue

    return best_path if best_score > 0 else None


def play_spotify_song(query: str) -> str:
    q = re.sub(
        r"\b(şarkısını|şarkıyı|parçasını|parçayı|müziğini|müziği|albümünü|aç|çal|oynat|bul|ara)\b",
        " ",
        query.lower(),
    )
    q = re.sub(r"\s+", " ", q).strip()

    already_open = focus_window_by_title("Spotify")
    if not already_open:
        exe, args = find_local_app("spotify")
        if exe:
            try:
                if exe.lower().endswith(".lnk"):
                    os.startfile(exe)
                else:
                    subprocess.Popen([exe, *args], shell=False)
            except Exception:
                open_target("https://open.spotify.com")
        else:
            open_target("https://open.spotify.com")
        time.sleep(2.6)
        focus_window_by_title("Spotify")
    else:
        time.sleep(0.25)

    if not q:
        return "Spotify açıldı ve öne alındı."

    pyautogui.hotkey("ctrl", "k")
    time.sleep(0.3)

    if not copy_to_clipboard(q):
        pyautogui.write(q, interval=0.02)
    else:
        pyautogui.hotkey("ctrl", "v")

    time.sleep(0.35)
    pyautogui.press("enter")
    return f"Spotify arama kutusuna '{q}' yazıldı ve arandı."


def set_brightness(direction: str, amount: int = 15) -> str:
    if os.name != "nt":
        return "Parlaklık Windows için ayarlı."
    if direction == "settings":
        open_target("ms-settings:display")
        return "Ekran ve parlaklık ayarları açıldı."

    delta = amount if direction == "up" else -amount
    ps = (
        f"$b = Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness -ErrorAction Stop; "
        f"$next = [Math]::Max(0, [Math]::Min(100, [int]$b.CurrentBrightness + ({delta}))); "
        f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $next)"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=3)
        if r.returncode == 0:
            return "Parlaklık artırıldı." if delta > 0 else "Parlaklık azaltıldı."
    except Exception:
        pass

    open_target("ms-settings:display")
    return "Parlaklık ayarı açılamadı, Ekran ayarları açıldı."


def set_volume(direction: str, amount: int = 6) -> str:
    if direction == "mute":
        pyautogui.press("volumemute")
        return "Ses kapatıldı/açıldı."
    key = "volumeup" if direction == "up" else "volumedown"
    steps = max(1, min(20, amount))
    for _ in range(steps):
        pyautogui.press(key)
    return "Ses yükseltildi." if direction == "up" else "Ses kısıldı."


def set_wallpaper(target: str) -> str:
    if os.name != "nt":
        return "Duvar kağıdı şu an Windows için ayarlı."
    if not target or target == "settings":
        open_target("ms-settings:personalization-background")
        return "Arka plan ayarları açıldı."

    img_path = find_any_local_file(target) or target
    if not os.path.isfile(img_path):
        open_target("ms-settings:personalization-background")
        return "Görsel bulunamadı, Arka plan ayarları açıldı."

    SPI_SETDESKWALLPAPER = 20
    SPIF_UPDATEINIFILE = 0x01
    SPIF_SENDCHANGE = 0x02
    ok = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER,
        0,
        os.path.abspath(img_path),
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
    )
    if ok:
        return f"Arka plan değiştirildi: {os.path.basename(img_path)}"
    open_target("ms-settings:personalization-background")
    return "Arka plan ayarlanamadı, Arka plan ayarları açıldı."


def run_media_action(action: str) -> str:
    act = action.lower().strip()
    if act in ("pause", "stop"):
        pyautogui.press("playpause")
        return "Medya duraklatıldı."
    if act in ("play", "resume"):
        pyautogui.press("playpause")
        return "Medya oynatılıyor."
    if act == "fullscreen":
        pyautogui.press("f")
        return "Tam ekran değiştirildi."
    pyautogui.press("playpause")
    return "Oynat/Duraklat tetiklendi."


def send_platform_message(platform: str, recipient: str, message: str, should_send: bool = False) -> str:
    plat = (platform or "").lower().strip()

    if plat in ("minecraft", "mc"):
        time.sleep(0.35)
        pyautogui.press("t")
        time.sleep(0.25)
        payload = f"{recipient}: {message}" if recipient else message
        paste_text(payload)
        time.sleep(0.15)
        if should_send:
            pyautogui.press("enter")
            return f"Minecraft sohbetine gönderildi: {payload}"
        return f"Minecraft sohbetine yazıldı: {payload}"

    if plat == "teams":
        pyautogui.hotkey("ctrl", "e")
        time.sleep(0.45)
        if recipient:
            paste_text(recipient)
            time.sleep(0.45)
            pyautogui.press("enter")
            time.sleep(0.55)
        paste_text(message)
        time.sleep(0.2)
        if should_send:
            pyautogui.press("enter")
            return f"Teams'te {recipient} kişisine gönderildi: {message}"
        return f"Teams'te {recipient} için yazıldı: {message}"

    if plat in ("whatsapp", "wp"):
        pyautogui.hotkey("ctrl", "f")
        time.sleep(0.45)
        if recipient:
            paste_text(recipient)
            time.sleep(0.55)
            pyautogui.press("enter")
            time.sleep(0.55)
        paste_text(message)
        time.sleep(0.2)
        if should_send:
            pyautogui.press("enter")
            return f"WhatsApp'ta {recipient} kişisine gönderildi: {message}"
        return f"WhatsApp'ta {recipient} için yazıldı: {message}"

    if plat == "steam":
        if recipient:
            paste_text(recipient)
            time.sleep(0.35)
        paste_text(message)
        time.sleep(0.2)
        if should_send:
            pyautogui.press("enter")
            return f"Steam için mesaj gönderildi: {message}"
        return f"Steam için mesaj yazıldı: {message}"

    if recipient:
        pyautogui.hotkey("ctrl", "k")
        time.sleep(0.4)
        paste_text(recipient)
        time.sleep(0.4)
        pyautogui.press("enter")
        time.sleep(0.5)
    paste_text(message)
    time.sleep(0.15)
    if should_send:
        pyautogui.press("enter")
        return f"{(plat or 'Sohbet').title()} üzerinde {recipient} kişisine gönderildi: {message}"
    return f"{(plat or 'Sohbet').title()} üzerinde {recipient} için yazıldı: {message}"


def fast_local_plan(text: str) -> CommandPlan | None:
    t = re.sub(r"\s+", " ", text.lower().strip())
    if not t:
        return None

    # 1) Spotify şarkı açma/çalma
    if "spotify" in t or "spotifay" in t:
        m_sp = re.search(
            r"(?:spotify'?dan|spotify'?da|spotifydan|spotifyda|spotify\s+üzerinden|spotifay'?dan|spotifay'?da|spotify|spotifay)\s+(.+)",
            t,
        )
        if m_sp:
            q = re.sub(
                r"\b(şarkısını|şarkıyı|parçasını|parçayı|müziğini|müziği|albümünü|aç|çal|oynat|bul|ara)\b",
                " ",
                m_sp.group(1),
            )
            q = re.sub(r"\s+", " ", q).strip()
            if q:
                return CommandPlan(
                    summary=f"Spotify aranıyor: {q}",
                    steps=[ActionStep(tool="spotify_play", query=q)],
                )
        return CommandPlan(summary="Spotify açılıyor...", steps=[ActionStep(tool="open_app", target="spotify")])

    # 2) Çıkış
    if any(k in t for k in ["çıkış yap", "uygulamayı kapat", "programı kapat", "kapat kendini"]):
        return CommandPlan(summary="Uygulama kapatılıyor...", steps=[ActionStep(tool="exit")])

    # 3) Discord mesaj veya açma
    if "discord" in t:
        m_dc_msg = re.search(
            r"discord(?:'u|a|da)?\s+(?:aç\s+ve|açıp)?\s*(.+?)(?:'a|'e|'ya|'ye|a|e|ya|ye)?\s+(.+?)\s+(?:yaz|gönder|söyle|ilet)$",
            t,
        )
        if m_dc_msg:
            recipient = m_dc_msg.group(1).strip()
            message = m_dc_msg.group(2).strip().capitalize()
            should_send = any(w in t for w in ["gönder", "ilet", "yolla"])
            return CommandPlan(
                summary=f"Discord -> {recipient}: {message}",
                steps=[
                    ActionStep(tool="open_app", target="discord"),
                    ActionStep(tool="chat_message", target="discord", recipient=recipient, message=message, send=should_send, wait=2.2),
                ],
            )
        return CommandPlan(summary="Discord açılıyor...", steps=[ActionStep(tool="open_app", target="discord")])

    # 4) Medya oynat/duraklat/tam ekran
    if any(k in t for k in ["videoyu durdur", "şarkıyı durdur", "müziği durdur", "duraklat"]):
        return CommandPlan(summary="Medya duraklatılıyor...", steps=[ActionStep(tool="media_action", target="pause")])
    if any(k in t for k in ["videoyu oynat", "şarkıyı oynat", "müziği oynat", "devam ettir", "oynatmaya devam"]):
        return CommandPlan(summary="Medya oynatılıyor...", steps=[ActionStep(tool="media_action", target="play")])
    if "tam ekran" in t:
        return CommandPlan(summary="Tam ekran değiştiriliyor...", steps=[ActionStep(tool="media_action", target="fullscreen")])

    # 5) Ses kontrolü
    if any(k in t for k in ["sesi kapat", "ses kapat", "sessize al", "sessiz"]):
        return CommandPlan(summary="Ses kapatılıyor...", steps=[ActionStep(tool="volume", target="mute")])
    if any(k in t for k in ["sesi aç", "ses aç", "sesi yükselt", "sesi artır", "sesi arttır"]):
        amt = 12 if any(w in t for w in ["çok", "fazla", "tam"]) else (3 if "biraz" in t else 6)
        return CommandPlan(summary="Ses açılıyor...", steps=[ActionStep(tool="volume", target="up", amount=amt)])
    if any(k in t for k in ["sesi kıs", "ses kıs", "sesi azalt", "sesi düşür"]):
        amt = 12 if any(w in t for w in ["çok", "fazla", "tam"]) else (3 if "biraz" in t else 6)
        return CommandPlan(summary="Ses kısılıyor...", steps=[ActionStep(tool="volume", target="down", amount=amt)])

    # 6) Parlaklık
    if "parlaklık" in t:
        if any(w in t for w in ["artır", "arttır", "yükselt", "aç"]):
            return CommandPlan(summary="Parlaklık artırılıyor...", steps=[ActionStep(tool="brightness", target="up", amount=15)])
        if any(w in t for w in ["azalt", "düşür", "kıs"]):
            return CommandPlan(summary="Parlaklık azaltılıyor...", steps=[ActionStep(tool="brightness", target="down", amount=15)])
        return CommandPlan(summary="Parlaklık ayarları açılıyor...", steps=[ActionStep(tool="brightness", target="settings")])

    # 7) Arka plan / duvar kağıdı
    if any(k in t for k in ["arka plan", "duvar kağıdı", "duvar kağıdını"]):
        m_wp = re.search(r"(?:arka planı|duvar kağıdını)\s+(.+?)\s+(?:yap|değiştir)", t)
        if m_wp:
            return CommandPlan(summary="Arka plan değiştiriliyor...", steps=[ActionStep(tool="wallpaper", target=m_wp.group(1).strip())])
        return CommandPlan(summary="Arka plan ayarları açılıyor...", steps=[ActionStep(tool="wallpaper", target="settings")])

    # 8) Özellikler
    if any(k in t for k in ["özelliklerini aç", "özellikleri aç", "dosya özellikleri", "özellikler"]):
        return CommandPlan(summary="Özellikler açılıyor...", steps=[ActionStep(tool="hotkey", target="alt+enter")])

    # 9) Bilgisayardaki HERHANGİ bir dosya veya klasörü açma
    if any(w in t for w in ["dosyasını aç", "dosyayı aç", "klasörünü aç", "klasörü aç", "belgesini aç", "belgeyi aç", "resmini aç", "resmi aç", "pdf'i aç", "pdf'yi aç", "pdfi aç", "pdf aç"]):
        found_path = find_any_local_file(t)
        if found_path:
            return CommandPlan(summary=f"Açılıyor: {os.path.basename(found_path)}", steps=[ActionStep(tool="open_path", target=found_path)])

    # 10) Uygulama / program kapatma
    m_close = re.search(
        r"(.+?)\s+(?:uygulamasını\s+kapat|uygulamayı\s+kapat|programını\s+kapat|programı\s+kapat|oyununu\s+kapat|oyunu\s+kapat|penceresini\s+kapat|pencereyi\s+kapat|kapat)$",
        t,
    )
    if m_close and not any(x in t for x in ["sesi", "ses", "uygulamayı kapat", "programı kapat"]):
        raw_close = re.sub(r"\b(u|ü|ı|i|yu|yü|yı|yi)$", "", m_close.group(1).strip()).strip()
        return CommandPlan(summary=f"Kapatılıyor: {raw_close}", steps=[ActionStep(tool="close_app", target=raw_close)])

    # 11) YouTube SADECE açıkça youtube/video/bölüm/oynat/izle bağlamında tetiklenir
    # 11) YouTube: sadece "youtube aç" ise ana sayfa, video/içerik adı varsa arama/oynatma
    if re.search(r"\b(youtube|youtubeda|youtubedan|youtube'da|youtube'dan|youtubeyi|youtube'yi|youtube'u|video|videosu|videoyu|bölüm|bölümü|bölümünü|oynat|izle)\b", t):
        is_home_only = re.fullmatch(
            r"(?:youtube'?u|youtube'?yi|youtubeyi|youtube)?\s*(?:sitesini|siteyi|uygulamasını|uygulamayı)?\s*(?:aç|başlat|çalıştır)",
            t,
        ) is not None
        if is_home_only or t.strip() in ("youtube", "youtube aç", "youtube'u aç", "youtubeyi aç"):
            return CommandPlan(
                summary="YouTube açılıyor...",
                steps=[ActionStep(tool="open_url", target="https://www.youtube.com")],
            )

        q = re.sub(r"^(?:youtube'?da|youtube'?dan|youtubeda|youtubedan)\s+", "", t)
        q = re.sub(
            r"\b(youtube'?da|youtube'?dan|youtubeda|youtubedan|youtube'?u|youtube'?yi|youtubeyi|youtube|"
            r"videosunu|videoyu|bölümünü|bölümü|attığı\s+son\s+videoyu|son\s+videosunu|son\s+videoyu|aç|oynat|izle|ara)\b",
            " ",
            q,
        )
        q = re.sub(r"\s+", " ", q).strip()
        if q:
            return CommandPlan(summary=f"YouTube video açılıyor: {q}", steps=[ActionStep(tool="youtube_play", query=q)])
        return CommandPlan(
            summary="YouTube açılıyor...",
            steps=[ActionStep(tool="open_url", target="https://www.youtube.com")],
        )

    # 12) Genel "... aç / başlat / çalıştır" -> önce PC'de ara, yoksa tarayıcıda aç
    m_open = re.search(r"(.+?)\s+(?:aç|başlat|çalıştır)$", t)
    if m_open:
        raw_app = re.sub(
            r"\b(uygulamasını|uygulamayı|programını|programı|oyununu|oyunu|sitesini|siteyi|u|ü|ı|i|yu|yü|yı|yi)$",
            "",
            m_open.group(1).strip(),
        ).strip()
        if raw_app and len(raw_app.split()) <= 4 and not re.search(r"('dan|'da|şarkısını|şarkıyı|videosunu|videoyu|mesaj)", raw_app):
            return CommandPlan(summary=f"Açılıyor: {raw_app}", steps=[ActionStep(tool="open_app", target=raw_app)])

    return None


def plan_with_gemini(text: str, api_key: str) -> CommandPlan | None:
    if not api_key:
        return None
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=CommandPlan,
                temperature=0.1,
            ),
        )
        if response.text:
            return CommandPlan.model_validate_json(response.text)
    except Exception:
        return None
    return None


def execute_plan(plan: CommandPlan) -> tuple[bool, list[str]]:
    logs: list[str] = []
    for step in plan.steps:
        if step.wait > 0:
            time.sleep(min(step.wait, 3.0))

        tool = step.tool
        if tool == "exit":
            return False, ["Uygulama kapatılıyor..."]

        elif tool == "spotify_play":
            logs.append(play_spotify_song(step.query or step.target))

        elif tool == "youtube_play":
            q = (step.query or step.target).strip()
            vid_url = get_first_youtube_video_url(q) if q else None
            if vid_url:
                open_target(vid_url)
                logs.append(f"Video açıldı: {q}")
            elif q:
                open_target("https://www.youtube.com/results?search_query=" + urllib.parse.quote(q))
                logs.append(f"Arama açıldı: {q}")

        elif tool == "media_action":
            logs.append(run_media_action(step.target or "toggle"))

        elif tool == "open_path":
            path = step.target if os.path.exists(step.target) else find_any_local_file(step.target)
            if path and os.path.exists(path):
                _, msg = open_target(path)
                logs.append(msg)
            else:
                logs.append(f"Dosya bulunamadı: {step.target}")

        elif tool == "open_url":
            if step.target:
                _, msg = open_target(step.target)
                logs.append(msg)

        elif tool == "open_app":
            app = step.target.strip()
            exe, args = find_local_app(app)
            if exe:
                try:
                    if exe.lower().endswith(".lnk"):
                        os.startfile(exe)
                    else:
                        subprocess.Popen([exe, *args], shell=False)
                    logs.append(f"{app.title()} (PC) açıldı.")
                except Exception:
                    fb_url = resolve_browser_fallback_url(app)
                    open_target(fb_url)
                    logs.append(f"{app} PC'de açılamadı, tarayıcıda açıldı.")
            else:
                fb_url = resolve_browser_fallback_url(app)
                open_target(fb_url)
                if "google.com/search" in fb_url:
                    logs.append(f"{app} PC'de yok, tarayıcıda arandı.")
                else:
                    logs.append(f"{app} PC'de yok, tarayıcıda açıldı.")

        elif tool == "close_app":
            logs.append(close_local_app(step.target))

        elif tool == "brightness":
            logs.append(set_brightness(step.target or "settings", step.amount or 15))

        elif tool == "volume":
            logs.append(set_volume(step.target or "mute", step.amount or 6))

        elif tool == "wallpaper":
            logs.append(set_wallpaper(step.target))

        elif tool == "hotkey":
            keys = [x.strip() for x in step.target.split("+") if x.strip()]
            if keys:
                pyautogui.hotkey(*keys)
                logs.append(f"Kısayol: {'+'.join(keys)}")

        elif tool == "screenshot":
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = os.path.join(tempfile.gettempdir(), f"ekran_{stamp}.png")
            pyautogui.screenshot(out_path)
            logs.append(f"Ekran görüntüsü: {out_path}")

        elif tool == "chat_message":
            logs.append(send_platform_message(step.target, step.recipient, step.message, should_send=step.send))

    return True, logs


class VoiceWorker(QThread):
    status_changed = pyqtSignal(str)
    command_recognized = pyqtSignal(str)
    wave_updated = pyqtSignal(np.ndarray)
    exit_requested = pyqtSignal()

    def __init__(self, api_key: str = ""):
        super().__init__()
        self.running = True
        self.api_key = api_key
        self.recognizer = sr.Recognizer()
        self.noise_floor = 0.006

    def set_api_key(self, key: str) -> None:
        self.api_key = key.strip()

    def capture_utterance(self, silence_duration: float = 0.85, max_speech_duration: float = 7.5) -> np.ndarray:
        self.status_changed.emit("Dinleniyor...")
        pre_buffer: list[np.ndarray] = []
        speech_buffer: list[np.ndarray] = []
        speaking = False
        speech_start = 0.0
        last_voice = 0.0

        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=BLOCK_SIZE) as stream:
            while self.running:
                data, _ = stream.read(BLOCK_SIZE)
                samples = data[:, 0].astype(np.float32)
                norm = np.abs(samples) / 32768.0
                rms = float(np.sqrt(np.mean(norm ** 2)))
                now = time.monotonic()

                if not speaking:
                    self.noise_floor = 0.92 * self.noise_floor + 0.08 * min(rms, 0.05)

                threshold = max(0.008, self.noise_floor * 2.4)
                scale = max(threshold * 5.0, 0.04)
                chunks = np.array_split(norm, 32)
                levels = np.array([float(np.mean(c)) for c in chunks])
                if rms >= threshold or speaking:
                    self.wave_updated.emit(np.clip(levels / scale, 0.0, 1.0))
                else:
                    self.wave_updated.emit(np.zeros(32))

                if not speaking:
                    pre_buffer.append(samples)
                    if len(pre_buffer) > 5:
                        pre_buffer.pop(0)
                    if rms >= threshold:
                        speaking = True
                        speech_start = now
                        last_voice = now
                        speech_buffer.extend(pre_buffer)
                        pre_buffer.clear()
                        speech_buffer.append(samples)
                        self.status_changed.emit("Konuşma algılandı...")
                else:
                    speech_buffer.append(samples)
                    if rms >= threshold * 0.85:
                        last_voice = now
                    if (now - last_voice) >= silence_duration or (now - speech_start) >= max_speech_duration:
                        break

        self.wave_updated.emit(np.zeros(32))
        if not speech_buffer:
            return np.array([], dtype=np.int16)
        return np.clip(np.concatenate(speech_buffer), -32768, 32767).astype(np.int16)

    def run(self):
        while self.running:
            try:
                audio_np = self.capture_utterance()
            except Exception as e:
                self.status_changed.emit(f"Mikrofon: {e}")
                self.msleep(1200)
                continue

            if audio_np.size == 0 or not self.running:
                continue

            audio_data = sr.AudioData(audio_np.tobytes(), SAMPLE_RATE, 2)
            self.status_changed.emit("İşleniyor...")

            try:
                text = self.recognizer.recognize_google(audio_data, language="tr-TR").lower().strip()
                if not text:
                    continue
                self.command_recognized.emit(text)

                plan = fast_local_plan(text)
                if plan is None:
                    self.status_changed.emit("Planlanıyor...")
                    plan = plan_with_gemini(text, self.api_key)

                if plan is None:
                    self.status_changed.emit(f"Algılanamadı: '{text}'")
                    continue

                if plan.summary:
                    self.status_changed.emit(plan.summary)

                should_continue, logs = execute_plan(plan)
                if logs:
                    self.status_changed.emit(" → ".join(logs))

                if not should_continue:
                    self.exit_requested.emit()
                    break
            except sr.UnknownValueError:
                self.status_changed.emit("Anlaşılamadı.")
            except sr.RequestError:
                self.status_changed.emit("Ses servisi hatası.")

    def stop(self):
        self.running = False
        self.wait(1500)


class WaveCircleWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.levels = np.zeros(32, dtype=np.float32)
        self.phase = 0.0
        self.primary_color = QColor("#8B5CF6")
        self.bright_color = QColor("#C084FC")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(64, 64)

    def set_theme_colors(self, primary_hex: str, bright_hex: str) -> None:
        self.primary_color = QColor(primary_hex)
        self.bright_color = QColor(bright_hex)
        self.update()

    def set_levels(self, levels: np.ndarray) -> None:
        self.levels = levels
        self.phase += 0.35
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        radius = max(24.0, min(w, h) * 0.42)
        pen_w = 2 if radius < 55 else 3

        painter.setPen(QPen(self.primary_color, pen_w))
        painter.setBrush(QColor("#161622"))
        painter.drawEllipse(int(cx - radius), int(cy - radius), int(radius * 2), int(radius * 2))

        bar_count = len(self.levels)
        inner_width = radius * 1.42
        start_x = cx - inner_width / 2.0
        step = inner_width / max(bar_count - 1, 1)

        painter.setPen(QPen(self.bright_color, max(2, pen_w), Qt.SolidLine, Qt.RoundCap))

        for i, amp in enumerate(self.levels):
            carrier = abs(math.sin(self.phase + i * 0.45))
            dynamic_amp = max(0.06, min(1.0, float(amp) * (0.5 + 0.8 * carrier)))
            half_height = dynamic_amp * (radius * 0.54)
            x = start_x + i * step
            painter.drawLine(int(x), int(cy - half_height), int(x), int(cy + half_height))


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        cfg = load_config()
        self.api_key = cfg["api_key"]
        self.current_theme = cfg["theme"] if cfg["theme"] in THEMES else "Mor"
        self.collapsed = False
        self._drag_pos = None

        self.setWindowTitle("Sesli Kontrol")
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, False)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(10, 8, 10, 10)
        self.main_layout.setSpacing(8)

        top_bar = QHBoxLayout()
        top_bar.setSpacing(6)

        self.title_lbl = QLabel("Sesli Kontrol")
        self.title_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES.keys()))
        self.theme_combo.setCurrentText(self.current_theme)
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        self.theme_combo.setMaximumWidth(95)

        self.toggle_btn = QPushButton("—")
        self.toggle_btn.setToolTip("Aç / Kapat")
        self.toggle_btn.setFixedSize(28, 26)
        self.toggle_btn.clicked.connect(self.toggle_collapse)

        self.close_btn = QPushButton("✕")
        self.close_btn.setToolTip("Çıkış")
        self.close_btn.setFixedSize(28, 26)
        self.close_btn.clicked.connect(self.close)

        top_bar.addWidget(self.title_lbl)
        top_bar.addWidget(self.theme_combo)
        top_bar.addWidget(self.toggle_btn)
        top_bar.addWidget(self.close_btn)

        self.body_widget = QWidget()
        self.body_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        body_layout = QVBoxLayout(self.body_widget)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(8)

        self.wave_widget = WaveCircleWidget()
        self.status_label = QLabel(
            "API aktif" if self.api_key else "Yerel mod aktif"
        )
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setWordWrap(True)

        self.cmd_label = QLabel("Son komut: -")
        self.cmd_label.setObjectName("CmdLabel")
        self.cmd_label.setAlignment(Qt.AlignCenter)
        self.cmd_label.setWordWrap(True)

        self.key_btn = QPushButton("API Anahtarı")
        self.key_btn.clicked.connect(self.prompt_api_key)

        body_layout.addWidget(self.wave_widget)
        body_layout.addWidget(self.status_label)
        body_layout.addWidget(self.cmd_label)
        body_layout.addWidget(self.key_btn)

        self.main_layout.addLayout(top_bar)
        self.main_layout.addWidget(self.body_widget)

        self.apply_theme(self.current_theme)
        self.set_expanded_geometry()

        self.worker = VoiceWorker(api_key=self.api_key)
        self.worker.status_changed.connect(self.status_label.setText)
        self.worker.command_recognized.connect(self.on_command)
        self.worker.wave_updated.connect(self.wave_widget.set_levels)
        self.worker.exit_requested.connect(self.close)
        self.worker.start()

    def move_to_bottom_right(self, w: int, h: int) -> None:
        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            x = avail.right() - w - 12
            y = avail.bottom() - h - 12
            self.move(max(avail.left(), x), max(avail.top(), y))

    def set_expanded_geometry(self) -> None:
        self.collapsed = False
        self.body_widget.show()
        self.toggle_btn.setText("—")
        self.setMinimumSize(250, 270)
        w, h = 320, 390
        self.resize(w, h)
        self.move_to_bottom_right(w, h)

    def set_collapsed_geometry(self) -> None:
        self.collapsed = True
        self.body_widget.hide()
        self.toggle_btn.setText("⊞")
        self.setMinimumSize(220, 44)
        w, h = 250, 48
        self.resize(w, h)
        self.move_to_bottom_right(w, h)

    def toggle_collapse(self) -> None:
        if self.collapsed:
            self.set_expanded_geometry()
        else:
            self.set_collapsed_geometry()

    def apply_theme(self, theme_name: str) -> None:
        t = THEMES.get(theme_name, THEMES["Mor"])
        self.wave_widget.set_theme_colors(t["primary"], t["bright"])
        self.setStyleSheet(f"""
            QWidget {{
                background-color: #0E0E16;
                color: #F3F4F6;
                font-family: Segoe UI, Arial, sans-serif;
            }}
            QWidget#MainWindow, QWidget {{
                border: 1px solid {t["primary"]};
            }}
            QLabel {{
                border: none;
            }}
            QLabel#StatusLabel {{
                color: {t["soft"]};
                font-size: 12px;
            }}
            QLabel#CmdLabel {{
                color: #9CA3AF;
                font-size: 11px;
            }}
            QComboBox {{
                background-color: {t["btn_bg"]};
                color: {t["btn_fg"]};
                border: 1px solid {t["primary"]};
                border-radius: 5px;
                padding: 2px 6px;
                font-size: 11px;
            }}
            QPushButton {{
                background-color: {t["btn_bg"]};
                color: {t["btn_fg"]};
                border: 1px solid {t["primary"]};
                border-radius: 6px;
                padding: 5px 10px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {t["btn_hover"]};
            }}
        """)

    def on_theme_changed(self, theme_name: str) -> None:
        self.current_theme = theme_name
        self.apply_theme(theme_name)
        save_config(self.api_key, self.current_theme)

    def prompt_api_key(self) -> None:
        key, ok = QInputDialog.getText(
            self,
            "Gemini API Anahtarı",
            "Gemini API anahtarını girin:",
            QLineEdit.Password,
            self.api_key,
        )
        if ok:
            self.api_key = key.strip()
            save_config(self.api_key, self.current_theme)
            self.worker.set_api_key(self.api_key)
            self.status_label.setText("API kaydedildi." if self.api_key else "Yerel mod aktif.")

    def on_command(self, text: str) -> None:
        self.cmd_label.setText(f"Son komut: {text}")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        event.accept()

    def closeEvent(self, event):
        self.worker.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())