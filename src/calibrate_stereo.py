
import cv2
import numpy as np
import glob
import os
from pathlib import Path

from config import (
    BOARD_SIZE,
    SQUARE_SIZE_MM,
    MIN_CALIBRATION_IMAGES,
    LEFT_IMAGE_DIR,
    RIGHT_IMAGE_DIR,
    CALIBRATION_FILE
)


# Mengambil folder utama proyek
PROJECT_DIR = Path(__file__).resolve().parent.parent


def get_project_path(path):

    path = Path(path)

    if path.is_absolute():
        return path

    return PROJECT_DIR / path


def main():

    print("\n=== STEREO CALIBRATION ===")

    # Menentukan lokasi folder gambar
    left_dir = get_project_path(LEFT_IMAGE_DIR)
    right_dir = get_project_path(RIGHT_IMAGE_DIR)

    calibration_path = get_project_path(CALIBRATION_FILE)

    print("\nFolder gambar kiri:", left_dir)
    print("Folder gambar kanan:", right_dir)
    print("File hasil kalibrasi:", calibration_path)

    # Memeriksa folder gambar
    if not left_dir.exists() or not right_dir.exists():
        print("\nERROR: Folder gambar kalibrasi tidak ditemukan.")
        return

    # Membaca daftar gambar
    files_l = sorted(glob.glob(str(left_dir / "*.jpg")))
    files_r = sorted(glob.glob(str(right_dir / "*.jpg")))

    print("\nJumlah gambar kiri:", len(files_l))
    print("Jumlah gambar kanan:", len(files_r))

    if len(files_l) != len(files_r):
        print("\nERROR: Jumlah pasangan gambar berbeda.")
        return

    if len(files_l) < MIN_CALIBRATION_IMAGES:
        print("\nERROR: Jumlah gambar kalibrasi belum cukup.")
        return

    # Membentuk koordinat objek chessboard
    objp = np.zeros(
        (BOARD_SIZE[0] * BOARD_SIZE[1], 3),
        np.float32
    )

    objp[:, :2] = np.mgrid[
        0:BOARD_SIZE[0],
        0:BOARD_SIZE[1]
    ].T.reshape(-1, 2)

    objp *= SQUARE_SIZE_MM

    object_points = []
    image_points_l = []
    image_points_r = []

    image_size = None

    criteria = (
        cv2.TERM_CRITERIA_EPS
        + cv2.TERM_CRITERIA_MAX_ITER,
        30,
        0.001
    )

    print("\n=== DETEKSI CHESSBOARD ===")

    # Memproses setiap pasangan gambar
    for file_l, file_r in zip(files_l, files_r):

        img_l = cv2.imread(file_l)
        img_r = cv2.imread(file_r)

        if img_l is None or img_r is None:
            print(
                "Gambar gagal dibaca:",
                os.path.basename(file_l)
            )
            continue

        if img_l.shape != img_r.shape:
            print(
                "Ukuran gambar berbeda:",
                os.path.basename(file_l)
            )
            continue

        gray_l = cv2.cvtColor(
            img_l,
            cv2.COLOR_BGR2GRAY
        )

        gray_r = cv2.cvtColor(
            img_r,
            cv2.COLOR_BGR2GRAY
        )

        found_l, corners_l = cv2.findChessboardCorners(
            gray_l,
            BOARD_SIZE
        )

        found_r, corners_r = cv2.findChessboardCorners(
            gray_r,
            BOARD_SIZE
        )

        if found_l and found_r:

            corners_l = cv2.cornerSubPix(
                gray_l,
                corners_l,
                (11, 11),
                (-1, -1),
                criteria
            )

            corners_r = cv2.cornerSubPix(
                gray_r,
                corners_r,
                (11, 11),
                (-1, -1),
                criteria
            )

            object_points.append(objp.copy())

            image_points_l.append(corners_l)
            image_points_r.append(corners_r)

            image_size = (
                gray_l.shape[1],
                gray_l.shape[0]
            )

            print(
                "[VALID]",
                os.path.basename(file_l)
            )

        else:

            print(
                "[TIDAK VALID]",
                os.path.basename(file_l)
            )

    # Memastikan jumlah pasangan valid mencukupi
    valid_count = len(object_points)

    print("\nJumlah pasangan valid:", valid_count)

    if valid_count < MIN_CALIBRATION_IMAGES:
        print(
            "\nERROR: Jumlah pasangan chessboard valid "
            "masih kurang."
        )
        print(
            "Minimum yang dibutuhkan:",
            MIN_CALIBRATION_IMAGES
        )
        return

    print("\n=== KALIBRASI KAMERA KIRI ===")

    rms_l, K1, D1, _, _ = cv2.calibrateCamera(
        object_points,
        image_points_l,
        image_size,
        None,
        None
    )

    print("RMS kiri:", rms_l)

    print("\n=== KALIBRASI KAMERA KANAN ===")

    rms_r, K2, D2, _, _ = cv2.calibrateCamera(
        object_points,
        image_points_r,
        image_size,
        None,
        None
    )

    print("RMS kanan:", rms_r)

    print("\n=== STEREO CALIBRATION ===")

    stereo_criteria = (
        cv2.TERM_CRITERIA_EPS
        + cv2.TERM_CRITERIA_MAX_ITER,
        100,
        1e-5
    )

    (
        rms_stereo,
        K1, D1,
        K2, D2,
        R, T, E, F
    ) = cv2.stereoCalibrate(
        object_points,
        image_points_l,
        image_points_r,
        K1,
        D1,
        K2,
        D2,
        image_size,
        criteria=stereo_criteria,
        flags=cv2.CALIB_FIX_INTRINSIC
    )

    print("Stereo RMS:", rms_stereo)

    print("\nTranslation Vector:")
    print(T)

    baseline = float(np.linalg.norm(T))

    print("\nBaseline:", baseline, "mm")

    print("\n=== STEREO RECTIFICATION ===")

    R1, R2, P1, P2, Q, roi1, roi2 = (
        cv2.stereoRectify(
            K1,
            D1,
            K2,
            D2,
            image_size,
            R,
            T,
            flags=cv2.CALIB_ZERO_DISPARITY,
            alpha=0
        )
    )

    # Membuat folder penyimpanan jika belum ada
    calibration_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\n=== MENYIMPAN PARAMETER ===")

    fs = cv2.FileStorage(
        str(calibration_path),
        cv2.FILE_STORAGE_WRITE
    )

    if not fs.isOpened():
        print("\nERROR: FileStorage gagal dibuka.")
        return

    try:

        parameters = {
            "K1": K1,
            "D1": D1,
            "K2": K2,
            "D2": D2,
            "R": R,
            "T": T,
            "E": E,
            "F": F,
            "R1": R1,
            "R2": R2,
            "P1": P1,
            "P2": P2,
            "Q": Q
        }

        for name, value in parameters.items():

            fs.write(name, value)

        fs.write(
            "image_width",
            int(image_size[0])
        )

        fs.write(
            "image_height",
            int(image_size[1])
        )

        fs.write(
            "baseline_mm",
            baseline
        )

        fs.write("rms_left", float(rms_l))
        fs.write("rms_right", float(rms_r))
        fs.write("rms_stereo", float(rms_stereo))

        fs.write("valid_images", int(valid_count))

    finally:

        fs.release()

    # Memastikan file berhasil dibuat
    if not calibration_path.exists():
        print("\nERROR: File kalibrasi gagal disimpan.")
        return

    if calibration_path.stat().st_size == 0:
        print("\nERROR: File kalibrasi kosong.")
        return

    print("\n================================")
    print("STEREO CALIBRATION BERHASIL!")
    print("================================")

    print("\nFile tersimpan:")
    print(calibration_path)

    print("\nJumlah pasangan valid:", valid_count)
    print("Resolusi:", image_size)
    print("Baseline:", baseline, "mm")
    print("Stereo RMS:", rms_stereo)

    print("\nSilakan jalankan src/main.py")


if __name__ == "__main__":
    main()
