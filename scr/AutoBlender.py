
import cmd
import os
import subprocess
from pathlib import Path


ROOT_FOLDER = r"H:\Coding\RC Automation scripts\test"

Blender_EXE = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"

SCRIPT =  Path(__file__).parent / "blender_Script.py"

Surfacetype = "Auto"




folders = [
    f for f in Path(ROOT_FOLDER).iterdir()
    if f.is_dir()
]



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
    

for folder in folders:

    print("="*60)
    print("Bearbeite:", folder.name)
    LowRes = folder / f"{folder.name}.obj"

    commands_blender = [
    "--background",
    "--python",
    str(SCRIPT),
    "--",
    str(LowRes),
    str(Surfacetype)
    ]

    run_blender(commands_blender)