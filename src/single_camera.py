
import cv2
import numpy as np
import csv
import os

from config import CALIBRATION_FILE, LEFT_VIDEO, RESULT_DIR


def load_camera_parameters():
    """Memuat parameter intrinsik kamera kiri."""
    fs = cv2.FileStorage(CALIBRATION_FILE, cv2.FILE_STORAGE_READ)

    if not fs.isOpened():
        raise FileNotFoundError(
            f"File kalibrasi tidak ditemukan: {CALIBRATION_FILE}"
        )

    K1 = fs.getNode("K1").mat()
    D1 = fs.getNode("D1").mat()

    fs.release()

    if K1 is None or D1 is None:
        raise ValueError("Parameter K1 atau D1 tidak ditemukan.")

    return K1, D1


def estimate_size(pixel_size, distance_cm, focal_length):
    """Menghitung ukuran objek menggunakan model pinhole camera."""
    return (pixel_size * distance_cm) / focal_length


def select_region(frame, title):
    """Memilih area objek pada frame."""
    roi = cv2.selectROI(title, frame, False, False)
    cv2.destroyWindow(title)

    x, y, width, height = roi

    if width == 0 or height == 0:
        raise ValueError(f"Area {title} belum dipilih.")

    return int(x), int(y), int(width), int(height)


def main():
    print("=== SINGLE CAMERA MEASUREMENT ===")

    os.makedirs(RESULT_DIR, exist_ok=True)

    K1, D1 = load_camera_parameters()

    fx = float(K1[0, 0])
    fy = float(K1[1, 1])

    cap = cv2.VideoCapture(LEFT_VIDEO)

    if not cap.isOpened():
        raise RuntimeError("Video kamera kiri gagal dibuka.")

    ret, frame = cap.read()
    cap.release()

    if not ret or frame is None:
        raise RuntimeError("Frame video gagal dibaca.")

    frame = cv2.undistort(frame, K1, D1)

    print("\nPilih area tubuh dan botol pada frame.")
    print("Usahakan seluruh bagian objek terlihat.")

    subject_roi = select_region(frame, "Pilih Area Tubuh")

    bottle_roi = select_region(frame, "Pilih Area Botol")

    subject_distance = float(
        input("\nJarak kamera ke tubuh (cm): ")
    )

    bottle_distance = float(
        input("Jarak kamera ke botol (cm): ")
    )

    if subject_distance <= 0 or bottle_distance <= 0:
        raise ValueError("Jarak harus lebih besar dari nol.")

    _, _, subject_width_px, subject_height_px = subject_roi
    _, _, bottle_width_px, bottle_height_px = bottle_roi

    subject_height_cm = estimate_size(
        subject_height_px, subject_distance, fy
    )

    bottle_height_cm = estimate_size(
        bottle_height_px, bottle_distance, fy
    )

    bottle_width_cm = estimate_size(
        bottle_width_px, bottle_distance, fx
    )

    results = [
        ["Pengukuran", "Hasil (cm)"],
        ["Tinggi Tubuh", subject_height_cm],
        ["Tinggi Botol", bottle_height_cm],
        ["Lebar Botol", bottle_width_cm]
    ]

    print("\n=== HASIL SINGLE CAMERA ===")
    print(f"Tinggi tubuh : {subject_height_cm:.2f} cm")
    print(f"Tinggi botol : {bottle_height_cm:.2f} cm")
    print(f"Lebar botol  : {bottle_width_cm:.2f} cm")

    output_path = os.path.join(
        RESULT_DIR, "single_camera_results.csv"
    )

    with open(output_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerows(results)

    print(f"\nHasil disimpan di: {output_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\nERROR:", error)
