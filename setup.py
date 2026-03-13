import sys
from cx_Freeze import setup, Executable

# Dependencies are automatically detected, but some might need fine tuning
build_exe_options = {
    "packages": ["os", "tkinter", "json", "datetime", "PyPDF2", "fitz", "PIL"],
    "excludes": [],
    "include_files": ["icon.ico"]
}

bdist_msi_options = {
    "add_to_path": False,
    "initial_target_dir": r"[ProgramFiles64Folder]\PDF Splitter"
}

# base="gui" should be used only for Windows GUI app
base = None
if sys.platform == "win32":
    base = "gui"

executables = [
    Executable(
        "pdf_splitter.py", 
        base=base, 
        target_name="PDF_Splitter.exe", 
        shortcut_name="PDF Splitter", 
        shortcut_dir="ProgramMenuFolder",
        icon="icon.ico"
    ),
    Executable(
        "pdf_splitter.py", 
        base=base, 
        target_name="PDF_Splitter.exe", 
        shortcut_name="PDF Splitter", 
        shortcut_dir="DesktopFolder",
        icon="icon.ico"
    )
]

setup(
    name="PDF Splitter",
    version="1.0.1",
    description="PDF Splitter GUI Application",
    options={"build_exe": build_exe_options, "bdist_msi": bdist_msi_options},
    executables=executables
)
