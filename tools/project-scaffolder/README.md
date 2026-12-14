# Project Scaffolder

Asks for a folder name and creates it with three empty starter files:

- `main.py`
- `README.md`
- `requirements.txt`

If the folder already exists, it only adds the files that are missing. Existing files are never overwritten.

## Run

No extra packages needed.

```bash
python project_scaffolder.py
```

The folder is created relative to where you run the command from, so `cd` to where you want the project first. Leave the name empty to cancel.

To add more starter files, edit the `DEFAULT_FILES` list at the top of the script.
