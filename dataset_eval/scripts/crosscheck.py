"""Cek silang kalimat manual: pemeriksa memilih nomor box dari kalimat saja, lalu dihitung kesepakatannya.

Langkah:
  1) python3 scripts/crosscheck.py make  --csv work/manual_sheet/manual_queries.csv --n 10 --exclude Raffa --out work/crosscheck
     -> crosscheck_sheet.csv (untuk pemeriksa) dan crosscheck_key.csv (kunci, jangan dikirim ke pemeriksa)
  2) Pemeriksa membuka gambar di kolom sheet_image (kotak bernomor), membaca query_en, lalu mengisi
     pilihan_box (nomor kotak yang dia kira dimaksud). Kalau kalimat ambigu, isi catatan.
  3) python3 scripts/crosscheck.py score --sheet <csv yang sudah diisi> --key work/crosscheck/crosscheck_key.csv
     -> persen kalimat yang menunjuk box yang sama dengan penulisnya, dan daftar kalimat yang perlu diperbaiki.
Kalau --exclude diisi, kalimat milik annotator itu tidak ikut dipilih (dipakai bila pemeriksa dan penulis harus beda orang).
"""
import argparse, csv, os, random


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def write(p, rows, fields):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def make(a):
    rows = [r for r in read(a.csv) if (r.get("query_en") or "").strip()]
    if a.exclude:
        rows = [r for r in rows if r.get("annotator", "").strip() != a.exclude]
    random.Random(a.seed).shuffle(rows)
    rows = rows[: a.n]
    os.makedirs(a.out, exist_ok=True)
    sheet = [dict(no=i + 1, sheet_image=r["sheet_image"], query_en=r["query_en"], pilihan_box="", catatan="")
             for i, r in enumerate(rows)]
    key = [dict(no=i + 1, image_id=r["image_id"], box_id=r["box_id"], penulis=r.get("annotator", ""))
           for i, r in enumerate(rows)]
    write(os.path.join(a.out, "crosscheck_sheet.csv"), sheet, ["no", "sheet_image", "query_en", "pilihan_box", "catatan"])
    write(os.path.join(a.out, "crosscheck_key.csv"), key, ["no", "image_id", "box_id", "penulis"])
    print(f"[OK] {len(sheet)} kalimat -> {a.out}/crosscheck_sheet.csv (kunci: crosscheck_key.csv)")


def score(a):
    key = {r["no"]: r for r in read(a.key)}
    sheet = read(a.sheet)
    n = ok = 0
    bad = []
    for r in sheet:
        pick = (r.get("pilihan_box") or "").strip().lstrip("#")
        if not pick:
            continue
        n += 1
        k = key[r["no"]]
        if pick == str(k["box_id"]).strip():
            ok += 1
        else:
            bad.append((r["no"], k["image_id"], k["box_id"], pick, r["query_en"], r.get("catatan", "")))
    print(f"Diperiksa: {n} kalimat, sepakat: {ok} ({100*ok/n:.1f}%)" if n else "Belum ada baris yang diisi.")
    for b in bad:
        print(f"  [perbaiki] no {b[0]} {b[1]}: penulis box {b[2]}, pemeriksa box {b[3]} | \"{b[4]}\" {b[5]}")
    print(f"Jumlah kalimat yang perlu diperbaiki: {len(bad)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--csv", required=True)
    m.add_argument("--n", type=int, default=10)
    m.add_argument("--seed", type=int, default=7)
    m.add_argument("--exclude", default="")
    m.add_argument("--out", default="work/crosscheck")
    s = sub.add_parser("score")
    s.add_argument("--sheet", required=True)
    s.add_argument("--key", required=True)
    a = ap.parse_args()
    make(a) if a.cmd == "make" else score(a)


if __name__ == "__main__":
    main()
