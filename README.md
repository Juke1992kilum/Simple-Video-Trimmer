# Video Trimmer

A modern desktop video trimming application built with **Python**, **PyQt6**, and **FFmpeg**.

Trim videos visually using an interactive timeline with thumbnail previews, playback controls, zooming, and precise trim handles. Export the selected portion as a new video with a single click.

![Application Screenshot](screenshot.png)

## Features

* Open MP4, MOV, AVI, MKV, and other common video formats
* Interactive trimming timeline
* Automatic thumbnail generation
* Zoomable and pannable timeline
* Live video preview
* Loop playback within the selected trim region
* Click-to-seek playback
* Export trimmed videos using FFmpeg
* Modern dark-themed interface

## Supported Platforms

* ✅ Windows
* ✅ Linux
* ✅ macOS

## Requirements

* Python 3.10 or newer (recommended)

### Python Dependencies

Install using:

```bash
pip install -r requirements.txt
```

or

```bash
pip install PyQt6
```

### requirements.txt

```text
PyQt6
```

## FFmpeg (Required)

This application relies on:

* **FFmpeg** – video processing and exporting
* **FFprobe** – reading video duration and metadata

Both programs must be installed and available in your system `PATH`.

### Windows

Install with Winget:

```powershell
winget install Gyan.FFmpeg
```

or download from:

https://ffmpeg.org/download.html

### Ubuntu / Debian

```bash
sudo apt install ffmpeg
```

### Arch Linux

```bash
sudo pacman -S ffmpeg
```

### Fedora

```bash
sudo dnf install ffmpeg
```

## Installation

### Windows

Clone the repository:

```powershell
git clone https://github.com/USERNAME/REPOSITORY.git
cd REPOSITORY
```

(Optional) Create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Install FFmpeg if it is not already installed.

Run the application:

```powershell
python main.py
```

---

### Linux / macOS

Clone the repository:

```bash
git clone https://github.com/USERNAME/REPOSITORY.git
cd REPOSITORY
```

(Optional) Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install FFmpeg using your package manager.

Run the application:

```bash
python main.py
```

## Usage

1. Launch the application.
2. Click **Upload** and select a video.
3. Wait for thumbnail generation to complete.
4. Adjust the start and end trim handles.
5. Use the play button to preview the selected region.
6. Zoom with the mouse wheel for finer control.
7. Hold **Shift** (or use the middle mouse button) to pan the timeline.
8. Click **Export** to save the trimmed video.

## Supported Formats

### Input

* MP4
* MOV
* AVI
* MKV

Additional formats supported by your FFmpeg installation may also work.

### Output

The exported video keeps the same file extension as the original video.

Video is encoded using:

* H.264 (`libx264`)
* AAC audio

## Project Structure

```text
.
├── main.py
├── requirements.txt
└── assets/
```

## Notes

* Thumbnail images are generated automatically in your system's temporary directory and are removed before generating a new set.
* The application uses FFprobe to read video metadata and FFmpeg for thumbnail generation and exporting.
* Playback is automatically looped inside the selected trim region to make previewing edits easier.
* Timeline zooming and panning allow for more precise trimming on longer videos.

## License

This project is open source. Feel free to modify and distribute it under the terms of the license included with this repository.

## Disclaimer

This application is intended for personal and professional video editing. Users are responsible for ensuring they have the rights to edit and distribute any media they process.
