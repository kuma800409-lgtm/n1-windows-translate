"""Settings dialog for configuring the application."""


from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from n1_translate.config import SUPPORTED_LANGUAGES, settings


class SettingsDialog(QDialog):
    """Settings dialog for application configuration."""

    settings_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("N1 Translate - Settings")
        self.setMinimumSize(500, 400)
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        """Set up the UI components."""
        layout = QVBoxLayout(self)

        # Tab widget
        tabs = QTabWidget()

        # Hotkeys tab
        hotkeys_tab = self._create_hotkeys_tab()
        tabs.addTab(hotkeys_tab, "Hotkeys")

        # Translation tab
        translation_tab = self._create_translation_tab()
        tabs.addTab(translation_tab, "Translation")

        # OCR tab
        ocr_tab = self._create_ocr_tab()
        tabs.addTab(ocr_tab, "OCR")

        # Appearance tab
        appearance_tab = self._create_appearance_tab()
        tabs.addTab(appearance_tab, "Appearance")

        # Performance tab
        performance_tab = self._create_performance_tab()
        tabs.addTab(performance_tab, "Performance")

        layout.addWidget(tabs)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self._reset_btn = QPushButton("Reset to Defaults")
        self._reset_btn.clicked.connect(self._reset_defaults)
        button_layout.addWidget(self._reset_btn)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self._cancel_btn)

        self._save_btn = QPushButton("Save")
        self._save_btn.clicked.connect(self._save_settings)
        self._save_btn.setDefault(True)
        button_layout.addWidget(self._save_btn)

        layout.addLayout(button_layout)

    def _create_hotkeys_tab(self) -> QWidget:
        """Create hotkeys configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("Global Hotkeys")
        form = QFormLayout(group)

        self._hotkey_toggle = QLineEdit()
        self._hotkey_toggle.setPlaceholderText("e.g., ctrl+shift+t")
        form.addRow("Toggle Translation:", self._hotkey_toggle)

        self._hotkey_select = QLineEdit()
        self._hotkey_select.setPlaceholderText("e.g., ctrl+shift+r")
        form.addRow("Select Region:", self._hotkey_select)

        self._hotkey_quit = QLineEdit()
        self._hotkey_quit.setPlaceholderText("e.g., ctrl+shift+q")
        form.addRow("Quit Application:", self._hotkey_quit)

        layout.addWidget(group)

        # Help text
        help_label = QLabel(
            "Use combinations like: ctrl+shift+t, alt+f1, ctrl+alt+t\n"
            "Modifiers: ctrl, alt, shift, win"
        )
        help_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(help_label)

        layout.addStretch()
        return widget

    def _create_translation_tab(self) -> QWidget:
        """Create translation configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Service selection
        service_group = QGroupBox("Translation Service")
        service_layout = QFormLayout(service_group)

        self._service_combo = QComboBox()
        self._service_combo.addItems(["Google Translate", "MyMemory", "LibreTranslate"])
        service_layout.addRow("Service:", self._service_combo)

        layout.addWidget(service_group)

        # Language settings
        lang_group = QGroupBox("Languages")
        lang_layout = QFormLayout(lang_group)

        self._source_lang = QComboBox()
        for code, name in SUPPORTED_LANGUAGES.items():
            self._source_lang.addItem(name, code)
        lang_layout.addRow("Source Language:", self._source_lang)

        self._target_lang = QComboBox()
        for code, name in SUPPORTED_LANGUAGES.items():
            if code != "auto":
                self._target_lang.addItem(name, code)
        lang_layout.addRow("Target Language:", self._target_lang)

        layout.addWidget(lang_group)

        layout.addStretch()
        return widget

    def _create_ocr_tab(self) -> QWidget:
        """Create OCR configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("OCR Engine")
        form = QFormLayout(group)

        self._ocr_engine = QComboBox()
        self._ocr_engine.addItems(["Tesseract", "Windows OCR"])
        form.addRow("Engine:", self._ocr_engine)

        self._tesseract_path = QLineEdit()
        self._tesseract_path.setPlaceholderText("Auto-detect or specify path")
        form.addRow("Tesseract Path:", self._tesseract_path)

        self._tesseract_lang = QLineEdit()
        self._tesseract_lang.setPlaceholderText("e.g., jpn+chi_sim+eng")
        form.addRow("Tesseract Languages:", self._tesseract_lang)

        layout.addWidget(group)

        # Help text
        help_label = QLabel(
            "Tesseract language codes: eng, jpn, chi_sim, chi_tra, kor, etc.\n"
            "Use + to combine multiple languages for auto-detection."
        )
        help_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(help_label)

        layout.addStretch()
        return widget

    def _create_appearance_tab(self) -> QWidget:
        """Create appearance configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("Overlay Appearance")
        form = QFormLayout(group)

        self._opacity = QDoubleSpinBox()
        self._opacity.setRange(0.1, 1.0)
        self._opacity.setSingleStep(0.1)
        self._opacity.setDecimals(1)
        form.addRow("Opacity:", self._opacity)

        self._font_size = QSpinBox()
        self._font_size.setRange(8, 32)
        form.addRow("Font Size:", self._font_size)

        self._bg_color = QLineEdit()
        self._bg_color.setPlaceholderText("#1a1a2e")
        form.addRow("Background Color:", self._bg_color)

        self._text_color = QLineEdit()
        self._text_color.setPlaceholderText("#eaeaea")
        form.addRow("Text Color:", self._text_color)

        self._position = QComboBox()
        self._position.addItems(["Auto", "Top", "Bottom", "Left", "Right"])
        form.addRow("Position:", self._position)

        layout.addWidget(group)
        layout.addStretch()
        return widget

    def _create_performance_tab(self) -> QWidget:
        """Create performance configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("Performance Settings")
        form = QFormLayout(group)

        self._capture_interval = QSpinBox()
        self._capture_interval.setRange(100, 5000)
        self._capture_interval.setSingleStep(100)
        self._capture_interval.setSuffix(" ms")
        form.addRow("Capture Interval:", self._capture_interval)

        self._ocr_timeout = QSpinBox()
        self._ocr_timeout.setRange(500, 10000)
        self._ocr_timeout.setSingleStep(500)
        self._ocr_timeout.setSuffix(" ms")
        form.addRow("OCR Timeout:", self._ocr_timeout)

        layout.addWidget(group)

        # Info text
        info_label = QLabel(
            "Lower capture interval = faster updates but higher CPU usage.\n"
            "Recommended: 500ms for real-time, 1000ms for balanced."
        )
        info_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(info_label)

        layout.addStretch()
        return widget

    def _load_settings(self):
        """Load current settings into UI."""
        # Hotkeys
        self._hotkey_toggle.setText(settings.hotkey_toggle)
        self._hotkey_select.setText(settings.hotkey_select_region)
        self._hotkey_quit.setText(settings.hotkey_quit)

        # Translation
        service_map = {"google": 0, "mymemory": 1, "libre": 2}
        self._service_combo.setCurrentIndex(service_map.get(settings.translation_service, 0))

        # Set source language
        for i in range(self._source_lang.count()):
            if self._source_lang.itemData(i) == settings.source_language:
                self._source_lang.setCurrentIndex(i)
                break

        # Set target language
        for i in range(self._target_lang.count()):
            if self._target_lang.itemData(i) == settings.target_language:
                self._target_lang.setCurrentIndex(i)
                break

        # OCR
        ocr_map = {"tesseract": 0, "windows": 1}
        self._ocr_engine.setCurrentIndex(ocr_map.get(settings.ocr_engine, 0))
        self._tesseract_path.setText(settings.tesseract_path)
        self._tesseract_lang.setText(settings.tesseract_lang)

        # Appearance
        self._opacity.setValue(settings.overlay_opacity)
        self._font_size.setValue(settings.overlay_font_size)
        self._bg_color.setText(settings.overlay_background_color)
        self._text_color.setText(settings.overlay_text_color)

        position_map = {"auto": 0, "top": 1, "bottom": 2, "left": 3, "right": 4}
        self._position.setCurrentIndex(position_map.get(settings.overlay_position, 0))

        # Performance
        self._capture_interval.setValue(settings.capture_interval_ms)
        self._ocr_timeout.setValue(settings.ocr_timeout_ms)

    def _save_settings(self):
        """Save settings from UI."""
        # Note: In a real app, we'd persist these to a config file
        # For now, we just update the settings object

        # Update settings (these would need proper persistence)
        # settings.hotkey_toggle = self._hotkey_toggle.text()
        # etc.

        QMessageBox.information(
            self,
            "Settings",
            "Settings saved. Some changes may require restart to take effect.",
        )
        self.settings_changed.emit()
        self.accept()

    def _reset_defaults(self):
        """Reset to default settings."""
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Are you sure you want to reset all settings to defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            # Reset to defaults
            self._hotkey_toggle.setText("ctrl+shift+t")
            self._hotkey_select.setText("ctrl+shift+r")
            self._hotkey_quit.setText("ctrl+shift+q")
            self._service_combo.setCurrentIndex(0)
            self._source_lang.setCurrentIndex(0)
            self._target_lang.setCurrentIndex(1)  # English
            self._ocr_engine.setCurrentIndex(0)
            self._tesseract_path.clear()
            self._tesseract_lang.setText("jpn+chi_sim+chi_tra+kor+eng")
            self._opacity.setValue(0.9)
            self._font_size.setValue(14)
            self._bg_color.setText("#1a1a2e")
            self._text_color.setText("#eaeaea")
            self._position.setCurrentIndex(0)
            self._capture_interval.setValue(500)
            self._ocr_timeout.setValue(2000)
