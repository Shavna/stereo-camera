import cv2
import cv2
import os

from config import (
    LEFT_CAMERA_INDEX,
    RIGHT_CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT,
    BOARD_SIZE,
    LEFT_IMAGE_DIR,
    RIGHT_IMAGE_DIR
)


def detect_chessboard(frame):
    gray = cv2.cvtColor(
        frame, cv2.COLOR_BGR2GRAY
    )

    found, corners = cv2.findChessboardCorners(
        gray,
        BOARD_SIZE,
        cv2.CALIB_CB_ADAPTIVE_THRESH
        + cv2.CALIB_CB_NORMALIZE_IMAGE
    )

    if found:
        criteria = (
            cv2.TERM_CRITERIA_EPS
            + cv2.TERM_CRITERIA_MAX_ITER,
            30,
            0.001
        )

        corners = cv2.cornerSubPix(
            gray,
            corners,
            (11, 11),
            (-1, -1),
            criteria
        )

    return found, corners


def main():

    left_cam = cv2.VideoCapture(
        LEFT_CAMERA_INDEX,
        cv2.CAP_DSHOW
    )

    right_cam = cv2.VideoCapture(
        RIGHT_CAMERA_INDEX,
        cv2.CAP_DSHOW
    )

    if not left_cam.isOpened() or not right_cam.isOpened():
        print("ERROR: Kamera tidak dapat dibuka.")
        return

    left_cam.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        FRAME_WIDTH
    )

    left_cam.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        FRAME_HEIGHT
    )

    right_cam.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        FRAME_WIDTH
    )

    right_cam.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        FRAME_HEIGHT
    )

    count = 0

    print("\n=== CHESSBOARD CAPTURE ===")
    print("S : Simpan pasangan gambar")
    print("Q : Keluar")

    while True:

        left_cam.grab()
        right_cam.grab()

        ret_l, frame_l = left_cam.retrieve()
        ret_r, frame_r = right_cam.retrieve()

        if not ret_l or not ret_r:
            print("Gagal membaca frame.")
            break

        found_l, corners_l = detect_chessboard(frame_l)
        found_r, corners_r = detect_chessboard(frame_r)

        display_l = frame_l.copy()
        display_r = frame_r.copy()

        if found_l:
            cv2.drawChessboardCorners(
                display_l,
                BOARD_SIZE,
                corners_l,
                found_l
            )

        if found_r:
            cv2.drawChessboardCorners(
                display_r,
                BOARD_SIZE,
                corners_r,
                found_r
            )

        status = (
            "CHESSBOARD DETECTED"
            if found_l and found_r
            else "CHESSBOARD NOT DETECTED"
        )

        color = (
            (0, 255, 0)
            if found_l and found_r
            else (0, 0, 255)
        )

        cv2.putText(
            display_l,
            status,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

        combined = cv2.hconcat([
            display_l,
            display_r
        ])

        cv2.imshow(
            "Chessboard Calibration",
            combined
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord('s'):

            if found_l and found_r:

                filename = f"calib_{count:03d}.jpg"

                path_l = os.path.join(
                    LEFT_IMAGE_DIR, filename
                )

                path_r = os.path.join(
                    RIGHT_IMAGE_DIR, filename
                )

                cv2.imwrite(path_l, frame_l)
                cv2.imwrite(path_r, frame_r)

                count += 1

                print(
                    f"Pasangan gambar tersimpan: {filename}"
                )

            else:
                print(
                    "Gambar tidak disimpan. "
                    "Chessboard harus terdeteksi di kedua kamera."
                )

        elif key == ord('q'):
            break

    left_cam.release()
    right_cam.release()
    cv2.destroyAllWindows()

    print(f"\nTotal pasangan gambar: {count}")


if __name__ == "__main__":
    main()
