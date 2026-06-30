from asyncio import log
import cmd
from pathlib import Path
import PIL 
import numpy 
import os
import webview
import configparser
import json
import subprocess
import sys
from webview import state






# =========================
# CONFIG LOAD
# =========================
config = configparser.ConfigParser()
config.read("config.ini")


# =========================
# BASE
# =========================
ROOT_FOLDER = config.get("BASE", "ROOT_FOLDER")
surface_type = config.get("BASE", "surface_type", fallback="Auto")
offset = config.getint("BASE", "offset", fallback=2)


# =========================
# REALITYCAPTURE
# =========================
RC_EXE = config.get("RECAPTURE", "RC_EXE")
TARGET_POLYS = config.getint("RECAPTURE", "TARGET_POLYS")
EXPORT_FORMAT = config.get("RECAPTURE", "EXPORT_FORMAT")


# =========================
# BLENDER
# =========================
Blender_EXE = config.get("BLENDER", "Blender_EXE")

SCRIPT = Path(__file__).parent / config.get(
    "BLENDER",
    "SCRIPT",
    fallback="scr/blender_Script.py"
)




Config_Path = "./config.ini"

# =========================
# FUNCTIONS
# =========================

window = None

class ConsoleRedirect:
    def __init__(self, window):
        self.window = window

    def write(self, message):
        message = message.strip()
        if message:
            try:
                self.window.evaluate_js(
                    f"window.appendConsole({json.dumps(message)})"
                )
            except:
                pass

    def flush(self):
        pass



def run_rc(commands):
    cmd = [RC_EXE] + list(map(str, commands))

    print(" ".join(map(str, cmd)))

    result = subprocess.run(cmd)

    if result.returncode != 0:
        raise RuntimeError("RealityCapture Fehler")


def run_blender(commands):
    cmd = [Blender_EXE] + commands

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        raise RuntimeError(f"Blender Fehler ({result.returncode})")


# =========================
# STATE INIT
# =========================
def init_state(folders):
    data = {}

    for folder in folders:
        data[folder.name] = {
            "scann": False,
            "blender": False,
            "reproject": False,
            "done": False
        }

    json_path = Path(ROOT_FOLDER) / "state.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    print("Neue State Datei erstellt:", json_path)




def load_config():
    config = configparser.ConfigParser()
    config.read(Config_Path)
    return config

def save_config(config):
    with open(Config_Path, "w") as configfile:
        config.write(configfile)
    


folders = [
    f for f in Path(ROOT_FOLDER).iterdir()
    if f.is_dir()
]


def load_state():
    json_path = Path(ROOT_FOLDER) / "state.json"

    if not json_path.exists():
        print("Keine State Datei gefunden → neues Projekt wird erstellt")
        init_state(folders)

    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    json_path = Path(ROOT_FOLDER) / "state.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=4)

    print("State Datei aktualisiert:", json_path)


def reset_state_default():
    init_state(folders)
    print("State zurückgesetzt.")


def run_reconstruction(folder, state):
    print("Starte RealityCapture...")
    print("="*60)
    print("Bearbeite:", folder.name)

    project = folder / f"{folder.name}.rcproj"

    commands = [
        "-stdConsole",
        "-newScene",
        "-save", str(project),
        "-addFolder", str(folder),
        "-align",
        "-calculateHighModel",
        "-simplify", str(TARGET_POLYS),
        "-unwrap",
        "-calculateTexture",
        "-exportModel",
        "Model 2",
        str(folder / f"{folder.name}.obj"),
        "-save", str(project),
        "-quit"
    ]

    run_rc(commands)

    state[folder.name]["scann"] = True
    save_state(state)


def run_blender_step(folder, state):

    print("Starte Blender...")
    print ("="*60)
    print("Bearbeite:", folder.name)
    export_file = folder / f"{folder.name}.{EXPORT_FORMAT}"

    commands = [
        "--background",
        "--python",
        str(SCRIPT),
        "--",
        str(export_file),
        str(offset)
    ]

    run_blender(commands)

    state[folder.name]["blender"] = True
    save_state(state)


def run_reprojection(folder, state):

    print("Starte Reprojection...")
    print("="*60)
    print("Bearbeite:", folder.name)
    project = folder / f"{folder.name}.rcproj"


    color_xml = Path(__file__).parent / config.get("RECAPTURE", "color_reproject")

    info_xml = Path(__file__).parent / config.get("RECAPTURE", "info_reproject")


    commands = [
        "-stdConsole",
        "-load",
        str(project),
        "-importModel",
        str(folder / "Grid.obj"),
        "-reprojectTexture",
        "Model 2",
        "Model 3",
        str(color_xml),
        "-reprojectTexture",
        "Model 1",
        "Model 3",
        str(info_xml),

        "-exportModel",
        "Model 3",
        str(folder / f"{folder.name}_textures.obj"),
        "-save",
        str(project),
        "-quit"
    ]

    run_rc(commands)

    state[folder.name]["reproject"] = True
    save_state(state)


def done(folder, state):
    if state[folder.name]["scann"] and state[folder.name]["blender"] and state[folder.name]["reproject"]:
        print("Bearbeitung abgeschlossen:", folder.name)
    else:
        print("Bearbeitung noch nicht abgeschlossen:", folder.name)

def process_all(folder,
                   reconstruction=True,
                   blender=True,
                   reproject=True):

    print("=" * 50)
    print(folder.name)

    state = load_state()

    if reconstruction:
        run_reconstruction(folder, state)

    if blender:
        run_blender_step(folder, state)

    if reproject:
        run_reprojection(folder, state)





class API:




    def get_projects(self):
        state = load_state()
        projects = []

        for folder in folders:
            s = state.get(folder.name, {})

            projects.append({
                "name": folder.name,
                "enabled": True,
                "scan": s.get("scann", False),
                "blender": s.get("blender", False),
                "reproject": s.get("reproject", False),
                "done": (
                    s.get("scann", False)
                    and s.get("blender", False)
                    and s.get("reproject", False)
                )
            })

        return projects   # 🔥 WICHTIG!!!


    def get_config(self):
        config = load_config()

        return {
            "ROOT_FOLDER": config.get("BASE", "ROOT_FOLDER"),
            "RC_EXE": config.get("RECAPTURE", "RC_EXE"),
            "Blender_EXE": config.get("BLENDER", "Blender_EXE"),
            "TARGET_POLYS": config.getint("RECAPTURE", "TARGET_POLYS"),
            "offset": config.getint("BASE", "offset"),
            "EXPORT_FORMAT": config.get("RECAPTURE", "EXPORT_FORMAT")
        }


    def save_config(self, config_data):
        config = load_config()

        config.set("BASE", "ROOT_FOLDER", config_data["ROOT_FOLDER"])
        config.set("BASE", "surface_type", config_data.get("surface_type", "Auto"))
        config.set("BASE", "offset", str(config_data["offset"]))

        config.set("RECAPTURE", "RC_EXE", config_data["RC_EXE"])
        config.set("RECAPTURE", "TARGET_POLYS", str(config_data["TARGET_POLYS"]))
        config.set("RECAPTURE", "EXPORT_FORMAT", config_data["EXPORT_FORMAT"])

        config.set("BLENDER", "Blender_EXE", config_data["Blender_EXE"])
        config.set("BLENDER", "SCRIPT", config_data["SCRIPT"])

        save_config(config)
        return "saved"


    def run_pipeline(self, projects):

        state = load_state()

        for p in projects:

            if not p.get("enabled", False):
                continue

            folder = Path(ROOT_FOLDER) / p["name"]

            if p.get("reconstruction"):
                run_reconstruction(folder, state)

            if p.get("blender"):
                run_blender_step(folder, state)

            if p.get("reprojection"):
                run_reprojection(folder, state)

        return "ok"


    def reset_state(self):
        reset_state_default()
        return "reset"


if __name__ == "__main__":

    window = webview.create_window(
      "Material Automation",
        "./Frontend/index.html",
       js_api=API(),
       


)


webview.start(debug=False, gui="edgehtml", http_server=True)