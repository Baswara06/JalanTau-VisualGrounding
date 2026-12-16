"""Bikin dataset mainan berformat RDD2022 (VOC XML) untuk menguji pipeline
tanpa perlu download data asli."""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

XML = """<annotation><filename>{fn}</filename><size><width>{w}</width><height>{h}</height></size>{objs}</annotation>"""
OBJ = "<object><name>{n}</name><bndbox><xmin>{a}</xmin><ymin>{b}</ymin><xmax>{c}</xmax><ymax>{d}</ymax></bndbox></object>"


def make(root: Path, n_per_country=25, seed=1):
    rng = random.Random(seed)
    for country in ("Japan", "India"):
        img_dir = root / country / "train" / "images"
        xml_dir = root / country / "train" / "annotations" / "xmls"
        img_dir.mkdir(parents=True, exist_ok=True)
        xml_dir.mkdir(parents=True, exist_ok=True)
        for i in range(n_per_country):
            w, h = 640, 480
            im = Image.new("RGB", (w, h), (90, 90, 90))
            d = ImageDraw.Draw(im)
            objs = []
            for _ in range(rng.randint(1, 4)):
                lab = rng.choice(["D00", "D10", "D20", "D40", "D40"])
                bw, bh = rng.randint(40, 200), rng.randint(30, 150)
                x, y = rng.randint(0, w - bw), rng.randint(h // 3, h - bh)
                if lab == "D40":
                    d.ellipse([x, y, x + bw, y + bh], fill=(30, 30, 30))
                elif lab == "D20":
                    for k in range(0, bw, 12):
                        d.line([x + k, y, x + bw - k, y + bh], fill=(20, 20, 20), width=2)
                else:
                    d.line([x, y, x + bw, y + bh] if lab == "D00" else [x, y + bh // 2, x + bw, y + bh // 2],
                           fill=(20, 20, 20), width=3)
                objs.append(OBJ.format(n=lab, a=x, b=y, c=x + bw, d=y + bh))
            if i % 7 == 0:
                objs.append(OBJ.format(n="D43", a=10, b=10, c=60, d=60))   # label lain → dibuang
            if i % 9 == 0:
                objs.append(OBJ.format(n="D40", a=5, b=5, c=9, d=9))      # box mini → dibuang
            fn = f"{country}_{i:04d}.jpg"
            im.save(img_dir / fn)
            (xml_dir / f"{country}_{i:04d}.xml").write_text(XML.format(fn=fn, w=w, h=h, objs="".join(objs)))


if __name__ == "__main__":
    make(Path(sys.argv[1] if len(sys.argv) > 1 else "synthetic_data"))
    print("ok")


def make_rddc_zip(path, n=40, seed=3):
    """Zip tiruan berstruktur sama dengan RDDC2024-ID: image/ (jpg+png), label/ (YOLO), classes.txt.
    Sebagian gambar sengaja tanpa label (seperti aslinya), sebagian hanya punya kelas 'others' (4)."""
    import io
    import zipfile
    rng = random.Random(seed)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("RDDC 2024_label/classes.txt", "longitudinal\nlateral\nalligator\npothole\nothers\n")
        for i in range(1, n + 1):
            w, h = 800, 600
            im = Image.new("RGB", (w, h), (100, 100, 100))
            ext = "png" if i % 3 == 0 else "jpg"
            buf = io.BytesIO()
            im.save(buf, "PNG" if ext == "png" else "JPEG")
            z.writestr(f"RDDC 2024_image/{i}.{ext}", buf.getvalue())
            if i % 10 == 0:
                continue                                   # gambar tanpa file label
            lines = []
            for _ in range(rng.randint(1, 4)):
                c = 4 if i % 7 == 0 else rng.choice([0, 1, 2, 3, 3])
                bw, bh = rng.uniform(.05, .3), rng.uniform(.05, .3)
                lines.append(f"{c} {rng.uniform(bw/2, 1-bw/2):.6f} {rng.uniform(bh/2, 1-bh/2):.6f} {bw:.6f} {bh:.6f}")
            z.writestr(f"RDDC 2024_label/{i}.txt", "\n".join(lines) + "\n")
