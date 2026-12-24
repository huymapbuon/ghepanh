"""Chon ban code de chay: ban cai kem, hoac ban cap nhat moi hon trong ~/.twofold/ban.
Ban cap nhat khong mo len duoc thi lan sau tu lui ve ban truoc. File nay khong nam trong goi cap nhat."""
import json
import os
import runpy
import subprocess
import sys
import traceback
from pathlib import Path

NEN = 1  # doi thu vien di kem thi tang so nay: goi cap nhat can nen moi hon se duoc bao cai lai tu dau
GOC = Path(__file__).resolve().parent / "app"
NHA = Path(os.environ.get("GHEPANH_HOME", Path.home() / ".twofold"))
F = NHA / "tinh_trang.json"


def doc(f, mac_dinh):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return mac_dinh


def ghi(t):
    NHA.mkdir(parents=True, exist_ok=True)
    F.write_text(json.dumps(t), encoding="utf-8")


def chon(t):
    """Ban moi nhat con dung duoc. Tra ve (so thu tu, so, thu muc)."""
    ds = []
    for p in [GOC, *NHA.glob("ban/[0-9]*")]:
        b = doc(p / "ban.json", {"so": "0", "nen": NEN})
        if p == GOC or (b["so"] != "0" and b["nen"] <= NEN and b["so"] not in t["hong"] and t["thu"].get(b["so"], 0) < 2):
            ds.append((tuple(int(v) for v in b["so"].split(".")), p == GOC, b["so"], p))
    return max(ds)[2:]


def main():
    app = os.environ.get("GHEPANH_APP")
    cu = Path.home() / ".ghepanh"  # cai dat cua luc app con ten Ghep anh
    if cu.is_dir() and not NHA.exists():
        cu.rename(NHA)
    if app:  # mo tu .app thi khong co Terminal de doc loi
        NHA.mkdir(parents=True, exist_ok=True)
        fd = os.open(NHA / "nhat_ky.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.dup2(fd, 1)
        os.dup2(fd, 2)
    t = {"hong": [], "thu": {}, "tot": [], **doc(F, {})}
    so, p = chon(t)
    if p != GOC and so not in t["tot"]:  # giao dien len duoc thi app tu ghi vao "tot"
        t["thu"][so] = t["thu"].get(so, 0) + 1
        ghi(t)
    os.environ.update(GHEPANH_NEN=str(NEN), GHEPANH_GOC=str(GOC))
    sys.path.insert(0, str(p))
    try:
        runpy.run_path(str(p / "twofold.py"), run_name="__main__")
    except Exception:
        traceback.print_exc()
        t = {**t, **doc(F, {})}
        if p != GOC and so not in t["tot"]:
            t["hong"].append(so)
            ghi(t)
            lenh = [app] if app else [sys.executable, str(Path(__file__).resolve())]
            os.execv(lenh[0], [*lenh, *sys.argv[1:]])
        if app:
            subprocess.run(["osascript", "-e", f'display alert "Twofold could not open" message "Không mở được app. Log / Nhật ký: {NHA}/nhat_ky.txt"'])
        sys.exit(1)


if __name__ == "__main__":
    main()
