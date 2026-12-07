# Assignment Data Pipeline - Automobile Dataset

Project ini berisi pipeline sederhana untuk mengolah dataset otomotif yang masih kotor (`automobileEDA_dirty_training.csv`) menjadi dataset yang bersih dan siap digunakan untuk analisis atau modelling. Seluruh proses ada di file `src/pipeline.py`.

## Dataset

- **Sumber:** `Dataset_Sesi_3.zip` dari materi AI Engineering Bootcamp. Data berasal dari Automobile Data Set (UCI Machine Learning Repository), yaitu data spesifikasi mobil tahun 1985.
- **Isi:** setiap baris adalah satu mobil dengan 30 kolom, terdiri dari data spesifikasi (ukuran, mesin, konsumsi BBM), harga (`price`), kategori (merek, tipe bodi, jenis penggerak, dll.), dan tanggal transaksi.
- File `automobileEDA.csv` dan `automobile_processed.csv` dari mentor disimpan di `data/reference/` dan hanya digunakan sebagai pembanding, tidak dipakai di pipeline.

## Struktur Folder

```
data-pipeline-assignment/
├── data/
│   ├── raw/
│   │   └── automobileEDA_dirty_training.csv
│   ├── processed/
│   │   └── automobileEDA_processed.csv
│   └── reference/
├── src/
│   └── pipeline.py
├── documentation/
│   └── data-flow-diagram.png
├── README.md
└── requirements.txt
```

## Cara Menjalankan

Install library yang dibutuhkan:

```bash
pip install -r requirements.txt
```

Jalankan pipeline dari folder utama project:

```bash
python src/pipeline.py
```

Hasil pemeriksaan data, cleaning, dan transformasi akan tampil di terminal. File hasil otomatis tersimpan di `data/processed/automobileEDA_processed.csv`. File di `data/raw/` hanya dibaca sehingga tidak ikut berubah.

## Alur ETL

![Data Flow Diagram](documentation/data-flow-diagram.png)

| Tahap | Function | Keterangan |
|---|---|---|
| Extract | `load_data()` | Membaca file CSV dari `data/raw/` |
| Transform | `inspect_data()` | Cek 5 baris pertama, ukuran data, nama kolom, tipe data, missing values, duplikat, dan nilai unik kategori |
| | `clean_data()` | Hapus duplikat, rapikan teks kategori, perbaiki nilai yang salah, samakan format tanggal, tangani missing values |
| | `transform_data()` | Min-Max scaling dan encoding |
| | `cek_hasil()` | Cek sebelum disimpan: tidak boleh ada missing values, duplikat, atau kolom teks |
| Load | `save_data()` | Simpan hasil ke `data/processed/` |

Semua function dipanggil berurutan di `run_pipeline()`, sehingga pipeline cukup dijalankan satu kali dari awal sampai akhir.

## Kondisi Awal Dataset

- **Ukuran awal:** 205 baris, 30 kolom.
- **Missing values:** total 17, yaitu di `transaction_date` (2), `make` (2), `num-of-doors` (2), `stroke` (4), `horsepower` (3), `price` (3), dan `horsepower-binned` (1).
- **Duplikat:** 4 baris yang sama persis, berada di akhir file (salinan data audi, dodge, mazda, dan nissan).
- **Tipe data belum sesuai:**
  - `transaction_date` masih berupa teks dengan 4 format berbeda: `2025-01-01`, `02/01/2025` (dd/mm/yyyy), `01-03-2025` (mm-dd-yyyy), dan `04-Jan-2025`.
  - `num-of-doors` dan `num-of-cylinders` berisi angka yang ditulis dalam kata (`two`, `four`, `six`).
- **Penulisan kategori tidak konsisten:**
  - `make`: `ALFA-ROMERO`, `Audi`, `BMW`, dan spasi berlebih pada `dodge  `, `mercury  `, `porsche  `.
  - `body-style`: `SEDAN`, `Sedan`.
  - `drive-wheels`: `RWD`, `AWD`.
  - `fuel-system`: `MPFI`, `Mpfi`.
- **Nilai yang salah:**
  - `make`: data tersusun urut berdasarkan merek, tetapi ada 3 baris yang mereknya berbeda dari baris sebelum dan sesudahnya: `Audi` di antara data honda, `BMW` di antara data mitsubishi, dan `toyota` di antara data peugot.
  - `drive-wheels = AWD` pada 1 mobil BMW, padahal kategori di dataset ini hanya `fwd`, `rwd`, dan `4wd`.
  - `fuel-system = Mpfi` pada 1 mobil diesel. Di dataset ini, mobil diesel selalu menggunakan `idi`.
- **Masalah lain:**
  - Skala kolom numerik berbeda jauh, contohnya `curb-weight` 1488 sampai 4066 sedangkan `bore` hanya 2.54 sampai 3.94.
  - Kolom kategori masih berupa teks.
  - Nilai yang terlihat ekstrem seperti `compression-ratio` 23 dan `normalized-losses` 256 sudah dicek dan masih wajar (`compression-ratio` di atas 20 semuanya mobil diesel), sehingga tidak dihapus.

## Data Cleaning

| Masalah | Kolom | Penanganan | Alasan |
|---|---|---|---|
| Data duplikat | semua kolom | Dihapus (4 baris) | Data yang sama persis tidak menambah informasi |
| Huruf besar kecil dan spasi tidak konsisten | kolom kategori | `strip()` lalu `lower()` | Agar `BMW`, `bmw`, dan `bmw  ` dihitung sebagai satu kategori |
| Merek salah (3) dan kosong (1) | `make` | Diganti dengan merek baris sebelum/sesudahnya, jika kedua baris tersebut mereknya sama | Data urut berdasarkan merek, sehingga baris yang berbeda sendiri di tengah satu kelompok merek adalah salah input. `mercury` tidak diubah karena baris sebelum dan sesudahnya berbeda merek |
| `drive-wheels` bernilai `awd` | `drive-wheels` | Diganti modus dari merek yang sama (menjadi `rwd`) | `awd` tidak termasuk kategori di dataset ini, dan mayoritas BMW menggunakan `rwd` |
| Mobil diesel dengan `fuel-system` bukan `idi` | `fuel-system` | Diganti menjadi `idi` | Di dataset ini `idi` (indirect injection) hanya dipakai mobil diesel, dan semua mobil diesel lain menggunakan `idi` |
| Format tanggal berbeda, 2 tanggal kosong | `transaction_date` | Diubah ke datetime, tanggal kosong diisi dengan interpolasi | Tanggal di setiap baris urut naik 1 hari (1 Jan sampai 20 Jul 2025), sehingga hasil interpolasi tepat |
| Harga kosong (3) | `price` | Baris dihapus | `price` adalah target, jika diisi rata-rata maka sama dengan membuat harga palsu |
| Jumlah pintu kosong (2) | `num-of-doors` | Diisi modus per `body-style` | Jumlah pintu biasanya mengikuti tipe bodi. Kedua baris adalah `sedan`, sehingga diisi `four` |
| Horsepower kosong (3) | `horsepower` | Diisi median per `horsepower-binned` | Kelas tenaga mobil masih diketahui, sehingga lebih akurat dibandingkan median keseluruhan. Median dipilih karena tidak terpengaruh outlier |
| Kelas horsepower kosong (1) | `horsepower-binned` | Dihitung dari nilai `horsepower` | Batas kelas mengikuti data: Low sampai 101, Medium 102 sampai 155, High 156 ke atas |
| Stroke kosong (4) | `stroke` | Diisi median (3.29) | Keempatnya adalah mazda bermesin rotary yang memang tidak memiliki stroke. Baris tetap dipakai agar data tidak berkurang |

Hasil setelah cleaning:

| | Sebelum | Sesudah |
|---|---|---|
| Jumlah baris | 205 | 198 |
| Jumlah kolom | 30 | 30 |
| Missing values | 17 | 0 |
| Duplikat | 4 | 0 |

Jumlah baris berkurang 7, yaitu 4 baris duplikat dan 3 baris dengan `price` kosong.

Kolom yang berubah: `transaction_date` (150 nilai karena format disamakan), `make` (8), `num-of-doors` (2), `body-style` (2), `drive-wheels` (2), `fuel-system` (2), `stroke` (4), `horsepower` (3), `horsepower-binned` (1).

**Pengecekan dengan data referensi:** hasil cleaning dibandingkan dengan `automobileEDA.csv` dari mentor. Semua kategori sudah sama, kecuali 3 nilai yang tertulis valid tetapi berbeda dari data asli (1 `body-style`, 1 `drive-wheels`, 1 `fuel-system`). Ketiganya tidak bisa dideteksi hanya dari data mentah, sehingga tidak diubah. Perbedaan lainnya berasal dari nilai yang diisi (imputasi) pada `num-of-doors`, `horsepower`, `horsepower-binned`, dan `stroke`.

## Data Transformation

**1. Min-Max Scaling**

Kolom: `normalized-losses`, `wheel-base`, `height`, `curb-weight`, `engine-size`, `bore`, `stroke`, `compression-ratio`, `horsepower`, `peak-rpm`, `city-mpg`, `highway-mpg`, `city-L/100km`.

Rumus yang digunakan adalah `(x - min) / (max - min)`, sehingga semua nilai berada di rentang 0 sampai 1. Kolom-kolom ini dipilih karena skalanya berbeda jauh. Jika tidak disamakan, kolom dengan angka besar seperti `curb-weight` bisa lebih dominan saat modelling. Hasil scaling langsung menggantikan nilai di kolom yang sama.

Kolom yang tidak di-scale:
- `price`: kolom target, dibiarkan dalam satuan aslinya agar mudah dibaca.
- `length` dan `width`: sudah dinormalisasi dari dataset aslinya.
- `diesel` dan `gas`: nilainya sudah 0 dan 1.

**2. Ordinal Encoding**

Kolom `num-of-doors`, `num-of-cylinders`, dan `horsepower-binned` diubah menjadi angka, contohnya `two` menjadi 2, `six` menjadi 6, dan `Low`/`Medium`/`High` menjadi 0/1/2. Kolom-kolom ini memiliki urutan, sehingga lebih sesuai jika diubah langsung ke angka.

**3. One-Hot Encoding**

Kolom `make`, `aspiration`, `body-style`, `drive-wheels`, `engine-location`, `engine-type`, dan `fuel-system` diubah menjadi kolom-kolom bernilai 0/1, contohnya `body-style_sedan`. Kategori ini tidak memiliki urutan, sehingga jika diubah ke angka 1, 2, 3 model bisa menganggap ada urutan. Dari 7 kolom tersebut dihasilkan 48 kolom baru.

Setelah transformasi, ukuran data menjadi 198 baris dan 71 kolom.

### Contoh sebelum dan sesudah transformasi

Min-Max Scaling (3 baris pertama):

| Kolom | Sebelum | Sesudah |
|---|---|---|
| horsepower | 111.0, 111.0, 154.0 | 0.2944, 0.2944, 0.4953 |
| curb-weight | 2548, 2548, 2823 | 0.4112, 0.4112, 0.5178 |
| engine-size | 130, 130, 152 | 0.2604, 0.2604, 0.3434 |
| city-mpg | 21, 21, 19 | 0.2222, 0.2222, 0.1667 |

Ordinal Encoding (3 baris pertama):

| Kolom | Sebelum | Sesudah |
|---|---|---|
| num-of-doors | two, two, two | 2, 2, 2 |
| num-of-cylinders | four, four, six | 4, 4, 6 |
| horsepower-binned | Medium, Medium, Medium | 1, 1, 1 |

One-Hot Encoding (`body-style`):

| Sebelum | convertible | hardtop | hatchback | sedan | wagon |
|---|---|---|---|---|---|
| convertible | 1 | 0 | 0 | 0 | 0 |
| hatchback | 0 | 0 | 1 | 0 | 0 |
| sedan | 0 | 0 | 0 | 1 | 0 |

## Hasil Akhir

| | Raw | Processed |
|---|---|---|
| Lokasi | `data/raw/automobileEDA_dirty_training.csv` | `data/processed/automobileEDA_processed.csv` |
| Ukuran | 205 baris, 30 kolom | 198 baris, 71 kolom |
| Missing values | 17 | 0 |
| Duplikat | 4 | 0 |
| Kolom teks | 11 | 0 (`transaction_date` sudah bertipe tanggal) |

Processed dataset dibuat ulang setiap kali `pipeline.py` dijalankan.
