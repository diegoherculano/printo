"""
Screenshot Tool - MVP
Captura tela com Ctrl+Shift+S, salva PNG e copia caminho no clipboard.
Roda em background no system tray.
"""

import json
import os
import subprocess
from datetime import datetime
from tkinter import Tk, Canvas
import threading
import keyboard
import mss
from PIL import Image
import pyperclip

try:
    from pystray import Icon, Menu, MenuItem
    HAS_PYSTRAY = True
except ImportError:
    HAS_PYSTRAY = False

CONFIG_FILE = "config.json"
SAVE_FOLDER_DEFAULT = os.path.join(os.path.expanduser("~"), "Screenshots")


def load_config():
    """Carrega config.json ou cria um novo com caminho padrao."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    config = {"save_path": SAVE_FOLDER_DEFAULT, "wsl": False, "hotkey": ["ctrl", "shift", "s"]}
    save_config(config)
    return config


def save_config(config):
    """Salva configuracao no config.json."""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def get_hotkey_string():
    """Retorna string de hotkey lida do config.
    Teclas validas: ctrl, shift, alt, win
    Exemplo config: ["ctrl", "shift", "s"] = Ctrl+Shift+S
    Para Win+Shift+W use: ["win", "shift", "w"]"""
    config = load_config()
    hotkey = config.get("hotkey", ["ctrl", "shift", "s"])
    return "+".join(hotkey)


def ensure_save_folder():
    """Cria pasta de save se nao existir."""
    config = load_config()
    path = config.get("save_path", SAVE_FOLDER_DEFAULT)
    if not os.path.exists(path):
        os.makedirs(path)
    return path


def windows_to_wsl_path(windows_path):
    """Converte caminho Windows para formato WSL (/mnt/c/...)."""
    if windows_path[1] == ":":
        drive = windows_path[0].lower()
        rest = windows_path[2:].replace("\\", "/")
        return f"/mnt/{drive}{rest}"
    return windows_path


def capture_screen(x1, y1, x2, y2):
    """Captura area da tela usando mss e retorna imagem Pillow."""
    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)

    if width < 10 or height < 10:
        return None

    with mss.mss() as sct:
        monitor = {"left": left, "top": top, "width": width, "height": height}
        screenshot = sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
        return img


def save_image(img):
    """Salva imagem PNG com timestamp e retorna caminho completo."""
    folder = ensure_save_folder()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"screenshot_{timestamp}.png"
    filepath = os.path.join(folder, filename)
    img.save(filepath, "PNG")
    return filepath


def copy_to_clipboard(filepath):
    """Copia caminho do arquivo para clipboard, convertendo para WSL se necessario."""
    config = load_config()
    if config.get("wsl", False):
        filepath = windows_to_wsl_path(filepath)
    pyperclip.copy(filepath)


def show_overlay():
    """Mostra overlay fullscreen para selecao de area. Retorna coordenadas ou None."""
    root = Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-alpha", 0.3)
    root.configure(bg="black")

    canvas = Canvas(root, cursor="cross", bg="black", highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    x1, y1, x2, y2 = 0, 0, 0, 0
    started = False
    rect_id = None

    def on_mouse_down(event):
        nonlocal x1, y1, started
        started = True
        x1, y1 = event.x, event.y

    def on_mouse_move(event):
        nonlocal x2, y2, rect_id
        if not started:
            return
        x2, y2 = event.x, event.y

        if rect_id:
            canvas.delete(rect_id)
        rect_id = canvas.create_rectangle(x1, y1, x2, y2, outline="red", width=2)

    def on_mouse_up(event):
        nonlocal x2, y2, started
        started = False
        x2, y2 = event.x, event.y
        root.quit()

    def on_key(event):
        nonlocal x1, y1, x2, y2
        if event.keysym == "Escape":
            x1 = y1 = x2 = y2 = 0
            root.quit()

    canvas.bind("<ButtonPress-1>", on_mouse_down)
    canvas.bind("<B1-Motion>", on_mouse_move)
    canvas.bind("<ButtonRelease-1>", on_mouse_up)
    root.bind("<KeyPress-Escape>", on_key)

    root.focus_force()
    root.mainloop()

    root.destroy()

    final_x1 = min(x1, x2)
    final_y1 = min(y1, y2)
    final_x2 = max(x1, x2)
    final_y2 = max(y1, y2)

    if final_x2 - final_x1 > 10 and final_y2 - final_y1 > 10:
        return (final_x1, final_y1, final_x2, final_y2)
    return None


def take_screenshot():
    """Funcao executada quando hotkey e detectada."""
    coords = show_overlay()
    if coords:
        x1, y1, x2, y2 = coords
        img = capture_screen(x1, y1, x2, y2)
        if img:
            filepath = save_image(img)
            copy_to_clipboard(filepath)


def open_config():
    """Abre config.json no Notepad."""
    config_path = os.path.abspath(CONFIG_FILE)
    subprocess.Popen(["notepad.exe", config_path])


def create_tray_icon(stop_event):
    """Cria icone no system tray."""
    icon_path = os.path.join(os.path.dirname(__file__), "icon.png")

    if not os.path.exists(icon_path):
        img = Image.new("RGB", (64, 64), color=(100, 150, 200))
        img.save(icon_path)

    icon = Icon("Screenshot Tool")
    icon.icon = Image.open(icon_path)
    icon.menu = Menu(
        MenuItem("Config", lambda: open_config()),
        MenuItem("Sair", lambda: stop_event.set())
    )

    def run_icon():
        icon.run()

    thread = threading.Thread(target=run_icon, daemon=True)
    thread.start()


def main():
    """Loop principal aguardando hotkey."""
    config = load_config()
    save_path = config.get("save_path", SAVE_FOLDER_DEFAULT)
    hotkey_str = get_hotkey_string()

    if not os.path.exists(save_path):
        os.makedirs(save_path)

    print(f"[Screenshot Tool] Started. Press {'+'.join(config.get('hotkey', ['ctrl','shift','s'])).upper()} to capture.")
    print(f"[Screenshot Tool] Save folder: {save_path}")
    print(f"[Screenshot Tool] WSL mode: {config.get('wsl', False)}")

    stop_event = threading.Event()

    if HAS_PYSTRAY:
        create_tray_icon(stop_event)
    else:
        print("[Warning] pystray not installed. Run: pip install pystray")

    def wait_hotkey():
        while not stop_event.is_set():
            keyboard.wait(hotkey_str)
            try:
                take_screenshot()
            except Exception as e:
                print(f"[Error] {e}")

    thread = threading.Thread(target=wait_hotkey, daemon=True)
    thread.start()

    while not stop_event.is_set():
        stop_event.wait(1)


if __name__ == "__main__":
    main()