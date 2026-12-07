import os

LEFT_CAMERA_INDEX = 1
RIGHT_CAMERA_INDEX = 2

FRAME_WIDTH = 640
FRAME_HEIGHT = 480

CAMERA_FPS = 20

BOARD_SIZE = (9, 6)

SQUARE_SIZE_MM = 25.0

MIN_CALIBRATION_IMAGES = 10

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

CALIBRATION_DIR = os.path.join(
    BASE_DIR, "calibration"
)

LEFT_IMAGE_DIR = os.path.join(
    CALIBRATION_DIR, "images", "left"
)

RIGHT_IMAGE_DIR = os.path.join(
    CALIBRATION_DIR, "images", "right"
)

CALIBRATION_FILE = "calibration/stereo_params.xml"

VIDEO_DIR = os.path.join(
    BASE_DIR, "videos"
)

RIGHT_VIDEO = os.path.join(
    VIDEO_DIR, "left_video.avi"
)

LEFT_VIDEO = os.path.join(
    VIDEO_DIR, "right_video.avi"
)

RESULT_DIR = os.path.join(
    BASE_DIR, "results"
)

MIN_DISPARITY = 0
NUM_DISPARITIES = 128
BLOCK_SIZE = 5

for folder in [
    LEFT_IMAGE_DIR,
    RIGHT_IMAGE_DIR,
    VIDEO_DIR,
    RESULT_DIR
]:
    os.makedirs(folder, exist_ok=True)
