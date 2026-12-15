#space for new imports
import os
import pathlib
import time

#settings
DEFAULT_FILES = ["main.py", "README.md", "requirements.txt"]

#functions
def project_scaffolder():
    target = input("Enter new project folder name: ").strip()
    if not target:
        print("Cancelled.")
        time.sleep(2)
        return
    
    project_path = pathlib.Path(target).resolve()
    try:
        project_path.mkdir(parents=True, exist_ok=True)
        for filename in DEFAULT_FILES:
            file_path = project_path / filename
            file_path.touch(exist_ok=True)
        print(f"Successfully scaffolded project at: {project_path}")
    except OSError as e:
        print(f"Error creating project: {e}")
    
    time.sleep(3)

project_scaffolder()