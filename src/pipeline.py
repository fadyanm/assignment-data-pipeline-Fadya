from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_PATH = BASE_DIR / "data" / "raw" / "automobileEDA_dirty_training.csv"
OUTPUT_PATH = BASE_DIR / "data" / "processed" / "automobileEDA_processed.csv"

kolom_kategori = [
    "make", "aspiration", "num-of-doors", "body-style", "drive-wheels", "engine-location",
    "engine-type", "num-of-cylinders", "fuel-system", "horsepower-binned",
]

# format tanggal yang ada di kolom transaction_date
format_tanggal = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"]

# kolom numerik yang akan dinormalisasi dengan min-max
kolom_minmax = [
    "normalized-losses", "wheel-base", "height", "curb-weight", "engine-size", "bore", "stroke",
    "compression-ratio", "horsepower", "peak-rpm", "city-mpg", "highway-mpg", "city-L/100km",
]

# convert kategori yang punya urutan ke angka langsung
mapping_ordinal = {
    "num-of-doors": {"two": 2, "four": 4},
    "num-of-cylinders": {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "twelve": 12},
    "horsepower-binned": {"Low": 0, "Medium": 1, "High": 2},
}

# one-hot encoding untuk kategori tanpa urutan
kolom_onehot = ["make", "aspiration", "body-style", "drive-wheels", "engine-location", "engine-type", "fuel-system"]


def judul(teks):
    print("\n" + "=" * 60)
    print(teks)
    print("=" * 60)


def load_data(path=RAW_PATH):
    judul("1. LOAD DATA")
    df = pd.read_csv(path)
    print(f"File: {path.relative_to(BASE_DIR)}")
    print(f"Jumlah data: {df.shape[0]} baris, {df.shape[1]} kolom")
    return df


def inspect_data(df):
    judul("2. PEMERIKSAAN DATA")

    print("\n5 baris pertama:")
    with pd.option_context("display.max_columns", None, "display.width", 200):
        print(df.head())

    print(f"\nUkuran dataset: {df.shape[0]} baris, {df.shape[1]} kolom")

    print("\nNama kolom:")
    print(list(df.columns))

    print("\nTipe data:")
    print(df.dtypes)

    print("\nMissing values per kolom:")
    missing = df.isna().sum()
    print(missing[missing > 0])
    print("Total missing values:", missing.sum())

    print("\nJumlah baris duplikat:", df.duplicated().sum())

    # pakai repr agar spasi di akhir teks terlihat, misal 'dodge  '
    print("\nNilai unik kolom kategorikal:")
    for col in kolom_kategori:
        print(f"- {col}: {df[col].map(repr).value_counts().to_dict()}")

    print("\nContoh isi transaction_date:")
    print(df["transaction_date"].dropna().head(6).tolist())

    print("\nRingkasan kolom numerik:")
    print(df.describe().T[["min", "max", "mean"]].round(2))


def parse_tanggal(kolom):
    # coba satu per satu format, hasil yang berhasil digabung
    hasil = pd.to_datetime(kolom, format=format_tanggal[0], errors="coerce")
    for fmt in format_tanggal[1:]:
        hasil = hasil.combine_first(pd.to_datetime(kolom, format=fmt, errors="coerce"))
    return hasil


def isi_modus_per_grup(df, kolom, grup):
    modus = df.groupby(grup)[kolom].transform(lambda x: x.mode().iloc[0])
    return df[kolom].fillna(modus)


def clean_data(df):
    judul("3. DATA CLEANING")
    df_awal = df.copy()
    df = df.copy()

    # hapus data duplikat
    jumlah_duplikat = df.duplicated().sum()
    df = df.drop_duplicates().reset_index(drop=True)
    print(f"- Duplikat dihapus: {jumlah_duplikat} baris")

    # rapikan teks kategori (hapus spasi + huruf kecil semua)
    for col in kolom_kategori:
        df[col] = df[col].str.strip()
        if col != "horsepower-binned":  # yang ini dibiarkan Low/Medium/High
            df[col] = df[col].str.lower()
    print("- Teks kategori dirapikan (strip spasi, lowercase)")

    # data urut berdasarkan merek, jika baris sebelum dan sesudahnya sama tapi make berbeda/kosong maka diganti dengan make tetangganya
    sebelum = df["make"].shift(1)
    sesudah = df["make"].shift(-1)
    salah_make = (sebelum == sesudah) & (df["make"] != sebelum)
    print(f"- make salah/kosong: {df.loc[salah_make, 'make'].tolist()} -> {sebelum[salah_make].tolist()}")
    df.loc[salah_make, "make"] = sebelum[salah_make]

    # drive-wheels cuma ada fwd, rwd, 4wd. 'awd' dianggap salah input, diganti dengan nilai yang paling sering muncul untuk merek yang sama
    salah = ~df["drive-wheels"].isin(["fwd", "rwd", "4wd"])
    print(f"- drive-wheels tidak valid: {df.loc[salah, 'drive-wheels'].tolist()} -> diganti modus per make")
    df.loc[salah, "drive-wheels"] = np.nan
    df["drive-wheels"] = isi_modus_per_grup(df, "drive-wheels", "make")

    # fuel-system idi (indirect injection) hanya dipakai mobil diesel, jika diesel = 1 maka fuel-system harus idi
    salah_fuel = (df["diesel"] == 1) & (df["fuel-system"] != "idi")
    print(f"- fuel-system mobil diesel yang bukan idi: {df.loc[salah_fuel, 'fuel-system'].tolist()} -> idi")
    df.loc[salah_fuel, "fuel-system"] = "idi"

    # samakan format tanggal. Tanggalnya urut 1 hari per baris, jika kosong diisi dengan interpolasi
    tanggal = parse_tanggal(df["transaction_date"])
    tanggal_awal = tanggal.min()
    selisih_hari = (tanggal - tanggal_awal).dt.days.interpolate()
    df["transaction_date"] = tanggal_awal + pd.to_timedelta(selisih_hari, unit="D")
    print(f"- transaction_date diubah ke datetime, {tanggal.isna().sum()} tanggal kosong diisi interpolasi")

    # price = target, jika kosong barisnya dihapus (tidak diisi rata-rata)
    jumlah_price_kosong = df["price"].isna().sum()
    df = df.dropna(subset=["price"]).reset_index(drop=True)
    print(f"- Baris dengan price kosong dihapus: {jumlah_price_kosong} baris")

    # jumlah pintu biasanya mengikuti tipe bodi mobil
    n = df["num-of-doors"].isna().sum()
    df["num-of-doors"] = isi_modus_per_grup(df, "num-of-doors", "body-style")
    print(f"- num-of-doors kosong diisi modus per body-style: {n}")

    # horsepower diisi median dari kelas horsepower-binned yang sama
    n = df["horsepower"].isna().sum()
    median_hp = df.groupby("horsepower-binned")["horsepower"].transform("median")
    df["horsepower"] = df["horsepower"].fillna(median_hp)
    print(f"- horsepower kosong diisi median per horsepower-binned: {n}")

    # horsepower-binned kosong dihitung ulang dari horsepower batasnya mengikuti data: Low <= 101, Medium 102-155, High >= 156
    n = df["horsepower-binned"].isna().sum()
    kelas = pd.cut(df["horsepower"], [-np.inf, 101, 155, np.inf], labels=["Low", "Medium", "High"])
    df["horsepower-binned"] = df["horsepower-binned"].fillna(kelas.astype(str))
    print(f"- horsepower-binned kosong diisi dari nilai horsepower: {n}")

    # stroke kosong semuanya mazda mesin rotary, diisi median agar barisnya tidak hilang
    n = df["stroke"].isna().sum()
    df["stroke"] = df["stroke"].fillna(df["stroke"].median())
    print(f"- stroke kosong diisi median ({df['stroke'].median()}): {n}")

    print("\nHasil cleaning:")
    print(f"Jumlah baris    : {len(df_awal)} -> {len(df)}")
    print(f"Missing values  : {df_awal.isna().sum().sum()} -> {df.isna().sum().sum()}")
    print(f"Duplikat dihapus: {jumlah_duplikat}")

    # cek kolom yang isinya berubah
    pembanding = df_awal.drop_duplicates().dropna(subset=["price"]).reset_index(drop=True)
    print("Kolom yang berubah:")
    for col in df.columns:
        jumlah_berubah = (pembanding[col].astype(str) != df[col].astype(str)).sum()
        if jumlah_berubah > 0:
            print(f"  {col}: {jumlah_berubah} nilai ({pembanding[col].dtype} -> {df[col].dtype})")

    return df


def transform_data(df):
    judul("4. DATA TRANSFORMATION")
    df_awal = df.copy()
    df = df.copy()

    # min-max scaling: (x - min) / (max - min)
    for col in kolom_minmax:
        df[col] = (df[col] - df[col].min()) / (df[col].max() - df[col].min())
    print(f"- Min-Max scaling: {len(kolom_minmax)} kolom")

    for col, mapping in mapping_ordinal.items():
        df[col] = df[col].map(mapping)
    print(f"- Ordinal encoding: {list(mapping_ordinal.keys())}")

    df = pd.get_dummies(df, columns=kolom_onehot, dtype=int)
    kolom_baru = [c for c in df.columns if c not in df_awal.columns]
    print(f"- One-hot encoding: {kolom_onehot} -> {len(kolom_baru)} kolom baru")

    print("\nPerbandingan sebelum dan sesudah (3 baris pertama):")
    for col in ["horsepower", "curb-weight", "engine-size", "city-mpg", "num-of-doors", "num-of-cylinders", "horsepower-binned"]:
        print(f"  {col}: {df_awal[col].head(3).tolist()} -> {df[col].head(3).round(4).tolist()}")
    kolom_body = [c for c in df.columns if c.startswith("body-style_")]
    print(f"  body-style: {df_awal['body-style'].head(3).tolist()}")
    print(df[kolom_body].head(3).to_string())

    print(f"\nUkuran data: {df_awal.shape} -> {df.shape}")
    return df


def cek_hasil(df):
    # cek sebelum disimpan
    assert df.isna().sum().sum() == 0, "masih ada missing values"
    assert df.duplicated().sum() == 0, "masih ada data duplikat"
    assert df[kolom_minmax].min().min() >= 0 and df[kolom_minmax].max().max() <= 1, "hasil min-max di luar 0-1"
    assert df.select_dtypes(exclude=["number", "datetime"]).empty, "masih ada kolom teks"


def save_data(df, path=OUTPUT_PATH):
    judul("5. SIMPAN DATA")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Data disimpan ke {path.relative_to(BASE_DIR)} ({df.shape[0]} baris, {df.shape[1]} kolom)")


def run_pipeline():
    # Extract
    df_raw = load_data()

    # Transform
    inspect_data(df_raw)
    df_clean = clean_data(df_raw)
    df_final = transform_data(df_clean)
    cek_hasil(df_final)

    # Load
    save_data(df_final)

    judul("SELESAI")
    print(f"Raw: {df_raw.shape[0]} baris, {df_raw.shape[1]} kolom")
    print(f"Processed: {df_final.shape[0]} baris, {df_final.shape[1]} kolom")


if __name__ == "__main__":
    run_pipeline()
