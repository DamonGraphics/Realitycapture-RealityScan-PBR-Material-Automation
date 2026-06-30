from importlib.resources import path
import os
import subprocess
from pathlib import Path
import json
from unittest import result
from venv import create
import configparser



#Base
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




def run_rc(commands):

    cmd = [RC_EXE]

    for c in commands:
        cmd.append(c)

    print(" ".join(cmd))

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
    


def init_state(folders):
    data = {}

    for folder in folders:
        data[folder.name] = {
            "Scann": False,
            "Blender": False,
            "reproject": False
        }

    json_path = Path(ROOT_FOLDER) / "state.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    print("Neue State Datei erstellt:", json_path)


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




state = load_state()

for folder in folders:

    print("=" * 60)
    print("Bearbeite:", folder.name)

    project = folder / f"{folder.name}.rcproj"
    export_file = folder / f"{folder.name}.{EXPORT_FORMAT}"
    images = str(folder)

    # =========================
    # 1. REALITYCAPTURE STEP
    # =========================
    if state.get(folder.name, {}).get("Scann", True):
        print("RealityCapture Schritt übersprungen.")
    else:
        print("Starte RealityCapture...")

        commands_RTCFIRST = [
            "-stdConsole",
            "-newScene",
            "-save",
            str(project),
            "-addFolder",
            images,
            "-align",
            "-calculateHighModel",
            "-simplify",
            str(TARGET_POLYS),
            "-unwrap",
            "-calculateTexture",
            "-exportModel",
            "Model 2",
            str(folder / (folder.name + ".obj")),
            "-save",
            str(project),
            "-quit"
        ]

        run_rc(commands_RTCFIRST)

        state[folder.name]["Scann"] = True
        save_state(state)

    # =========================
    # 2. BLENDER STEP
    # =========================
    if state.get(folder.name, {}).get("Blender", True):
        print("Blender Schritt übersprungen.")
    else:
        print("Starte Blender...")

        commands_blender = [
            "--background",
            "--python",
            str(SCRIPT),
            "--",
            str(export_file),
            str(offset)
        ]

        run_blender(commands_blender)

        state[folder.name]["Blender"] = True
        save_state(state)

    # =========================
    # 3. REPROJECT STEP
    # =========================
    if state.get(folder.name, {}).get("reproject", True):
        print("Reproject Schritt übersprungen.")
    else:
        print("Starte Reproject...")
        color_xml = config.get("RECAPTURE", "Color_Reproject")
        info_xml = config.get("RECAPTURE", "Info_Reproject")

        
        commands_RTSECOND = [
            "-stdConsole",
            "-load",
            str(project),
            "-importModel",
            str(folder / "Grid.obj"),

            "-reprojectTexture", "Model 2",  "Model 3", str(color_xml),
            "-reprojectTexture", "Model 1",  "Model 3", str(info_xml),

            

            "-exportModel",
            "Model 3", 
            str(folder / (folder.name + "_textures" + ".obj")),
            "-save",
            str(project),
            "-quit"
        ]

        run_rc(commands_RTSECOND)

        state[folder.name]["reproject"] = True
        save_state(state)

print("Alle Projekte abgeschlossen.")


state_file = Path(ROOT_FOLDER) / "state.json"

if state_file.exists():
    state_file.unlink()
    print("State Datei gelöscht → Projekt abgeschlossen & zurückgesetzt")





