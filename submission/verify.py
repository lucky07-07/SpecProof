"""Validate the release inventory even before installing dependencies."""
from pathlib import Path
from hashlib import sha256
import json,sys
root=Path.cwd()
inventory=json.loads((root/'SHA256.json').read_text())
for file,digest in inventory.items():
    path=(root/file).resolve()
    if not path.is_relative_to(root) or not path.is_file() or sha256(path.read_bytes()).hexdigest()!=digest:
        sys.exit('Release file missing or changed: '+file)
print(len(inventory),'release files match SHA256.json')
