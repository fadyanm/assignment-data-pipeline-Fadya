# Assignment Data Pipeline - Automobile Dataset

Project ini berisi pipeline sederhana untuk mengolah dataset otomotif yang masih kotor (`automobileEDA_dirty_training.csv`) menjadi dataset yang sudah bersih dan siap dipakai untuk analisis atau modelling. Semua proses ada di file `src/pipeline.py`.

## Dataset

- **Sumber:** `Dataset_Sesi_3.zip` dari materi AI Engineering Bootcamp. Datanya berasal dari Automobile Data Set (UCI Machine Learning Repository), yaitu data spesifikasi mobil tahun 1985.
- **Isi:** setiap baris adalah satu mobil, dengan 30 kolom. Ada data spesifikasi (ukuran, mesin, konsumsi BBM), harga (`price`), kategori seperti merek, tipe bodi, dan jenis penggerak, serta tanggal transaksi.
- File `automobileEDA.csv` dan `automobile_processed.csv` dari mentor saya taruh di `data/reference/`. File ini cuma untuk pembanding, tidak dipakai di pipeline.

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

Hasil pemeriksaan data, cleaning, dan transformasi akan muncul di terminal. File hasilnya otomatis tersimpan di `data/processed/automobileEDA_processed.csv`. File di `data/raw/` hanya dibaca, jadi tidak ikut berubah.

## Alur ETL

![Data Flow Diagram](documentation/data-flow-diagram.png)

| Tahap | Function | Keterangan |
|---|---|---|
| Extract | `load_data()` | Membaca file CSV dari `data/raw/` |
| Transform | `inspect_data()` | Cek 5 baris pertama, ukuran data, nama kolom, tipe data, missing values, duplikat, dan nilai unik kategori |
| | `clean_data()` | Hapus duplikat, rapikan teks kategori, samakan format tanggal, tangani missing values |
| | `transform_data()` | Min-Max scaling dan encoding |
| | `cek_hasil()` | Cek ulang: tidak boleh ada missing values, duplikat, atau kolom teks yang tersisa |
| Load | `save_data()` | Simpan hasil ke `data/processed/` |

Semua function dipanggil berurutan di `run_pipeline()`, jadi cukup sekali jalan dari awal sampai akhir.

## Kondisi Awal Dataset

- **Ukuran awal:** 205 baris, 30 kolom.
- **Missing values:** total ada 17, yaitu di `transaction_date` (2), `make` (2), `num-of-doors` (2), `stroke` (4), `horsepower` (3), `price` (3), dan `horsepower-binned` (1).
- **Duplikat:** ada 4 baris yang sama persis. Baris-baris ini ada di akhir file (data audi, dodge, mazda, dan nissan).
- **Tipe data belum sesuai:**
  - `transaction_date` masih teks dan formatnya campur. Ada `2025-01-01`, `02/01/2025` (dd/mm/yyyy), `01-03-2025` (mm-dd-yyyy), dan `04-Jan-2025`.
  - `num-of-doors` dan `num-of-cylinders` isinya angka tapi ditulis dalam kata (`two`, `four`, `six`).
- **Penulisan kategori tidak konsisten:**
  - `make`: `ALFA-ROMERO`, `Audi`, `BMW`, dan ada spasi berlebih di `dodge  `, `mercury  `, `porsche  `.
  - `body-style`: `SEDAN`, `Sedan`.
  - `drive-wheels`: `RWD`, `AWD`.
  - `fuel-system`: `MPFI`, `Mpfi`.
- **Masalah lain:**
  - Ada 1 mobil BMW dengan `drive-wheels = AWD`. Padahal di dataset ini cuma ada `fwd`, `rwd`, dan `4wd`, dan BMW lainnya semua `rwd`, jadi ini saya anggap salah input.
  - Skala kolom numerik beda jauh, misalnya `curb-weight` 1488 sampai 4066 sedangkan `bore` cuma 2.54 sampai 3.94.
  - Kolom kategori masih berupa teks.
  - Nilai yang kelihatan ekstrem seperti `compression-ratio` 23 dan `normalized-losses` 256 sudah saya cek. Nilai ini masih wajar (`compression-ratio` tinggi karena mesin diesel), jadi tidak dihapus.

## Data Cleaning

| Masalah | Kolom | Penanganan | Alasan |
|---|---|---|---|
| Data duplikat | semua kolom | Dihapus (4 baris) | Data yang sama persis tidak menambah informasi |
| Huruf besar kecil dan spasi tidak konsisten | kolom kategori | `strip()` lalu `lower()` | Supaya `BMW`, `bmw`, dan `bmw  ` dianggap satu kategori yang sama |
| `drive-wheels` bernilai `awd` | `drive-wheels` | Diganti modus dari merek yang sama (jadi `rwd`) | `awd` tidak ada di kategori dataset ini, dan semua BMW lain pakai `rwd` |
| Format tanggal beda-beda, 2 tanggal kosong | `transaction_date` | Diubah ke datetime. Yang kosong diisi interpolasi | Setelah dicek, tanggal di tiap baris urut naik 1 hari (1 Jan sampai 20 Jul 2025), jadi hasil interpolasinya pas |
| Harga kosong (3) | `price` | Barisnya dihapus | `price` adalah target. Kalau diisi rata-rata, sama saja membuat harga palsu |
| Merek kosong | `make` | Diisi dari baris sebelum/sesudahnya | Data urut per merek, dan baris yang kosong ada di antara data `nissan` |
| Jumlah pintu kosong (2) | `num-of-doors` | Diisi modus per `body-style` | Jumlah pintu biasanya mengikuti tipe bodi. Dua-duanya `sedan`, jadi diisi `four` |
| Horsepower kosong (3) | `horsepower` | Diisi median per `horsepower-binned` | Kelas tenaganya masih diketahui, jadi lebih akurat daripada median keseluruhan. Pakai median karena tidak terpengaruh outlier |
| Kelas horsepower kosong (1) | `horsepower-binned` | Dihitung dari nilai `horsepower` | Batas kelasnya mengikuti data: Low sampai 101, Medium 102 sampai 155, High 156 ke atas |
| Stroke kosong (4) | `stroke` | Diisi median (3.29) | Keempatnya mazda bermesin rotary yang memang tidak punya stroke. Barisnya tetap dipakai supaya data tidak berkurang |

Hasil setelah cleaning:

| | Sebelum | Sesudah |
|---|---|---|
| Jumlah baris | 205 | 198 |
| Jumlah kolom | 30 | 30 |
| Missing values | 17 | 0 |
| Duplikat | 4 | 0 |

Baris berkurang 7: 4 karena duplikat dan 3 karena `price` kosong.

Kolom yang berubah: `transaction_date` (150 nilai, karena format disamakan), `make` (7), `num-of-doors` (2), `body-style` (2), `drive-wheels` (2), `fuel-system` (2), `stroke` (4), `horsepower` (3), `horsepower-binned` (1).

## Data Transformation

**1. Min-Max Scaling**

Kolom: `normalized-losses`, `wheel-base`, `height`, `curb-weight`, `engine-size`, `bore`, `stroke`, `compression-ratio`, `horsepower`, `peak-rpm`, `city-mpg`, `highway-mpg`, `city-L/100km`.

Rumusnya `(x - min) / (max - min)`, jadi semua nilai berubah ke rentang 0 sampai 1. Kolom-kolom ini saya pilih karena skalanya beda jauh. Kalau tidak disamakan, kolom dengan angka besar seperti `curb-weight` bisa lebih dominan waktu modelling. Hasil scaling langsung menggantikan nilai di kolom yang sama.

Ada beberapa kolom yang sengaja tidak di-scale:
- `price`: ini target, jadi dibiarkan dalam satuan aslinya supaya gampang dibaca.
- `length` dan `width`: dari dataset aslinya sudah dinormalisasi.
- `diesel` dan `gas`: isinya sudah 0 dan 1.

**2. Ordinal Encoding**

Kolom `num-of-doors`, `num-of-cylinders`, dan `horsepower-binned` diubah ke angka, misalnya `two` jadi 2, `six` jadi 6, `Low`/`Medium`/`High` jadi 0/1/2. Kolom-kolom ini punya urutan, jadi lebih cocok dijadikan angka langsung.

**3. One-Hot Encoding**

Kolom `make`, `aspiration`, `body-style`, `drive-wheels`, `engine-location`, `engine-type`, dan `fuel-system` diubah jadi kolom-kolom 0/1, contohnya `body-style_sedan`. Kategorinya tidak punya urutan, jadi kalau diubah ke angka 1, 2, 3 model bisa salah mengira ada urutan. Dari 7 kolom ini muncul 48 kolom baru.

Setelah transformasi, ukuran data jadi 198 baris dan 71 kolom.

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
| Kolom teks | 11 | 0 (`transaction_date` sudah jadi tipe tanggal) |

Processed dataset dibuat ulang setiap kali `pipeline.py` dijalankan.
