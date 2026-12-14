# Related Work: model grounding (Lutfi)

> Draf untuk dirangkum Raihan. Angka paper berasal dari `docs/papers/grounding-dino.md`
> (arXiv 2303.05499 v5).

Liu dkk. (2024) memperkenalkan **Grounding DINO**, detektor *open-set* yang menerima citra dan teks,
baik nama kategori maupun kalimat rujukan, lalu mengeluarkan box beserta frasa yang cocok. Model ini
menggabungkan bahasa dan visual di tiga tahap detektor DINO: *feature enhancer*,
*language-guided query selection*, dan *cross-modality decoder*, dengan backbone Swin dan text
encoder BERT. Varian Swin-T mencapai 48,4 AP zero-shot di COCO. Untuk *referring expression
comprehension*, hasil zero-shot masih jauh di bawah hasil fine-tuning (RefCOCO val 50,41 dibanding
89,19). Proyek kami memakai varian terkecil secara zero-shot pada domain kerusakan jalan, yang tidak
dibahas di paper tersebut, dan menambahkan terjemahan istilah bahasa Indonesia.

| | Grounding DINO (paper) | Proyek ini |
|---|---|---|
| Tugas | Deteksi open-set dan REC umum | Grounding kerusakan jalan |
| Input | Citra + teks Inggris | Foto jalan + deskripsi Inggris atau Indonesia |
| Output | Box + frasa + skor | Box + skor di aplikasi web |
| Pelatihan | Pre-training deteksi, grounding, caption | Tidak ada (zero-shot) |
| Kelebihan | Menerima kategori dan kalimat di luar kelas tetap | Bisa dipakai tanpa data latih sendiri |
| Kekurangan | Penulis mencatat adanya false positive | Akurasi rendah; kata posisi dan ukuran sering tidak dipahami |

Referensi: S. Liu dkk., "Grounding DINO: Marrying DINO with Grounded Pre-Training for Open-Set
Object Detection," ECCV 2024, arXiv:2303.05499.
