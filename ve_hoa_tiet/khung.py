from PIL import Image
for ten in ("goc", "la", "hoa"):
    Image.open(f"tam/k-{ten}.png").convert("RGB").save(f"../app/hoa_tiet/k-{ten}.webp", lossless=True, method=6)
