"""Trang chu: cac phong cach, moi phong cach vai loai trang (cac_loai). Nguoi dung go chu va chon trong it font hop phong cach; co, mau va cho dat nam het o day.
Chu cua mot trang nam trong khung: k["chu"] = {k: phong cach, l: loai trang, d: {"loai.truong": chu}, f: font, neu khac mac dinh, bo, an: cac truong da xoa, dang an, z: {truong: thu tu lop}}. Chu nguoi dung tu them xem chu_them.py. O anh cua trang van la khung tu sua binh thuong.
Toa do trong bang duoi: phan tram be ngang va be cao cua trang giay (khong tinh bleed va vung nut bam cua app). Co chu: phan tram be ngang trang 4:5."""
import json
import math
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps

import hinh
from viec import L

DAY = Path(__file__).resolve().parent / "kieu_chu"
MAU = 1000  # do chu tren trang rong nhu nay roi moi thu phong, de ban xem truoc va ban xuat xuong dong giong nhau
CO_NHO = 1.2

BV, BOD, JOS, LEA, HAN, ANT, PHU, LOB, VIA = "BeVietnamPro400", "LibreBodoni400", "JosefinSans300", "LeagueGothic400", "HankenGrotesk500", "Anton400", "Phudu500", "Lobster400", "ViaodaLibre400"
UPR, COR, CORI, GRE, OLD, XAN, SCR = "CormorantUpright400", "CormorantGaramond400", "CormorantGaramond400i", "GrenzeGotisch400", "OldStandardTT400", "XanhMono400", "ImperialScript400"
GV, MC, PFI = "GreatVibes400", "MeaCulpa400", "PlayfairDisplay400i"
PD = "PlayfairDisplay400"
TRANG_, DEN_, DO, VANG = "#ffffff", "#1c1b19", "#a51f1c", "#f6c945"

LOAI = {"ten": ("Names", "Tên"), "loi": ("Vow", "Lời hứa"), "chuong": ("Chapter", "Chương"), "chu": ("Caption", "Chú thích")}
# truong: (nhan, chu mau). Chu mau chi hien khi xem truoc, khong bao gio duoc xuat
TRUONG = {"ten.chinh": (("Names", "Tên"), "Đức & Nguyệt"), "ten.phu": (("Date", "Ngày"), "12.12.2026"),
          "loi.chinh": (("Vow or letter", "Lời hứa, lời nhắn"), "Anh không hứa ngày nào cũng vui. Anh chỉ hứa ngày nào cũng về ăn cơm với em."), "loi.phu": (("Signed", "Người viết"), "Lời hứa của chú rể"),
          "chuong.chinh": (("Chapter", "Tên chương"), "Tiệc tối"), "chuong.phu": (("Line below", "Dòng phụ"), "Từ 18:30 tới lúc tắt đèn"),
          "chu.chinh": (("Caption", "Chú thích"), "Cô dâu vào sảnh"), "chu.phu": (("Time or place", "Giờ, nơi chốn"), "19:05")}

# phong cach "phong-su": giay va chu tren trang nhieu anh
LOAI_PS = {"p1": ("Paper Band", "Dải giấy"), "p2": ("Paper Card", "Thiệp giấy"), "p3": ("Diagonal", "Dải chéo"), "p4": ("Nine Frames", "Chín ô"), "p5": ("On the Seam", "Chữ vắt"), "p6": ("Numbered", "Đánh số"),
           "p7": ("Nine on a Photo", "Chín ảnh trên nền"), "p8": ("Name Tile", "Ô tên"), "p9": ("Word Tile", "Ô lời"), "p11": ("Four Around an Axis", "Bốn ảnh quanh trục"), "p12": ("Photo and Strip", "Ảnh lớn, dải nhỏ"), "p13": ("Surrounded", "Vây quanh"),
           "p14": ("Side Strip", "Dải bên phải"), "p15": ("Three Columns", "Ba cột"), "p16": ("Mixed Bands", "Đen trắng xen màu"), "p17": ("Overlap", "Chồng nhẹ"), "p18": ("Magazine Page", "Trang tạp chí")}
# phong cach "cum-anh" va "trang-doi": bo cuc nhieu anh co cho cho chu. Trang doi trai tren ca hai trang
LOAI_CUM = {"d3a": ("Diagonal Cloud", "Mây chéo"), "d3b": ("Round Cluster", "Cụm tròn"), "d3c": ("Stairs", "Bậc thang"), "x6": ("Checkerboard", "Bàn cờ"), "x7": ("Brick Wall", "Tường gạch"), "x8": ("Photo Border", "Khung ảnh quanh tên")}
LOAI_DOI = {"a1b": ("Large and Small", "Một lớn, một nhỏ"), "a3": ("Staggered Pair", "Đôi lệch"), "a9a": ("Cluster and Words", "Cụm ảnh và lời"), "a9b": ("Cluster and Chapter", "Cụm ảnh và chương"), "s1b": ("Hanging Photos", "Treo đỉnh"),
            "s4": ("Far Apart", "Hai đầu xa"), "d6a": ("Diagonal Cloud", "Mây chéo"), "d6b": ("Arch", "Vòm"), "d6c": ("Wave", "Dải lượn")}
# phong cach "hoa-tiet": khung va vien tren nen hoa tiet, xem hoa.py. Nen dat vao trang luc chon mau, sau do nguoi dung doi duoc
LOAI_HT = {"b1a": ("Double gold line", "Hai đường vàng"), "b1b": ("Arch on a photo", "Cổng vòm trên ảnh"), "b2a": ("Three steps on linen", "Ba bậc trên vải lanh"), "b2b": ("Three steps on gingham", "Ba bậc trên caro"),
           "b3a": ("Opposite corners", "Hai góc đối"), "b4a": ("Pair on stripes", "Cặp ảnh trên nền sọc"), "b5a": ("Steps on red", "Bậc chạm góc nền đỏ"), "b6a": ("Rounded film columns", "Hai cột bo góc như phim"),
           "b7a": ("Cross on leather", "Chữ thập trên da"), "b8a": ("Checkerboard with words", "Bàn cờ có chữ"), "b9a": ("Four like stamps", "Khối bốn ảnh như tem"), "b10a": ("French mats on leather", "Bo giấy Pháp trên da"),
           "b10b": ("Gold line around three", "Đường vàng ôm ba ảnh"), "d2a": ("Open grid", "Lưới khuyết"), "d3d": ("Diagonal cloud on leather", "Mây chéo trên da"), "p4a": ("Nine on linen", "Chín ô trên vải lanh")}
NEN_HT = {"b1a": "", "b1b": "", "b2a": "lanh #6f7a66", "b2b": "caro #fbf4ef #e6b9ae", "b3a": "tien #f3ece0 #c9b48f", "b4a": "socban #f6f0e4 #e9dfcb", "b5a": "tien #5c1a1e #7d3034", "b6a": "#121212",
          "b7a": "da-hat #8a5a3c", "b8a": "chambi #f8ecec #d99fa4", "b9a": "", "b10a": "da-hat #3f5a4a", "b10b": "lanh #e9e0cf", "d2a": "tien #26372f #48604f", "d3d": "da-hat #6e2a2a", "p4a": "lanh #d8bfb4"}
# phong cach "khung-chu": khung anh co san cho go chu (tem ve, phong bi, dai anh chup lien...). Nen la nen rieng cua trang nen doi duoc nhu nen thuong
LOAI_KC = {"k6": ("Photo in the Date", "Ảnh trong con số"), "k8": ("Vellum", "Giấy can phủ mờ"), "k9": ("Ticket", "Vé"), "k10": ("Envelope", "Phong bì"),
           "n21": ("Slide Mounts", "Khung dương bản"), "n22": ("Photo Booth", "Dải photobooth"), "n24": ("Studio Card", "Ảnh hiệu xưa")}
NEN_KC = {"k6": "#ffffff", "k9": "giay #26323f", "k10": "giay #8a9b8a", "n21": "lanh #34475d", "n22": "quat #ecd3ce #c98d89", "n24": "da-sap #5b2320"}
# phong cach "vo": chu va cho dat anh tren mat truoc bia album, ve o vo.py
LOAI_VO = {"b1": ("Stamped Leather", "Da dập chìm"), "b2": ("Leather with Window", "Da khoét cửa sổ ảnh"), "b3": ("Foiled Linen", "Vải lanh ép kim"), "b4": ("Velvet, Oval Frame", "Nhung, khung bầu dục"),
           "b5": ("Clear Acrylic", "Mica trong"), "b6": ("Two Materials", "Hai chất liệu"), "b7": ("Full Photo Wrap", "Ảnh bọc trọn bìa"), "b8": ("Engraved Wood", "Gỗ khắc laser")}
AN = ("lop", "vo", "luoi")  # khong nam trong bang phong cach trang chu
TAI_CHO = {"phong-su": LOAI_PS, "cum-anh": LOAI_CUM, "trang-doi": LOAI_DOI, "khung-chu": LOAI_KC, "hoa-tiet": LOAI_HT}  # doi ngay trang dang mo, khong them trang moi


def cac_loai(kieu):
    return {**TAI_CHO, "lop": LOAI_LOP, "vo": LOAI_VO, "luoi": {"sang": ("Light", "Chữ sáng"), "toi": ("Dark", "Chữ tối")}}.get(kieu, LOAI)


def _ma(kieu, loai, truong):
    """Truong da ghi du ma, nhu "ten.chinh", thi dung chung cho moi loai trang."""
    return truong if "." in truong else f"lop.{truong}" if kieu == "lop" else f"{loai}.{truong}"


# phong cach "lop": chu va nguoi chong lop, ve o lop.py. Chin mau dung chung hai o chu, doi mau khong mat chu
LOAI_LOP = {"tua": ("Headline", "Tựa báo"), "cao": ("Tall fade", "Cao mờ chân"), "net": ("Outline", "Nét trước"), "hai": ("Two layers", "Hai lớp"), "khung": ("Step out", "Bước ra khung"),
            "anh": ("Around photo", "Quanh ảnh"), "suot": ("Column", "Khung suốt"), "rong": ("Wide frame", "Khung rộng"), "mo": ("Soft edge", "Mờ bốn phía")}
LOP_MAU = {"tua": ("NGÀY CƯỚI", ""), "cao": ("MINH", ""), "net": ("THƯƠNG", "NHAU"), "hai": ("CƯỜI LÊN", "một ngày vui"), "khung": ("Một ngày của hai đứa", "")}  # con lai: Thương, nhau


def C(truong, x, y, w, h, font, co, mau=DEN_, can="l", doc="t", lh=1.25, gian=0, hoa=False, bong="", anh=False, cot=1, quay=False, o=None, cat=False):
    """Mot khoi chu. quay: chu doc tu duoi len, khoi van la x, y, w, h. can: l, c, r. doc: t, m, b. gian: khoang cach chu theo co chu. bong: mau bong khoi. anh: chu nam tren anh, chuong trinh lam toi nen neu can.
    o: chu nam tren giay cua o anh thu may, moi so la phan tram khung cua o do, keo hay nghieng o thi chu theo. cat: chu la lo khoet, anh hien ben trong."""
    return dict(loai="chu", truong=truong, x=x, y=y, w=w, h=h, font=font, co=co, mau=mau, can=can, doc=doc, lh=lh, gian=gian, hoa=hoa, bong=bong, anh=anh, cot=cot, quay=quay, o=o, cat=cat)


def A(x, y, w, h, vien=0, mau="", xoay=0, lot=0, den="", dang="", do=0):
    """lot: anh nen nam duoi giay va anh khac. 1 de nguyen, 2 lam mo va toi, 3 chi lam toi. 4: anh chinh bi giay che mot phan. dang: hinh khung (hinh.LE). do: 1 la co bong do. den: kieu den trang san co cua o (hinh.DEN), nguoi dung doi duoc.
    xoay: goc nghieng cua dai anh; khi do toa do theo truc cua dai, goc o tam trang, moi so la phan tram be ngang trang, va o duoc phep thoi ra ngoai trang."""
    return dict(loai="anh", h=(x, y, w, h), vien=vien, mau=mau, xoay=xoay, lot=lot, den=den, dang=dang, do=do)


def V(x, y, w, h, vien, mau="", **k):
    """O anh x, y, w, h co them vien nam ngoai anh, tinh cho trang 4:5."""
    return A(x - vien, y - .8 * vien, w + 2 * vien, h + 1.6 * vien, vien, mau, **k)


@lru_cache(1)
def _bo_khung():
    return {k["id"]: k["o"] for k in json.loads((DAY.parent / "khung/khung.json").read_text(encoding="utf-8"))["khung"]}


def M(ma):
    """Cac o anh lay tu mot khung mau khong chu."""
    return [A(*(100 * v for v in o["o"])) for o in _bo_khung()[ma]]


def N(hinh, dau, hop=(0, 0, 100, 100)):
    """Trang chong lop. hinh: day (nen phu ca trang), hop, mo (mo bon phia), rong la bo han nen. dau: dinh dau nguoi, phan be cao trang."""
    return dict(loai="lop", hinh=hinh, dau=dau, hop=hop)


def R(x, y, w, h, nen="", net=0, mau="", tren=False):
    """Hinh chu nhat: to nen, hoac ke vien day net. tren: giay nam tren anh nen (A co lot), duoi cac anh khac."""
    return dict(loai="hop", x=x, y=y, w=w, h=h, nen=nen, net=net, mau=mau, tren=tren)


def T(dang, x, y, w, h, nen="", mau="", xoay=0, tren=False, o=0):
    """To giay co hinh, ve o _ve_giay: the, ve, dai, bi, can (giay can mo phu len canh trai anh), lo (nen trang phu len anh, khoet theo chu cat). xoay nhu A. o: chi ve khi trang co toi o anh nay."""
    return dict(loai="giay", dang=dang, x=x, y=y, w=w, h=h, nen=nen, mau=mau, xoay=xoay, tren=tren, o=o)


def _dai(tx, ty, xoay, hop):
    """Hop trong dai giay tam (tx, ty) tinh tu tam trang, nghieng xoay do: doi sang truc cua dai nhu A va T can. Moi so la phan tram be ngang trang."""
    g, (x, y, w, h) = math.radians(xoay), hop
    return tx * math.cos(g) - ty * math.sin(g) + x, tx * math.sin(g) + ty * math.cos(g) + y, w, h


def _dai_anh(tx, xoay, o):
    """Mot dai photobooth bon anh, o anh dau la o thu may."""
    return [T("dai", *_dai(tx, -.5, xoay, (-14, -54, 28, 108)), nen="#fbfaf7", xoay=xoay, o=o), *(A(*_dai(tx, -.5, xoay, (-11.5, -51.5 + 23.6 * i, 23, 22.2)), xoay=xoay, den="mem") for i in range(4)),
            C("ten.phu", 0, 107, 100, 36, CORI, 15.5, "#3a3733", "c", "m", o=o + 3)]


def S(font, co, mau=DEN_):
    """So thu tu ngay tren goc trai moi anh, di theo khung khi keo."""
    return dict(loai="so", font=font, co=co, mau=mau)


def K(x, y, w, mau, net=.3, dut=False):
    return dict(loai="ke", x=x, y=y, w=w, mau=mau, net=net, dut=dut)


TOAN = (0, 0, 100, 100)  # sat mep giay thi tran ra het bleed
XI, NGA, GIAY, KEM = "#0c0c0d", "#ece4d3", "#f3f0e8", "#f4efe2"
LUC, LUC_DAM, CAM, SON, XAM = "#2f4a3f", "#22352d", "#ffd84a", "#e4392b", "#55534e"
RACH = "#8b8371"
KEM_AM, DO_GACH = "#f3e9d8", "#8f2a22"
GIAY_AM = "#f1ede6"
PS_TUA = {"ps.tua": (("Title", "Tiêu đề"), "Ngày mình cưới")}
_cum_a9 = [A(112, 14, 40, 33), A(154, 14, 30, 33), A(112, 48.5, 26, 37.5), A(140, 48.5, 44, 24), A(140, 74, 44, 12)]
_ba_bac = [V(40, 5, 53, 60, 1.1, do=1), V(9, 37, 44, 36, 1.1, do=1), V(44, 67, 24, 28, 1.1, do=1)]
VANG = "#c6a15b"
_vien = R(5, 4, 90, 92, net=.25, mau=RACH)
_bien = R(4, 3.2, 92, 93.6, net=.7, mau=VANG)

# {phong cach: (ten, mau nen, {loai trang: cac hinh tu duoi len}, {truong rieng: (nhan, chu mau)})}
KIEU = {
    "thoi-trang": (("Fashion", "Thời trang"), TRANG_, {
        "ten": [A(*TOAN), C("chinh", 2, 2, 96, 26, BOD, 41, TRANG_, "c", lh=1.05, gian=-.04, anh=True), C("phu", 70, 34, 24, 10, BV, 2.7, TRANG_, "r", lh=1.5, anh=True)],
        "loi": [C("chinh", 9, 9, 82, 66, BOD, 9.5, lh=1.24, gian=-.01), C("phu", 9, 86, 70, 6, BV, 2.8, XAM, doc="b")],
        "chuong": [C("chinh", 5, 4, 90, 30, BOD, 27, lh=1.08, gian=-.03, doc="b"), A(5, 39, 62, 55), C("phu", 71, 74, 24, 20, BV, 2.8, XAM, doc="b", lh=1.5)],
        "chu": [A(7, 6, 86, 73), C("chinh", 7, 82, 56, 13, BOD, 5.2, lh=1.25), C("phu", 65, 82, 28, 10, BV, 2.8, XAM, "r", lh=1.5)]}, {}),
    "dien-anh": (("Cinema", "Điện ảnh"), XI, {
        "ten": [A(0, 17, 100, 45), C("chinh", 6, 67, 88, 12, JOS, 6.4, "#efe9dc", "c", hoa=True, gian=.28), C("phu", 8, 81, 84, 10, LEA, 3.5, "#a7a297", "c", lh=1.45, hoa=True, gian=.07)],
        "loi": [A(0, 20, 100, 48), C("chinh", 9, 72, 82, 17, JOS, 4.4, "#efe9dc", "c", lh=1.42), C("phu", 9, 92, 82, 4, LEA, 3, "#a7a297", "c", hoa=True, gian=.07)],
        "chuong": [C("chinh", 7, 34, 86, 22, JOS, 9.5, "#efe9dc", "c", "m", lh=1.35, hoa=True, gian=.28), C("phu", 10, 60, 80, 9, LEA, 3.8, "#a7a297", "c", lh=1.45, hoa=True, gian=.07)],
        "chu": [A(0, 8, 100, 38), A(0, 47.5, 100, 38), C("chinh", 6, 89, 62, 7, JOS, 3.8, "#efe9dc", lh=1.35), C("phu", 70, 89, 24, 6, LEA, 3.4, "#a7a297", "r", hoa=True, gian=.07)]}, {}),
    "thuy-si": (("Swiss", "Thụy Sĩ"), SON, {
        "ten": [A(36, 40, 64, 60), C("so", 5, 5, 90, 32, HAN, 50, TRANG_, gian=-.05), C("chinh", 6, 45, 27, 26, HAN, 4.4, TRANG_, lh=1.3), C("phu", 6, 80, 27, 15, HAN, 3.4, TRANG_, doc="b", lh=1.35)],
        "loi": [R(*TOAN, nen=TRANG_), C("chinh", 6, 6, 88, 68, HAN, 9, lh=1.2, gian=-.02), R(6, 86, 14, 1.1, nen=SON), C("phu", 6, 89, 80, 6, HAN, 3.4)],
        "chuong": [C("chinh", 5, 5, 90, 38, HAN, 18, TRANG_, lh=1.15, gian=-.035), A(36, 50, 64, 50), C("phu", 6, 70, 27, 25, HAN, 3.4, TRANG_, doc="b", lh=1.35)],
        "chu": [R(*TOAN, nen=TRANG_), A(0, 0, 100, 70), R(6, 75, 14, 1.1, nen=SON), C("chinh", 6, 79, 58, 16, HAN, 4.8, lh=1.25), C("phu", 68, 79, 26, 10, HAN, 3.4)]},
        {"ten.so": (("Large number", "Số lớn"), "12")}),
    "ca-nhac": (("Gig Poster", "Áp phích nhạc"), DEN_, {
        "ten": [A(*TOAN), C("phu", 5, 4, 90, 6, ANT, 4.4, CAM, hoa=True, anh=True), C("chinh", 5, 54, 90, 42, ANT, 25, CAM, doc="b", lh=1.27, hoa=True, anh=True)],
        "loi": [R(*TOAN, nen=CAM), C("chinh", 6, 5, 88, 80, ANT, 18, lh=1.3, hoa=True), C("phu", 6, 90, 88, 5, ANT, 4, hoa=True)],
        "chuong": [C("chinh", 5, 4, 90, 29, ANT, 32, CAM, lh=1.25, hoa=True, doc="b"), C("phu", 5, 36, 90, 5, ANT, 4.2, TRANG_, hoa=True), A(0, 44, 100, 56)],
        "chu": [A(5, 4, 90, 73), C("chinh", 5, 80, 90, 10, ANT, 8.5, CAM, lh=1.27, hoa=True), C("phu", 5, 92, 90, 4, ANT, 3.6, TRANG_, hoa=True)]}, {}),
    "bien-hieu": (("Saigon Sign", "Biển hiệu"), DO, {
        "ten": [_bien, A(14, 36, 72, 45, 1, VANG), C("dau", 10, 7, 80, 7, LOB, 7.4, TRANG_, "c"), C("chinh", 8, 15.5, 84, 17.5, PHU, 18, VANG, "c", "m", lh=1.24, hoa=True, bong="#40100e"), C("phu", 10, 85.5, 80, 7, PHU, 5.4, TRANG_, "c", "m", hoa=True)],
        "loi": [R(*TOAN, nen=VANG), R(4, 3.2, 92, 93.6, net=.7, mau=DO), C("chinh", 11, 11, 78, 66, LOB, 11, DO, "c", "m", lh=1.35), C("phu", 11, 83, 78, 7, PHU, 4.6, DEN_, "c", "m", hoa=True)],
        "chuong": [_bien, A(14, 48, 72, 42, 1, VANG), C("chinh", 8, 7, 84, 28, PHU, 22, VANG, "c", "m", lh=1.24, hoa=True, bong="#40100e"), C("phu", 10, 37, 80, 8, LOB, 5.6, TRANG_, "c", "m")],
        "chu": [_bien, A(9, 7, 82, 66, 1, VANG), C("chinh", 9, 76, 82, 9, PHU, 7, VANG, "c", "m", lh=1.24, hoa=True), C("phu", 9, 87, 82, 5.5, LOB, 4.4, TRANG_, "c", "m")]},
        {"ten.dau": (("Line above", "Dòng trên"), "Đám cưới")}),
    "bia-sach": (("Book Cover", "Bìa sách"), NGA, {
        "ten": [C("chinh", 9, 8, 82, 38, VIA, 17, "#2b2a26", lh=1.22), A(48, 52, 43, 40), C("phu", 9, 78, 36, 14, VIA, 4.3, "#2b2a26", doc="b", lh=1.35)],
        "loi": [C("chinh", 13, 13, 74, 62, VIA, 7.6, "#2b2a26", lh=1.42), K(13, 83, 12, "#2b2a26"), C("phu", 13, 86, 74, 6, VIA, 3.8, "#2b2a26")],
        "chuong": [A(9, 7.5, 82, 52), C("chinh", 9, 64, 82, 19, VIA, 13, "#2b2a26", lh=1.2), C("phu", 9, 86, 82, 7, VIA, 4, "#2b2a26")],
        "chu": [A(21, 11, 58, 58), C("chinh", 14, 74, 72, 11, VIA, 4.8, "#2b2a26", "c", lh=1.35), C("phu", 14, 88, 72, 5, VIA, 3.4, "#2b2a26", "c")]}, {}),
    "thuc-don": (("Menu", "Thực đơn"), "#fbfaf6", {
        "ten": [_vien, C("chinh", 10, 9, 80, 16, UPR, 13, "#2d2a24", "c", lh=1.15), C("lich", 12, 31, 76, 48, COR, 5.2, "#2d2a24", "c", "m", lh=1.5), C("phu", 12, 86, 76, 5, CORI, 4.2, RACH, "c")],
        "loi": [_vien, C("chinh", 13, 16, 74, 58, CORI, 7, "#2d2a24", "c", "m", lh=1.38), C("phu", 13, 83, 74, 6, COR, 3.8, RACH, "c")],
        "chuong": [_vien, C("chinh", 11, 32, 78, 26, UPR, 15, "#2d2a24", "c", "m", lh=1.12), K(44, 62, 12, RACH, .25), C("phu", 13, 65, 74, 10, CORI, 4.8, RACH, "c", lh=1.35)],
        "chu": [_vien, A(13, 10, 74, 62), C("chinh", 13, 75.5, 74, 9, COR, 5, "#2d2a24", "c", lh=1.25), C("phu", 13, 87, 74, 5, CORI, 3.8, RACH, "c")]},
        {"ten.lich": (("Schedule", "Lịch trong ngày"), "Lễ gia tiên, 9:00\nRước dâu, 11:00\nTiệc, 18:30\nKhiêu vũ, 21:00")}),
    "bao-in": (("Newspaper", "Báo in"), GIAY, {
        "ten": [C("dau", 5, 3, 90, 11, GRE, 14, can="c", doc="m"), K(5, 16, 90, DEN_), C("phu", 5, 16.7, 90, 3.6, OLD, 2.8, can="c", doc="m"), K(5, 21, 90, DEN_), C("chinh", 5, 23, 90, 10.5, OLD, 9.5, can="c", doc="m", lh=1.15),
                A(5, 35, 90, 43), C("bai", 5, 80.5, 90, 16, OLD, 2.8, lh=1.42, cot=2)],
        "loi": [K(5, 6, 90, DEN_), K(5, 6.9, 90, DEN_), C("chinh", 8, 13, 84, 62, OLD, 9, can="c", doc="m", lh=1.27), K(38, 81, 24, DEN_), C("phu", 8, 84, 84, 6, OLD, 3.4, can="c"), K(5, 94, 90, DEN_)],
        "chuong": [C("chinh", 5, 4, 90, 17, GRE, 18, can="c", doc="m", lh=1.15), K(5, 23.5, 90, DEN_), C("phu", 5, 24.2, 90, 4.2, OLD, 3, can="c", doc="m"), K(5, 29, 90, DEN_), A(5, 32, 90, 63)],
        "chu": [A(5, 5, 90, 68), C("chinh", 5, 76, 90, 12, OLD, 7, lh=1.2), K(5, 90, 90, DEN_), C("phu", 5, 91.5, 90, 4.5, OLD, 3)]},
        {"ten.dau": (("Newspaper name", "Tên báo"), "Tin Hỷ"), "ten.bai": (("Story", "Bài báo"), "Cô dâu vào sảnh lúc bảy giờ năm phút, khăn voan dài hết lối đi. Khách mời đứng cả dậy để chụp hình. Chú rể đọc lời hứa bằng giấy viết tay. Tới lúc tắt đèn, bàn bạn thân vẫn chưa ai chịu về.")}),
    "tam-ve": (("Ticket", "Tấm vé"), LUC, {
        "ten": [R(9, 8, 82, 84, nen=KEM), A(9, 8, 82, 44), C("chinh", 14, 55, 72, 10, XAN, 8.4, LUC_DAM, doc="m", lh=1.2), K(9, 69, 82, LUC, .6, True), C("phu", 14, 74, 38, 13, XAN, 3.4, LUC_DAM, lh=1.6), C("cho", 54, 74, 32, 13, XAN, 3.4, LUC_DAM, "r", lh=1.6)],
        "loi": [R(9, 8, 82, 84, nen=KEM), C("chinh", 15, 14, 70, 52, XAN, 6.2, LUC_DAM, lh=1.45), K(9, 73, 82, LUC, .6, True), C("phu", 15, 78, 70, 9, XAN, 3.4, LUC_DAM, lh=1.5)],
        "chuong": [R(9, 8, 82, 84, nen=KEM), C("chinh", 14, 13, 72, 19, XAN, 12, LUC_DAM, lh=1.2), C("phu", 14, 35, 72, 8, XAN, 3.6, LUC_DAM, lh=1.5), K(9, 46, 82, LUC, .6, True), A(14, 50, 72, 37)],
        "chu": [R(*TOAN, nen=KEM), A(8, 6, 84, 67), K(0, 78, 100, LUC, .6, True), C("chinh", 8, 81.5, 60, 13, XAN, 4.4, LUC_DAM, lh=1.35), C("phu", 70, 81.5, 22, 13, XAN, 3.4, LUC_DAM, "r", lh=1.5)]},
        {"ten.cho": (("Time and seat", "Giờ, chỗ ngồi"), "18:30\nBàn số 7")}),
    "phong-su": (("Reportage", "Phóng sự"), TRANG_, {
        "p1": [A(*TOAN, lot=1), R(0, 27.5, 100, 38, nen=GIAY_AM, tren=True), *(A(x, 32, 27.5, 29) for x in (7, 36.2, 65.4)), C("ps.tua", 8, 6, 84, 16, GV, 12.8, KEM_AM, "c", "m", lh=1.1, anh=True)],
        "p2": [A(*TOAN, lot=1), R(7, 6, 86, 88, nen=GIAY_AM, tren=True), A(25, 23, 50, 50), C("ten.chinh", 13, 11.5, 74, 4, BV, 3.7, can="c", doc="m", hoa=True, gian=.22), C("ten.phu", 13, 16.5, 74, 3, BV, 2.3, can="c", doc="m", gian=.04),
               C("ps.tua", 12, 76, 76, 13, GV, 7.8, DO_GACH, "c", "m", lh=1.1)],
        "p3": [*(A(*o, 37.4, xoay=24) for o in ((-57, -37, 45), (-11.4, -37, 38.4), (27.6, -37, 46), (-74.5, 1.4, 45), (-28.9, 1.4, 42), (13.7, 1.4, 43))),
               C("ps.tua", 64, 80, 32, 15, PFI, 8.9, doc="b", lh=1.08), C("ten.chinh", 7, 6, 45, 2.6, BV, 2.3, hoa=True, gian=.04), C("ten.phu", 7, 8.8, 45, 2.6, BV, 2.3, gian=.04)],
        "p4": [*(A(9 + 29 * i, 17 + 25.5 * j, 24, 21.5) for j in range(3) for i in range(3)), C("ps.tua", 9, 3.5, 58, 11, MC, 10, doc="m", lh=1.1), C("ten.phu", 68, 10.5, 23, 3, BV, 2.3, can="r", doc="m", gian=.04)],
        "p5": [A(*TOAN, lot=2), A(14, 14, 72, 34.5), A(14, 49.2, 72, 34.5), C("ps.tua", 10, 41, 80, 15.5, GV, 14.3, TRANG_, "c", "m", lh=1.1, anh=True), C("ten.chinh", 14, 86.5, 72, 3, BV, 2.3, "#dddddd", "c", "m", hoa=True, gian=.04), C("ten.phu", 14, 89.7, 72, 3, BV, 2.3, "#dddddd", "c", "m", gian=.04)],
        "p6": [*(A(*o) for o in ((30, 7, 24, 14), (7, 22, 22, 22), (68, 18, 24, 24), (14, 55, 24, 24), (70, 50, 22, 22), (43, 68, 22, 23), (72, 80, 21, 13))), S(BV, 2.3), C("ps.tua", 32, 29, 33, 21, MC, 10.8, DO_GACH, "c", "m", lh=1.05)],
        "p7": [A(*TOAN, lot=3), *(A(14 + 24 * i, 17 + 23.5 * j, 24, 23.5) for j in range(3) for i in range(3)), C("ps.tua", 8, 3, 84, 12, GV, 9, KEM_AM, "c", "m", lh=1.1, anh=True)],
        "p8": [A(*TOAN, lot=3), *(A(3 + 31.33 * (i % 3), 24 + 23 * (i // 3), 31.33, 23) for i in range(5)), C("ten.chinh", 67, 48, 30, 21, GV, 9, KEM_AM, "c", "m", lh=1.1, anh=True), C("ten.phu", 14, 91.5, 72, 3, BV, 2.3, KEM_AM, "c", "m", gian=.06, anh=True)],
        "p9": [*(A(100 / 3 * (i % 3), 100 / 3 * (i // 3), 100 / 3, 100 / 3) for i in range(9) if i != 4), C("ps.tua", 36, 37, 28, 18, GV, 7.4, DO_GACH, "c", "m", lh=1.1), C("ten.phu", 36, 57, 28, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "p11": [A(18, 27, 31, 27), A(18, 55.5, 31, 27), A(51, 17, 31, 27), A(51, 45.5, 31, 27), C("ps.tua", 8, 8, 39, 14.5, GV, 10, can="c", doc="m", lh=1.1), C("ten.chinh", 51, 76, 31, 2.8, BV, 2.3, can="c", doc="m", hoa=True, gian=.04), C("ten.phu", 51, 79, 31, 2.8, BV, 2.3, can="c", doc="m", gian=.04)],
        "p12": [R(*TOAN, nen=GIAY_AM), A(0, 0, 100, 50), *(A(20 + 20 * i, 74, 20, 17) for i in range(3)), C("ten.chinh", 8, 53.5, 84, 10.5, PD, 9, can="c", doc="m", lh=1.1), C("ten.phu", 12, 65.5, 76, 3, BV, 2.3, can="c", doc="m", gian=.06)],
        "p13": [R(*TOAN, nen=GIAY_AM), A(27, 21, 46, 50), *(A(6 + 29.75 * i, 5, 28.5, 15) for i in range(3)), *(A(x, y, 20, 24.5) for x in (6, 74) for y in (21, 46.5)), C("ten.chinh", 10, 74, 80, 13, GV, 11, can="c", doc="m", lh=1.1), C("ten.phu", 14, 88.5, 72, 3, BV, 2.3, can="c", doc="m", gian=.06)],
        "p14": [A(*TOAN, lot=1), R(62.5, 7, 31, 85.5, nen=GIAY_AM, tren=True), *(A(65.5, 9.5 + 20.6 * i, 25, 18.7) for i in range(4)), C("ps.tua", 6, 67, 52, 25, GV, 10.5, KEM_AM, "c", "m", lh=1.1, anh=True)],
        "p15": [A(0, 29, 25, 50), A(28, 22, 44, 62), A(75, 29, 25, 50), C("ps.tua", 10, 3, 80, 17, MC, 9.5, can="c", doc="m", lh=1.05), C("ten.chinh", 14, 89, 72, 3, BV, 2.3, can="c", doc="m", hoa=True, gian=.06)],
        "p16": [A(0, 0, 100, 22, den="mem"), A(0, 22, 100, 31), A(0, 53, 100, 20, lot=3, den="mem"), A(0, 73, 100, 27), C("ten.chinh", 6, 54, 88, 18, GV, 12, TRANG_, "c", "m", lh=1.1, anh=True)],
        "p17": [A(*TOAN, lot=3), A(9, 22, 40, 36), A(44, 9, 47, 50), A(10, 68, 22, 22), C("ps.tua", 36, 68, 58, 18.5, GV, 17, KEM_AM, "c", "m", lh=1.05, anh=True), C("ten.phu", 36, 88.5, 58, 3, BV, 2.3, KEM_AM, "c", "m", gian=.06, anh=True)],
        "p18": [A(*TOAN, lot=1, den="mem"), R(12, 6.5, 76, 87, nen=GIAY_AM, tren=True), A(17, 11, 27, 28), A(45.5, 11, 37.5, 38), A(17, 52.5, 37.5, 37), A(56, 52.5, 27, 18), A(56, 71.5, 27, 18), C("ps.tua", 17, 40.5, 27, 8.5, PD, 2.9, can="c", doc="m", lh=1.25)]},
        PS_TUA),
    "cum-anh": (("Cluster", "Cụm ảnh"), TRANG_, {
        "d3a": [*M("BD07-119"), C("ps.tua", 5, 9, 50, 18, GV, 8.4, can="c", doc="m", lh=1.1), C("ten.phu", 57, 89.5, 40, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "d3b": [*M("BD10-121"), C("ten.phu", 20, 89.5, 60, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "d3c": [*M("BD10-122"), C("ps.tua", 6, 13, 42, 22, GV, 8.4, can="c", doc="m", lh=1.1)],
        "x6": [*M("BD06-126"), C("ps.tua", 10, 2, 80, 10.5, GV, 8, can="c", doc="m", lh=1.1), C("ten.phu", 20, 90.5, 60, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "x7": [*M("BD07-127"), C("ps.tua", 7, 10, 16, 80, GV, 8, can="c", doc="m", lh=1.1, quay=True)],
        "x8": [*M("BD14-129"), C("ten.chinh", 28, 32, 44, 26, GV, 11, can="c", doc="m", lh=1.1), C("ten.phu", 28, 61.5, 44, 3, BV, 2.3, can="c", doc="m", gian=.04)]}, PS_TUA),
    # x chay 0-200: hai trang lien nhau
    "trang-doi": (("Spread", "Trang đôi"), TRANG_, {
        "a1b": [A(12, 12, 76, 76), A(140, 63, 44, 22), C("ps.tua", 114, 14, 72, 20, GV, 8, can="c", doc="m", lh=1.15), C("ten.phu", 114, 35.5, 72, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "a3": [*M("AL02-091"), C("chu.chinh", 114, 10, 62, 13, GV, 6.8, can="c", doc="m", lh=1.15), C("chu.phu", 114, 24, 62, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "a9a": [*_cum_a9, C("ps.tua", 14, 36, 72, 20, GV, 9.2, DO_GACH, "c", "m", lh=1.15), C("ten.phu", 14, 60, 72, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "a9b": [*_cum_a9, C("chuong.chinh", 12, 68, 60, 16, PFI, 5.2, doc="b", lh=1.35), C("chuong.phu", 12, 86, 60, 3, BV, 2.3, gian=.04)],
        "s1b": [*M("AL02-139"), C("ps.tua", 112, 79, 76, 16, GV, 8, can="c", doc="m", lh=1.1)],
        "s4": [A(10, 32, 33.6, 36), A(120, 32, 33.6, 36), A(156.4, 32, 33.6, 36), C("ps.tua", 47, 36, 48, 20, GV, 7.2, DO_GACH, "c", "m", lh=1.15), C("ten.phu", 47, 59, 48, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "d6a": [*M("AL11-140"), C("chuong.chinh", 134, 9, 58, 20, GV, 9.2, can="c", doc="m", lh=1.1), C("chuong.phu", 9, 80.5, 60, 3, BV, 2.3, can="c", doc="m", gian=.04)],
        "d6b": [*M("AL10-142"), C("chuong.chinh", 8, 13, 58, 20, GV, 8.4, can="c", doc="m", lh=1.1)],
        "d6c": [*M("AL12-143"), C("chuong.chinh", 134, 7, 58, 16, GV, 8.4, can="c", doc="m", lh=1.1), C("ten.phu", 134, 86.5, 58, 3, BV, 2.3, can="c", doc="m", gian=.04)]}, PS_TUA),
    "thiep-cuoi": (("Invitation", "Thiệp cưới"), "#fbf8f2", {
        "ten": [A(0, 0, 100, 60), C("chinh", 5, 63, 90, 20, SCR, 21, "#3b342b", "c", "m", lh=1.05), C("phu", 10, 87, 80, 5, COR, 3.8, "#7d7263", "c", hoa=True, gian=.2)],
        "loi": [C("chinh", 13, 13, 74, 52, COR, 7.4, "#3b342b", "c", "m", lh=1.4), C("phu", 10, 72, 80, 14, SCR, 11, "#3b342b", "c", "m", lh=1.1)],
        "chuong": [C("chinh", 6, 28, 88, 32, SCR, 27, "#3b342b", "c", "m", lh=1.05), K(45, 65, 10, "#b9a98c", .25), C("phu", 10, 69, 80, 9, COR, 3.8, "#7d7263", "c", lh=1.5, hoa=True, gian=.2)],
        "chu": [A(12, 9, 76, 62), C("chinh", 8, 74, 84, 12, SCR, 10, "#3b342b", "c", "m", lh=1.1), C("phu", 10, 89, 80, 4, COR, 3.4, "#7d7263", "c", hoa=True, gian=.2)]}, {}),
    "khung-chu": (("Framed Text", "Khung có chữ"), "", {
        "k6": [A(8, 5, 84, 90, lot=4), T("lo", 8, 5, 84, 90, tren=True), C("ten.so", 8, 6, 84, 43, ANT, 62, can="c", doc="m", cat=True), C("ten.thang", 8, 51, 84, 43, ANT, 62, can="c", doc="m", cat=True)],
        "k8": [A(52, 0, 48, 100, lot=4), T("can", 0, 0, 52, 100, nen="#efece6", tren=True), C("ten.chinh", 7, 34, 41, 24, COR, 13.5, "#38342f", doc="b", lh=1.02), C("ten.phu", 7, 61, 41, 4, BV, 3.2, "#38342f")],
        "k9": [T("ve", 9, 23, 82, 52, nen="#f3e9d3", mau="#8d836f"), A(12, 25.8, 51, 46.4), C("ten.chinh", 70, 26, 11, 46, COR, 7.6, "#2b3440", doc="m", quay=True), C("ten.phu", 82, 26, 5, 46, "JetBrainsMono300", 2.8, "#2b3440", doc="m", quay=True)],
        "k10": [A(20, 7.5, 60, 66, vien=3, mau="#fffdf8", lot=4, do=1), T("bi", 7, 46.5, 86, 43.5, nen="#ebe0cb", mau="#7d1f2a", tren=True), C("ten.dau", 45, 60.5, 10, 7, CORI, 4.6, "#f1d9c4", "c", "m")],
        "n21": [A(11, 8, 46, 36.8, dang="duongban", do=1, xoay=3), A(44, 50.4, 46, 36.8, dang="duongban", do=1, xoay=-3),
                *(C("ten.chinh", 10, 5, 80, 14, CORI, 8.5, "#7a7468", "c", "m", o=i) for i in (0, 1))],
        "n22": [*_dai_anh(-19, 4, 0), *_dai_anh(19, -3, 4)],
        "n24": [T("the", 17, 6.4, 66, 87.2, nen="#e9dcc3", mau="#b08d4c"), A(22, 10.4, 56, 65.6, vien=.3, mau="#8a6d3a", den="am"), C("ten.chinh", 20, 78, 60, 8, PFI, 7, "#7c5f2c", "c", "m"), C("ten.phu", 20, 87.2, 60, 3, BV, 2.4, "#7c5f2c", "c", "m", hoa=True, gian=.12)]},
        {"ten.so": (("Day", "Ngày"), "12"), "ten.thang": (("Month", "Tháng"), "12"), "ten.dau": (("Initials on the seal", "Chữ trên con dấu"), "Đ&N")}),
    "vo": (("Album Cover", "Bìa album"), TRANG_, {
        "b1": [C("ten.chinh", 12, 72, 82, 10, COR, 9.5, can="c", doc="m", lh=1.1), C("ten.phu", 12, 84, 82, 4, BV, 3.4, can="c", doc="m")],
        "b2": [A(29, 22, 48, 44), C("ten.chinh", 12, 73, 82, 9, COR, 7.6, can="c", doc="m", lh=1.1)],
        "b3": [C("ten.chinh", 15, 9, 78, 42, PD, 20, lh=1), C("ten.phu", 16, 85, 70, 5, BV, 3.8)],
        "b4": [A(28, 20, 50, 48), C("ten.chinh", 10, 75, 86, 12, SCR, 11, can="c", doc="m", lh=1.05)],
        "b5": [A(*TOAN), C("ten.chinh", 10, 6, 80, 11, COR, 9, TRANG_, lh=1.1, anh=True)],
        "b6": [R(42, 12, 47, 20, nen="#f7f2e7", net=.4, mau="#b9a889"), C("ten.chinh", 45, 14, 41, 16, COR, 6.4, "#2a2522", "c", "m", lh=1.1)],
        "b7": [A(*TOAN), C("ten.chinh", 12, 5, 80, 42, PD, 21, TRANG_, lh=1, anh=True)],
        "b8": [C("vo.dau", 20, 14, 64, 30, SCR, 34, can="c", doc="m"), C("ten.chinh", 12, 50, 80, 10, COR, 8.6, can="c", doc="m", lh=1.1), C("ten.phu", 12, 61.5, 80, 4, "JetBrainsMono300", 3.4, can="c", doc="m")]},
        {"vo.dau": (("Initial", "Chữ cái đầu"), "")}),
    "hoa-tiet": (("Patterned", "Nền họa tiết"), "", {
        "b1a": [A(*TOAN, lot=3, den="mem"), A(15, 10.8, 70, 78.4, dang="chidoi", mau=VANG)],
        "b1b": [A(*TOAN, lot=3), A(17, 10.6, 66, 76.8, dang="vom", mau=VANG)],
        "b2a": _ba_bac, "b2b": _ba_bac,
        "b3a": [A(0, 0, 55, 65), A(48, 40, 52, 60)],
        "b4a": [A(0, 46, 100, 54, lot=3, den="mem"), A(10, 20, 40, 45, .7), A(49.3, 20, 40.7, 45, .7)],
        "b5a": [A(0, 3, 28, 32), A(28, 35, 36, 30), A(64, 35, 36, 30), A(0, 65, 28, 32)],
        "b6a": [*(A(*o, dang="bo") for o in ((5, 2, 49, 57), (5, 60.5, 49, 37.5), (55.5, 2, 39.5, 24), (55.5, 27.5, 39.5, 44), (55.5, 73, 39.5, 25))), C("ten.phu", 1, 20, 3, 60, "JetBrainsMono300", 1.7, "#d8a24a", "c", "m", quay=True)],
        "b7a": [A(4, 32, 92, 36, den="mem"), V(26, 17, 48, 66, 1.6, "#f4efe4", do=1)],
        "b8a": [*(A(*o) for o in ((0, 0, 100 / 3, 28), (200 / 3, 0, 100 / 3, 28), (100 / 3, 28, 100 / 3, 44), (0, 72, 100 / 3, 28), (200 / 3, 72, 100 / 3, 28))),
                *(C(f"ten.o{i}", x, y, 29.3, 14, PFI, 6.4, "#7a2e33", "c", "m") for i, (x, y) in enumerate(((35.3, 7), (2, 43), (68.7, 43), (35.3, 79)), 1))],
        "b9a": [A(*TOAN, lot=3, den="mem"), *(V(x, y, 26.6, 25.6, .5) for y in (36, 62.4) for x in (38, 65.5))],
        "b10a": [A(17, 21.6, 66, 28.8, dang="phap", mau="#f4f0e6"), *(A(x, 52.6, 32.6, 26.3, dang="phap", mau="#f4f0e6") for x in (17, 50.4))],
        "b10b": [R(16.5, 19.5, 67, 58.5, net=.35, mau=VANG), A(21.25, 25, 57.5, 25), A(21.25, 51.25, 28.1, 22.5), A(50.65, 51.25, 28.1, 22.5)],
        "d2a": [A(100 / 3 * x, 100 / 3 * y, 100 / 3, 100 / 3) for x, y in ((0, 0), (1, 0), (2, 0), (1, 1), (2, 1), (0, 2), (2, 2))],
        "d3d": [*(V(*o["h"], .5, do=1) for o in M("BD07-119")), C("ps.tua", 5, 9, 50, 18, GV, 8.4, "#f3e9d8", "c", "m", lh=1.1)],
        "p4a": [*(V(9 + 29 * i, 17 + 25.5 * j, 24, 21.5, .8, do=1) for j in range(3) for i in range(3)), C("ps.tua", 9, 3.5, 58, 11, GV, 9, doc="m", lh=1.1)]},
        {**PS_TUA, **{f"ten.o{i}": ((f"Word {i}", f"Chữ {i}"), m) for i, m in enumerate(("ngày", "mình", "về", "nhau"), 1)}}),
    # o chu cua grid Instagram, ve o luoi.py
    "luoi": (("Instagram Grid", "Grid Instagram"), TRANG_, {l: [C("ten.chinh", 12, 22, 76, 56, CORI, 13.5, m, "c", "m", lh=1.28)] for l, m in (("sang", "#f3ecdf"), ("toi", DEN_))}, {}),
    # N: khung chua nen anh va cho dat nguoi. Chu mac dinh nam sau nguoi, truoc=True thi nam truoc
    "lop": (("Layered", "Chồng lớp"), "#f1ede6", {
        "tua": [N("day", .205), C("chinh", 3, 4, 94, 19, BOD, 30, KEM_AM, "c", "b", lh=1.05, hoa=True)],
        "cao": [N("day", .12), dict(C("chinh", 8, 5, 84, 51, ANT, 60, "#7d1f1a", "c", lh=1.2, hoa=True), keo=True, tan=(.26, .60))],
        "net": [N("", .17), C("chinh", 3, 6, 94, 26, ANT, 33, "#a3271f", "c", "m", lh=1.2, hoa=True), dict(C("phu", 7, 57, 86, 33, ANT, 45, "#a3271f", "c", "m", lh=1.2, hoa=True), vien="#e0483c")],
        "hai": [N("day", .153), C("chinh", 3, 3, 94, 16, BOD, 30, KEM_AM, "c", "b", lh=1.05, hoa=True), dict(C("phu", 6, 78, 88, 17, GV, 21.5, KEM_AM, "c", "m", lh=1.1, anh=True), truoc=True)],
        "khung": [N("hop", .30, (32.5, 11, 67, 100)), C("chinh", 10, 4, 80, 4.5, CORI, 4.6, "#3b352d", "c", "m")],
        "anh": [A(32, 28, 36, 43.2), C("chinh", 9, 8, 60, 16.5, GV, 18, DO_GACH, doc="b", lh=1.1), C("phu", 40, 75, 51, 16.5, GV, 18, DO_GACH, "r", lh=1.1)],
        "suot": [N("hop", .405, (32, 0, 70, 100)), C("chinh", 11, 11, 60, 19, GV, 20, DO_GACH, doc="m", lh=1.1), C("phu", 40, 28, 50.5, 14, GV, 20, DO_GACH, "r", "m", lh=1.1)],
        "rong": [N("hop", .405, (6.5, 5.2, 93.5, 100)), C("chinh", 14, 11, 56, 19, GV, 18.5, KEM_AM, doc="m", lh=1.1), C("phu", 36, 28, 50, 14, GV, 18.5, KEM_AM, "r", "m", lh=1.1)],
        "mo": [N("mo", .405, (4.5, 4.4, 95.5, 132)), C("chinh", 10.5, 10, 60, 19, MC, 20.5, KEM_AM, doc="m", lh=1.1), C("phu", 39, 28, 50.5, 14, MC, 20.5, KEM_AM, "r", "m", lh=1.1)]}, {}),
}

# Font thay duoc cho font chinh cua tung phong cach: {phong cach: (cac font bi thay, cac font hop phong cach do)}. Font phu giu nguyen.
BO_FONT = {
    "thoi-trang": ((BOD,), "PlayfairDisplay400 Prata400 PoltawskiNowy400 YesevaOne400 Imbue300 Playfair400 BonaNova400 Trirong300 NotoSerifDisplay400 GFSDidot400 PlayfairDisplaySC400".split()),
    "dien-anh": ((JOS,), "Montserrat300 Raleway300 Quicksand300 KoHo300 EncodeSansExpanded300 RedRose300 Fahkwang300 Unbounded300".split()),
    "thuy-si": ((HAN,), "InterTight500 SpaceGrotesk500 Epilogue500 Manrope500 PlusJakartaSans500 BricolageGrotesque500".split()),
    "ca-nhac": ((ANT,), "Oswald600 BarlowCondensed700 SmoochSans800 AlumniSans800 AlfaSlabOne400 BigShoulders700 SairaExtraCondensed600 VinaSans400 LeagueGothic400".split()),
    "bien-hieu": ((PHU,), "BungeeInline400 Calistoga400 UnicaOne400 Bahianita400".split()),
    "bia-sach": ((VIA,), "Lora400 EBGaramond400 CormorantInfant300 Newsreader300 Fraunces300 Petrona300 CrimsonPro300 Spectral300 GideonRoman400".split()),
    "thuc-don": ((UPR, COR, CORI,), "Cormorant300 CormorantSC300 CormorantUnicase300 SpectralSC300 BonaNovaSC400 AlegreyaSC400 YsabeauSC300 LuxuriousRoman400 Philosopher400".split()),
    "bao-in": ((OLD,), "Vollkorn400 STIXTwoText400".split()),
    "tam-ve": ((XAN,), "JetBrainsMono300 Sono300 ChakraPetch300 SpaceMono400 IBMPlexMono400".split()),
    "luoi": ((CORI,), "PlayfairDisplay400i CormorantGaramond400 LibreBodoni400 Montserrat300 GreatVibes400 ImperialScript400 MonteCarlo400".split()),
    "vo": ((COR, PD, SCR), "CormorantGaramond400 PlayfairDisplay400 ImperialScript400 GreatVibes400 LibreBodoni400 Prata400 PoltawskiNowy400 BonaNova400 CormorantInfant300 Montserrat300 AlexBrush400 MonteCarlo400 LuxuriousScript400 Ephesis400".split()),
    "lop": ((GV, MC), []),  # hai font viet tay da chon, khong cho doi
    "thiep-cuoi": ((SCR,), "AlexBrush400 Allura400 Italianno400 MonteCarlo400 Corinthia400 Gwendolyn400 BonheurRoyale400 LuxuriousScript400 Petemoss400 TheNautigal400 SendFlowers400 Shalimar400 MsMadi400 Allison400 Carattere400 Hurricane400 MeowScript400 StyleScript400 Updock400 Licorice400 SquarePeg400 Birthstone400 MoonDance400 BadScript400 GrapeNuts400 EduQLDHand400 AmaticSC400 Merienda400 BeauRivage400 Whisper400 OoohBaby400 GreatVibes400 MeaCulpa400 Ephesis400 Waterfall400 Comforter400 Playball400".split()),
    "phong-su": ((GV, MC, PFI, PD), "GreatVibes400 MeaCulpa400 PlayfairDisplay400i ImperialScript400 AlexBrush400 Allura400 Ephesis400 Waterfall400 Comforter400 MonteCarlo400 LuxuriousScript400 PlayfairDisplay400 CormorantGaramond400i".split()),
}
BO_FONT["hoa-tiet"] = ((GV, PFI), BO_FONT["phong-su"][1])
BO_FONT["khung-chu"] = ((COR, CORI, PFI), "CormorantGaramond400 CormorantGaramond400i PlayfairDisplay400i PlayfairDisplay400 GreatVibes400 MeaCulpa400 AlexBrush400 Allura400 MonteCarlo400 Ephesis400 LuxuriousScript400 CormorantInfant300 Prata400".split())
BO_FONT["cum-anh"] = BO_FONT["trang-doi"] = BO_FONT["phong-su"]


def cac_font(kieu, loai):
    """Cac font chon duoc cho mot trang chu, font mac dinh cua trang dung dau."""
    goc, ds = BO_FONT[kieu]
    dau = next((h["font"] for h in KIEU[kieu][2][loai] if h.get("font") in goc), "")
    if not dau:  # trang khong co chu nao doi font duoc
        return [goc[0]]
    return [dau, *(f for f in ds if f != dau)]


def cac_hinh(chu):
    """Cac hinh cua trang chu, da thay font nguoi dung chon. Font la (file tu ban moi hon) thi dung font mac dinh."""
    f, goc, hinh = chu.get("f"), BO_FONT[chu["k"]][0], KIEU[chu["k"]][2][chu["l"]]
    if f not in BO_FONT[chu["k"]][1]:
        return hinh
    return [dict(h, font=f) if h.get("font") in goc else h for h in hinh]



def cac_truong(kieu, loai):
    """[(ma, nhan, chu mau)] cua mot trang, theo thu tu tu tren xuong."""
    _, _, trang, rieng = KIEU[kieu]
    bang = {**TRUONG, **rieng}
    if kieu == "lop":
        bang = {f"lop.{t}": (nhan, mau) for t, nhan, mau in zip(("chinh", "phu"), (("First line", "Dòng một"), ("Second line", "Dòng hai")), LOP_MAU.get(loai, ("Thương", "nhau")))}
    return [(m, *bang[m]) for m in dict.fromkeys(_ma(kieu, loai, h['truong']) for h in sorted((h for h in trang[loai] if h["loai"] == "chu"), key=lambda h: h["y"]))]


@lru_cache(64)
def hinh_nho(kieu, loai):
    """Hinh nho cua mot loai trang, nhu cac khung mau: (ti le, [x, y, w, h, goc xoay] cua cac o, vach thay cho chu)."""
    n = 2 if kieu == "trang-doi" else 1
    k = {"W": 800 * n, "H": 1000, "trang": n, "vung": (0, 0, 0, False), "mep": [], "chu": {"k": kieu, "l": loai}}
    vach = []
    for h in KIEU[kieu][2][loai]:
        if h["loai"] == "chu" and h["o"] is None:
            x0, y0, x1, y1 = _hop(k, h["x"], h["y"], h["w"], h["h"])
            c = min(.045, (y1 - y0) / 1000 * .5)
            vach.append([x0 / k["W"], (y0 + y1) / 2000 - c / 2, (x1 - x0) / k["W"], c] if not h["quay"] else [(x0 + x1) / 2 / k["W"] - .02, .35, .04, .3])
    return .8 * n, [[q["h"][0], q["h"][1], q["h"][2] - q["h"][0], q["h"][3] - q["h"][1], q["x"]] for q in o_anh(k, kieu, loai)], vach


def dau(ten):
    """Chu tren con dau tu ten hai nguoi: "Lan & Huy" thanh "L&H"."""
    return "&".join(t.strip()[0].upper() for t in re.split(r"&|\+|,| và ", ten) if t.strip())


def con_mau(chu):
    """Cac truong chua go, dang hien chu mau."""
    return [L(*nhan) for m, nhan, _ in cac_truong(chu["k"], chu["l"]) if m not in khong_ve(chu) and not chu["d"].get(m, "").strip()]


def khong_ve(chu):
    """Cac truong nguoi dung da xoa hoac tach thanh lop rieng (bo), va dang an (an)."""
    return {*chu.get("bo", ()), *chu.get("an", ())}


# ---------- cho dat ----------
def _doi(k):
    """So trang ma to giay mang chu trai qua: 2 voi phong cach trang-doi."""
    return 2 if k["chu"]["k"] == "trang-doi" else 1


def _giay(k):
    """(trang giay mang chu, phan nen ca bleed), px. Album: trang phai. Carousel va bai dang: trang dau. Trang doi: ca hai trang."""
    bl, tren, duoi, album = k["vung"]
    if _doi(k) == 2:
        return (bl, bl + tren, k["W"] - bl, k["H"] - bl - duoi), (0, 0, k["W"], k["H"])
    n, rong = k["trang"], (k["W"] - 2 * k["vung"][0]) / k["trang"]
    i = n - 1 if album else 0
    x0, x1 = bl + i * rong, bl + (i + 1) * rong
    return (x0, bl + tren, x1, k["H"] - bl - duoi), (0 if i == 0 else x0, 0, k["W"] if i == n - 1 else x1, k["H"])


def _hop(k, x, y, w, h):
    """Phan tram trang giay ra px. Canh nao cham mep giay thi tran ra het bleed."""
    (x0, y0, x1, y1), n = _giay(k)
    if k["chu"]["k"] == "khung-chu" and k["chu"]["l"] != "k8":  # khung ve theo ti le that: dat trong o 4:5 giua trang, khong keo dan theo kho giay
        u = _don_vi(k)
        x0, y0 = (x0 + x1 - u) / 2, (y0 + y1 - u / .8) / 2
        x1, y1 = x0 + u, y0 + u / .8
    het = 100 * _doi(k)
    W, H = (x1 - x0) * 100 / het, y1 - y0
    return [n[0] if x <= 0 else x0 + x / 100 * W, n[1] if y <= 0 else y0 + y / 100 * H, n[2] if x + w > het - .001 else x0 + (x + w) / 100 * W, n[3] if y + h > 99.999 else y0 + (y + h) / 100 * H]


def _don_vi(k):
    (x0, y0, x1, y1), _ = _giay(k)
    return min((x1 - x0) / _doi(k), .8 * (y1 - y0))


def _nghieng(k, x, y, w, c, xoay):
    """Hop truoc khi xoay cua mot o nam nghieng (A va T co xoay), px."""
    (x0, y0, x1, y1), g = _giay(k)[0], math.radians(xoay)
    t = (x1 - x0) / 100 if k["chu"]["k"] != "khung-chu" else _don_vi(k) / 100
    d = t if k["chu"]["k"] == "khung-chu" else t * min(1, .8 * (y1 - y0) / (x1 - x0))  # trang thap hon 4:5 thi dai mong lai, de hai goc con cho cho chu
    x, y, w, c = (x + w / 2) * t, (y + c / 2) * d, w * t / 2, c * d / 2
    x, y = (x0 + x1) / 2 + x * math.cos(g) + y * math.sin(g), (y0 + y1) / 2 - x * math.sin(g) + y * math.cos(g)
    return [x - w, y - c, x + w, y + c]


def o_anh(k, kieu, loai):
    """Hinh dang cac o anh cua trang chu, nhu dan_trang.ta_o: o trong trang chu truoc, roi moi trang con lai mot anh tran."""
    k = {**k, "chu": {"k": kieu, "l": loai}}
    W, H, u = k["W"], k["H"], _don_vi(k)
    ti_le = lambda h: [round(h[0] / W, 5), round(h[1] / H, 5), round(h[2] / W, 5), round(h[3] / H, 5)]

    hop = lambda h: _hop(k, *h["h"]) if h["dang"] or not h["xoay"] else _nghieng(k, *h["h"], h["xoay"])  # the anh roi (dang) xoay quanh tam cua no, dai anh xoay ca dai
    qs = [{"h": ti_le(_hop(k, *TOAN)), "v": [0] * 4, "x": 0, "b": 0} if h["loai"] == "lop" else {"h": ti_le(hop(h)), "v": [round(h["vien"] / 100 * u / W, 5)] * 4, "x": h["xoay"], "b": h["do"], **({"d": h["dang"]} if h["dang"] else {}), **({"m": h["mau"]} if h["mau"] else {}), **({"n": h["lot"]} if h["lot"] else {}), **({"e": h["den"]} if h["den"] else {})} for h in KIEU[kieu][2][loai] if h["loai"] in ("anh", "lop")]
    x0, _, x1, _ = _giay(k)[1]
    mep = [0, *((m[0] + m[2]) / 2 for m in k["mep"][:k["trang"] - 1]), W]
    return qs + [{"h": ti_le((a, 0, b, H)), "v": [0] * 4, "x": 0, "b": 0} for a, b in zip(mep, mep[1:]) if b <= x0 + 2 or a >= x1 - 2]


# ---------- do va ve chu ----------
@lru_cache(256)
def _font(ten, co):
    f = str(DAY / f"{ten}.ttf")
    try:
        return ImageFont.truetype(f, co)
    except TypeError:  # Pillow cu hon 10.1 chi nhan co chu nguyen
        return ImageFont.truetype(f, max(1, round(co)))


def _rong(font, s, gian):
    return sum(font.getlength(c) + gian for c in s) - gian if gian and s else font.getlength(s)


def _xuong_dong(font, chu, rong, gian):
    dong = []
    for doan in chu.split("\n"):
        nay = ""
        for tu in doan.split():
            thu = f"{nay} {tu}".strip()
            if nay and _rong(font, thu, gian) > rong:
                dong.append(nay)
                nay = tu
            else:
                nay = thu
        dong.append(nay)
    return dong


@lru_cache(512)
def _dan(font, chu, rong, cao, co, lh, gian, cot, giu_co=False):
    """giu_co: khong thu nho, chi xuong dong. Co chu lon nhat khong qua co ma chu vua khoi rong x cao. Tra ve (co, cac dong, muc tren cua dong dau, muc duoi cua dong cuoi) tinh tu chan dong dau."""
    while True:
        f = _font(font, co)
        g = gian * co
        dong = _xuong_dong(f, chu, rong, g)
        if cot == 1 and len(dong) > 1:  # chia deu cac dong, khong de mot chu mo coi
            a, b = 0, rong
            while b - a > rong / 100:
                giua = (a + b) / 2
                thu = _xuong_dong(f, chu, giua, g)
                a, b = (a, giua) if len(thu) == len(dong) and max(_rong(f, d, g) for d in thu) <= giua else (giua, b)
            dong = _xuong_dong(f, chu, b, g)
        hang = -(-len(dong) // cot)
        cuoi = max((f.getbbox(d or " ", anchor="ls")[3] for d in dong[hang - 1::hang]), default=0)
        tren = min(f.getbbox(d or " ", anchor="ls")[1] for d in dong[::hang])
        duoi = (hang - 1) * lh * co + cuoi
        if giu_co or co <= CO_NHO / 100 * MAU or duoi - tren <= cao and max(_rong(f, d, g) for d in dong) <= rong:
            return co, dong, tren, duoi
        co = max(CO_NHO / 100 * MAU, co * .96)


def _khoi(k, h):
    """Khoi cua chu h, px. Chu quay doc thi do nhu dang nam ngang quanh tam khoi, xoay luc ve."""
    if h["o"] is not None:
        a, b, c, d = k["o"][h["o"]]["hop"]
        w, c = (c - a) / 100, (d - b) / 100
        return [a + h["x"] * w, b + h["y"] * c, a + (h["x"] + h["w"]) * w, b + (h["y"] + h["h"]) * c]
    x0, y0, x1, y1 = _hop(k, h["x"], h["y"], h["w"], h["h"])
    if h["quay"]:
        tx, ty, w, c = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        return [tx - c, ty - w, tx + c, ty + w]
    return [x0, y0, x1, y1]


def _dong_chu(k, nhap):
    """Cac dong chu cua trang: [(khoi, [(manh chu, x)], x trai, y chan dong, co px, la chu mau, be rong)], px. Cho cua tung tu do o co lon, vi co nho thi font lam tron be rong tung chu."""
    chu, kq = k["chu"], []
    bo = khong_ve(chu)
    mau = {m: s for m, _, s in cac_truong(chu["k"], chu["l"])}
    for h in cac_hinh(chu):
        if h["loai"] != "chu" or h["o"] is not None and h["o"] >= len(k["o"]):  # o da bi bo thi chu cua no cung khong con
            continue
        o = k["o"][h["o"]]["hop"] if h["o"] is not None else None
        t = (o[2] - o[0] if o else _don_vi(k)) / MAU
        ma = _ma(chu["k"], chu["l"], h["truong"])
        if ma in bo:
            continue
        s = chu["d"].get(ma, "").strip()
        la_mau = not s
        if la_mau and not nhap:
            continue
        s = s or mau[ma]
        s = s.upper() if h["hoa"] else s
        x0, y0, x1, y1 = _khoi(k, h)
        ho = 5 / 100 * MAU if h["cot"] > 1 else 0
        rong = ((x1 - x0) / t - ho * (h["cot"] - 1)) / h["cot"]
        co, dong, tren, duoi = _dan(h["font"], s, round(rong, 1), round((y1 - y0) / t, 1), h["co"] / 100 * MAU, h["lh"], h["gian"], h["cot"])
        f, hang = _font(h["font"], co), -(-len(dong) // h["cot"])
        thua = (y1 - y0) / t - (duoi - tren)
        chan = -tren + {"t": 0, "m": thua / 2, "b": thua}[h["doc"]]
        for i, d in enumerate(dong):
            r = _rong(f, d, h["gian"] * co)
            x = (i // hang) * (rong + ho) + {"l": 0, "c": (rong - r) / 2, "r": rong - r}[h["can"]]
            if d:
                g, cho = h["gian"] * co, 0
                manh = []
                for tu in d if g else d.split(" "):
                    manh.append((tu, x0 + (x + cho) * t))
                    cho += f.getlength(tu) + (g or f.getlength(" "))
                kq.append((h, manh, x0 + x * t, y0 + (chan + (i % hang) * h["lh"] * co) * t, co * t, la_mau, r * t))
    return kq


def lop(k):
    """Hinh N cua trang chong lop, None neu trang ve theo cach thuong."""
    c = k.get("chu")
    return next((h for h in KIEU["lop"][2][c["l"]] if h["loai"] == "lop"), None) if c and c["k"] == "lop" and k["n"] else None


def vung_chu(k):
    """Cho chu nam de len anh, px. Mat nguoi khong duoc roi vao day."""
    return [[x, y - .95 * co, x + r, y + .3 * co] for h, _, x, y, co, _, r in _dong_chu(k, True) if h["anh"]]


def vung_giay(k):
    """Giay nam tren anh nen, px. Mat nguoi trong anh nen khong duoc roi vao day."""
    return [_hop(k, h["x"], h["y"], h["w"], h["h"]) for h in KIEU[k["chu"]["k"]][2][k["chu"]["l"]] if h.get("tren") and h.get("dang") != "lo"]


def mep_giay(k):
    return _giay(k)[1]


def _ve_giay(to, k, h, goc, nhap):
    """To giay T. goc: trang luc chua co anh, chi can cho giay khoet lo."""
    u, x = _don_vi(k), h["xoay"]
    x0, y0, x1, y1 = (round(v) for v in (_nghieng(k, h["x"], h["y"], h["w"], h["h"], x) if x else _hop(k, h["x"], h["y"], h["w"], h["h"])))
    w, c = x1 - x0, y1 - y0
    if h["dang"] == "can":  # anh ben canh hat qua giay can: soi guong, lam mo that manh roi pha voi mau giay
        canh = min(w, to.width - x1)
        anh = to.crop((x1, y0, x1 + canh, y1)).transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize((max(1, w // 8), max(1, c // 8)), Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(u / 8 / 22))
        return to.paste(Image.blend(anh.resize((w, c), Image.Resampling.BICUBIC), Image.new("RGB", (w, c), h["nen"]), .72), (x0, y0))
    if h["dang"] == "lo":
        cac = [d for d in _dong_chu(k, nhap) if d[0]["cat"]]
        if not cac:  # chua go so: de nguyen anh
            return None
        o = k["o"][0]["hop"]
        phu = Image.new("L", (o[2] - o[0], o[3] - o[1]), 255)
        for q, manh, _, y, co, la_mau, _ in cac:
            for s, cx in manh:
                ImageDraw.Draw(phu).text((cx - o[0], y - o[1]), s, font=_font(q["font"], co), fill=128 if la_mau else 0, anchor="ls")
        return to.paste(goc.crop(o), o[:2], phu)

    def giay(d, s):
        W, H = w * s, c * s
        if h["dang"] == "the":
            d.rounded_rectangle((0, 0, W - 1, H - 1), .03 * u * s, fill=255)
        elif h["dang"] == "bi":
            d.polygon([(0, 0), (W / 2, .46 * H), (W, 0), (W, H), (0, H)], fill=255)
        else:
            d.rectangle((0, 0, W, H), fill=255)
        if h["dang"] == "ve":  # hai ranh xe tren va duoi cuong ve
            r, x = .032 * u * s, .7 * W
            for y in (0, H):
                d.ellipse((x - r, y - r, x + r, y + r), fill=0)

    mat = hinh._mat_na(w, c, giay)
    the = Image.new("RGBA", (w, c), h["nen"])
    d, net = ImageDraw.Draw(the), max(1, round(.0035 * u))
    if h["dang"] == "the":
        lui = round(.014 * u)
        vien = hinh._mat_na(w, c, lambda d, s: d.rounded_rectangle((lui * s, lui * s, (w - lui) * s, (c - lui) * s), .022 * u * s, outline=255, width=net * s))
        the.paste(h["mau"], (0, 0), vien)
    elif h["dang"] == "ve":
        buoc, xe = .016 * u, round(.7 * w)
        for i in range(int((c - .1 * u) / buoc)):
            y = .05 * u + i * buoc
            d.rectangle((xe, round(y), xe + net - 1, round(y + .55 * buoc)), fill=h["mau"])
    elif h["dang"] == "bi":  # nap day sang hon hai ben, mep co vet toi mong
        day = hinh._mat_na(w, c, lambda d, s: d.polygon([(0, c * s), (w * s / 2, .4 * c * s), (w * s, c * s)], fill=255))
        the.paste("#d8cab0", (0, -net), day.filter(ImageFilter.GaussianBlur(2 * net)))
        the.paste("#e4d7bf", (0, 0), day)
    the.putalpha(mat)
    if x:
        the = ImageOps.expand(the, 2).rotate(x, Image.Resampling.BICUBIC, expand=True)
    px, py, r = (x0 + x1 - the.width) // 2, (y0 + y1 - the.height) // 2, max(3, round(.012 * u))
    mo = Image.new("L", (the.width + 6 * r, the.height + 6 * r), 0)
    mo.paste(the.getchannel("A").point(lambda v: v * 80 // 255), (3 * r, 3 * r))
    to.paste((40, 35, 30), (px - 3 * r, py - 3 * r + r // 2), mo.filter(ImageFilter.GaussianBlur(r)))
    to.paste(the, (px, py), the)
    if h["dang"] == "bi":  # con dau sap
        n = round(.115 * u)
        sap = hinh._mat_na(n, n, lambda d, s: d.ellipse((0, 0, n * s - 1, n * s - 1), fill=255))
        vong = hinh._mat_na(n, n, lambda d, s: d.ellipse((.1 * n * s, .1 * n * s, .9 * n * s, .9 * n * s), outline=90, width=max(1, round(.025 * n * s))))
        tx, ty = (x0 + x1 - n) // 2, round(_hop(k, 0, 64, 1, 1)[1] - n / 2)
        bong = ImageOps.expand(sap.point(lambda v: v * 90 // 255), 2 * r).filter(ImageFilter.GaussianBlur(r * .7))
        to.paste((40, 25, 20), (tx - 2 * r, ty - 2 * r + r // 2), bong)
        to.paste(h["mau"], (tx, ty), sap)
        to.paste((30, 5, 8), (tx, ty), vong)


def ve_nen(to, k, tren=False, goc=None, nhap=False):
    """Mau giay, hinh va duong ke nam duoi anh. tren: chi ve giay nam tren anh nen. goc, nhap: xem _ve_giay."""
    if not tren and KIEU[k["chu"]["k"]][1]:
        to.paste(KIEU[k["chu"]["k"]][1], [round(v) for v in _giay(k)[1]])
    d, u = ImageDraw.Draw(to), _don_vi(k)
    for h in KIEU[k["chu"]["k"]][2][k["chu"]["l"]]:
        if h.get("tren", False) != tren:
            continue
        if h["loai"] == "giay":
            if h["o"] < len(k["o"]):
                _ve_giay(to, k, h, goc, nhap)
        elif h["loai"] == "hop":
            x0, y0, x1, y1 = (round(v) for v in _hop(k, h["x"], h["y"], h["w"], h["h"]))
            net = max(1, round(h["net"] / 100 * u)) if h["net"] else 0
            d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=h["nen"] or None, outline=h["mau"] or None, width=net)
        elif h["loai"] == "ke":
            x0, y0, x1, _ = _hop(k, h["x"], h["y"], h["w"], 0)
            net, buoc = max(1, round(h["net"] / 100 * u)), 2.2 / 100 * u if h["dut"] else x1 - x0
            x = x0
            while x < x1 - 1:
                d.rectangle((round(x), round(y0), round(min(x1, x + buoc * (.6 if h["dut"] else 1))) - 1, round(y0) + net - 1), fill=h["mau"])
                x += buoc


def _lam_toi(to, hop, cho):
    """Chu sang tren anh sang thi khong doc duoc: phu bong mem duoi chu. Anh von toi thi khong dong vao."""
    x0, y0, x1, y1 = max(0, round(hop[0])), max(0, round(hop[1])), min(to.width, round(hop[2])), min(to.height, round(hop[3]))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    sang = sorted(to.crop((x0, y0, x1, y1)).convert("L").resize((16, 8), Image.Resampling.BOX).getdata())[-26]  # muc cua phan sang nhat, khong phai trung binh
    dam = min(.62, 1 - 85 / max(sang, 1))
    if dam <= 0:
        return
    b = round(cho)
    x0, y0, x1, y1 = max(0, x0 - 4 * b), max(0, y0 - 4 * b), min(to.width, x1 + 4 * b), min(to.height, y1 + 4 * b)
    t = 4 if min(x1 - x0, y1 - y0) > 80 else 1
    mo = Image.new("L", (max(1, (x1 - x0) // t), max(1, (y1 - y0) // t)), 0)
    ImageDraw.Draw(mo).rectangle([(hop[0] - x0 - b / 2) / t, (hop[1] - y0 - b / 2) / t, (hop[2] - x0 + b / 2) / t, (hop[3] - y0 + b / 2) / t], fill=round(255 * dam))
    to.paste((12, 11, 10), (x0, y0), mo.filter(ImageFilter.GaussianBlur(b / t)).resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR))


def _ve_so(to, k):
    (x0, _, x1, _), u, i = _giay(k)[1], _don_vi(k), 0
    for h in KIEU[k["chu"]["k"]][2][k["chu"]["l"]]:
        if h["loai"] == "so":
            for o in k["o"]:
                if x0 <= (o["hop"][0] + o["hop"][2]) / 2 < x1:
                    i += 1
                    ImageDraw.Draw(to).text((o["hop"][0], o["hop"][1] - .35 * h["co"] / 100 * u), str(i), font=_font(h["font"], h["co"] / 100 * u), fill=h["mau"], anchor="ls")


def _tren_nen(to, k, h):
    """Trang de lo nen nguoi dung doi duoc: chu trung do sang voi nen thi doi sang mau doc duoc. Tra ve (mau chu, mau nen duoi chu neu nen co hoa van)."""
    nen = to.crop([round(v) for v in _khoi(k, h)]).convert("RGB").resize((40, 40), Image.Resampling.NEAREST)
    nen = tuple(sorted(c.tobytes())[800] for c in nen.split())  # trung vi: mau nen, khong phai mau cua hoa van
    sang = lambda m: .3 * m[0] + .59 * m[1] + .11 * m[2]
    return h["mau"] if abs(sang(ImageColor.getrgb(h["mau"])) - sang(nen)) > 70 else KEM_AM if sang(nen) < 128 else DEN_, nen if k.get("nen", "").count("#") > 1 else None


def ve_chu(to, k, nhap=False, chi=None):
    """nhap: ban xem truoc, truong chua go hien chu mau lam mo. Khi xuat thi bo trong. chi: chi ve cac truong nay, so thu tu ve sau bang _ve_so."""
    cac, u = [c for c in _dong_chu(k, nhap) if not c[0]["cat"] and (chi is None or _ma(k["chu"]["k"], k["chu"]["l"], c[0]["truong"]) in chi)], _don_vi(k)
    theo = {}
    for h, _, x, y, co, _, r in cac:
        if h["anh"]:
            a = theo.setdefault(h["truong"], [x, y - .95 * co, x + r, y + .25 * co])
            theo[h["truong"]] = [min(a[0], x), min(a[1], y - .95 * co), max(a[2], x + r), max(a[3], y + .25 * co)]
    for a in theo.values():
        _lam_toi(to, a, .05 * u)
    mau = {} if k["chu"]["k"] != "hoa-tiet" else {h["truong"]: _tren_nen(to, k, h) for h, *_ in cac if not h["anh"]}
    lop = {}
    for la_mau in (False, True):
        ds = [c for c in cac if c[5] == la_mau]
        if not ds:
            continue
        anh = to.copy() if la_mau else to
        d = ImageDraw.Draw(anh)
        for h, manh, _, y, co, _, _ in ds:
            f, (m, nen) = _font(h["font"], co), mau.get(h["truong"], (h["mau"], None))
            if h["o"] is not None:  # chu tren giay cua o: xoay theo o, quanh tam o
                (a, b, c, e), g = k["o"][h["o"]]["hop"], k["o"][h["o"]]["xoay"]
                p = round(co)
                x0, y0, x1, y1 = (round(v) for v in _khoi(k, h))
                mat = Image.new("L", (x1 - x0 + 2 * p, y1 - y0 + 2 * p), 0)
                for s, cx in manh:
                    ImageDraw.Draw(mat).text((cx - x0 + p, y - y0 + p), s, font=f, fill=255, anchor="ls")
                mat, r = mat.rotate(g, Image.Resampling.BICUBIC, expand=True), math.radians(g)
                tx, ty = (x0 + x1 - a - c) / 2, (y0 + y1 - b - e) / 2
                tx, ty = (a + c) / 2 + tx * math.cos(r) + ty * math.sin(r), (b + e) / 2 - tx * math.sin(r) + ty * math.cos(r)
                anh.paste(h["mau"], (round(tx - mat.width / 2), round(ty - mat.height / 2)), mat)
                continue
            if h["quay"]:
                x0, y0, x1, y1 = (round(v) for v in _khoi(k, h))
                mat = Image.new("L", (x1 - x0, y1 - y0), 0)
                for c, cx in manh:
                    ImageDraw.Draw(mat).text((cx - x0, y - y0), c, font=f, fill=255, anchor="ls")
                mat = mat.transpose(Image.Transpose.ROTATE_90)
                anh.paste(m, ((x0 + x1 - mat.width) // 2, (y0 + y1 - mat.height) // 2), mat)
                continue
            if nen:  # hoa van khong cham vao net chu
                for c, cx in manh:
                    d.text((cx, y), c, font=f, fill=nen, anchor="ls", stroke_width=max(1, round(.13 * co)), stroke_fill=nen)
            buoc = max(1, round(.06 * co)) if h["bong"] else 0
            for i in [*range(buoc, 0, -1), 0]:
                for c, cx in manh:
                    d.text((cx + i, y + i), c, font=f, fill=h["bong"] if i else m, anchor="ls")
        lop[la_mau] = anh
    if True in lop:
        to.paste(Image.blend(to, lop[True], .5))
    if chi is None:
        _ve_so(to, k)
    return to
