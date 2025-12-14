"""Main application window with system tray integration."""

import sys
from typing import Optional

from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSystemTrayIcon,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from n1_translate.config import settings
from n1_translate.core.hotkey_manager import get_app_hotkey_manager
from n1_translate.core.ocr_engine import get_ocr_manager
from n1_translate.core.screen_capture import Region
from n1_translate.core.translation_engine import TranslationResult, get_translation_engine
from n1_translate.services.translation import get_translation_manager
from n1_translate.ui.region_selector import get_region_selector_manager
from n1_translate.ui.settings_dialog import SettingsDialog
from n1_translate.ui.translation_overlay import get_overlay_manager
from n1_translate.utils.logger import get_logger


def create_app_icon() -> QIcon:
    """Create a simple app icon programmatically."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Draw background circle
    painter.setBrush(QColor("#2196F3"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(4, 4, 56, 56)

    # Draw "N1" text
    painter.setPen(QColor("white"))
    font = painter.font()
    font.setPixelSize(24)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "N1")

    painter.end()
    return QIcon(pixmap)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self._is_translating = False
        self._current_region: Optional[Region] = None
        self._debug_mode = False

        # Get managers
        self._hotkey_manager = get_app_hotkey_manager()
        self._engine = get_translation_engine()
        self._overlay_manager = get_overlay_manager()
        self._region_selector = get_region_selector_manager()
        self._logger = get_logger()

        self._setup_window()
        self._setup_ui()
        self._setup_tray()
        self._setup_hotkeys()
        self._setup_engine_callbacks()
        self._setup_logger_callback()

    def _setup_window(self):
        """Configure main window."""
        self.setWindowTitle("N1 Windows Translate")
        self.setWindowIcon(create_app_icon())
        self.setMinimumSize(450, 500)
        self.resize(500, 600)

    def _setup_ui(self):
        """Set up the main UI."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)

        # Header
        header = QLabel("N1 Windows Translate")
        header.setStyleSheet("font-size: 24px; font-weight: bold; color: #2196F3;")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        subtitle = QLabel("Real-time Screen Translation for Windows")
        subtitle.setStyleSheet("color: gray;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        # Status group
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout(status_group)

        self._status_label = QLabel("Ready")
        self._status_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        status_layout.addWidget(self._status_label)

        # Service info
        ocr_name = get_ocr_manager().get_current_engine_name() or "None"
        trans_name = get_translation_manager().get_current_service_name() or "None"

        self._ocr_status = QLabel(f"OCR Engine: {ocr_name}")
        status_layout.addWidget(self._ocr_status)

        self._trans_status = QLabel(f"Translation: {trans_name}")
        status_layout.addWidget(self._trans_status)

        self._region_status = QLabel("Region: Not selected")
        status_layout.addWidget(self._region_status)

        layout.addWidget(status_group)

        # Controls group
        controls_group = QGroupBox("Controls")
        controls_layout = QVBoxLayout(controls_group)

        # Button row 1
        btn_row1 = QHBoxLayout()

        self._select_btn = QPushButton("Select Region")
        self._select_btn.setToolTip(f"Hotkey: {settings.hotkey_select_region}")
        self._select_btn.clicked.connect(self._on_select_region)
        btn_row1.addWidget(self._select_btn)

        self._toggle_btn = QPushButton("Start Translation")
        self._toggle_btn.setToolTip(f"Hotkey: {settings.hotkey_toggle}")
        self._toggle_btn.clicked.connect(self._on_toggle_translation)
        self._toggle_btn.setEnabled(False)
        btn_row1.addWidget(self._toggle_btn)

        controls_layout.addLayout(btn_row1)

        # Button row 2
        btn_row2 = QHBoxLayout()

        self._settings_btn = QPushButton("Settings")
        self._settings_btn.clicked.connect(self._on_settings)
        btn_row2.addWidget(self._settings_btn)

        self._debug_btn = QPushButton("Debug Mode: OFF")
        self._debug_btn.setToolTip("Enable debug mode to save captures and detailed logs")
        self._debug_btn.clicked.connect(self._on_toggle_debug)
        btn_row2.addWidget(self._debug_btn)

        controls_layout.addLayout(btn_row2)

        # Button row 3
        btn_row3 = QHBoxLayout()

        self._hide_btn = QPushButton("Hide to Tray")
        self._hide_btn.clicked.connect(self._hide_to_tray)
        btn_row3.addWidget(self._hide_btn)

        self._open_log_btn = QPushButton("Open Log File")
        self._open_log_btn.setToolTip("Open the log file location")
        self._open_log_btn.clicked.connect(self._on_open_log)
        btn_row3.addWidget(self._open_log_btn)

        controls_layout.addLayout(btn_row3)

        layout.addWidget(controls_group)

        # Hotkeys info
        hotkeys_group = QGroupBox("Hotkeys")
        hotkeys_layout = QVBoxLayout(hotkeys_group)

        hotkeys_text = f"""
        <b>Toggle Translation:</b> {settings.hotkey_toggle}<br>
        <b>Select Region:</b> {settings.hotkey_select_region}<br>
        <b>Quit Application:</b> {settings.hotkey_quit}
        """
        hotkeys_label = QLabel(hotkeys_text)
        hotkeys_layout.addWidget(hotkeys_label)

        layout.addWidget(hotkeys_group)

        # Log/output area
        log_group = QGroupBox("Activity Log")
        log_layout = QVBoxLayout(log_group)

        self._log_text = QTextEdit()
        self._log_text.setReadOnly(True)
        self._log_text.setMaximumHeight(150)
        log_layout.addWidget(self._log_text)

        layout.addWidget(log_group)

        # Footer
        footer = QLabel("Minimize to system tray to use with games/apps")
        footer.setStyleSheet("color: gray; font-size: 11px;")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)

    def _setup_tray(self):
        """Set up system tray icon."""
        self._tray_icon = QSystemTrayIcon(create_app_icon(), self)
        self._tray_icon.setToolTip("N1 Windows Translate")

        # Create tray menu
        tray_menu = QMenu()

        self._tray_toggle_action = QAction("Start Translation", self)
        self._tray_toggle_action.triggered.connect(self._on_toggle_translation)
        self._tray_toggle_action.setEnabled(False)
        tray_menu.addAction(self._tray_toggle_action)

        select_action = QAction("Select Region", self)
        select_action.triggered.connect(self._on_select_region)
        tray_menu.addAction(select_action)

        tray_menu.addSeparator()

        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self._show_from_tray)
        tray_menu.addAction(show_action)

        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self._on_settings)
        tray_menu.addAction(settings_action)

        tray_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self._on_quit)
        tray_menu.addAction(quit_action)

        self._tray_icon.setContextMenu(tray_menu)
        self._tray_icon.activated.connect(self._on_tray_activated)
        self._tray_icon.show()

    def _setup_hotkeys(self):
        """Set up global hotkeys."""
        self._hotkey_manager.set_toggle_callback(self._on_toggle_translation)
        self._hotkey_manager.set_select_region_callback(self._on_select_region)
        self._hotkey_manager.set_quit_callback(self._on_quit)
        self._hotkey_manager.register_all()

        self._log("Hotkeys registered")

    def _setup_engine_callbacks(self):
        """Set up translation engine callbacks."""
        self._engine.set_callbacks(
            on_result=self._on_translation_result,
            on_error=self._on_translation_error,
            on_status_change=self._on_engine_status_change,
        )

    def _setup_logger_callback(self):
        """Set up logger callback to display messages in UI."""
        def log_callback(level: str, message: str):
            # Use QTimer to safely update UI from any thread
            QTimer.singleShot(0, lambda: self._on_log_message(level, message))

        self._logger.set_ui_callback(log_callback)
        self._log(f"Log file: {self._logger.get_log_file_path()}")

    def _on_log_message(self, level: str, message: str):
        """Handle log message from logger."""
        if level in ("ERROR", "CRITICAL"):
            self._log(f"[{level}] {message}")
        elif level == "WARNING":
            self._log(f"[WARN] {message}")
        elif level == "INFO":
            self._log(message)

    def _log(self, message: str):
        """Add message to activity log."""
        self._log_text.append(message)
        # Auto-scroll to bottom
        scrollbar = self._log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    @pyqtSlot()
    def _on_select_region(self):
        """Handle region selection request."""
        self._log("Starting region selection...")

        # Stop translation if running
        if self._is_translating:
            self._stop_translation()

        # Start region selection
        self._region_selector.start_selection(
            on_selected=self._on_region_selected,
            on_cancelled=self._on_region_cancelled,
        )

    def _on_region_selected(self, region: Region):
        """Handle region selection completion."""
        self._current_region = region
        self._engine.set_region(region)

        self._region_status.setText(
            f"Region: {region.width}x{region.height} at ({region.x}, {region.y})"
        )
        self._toggle_btn.setEnabled(True)
        self._tray_toggle_action.setEnabled(True)

        self._log(f"Region selected: {region.width}x{region.height}")

        # Show overlay positioned near region
        self._overlay_manager.show_overlay(region)

    def _on_region_cancelled(self):
        """Handle region selection cancellation."""
        self._log("Region selection cancelled")

    @pyqtSlot()
    def _on_toggle_translation(self):
        """Toggle translation on/off."""
        if self._is_translating:
            self._stop_translation()
        else:
            self._start_translation()

    def _start_translation(self):
        """Start translation."""
        if self._current_region is None:
            self._log("Please select a region first")
            return

        self._is_translating = True
        self._engine.start()

        self._toggle_btn.setText("Stop Translation")
        self._tray_toggle_action.setText("Stop Translation")
        self._status_label.setText("Translating...")
        self._status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #4CAF50;")

        self._overlay_manager.show_overlay(self._current_region)
        self._log("Translation started")

    def _stop_translation(self):
        """Stop translation."""
        self._is_translating = False
        self._engine.stop()

        self._toggle_btn.setText("Start Translation")
        self._tray_toggle_action.setText("Start Translation")
        self._status_label.setText("Stopped")
        self._status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FF9800;")

        self._overlay_manager.hide_overlay()
        self._log("Translation stopped")

    def _on_translation_result(self, result: TranslationResult):
        """Handle translation result from engine."""
        # Update overlay (must be done in main thread)
        QTimer.singleShot(0, lambda: self._update_overlay(result))

    def _update_overlay(self, result: TranslationResult):
        """Update overlay with translation result."""
        self._overlay_manager.update_translation(
            result.original_text,
            result.translated_text,
        )

        # Update status with timing info
        timing = f"OCR: {result.ocr_time_ms:.0f}ms, Trans: {result.translation_time_ms:.0f}ms"
        self._overlay_manager.set_status(f"Active ({timing})")

    def _on_translation_error(self, error: str):
        """Handle translation error."""
        self._log(f"Error: {error}")
        self._overlay_manager.set_status("Error", "#ff4444")

    def _on_engine_status_change(self, status: str):
        """Handle engine status change."""
        self._log(f"Engine: {status}")

    @pyqtSlot()
    def _on_settings(self):
        """Open settings dialog."""
        dialog = SettingsDialog(self)
        dialog.settings_changed.connect(self._on_settings_changed)
        dialog.exec()

    def _on_settings_changed(self):
        """Handle settings change."""
        self._log("Settings updated")
        # Re-register hotkeys with new settings
        self._hotkey_manager.unregister_all()
        self._hotkey_manager.register_all()

    @pyqtSlot()
    def _on_toggle_debug(self):
        """Toggle debug mode."""
        self._debug_mode = not self._debug_mode
        self._logger.set_debug_mode(self._debug_mode)

        if self._debug_mode:
            self._debug_btn.setText("Debug Mode: ON")
            self._debug_btn.setStyleSheet("background-color: #4CAF50; color: white;")
            self._log("Debug mode enabled - captures will be saved")
        else:
            self._debug_btn.setText("Debug Mode: OFF")
            self._debug_btn.setStyleSheet("")
            self._log("Debug mode disabled")

    @pyqtSlot()
    def _on_open_log(self):
        """Open the log file location."""
        import os
        import subprocess
        import sys

        log_path = self._logger.get_log_file_path()
        log_dir = log_path.parent

        self._log(f"Opening log directory: {log_dir}")

        try:
            if sys.platform == "win32":
                os.startfile(log_dir)
            elif sys.platform == "darwin":
                subprocess.run(["open", str(log_dir)])
            else:
                subprocess.run(["xdg-open", str(log_dir)])
        except Exception as e:
            self._log(f"Failed to open log directory: {e}")

    def _hide_to_tray(self):
        """Hide window to system tray."""
        self.hide()
        self._tray_icon.showMessage(
            "N1 Translate",
            "Running in background. Use hotkeys or right-click tray icon.",
            QSystemTrayIcon.MessageIcon.Information,
            2000,
        )

    def _show_from_tray(self):
        """Show window from system tray."""
        self.show()
        self.activateWindow()
        self.raise_()

    def _on_tray_activated(self, reason):
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_from_tray()

    @pyqtSlot()
    def _on_quit(self):
        """Quit application."""
        # Stop translation
        if self._is_translating:
            self._stop_translation()

        # Unregister hotkeys
        self._hotkey_manager.unregister_all()

        # Hide tray icon
        self._tray_icon.hide()

        # Quit application
        QApplication.quit()

    def closeEvent(self, event):
        """Handle window close - minimize to tray instead."""
        event.ignore()
        self._hide_to_tray()


def run_app():
    """Run the main application."""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Set application info
    app.setApplicationName("N1 Windows Translate")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("N1 Translate")

    # Create and show main window
    window = MainWindow()
    window.show()

    return app.exec()
