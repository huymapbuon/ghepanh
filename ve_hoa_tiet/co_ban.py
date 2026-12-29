"""Ba hoa tiet hinh hoc don gian ve thang bang PIL, chay sau xuat.py: ke caro, soc ban, cham bi. Ghi them vao app/hoa_tiet."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

RA = Path(__file__).parent.parent / "app" / "hoa_tiet"


def caro(n=240):
    a, h = Image.new("L", (n, n), 0), n // 2
    a.paste(115, (0, 0, h, n))
    a.paste(115, (0, 0, n, h))
    a.paste(178, (0, 0, h, h))  # hai soc chong nhau thi dam hon
    return a


def socban(n=240):
    a = Image.new("L", (n, 48), 0)
    a.paste(255, (0, 0, n // 2, 48))
    return a


def chambi(n=240):
    s, r = 4, .066
    a = Image.new("L", (n * s, n * s), 0)
    for t in (.25, .75):
        ImageDraw.Draw(a).ellipse([v * n * s for v in (t - r, t - r, t + r, t + r)], fill=255)
    return a.resize((n, n), Image.Resampling.LANCZOS)


DS = [
    (caro, "Gingham", "Kẻ caro", [120, 120], [["#fbf4ef", "#e6b9ae"], ["#f6f5ef", "#8fa6b5"], ["#f7f4ea", "#93a286"], ["#f8f1e4", "#c9a96a"]]),
    (socban, "Wide stripes", "Sọc bản", [72, 45], [["#f6f0e4", "#e9dfcb"], ["#f7eeec", "#e3c2bd"], ["#eef0ea", "#c9d2c2"], ["#2c3547", "#38435a"]]),
    (chambi, "Polka dots", "Chấm bi", [80, 80], [["#f8ecec", "#d99fa4"], ["#f5f0e4", "#b8935a"], ["#e8edf0", "#7f97a8"], ["#5c1f26", "#e2c9bd"]]),
]
if __name__ == "__main__":
    ds = [d for d in json.loads((RA / "ds.json").read_text(encoding="utf-8")) if d["ma"] not in {f.__name__ for f, *_ in DS}]
    i = max(j for j, d in enumerate(ds) if d["nhom"] == "au") + 1
    for f, ten, vi, o, bo in DS:
        a = f()
        Image.merge("RGB", (a, *(Image.new("L", a.size),) * 2)).save(RA / f"{f.__name__}.webp", lossless=True, method=6, exact=True)
        ds.insert(i, {"ma": f.__name__, "nhom": "au", "ten": ten, "vi": vi, "o": o, "bong": False, "vai": "", "do": 1, "bo": bo, "goc": [0, 120], "chinh": 0})
        i += 1
    (RA / "ds.json").write_text("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False, separators=(",", ":")) for d in ds) + "\n]\n", encoding="utf-8")
