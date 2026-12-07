import cv2
import numpy as np
import csv
import os
import time
from pathlib import Path
from config import (
    CALIBRATION_FILE,
    LEFT_VIDEO,
    RIGHT_VIDEO,
    RESULT_DIR,
    MIN_DISPARITY,
    NUM_DISPARITIES,
    BLOCK_SIZE
)


def load_calibration():

    # Menentukan lokasi file kalibrasi
    calibration_path = Path(CALIBRATION_FILE)

    # Jika path relatif, gunakan folder utama proyek
    if not calibration_path.is_absolute():
        project_dir = Path(__file__).resolve().parent.parent
        calibration_path = project_dir / calibration_path

    # Memastikan file tersedia
    if not calibration_path.exists():
        raise FileNotFoundError(
            f"""
FILE KALIBRASI TIDAK DITEMUKAN!

Lokasi yang dicari:
{calibration_path}

Silakan jalankan proses stereo calibration
terlebih dahulu untuk menghasilkan file tersebut.
"""
        )

    # Membuka file kalibrasi
    fs = cv2.FileStorage(
        str(calibration_path),
        cv2.FILE_STORAGE_READ
    )

    if not fs.isOpened():
        raise RuntimeError(
            f"Gagal membuka file kalibrasi: {calibration_path}"
        )

    try:

        params = {}

        names = [
            "K1", "D1",
            "K2", "D2",
            "R1", "R2",
            "P1", "P2",
            "Q"
        ]

        # Membaca parameter kalibrasi
        for name in names:

            node = fs.getNode(name)

            if node.empty():
                raise RuntimeError(
                    f"Parameter {name} tidak ditemukan "
                    "dalam file kalibrasi."
                )

            params[name] = node.mat()

            if params[name] is None:
                raise RuntimeError(
                    f"Parameter {name} gagal dibaca."
                )

        # Membaca parameter ekstrinsik asli jika tersedia.
        # File kalibrasi lama mungkin hanya menyimpan R1/R2/P1/P2/Q.
        for optional_name in ("R", "T"):
            optional_node = fs.getNode(optional_name)
            if not optional_node.empty():
                params[optional_name] = optional_node.mat()

        # Membaca ukuran gambar
        width_node = fs.getNode("image_width")
        height_node = fs.getNode("image_height")

        if width_node.empty() or height_node.empty():
            raise RuntimeError(
                "Ukuran gambar tidak ditemukan dalam file kalibrasi."
            )

        params["image_width"] = int(width_node.real())
        params["image_height"] = int(height_node.real())

        if params["image_width"] <= 0 or params["image_height"] <= 0:
            raise RuntimeError(
                "Ukuran gambar pada file kalibrasi tidak valid."
            )

    finally:
        fs.release()

    print("\n=== KALIBRASI BERHASIL DIMUAT ===")
    print("File:", calibration_path)
    print(
        f"Resolusi: {params['image_width']} x "
        f"{params['image_height']}"
    )

    return params


def apply_rectification_alpha(params, alpha=0.25):
    """Hitung ulang R1, R2, P1, P2, dan Q dengan alpha tertentu.

    Jika XML lama tidak menyimpan R dan T asli, keduanya direkonstruksi
    dari parameter rectification yang tersimpan (R1, R2, P1, P2).
    """

    image_size = (
        params["image_width"],
        params["image_height"]
    )

    if "R" in params and "T" in params:
        stereo_R = np.asarray(params["R"], dtype=np.float64)
        stereo_T = np.asarray(params["T"], dtype=np.float64).reshape(3, 1)
        source = "R dan T dari file kalibrasi"
    else:
        # Relasi rotasi relatif kamera sebelum rectification:
        # R = R2.T @ R1
        R1_old = np.asarray(params["R1"], dtype=np.float64)
        R2_old = np.asarray(params["R2"], dtype=np.float64)
        P1_old = np.asarray(params["P1"], dtype=np.float64)
        P2_old = np.asarray(params["P2"], dtype=np.float64)

        stereo_R = R2_old.T @ R1_old

        # Translasi pada sistem rectified didapat dari kolom ke-4 P2.
        # Tentukan apakah baseline horizontal atau vertikal.
        tx_rect = P2_old[0, 3] / P2_old[0, 0]
        ty_rect = P2_old[1, 3] / P2_old[1, 1]

        t_rect = np.zeros((3, 1), dtype=np.float64)
        if abs(tx_rect) >= abs(ty_rect):
            t_rect[0, 0] = tx_rect
        else:
            t_rect[1, 0] = ty_rect

        # Kembalikan translasi dari koordinat rectified ke kamera asli.
        stereo_T = R2_old.T @ t_rect
        source = "R/T direkonstruksi dari R1, R2, dan P2 pada XML lama"

    if not np.isfinite(stereo_R).all() or not np.isfinite(stereo_T).all():
        raise RuntimeError("Rekonstruksi parameter ekstrinsik stereo tidak valid.")

    R1, R2, P1, P2, Q, roi1, roi2 = cv2.stereoRectify(
        params["K1"],
        params["D1"],
        params["K2"],
        params["D2"],
        image_size,
        stereo_R,
        stereo_T,
        flags=cv2.CALIB_ZERO_DISPARITY,
        alpha=float(alpha)
    )

    params["R1"] = R1
    params["R2"] = R2
    params["P1"] = P1
    params["P2"] = P2
    params["Q"] = Q
    params["roi1"] = roi1
    params["roi2"] = roi2

    print("\n=== RECTIFICATION ALPHA ===")
    print(f"Alpha          : {alpha}")
    print(f"Extrinsics     : {source}")
    print(f"ROI kiri       : {roi1}")
    print(f"ROI kanan      : {roi2}")
    print(f"P2[0,3]        : {P2[0, 3]}")
    print("Parameter R1/R2/P1/P2/Q telah dihitung ulang.")

    return params


def rectify_frames(left, right, params):

    h, w = left.shape[:2]

    map_lx, map_ly = cv2.initUndistortRectifyMap(
        params["K1"],
        params["D1"],
        params["R1"],
        params["P1"],
        (w, h),
        cv2.CV_32FC1
    )

    map_rx, map_ry = cv2.initUndistortRectifyMap(
        params["K2"],
        params["D2"],
        params["R2"],
        params["P2"],
        (w, h),
        cv2.CV_32FC1
    )

    rect_l = cv2.remap(
        left,
        map_lx,
        map_ly,
        cv2.INTER_LINEAR
    )

    rect_r = cv2.remap(
        right,
        map_rx,
        map_ry,
        cv2.INTER_LINEAR
    )

    return rect_l, rect_r



def calculate_disparity(left, right, min_disp):

    gray_l = cv2.cvtColor(
        left,
        cv2.COLOR_BGR2GRAY
    )

    gray_r = cv2.cvtColor(
        right,
        cv2.COLOR_BGR2GRAY
    )

    # Memastikan jumlah disparity kelipatan 16.
    num_disp = max(
        16,
        int(NUM_DISPARITIES)
    )

    num_disp = ((num_disp + 15) // 16) * 16

    block_size = max(3, int(BLOCK_SIZE))

    if block_size % 2 == 0:
        block_size += 1

    matcher = cv2.StereoSGBM_create(
        minDisparity=int(min_disp),
        numDisparities=num_disp,
        blockSize=block_size,

        P1=8 * block_size ** 2,
        P2=32 * block_size ** 2,

        disp12MaxDiff=1,
        uniquenessRatio=10,

        speckleWindowSize=100,
        speckleRange=2,

        preFilterCap=31,

        mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
    )

    disparity = matcher.compute(
        gray_l,
        gray_r
    ).astype(np.float32) / 16.0

    return disparity



def calculate_3d(disparity, Q, min_disp):

    # OpenCV menggunakan nilai min_disp - 1
    # sebagai penanda disparity tidak valid.
    valid = (
        np.isfinite(disparity)
        & (disparity > min_disp)
    )

    disparity_clean = disparity.copy()

    disparity_clean[~valid] = min_disp - 1

    points_3d = cv2.reprojectImageTo3D(
        disparity_clean,
        Q
    )

    # Memastikan koordinat 3D valid.
    finite_mask = np.all(
        np.isfinite(points_3d),
        axis=2
    )

    positive_depth = (
        points_3d[:, :, 2] > 0
    )

    valid &= finite_mask
    valid &= positive_depth

    return points_3d, valid


def get_point_3d(points, valid, x, y, radius=6):
    h, w = valid.shape

    x = int(x)
    y = int(y)

    # Coba area kecil terlebih dahulu, lalu perluas jika perlu.
    search_radii = [radius, 10, 15, 20, 30]

    for r in search_radii:
        x1 = max(0, x - r)
        x2 = min(w, x + r + 1)

        y1 = max(0, y - r)
        y2 = min(h, y + r + 1)

        patch_points = points[y1:y2, x1:x2]
        patch_valid = valid[y1:y2, x1:x2]

        # Pastikan koordinat 3D tidak NaN atau tak hingga.
        finite_mask = np.all(
            np.isfinite(patch_points),
            axis=2
        )

        # Depth Z harus positif.
        positive_depth = patch_points[:, :, 2] > 0

        final_mask = (
            patch_valid &
            finite_mask &
            positive_depth
        )

        selected = patch_points[final_mask]

        if len(selected) >= 5:
            return np.median(selected, axis=0)

    raise ValueError(
        f"Depth tidak valid di sekitar titik ({x}, {y}), "
        f"bahkan setelah pencarian diperluas."
    )


def distance_3d(point1, point2):
    distance_mm = np.linalg.norm(point1 - point2)

    # Konversi milimeter menjadi sentimeter.
    return distance_mm / 10.0


def get_camera_distance(points, valid, roi):
    x, y, w, h = roi

    height, width = valid.shape

    # Pastikan ROI tidak melewati batas gambar.
    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(width, x + w)
    y2 = min(height, y + h)

    region = points[y1:y2, x1:x2]
    region_valid = valid[y1:y2, x1:x2]

    finite_mask = np.all(
        np.isfinite(region),
        axis=2
    )

    positive_depth = region[:, :, 2] > 0

    final_mask = (
        region_valid &
        finite_mask &
        positive_depth
    )

    selected = region[final_mask]

    if len(selected) < 10:
        raise ValueError(
            "Tidak cukup data depth valid dalam ROI. "
            "Coba pilih area objek yang lebih jelas."
        )

    z_mm = np.median(selected[:, 2])

    return z_mm / 10.0




def measure_subject(points, valid, roi):

    x, y, w, h = roi

    if w <= 0 or h <= 0:
        raise ValueError("ROI tubuh tidak valid.")

    image_h, image_w = valid.shape

    # Membatasi area ROI agar tidak keluar gambar.
    x1 = max(0, x)
    x2 = min(image_w, x + w)

    y1 = max(0, y)
    y2 = min(image_h, y + h)

    if x2 <= x1 or y2 <= y1:
        raise ValueError("ROI berada di luar gambar.")

    def get_region_point(y_start, y_end):

        # Mengutamakan bagian tengah tubuh.
        x_ranges = [
            (0.20, 0.80),
            (0.10, 0.90),
            (0.00, 1.00)
        ]

        for xs, xe in x_ranges:

            rx1 = max(
                x1,
                x + int(w * xs)
            )

            rx2 = min(
                x2,
                x + int(w * xe)
            )

            ry1 = max(
                y1,
                y + int(h * y_start)
            )

            ry2 = min(
                y2,
                y + int(h * y_end)
            )

            if rx2 <= rx1 or ry2 <= ry1:
                continue

            region = points[
                ry1:ry2,
                rx1:rx2
            ]

            region_valid = valid[
                ry1:ry2,
                rx1:rx2
            ]

            finite = np.all(
                np.isfinite(region),
                axis=2
            )

            positive = region[:, :, 2] > 0

            mask = (
                region_valid
                & finite
                & positive
            )

            selected = region[mask]

            if len(selected) >= 5:

                return np.median(
                    selected,
                    axis=0
                )

        raise ValueError(
            "Tidak cukup depth valid pada area tubuh."
        )

    # Area kepala sampai bagian atas tubuh.
    top = None

    for start, end in [
        (0.00, 0.25),
        (0.00, 0.35),
        (0.00, 0.45)
    ]:

        try:
            top = get_region_point(start, end)
            break

        except ValueError:
            continue

    if top is None:
        raise ValueError(
            "Tidak ditemukan depth valid pada bagian atas tubuh. "
            "Periksa disparity dan ROI."
        )

    # Area kaki sampai bagian bawah tubuh.
    bottom = None

    for start, end in [
        (0.75, 1.00),
        (0.65, 1.00),
        (0.55, 1.00)
    ]:

        try:
            bottom = get_region_point(start, end)
            break

        except ValueError:
            continue

    if bottom is None:
        raise ValueError(
            "Tidak ditemukan depth valid pada bagian bawah tubuh. "
            "Periksa disparity dan ROI."
        )

    # Menghitung tinggi berdasarkan sumbu vertikal 3D.
    height_cm = abs(
        top[1] - bottom[1]
    ) / 10.0

    # Menghitung jarak rata-rata tubuh dari kamera.
    distance_cm = get_camera_distance(
        points,
        valid,
        roi
    )

    return height_cm, distance_cm

def measure_bottle(points, valid, roi):
    x, y, w, h = roi

    center_y = y + h // 2
    center_x = x + w // 2

    top = get_point_3d(
        points,
        valid,
        center_x,
        y + 5
    )

    bottom = get_point_3d(
        points,
        valid,
        center_x,
        y + h - 5
    )

    left = get_point_3d(
        points,
        valid,
        x + 5,
        center_y
    )

    right = get_point_3d(
        points,
        valid,
        x + w - 5,
        center_y
    )

    height = distance_3d(top, bottom)
    diameter = distance_3d(left, right)

    distance = get_camera_distance(
        points,
        valid,
        roi
    )

    return height, diameter, distance


def create_disparity_image(disparity, min_disp):

    valid = (
        np.isfinite(disparity)
        & (disparity > min_disp)
    )

    output = np.zeros(
        disparity.shape,
        dtype=np.uint8
    )

    if np.any(valid):

        values = disparity[valid]

        low = np.percentile(values, 2)
        high = np.percentile(values, 98)

        if high > low:

            normalized = (
                (disparity - low)
                / (high - low)
                * 255
            )

            output[valid] = np.clip(
                normalized[valid],
                0,
                255
            ).astype(np.uint8)

    colored = cv2.applyColorMap(
        output,
        cv2.COLORMAP_JET
    )

    # Area tanpa disparity valid ditampilkan hitam.
    colored[~valid] = (0, 0, 0)

    return colored


def save_results(
    subject_height,
    subject_distance,
    bottle_height,
    bottle_diameter,
    bottle_distance
):

    output_file = os.path.join(
        RESULT_DIR,
        "measurement_results.csv"
    )

    with open(
        output_file,
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Measurement",
            "Result (cm)"
        ])

        writer.writerow([
            "Subject Height",
            subject_height
        ])

        writer.writerow([
            "Subject Distance",
            subject_distance
        ])

        writer.writerow([
            "Bottle Height",
            bottle_height
        ])

        writer.writerow([
            "Bottle Diameter",
            bottle_diameter
        ])

        writer.writerow([
            "Bottle Distance",
            bottle_distance
        ])

    print("\nHasil disimpan ke:", output_file)


def main():

    print("\n=== STEREO MEASUREMENT SYSTEM ===")

    params = load_calibration()

    # Menghitung ulang stereo rectification dengan alpha = 0.7.
    # Nilai ini mempertahankan lebih banyak bidang pandang dibanding alpha=0,
    # dengan kemungkinan area hitam di tepi gambar.
    params = apply_rectification_alpha(
        params,
        alpha=0.25
    )

    left_video = cv2.VideoCapture(LEFT_VIDEO)
    right_video = cv2.VideoCapture(RIGHT_VIDEO)

    if not left_video.isOpened() or not right_video.isOpened():
        raise RuntimeError(
            "Video kiri atau kanan tidak dapat dibuka."
        )

    ret_l, first_l = left_video.read()
    ret_r, first_r = right_video.read()

    if not ret_l or not ret_r:
        raise RuntimeError(
            "Video kosong atau frame pertama gagal dibaca."
        )

    if first_l.shape != first_r.shape:
        raise RuntimeError(
            "Resolusi video kiri dan kanan berbeda."
        )

    h, w = first_l.shape[:2]

    calibration_size = (
        params["image_width"],
        params["image_height"]
    )

    if (w, h) != calibration_size:
        raise RuntimeError(
            "Resolusi video berbeda dari resolusi kalibrasi. "
            "Gunakan resolusi yang sama."
        )

    rect_l, rect_r = rectify_frames(
        first_l,
        first_r,
        params
    )

    orb = cv2.ORB_create(3000)
    k1, des1 = orb.detectAndCompute(rect_l, None)
    k2, des2 = orb.detectAndCompute(rect_r, None)
    matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(des1, des2)
    matches = sorted(matches, key=lambda m: m.distance)[:200]

    dx = np.array([k1[m.queryIdx].pt[0] - k2[m.trainIdx].pt[0] for m in matches])
    dy = np.array([k1[m.queryIdx].pt[1] - k2[m.trainIdx].pt[1] for m in matches])

    print("\n=== CEK STEREO ===")
    print("LEFT_VIDEO :", LEFT_VIDEO)
    print("RIGHT_VIDEO:", RIGHT_VIDEO)
    print("P2[0,3]    :", params["P2"][0, 3])
    print("P2[1,3]    :", params["P2"][1, 3])
    print("dx 5/50/95 :", np.percentile(dx, [5, 50, 95]))
    print("median |dy|:", np.median(np.abs(dy)))
    print("MIN, NUM, BLOCK:", MIN_DISPARITY, NUM_DISPARITIES, BLOCK_SIZE)

    rectification_display = cv2.hconcat([
        rect_l.copy(),
        rect_r.copy()
    ])

    for y in range(0, h, 40):
        cv2.line(
            rectification_display,
            (0, y),
            (2 * w, y),
            (0, 255, 0),
            1
        )

    cv2.imwrite(
        os.path.join(
            RESULT_DIR,
            "rectification.jpg"
        ),
        rectification_display
    )

    
    # Menentukan arah disparity berdasarkan matriks P2.
    if params["P2"][0, 3] > 0:

        disparity_min = -NUM_DISPARITIES

    else:

        disparity_min = MIN_DISPARITY

    print("\n=== KONFIGURASI DISPARITY ===")
    print("P2[0,3]       :", params["P2"][0, 3])
    print("Min disparity :", disparity_min)
    print("Num disparity :", NUM_DISPARITIES)

    # Menghitung disparity.
    disparity = calculate_disparity(
        rect_l,
        rect_r,
        disparity_min
    )

    # Membuat visualisasi disparity.
    disparity_image = create_disparity_image(
        disparity,
        disparity_min
    )

    cv2.imwrite(
        os.path.join(
            RESULT_DIR,
            "disparity.jpg"
        ),
        disparity_image
    )

    # Mengubah disparity menjadi koordinat 3D.
    points_3d, valid = calculate_3d(
        disparity,
        params["Q"],
        disparity_min
    )



    # ==========================================
    # PEMILIHAN ROI
    # ==========================================

    print("\nPilih area seluruh tubuh manusia.")

    subject_roi = cv2.selectROI(
        "Select Subject",
        rect_l,
        False,
        False
    )

    cv2.destroyWindow("Select Subject")

    print("\nPilih area seluruh botol.")

    bottle_roi = cv2.selectROI(
        "Select Bottle",
        rect_l,
        False,
        False
    )

    cv2.destroyWindow("Select Bottle")

    # Memastikan kedua ROI sudah dipilih.
    if (
        subject_roi[2] == 0
        or subject_roi[3] == 0
        or bottle_roi[2] == 0
        or bottle_roi[3] == 0
    ):
        raise RuntimeError(
            "Area subjek atau botol belum dipilih."
        )

    # ==========================================
    # PROSES PENGUKURAN
    # ==========================================

    subject_height, subject_distance = measure_subject(
        points_3d,
        valid,
        subject_roi
    )

    bottle_height, bottle_diameter, bottle_distance = (
        measure_bottle(
            points_3d,
            valid,
            bottle_roi
        )
    )

    valid_count = np.count_nonzero(valid)
    total_count = valid.size

    valid_percentage = (
        valid_count / total_count
    ) * 100

    print("\n=== HASIL DEPTH ===")
    print("Piksel valid :", valid_count)
    print("Total piksel :", total_count)
    print(
        f"Persentase depth valid: "
        f"{valid_percentage:.2f}%"
    )

    if np.any(valid):

        valid_values = disparity[valid]

        print(
            "Disparity 5/50/95:",
            np.percentile(
                valid_values,
                [5, 50, 95]
            )
        )

        print(
            "Median depth (mm):",
            np.median(
                points_3d[:, :, 2][valid]
            )
        )


    
    # ==========================================
    # PROSES PENGUKURAN SUBJEK DAN BOTOL
    # ==========================================

    print("\n=== MEMULAI PENGUKURAN ===")

    # Mengukur tinggi dan jarak manusia
    subject_height, subject_distance = measure_subject(
        points_3d,
        valid,
        subject_roi
    )

    # Mengukur tinggi, diameter, dan jarak botol
    bottle_height, bottle_diameter, bottle_distance = (
        measure_bottle(
            points_3d,
            valid,
            bottle_roi
        )
    )

    # ==========================================
    # MENAMPILKAN HASIL
    # ==========================================

    print("\n========== HASIL PENGUKURAN ==========")

    print(
        f"Tinggi subjek : {subject_height:.2f} cm"
    )

    print(
        f"Jarak subjek  : {subject_distance:.2f} cm"
    )

    print(
        f"Tinggi botol  : {bottle_height:.2f} cm"
    )

    print(
        f"Diameter botol: {bottle_diameter:.2f} cm"
    )

    print(
        f"Jarak botol   : {bottle_distance:.2f} cm"
    )

    print("======================================")

    # Menyimpan hasil pengukuran
    save_results(
        subject_height,
        subject_distance,
        bottle_height,
        bottle_diameter,
        bottle_distance
    )

    print("\nTekan Q untuk keluar.")

    fps = 0.0

    left_video.set(
        cv2.CAP_PROP_POS_FRAMES,
        0
    )

    right_video.set(
        cv2.CAP_PROP_POS_FRAMES,
        0
    )

    while True:

        # Menghitung waktu awal pemrosesan
        start_time = time.perf_counter()

        ret_l, frame_l = left_video.read()
        ret_r, frame_r = right_video.read()

        if not ret_l or not ret_r:
            break

        rect_l, rect_r = rectify_frames(
            frame_l,
            frame_r,
            params
        )

        display = rect_l.copy()

        cv2.rectangle(
            display,
            (subject_roi[0], subject_roi[1]),
            (
                subject_roi[0] + subject_roi[2],
                subject_roi[1] + subject_roi[3]
            ),
            (0, 255, 0),
            2
        )

        cv2.rectangle(
            display,
            (bottle_roi[0], bottle_roi[1]),
            (
                bottle_roi[0] + bottle_roi[2],
                bottle_roi[1] + bottle_roi[3]
            ),
            (0, 0, 255),
            2
        )

        cv2.putText(
            display,
            f"Subject: {subject_height:.1f} cm",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.putText(
            display,
            f"Bottle: {bottle_height:.1f} cm",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2
        )

        elapsed_time = time.perf_counter() - start_time

        if elapsed_time > 0:
            current_fps = 1.0 / elapsed_time

            if fps == 0:
                fps = current_fps
            else:
                fps = (0.9 * fps) + (0.1 * current_fps)

        cv2.putText(
            display,
            f"FPS: {fps:.2f}",
            (10, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        cv2.imshow(
            "STEREO MEASUREMENT",
            display
        )

        if cv2.waitKey(25) & 0xFF == ord('q'):
            break

    left_video.release()
    right_video.release()

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

