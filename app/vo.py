"""Bia album: tam mau bia, hinh mo phong de cap doi xem va cac file xuong can (file chu, anh cua so, nhan, tam bia trai phang).
Chu va cho dat anh nam o chu.KIEU["vo"], tinh theo phan tram mat truoc cua bia. O day lo chat lieu, hieu ung va xuat file."""
import re
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageOps

import chu
import hoa
from viec import L

GAY = .06  # be rong gay, theo mat truoc
KIM = {"chim": (("Blind Stamp", "Dập chìm"), None), "vang": (("Gold", "Vàng"), ("#cfa04a", "#fff0bd")), "bac": (("Silver", "Bạc"), ("#8f9398", "#ffffff")), "hong": (("Rose Gold", "Vàng hồng"), ("#c4806c", "#fbdcd0"))}
_DA, _VAI = ["#6c1e22", "#8e5632", "#2c2a2b", "#2f4638", "#22304a", "#d8c3ae"], ["#5c6c7c", "#c4baaa", "#6f7a66", "#c9a79f", "#2f3338", "#7a3b3b"]
# chat: chat lieu, mau: mau goi y (mau dau la mac dinh), kim: cach lam chu, None la chu in
VO = {
    "b1": dict(chat="da", mau=_DA, kim="chim"),
    "b2": dict(chat="da", mau=_DA[1:] + _DA[:1], kim="vang"),
    "b3": dict(chat="vai", mau=_VAI, kim="bac"),
    "b4": dict(chat="nhung", mau=["#26463e", "#5a1d2a", "#27335a", "#4a3a52", "#2b2b2e"], kim="vang"),
    "b5": dict(chat="mica", mau=[], kim=None),
    "b6": dict(chat="hai", mau=[_VAI[1], *_VAI[:1], *_VAI[2:]], kim=None),
    "b7": dict(chat="giay", mau=[], kim=None),
    "b8": dict(chat="go", mau=["#b28256", "#dcbd92", "#7a5233"], kim=None),
}
MAC_DINH = {"k": "b1", "ten": "", "ngay": "", "mau": "", "kim": "", "f": "", "anh": None, "gay": 20, "gap": 20}


def sach(d):
    """Lua chon tu giao dien hay file save, gia tri la thi ve mac dinh."""
    v = {**MAC_DINH, **{a: b for a, b in d.items() if a in MAC_DINH}}
    v["k"] = v["k"] if v["k"] in VO else "b1"
    v["ten"], v["ngay"] = str(v["ten"])[:120], str(v["ngay"])[:40]
    v["mau"] = v["mau"] if VO[v["k"]]["mau"] and re.fullmatch("#[0-9a-f]{6}", str(v["mau"])) else ""
    v["kim"] = v["kim"] if v["kim"] in KIM and VO[v["k"]]["kim"] else ""
    v["f"] = v["f"] if v["f"] in chu.cac_font("vo", v["k"]) else ""
    v["gay"], v["gap"] = min(80, max(3, float(v["gay"] or 20))), min(40, max(0, float(v["gap"] or 0)))
    return v


def dang_anh(k):
    """O anh cua mau bia k: None, hoac (hop theo phan tram mat truoc, hinh dang)."""
    h = next((h for h in chu.KIEU["vo"][2][k] if h["loai"] == "anh"), None)
    return h and (h["h"], "bau" if k == "b4" else "")


def _trang(v, w, h, le=0):
    """Mat truoc cua bia duoi dang mot trang chu cua chu.py. le: phan thua quanh mat truoc."""
    ten = " ".join(v["ten"].split())
    if v["k"] in ("b3", "b7"):  # ten dung thanh hai dong
        ten = ten.replace(" & ", "\n& ") if v["k"] == "b3" else ten.replace(" & ", " ").replace(" ", "\n", 1) if ten.count(" ") < 3 else ten.replace(" & ", "\n")
    d = {"ten.chinh": ten, "ten.phu": v["ngay"].strip(), "vo.dau": ten[:1].upper()}
    return {"W": round(w) + 2 * le, "H": round(h) + 2 * le, "trang": 1, "mep": [], "vung": (le, 0, 0, False), "n": 0, "o": [], "chu": {"k": "vo", "l": v["k"], "d": d, "f": v["f"]}}


def mat_na(k, le=0):
    """Chu cua bia, trang tren nen den."""
    m = Image.new("L", (k["W"], k["H"]), 0)
    d = ImageDraw.Draw(m)
    for h, manh, _, y, co, _, _ in chu._dong_chu(k, False):
        for c, x in manh:
            d.text((x, y), c, font=chu._font(h["font"], co), fill=255, anchor="ls")
    return m


# ---------- chat lieu ----------
def _mo(W, H, s, hat):
    """Nhieu mem tu -.5 toi .5, moi dom rong s px."""
    q = np.random.default_rng(hat).integers(0, 255, (int(H / s) + 3, int(W / s) + 3)).astype("uint8")
    return np.asarray(Image.fromarray(q).resize((W, H), Image.Resampling.BICUBIC), "float32") / 255 - .5


def _to(sang, mau):
    return Image.fromarray(np.clip(sang[..., None] * np.array(ImageColor.getrgb(mau), "float32"), 0, 255).astype("uint8"))


def chat_lieu(v, W, H):
    chat, mau = VO[v["k"]]["chat"], v["mau"] or (VO[v["k"]]["mau"] or ["#ffffff"])[0]
    t = H / 1050
    if chat == "nhung":
        return _to(1 + _mo(W, H, 210 * t, 8) * .5 + _mo(W, H, 60 * t, 9) * .12 + np.random.default_rng(2).normal(0, .035, (H, W)).astype("float32"), mau)
    if chat == "go":
        x = np.arange(W, dtype="float32") / t
        tho = np.asarray(Image.fromarray(np.random.default_rng(3).integers(0, 255, (max(2, H // 60), W)).astype("uint8")).resize((W, H), Image.Resampling.BILINEAR), "float32") / 255 - .5
        return _to(1 + np.sin((x + _mo(W, H, 340 * t, 11) * 60) * .11 + _mo(W, H, 500 * t, 13) * 5) * .06 + tho * .16 + _mo(W, H, 180 * t, 14) * .12, mau)
    if chat in ("mica", "giay"):
        return Image.new("RGB", (W, H), "#d9d7d1")
    im = hoa.nen_trang(("da-hat " if chat == "da" else "lanh ") + mau, W, H)
    if chat == "hai":  # gay da, mat vai
        g = round(.31 * W)
        im.paste(hoa.nen_trang("da-hat #2c2a2b", W, H).crop((0, 0, g, H)), (0, 0))
        ImageDraw.Draw(im).rectangle((g, 0, g + max(1, round(.007 * W)), H), fill="#cda75c")
    return im


def _chuyen(W, H, goc, moc):
    """Lop mau RGBA chuyen theo moc [(vi tri 0-1, mau, do dac)]. goc: 0 tu trai sang phai, 1 cheo."""
    n = 512
    d = np.zeros((1, n, 4), "float32")
    x = np.linspace(0, 1, n)
    for c in range(4):
        d[0, :, c] = np.interp(x, [m[0] for m in moc], [(*ImageColor.getrgb(m[1]), m[2])[c] for m in moc])
    im = Image.fromarray(d.round().astype("uint8"), "RGBA")
    if not goc:
        return im.resize((W, H))
    c = W + H
    return im.resize((c, c)).rotate(-25, Image.Resampling.BILINEAR).crop(((c - W) // 2, (c - H) // 2, (c + W) // 2 + (c + W) % 2, (c + H) // 2 + (c + H) % 2)).resize((W, H))


def _phu(im, lop):
    im.paste(lop.convert("RGB"), (0, 0), lop.getchannel("A"))


def _doi(m, x, y):
    return ImageChops.offset(m, x, y) if x or y else m


def _ep(im, m, kim):
    """Chu dap chim hoac ep kim tren im."""
    W, H = im.size
    b = max(1, round(H / 700))
    if not KIM[kim][1]:
        im.paste((255, 255, 255), (0, 0), ImageChops.subtract(_doi(m, b, b), m).point(lambda x: x * 110 // 255))
        im.paste(Image.blend(im, Image.new("RGB", im.size, 0), .58), (0, 0), m)
        return
    a, s = KIM[kim][1]
    im.paste((0, 0, 0), (0, 0), ImageChops.subtract(_doi(m, b, b), m).point(lambda x: x * 90 // 255))
    im.paste(_chuyen(W, H, 1, [(0, a, 255), (.3, s, 255), (.45, a, 255), (.55, s, 255), (.7, a, 255), (.85, s, 255), (1, a, 255)]).convert("RGB"), (0, 0), m)


# ---------- anh ----------
def o_bia(v, w, h, le):
    """O anh cua bia nhu o cua dan_trang, da cong phan thua le quanh o. Goc toa do o goc mat truoc."""
    (x, y, rw, rh), dang = dang_anh(v["k"])
    hop = [round(x / 100 * w) - le, round(y / 100 * h) - le, round((x + rw) / 100 * w) + le, round((y + rh) / 100 * h) + le]
    k = _trang(v, w, h)
    tranh = chu.vung_chu(k)
    if le:  # phan thua se bi xen, gap hay khuat duoi khung: mat nguoi khong duoc nam o do
        a = hop
        tranh += [(a[0], a[1], a[2], a[1] + le), (a[0], a[3] - le, a[2], a[3]), (a[0], a[1], a[0] + le, a[3]), (a[2] - le, a[1], a[2], a[3])]
    if v["k"] in ("b5", "b7"):  # ranh gay
        tranh.append((0, 0, round(GAY * w), h))
    return {"hop": hop, "anh": hop, "vien": 0, "xoay": 0, "bong": 0, "dang": dang, "tranh": tranh, "vao": 0, "nen": False, "co": 1,
            "tl": (hop[2] - hop[0]) / (hop[3] - hop[1]), "dt": (hop[2] - hop[0]) * (hop[3] - hop[1])}


def chon_anh(v, w, h, ds):
    """Anh hop voi o anh cua bia nhat: co nguoi, khong cat mat, diem cao."""
    import dan_trang as dt
    o = o_bia(v, w, h, 0)
    return min(ds, key=lambda a: (not dt.co_nguoi(a), len(a["mat"]) > 2, dt.cat_anh(a, o)[2], dt.cat_anh(a, o)[0] - .3 * a["diem"]))


def canh_bao(v, w, h, le, a):
    """w, h, le tinh bang px o 300 dpi."""
    import dan_trang as dt
    if not a or not dang_anh(v["k"]):
        return []
    _, _, pham, phong = dt.cat_anh(a, o_bia(v, w, h, le))
    return ([L("a face is cropped or covered", "khuôn mặt bị cắt hoặc bị che")] if pham else []) + ([L(f"a little small, may print blurry ({dt.DPI / phong:.0f} ppi)", f"hình hơi nhỏ, in ra có thể bị mờ ({dt.DPI / phong:.0f} ppi)")] if phong > 1.5 else [])


def _anh(v, w, h, le, a, den=""):
    import dan_trang as dt
    o = o_bia(v, w, h, le)
    return dt._nap_o((a, o, None, den, h / 1350)), o


# ---------- hinh mo phong ----------
def ve(v, w, h, a=None, den=""):
    """Mat truoc cua bia, w x h px. a: anh da chon, None thi o anh de xam. den: kieu den trang cua anh do."""
    w, h, k, kieu = round(w), round(h), _trang(v, w, h), VO[v["k"]]
    im, o, kim = chat_lieu(v, w, h), dang_anh(v["k"]), v["kim"] or kieu["kim"]
    if o:
        x0, y0, x1, y1 = o_bia(v, w, h, 0)["hop"]
        anh = _anh(v, w, h, 0, a, den)[0] if a else Image.new("RGB", (x1 - x0, y1 - y0), "#bdbab3")
        m = Image.new("L", anh.size, 255)
        if o[1] == "bau":  # khung bau duc ma kim
            m = Image.new("L", (3 * anh.width, 3 * anh.height), 0)
            ImageDraw.Draw(m).ellipse((0, 0, *m.size), fill=255)
            m, d = m.resize(anh.size, Image.Resampling.LANCZOS), round(.02 * w)
            vanh = Image.new("L", (w, h), 0)
            vanh.paste(ImageOps.contain(m, m.size).resize((anh.width + 2 * d, anh.height + 2 * d)), (x0 - d, y0 - d))
            _ep(im, vanh, kim if KIM[kim][1] else "vang")
        im.paste(anh, (x0, y0), m)
        if v["k"] == "b2":  # cua so khoet: mep tren va trai do bong vao anh
            s = Image.new("L", anh.size, 170)
            b = max(2, round(.012 * w))
            ImageDraw.Draw(s).rectangle((b, 2 * b, anh.width - b // 2, anh.height), fill=0)
            im.paste((10, 6, 4), (x0, y0), s.filter(ImageFilter.GaussianBlur(b)))
    if v["k"] == "b6":  # nhan giay
        x0, y0, x1, y1 = _nhan(w, h)
        ImageDraw.Draw(im).rectangle((x0 + 1, y0 + 2, x1 + 2, y1 + 3), fill="#8d8474")
        im.paste(ve_nhan(v, w, h), (x0, y0))
    elif kieu["kim"]:
        _ep(im, mat_na(k), kim)
    elif v["k"] == "b8":
        m = mat_na(k)
        b = max(1, round(h / 900))
        im.paste("#f3cf9f", (0, 0), ImageChops.subtract(_doi(m, 0, b), m).point(lambda x: x * 90 // 255))
        im.paste("#4a2510", (0, 0), m.point(lambda x: x * 235 // 255))
    else:
        chu.ve_chu(im, k)
    if v["k"] == "b5":  # mat mica: vet sang cheo va mep kinh
        _phu(im, _chuyen(w, h, 1, [(0, "#ffffff", 60), (.36, "#ffffff", 12), (.361, "#ffffff", 0), (.6, "#ffffff", 0), (.601, "#ffffff", 26), (.7, "#ffffff", 8), (.701, "#ffffff", 0), (1, "#ffffff", 0)]))
        ImageDraw.Draw(im).rectangle((0, 0, w - 1, h - 1), outline="#c9dfe3", width=max(1, round(.006 * w)))
    else:  # ranh gay va anh sang cheo
        _phu(im, _chuyen(w, h, 0, [(0, "#000000", 90), (.03, "#000000", 0), (.052, "#000000", 85), (.0521, "#000000", 85), (.066, "#ffffff", 26), (.11, "#ffffff", 0), (1, "#ffffff", 0)]))
        _phu(im, _chuyen(w, h, 1, [(0, "#ffffff", 30), (.45, "#ffffff", 0), (.46, "#000000", 0), (1, "#000000", 46)]))
    return im


# ---------- file cho xuong ----------
def _nhan(w, h):
    x, y, rw, rh = next((q["x"], q["y"], q["w"], q["h"]) for q in chu.KIEU["vo"][2]["b6"] if q["loai"] == "hop")
    return [round(x / 100 * w), round(y / 100 * h), round((x + rw) / 100 * w), round((y + rh) / 100 * h)]


def ve_nhan(v, w, h):
    """Nhan ten cua bia hai chat lieu, dung co that."""
    im = Image.new("RGB", (round(w), round(h)), "white")
    k = _trang(v, w, h)
    chu.ve_nen(im, k)
    return chu.ve_chu(im, k).crop(_nhan(w, h))


def trai_phang(v, w, h, gay, gap, a, den=""):
    """Tam bia boc tron: bia sau, gay, bia truoc, phan gap quanh. Tra ve (anh, anh phu ca tam hay chi mat truoc)."""
    import dan_trang as dt
    W, H, fx = 2 * w + gay + 2 * gap, h + 2 * gap, gap + w + gay
    o = o_bia(v, w, h, gap)
    dich = lambda q: (q[0] + fx, q[1] + gap, q[2] + fx, q[3] + gap)
    ca = {**o, "hop": [0, 0, W, H], "anh": [0, 0, W, H], "tl": W / H, "tranh": [*(dich(q) for q in o["tranh"]), (gap + w, 0, fx, H), (0, 0, gap, H)]}
    tat = a["tl"] >= 1.3 and not dt.cat_anh(a, ca)[2]
    if tat:
        im = dt._nap_o((a, ca, None, den, h / 1350))
    else:  # anh khong du ngang: gay va bia sau lay mau toi cua chinh anh do
        anh = dt._nap_o((a, o, None, den, h / 1350))
        toi = np.percentile(np.asarray(anh.resize((60, 80))).reshape(-1, 3), 25, axis=0)
        im = Image.new("RGB", (W, H), tuple(round(float(x)) for x in toi))
        im.paste(anh, (fx - gap, 0))
        im.paste(im.getpixel((0, 0)), (fx - gap, 0, fx, H))
    truoc = im.crop((fx - gap, 0, W, H))
    im.paste(chu.ve_chu(truoc, _trang(v, w, h, gap)), (fx - gap, 0))
    return im, tat


NET = 1200  # dpi khi do net chu cho file vector


def pdf_chu(v, w_mm, h_mm):
    """File chu mot mau 100% K dang vector, trang bang dung mat truoc cua bia. Net chu la duong bao, khong can font."""
    import cv2
    s = NET / 25.4
    m = np.asarray(mat_na(_trang(v, w_mm * s, h_mm * s)))
    duong, _ = cv2.findContours((m > 127).astype("uint8"), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    pt = 72 / NET
    lenh = ["0 0 0 1 k"]
    for d in duong:
        d = cv2.approxPolyDP(d, .5, True)[:, 0]
        if len(d) > 2:
            lenh.append(" ".join(f"{x * pt:.3f} {h_mm / 25.4 * 72 - y * pt:.3f} {'l' if i else 'm'}" for i, (x, y) in enumerate(d)) + " h")
    noi = zlib.compress("\n".join([*lenh, "f*"]).encode())
    muc = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
           f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {w_mm / 25.4 * 72:.3f} {h_mm / 25.4 * 72:.3f}]/Resources<<>>/Contents 4 0 R>>".encode(),
           b"<</Length %d/Filter/FlateDecode>>\nstream\n" % len(noi) + noi + b"\nendstream"]
    ra, cho = bytearray(b"%PDF-1.4\n"), []
    for i, q in enumerate(muc, 1):
        cho.append(len(ra))
        ra += b"%d 0 obj\n" % i + q + b"\nendobj\n"
    xref = len(ra)
    ra += b"xref\n0 5\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % c for c in cho) + b"trailer\n<</Size 5/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % xref
    return bytes(ra)


def xuat(v, kho, cd, a, ra, den=""):
    """Ghi cac file cua bia vao thu muc ra. Tra ve cac cho can xem lai."""
    import dan_trang as dt
    ra.mkdir(parents=True, exist_ok=True)
    W, H = kho["w"] * 10, kho["h"] * 10
    w, h, xen, k = dt.mm(W), dt.mm(H), dt.mm(cd["bleed_mm"]), v["k"]
    ten, so = chu.LOAI_VO[k], lambda x: f"{x:g}"
    dong = [f"{L(*ten)}", L(f"Front cover: {so(W)} x {so(H)} mm. This is the page size: ask the lab how much larger the cover board is.", f"Mặt trước: {so(W)} x {so(H)} mm. Đây là khổ trang: hỏi xưởng ván bìa lớn hơn bao nhiêu."), ""]
    dt._luu(ve(v, 1600 * W / max(W, H), 1600 * H / max(W, H), a, den), ra / "cover_preview.jpg", 72)
    dong.append("cover_preview.jpg: " + L("for the couple to look at, not for print", "để cặp đôi xem, không dùng để in"))
    if (VO[k]["kim"] or k == "b8") and (v["ten"].strip() or v["ngay"].strip()):
        (ra / "cover_text.pdf").write_bytes(pdf_chu(v, W, H))
        m = mat_na(_trang(v, w, h))
        trong = Image.new("RGBA", m.size, (0, 0, 0, 0))
        trong.putalpha(m)
        trong.save(ra / "cover_text.png", dpi=(dt.DPI, dt.DPI))
        cach = L("laser engraving", "khắc laser") if k == "b8" else L(*KIM[v["kim"] or VO[k]["kim"]][0])
        dong += ["cover_text.pdf: " + L(f"vector text, 100% K, for {cach}", f"chữ vector, 100% K, để làm {cach}"), "cover_text.png: " + L("same text, black on transparent, 300 dpi", "cùng chữ đó, đen trên nền trong, 300 dpi")]
    if k == "b6":
        x0, y0, x1, y1 = _nhan(W, H)
        dt._luu(ve_nhan(v, w, h), ra / "cover_label.jpg", dt.DPI, cd["icc"])
        dong.append("cover_label.jpg: " + L(f"name label, {x1 - x0} x {y1 - y0} mm", f"nhãn tên, {x1 - x0} x {y1 - y0} mm"))
    if k == "b7" and a:
        im, tat = trai_phang(v, w, h, dt.mm(v["gay"]), dt.mm(v["gap"]), a, den)
        dt._luu(im, ra / "cover_wrap.jpg", dt.DPI, cd["icc"])
        dong.append("cover_wrap.jpg: " + L(f"back, spine ({so(v['gay'])} mm), front, plus {so(v['gap'])} mm to fold on every side", f"bìa sau, gáy ({so(v['gay'])} mm), bìa trước, chừa {so(v['gap'])} mm gấp mép mỗi bên")
                    + ("" if tat else L(". The photo covers the front only", ". Ảnh chỉ phủ mặt trước")))
    elif dang_anh(k) and a:
        im, o = _anh(v, w, h, xen, a, den)
        if k == "b5":
            nen = Image.new("RGB", im.size)
            nen.paste(im)
            im = chu.ve_chu(nen, _trang(v, w, h, xen))
        dt._luu(im, ra / "cover_photo.jpg", dt.DPI, cd["icc"])
        (x, y, rw, rh), dang = dang_anh(k)
        dong.append("cover_photo.jpg: " + L(f"{'oval ' if dang else ''}{rw / 100 * W:.1f} x {rh / 100 * H:.1f} mm, {x / 100 * W:.1f} mm from the left and {y / 100 * H:.1f} mm from the top, plus {so(cd['bleed_mm'])} mm on every side",
                                              f"{'bầu dục ' if dang else ''}{rw / 100 * W:.1f} x {rh / 100 * H:.1f} mm, cách mép trái {x / 100 * W:.1f} mm, cách mép trên {y / 100 * H:.1f} mm, chừa thêm {so(cd['bleed_mm'])} mm mỗi bên"))
    if VO[k]["mau"]:
        dong.append(L("Material color: ", "Màu chất liệu: ") + (v["mau"] or VO[k]["mau"][0]) + L(" (on screen only, choose from the lab's samples)", " (chỉ để xem trên màn hình, chọn theo mẫu của xưởng)"))
    (ra / "cover.txt").write_text("\n".join(dong) + "\n", encoding="utf-8")
    return canh_bao(v, w, h, xen, a)
