"""Dong goi ghepanh.zip va app/ban.json. So phien ban nam trong phien_ban.txt.
nen tang len 1 khi doi thu vien di kem app: ban do phai cai lai bang .dmg."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

NEN = 1
R = Path(__file__).resolve().parent
A = R / "app"
SO = (R / "phien_ban.txt").read_text().strip()

app = [p for p in sorted(A.rglob("*")) if p.is_file() and "__pycache__" not in p.parts and p.name not in ("ban.json", ".DS_Store")]
ban = {"so": SO, "nen": NEN, "tep": {p.relative_to(A).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in app}}
(A / "ban.json").write_text(json.dumps(ban, indent=1))
ra = Path(sys.argv[1] if len(sys.argv) > 1 else R / "ghepanh.zip")
with zipfile.ZipFile(ra, "w", zipfile.ZIP_DEFLATED) as z:
    for p in [R / "README.md", R / "cai_dat.sh", R / "khoi_dong.py", *app, A / "ban.json"]:
        z.write(p, "ghepanh/" + p.relative_to(R).as_posix())
print(SO, len(app), "file", ra.stat().st_size)
