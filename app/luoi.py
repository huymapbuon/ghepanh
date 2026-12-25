"""Grid Instagram: chin bai dang 3:4 nam canh nhau tren trang ca nhan. Mot luoi la mot kieu, chin o anh va ba dong chu.
O dem tu 0, trai sang phai, tren xuong duoi. O anh tinh theo px cua mot bai 1080x1440."""
import re

from PIL import Image

import chu
from viec import L

W, H = 1080, 1440
KE = 12  # khe trang giua hai bai tren trang ca nhan, chi de xem
KIEU = {"g1": ("One Photo Across", "Một ảnh trải ba ô"), "g2": ("Checkerboard", "Bàn cờ"), "g3": ("One Theme per Row", "Mỗi hàng một chủ đề"), "g4": ("Same White Margin", "Cùng một lề trắng")}
MAU = {"g3": ["#5c1d21", "#16272a", "#2c2247"], "g4": ["#f6f4f0"]}
MAC_DINH = {"k": "g1", "o": [None] * 9, "chu": ["", "", ""], "mau": [], "f": ""}


def o_anh(k):
    """Cac o can mot anh. O 3 cua g1 la anh ngang trai ca hang giua."""
    return [i for i in range(9) if not (k == "g1" and i in (4, 5) or k == "g3" and i % 3 == 0)]


def sach(d):
    """Lua chon tu giao dien hay file save, gia tri la thi ve mac dinh."""
    k = d.get("k") if d.get("k") in KIEU else "g1"
    o, chu3, mau, goc = list(d.get("o") or []), list(d.get("chu") or []), list(d.get("mau") or []), MAU.get(k, [])
    return {"k": k, "o": [o[i] if i < len(o) and i in o_anh(k) else None for i in range(9)], "chu": [str(chu3[i])[:80] if i < len(chu3) else "" for i in range(3)],
            "mau": mau if len(mau) == len(goc) and all(re.fullmatch("#[0-9a-f]{6}", str(m)) for m in mau) else goc, "f": d.get("f") if d.get("f") in chu.cac_font("luoi", "sang") else ""}


def _o(hop, tranh=()):
    return {"hop": hop, "anh": hop, "vien": 0, "xoay": 0, "bong": 0, "dang": "", "tranh": list(tranh), "vao": 0, "nen": False, "co": 1, "tl": (hop[2] - hop[0]) / (hop[3] - hop[1]), "dt": (hop[2] - hop[0]) * (hop[3] - hop[1])}


def o_cua(k, i, a, w=W):
    """O cua anh a tai vi tri i, w: be ngang mot bai."""
    h = w * 4 / 3
    if k == "g1" and i == 3:
        return _o([0, 0, 3 * w, round(h)], [(n * w - .04 * w, 0, n * w + .04 * w, h) for n in (1, 2)])  # mat khong nam tren duong cat
    if k == "g4":
        rong, tl = (.82, 4 / 3) if a["tl"] > 1.1 else (.745, 3 / 4)
        cao = rong * w / tl
        return _o([round(v) for v in ((1 - rong) / 2 * w, (h - cao) / 2, (1 + rong) / 2 * w, (h + cao) / 2)])
    return _o([0, 0, w, round(h)])


def den_o(v, i, a, den):
    """Kieu den trang cua anh. Ban co: o le den trang, o chan de mau."""
    return den.get(a["ten"], "") if v["k"] != "g2" else "mem" if i % 2 and not a["den_trang"] else ""


def day(v, ds, khoa):
    """Dien anh vao cac o con trong: khong cat mat, diem cao, it lap canh. khoa: cac tab cho hang 1, 2, 3 cua g3."""
    import dan_trang as dt
    o, theo = list(v["o"]), {a["ten"]: a for a in ds}
    trong = [i for i in o_anh(v["k"]) if o[i] is None]
    canh = {theo[t]["canh"] for t in o if t in theo}
    for i in sorted(trong, key=lambda i: not (v["k"] == "g1" and i == 3)):  # anh ngang kho chon nhat nen chon truoc
        con = [a for a in ds if a["ten"] not in o] or ds  # it anh hon so o thi dung lai

        def gia(a):
            c = dt.cat_anh(a, o_cua(v["k"], i, a))
            lech = v["k"] == "g3" and a["tab"] != khoa[i // 3]
            lech += v["k"] == "g2" and i % 2 == 0 and a["den_trang"]  # anh von den trang khong nam o o mau
            ke = [theo.get(o[j], a)["tl"] for j in (i - 3, i - 1) if j >= 0 and (j == i - 3 or i % 3)]
            lech += .5 * (v["k"] == "g4" and a["tl"] > 1.1 and any(t > 1.1 for t in ke))  # anh ngang nam xen ke anh doc
            return c[2] > 0, 2 * lech + c[0] - a["diem"] + .4 * (a["canh"] in canh) + (.5 * (not dt.co_nguoi(a)) if v["k"] == "g1" and i == 3 else 0)
        a = min(con, key=gia)
        o[i] = a["ten"]
        canh.add(a["canh"])
    return {**v, "o": o}


def hang(ds, tab):
    """Ba chu de cho g3: cac tab nhieu anh nhat, theo thu tu cua tab."""
    dem = {t: sum(a["tab"] == t for a in ds) for t in tab}
    co = sorted(sorted(tab, key=lambda t: -dem[t])[:3], key=list(tab).index)
    return [t for t in reversed(co)]  # hang tren cung la hang moi nhat


def _o_chu(v, i, w):
    """O chu cua g3."""
    nen = v["mau"][i // 3]
    k = {"W": w, "H": round(w * 4 / 3), "trang": 1, "mep": [], "vung": (0, 0, 0, False), "n": 0, "o": [],
         "chu": {"k": "luoi", "l": "toi" if Image.new("RGB", (1, 1), nen).convert("L").getpixel((0, 0)) > 150 else "sang", "d": {"ten.chinh": v["chu"][i // 3].replace(" & ", "\n& ")}, "f": v["f"]}}
    return chu.ve_chu(Image.new("RGB", (w, k["H"]), nen), k)


def ve(v, theo, den, w=W):
    """Chin bai, theo thu tu o. theo: {ten: anh}, w: be ngang mot bai."""
    import dan_trang as dt
    from concurrent.futures import ThreadPoolExecutor
    h, viec = round(w * 4 / 3), {i: (theo[v["o"][i]], o_cua(v["k"], i, theo[v["o"][i]], w)) for i in o_anh(v["k"])}
    with ThreadPoolExecutor(4) as p:
        anh = dict(zip(viec, p.map(lambda x: dt._nap_o((x[1][0], x[1][1], None, den_o(v, x[0], x[1][0], den), h / 1350)), viec.items())))
    ra = []
    for i in range(9):
        if v["k"] == "g3" and i % 3 == 0:
            ra.append(_o_chu(v, i, w))
        elif v["k"] == "g1" and i in (4, 5):
            ra.append(anh[3].crop(((i - 3) * w, 0, (i - 2) * w, h)))
        elif v["k"] == "g1" and i == 3:
            ra.append(anh[3].crop((0, 0, w, h)))
        elif v["k"] == "g4":
            to = Image.new("RGB", (w, h), v["mau"][0])
            to.paste(anh[i], viec[i][1]["hop"][:2])
            ra.append(to)
        else:
            ra.append(anh[i])
    return ra


def ghep(cac_bai):
    """Chin bai nam nhu tren trang ca nhan."""
    w, h = cac_bai[0].size
    ke = max(1, round(w * KE / W))
    to = Image.new("RGB", (3 * w + 2 * ke, 3 * h + 2 * ke), "white")
    for i, im in enumerate(cac_bai):
        to.paste(im, (i % 3 * (w + ke), i // 3 * (h + ke)))
    return to


def canh_bao(v, theo):
    """[(o, ly do)] cac o can xem lai."""
    import dan_trang as dt
    ra = []
    for i in o_anh(v["k"]):
        a = theo[v["o"][i]]
        c = dt.cat_anh(a, o_cua(v["k"], i, a))
        ra += [(i, L("a face is cropped or sits on a cut", "khuôn mặt bị cắt hoặc nằm trên đường cắt"))] * bool(c[2]) + [(i, L("the photo is too small and will look soft", "ảnh nhỏ quá, sẽ bị mờ"))] * (c[3] > 1.5)
    return ra


def xuat(v, theo, den, ra):
    """Ghi chin bai theo thu tu dang: bai 1 la o duoi cung ben phai, vi Instagram dua bai moi len dau. Tra ve cac cho can xem lai."""
    import dan_trang as dt
    ra.mkdir(parents=True, exist_ok=True)
    bai, can = ve(v, theo, den), canh_bao(v, theo)
    for i, im in enumerate(bai):
        dt._luu(im, ra / f"grid_{9 - i}.jpg", 72)
    dt._luu(ghep([im.resize((360, 480), Image.Resampling.LANCZOS) for im in bai]), ra / "grid_preview.jpg", 72)
    dong = [L(*KIEU[v["k"]]), L("Post in this order: grid_1 first, grid_9 last. Instagram puts the newest post at the top left.", "Đăng theo thứ tự: grid_1 trước, grid_9 sau cùng. Instagram đưa bài mới nhất lên góc trên bên trái."),
            L("Until all nine are up, the rows look shifted. Pinned posts and later posts move the grid too: add new posts three at a time to keep the rows.", "Khi chưa đăng đủ chín bài, các hàng còn lệch. Bài ghim và bài đăng sau cũng đẩy lưới: đăng thêm mỗi lần ba bài thì hàng vẫn thẳng."), ""]
    dong += [f"CHECK grid_{9 - i}.jpg: {v['o'][i]}: {l}" for i, l in can]
    (ra / "grid.txt").write_text("\n".join(dong) + "\n", encoding="utf-8")
    return can
