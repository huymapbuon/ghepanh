"""Goi y cau cho trang chu, lay tu kho cau_chu.json. App chi dua ra de chon, khong bao gio tu dien."""
import json
import random
from functools import lru_cache
from pathlib import Path

LUC = {"lam-le": ("le", "nhan", "gia-tien", "ruoc-dau"), "cuoi-tiec": ("tiec", "nhay", "sau-tiec", "khach"), "decor": ("chi-tiet",), "backdrop": ("chi-tiet",)}  # tab cua trang: thoi diem hop voi tab do
NGUON = ("Ca dao", "Tục ngữ")


@lru_cache(1)
def kho():
    return json.loads(Path(__file__).with_name("cau_chu.json").read_text(encoding="utf-8"))


def _chia(s):
    """Chia ten chuong ra hai dong can nhau nhat."""
    tu = s.split()
    i = min(range(1, len(tu)), key=lambda i: abs(len(" ".join(tu[:i])) - len(" ".join(tu[i:]))))
    return " ".join(tu[:i]), " ".join(tu[i:])


def _dat(c, s, m):
    """Cau s dien vao cac truong nao cua trang chu c. None neu khong hop trang nay."""
    k, l, loai = c["k"], c["l"], m["loai"]
    if k == "lop":
        if l == "khung":  # mot dong chu nho tren khung
            return {"lop.chinh": s} if loai == "chu" and len(s) <= 40 else None
        if loai != "chuong":
            return None
        if l in ("tua", "cao"):  # mot dong chu rat lon
            return {"lop.chinh": s} if len(s) <= 9 else None
        return dict(zip(("lop.chinh", "lop.phu"), _chia(s))) if " " in s and len(s) <= 18 else None
    if k == "phong-su":
        return {"ps.tua": s} if loai == "chuong" else None
    if loai != l:
        return None
    d, phu = {f"{l}.chinh": s}, c["d"].get(f"{l}.phu", "").strip()
    if m.get("nguon") and not phu or phu in NGUON:  # ca dao phai ghi nguon; doi sang cau khac thi bo nguon cu
        d[f"{l}.phu"] = m.get("nguon", "")
    return d


def goi_y(c, giong, bac, tab, n=60):
    """n cau hop trang chu c, xao tron, cau hop thoi diem cua tab len truoc: [{cau, chu {truong: chu}, nguon, that}]."""
    ra = []
    for m in kho():
        if m["giong"] == giong:
            s = m.get("bac", m["c"]) if bac else m["c"]
            d = _dat(c, s, m)
            if d:
                ra.append((random.random() - (.5 if m["luc"] in LUC.get(tab, ()) else 0), {"cau": s, "chu": d, "nguon": m.get("nguon", ""), "that": bool(m.get("that"))}))
    return [x for _, x in sorted(ra, key=lambda x: x[0])[:n]]
