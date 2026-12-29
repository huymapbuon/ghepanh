"""Den trang va hinh dang khung (o bau duc, tem, giay xe, anh cai goc, vom, phim...). Chi ve len ban ghep, anh goc khong doi."""
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont

# trong so R G B, duong cong (vao, ra), do hat, lech mau vung sang (R, G, B)
DEN = {"mem": ((.42, .42, .16), ((0, 11), (64, 69), (128, 143), (204, 217), (255, 247)), 3, (0, 0, 0)),
       "dam": ((.30, .55, .15), ((0, 0), (51, 28), (128, 135), (191, 219), (255, 255)), 9, (0, 0, 0)),
       "am": ((.42, .42, .16), ((0, 11), (64, 69), (128, 143), (204, 217), (255, 247)), 5, (3, -1, -13))}
# le giua mep khung va anh, theo canh ngan
LE = {"bau": .012, "tem": .07, "xe": .035, "goc": .06, "bo": 0, "tron": .035, "rang": .06, "phim120": .125, "khoet": .024, "phap": .11,
      "chi": .051, "chidoi": .06, "vom": .047, "lom": .046, "meday": .052, "phim": 0, "phimd": 0, "phimdo": 0,
      "nhon": .073, "bac": .067, "vai": .093, "bat": .054, "hoa4": .057, "gochoa": .114, "vongla": .143,
      "ren": .16, "dapnoi": .15, "luon": .09, "bangdinh": .075, "duongban": 0, "instax": 0, "instaxv": 0}
# phan le co dinh, khong tinh vao do day vien: giay trong suot quanh goc cai, mep den cua phim, khoang ho giua chi va anh
NGOAI = {"goc": .03, "phim120": .035, "chi": .045, "chidoi": .054, "vom": .042, "lom": .041, "meday": .042,
         "nhon": .06, "bac": .059, "vai": .08, "bat": .042, "hoa4": .049, "gochoa": .11, "vongla": .139, "ren": .125, "dapnoi": .12, "luon": .035, "bangdinh": .035}
# le khong deu, nguoi dung chi doi duoc mau: trai tren phai duoi theo canh ngan
CUNG = {"duongban": (.115, .235, .115, .25), "instax": (.052, .087, .052, .192), "instaxv": (.069, .094, .069, .237)}
TI_LE = {"tron": 1, "hoa4": 1, "duongban": 1, "instax": 108 / 86, "instaxv": 72 / 86}  # ngang tren doc cua ca khung khi moi chon hinh
CO_BONG = ("tem", "xe", "goc", "rang", "phim120", "ren", "dapnoi", "luon", "bangdinh", *CUNG)  # the giay trang, khong co bong thi chim vao nen trang
CHI = ("chi", "chidoi", "vom", "lom", "meday", "nhon", "bac", "vai", "bat", "hoa4", "gochoa", "vongla")  # khung chi co duong chi quanh anh, khong co giay: do day vien la do day chi
PHIM = ("phim", "phimd", "phimdo")  # phim 35 mm chay ngang, chay doc, chay ngang va khoanh do
VIEN_DEU = ("bau", "tron", "khoet", "phap", "ren", "dapnoi", "luon", "bangdinh", *CUNG, *CHI)  # khong lam canh duoi day kieu Polaroid duoc
VANG = "#b08d4c"
MAU = {"chidoi": VANG, "vom": VANG, "lom": "#c9a765", "meday": VANG, "phap": "#cfd8cf", "khoet": "#f1eee6", "nhon": VANG, "bac": "#c9a765", "vai": "#7d2b32", "bat": "#c9a765", "hoa4": VANG, "gochoa": "#8a6d3a",
       "vongla": "#5d7360", "ren": "#fbf7ee", "dapnoi": "#f6efe7", "luon": "#fbf4ea", "duongban": "#f5f3ee", "instax": "#fdfcf9", "instaxv": "#191817"}  # mau vien khi nguoi dung chua chon, cac hinh khac la trang


# ---------- den trang ----------
@lru_cache(4)
def _hat(co):
    """O nhieu 1024 px, moi hat rong co px."""
    n = np.random.default_rng(1).normal(128, 40, (1024, 1024)).clip(0, 255).astype(np.uint8)
    canh = max(64, round(1024 * co))
    return Image.fromarray(n).resize((canh, canh), Image.Resampling.BICUBIC if co > 1 else Image.Resampling.BOX)


def den_trang(im, kieu, co_hat):
    """co_hat: be rong mot hat theo px, de ban xem truoc va ban in co hat to nhu nhau."""
    trong_so, cong, hat, lech = DEN[kieu]
    xam = im.convert("L", (*trong_so, 0)).point([round(v) for v in np.interp(range(256), *zip(*cong))])
    o = _hat(round(max(.25, co_hat), 2)).point([round(128 + (v - 128) * hat / 40) for v in range(256)])
    nhieu = Image.new("L", im.size)
    for y in range(0, im.height, o.height):
        for x in range(0, im.width, o.width):
            nhieu.paste(o, (x, y))
    xam = Image.composite(ImageChops.add(xam, nhieu, 1, -128), xam, xam.point([round(90 + 660 * (v / 255 * (1 - v / 255))) for v in range(256)]))  # vung xam nhieu hat hon den va trang
    return Image.merge("RGB", [xam.point([min(255, max(0, round(v + d * v / 255))) for v in range(256)]) if d else xam for d in lech])


# ---------- hinh dang khung ----------
def _mat_na(w, h, ve):
    """Ve o co lon roi thu nho cho min mep. Khung in da du min thi ve thang."""
    s = 3 if max(w, h) < 2000 else 1
    m = Image.new("L", (w * s, h * s), 0)
    ve(ImageDraw.Draw(m), s)
    return m.reduce(s) if s > 1 else m


def _mep_xe(w, h, sau, hat):
    """Duong xe quanh hinh w x h, an vao toi da sau px. Cung hat thi cung duong xe o moi co."""
    r, canh, d = random.Random(hat), min(w, h), .5
    diem = []
    for (x0, y0), (dx, dy), (nx, ny) in (((0, 0), (w, 0), (0, 1)), ((w, 0), (0, h), (-1, 0)), ((w, h), (-w, 0), (0, -1)), ((0, h), (0, -h), (1, 0))):
        n = max(8, round(110 * (abs(dx) + abs(dy)) / canh))
        for i in range(2, n - 1):  # chua hai dau, khong thi goc co gai nhon
            d = min(1, max(0, d + r.uniform(-.28, .28)))
            diem.append((x0 + dx * i / n + nx * d * sau, y0 + dy * i / n + ny * d * sau))
    return diem


def _goc(w, h):
    c = round(.16 * min(w, h))
    return [[(0, 0), (c, 0), (0, c)], [(w, 0), (w - c, 0), (w, c)], [(0, h), (c, h), (0, h - c)], [(w, h), (w - c, h), (w, h - c)]]


def _cung(x, y, rx, ry, tu, den):
    """Cung tron tam (x, y) tu goc tu den goc den, do."""
    n = max(2, abs(den - tu))
    return [(x + rx * math.cos(math.radians(tu + (den - tu) * i / n)), y + ry * math.sin(math.radians(tu + (den - tu) * i / n))) for i in range(n + 1)]


def _duong(dang, x0, y0, x1, y1, r=0, lui=0):
    """Duong bao cua hinh trong hop. r: ban kinh goc bo hay goc lom. lui: hop da thu vao bao nhieu so voi tam cung lom."""
    if dang in ("bau", "tron", "meday"):
        return _cung((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 0, 360)
    if dang == "vom":
        rx, ry = (x1 - x0) / 2, min((x1 - x0) / 2, (y1 - y0) * .6)
        return _cung(x0 + rx, y0 + ry, rx, ry, 180, 360) + [(x1, y1), (x0, y1)]
    if dang == "lom":
        a, b, c, d, r = x0 - lui, y0 - lui, x1 + lui, y1 + lui, r + lui
        g = round(math.degrees(math.asin(lui / r)))
        return _cung(a, b, r, r, 90 - g, g) + _cung(c, b, r, r, 180 - g, 90 + g) + _cung(c, d, r, r, 270 - g, 180 + g) + _cung(a, d, r, r, 360 - g, 270 + g)
    if r > 0 and dang not in ("chi", "chidoi"):
        return _cung(x0 + r, y0 + r, r, r, 180, 270) + _cung(x1 - r, y0 + r, r, r, 270, 360) + _cung(x1 - r, y1 - r, r, r, 0, 90) + _cung(x0 + r, y1 - r, r, r, 90, 180)
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _khung_chi(im, dang, w, h, cho, mau):
    """Anh va mot duong chi chay song song quanh anh, giua hai cai la khoang trong suot. Me day co them mot chi manh ben ngoai."""
    canh, da = min(w, h), lambda d, s, ds, f: d.polygon([(x * s, y * s) for x, y in ds], fill=f)
    day, r = max(1, cho[0] - round(NGOAI[dang] * canh)), .1 * canh
    vong = [(0, max(1, day / 3)), (cho[0] - .022 * canh - day, day)] if dang == "meday" else [(0, max(1, day * .6)), (.024 * canh, day)] if dang == "chidoi" else [(0, day)]

    def chi(d, s):
        for le, t in vong:
            da(d, s, _duong(dang, le, le, w - le, h - le, r), 255)
            da(d, s, _duong(dang, le + t, le + t, w - le - t, h - le - t, r, t), 0)
    the = Image.new("RGBA", (w, h), mau or MAU.get(dang, "#ffffff"))
    the.putalpha(_mat_na(w, h, chi))
    anh = Image.new("RGBA", (w, h))
    anh.paste(im, cho)
    trong = Image.new("L", (w, h))
    trong.paste(_mat_na(*im.size, lambda d, s: da(d, s, _duong(dang, 0, 0, *im.size, .092 * canh), 255)), cho)
    anh.putalpha(trong)
    return Image.alpha_composite(the, anh)


def _thu(dang, w, h, t):
    """Duong bao cua khung w x h thu vao deu t px, cac khung cua so ve tay."""
    if dang == "bat":
        c = .195 * min(w, h) - .586 * t
        return [(t + c, t), (w - t - c, t), (w - t, t + c), (w - t, h - t - c), (w - t - c, h - t), (t + c, h - t), (t, h - t - c), (t, t + c)]
    giua = w / 2
    if dang == "nhon":  # hai cung tron gap nhau o dinh
        ban, cao = 1.02 * w - t, .877 * w
        k = min(1, .6 * h / cao)
        het = 180 + round(math.degrees(math.acos((1.02 * w - giua) / ban)))
        trai = [(x, k * cao + k * y) for x, y in _cung(1.02 * w, 0, ban, ban, 180, het)]
        trai[-1] = (giua, trai[-1][1])
    elif dang == "bac":  # hai bac thang roi toi vom tron
        r, b = .246 * w, .15 * w
        k = min(1, .5 * h / (r + b))
        trai = [(t, k * (r + b) + t), (.12 * w + t, k * (r + b) + t), (.12 * w + t, k * r + t), (.254 * w + t, k * r + t)]
        trai += [(x, k * r + k * y) for x, y in _cung(giua, 0, r - t, r - t, 180, 270)]
    else:  # vai: goc lom noi len vom thap
        x0, q, len_ = .043 * w, .085 * w, .12 * w
        k = min(1, .5 * h / (q + len_))
        tu = 90 if x0 >= t else 90 - round(math.degrees(math.asin((t - x0) / (q + t))))
        trai = [(t, k * (len_ + q) + t)] if x0 >= t else []
        trai += [(x, k * len_ + k * y) for x, y in _cung(x0, 0, q + t, q + t, tu, 0)] + [(x, k * len_ + k * y) for x, y in _cung(giua, 0, giua - x0 - q - t, len_ - t, 180, 270)]
    return trai + [(w - x, y) for x, y in reversed(trai)] + [(w - t, h - t), (t, h - t)]


def _hoa4(d, s, w, h, t, f):
    """Hoa bon canh thu vao t: bon hinh tron va mot o giua."""
    cx, cy, a, b, r = w / 2, h / 2, .2625 * w, .2625 * h, .2375
    if r * min(w, h) <= t:
        return
    for x, y in ((cx - a, cy), (cx + a, cy), (cx, cy - b), (cx, cy + b)):
        d.ellipse([v * s for v in (x - r * w + t, y - r * h + t, x + r * w - t, y + r * h - t)], fill=f)
    d.polygon([(x * s, y * s) for x, y in ((cx - a, cy), (cx, cy - b), (cx + a, cy), (cx, cy + b))], fill=f)


# duong chi: [(bat dau, day theo do day nguoi dung chon, 0 la chi chinh)] theo canh ngan tu mep khung vao. Chi chinh cach anh mot khoang rieng
CHI_VE = {"nhon": ((0, .35), (.034, 0)), "bac": ((0, .4), (.021, .4), (.020, 0)), "vai": ((0, 1), (.048, .3)), "bat": ((0, .3), (.022, 0)), "hoa4": ((0, .4), (.02, 1))}
CHI_SAT = ("nhon", "bac", "bat")  # chi chinh tinh tu anh ra, hinh khac tinh tu mep vao


def _khung_cua(im, dang, w, h, cho, mau):
    """Khung cua so: vom nhon, vom bac, vai cong, tam canh, hoa bon canh. Hai hinh vai va hoa4 co giay kem duoi anh."""
    canh = min(w, h)
    day = max(1, cho[0] - round(NGOAI[dang] * canh))
    ve = (lambda d, s, t, f: _hoa4(d, s, w, h, t, f)) if dang == "hoa4" else (lambda d, s, t, f: d.polygon([(x * s, y * s) for x, y in _thu(dang, w, h, t)], fill=f))

    def chi(d, s):
        for tu, k in CHI_VE[dang]:
            t = cho[0] - tu * canh - day if not k else tu * canh
            ve(d, s, t, 255)
            ve(d, s, t + (max(1, day * k) if k else day), 0)
    lop = lambda nen, m: Image.merge("RGBA", (*nen.split(), m))
    the = lop(Image.new("RGB", (w, h), "#fbf7ee"), _mat_na(w, h, lambda d, s: ve(d, s, 0, 255) if dang not in CHI_SAT else None))
    anh = Image.new("RGB", (w, h))
    anh.paste(im, cho)
    the.alpha_composite(lop(anh, _mat_na(w, h, lambda d, s: ve(d, s, cho[0], 255))))
    the.alpha_composite(lop(Image.new("RGB", (w, h), mau or MAU[dang]), _mat_na(w, h, chi)))
    return the


@lru_cache(8)
def _hoa_la(ten, net, nen, canh):
    """Hoa, la ve san (hoa_tiet/k-*.webp): do la net, xanh la la phan to mau. canh: be ngang px."""
    with Image.open(Path(__file__).parent / "hoa_tiet" / f"k-{ten}.webp") as a:
        r, g, _ = a.convert("RGB").resize((canh, max(1, round(canh * a.height / a.width))), Image.Resampling.LANCZOS).split()
    the = Image.merge("RGBA", (*Image.new("RGB", r.size, nen).split(), ImageChops.lighter(r, g)))
    the.paste(net, (0, 0), r)
    return the


def _bon_goc(the, goc, x, y):
    """Dan mot goc hoa vao bon goc, cach mep x, y."""
    w, h = the.size
    for lat_ngang in (False, True):
        for lat_doc in (False, True):
            g = goc.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if lat_ngang else goc
            g = g.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if lat_doc else g
            the.alpha_composite(g, (w - x - g.width if lat_ngang else x, h - y - g.height if lat_doc else y))


def _khung_hoa(im, dang, w, h, cho, mau):
    """gochoa: duong chi va bon goc hoa. vongla: anh bau duc trong vong nguyet que."""
    canh, net = min(w, h), mau or MAU[dang]
    nen, day = "#%02x%02x%02x" % _pha(net, -.84), max(1, cho[0] - round(NGOAI[dang] * canh))
    the = Image.new("RGBA", (w, h))
    if dang == "gochoa":
        the.paste(im, cho)
        x = round(.057 * canh)
        ImageDraw.Draw(the).rectangle((x, x, w - 1 - x, h - 1 - x), outline=net, width=day)
        _bon_goc(the, _hoa_la("goc", net, nen, round(.314 * canh)), 0, 0)
        return the
    the.paste(im, cho, _mat_na(*im.size, lambda d, s: d.ellipse((0, 0, im.width * s - 1, im.height * s - 1), fill=255)))
    dai = round(.09 * canh)
    la, rx, ry = _hoa_la("la", net, nen, dai), (w - 1.3 * dai) / 2, (h - 1.3 * dai) / 2
    n = 2 * round(math.pi * (rx + ry) / 2 / (.082 * canh))
    for i in range(n):  # tu day (90 do) di len hai ben, la mem theo chieu di
        ben = 1 if i % 2 else -1
        t = math.radians(90 + ben * (i // 2 + 1.6) * 360 / (n + 2))
        goc = math.degrees(math.atan2(ry * math.cos(t) * ben, -rx * math.sin(t) * ben)) + (32 if i // 2 % 2 else -32)
        c = la.rotate(-goc, Image.Resampling.BICUBIC, expand=True)
        x, y = w / 2 + rx * math.cos(t) + .42 * dai * math.cos(math.radians(goc)) - c.width / 2, h / 2 + ry * math.sin(t) + .42 * dai * math.sin(math.radians(goc)) - c.height / 2
        the.alpha_composite(c, (min(w - c.width, max(0, round(x))), min(h - c.height, max(0, round(y)))))
    for dx, co in ((-.105, .1), (.105, .1), (0, .14)):
        hoa = _hoa_la("hoa", net, nen, round(co * canh))
        the.alpha_composite(hoa, (round(w / 2 + dx * canh - hoa.width / 2), h - hoa.height - (0 if not dx else round(.028 * canh))))
    return the


def _ren(d, s, w, h, le):
    """Giay ren: mep vo so, moi vo co vong lo nho, ben trong them hai hang lo."""
    canh = min(w, h)
    r = .046 * canh
    d.rectangle((r * s, r * s, (w - r) * s, (h - r) * s), fill=255)
    tron = lambda x, y, r, f: d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=f)
    nx, ny = max(3, round((w - 2 * r) / (.0745 * canh))), max(3, round((h - 2 * r) / (.0745 * canh)))
    ds = [(r + (w - 2 * r) * i / nx, y, 0, u) for i in range(nx + 1) for y, u in ((r, -1), (h - r, 1))] + [(x, r + (h - 2 * r) * i / ny, u, 0) for i in range(1, ny) for x, u in ((r, -1), (w - r, 1))]
    for x, y, _, _ in ds:
        tron(x, y, r, 255)
    for x, y, u, v in ds:
        tron(x, y, .017 * canh, 0)
        for i in range(-2, 3):
            g = math.atan2(v, u) + .55 * i
            tron(x + .033 * canh * math.cos(g), y + .033 * canh * math.sin(g), .0052 * canh, 0)
        for k, co in ((.065, .0115), (.097, .006)):
            if r + (k - .046) * canh < min(x, w - x) + abs(u) * w and r + (k - .046) * canh < min(y, h - y) + abs(v) * h:
                tron(x - u * k * canh, y - v * k * canh, co * canh, 0)


def _luon(w, h, r, t=0):
    """Mep vo so quanh hinh w x h, vo ban kinh khoang r, day cua cac vo cach mep r + t."""
    a = r + t
    nx, ny = max(3, round((w - 2 * a) / (2 * r))), max(3, round((h - 2 * a) / (2 * r)))
    u, v, ds = (w - 2 * a) / nx, (h - 2 * a) / ny, []
    for i in range(nx):
        ds += _cung(a + u * (i + .5), a, u / 2, u / 2, 180, 360)
    for i in range(ny):
        ds += _cung(w - a, a + v * (i + .5), v / 2, v / 2, 270, 450)
    for i in range(nx):
        ds += _cung(w - a - u * (i + .5), h - a, u / 2, u / 2, 0, 180)
    for i in range(ny):
        ds += _cung(a, h - a - v * (i + .5), v / 2, v / 2, 90, 270)
    return ds


def _khung_phim(im, dang, w, h, cho, hat):
    """Mot khung phim 35 mm. Lo phim chia deu theo be dai nen cac khung sat nhau noi thanh mot dai."""
    if dang == "phimd":
        return _khung_phim(im.transpose(Image.Transpose.ROTATE_90), "phim", h, w, (cho[1], cho[0]), hat).transpose(Image.Transpose.ROTATE_270)
    the, n = Image.new("RGB", (w, h), "#14100d"), max(2, round(w / h * 7.4))
    the.paste(im, cho)
    chu = ImageFont.truetype(str(Path(__file__).parent / "kieu_chu" / "HankenGrotesk500.ttf"), max(1, round(.036 * h)))
    ImageDraw.Draw(the).text((w / 2, .158 * h), f"{hat + 1}A" if hat % 2 else str(hat + 1), "#d9853b", chu, "mm")

    def lo(d, s):
        d.rectangle((0, 0, w * s, h * s), fill=255)
        rong, cao = .057 * h, .08 * h
        for i in range(n):
            x = (i + .5) * w / n
            for y in (.09 * h, .91 * h):
                d.rounded_rectangle(((x - rong / 2) * s, (y - cao / 2) * s, (x + rong / 2) * s, (y + cao / 2) * s), .015 * h * s, fill=0)
    the.putalpha(_mat_na(w, h, lo))
    if dang == "phimdo":  # net but sap cua nguoi chon anh, hai dau khong khop nhau
        r = random.Random(hat)
        net = [((.5 + (.44 + .03 * i / 60) * math.cos(g)) * w, (.5 + (.44 - .05 * i / 60) * math.sin(g + .12)) * h) for i in range(61) for g in (-2.2 + i / 60 * 6.6 + r.uniform(-.004, .004),)]
        the.paste("#d8402c", (0, 0), _mat_na(w, h, lambda d, s: d.line([(x * s, y * s) for x, y in net], 255, max(1, round(.03 * h * s)), "curve")))
    return the


def _pha(mau, k):
    """Mau dam di k phan (am thi sang len)."""
    return tuple(round(v * (1 - k) if k > 0 else v - (255 - v) * k) for v in ImageColor.getrgb(mau))


def _mep_rang(w, h, hat):
    """Mep cat luon song cua anh thap nien 50."""
    r, canh, diem = random.Random(hat), min(w, h), []
    for dai, cho in ((w, lambda t, u: (t, u)), (h, lambda t, u: (w - u, t)), (w, lambda t, u: (w - t, h - u)), (h, lambda t, u: (u, h - t))):
        n = max(6, round(dai / canh * 13))
        for i in range(n):
            sau = canh * r.uniform(.007, .012)
            diem += [cho((i + j / 6) * dai / n, sau * math.sin(j / 6 * math.pi)) for j in range(6)]
    return diem


def the_anh(im, dang, w, h, cho, hat, mau=""):
    """The RGBA w x h co anh im dat o cho = (x, y), cat theo hinh dang. hat: so rieng cua khung, de hai mep xe canh nhau khong giong nhau.
    mau: mau giay (vien) nguoi dung chon, rong la giay trang nga va mep khoet cua o bau duc."""
    if dang in CHI_VE:
        return _khung_cua(im, dang, w, h, cho, mau)
    if dang in ("gochoa", "vongla"):
        return _khung_hoa(im, dang, w, h, cho, mau)
    if dang in CHI:
        return _khung_chi(im, dang, w, h, cho, mau)
    if dang in PHIM:
        return _khung_phim(im, dang, w, h, cho, hat)
    canh, the = min(w, h), Image.new("RGB", (w, h), mau or MAU.get(dang, "#fffdf8"))
    phan = lambda d, s, ds: d.polygon([(x * s, y * s) for x, y in ds], fill=255)
    if dang in ("bau", "tron"):
        ngoai = _mat_na(w, h, lambda d, s: d.ellipse((0, 0, w * s - 1, h * s - 1), fill=255))
        trong = _mat_na(*im.size, lambda d, s: d.ellipse((0, 0, im.width * s - 1, im.height * s - 1), fill=255))
        if dang == "bau" and not mau:
            the = Image.merge("RGB", [Image.linear_gradient("L").rotate(45).resize((w, h)).point([176 + v * 70 // 255 for v in range(256)])] * 3)  # mep bia khoet: toi o tren, sang o duoi
    elif dang == "tem":
        nx, ny = (max(4, round(v / canh * 13)) for v in (w, h))

        def ve(d, s):
            d.rectangle((0, 0, w * s, h * s), fill=255)
            r = .31 * canh / 13
            for x, y in [((i + .5) * w / nx, y) for i in range(nx) for y in (0, h)] + [(x, (i + .5) * h / ny) for i in range(ny) for x in (0, w)]:
                d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=0)
        ngoai, trong = _mat_na(w, h, ve), None
    elif dang == "xe":
        ngoai = _mat_na(w, h, lambda d, s: phan(d, s, _mep_xe(w, h, .018 * canh, hat)))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _mep_xe(*im.size, .022 * canh, hat + 1000)))
    elif dang == "bo":
        r = .06 * canh
        ngoai = _mat_na(w, h, lambda d, s: phan(d, s, _duong(dang, 0, 0, w, h, r)))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _duong(dang, 0, 0, *im.size, max(.015 * canh, r - cho[0]))))
    elif dang == "rang":
        ngoai, trong = _mat_na(w, h, lambda d, s: phan(d, s, _mep_rang(w, h, hat))), None
    elif dang == "phim120":
        ngoai, den = Image.new("L", (w, h), 255), round(NGOAI[dang] * canh)
        rong, cao = im.width + 2 * den, im.height + 2 * den
        the.paste("#0d0c0b", (cho[0] - den, cho[1] - den), _mat_na(rong, cao, lambda d, s: phan(d, s, _mep_xe(rong, cao, .012 * canh, hat))))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _duong(dang, 0, 0, *im.size, .02 * canh)))
    elif dang == "khoet":  # mep vat cua giay bo day: toi o tren va trai, sang o duoi va phai
        ngoai, trong = Image.new("L", (w, h), 255), None
        x, y, goc = *cho, the.getpixel((0, 0))
        for d4, k in ((((0, 0), (w, 0), (w - x, y), (x, y)), .17), (((w, 0), (w, h), (w - x, h - y), (w - x, y)), -.35), (((0, h), (w, h), (w - x, h - y), (x, h - y)), -.6), (((0, 0), (x, y), (x, h - y), (0, h)), .1)):
            ImageDraw.Draw(the).polygon(d4, fill=_pha("#%02x%02x%02x" % goc, k))
    elif dang == "phap":  # tu ngoai vao: chi manh, chi dam, dai mau giua hai chi, nep vang sat anh
        ngoai, trong, ve = Image.new("L", (w, h), 255), None, ImageDraw.Draw(the)
        for le, mau_o in ((0, "muc"), (.02, "giay"), (.118, "muc"), (.161, "giay"), (.27, "muc"), (.285, "dai"), (.735, "muc"), (.75, "giay"), (.925, VANG)):
            x = round(le * cho[0]) if le else 0
            ve.rectangle((x, x, w - 1 - x, h - 1 - x), fill={"muc": "#6f6a5e", "giay": "#fbf8f0", "dai": mau or MAU[dang]}.get(mau_o, mau_o))
    elif dang == "ren":
        ngoai, trong = _mat_na(w, h, lambda d, s: _ren(d, s, w, h, cho[0])), None
    elif dang == "luon":
        r = .032 * canh
        ngoai = _mat_na(w, h, lambda d, s: phan(d, s, _luon(w, h, r)))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _luon(*im.size, r)))
    elif dang == "dapnoi":  # giay day, hoa va duong vien dap noi: net sang lech len tren, net toi o duoi
        ngoai, giay = Image.new("L", (w, h), 255), the.getpixel((0, 0))
        trong = _mat_na(*im.size, lambda d, s: d.ellipse((0, 0, im.width * s - 1, im.height * s - 1), fill=255))
        for mau_net, lech in ((_pha("#%02x%02x%02x" % giay, -.8), 1), (_pha("#%02x%02x%02x" % giay, .2), 0)):
            lop, x = Image.new("RGBA", (w, h)), round(.043 * canh)
            _bon_goc(lop, _hoa_la("goc", "#%02x%02x%02x" % mau_net, "#%02x%02x%02x" % giay, round(.3 * canh)), round(.05 * canh), round(.05 * canh))
            net, k = ImageDraw.Draw(lop), max(1, round(.006 * canh))
            net.rectangle((x, x, w - x, h - x), outline=mau_net, width=k)
            v = cho[0] - round(.04 * canh)
            net.ellipse((v, v, w - v, h - v), outline=mau_net, width=k)
            u = lech * max(1, round(.005 * canh))
            the.paste(lop.convert("RGB"), (u, u), lop.getchannel("A"))
    elif dang == "bangdinh":  # anh in vien trang dan mot mieng bang dinh giay o tren
        le = round(NGOAI["bangdinh"] * canh)
        ngoai, trong = _mat_na(w, h, lambda d, s: d.rectangle((le * s, le * s, (w - le) * s - 1, (h - le) * s - 1), fill=255)), None
    elif dang == "duongban":
        ngoai, trong = _mat_na(w, h, lambda d, s: phan(d, s, _duong(dang, 0, 0, w, h, .045 * canh))), _mat_na(*im.size, lambda d, s: phan(d, s, _duong(dang, 0, 0, *im.size, .015 * canh)))
        k = round(.017 * canh)
        the.paste("#0d0c0b", (cho[0] - k, cho[1] - k, cho[0] + im.width + k, cho[1] + im.height + k), _mat_na(im.width + 2 * k, im.height + 2 * k, lambda d, s: phan(d, s, _duong(dang, 0, 0, im.width + 2 * k, im.height + 2 * k, .025 * canh))))
        ImageDraw.Draw(the).text((.9 * w, .92 * h), str(hat + 1), "#b5432f", ImageFont.truetype(str(Path(__file__).parent / "kieu_chu" / "HankenGrotesk500.ttf"), max(1, round(.055 * canh))), "mm")
    elif dang in CUNG:  # instax
        ngoai, trong = _mat_na(w, h, lambda d, s: phan(d, s, _duong(dang, 0, 0, w, h, .02 * canh))), None
    else:
        le = round(NGOAI["goc"] * canh)
        ngoai = _mat_na(w, h, lambda d, s: [d.rectangle((le * s, le * s, (w - le) * s - 1, (h - le) * s - 1), fill=255), *(phan(d, s, g) for g in _goc(w, h))])
        trong = None
    the.paste(im, cho, trong)
    if dang == "goc":
        for g in _goc(w, h):
            ImageDraw.Draw(the).polygon(g, fill="#4a4540")
    the.putalpha(ngoai)
    if dang == "bangdinh":
        rong, cao = round(.36 * canh), round(.085 * canh)
        bang = Image.new("RGBA", (rong, cao), (232, 217, 164, 214))
        bang.putalpha(ImageChops.multiply(bang.getchannel("A"), _mat_na(rong, cao, lambda d, s: d.polygon([(x * s, y * s) for x, y in [(0, 0), (rong, 0), *((rong - (i % 2) * .02 * canh, i * cao / 8) for i in range(9)), (rong, cao), *(((i % 2) * .02 * canh, cao - i * cao / 8) for i in range(9))]], fill=255))))
        bang = bang.rotate(random.Random(hat).uniform(-4, 4), Image.Resampling.BICUBIC, expand=True)
        the.alpha_composite(bang, ((w - bang.width) // 2, 0))
    return the


def lot(dang, hop, f):
    """Khuon mat f = (x0, y0, x1, y1) co loi ra ngoai phan anh hien trong o bau duc hay o vom khong."""
    if dang not in ("bau", "tron", "meday", "hoa4", "vongla", "dapnoi", "vom", "nhon", "bac"):
        return False
    cx, cy, rx, ry = (hop[0] + hop[2]) / 2, (hop[1] + hop[3]) / 2, (hop[2] - hop[0]) / 2, (hop[3] - hop[1]) / 2
    if dang in ("vom", "nhon", "bac"):
        ry = min(rx, 1.2 * ry)
        cy = hop[1] + ry
    mx, my = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    return any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1 for x, y in ((mx, f[1]), (mx, f[3]), (f[0], my), (f[2], my)) if dang not in ("vom", "nhon", "bac") or y < cy)
