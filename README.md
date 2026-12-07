
# Stereo Camera Measurement

## Deskripsi
Program pengukuran tinggi manusia dan dimensi objek
menggunakan stereo camera dengan OpenCV dan NumPy.

## Teknologi
- Python
- OpenCV
- NumPy

## Fitur
1. Stereo camera calibration
2. Stereo rectification
3. Disparity calculation
4. Depth estimation
5. Subject height measurement
6. Object dimension measurement
7. Measurement error evaluation

## Struktur Program
- camera_test.py: pengujian kamera
- capture_calibration.py: pengambilan gambar chessboard
- calibrate_stereo.py: kalibrasi stereo
- record_stereo.py: perekaman video
- main.py: pengukuran subjek dan objek

## Instalasi

```bash
python -m venv .venv
```

Aktifkan environment, kemudian:

```bash
python -m pip install -r requirements.txt
```

## Urutan Penggunaan

1. Uji kamera.
2. Ambil gambar chessboard.
3. Lakukan stereo calibration.
4. Rekam video stereo.
5. Jalankan program pengukuran.

## Metode
Stereo vision menggunakan disparity dan triangulasi
untuk memperoleh koordinat tiga dimensi.

## Evaluasi
Hasil pengukuran dibandingkan dengan pengukuran manual.
