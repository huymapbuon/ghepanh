"""Doc anh va do cac chi so: mat nguoi, do net, nham mat, gio chup, diem Apple Vision."""
import hashlib
import json
import os
import re
import threading
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from io import BytesIO
from pathlib import Path

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")  # dat truoc khi nap cv2, dung cho ca ban 4.x va 5.x
import cv2
import numpy as np
import pillow_heif
from PIL import Image, ImageCms, ImageOps

import canh
from viec import L

try:  # chi co tren macOS
    import objc
    import Vision
    import Quartz
    from Foundation import NSData, NSDictionary
    # PyObjC tim ham o lan goi dau, nhieu luong goi cung luc thi loi (KeyError, AttributeError). Tim san o day, luc con mot luong
    for _m, _ds in ((Quartz, "LockBaseAddress UnlockBaseAddress GetWidth GetHeight GetBytesPerRow GetBaseAddress"),
                    (Vision, "ImageRequestHandler CalculateImageAestheticsScoresRequest DetectFaceCaptureQualityRequest GenerateAttentionBasedSaliencyImageRequest DetectHumanRectanglesRequest GenerateForegroundInstanceMaskRequest GeneratePersonSegmentationRequest")):
        for _t in _ds.split():
            getattr(_m, ("VN" if _m is Vision else "CVPixelBuffer") + _t, None)
except ImportError:
    Vision = None

pillow_heif.register_heif_opener()

APP = Path(__file__).resolve().parent
DUOI = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic", ".heif"}
SRGB = ImageCms.createProfile("sRGB")
SRGB_ICC = ImageCms.ImageCmsProfile(SRGB).tobytes()
PHIEN_BAN = 7  # tang so nay khi doi cach do, de bo cache cu
_rieng = threading.local()


def mo_anh(nguon, can=None):
    """Mo anh, xoay dung chieu, doi mau ve sRGB. can = (w, h) toi thieu, giup doc JPG nhanh hon."""
    with Image.open(nguon) as raw:
        if can:
            raw.draft("RGB", (max(can), max(can)))
        im = ImageOps.exif_transpose(raw)
        im.load()
        icc = raw.info.get("icc_profile")
    if im.mode.startswith("I"):  # anh xam 16-bit
        im = Image.fromarray((np.asarray(im).astype(np.uint32) >> 8).astype(np.uint8))
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        im = im.convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
    if icc and im.mode in ("RGB", "CMYK", "L"):
        try:
            return ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(BytesIO(icc)), SRGB, outputMode="RGB")
        except ImageCms.PyCMSError:
            pass
    return im.convert("RGB")


def _model():
    if not hasattr(_rieng, "mat"):
        _rieng.mat = cv2.FaceDetectorYN.create(str(APP / "models/yunet.onnx"), "", (320, 320), 0.5)
        _rieng.mi = cv2.dnn.readNetFromONNX(str(APP / "models/ocec.onnx"))
    return _rieng.mat, _rieng.mi


def do_net(xam):
    """Do net tuong doi theo tuong phan, loc bot nhieu ISO truoc khi do."""
    xam = cv2.GaussianBlur(xam, (0, 0), 1.0).astype(np.float32)
    return float(cv2.Laplacian(xam, cv2.CV_32F).var() / (xam.var() + 50))


def mat_mo(rgb, mi, f):
    """Xac suat mat dang mo (0-1). None neu mat qua nho hoac quay nghieng."""
    cach = float(np.hypot(f[6] - f[4], f[7] - f[5]))
    if cach < 24 or cach < 0.25 * f[2]:
        return None
    kq = []
    for x, y in ((f[4], f[5]), (f[6], f[7])):
        for k in (0.4, 0.6, 0.7):  # trung binh 3 co cat, xem nguong o chon_anh.ti_le_nham
            w, h = cach * k, cach * k * 0.45
            c = rgb[max(0, int(y - h / 2)):int(y + h / 2) + 1, max(0, int(x - w / 2)):int(x + w / 2) + 1]
            if c.size == 0:
                return None
            c = cv2.resize(c, (40, 24)).astype(np.float32) / 255
            mi.setInput(c.transpose(2, 0, 1)[None])
            kq.append(float(mi.forward().ravel()[0]))
    return sum(kq) / len(kq)


def huong_mat(f):
    """Mat quay ve dau trong anh: am la trai, duong la phai, quanh 0 la nhin thang. Do mui lech khoi giua hai mat, chia be ngang mat."""
    mat, mui = np.float64([f[4:6], f[6:8]]), np.float64(f[8:10])
    lech, truc = mui - mat.mean(0), mat[1] - mat[0]
    dai = float(np.hypot(*truc))
    # dau nghieng thi do doc theo duong noi hai mat; mat quay han sang ben thi hai mat gan trung nhau, chi con chieu ngang dang tin
    return float((lech @ truc / dai if dai > .25 * f[2] else lech[0]) / f[2])


def tong_mau(rgb):
    """(do sang 0-100, do am: duong la vang, am la xanh, co phai anh den trang)."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    (sang, _, am), (_, sa, sb) = (v.ravel() for v in cv2.meanStdDev(lab))
    return float(sang / 2.55), float(am - 128), bool(max(sa, sb) < 2)


def doc_pb(pb, kieu):
    """CVPixelBuffer mot kenh thanh mang."""
    Quartz.CVPixelBufferLockBaseAddress(pb, 1)
    try:
        w, h, dong = Quartz.CVPixelBufferGetWidth(pb), Quartz.CVPixelBufferGetHeight(pb), Quartz.CVPixelBufferGetBytesPerRow(pb)
        return np.frombuffer(bytes(Quartz.CVPixelBufferGetBaseAddress(pb).as_buffer(dong * h)), kieu).reshape(h, -1)[:, :w]
    finally:
        Quartz.CVPixelBufferUnlockBaseAddress(pb, 1)


def tam_nong(pb):
    """Tam vung nong nhat (x, y tu 0 den 1) cua ban do chu y. Khong dung khung bao cua Vision: khung do rong toi 2/3 anh, tam cua no lech han."""
    m = doc_pb(pb, np.float32)
    if m.max() <= 0:
        return None
    m = np.where(m > .6 * m.max(), m, 0)
    h, w = m.shape
    y, x = np.mgrid[:h, :w]
    return [float((m * (x + .5)).sum() / m.sum() / w), float((m * (y + .5)).sum() / m.sum() / h)]


def apple_vision(im):
    """(diem tham my ca tam, chat luong khuon mat, tam vung gay chu y, khung nua than tren cua tung nguoi). None khi khong co macOS phu hop.
    Khung nguoi la None khi Vision bi loi giua chung."""
    if Vision is None:
        return None, None, None, []
    buf = BytesIO()
    im.save(buf, "JPEG", quality=92)
    d = buf.getvalue()

    def chay(ten):
        if not hasattr(Vision, ten):  # macOS cu hon 15 khong co cham tham my
            return []
        yc = getattr(Vision, ten).alloc().init()
        h = Vision.VNImageRequestHandler.alloc().initWithData_options_(NSData.dataWithBytes_length_(d, len(d)), NSDictionary.dictionary())  # dict cua Python thi Vision bao loi
        ok, _ = h.performRequests_error_([yc], None)
        return list(yc.results() or []) if ok else []

    with objc.autorelease_pool():
        try:
            dep = [float(o.overallScore()) for o in chay("VNCalculateImageAestheticsScoresRequest")]
            mat = [(o.boundingBox().size.height, o.faceCaptureQuality()) for o in chay("VNDetectFaceCaptureQualityRequest")]
            chu_y = next((tam_nong(o.pixelBuffer()) for o in chay("VNGenerateAttentionBasedSaliencyImageRequest")), None)
            than = [[h.origin.x, 1 - h.origin.y - h.size.height, h.origin.x + h.size.width, 1 - h.origin.y] for h in (o.boundingBox() for o in chay("VNDetectHumanRectanglesRequest"))]  # goc cua Vision o duoi trai
        except Exception:  # diem phu, thieu thi van loc duoc bang cac diem khac
            traceback.print_exc()
            return None, None, None, None
        mat = [float(q) for _, q in sorted(((c, q) for c, q in mat if q is not None), key=lambda v: -v[0])[:5]]
    return (dep[0] if dep else None), (sum(mat) / len(mat) if mat else None), chu_y, [[float(min(1, max(0, v))) for v in h] for h in than]


def dau_khuat(than, mat):
    """Dau cua nguoi quay lung hoac cui mat, tuc la khong co khuon mat nao trong nua than tren: 35% phia tren cua khung nguoi."""
    co = lambda h: any(h[0] <= (m["hop"][0] + m["hop"][2]) / 2 <= h[2] and h[1] <= (m["hop"][1] + m["hop"][3]) / 2 <= h[3] for m in mat)
    return [[h[0], h[1], h[2], h[1] + .35 * (h[3] - h[1])] for h in than if not co(h)]


def tim_mat(rgb):
    """Do mat o canh dai 1024. Mat nghieng, toi (diem 0.6-0.8) chi nhan khi do lai o 2048 cung thay, de khong nham hoa la voi mat."""
    H, W = rgb.shape[:2]
    bgr, det = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), _model()[0]

    def do(canh):
        tl = min(1, canh / max(W, H))
        nho = cv2.resize(bgr, (round(W * tl), round(H * tl)), interpolation=cv2.INTER_AREA)
        det.setInputSize((nho.shape[1], nho.shape[0]))
        fs = det.detect(nho)[1]
        return [] if fs is None else [np.append(f[:14] / tl, f[14]) for f in fs]

    fs = do(1024)
    if any(0.6 <= f[14] < 0.8 for f in fs):
        lai = do(2048)
        trung = lambda f, g: abs(f[0] + f[2] / 2 - g[0] - g[2] / 2) < f[2] / 2 and abs(f[1] + f[3] / 2 - g[1] - g[3] / 2) < f[3] / 2
        fs = [f for f in fs if f[14] >= 0.8 or (f[14] >= 0.6 and any(trung(f, g) for g in lai))]
    return [f for f in fs if f[14] >= 0.6]


def phan_tich_mot(p):
    with Image.open(p) as raw:
        w, h = raw.size
        ex = raw.getexif()
        if ex.get(274, 1) >= 5:
            w, h = h, w
        chup = ex.get_ifd(0x8769)
    try:
        gio = datetime.strptime(str(chup.get(36867)), "%Y:%m:%d %H:%M:%S").timestamp()
        gio += float("0." + "".join(c for c in str(chup.get(37521, "0")) if c.isdigit()))
    except ValueError:
        gio = None
    im = mo_anh(p, (2048, 2048))
    im.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
    rgb = np.asarray(im)
    xam = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    H, W = xam.shape
    tl = min(1, 1024 / max(W, H))
    nho = cv2.resize(rgb, (round(W * tl), round(H * tl)), interpolation=cv2.INTER_AREA)
    mi = _model()[1]
    fs = sorted(tim_mat(rgb), key=lambda f: -f[3])
    fs = [f for f in fs if f[3] > 0.3 * fs[0][3]]  # bo nguoi qua duong o xa
    mat = []
    for f in fs:
        x0, y0, x1, y1 = max(0, f[0]), max(0, f[1]), min(W, f[0] + f[2]), min(H, f[1] + f[3])
        c = xam[int(y0):int(y1), int(x0):int(x1)]
        net = None
        if min(c.shape) >= 40:
            net = do_net(cv2.resize(c, (96, 112), interpolation=cv2.INTER_AREA))
        mo = mat_mo(rgb, mi, f)
        mat.append({"hop": [float(x0 / W), float(y0 / H), float(x1 / W), float(y1 / H)], "net": net, "mo": mo, "huong": huong_mat(f)})
    xn = cv2.cvtColor(nho, cv2.COLOR_RGB2GRAY)
    o = [do_net(m) for hang in np.array_split(xn, 6) for m in np.array_split(hang, 6, axis=1)]
    bam = cv2.resize(xn, (9, 8), interpolation=cv2.INTER_AREA)
    v = canh.vec(im)
    im.thumbnail((1536, 1536))
    dep, cl, chu_y, than = apple_vision(im)
    sang, am, den_trang = tong_mau(nho)
    return {"w": w, "h": h, "gio": gio, "mat": mat, "dau": dau_khuat(than or [], mat), "net": float(np.percentile(o, 90)),
            "bam": "".join("1" if v else "0" for v in (bam[:, 1:] > bam[:, :-1]).ravel()), "dep": dep, "cl_mat": cl, "v": v,
            "chu_y": chu_y, "sang": sang, "am": am, "den_trang": den_trang, "hong": than is None}


def tim_file(goc):
    """Moi file trong thu muc va thu muc con. Bo file an, thu vien cua app khac va ket qua cu cua chinh tool nay."""
    kq = []
    for noi, con, files in os.walk(goc):
        con[:] = [c for c in con if not c.startswith(".") and not c.endswith((".lrdata", ".photoslibrary", ".app"))
                  and not (re.match(r"\d{4}-\d\d-\d\d \d\d\.\d\d\.\d\d ", c) and os.path.exists(os.path.join(noi, c, "bao_cao.txt")))]
        if any(f.endswith((".tfp", ".ghp", ".ghepanh")) for f in files) and noi != str(goc):  # thu muc du an nam trong thu muc anh
            con[:] = []
            continue
        kq += [Path(noi, f) for f in files if not f.startswith(".") and not f.endswith((".tfp", ".ghp", ".ghepanh"))]
    return sorted(kq, key=lambda p: str(p).lower())


def bo_ban_sao(files):
    """Bo file giong het nhau tung byte, du ten khac hay giong. Tra ve (giu, [(ban sao, ban goc)])."""
    co, dem = {p: p.stat().st_size for p in files}, Counter()
    dem.update(co.values())
    giu, sao, dau = [], [], {}
    for p in files:
        if dem[co[p]] > 1:  # chi doc noi dung khi co file khac cung dung luong
            ma = hashlib.blake2b(p.read_bytes()).digest()
            if ma in dau:
                sao.append((p, dau[ma]))
                continue
            dau[ma] = p
        giu.append(p)
    return giu, sao


def phan_tich(thu_muc, f_cache, bao=lambda i, n: None):
    """Doc ca thu muc. Tra ve (danh sach anh theo thu tu chup, danh sach file bo qua)."""
    goc, files = Path(thu_muc), tim_file(thu_muc)
    trung = Counter(p.name.lower() for p in files)
    # ten la khoa cua anh trong ca tool, nen anh trung ten mang them ten thu muc con
    ten = {p: str(p.relative_to(goc)) if trung[p.name.lower()] > 1 else p.name for p in files}
    bo = [(ten[p], L("unsupported format; export RAW files as JPEG first", "định dạng không hỗ trợ; xuất RAW thành JPEG trước")) for p in files if p.suffix.lower() not in DUOI]
    files, sao = bo_ban_sao([p for p in files if p.suffix.lower() in DUOI])
    bo += [(ten[p], L(f"identical to {ten[q]}", f"giống hệt {ten[q]}")) for p, q in sao]
    try:
        cache = json.loads(f_cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}

    def lam(p):
        st = p.stat()
        ma = f"{p}|{st.st_size}|{int(st.st_mtime)}|{PHIEN_BAN}|{Vision is not None}"
        try:
            return p, ma, cache.get(ma) or phan_tich_mot(p), None
        except Exception as e:  # mot file hong khong duoc lam dung ca me
            traceback.print_exc()
            return p, ma, None, L(f"could not open ({type(e).__name__})", f"không mở được ({type(e).__name__})")

    canh.nap()
    anh = []
    nhom = ThreadPoolExecutor(6)
    try:
        for i, (p, ma, kq, loi) in enumerate(nhom.map(lam, files), 1):
            if loi:
                bo.append((ten[p], loi))
            else:
                if not kq.pop("hong", False):  # Vision loi thi khong nho ket qua, lan sau cham lai
                    cache[ma] = kq
                anh.append(dict(kq, v=canh.giai_vec(kq["v"]), path=p, ten=ten[p], tl=kq["w"] / kq["h"], tam=kq["chu_y"], ai=None))
            bao(i, len(files))
    finally:  # bam dung thi bo viec dang cho, van giu phan da phan tich
        nhom.shutdown(wait=False, cancel_futures=True)
        f_cache.write_text(json.dumps(dict(list(cache.items())[-20000:])), encoding="utf-8")  # chi la so lieu, khong co anh; khoang 1,3 KB moi anh
    if anh and all(a["gio"] for a in anh):
        anh.sort(key=lambda a: (a["gio"], a["ten"].lower()))
    return anh, bo
