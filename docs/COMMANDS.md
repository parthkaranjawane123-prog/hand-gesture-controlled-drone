# Command Reference

Complete list of commands for setting up, running, maintaining, and pushing the Hand Gesture Controlled Drone project.

---

## 1. Environment Setup

### Check Python Version
```bash
python --version
```

### Create Virtual Environment
```bash
python -m venv venv
```

### Activate Virtual Environment
- **Windows (PowerShell)**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Windows (CMD)**
  ```cmd
  .\venv\Scripts\activate.bat
  ```
- **macOS / Linux**
  ```bash
  source venv/bin/activate
  ```

### Deactivate Virtual Environment
```bash
deactivate
```

---

## 2. Install Dependencies

### Install All Packages
```bash
pip install -r requirements.txt
```

### Upgrade Pip (Optional)
```bash
python -m pip install --upgrade pip
```

---

## 3. Running the Application

1. Power on the drone and place it on a flat, level surface.
2. Connect your computer to the drone's Wi-Fi network.
3. Launch the application:
   ```bash
   python main.py
   ```
4. Press `q` inside the HUD window to quit safely (auto-lands and disarms if armed).

---

## 4. Verification & Checks

### Check Syntax of All Python Modules
```bash
python -m py_compile config.py state.py camera.py gestures.py keyboard_control.py flight_logger.py drone_controller.py hud_ui.py main.py
```

### Verify Installed Packages
```bash
pip list
```

---

## 5. Git & GitHub Workflow

### Initialize a Clean Local Repository
```bash
git init -b main
```

### Check Repository Status
```bash
git status
```

### Stage & Commit Changes
```bash
git add .
git commit -m "Refactor into modular architecture with per-file documentation"
```

### Push to GitHub
```bash
git remote add origin https://github.com/<username>/hand-gesture-controlled-drone.git
git push -u origin main
```

### Pull Latest Changes
```bash
git pull origin main
```

### View Commit History
```bash
git log --oneline -n 10
```

---

## 6. Maintenance

### Remove Python Bytecode Cache
- **Windows (PowerShell)**
  ```powershell
  Remove-Item -Recurse -Force __pycache__ -ErrorAction SilentlyContinue
  ```
- **macOS / Linux**
  ```bash
  rm -rf __pycache__
  ```

### Clean Old Flight Logs
- **Windows (PowerShell)**
  ```powershell
  Remove-Item flight_log_*.txt -ErrorAction SilentlyContinue
  ```
- **macOS / Linux**
  ```bash
  rm -f flight_log_*.txt
  ```
