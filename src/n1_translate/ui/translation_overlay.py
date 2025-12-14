"""Floating overlay window to display translated text."""

from typing import Optional

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizeGrip,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from n1_translate.config import settings
from n1_translate.core.screen_capture import Region


class TranslationOverlay(QWidget):
    """Floating overlay window for displaying translated text."""

    closed = pyqtSignal()
    pause_requested = pyqtSignal()
    resume_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # State
        self._is_paused = False
        self._drag_position: Optional[QPoint] = None
        self._target_region: Optional[Region] = None

        # Setup
        self._setup_window()
        self._setup_ui()
        self._apply_style()

    def _setup_window(self):
        """Configure window properties."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(200, 100)
        self.resize(400, 200)

    def _setup_ui(self):
        """Set up the UI components."""
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Container frame for styling
        self._container = QFrame()
        self._container.setObjectName("container")
        container_layout = QVBoxLayout(self._container)
        container_layout.setContentsMargins(8, 8, 8, 8)
        container_layout.setSpacing(4)

        # Title bar
        title_bar = QWidget()
        title_bar.setObjectName("titleBar")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(4, 2, 4, 2)
        title_layout.setSpacing(4)

        # Title label
        self._title_label = QLabel("N1 Translate")
        self._title_label.setObjectName("titleLabel")
        title_layout.addWidget(self._title_label)

        title_layout.addStretch()

        # Status indicator
        self._status_label = QLabel("Active")
        self._status_label.setObjectName("statusLabel")
        title_layout.addWidget(self._status_label)

        # Pause/Resume button
        self._pause_btn = QPushButton("||")
        self._pause_btn.setObjectName("pauseBtn")
        self._pause_btn.setFixedSize(24, 24)
        self._pause_btn.setToolTip("Pause/Resume translation")
        self._pause_btn.clicked.connect(self._toggle_pause)
        title_layout.addWidget(self._pause_btn)

        # Close button
        self._close_btn = QPushButton("X")
        self._close_btn.setObjectName("closeBtn")
        self._close_btn.setFixedSize(24, 24)
        self._close_btn.setToolTip("Close overlay")
        self._close_btn.clicked.connect(self._on_close)
        title_layout.addWidget(self._close_btn)

        container_layout.addWidget(title_bar)

        # Original text section (collapsible)
        self._original_label = QLabel("Original:")
        self._original_label.setObjectName("sectionLabel")
        container_layout.addWidget(self._original_label)

        self._original_text = QTextEdit()
        self._original_text.setObjectName("originalText")
        self._original_text.setReadOnly(True)
        self._original_text.setMaximumHeight(60)
        self._original_text.setPlaceholderText("Original text will appear here...")
        container_layout.addWidget(self._original_text)

        # Translation section
        self._translation_label = QLabel("Translation:")
        self._translation_label.setObjectName("sectionLabel")
        container_layout.addWidget(self._translation_label)

        self._translation_text = QTextEdit()
        self._translation_text.setObjectName("translationText")
        self._translation_text.setReadOnly(True)
        self._translation_text.setPlaceholderText("Translation will appear here...")
        container_layout.addWidget(self._translation_text)

        # Size grip for resizing
        grip_layout = QHBoxLayout()
        grip_layout.addStretch()
        self._size_grip = QSizeGrip(self)
        grip_layout.addWidget(self._size_grip)
        container_layout.addLayout(grip_layout)

        main_layout.addWidget(self._container)

    def _apply_style(self):
        """Apply stylesheet."""
        bg_color = settings.overlay_background_color
        text_color = settings.overlay_text_color
        font_size = settings.overlay_font_size
        opacity = settings.overlay_opacity

        stylesheet = f"""
            #container {{
                background-color: {bg_color};
                border: 1px solid #333;
                border-radius: 8px;
            }}
            #titleBar {{
                background-color: rgba(0, 0, 0, 0.3);
                border-radius: 4px;
            }}
            #titleLabel {{
                color: {text_color};
                font-weight: bold;
                font-size: {font_size}px;
            }}
            #statusLabel {{
                color: #00ff00;
                font-size: {font_size - 2}px;
            }}
            #sectionLabel {{
                color: #888;
                font-size: {font_size - 2}px;
            }}
            #originalText, #translationText {{
                background-color: rgba(255, 255, 255, 0.05);
                color: {text_color};
                border: 1px solid #444;
                border-radius: 4px;
                font-size: {font_size}px;
                padding: 4px;
            }}
            #originalText {{
                color: #aaa;
            }}
            QPushButton {{
                background-color: rgba(255, 255, 255, 0.1);
                color: {text_color};
                border: none;
                border-radius: 4px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: rgba(255, 255, 255, 0.2);
            }}
            #closeBtn:hover {{
                background-color: #ff4444;
            }}
            QSizeGrip {{
                background: transparent;
                width: 16px;
                height: 16px;
            }}
        """
        self.setStyleSheet(stylesheet)
        self.setWindowOpacity(opacity)

    def _toggle_pause(self):
        """Toggle pause state."""
        self._is_paused = not self._is_paused
        if self._is_paused:
            self._pause_btn.setText(">")
            self._status_label.setText("Paused")
            self._status_label.setStyleSheet("color: #ffaa00;")
            self.pause_requested.emit()
        else:
            self._pause_btn.setText("||")
            self._status_label.setText("Active")
            self._status_label.setStyleSheet("color: #00ff00;")
            self.resume_requested.emit()

    def _on_close(self):
        """Handle close button click."""
        self.hide()
        self.closed.emit()

    def set_original_text(self, text: str):
        """Set the original (OCR) text."""
        self._original_text.setPlainText(text)

    def set_translation(self, text: str):
        """Set the translated text."""
        self._translation_text.setPlainText(text)

    def set_status(self, status: str, color: str = "#00ff00"):
        """Set status indicator."""
        self._status_label.setText(status)
        self._status_label.setStyleSheet(f"color: {color};")

    def set_target_region(self, region: Region):
        """Set the target region and position overlay accordingly."""
        self._target_region = region
        self._position_near_region(region)

    def _position_near_region(self, region: Region):
        """Position overlay near the target region."""
        position = settings.overlay_position

        # Get overlay size
        overlay_width = self.width()
        overlay_height = self.height()

        # Calculate position based on setting
        if position == "auto":
            # Position below region if there's space, otherwise above
            x = region.x
            y = region.y + region.height + 10
            # Check if it fits on screen (simplified check)
            if y + overlay_height > 1080:  # Approximate screen height
                y = region.y - overlay_height - 10
        elif position == "top":
            x = region.x
            y = region.y - overlay_height - 10
        elif position == "bottom":
            x = region.x
            y = region.y + region.height + 10
        elif position == "left":
            x = region.x - overlay_width - 10
            y = region.y
        elif position == "right":
            x = region.x + region.width + 10
            y = region.y
        else:
            x = region.x
            y = region.y + region.height + 10

        self.move(max(0, x), max(0, y))

    def is_paused(self) -> bool:
        """Check if translation is paused."""
        return self._is_paused

    # Dragging support
    def mousePressEvent(self, event: QMouseEvent):
        """Handle mouse press for dragging."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        """Handle mouse move for dragging."""
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_position:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        """Handle mouse release."""
        self._drag_position = None


class OverlayManager:
    """Manager for translation overlay windows."""

    def __init__(self):
        self._overlay: Optional[TranslationOverlay] = None

    def _ensure_overlay(self) -> TranslationOverlay:
        """Ensure overlay exists."""
        if self._overlay is None:
            self._overlay = TranslationOverlay()
        return self._overlay

    def show_overlay(self, region: Optional[Region] = None):
        """Show the translation overlay."""
        overlay = self._ensure_overlay()
        if region:
            overlay.set_target_region(region)
        overlay.show()
        overlay.raise_()

    def hide_overlay(self):
        """Hide the translation overlay."""
        if self._overlay:
            self._overlay.hide()

    def update_translation(self, original: str, translation: str):
        """Update the displayed translation."""
        overlay = self._ensure_overlay()
        overlay.set_original_text(original)
        overlay.set_translation(translation)

    def set_status(self, status: str, color: str = "#00ff00"):
        """Set overlay status."""
        if self._overlay:
            self._overlay.set_status(status, color)

    def is_visible(self) -> bool:
        """Check if overlay is visible."""
        return self._overlay is not None and self._overlay.isVisible()

    def is_paused(self) -> bool:
        """Check if translation is paused."""
        return self._overlay is not None and self._overlay.is_paused()

    def get_overlay(self) -> Optional[TranslationOverlay]:
        """Get the overlay widget."""
        return self._overlay


# Singleton instance
_overlay_manager: Optional[OverlayManager] = None


def get_overlay_manager() -> OverlayManager:
    """Get or create the global overlay manager."""
    global _overlay_manager
    if _overlay_manager is None:
        _overlay_manager = OverlayManager()
    return _overlay_manager
