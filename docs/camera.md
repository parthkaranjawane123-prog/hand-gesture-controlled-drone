# `camera.py`

Provides non-blocking webcam capture and locates the MediaPipe Hand Landmarker model file.

## Classes & Functions

### `CameraStream(src, width, height, use_mjpg)`
Wraps `cv2.VideoCapture` in a daemon background thread so the main vision loop always receives the newest captured frame instead of blocking on camera I/O.

- `read() -> tuple[bool, np.ndarray | None]`: Returns `(ret, frame_copy)` under a thread lock.
- `release() -> None`: Stops the capture thread and releases the camera device cleanly.

### `resolve_hand_model_path() -> str`
Searches the project directory and current working directory for:
1. `hand_landmarker_full.task`
2. `hand_landmarker.task`

Raises `FileNotFoundError` if neither file exists.

## Configuration Keys Used

- `CAMERA_INDEX`
- `CAMERA_WIDTH`
- `CAMERA_HEIGHT`
- `CAMERA_USE_MJPG`
