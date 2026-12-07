import cv2

from config import (
    LEFT_CAMERA_INDEX,
    RIGHT_CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT,
    CAMERA_FPS,
    LEFT_VIDEO,
    RIGHT_VIDEO
)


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

    for cam in [left_cam, right_cam]:

        cam.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            FRAME_WIDTH
        )

        cam.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            FRAME_HEIGHT
        )

        cam.set(
            cv2.CAP_PROP_FPS,
            CAMERA_FPS
        )

    fourcc = cv2.VideoWriter_fourcc(*"MJPG")

    left_writer = cv2.VideoWriter(
        LEFT_VIDEO,
        fourcc,
        CAMERA_FPS,
        (FRAME_WIDTH, FRAME_HEIGHT)
    )

    right_writer = cv2.VideoWriter(
        RIGHT_VIDEO,
        fourcc,
        CAMERA_FPS,
        (FRAME_WIDTH, FRAME_HEIGHT)
    )

    if not left_writer.isOpened() or not right_writer.isOpened():
        print("ERROR: VideoWriter gagal dibuka.")
        left_cam.release()
        right_cam.release()
        left_writer.release()
        right_writer.release()
        return

    print("\n=== STEREO VIDEO RECORDING ===")
    print("Tekan R untuk mulai merekam.")
    print("Tekan S untuk berhenti merekam.")
    print("Tekan Q untuk keluar.")

    recording = False

    while True:

        left_cam.grab()
        right_cam.grab()

        ret_l, frame_l = left_cam.retrieve()
        ret_r, frame_r = right_cam.retrieve()

        if not ret_l or not ret_r:
            print("Gagal membaca frame.")
            break

        frame_l = cv2.resize(
            frame_l,
            (FRAME_WIDTH, FRAME_HEIGHT)
        )

        frame_r = cv2.resize(
            frame_r,
            (FRAME_WIDTH, FRAME_HEIGHT)
        )

        display_l = frame_l.copy()
        display_r = frame_r.copy()

        status = (
            "RECORDING"
            if recording
            else "STANDBY"
        )

        color = (
            (0, 0, 255)
            if recording
            else (0, 255, 0)
        )

        cv2.putText(
            display_l,
            status,
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2
        )

        combined = cv2.hconcat([
            display_l,
            display_r
        ])

        cv2.imshow(
            "STEREO VIDEO RECORDING",
            combined
        )

        if recording:
            left_writer.write(frame_l)
            right_writer.write(frame_r)

        key = cv2.waitKey(1) & 0xFF

        if key == ord('r'):
            recording = True
            print("Perekaman dimulai.")

        elif key == ord('s'):
            recording = False
            print("Perekaman dihentikan.")

        elif key == ord('q'):
            break

    left_cam.release()
    right_cam.release()

    left_writer.release()
    right_writer.release()

    cv2.destroyAllWindows()

    print("\nPerekaman selesai.")
    print("Video kiri:", LEFT_VIDEO)
    print("Video kanan:", RIGHT_VIDEO)


if __name__ == "__main__":
    main()
