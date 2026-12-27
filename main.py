import threading, sys, yaml, os, re, shutil, logging, subprocess
from pynput import keyboard
from pynput.keyboard import Key
import soundfile
from pykokoro import KokoroSynthesizer, SynthesisConfig
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QInputDialog, QWidget, QDialog, QMessageBox, QErrorMessage, QComboBox, QVBoxLayout, QDialogButtonBox, QLabel
from PySide6.QtGui import QAction, QIcon
from PySide6.QtCore import QObject, Signal, QTimer

if getattr(sys,"frozen",False):
    DATA_PATH = os.path.dirname(sys.executable)
else:
    DATA_PATH = os.path.dirname(os.path.abspath(__file__))

CONF_PATH = os.path.join(DATA_PATH,"config.yaml")
LOG_PATH = os.path.join(DATA_PATH,"discord-tts.log")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", filename=LOG_PATH, filemode="a", encoding="utf-8")

logging.info(f"{"="*20} New Instance {"="*20}")

VOICES = ["af_heart", "af_bella", "af_nicole", "af_aoede", "af_kore", "af_sarah", "af_nova", "af_sky", "af_alloy", "af_jessica", "af_river", "am_michael", "am_fenrir", "am_puck", "am_echo", "am_eric", "am_liam", "am_onyx", "am_santa", "am_adam", "bf_emma", "bf_isabella", "bf_alice", "bf_lily", "bm_george", "bm_fable", "bm_lewis", "bm_daniel", "ef_dora", "em_alex", "em_santa", "ff_siwis", "hf_alpha", "hf_beta", "hm_omega", "hm_psi", "if_sara", "im_nicola", "jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo", "pf_dora", "pm_alex", "pm_santa", "zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang"]

def open_in_def_app(path:str):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        env = os.environ.copy()
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
        else:
            env.pop("LD_LIBRARY_PATH", None)
        subprocess.Popen(["open",path] if sys.platform == "darwin" else ["xdg-open",path],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)

def write_def_conf():
    global conf
    with open(CONF_PATH, "w") as f:
        f.write(
"""# (Incomplete) list of special keys:
#   -   <ctrl>  :   Control
#   -   <alt>   :   Alt/Option (mac)
#   -   <cmd>   :   Windows Key/Super/Meta/CMD (mac)

# Separate each key with a plus.
Prompt Hotkey: <ctrl>+<alt>+h
Quit Hotkey: <ctrl>+<alt>+x

# List of special keys: 'alt', 'alt_l', 'alt_r', 'alt_gr', 'backspace', 'caps_lock', 'cmd', 'cmd_l', 'cmd_r', 'ctrl', 'ctrl_l', 'ctrl_r', 'delete', 'down', 'end', 'enter', 'esc', 'f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8', 'f9', 'f10', 'f11', 'f12', 'f13', 'f14', 'f15', 'f16', 'f17', 'f18', 'f19', 'f20', 'home', 'left', 'page_down', 'page_up', 'right', 'shift', 'shift_l', 'shift_r', 'space', 'tab', 'up', 'media_play_pause', 'media_stop', 'media_volume_mute', 'media_volume_down', 'media_volume_up', 'media_previous', 'media_next', 'insert', 'menu', 'num_lock', 'pause', 'print_screen', 'scroll_lock'
Soundboard Hotkey:
  - ctrl_l
  - alt_l
  - ctrl_r
  - alt_r

# Set this to the same as it is at the end of line 5 in `setup.sh`/`setup.bat`.
# Don't change it if you didn't change it the setup script.
TTS Voice:"""+VOICES[0])
    conf = {}

if not os.path.exists(CONF_PATH):
    write_def_conf()
else:
    with open(CONF_PATH, "r") as f:
        conf = yaml.safe_load(f)

if conf is None:
    write_def_conf()

PROMPT_HOTKEY = conf.get("Prompt Hotkey") or "<ctrl>+<alt>+h"
QUIT_HOTKEY = conf.get("Quit Hotkey") or "<ctrl>+<alt>+x"
VOICE_HOTKEY = conf.get("Change Voice Hotkey") or "<ctrl>+<alt>+v"
SOUNDBOARD_HOTKEY = conf.get("Soundboard Hotkey") or [
    "ctrl_l",
    "alt_l",
    "ctrl_r",
    "alt_r"
]
SOUNDBOARD_HOTKEY = SOUNDBOARD_HOTKEY.copy()
TTS_VOICE = conf.get("TTS Voice") or VOICES[0]

for i, k in enumerate(SOUNDBOARD_HOTKEY):
    SOUNDBOARD_HOTKEY[i] = getattr(Key,k,k)

class Bridge(QObject):
    trigger = Signal()
    switch = Signal()

class ComboInputDialog(QDialog):
    def __init__(self, items:list[str], title:str, label:str, parent=None, selected:str=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.selected = None
        if not selected: selected = items[0]
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel(label))
        
        self.combo = QComboBox()
        self.combo.addItems(items)
        layout.addWidget(self.combo)
        self.combo.setCurrentText(selected)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def getSelected(self):
        if self.exec() == QDialog.DialogCode.Accepted:
            return self.combo.currentText(), True
        return None, False

voice:KokoroSynthesizer = None

def upd_voice(t:str):
    global TTS_VOICE, voice
    TTS_VOICE = t
    voice = KokoroSynthesizer(SynthesisConfig(voice=t))
    conf["TTS Voice"] = t
    with open(CONF_PATH,"w") as f:
        yaml.safe_dump(conf,f)

app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
APP_ICON = QIcon(os.path.join(DATA_PATH,"Discord-TTS-tray.png"))
app.setWindowIcon(APP_ICON)
bridge = Bridge()
win = QWidget()
win.hide()
tray = QSystemTrayIcon(APP_ICON,parent=app)
menu = QMenu("Discord-TTS")
voice = KokoroSynthesizer(SynthesisConfig(voice=TTS_VOICE))
kb = keyboard.Controller()
debounce = False

warming_popup = QMessageBox(QMessageBox.Icon.Information,"Discord-TTS","",QMessageBox.StandardButton.NoButton)

def press_hotkey(l:list[Key]):
    for x in l:
        kb.press(x)
    for i in range(len(l)-1,-1,-1):
        kb.release(l[i])

def rdb():
    global debounce
    debounce = False

def sanitize_filename(name:str,replace:str="_") -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1F]',replace,name.lower()).rstrip(" .")
    if name in {"",".",".."}: name = replace
    return name

def run():
    try:
        t,r = QInputDialog.getText(win,"Discord-TTS","Text to speak:")
        if not os.path.exists(os.path.join(DATA_PATH,"tts_cache")):
            os.mkdir(os.path.join(DATA_PATH,"tts_cache"))
        if r and t != "":
            file_name = f"{sanitize_filename(f"{TTS_VOICE}_{t}")}.wav"
            file_path = os.path.join(DATA_PATH,"tts_cache",file_name)
            output_path = os.path.join(DATA_PATH,"output.wav")
            if len(file_path) > 255:
                file_path = os.path.join(DATA_PATH,"output.wav")
            if not os.path.exists(file_path) and file_path != output_path:
                print("Generating...")
                logging.info(f"Synthesizing audio file from voice {TTS_VOICE}...")
                try:
                    result = voice.synthesize_text(t, language="en-us")
                except Exception as e:
                    logging.error(str(e))
                    QErrorMessage.showMessage(str(e))
                print("Done!")
                logging.info("Done synthesizing audio!")
                soundfile.write(file_path, result.audio, result.sample_rate)
            else:
                print("Loading from cache...")
                logging.info("Loading from cache...")
            if file_path != output_path:
                logging.info(f"Copying file to {os.path.join(DATA_PATH,"output.wav")}...")
                shutil.copy2(file_path,output_path)
                logging.info("Done copying file!")
            logging.info("Playing audio...")
            QTimer.singleShot(1,lambda: press_hotkey(SOUNDBOARD_HOTKEY))
            logging.info("Executed play hotkey.")
    except Exception as e:
        logging.error(str(e))
        QErrorMessage.showMessage(str(e))
    threading.Timer(.2,rdb).start()

def sw_voice():
    t, r = ComboInputDialog(VOICES,"Discord-TTS","Select a voice:",win,TTS_VOICE).getSelected()
    if not r: return
    upd_voice(t)
    warmup()

bridge.trigger.connect(run)
bridge.switch.connect(sw_voice)

def prompt():
    global debounce
    if debounce: return
    debounce = True
    bridge.trigger.emit()

def open_conf():
    open_in_def_app(CONF_PATH)

def open_log():
    open_in_def_app(LOG_PATH)

def switch_voice():
    bridge.switch.emit()

def clear_cache():
    print("Clearing cache...")
    logging.info("Clearing cache...")
    if not os.path.exists(os.path.join(DATA_PATH,"tts_cache")):
        logging.error("TTS Cache does not yet exist!")
        QMessageBox.critical(app,"Discord-TTS","TTS Cache does not yet exist!",QMessageBox.StandardButton.Abort)
        return
    try:
        shutil.rmtree(os.path.join(DATA_PATH,"tts_cache"))
        logging.info("Successfully cleared TTS Cache!")
        QMessageBox.information(app,"Discord-TTS","Successfully cleared TTS Cache!")
    except Exception as e:
        logging.error(str(e))
        QErrorMessage.showMessage(str(e))

def stop():
    global kb
    if h:
        h.stop()
    if thread.is_alive():
        thread.join(timeout=1)
    del kb
    app.quit()

menu_prompt = QAction("Speak...")
menu_prompt.triggered.connect(prompt)
menu_conf = QAction("Open Config")
menu_conf.triggered.connect(open_conf)
menu_log = QAction("Open Log")
menu_log.triggered.connect(open_log)
menu_switch = QAction("Switch Voice...")
menu_switch.triggered.connect(switch_voice)
menu_clear_cache = QAction("Clear TTS Cache")
menu_clear_cache.triggered.connect(clear_cache)
menu_quit = QAction("Quit")
menu_quit.triggered.connect(stop)
menu.addActions([menu_prompt,menu_switch,menu_conf,menu_log,menu_quit])

tray.setContextMenu(menu)
tray.show()

def main():
    global h
    h = keyboard.GlobalHotKeys({
        PROMPT_HOTKEY: prompt,
        QUIT_HOTKEY: stop,
        VOICE_HOTKEY: switch_voice
    })
    h.start()
    h.join()

thread = threading.Thread(target=main, daemon=True)
thread.start()

def warmup():
    logging.info("[WARMUP] Preparing TTS Engine...")
    warming_popup.setStandardButtons(QMessageBox.StandardButton.NoButton)
    warming_popup.setText("Preparing TTS Engine...")
    warming_popup.show()
    def warmup2():
        try:
            voice.synthesize_text("Hi.", language="en-us") # Warm-up voice
        except Exception as e:
            logging.error(str(e))
            QErrorMessage.showMessage(str(e))
        logging.info("Finished preparing TTS engine!")
        warming_popup.hide()
        warming_popup.setStandardButtons(QMessageBox.StandardButton.Ok)
        warming_popup.setText("Finished preparing TTS engine!")
        warming_popup.show()
    QTimer.singleShot(100,warmup2)

QTimer.singleShot(100,warmup)

sys.exit(app.exec())
