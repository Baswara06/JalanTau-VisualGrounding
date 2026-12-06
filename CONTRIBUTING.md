# Panduan kolaborasi

## Kepemilikan modul

Setiap modul punya satu pemilik. Pemilik bebas mengubah isi modulnya; perubahan pada
modul orang lain didiskusikan dulu dengan pemiliknya.

| Modul | Pemilik |
|---|---|
| `app.py`, `src/utils.py`, `README.md`, deployment | Raihan |
| `data/`, `src/evaluate.py`, `docs/annotation-protocol.md` | Raffa |
| `src/predict.py`, `src/prompts.py`, `notebooks/` eksperimen model | Lutfi |

## Kontrak antarmodul

Kontrak di bawah ini dipakai lintas modul. Mengubahnya berarti mengubah kode milik orang
lain, jadi harus disepakati bertiga dan dicatat di `docs/decisions.md`.

- **`predict(image, query, score_threshold) -> list[Detection]`** (`src/predict.py`)
  - `image`: `PIL.Image.Image`. Kotak dikembalikan dalam koordinat piksel gambar tersebut.
  - `query`: teks mentah dari pengguna. Validasi dan persiapan query dilakukan di
    dalam `predict()`.
  - Hasil diurutkan dari skor tertinggi. List kosong berarti tidak ada yang cocok.
  - Input tidak valid memunculkan `InvalidImageError`, `InvalidQueryError`, atau
    `ValueError`. Pemanggil menangani ketiganya, bukan `Exception` umum.
- **`Detection(box, score, label)`**: `box` bertipe `Box` dengan format
  `(x_min, y_min, x_max, y_max)` dalam piksel, `score` dalam rentang 0–1.
- **`Box`** (`src/utils.py`) adalah satu-satunya format kotak di repo ini. Anotasi yang
  memakai format lain (misalnya `x, y, w, h`) dikonversi saat dimuat.

## Branch

Kerjakan di branch sendiri, lalu buka pull request ke `main`. Jangan push langsung ke
`main`.

```
<tipe>/<deskripsi-singkat>
```

Contoh: `feat/grounding-dino-inference`, `feat/rdd-annotations`, `fix/empty-query-message`,
`docs/annotation-protocol`.

## Pesan commit

Gunakan [Conventional Commits](https://www.conventionalcommits.org/):

```
<tipe>(<lingkup opsional>): <ringkasan singkat>
```

Tipe yang dipakai: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.

Contoh: `feat(predict): integrate Grounding DINO`, `fix(app): handle oversized upload`,
`docs(data): describe annotation format`.

## Sebelum membuka pull request

```bash
pytest
ruff check .
ruff format .
```

Ketiganya harus lolos. Satu orang lain mereview sebelum merge.

## Aturan data dan model

- Jangan commit gambar dataset atau bobot model. `.gitignore` sudah mengecualikannya;
  tulis cara mengunduhnya di `data/README.md`.
- Gambar di `examples/` hanya beberapa foto kecil (di bawah 500 KB per foto) yang
  lisensinya mengizinkan.
- Kode yang diadaptasi dari sumber luar diberi komentar berisi asal dan lisensinya.
