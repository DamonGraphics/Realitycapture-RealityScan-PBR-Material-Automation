import os
import subprocess
from pathlib import Path


RC_EXE = r"C:\Program Files\Epic Games\RealityScan_2.2\RealityScan.exe"

Blender_EXE = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"

ROOT_FOLDER = r"H:\Coding\RC Automation scripts\ScanLib"

TARGET_POLYS = 5_000_000

EXPORT_FORMAT = "obj"



def run_rc(commands):

    cmd = [RC_EXE]

    for c in commands:
        cmd.append(c)

    print(" ".join(cmd))

    result = subprocess.run(cmd)

    if result.returncode != 0:
        raise RuntimeError("RealityCapture Fehler")


folders = [
    f for f in Path(ROOT_FOLDER).iterdir()
    if f.is_dir()
]


for folder in folders:

    print("="*60)
    print("Bearbeite:", folder.name)

    project = folder / f"{folder.name}.rcproj"

    export_file = folder / f"{folder.name}.{EXPORT_FORMAT}"

    images = str(folder)

    commands = [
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


        "-quit"

    ]

    run_rc(commands)

print("Alle Projekte abgeschlossen.")