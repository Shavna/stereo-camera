import csv
import os

from config import RESULT_DIR


def read_single_camera_results():
    """Membaca hasil pengukuran single camera."""
    file_path = os.path.join(
        RESULT_DIR, "single_camera_results.csv"
    )

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            "File single_camera_results.csv belum ada. "
            "Jalankan single_camera.py terlebih dahulu."
        )

    results = {}

    with open(file_path, "r", newline="") as file:
        reader = csv.reader(file)
        next(reader, None)

        for row in reader:
            if len(row) >= 2:
                results[row[0]] = float(row[1])

    return results


def calculate_error(predicted, actual):
    """Menghitung selisih dan persentase error."""
    difference = abs(predicted - actual)

    if actual == 0:
        percentage = 0
    else:
        percentage = (difference / abs(actual)) * 100

    return difference, percentage


def main():
    print("=== EVALUASI STEREO CAMERA VS SINGLE CAMERA ===")

    single_results = read_single_camera_results()

    measurements = [
        "Tinggi Tubuh",
        "Tinggi Botol",
        "Lebar Botol"
    ]

    evaluation_results = []

    for name in measurements:
        print(f"\n--- {name} ---")

        single_value = single_results[name]

        stereo_value = float(
            input("Hasil Stereo Camera (cm): ")
        )

        manual_value = float(
            input("Ukuran Manual (cm): ")
        )

        if manual_value <= 0:
            raise ValueError("Ukuran manual harus lebih besar dari nol.")

        single_diff, single_error = calculate_error(
            single_value, manual_value
        )

        stereo_diff, stereo_error = calculate_error(
            stereo_value, manual_value
        )

        evaluation_results.append([
            name,
            manual_value,
            stereo_value,
            stereo_diff,
            stereo_error,
            single_value,
            single_diff,
            single_error
        ])

    print("\n=== HASIL EVALUASI ===")
    print(
        f"{'Pengukuran':<18}"
        f"{'Manual':>10}"
        f"{'Stereo':>10}"
        f"{'Error S%':>12}"
        f"{'Single':>10}"
        f"{'Error 1%':>12}"
    )

    for row in evaluation_results:
        print(
            f"{row[0]:<18}"
            f"{row[1]:>10.2f}"
            f"{row[2]:>10.2f}"
            f"{row[4]:>12.2f}"
            f"{row[5]:>10.2f}"
            f"{row[7]:>12.2f}"
        )

    output_path = os.path.join(
        RESULT_DIR, "evaluation_results.csv"
    )

    with open(output_path, "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Pengukuran",
            "Manual (cm)",
            "Stereo (cm)",
            "Selisih Stereo (cm)",
            "Error Stereo (%)",
            "Single (cm)",
            "Selisih Single (cm)",
            "Error Single (%)"
        ])

        writer.writerows(evaluation_results)

    print(f"\nHasil evaluasi disimpan di: {output_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\nERROR:", error)
