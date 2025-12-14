"""Region selection overlay for click-and-drag screen region selection."""

from typing import Callable, Optional

from PyQt6.QtCore import QPoint, QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from n1_translate.core.screen_capture import Region


class RegionSelector(QWidget):
    """Fullscreen overlay for selecting a screen region via click-and-drag."""

    region_selected = pyqtSignal(Region)
    selection_cancelled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # Selection state
        self._start_point: Optional[QPoint] = None
        self._end_point: Optional[QPoint] = None
        self._is_selecting = False

        # Appearance
        self._overlay_color = QColor(0, 0, 0, 100)
        self._selection_border_color = QColor(0, 150, 255)
        self._selection_fill_color = QColor(0, 150, 255, 30)

        self._setup_window()

    def _setup_window(self):
        """Configure window properties for fullscreen overlay."""
        # Window flags for overlay behavior
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )

        # Make window transparent and cover all screens
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)

        # Set cursor
        self.setCursor(QCursor(Qt.CursorShape.CrossCursor))

        # Cover all screens
        self._update_geometry()

    def _update_geometry(self):
        """Update window geometry to cover all screens."""
        # Get combined geometry of all screens
        screens = QGuiApplication.screens()
        if not screens:
            return

        # Calculate bounding rect of all screens
        min_x = min(s.geometry().x() for s in screens)
        min_y = min(s.geometry().y() for s in screens)
        max_x = max(s.geometry().x() + s.geometry().width() for s in screens)
        max_y = max(s.geometry().y() + s.geometry().height() for s in screens)

        self.setGeometry(min_x, min_y, max_x - min_x, max_y - min_y)

    def show_selector(self):
        """Show the region selector overlay."""
        self._start_point = None
        self._end_point = None
        self._is_selecting = False
        self._update_geometry()
        self.showFullScreen()
        self.activateWindow()
        self.raise_()

    def get_selection_rect(self) -> Optional[QRect]:
        """Get the current selection rectangle."""
        if self._start_point is None or self._end_point is None:
            return None

        return QRect(self._start_point, self._end_point).normalized()

    def paintEvent(self, event):
        """Paint the overlay and selection rectangle."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw semi-transparent overlay
        painter.fillRect(self.rect(), self._overlay_color)

        # Draw selection rectangle if selecting
        selection_rect = self.get_selection_rect()
        if selection_rect and selection_rect.isValid():
            # Clear the selection area (make it transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            painter.fillRect(selection_rect, Qt.GlobalColor.transparent)

            # Draw selection border
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(self._selection_border_color, 2)
            painter.setPen(pen)
            painter.setBrush(self._selection_fill_color)
            painter.drawRect(selection_rect)

            # Draw dimensions text
            text = f"{selection_rect.width()} x {selection_rect.height()}"
            painter.setPen(QPen(Qt.GlobalColor.white))
            text_rect = selection_rect.adjusted(5, 5, -5, -5)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft, text)

        # Draw instructions
        if not self._is_selecting:
            painter.setPen(QPen(Qt.GlobalColor.white))
            instructions = "Click and drag to select region. Press ESC to cancel."
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                instructions,
            )

    def mousePressEvent(self, event):
        """Handle mouse press to start selection."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._start_point = event.pos()
            self._end_point = event.pos()
            self._is_selecting = True
            self.update()

    def mouseMoveEvent(self, event):
        """Handle mouse move to update selection."""
        if self._is_selecting:
            self._end_point = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        """Handle mouse release to complete selection."""
        if event.button() == Qt.MouseButton.LeftButton and self._is_selecting:
            self._end_point = event.pos()
            self._is_selecting = False

            selection_rect = self.get_selection_rect()
            if selection_rect and selection_rect.width() > 10 and selection_rect.height() > 10:
                # Convert to global coordinates
                global_pos = self.mapToGlobal(selection_rect.topLeft())

                region = Region(
                    x=global_pos.x(),
                    y=global_pos.y(),
                    width=selection_rect.width(),
                    height=selection_rect.height(),
                )

                self.hide()
                self.region_selected.emit(region)
            else:
                # Selection too small, reset
                self._start_point = None
                self._end_point = None
                self.update()

    def keyPressEvent(self, event):
        """Handle key press events."""
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            self.selection_cancelled.emit()
        else:
            super().keyPressEvent(event)


class RegionSelectorManager:
    """Manager for region selection with callback support."""

    def __init__(self):
        self._selector: Optional[RegionSelector] = None
        self._on_selected: Optional[Callable[[Region], None]] = None
        self._on_cancelled: Optional[Callable[[], None]] = None

    def _ensure_selector(self):
        """Ensure selector widget exists."""
        if self._selector is None:
            self._selector = RegionSelector()
            self._selector.region_selected.connect(self._handle_selected)
            self._selector.selection_cancelled.connect(self._handle_cancelled)

    def _handle_selected(self, region: Region):
        """Handle region selection."""
        if self._on_selected:
            self._on_selected(region)

    def _handle_cancelled(self):
        """Handle selection cancellation."""
        if self._on_cancelled:
            self._on_cancelled()

    def start_selection(
        self,
        on_selected: Optional[Callable[[Region], None]] = None,
        on_cancelled: Optional[Callable[[], None]] = None,
    ):
        """Start region selection.

        Args:
            on_selected: Callback when region is selected
            on_cancelled: Callback when selection is cancelled
        """
        self._ensure_selector()
        self._on_selected = on_selected
        self._on_cancelled = on_cancelled
        self._selector.show_selector()

    def cancel_selection(self):
        """Cancel current selection."""
        if self._selector and self._selector.isVisible():
            self._selector.hide()
            if self._on_cancelled:
                self._on_cancelled()


# Singleton instance
_selector_manager: Optional[RegionSelectorManager] = None


def get_region_selector_manager() -> RegionSelectorManager:
    """Get or create the global region selector manager."""
    global _selector_manager
    if _selector_manager is None:
        _selector_manager = RegionSelectorManager()
    return _selector_manager
