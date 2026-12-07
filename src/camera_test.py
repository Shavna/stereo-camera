
import cv2
import numpy as np

def scan_cameras(max_index=6):
    available = []

    print("\nMencari kamera yang tersedia...")

    for index in range(max_index):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)

        if cap.isOpened():
            ret, frame = cap.read()

            if ret and frame is not None:
                available.append(index)
                print(f"Kamera ditemukan pada index: {index}")

        cap.release()

    return available


def main():
    print("=== STEREO CAMERA TEST ===")

    cameras = scan_cameras()

    if len(cameras) < 2:
        print("\nERROR: Belum ditemukan dua kamera yang aktif.")
        print("Periksa koneksi USB dan izin akses kamera.")
        return

    print("\nDaftar index kamera:", cameras)

    left_index = int(input("Masukkan index kamera KIRI: "))
    right_index = int(input("Masukkan index kamera KANAN: "))

    if left_index == right_index:
        print("ERROR: Index kamera kiri dan kanan harus berbeda.")
        return

    if left_index not in cameras or right_index not in cameras:
        print("ERROR: Index kamera tidak ditemukan.")
        return

    left_cam = cv2.VideoCapture(left_index, cv2.CAP_DSHOW)
    right_cam = cv2.VideoCapture(right_index, cv2.CAP_DSHOW)

    if not left_cam.isOpened() or not right_cam.isOpened():
        print("ERROR: Gagal membuka kedua kamera.")
        left_cam.release()
        right_cam.release()
        return

    width = 640
    height = 480

    left_cam.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    left_cam.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    right_cam.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    right_cam.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    print("\nKedua kamera berhasil dibuka.")
    print("Tekan Q untuk keluar.")

    while True:
        ret_left, frame_left = left_cam.read()
        ret_right, frame_right = right_cam.read()

        if not ret_left or not ret_right:
            print("ERROR: Frame salah satu kamera gagal dibaca.")
            break

        frame_left = cv2.resize(frame_left, (640, 480))
        frame_right = cv2.resize(frame_right, (640, 480))

        cv2.putText(
            frame_left, "LEFT CAMERA",
            (20, 35), cv2.FONT_HERSHEY_SIMPLEX,
            0.8, (0, 255, 0), 2
        )

        cv2.putText(
            frame_right, "RIGHT CAMERA",
            (20, 35), cv2.FONT_HERSHEY_SIMPLEX,
            0.8, (0, 255, 0), 2
        )

        stereo_frame = np.hstack((frame_left, frame_right))

        cv2.imshow("STEREO CAMERA TEST", stereo_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    left_cam.release()
    right_cam.release()
    cv2.destroyAllWindows()

    print("Pengujian kamera selesai.")


if __name__ == "__main__":
    main()
