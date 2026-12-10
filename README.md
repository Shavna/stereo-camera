# Pengukuran Subjek dan Objek dengan Stereo Camera

Proyek ini menggunakan Python, OpenCV, dan NumPy untuk mengukur tinggi subjek serta objek dari rekaman dua kamera. Sistem stereo menghitung korelasi antar piksel pada gambar kiri dan kanan, menghasilkan peta disparitas dan peta kedalaman, kemudian mengubah jarak piksel menjadi satuan sentimeter.

## Video Demo

Video demo project dapat dilihat di [Google Drive](https://drive.google.com/drive/folders/1v79zgE6whBEpv25xHKb3UmvoTJJkDUoT?usp=sharing).

| Pengukuran terbaru | Hasil |
|---|---:|
| Tinggi subjek stereo | 162,10 cm |
| Jarak subjek stereo | 323,88 cm |
| Tinggi botol stereo | 24,55 cm |
| Diameter botol stereo | 4,88 cm |
| Jarak botol stereo | 288,89 cm |
| Tinggi tubuh single camera | 168,92 cm |
| Tinggi botol single camera | 23,54 cm |
| Lebar botol single camera | 7,49 cm |
| Resolusi default kamera | 640 x 480 piksel |
| Format kalibrasi aktif | OpenCV XML |


## Hasil Pengukuran dan Evaluasi Terbaru

Nilai pengukuran stereo dan single camera di atas diambil dari CSV terbaru. Evaluasi membandingkan hasil stereo dan single camera dengan ukuran manual. Tabel berikut menampilkan nilai yang tercatat di `evaluation_results.csv`:

| Yang Diukur | Nilai Manual | Stereo | Selisih Stereo | Error Stereo | Single Camera | Selisih Single | Error Single |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tinggi tubuh | 166,00 cm | 162,10 cm | 3,90 cm | 2,35% | 168,92 cm | 2,92 cm | 1,76% |
| Tinggi botol | 22,00 cm | 24,50 cm | 2,50 cm | 11,36% | 23,54 cm | 1,54 cm | 7,00% |
| Lebar botol | 6,00 cm | 4,80 cm | 1,20 cm | 20,00% | 7,49 cm | 1,49 cm | 24,88% |

Nilai stereo di `evaluation_results.csv` adalah nilai yang dimasukkan saat evaluasi dijalankan, sehingga dapat berbeda dari angka presisi penuh di `measurement_results.csv` jika nilainya dibulatkan atau dimasukkan berbeda. File hasilnya berada di `results/measurement_results.csv`, `results/single_camera_results.csv`, dan `results/evaluation_results.csv`.

## Dokumentasi Tampilan

### Tampilan Pengukuran Stereo

Jendela `STEREO MEASUREMENT` menampilkan hasil pengukuran pada frame video. Kotak hijau menandai area subjek dan kotak merah menandai area botol. Teks di kiri atas menunjukkan tinggi subjek (hijau), tinggi botol (merah), serta FPS pemrosesan (sian). Pada contoh tangkapan layar, nilai sesaat yang terlihat adalah 162,1 cm untuk subjek, 24,6 cm untuk botol, dan 76,41 FPS. Angka pada jendela adalah pembacaan saat itu; hasil yang disimpan dapat berbeda karena berasal dari pemrosesan video.

![Tampilan hasil pengukuran stereo camera](documentation/stereo-cam.png)

### Peta Disparitas

Peta ini memvisualisasikan disparitas yang dihitung dari pasangan citra stereo. Warna merupakan visualisasi relatif yang dinormalisasi pada rentang disparitas valid di frame tersebut, bukan skala jarak absolut yang dapat dibandingkan antar-frame. Area hitam menandakan disparitas tidak valid.

![Contoh peta disparitas stereo](results/disparity.jpg)

### Hasil Rectification

Citra kiri dan kanan ditampilkan berdampingan. Garis horizontal hijau menjadi panduan untuk memeriksa bahwa titik objek yang sama pada kedua citra berada pada baris yang sejajar setelah rectification. Ketidakselarasan dapat mengindikasikan kalibrasi atau rectification yang perlu diperiksa.

![Contoh hasil rectification stereo](results/rectification.jpg)

Gambar disparity dan rectification dibuat oleh `src/main.py` dan disimpan sebagai `results/disparity.jpg` serta `results/rectification.jpg`.

## Tahapan Sistem

### 1. Kalibrasi Stereo

Kamera kiri dan kanan dikalibrasi menggunakan papan catur berukuran 9 x 6 kotak bagian dalam. Gambar dari kedua kamera digunakan untuk menentukan:

- Matriks intrinsik kamera kiri dan kanan.
- Koefisien distorsi lensa.
- Rotasi dan translasi antar kamera.
- Matriks rectification dan reprojection.
- Baseline stereo dalam satuan milimeter.

Gambar pasangan kalibrasi disimpan dalam:

- `calibration/images/left/`
- `calibration/images/right/`

Parameter kalibrasi aktif disimpan di `calibration/stereo_params.xml`.

### 2. Rectification dan Penyejajaran

Setelah kalibrasi, gambar kiri dan kanan direktifikasi sehingga titik yang sesuai berada pada garis horizontal yang sama. Hasilnya mengurangi kesalahan pencocokan horizontal dan mempermudah pencarian disparitas.

Program mengatur ulang rectification dengan parameter `alpha=0.25` untuk menyeimbangkan bidang pandang dan area valid gambar.

### 3. Perhitungan Disparitas dan Kedalaman

StereoSGBM pada OpenCV digunakan untuk membandingkan pola piksel pada gambar kiri dan kanan. Nilai disparitas kemudian dikonversi menjadi kedalaman dengan matriks Q dari proses rectification.

Jarak diperkirakan dengan hubungan:

```text
Z = (focal_length x baseline) / disparity
```

Semakin besar nilai disparitas, semakin dekat objek atau subjek dari kamera. Sebaliknya, semakin kecil nilai disparitas, semakin jauh posisinya.

### 4. Pengukuran Subjek dan Objek

Program utama membaca rekaman kiri dan kanan secara sinkron. Pengguna dapat menghentikan video, memilih titik awal dan akhir garis, lalu melanjutkan pemrosesan.

Fungsi pengukuran menghitung tinggi melalui koordinat tiga dimensi dari bagian atas dan bawah area yang dipilih. Nilai kedalaman median dari piksel valid dalam area tersebut digunakan untuk mengurangi pengaruh noise pada pencocokan stereo.

### 5. Evaluasi Pengukuran

Ukuran hasil stereo dibandingkan dengan ukuran manual atau ground truth. Evaluasi dihitung sebagai:

```text
Selisih = |nilai_sistem - nilai_manual|
Error persen = (selisih / nilai_manual) x 100%
```

## Struktur Folder

```text
stereo_measurement/
├── documentation/
│   └── stereo-cam.png
├── calibration/
│   ├── images/
│   │   ├── left/
│   │   └── right/
│   └── stereo_params.xml
├── results/
│   ├── measurement_results.csv
│   ├── single_camera_results.csv
│   ├── evaluation_results.csv
│   ├── disparity.jpg
│   └── rectification.jpg
├── src/
│   ├── camera_test.py
│   ├── capture_calibration.py
│   ├── calibrate_stereo.py
│   ├── record_stereo.py
│   ├── main.py
│   ├── single_camera.py
│   ├── evaluation.py
│   └── config.py
├── videos/
│   ├── left_video.avi
│   └── right_video.avi
├── requirements.txt
└── README.md
```

## Persyaratan

- Python 3.10 atau lebih baru
- OpenCV
- NumPy
- Dua webcam atau perangkat kamera stereo

Untuk Windows, jalankan terminal pada folder utama proyek.

## Instalasi

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Konfigurasi

Pengaturan kamera, resolusi, ukuran papan catur, lokasi video, lokasi kalibrasi, dan parameter stereomatching berada di `src/config.py`.

Konfigurasi penting:

```python
LEFT_CAMERA_INDEX = 1
RIGHT_CAMERA_INDEX = 2
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
CAMERA_FPS = 20
BOARD_SIZE = (9, 6)
SQUARE_SIZE_MM = 25.0
CALIBRATION_FILE = "calibration/stereo_params.xml"
```

Sesuaikan index kamera dan resolusi dengan perangkat yang digunakan. Resolusi video harus sama dengan resolusi yang tercatat pada file kalibrasi.

## Cara Menjalankan

Pastikan terminal berada pada folder utama proyek.

### 1. Uji Kamera

```powershell
python src/camera_test.py
```

Tekan `Q` untuk keluar.

### 2. Ambil Gambar Kalibrasi

```powershell
python src/capture_calibration.py
```

- Tekan `S` untuk menyimpan pasangan gambar.
- Tekan `Q` untuk keluar.
- Ambil gambar dari berbagai posisi, jarak, rotasi, dan area frame.

### 3. Jalankan Kalibrasi Stereo

```powershell
python src/calibrate_stereo.py
```

Program menghasilkan `calibration/stereo_params.xml` beserta parameter matriks kamera, rectification, dan baseline stereo.

### 4. Rekam Video Stereo

```powershell
python src/record_stereo.py
```

- Tekan `R` untuk mulai merekam.
- Tekan `S` untuk berhenti merekam.
- Tekan `Q` untuk keluar.

Video disimpan sebagai:

- `videos/left_video.avi`
- `videos/right_video.avi`

### 5. Jalankan Pengukuran

```powershell
python src/main.py
```

Fungsi utama program:

1. Memuat kalibrasi dari `calibration/stereo_params.xml`.
2. Merektifikasi dua video secara sinkron.
3. Menghitung peta disparitas dan kedalaman.
4. Mengukur subjek atau objek dari garis yang dipilih pengguna.
5. Menyimpan hasil pengukuran ke `results/measurement_results.csv`.

### 6. Evaluasi Hasil

```powershell
python src/evaluation.py
```

Masukkan hasil stereo dan ukuran manual ketika diminta. Program membandingkan hasil stereo dan single-camera terhadap ukuran manual, lalu menyimpan hasilnya ke `results/evaluation_results.csv`.

## Parameter Penting Pengukuran

Parameter pencocokan blok stereo terdapat pada `src/config.py`:

```python
MIN_DISPARITY = 0
NUM_DISPARITIES = 128
BLOCK_SIZE = 5
```

Penyesuaian dapat dilakukan untuk kondisi pencahayaan atau tekstur objek:

- `NUM_DISPARITIES` harus bernilai kelipatan 16.
- `BLOCK_SIZE` sebaiknya bernilai ganjil.
- Nilai blok lebih besar dapat mengurangi noise, tetapi juga dapat mengurangi detail.

## Faktor yang Memengaruhi Akurasi

### Jarak dari Kamera

Pada jarak yang lebih jauh, satu piksel disparitas mewakili perubahan kedalaman yang lebih besar. Akibatnya, kesalahan piksel dapat menghasilkan selisih sentimeter yang lebih besar.

### Gerakan Subjek

Perubahan posisi kaki, kepala, pakaian, atau rambut dapat menggeser batas garis pengukuran.

### Bentuk dan Posisi Objek

Objek yang miring, tertutup tangan, atau memiliki permukaan reflektif dapat mengubah panjang garis yang terdeteksi.

### Pencahayaan

Cahaya terlalu kuat, bayangan tajam, dan permukaan terlalu gelap dapat mengurangi kualitas pencocokan stereo.

## Metode Pengukuran

Program menggunakan model stereo pinhole dan matriks reprojection untuk mengubah koordinat piksel menjadi koordinat dunia 3D. Tinggi benda dihitung sebagai jarak Euclidean vertikal antara titik atas dan bawah setelah dikalibrasi.

Secara ringkas:

```text
Piksel kiri + piksel kanan
→ Disparitas
→ Kedalaman Z
→ Koordinat 3D
→ Jarak antara dua titik
→ Tinggi dalam sentimeter
```

## Troubleshooting

### Kamera Tidak Terdeteksi

Periksa index kamera pada `src/config.py`, lalu jalankan `python src/camera_test.py`.

### Kalibrasi Tidak Ditemukan

Pastikan file `calibration/stereo_params.xml` sudah ada. Jalankan ulang `python src/calibrate_stereo.py` jika belum.

### Resolusi Video Berbeda

Resolusi video dan kalibrasi harus sama. Default proyek adalah 640 x 480 piksel.

### Peta Kedalaman Banyak Noise

Coba:

- Tambah pencahayaan.
- Hindari permukaan sangat putih atau sangat reflektif.
- Gunakan objek dengan tekstur yang jelas.
- Sesuaikan `BLOCK_SIZE` dan `NUM_DISPARITIES`.

### Pengukuran Tidak Stabil

Pastikan subjek berada dalam area frame yang stabil, hindari gerakan tajam, dan ambil garis pada titik yang mudah dikenali.

## Timeline Pengerjaan

- **05 Desember 2026:** Pengujian stereo camera dan deteksi awal subjek serta objek. Pengukuran awal masih belum akurat.
- **07 Desember 2026:** Kalibrasi dan pengaturan sistem stereo diperbaiki sehingga hasil pengukuran menjadi memuaskan.
