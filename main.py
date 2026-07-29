import sys
import subprocess
import tempfile
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QPainter, QColor, QPixmap, QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QStyle,
)

from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget


# =========================================================
# THUMBNAIL WORKER
# =========================================================
class ThumbnailWorker(QThread):
    status = pyqtSignal(str)
    finished = pyqtSignal(list)

    def __init__(self, video_path):
        super().__init__()
        self.video_path = video_path

    def run(self):
        tmp_dir = Path(tempfile.gettempdir()) / "video_trimmer_thumbs"
        tmp_dir.mkdir(exist_ok=True)

        for f in tmp_dir.glob("*.jpg"):
            try:
                f.unlink()
            except:
                pass

        self.status.emit("Loading video...")

        try:
            duration = float(subprocess.check_output([
                "ffprobe",
                "-v", "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                self.video_path
            ]).decode().strip())
        except:
            self.finished.emit([])
            return

        self.status.emit("Generating thumbnails...")

        timestamps = [duration * i / 9 for i in range(10)]
        thumbs = []

        for i, t in enumerate(timestamps):
            out_file = tmp_dir / f"thumb_{i:02d}.jpg"

            subprocess.run([
                "ffmpeg",
                "-y",
                "-ss", str(t),
                "-i", self.video_path,
                "-frames:v", "1",
                str(out_file)
            ], capture_output=True)

            pix = QPixmap(str(out_file))
            if not pix.isNull():
                thumbs.append(pix)

        self.finished.emit(thumbs)


# =========================================================
# TIMELINE
# =========================================================
class RangeSlider(QWidget):
    previewRequested = pyqtSignal(int)
    seekRequested = pyqtSignal(int)

    def __init__(self):
        super().__init__()

        self.min_value = 0
        self.max_value = 100

        self.start_value = 0
        self.end_value = 100
        self.playhead_value = 0

        self.thumbnails = []

        self.zoom = 1.0
        self.scroll_x = 0

        self.dragging_start = False
        self.dragging_end = False
        self.dragging_playhead = False
        self.dragging_pan = False

        self.last_mouse_x = 0

        self.setMinimumHeight(120)

    # -------------------------
    # API
    # -------------------------
    def setRange(self, minimum, maximum):
        self.min_value = minimum
        self.max_value = maximum

        self.start_value = minimum
        self.end_value = maximum
        self.playhead_value = minimum

        self.scroll_x = 0
        self.zoom = 1.0
        self.update()

    def set_thumbnails(self, thumbs):
        self.thumbnails = thumbs or []
        self.update()

    # -------------------------
    # ZOOM
    # -------------------------
    def wheelEvent(self, event):
        mouse_x = event.position().x()
        old_zoom = self.zoom

        if event.angleDelta().y() > 0:
            self.zoom *= 1.12
        else:
            self.zoom /= 1.12

        self.zoom = max(0.6, min(5.0, self.zoom))

        base = self.width() - 20
        old_w = base * old_zoom
        new_w = base * self.zoom

        if old_w > 0:
            ratio = (mouse_x + self.scroll_x) / old_w
            self.scroll_x = int(ratio * new_w - mouse_x)

        self.scroll_x = max(0, self.scroll_x)
        self.update()

    # -------------------------
    # INPUT (UPDATED CLICK SEEK)
    # -------------------------
    def mousePressEvent(self, event):
        x = event.position().x()
        self.last_mouse_x = x

        # middle/shift pan
        if event.button() == Qt.MouseButton.MiddleButton or event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.dragging_pan = True
            return

        start_x = self.valueToPos(self.start_value)
        end_x = self.valueToPos(self.end_value)

        # NEW: click inside trim region -> seek immediately
        if start_x <= x <= end_x:
            value = self.posToValue(x)
            self.playhead_value = value
            self.seekRequested.emit(value)
            self.dragging_playhead = True
            return

        play_x = self.valueToPos(self.playhead_value)

        if abs(x - start_x) < 10:
            self.dragging_start = True
        elif abs(x - end_x) < 10:
            self.dragging_end = True
        elif abs(x - play_x) < 10:
            self.dragging_playhead = True

    def mouseMoveEvent(self, event):
        x = event.position().x()

        if self.dragging_pan:
            dx = x - self.last_mouse_x
            self.scroll_x = max(0, self.scroll_x - dx)
            self.last_mouse_x = x
            self.update()
            return

        value = self.posToValue(x)

        if self.dragging_start:
            self.start_value = min(value, self.end_value - 100)
            self.previewRequested.emit(self.start_value)

        elif self.dragging_end:
            self.end_value = max(value, self.start_value + 100)
            self.previewRequested.emit(self.end_value)

        elif self.dragging_playhead:
            self.playhead_value = max(self.start_value, min(value, self.end_value))
            self.seekRequested.emit(self.playhead_value)

        self.update()

    def mouseReleaseEvent(self, event):
        self.dragging_start = False
        self.dragging_end = False
        self.dragging_playhead = False
        self.dragging_pan = False

    # -------------------------
    # MAPPING
    # -------------------------
    def valueToPos(self, value):
        base = self.width() - 20
        content = base * self.zoom

        ratio = (value - self.min_value) / max(1, self.max_value - self.min_value)
        return int(10 + ratio * content - self.scroll_x)

    def posToValue(self, pos):
        base = self.width() - 20
        content = base * self.zoom

        ratio = (pos + self.scroll_x - 10) / max(1, content)
        ratio = max(0, min(1, ratio))

        return int(self.min_value + ratio * (self.max_value - self.min_value))

    # -------------------------
    # DRAW (UNCHANGED)
    # -------------------------
    def paintEvent(self, event):
        painter = QPainter(self)

        start_x = self.valueToPos(self.start_value)
        end_x = self.valueToPos(self.end_value)
        play_x = self.valueToPos(self.playhead_value)

        painter.fillRect(0, 25, self.width(), 75, QColor("#1C1C1C"))

        painter.setPen(QColor("#888888"))
        painter.setFont(QFont("Arial", 7))

        duration_sec = (self.max_value - self.min_value) / 1000
        step = max(1, int(duration_sec / 10))

        for s in range(0, int(duration_sec) + 1, step):
            x = self.valueToPos(s * 1000)
            painter.drawLine(x, 25, x, 35)
            painter.drawText(x + 2, 20, f"{s}s")

        if self.thumbnails:
            duration = self.max_value - self.min_value
            step = duration / max(1, len(self.thumbnails))

            painter.setClipRect(0, 25, self.width(), 90)

            for i, thumb in enumerate(self.thumbnails):
                if thumb.isNull():
                    continue

                t = self.min_value + i * step
                x = self.valueToPos(t)

                scaled = thumb.scaled(
                    140, 70,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation
                )

                painter.drawPixmap(x, 35, scaled)

            painter.setClipping(False)

        painter.fillRect(start_x, 35, end_x - start_x, 70, QColor(58, 123, 255, 120))
        painter.fillRect(start_x - 3, 35, 6, 70, QColor("#EAEAEA"))
        painter.fillRect(end_x - 3, 35, 6, 70, QColor("#EAEAEA"))

        painter.setPen(QColor("#FFFFFF"))
        painter.drawLine(play_x, 25, play_x, 105)


# =========================================================
# MAIN APP
# =========================================================
class VideoTrimmer(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Video Trimmer")
        self.resize(1100, 750)

        self.video_path = None

        self.player = QMediaPlayer()
        self.audio = QAudioOutput()
        self.player.setAudioOutput(self.audio)

        self.video_widget = QVideoWidget()
        self.player.setVideoOutput(self.video_widget)

        # MUTED BABY BLUE BUTTONS
        self.open_btn = QPushButton("Upload")
        self.export_btn = QPushButton("Export")

        self.open_btn.setStyleSheet("background:#6FA8DC; color:white;")
        self.export_btn.setStyleSheet("background:#6FA8DC; color:white;")

        self.play_btn = QPushButton()
        self.play_btn.setFixedWidth(40)
        self.play_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))

        self.status = QLabel("Ready")

        self.timeline = RangeSlider()

        layout = QVBoxLayout()
        layout.addWidget(self.video_widget, stretch=10)

        row = QHBoxLayout()
        row.addWidget(self.play_btn)
        row.addWidget(self.timeline)
        layout.addLayout(row)

        controls = QHBoxLayout()
        controls.addWidget(self.open_btn)
        controls.addStretch()
        controls.addWidget(self.export_btn)
        layout.addLayout(controls)

        footer = QHBoxLayout()
        footer.addWidget(self.status)
        layout.addLayout(footer)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.open_btn.clicked.connect(self.openVideo)
        self.export_btn.clicked.connect(self.exportTrim)
        self.play_btn.clicked.connect(self.togglePlayPause)

        self.player.durationChanged.connect(self.durationChanged)
        self.player.positionChanged.connect(self.updatePlayhead)

        self.timeline.previewRequested.connect(self.seekPosition)
        self.timeline.seekRequested.connect(self.seekPosition)

        self.trim_timer = QTimer()
        self.trim_timer.timeout.connect(self.checkTrimEnd)

    # -------------------------
    # LOOP FIX (NEW FEATURE)
    # -------------------------
    def checkTrimEnd(self):
        if self.player.position() >= self.timeline.end_value:
            self.player.setPosition(self.timeline.start_value)  # LOOP BACK
            self.player.play()

    # -------------------------
    # PLAYBACK
    # -------------------------
    def togglePlayPause(self):
        if not self.video_path:
            return

        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.trim_timer.stop()
        else:
            if self.player.position() < self.timeline.start_value or \
               self.player.position() > self.timeline.end_value:
                self.player.setPosition(self.timeline.start_value)

            self.player.play()
            self.trim_timer.start(30)

    def openVideo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Video", "", "Video Files (*.mp4 *.mov *.avi *.mkv)")
        if not path:
            return

        self.video_path = path
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.pause()

        self.status.setText("Loading...")

        self.worker = ThumbnailWorker(path)
        self.worker.status.connect(self.status.setText)

        def done(thumbs):
            self.timeline.set_thumbnails(thumbs)
            self.status.setText("Loaded")

        self.worker.finished.connect(done)
        self.worker.start()

    def durationChanged(self, duration):
        self.timeline.setRange(0, duration)

    def updatePlayhead(self, pos):
        self.timeline.playhead_value = pos
        self.timeline.update()

    def seekPosition(self, pos):
        self.player.setPosition(pos)

    def exportTrim(self):
        if not self.video_path:
            return

        ext = Path(self.video_path).suffix

        output, _ = QFileDialog.getSaveFileName(self, "Export Video", f"exported_video{ext}", f"*{ext}")
        if not output:
            return

        if not output.endswith(ext):
            output += ext

        start = self.timeline.start_value / 1000
        end = self.timeline.end_value / 1000

        subprocess.run([
            "ffmpeg",
            "-y",
            "-ss", str(start),
            "-i", self.video_path,
            "-t", str(end - start),
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-c:a", "aac",
            output,
        ])

        self.status.setText("Export successful ✔")


# =========================================================
# RUN
# =========================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Video Trimmer")
    app.setDesktopFileName("VideoTrimmer.desktop")

    app.setStyleSheet("""
        QMainWindow { background:#121212; }
        QLabel { color:#EAEAEA; }

        QPushButton {
            border-radius:10px;
            padding:8px 12px;
        }

        QPushButton:hover { opacity:0.9; }
    """)

    w = VideoTrimmer()
    w.show()
    sys.exit(app.exec())
