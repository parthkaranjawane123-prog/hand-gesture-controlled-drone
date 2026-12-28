# `main.py`

Application entrypoint that wires together MediaPipe hand tracking, background worker threads, pre-flight calibration, and the real-time OpenCV HUD loop.

## Execution Flow

1. **Model & Stabilizers**: Resolves the MediaPipe `.task` file via `camera.resolve_hand_model_path()`, initializes `HandLandmarker` in `VIDEO` mode (up to 2 hands), and creates three `GestureStabilizer` instances (left, right, command).
2. **Background Threads**: Starts `drone_thread` and `keyboard_thread` as daemon threads.
3. **Camera Stream**: Opens `CameraStream` and creates the resizable `Drone Control UI` window.
4. **Pre-Flight Setup Gate**: Blocks flight commands until both hands are held steady inside `SETUP_LEFT_ZONE` and `SETUP_RIGHT_ZONE` for `SETUP_HOLD_DURATION` seconds, then averages and locks the neutral hand centers into `shared`.
5. **Main Loop**:
   - Flips the frame horizontally and runs MediaPipe inference.
   - Calls `assign_hands()` to track Left and Right hands consistently.
   - Classifies and stabilizes gestures, publishing them to `shared`.
   - Draws hand vectors, top status bar, prioritized alert banner, left/right telemetry panels, and footer legend.
   - Exits when `q` is pressed.
6. **Shutdown (`finally`)**: Releases the camera, destroys OpenCV windows, and sets `shared["running"] = False` so worker threads shut down cleanly.
