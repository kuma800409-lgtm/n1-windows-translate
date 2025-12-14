"""Configuration management for N1 Windows Translate."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="N1_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    # Hotkey settings
    hotkey_toggle: str = Field(default="ctrl+shift+t", description="Hotkey to toggle translation")
    hotkey_select_region: str = Field(
        default="ctrl+shift+r", description="Hotkey to select new region"
    )
    hotkey_quit: str = Field(default="ctrl+shift+q", description="Hotkey to quit application")

    # OCR settings
    ocr_engine: Literal["tesseract", "windows"] = Field(
        default="tesseract", description="OCR engine to use"
    )
    tesseract_path: str = Field(
        default="", description="Path to Tesseract executable (auto-detect if empty)"
    )
    tesseract_lang: str = Field(
        default="jpn+chi_sim+chi_tra+kor+eng", description="Tesseract language codes"
    )

    # Translation settings
    translation_service: Literal["google", "mymemory", "libre"] = Field(
        default="google", description="Translation service to use"
    )
    source_language: str = Field(default="auto", description="Source language code")
    target_language: str = Field(default="en", description="Target language code")

    # Performance settings
    capture_interval_ms: int = Field(
        default=500, description="Interval between screen captures in milliseconds"
    )
    ocr_timeout_ms: int = Field(default=2000, description="OCR timeout in milliseconds")

    # UI settings
    overlay_opacity: float = Field(default=0.9, description="Overlay window opacity (0.0-1.0)")
    overlay_font_size: int = Field(default=14, description="Overlay text font size")
    overlay_background_color: str = Field(
        default="#1a1a2e", description="Overlay background color"
    )
    overlay_text_color: str = Field(default="#eaeaea", description="Overlay text color")
    overlay_position: Literal["auto", "top", "bottom", "left", "right"] = Field(
        default="auto", description="Overlay position relative to selected region"
    )

    # Data paths
    config_dir: Path = Field(
        default_factory=lambda: Path.home() / ".n1-translate",
        description="Configuration directory",
    )

    def get_tesseract_path(self) -> str:
        """Get Tesseract executable path, auto-detecting if not set."""
        if self.tesseract_path:
            return self.tesseract_path

        # Common Windows installation paths
        common_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Tesseract-OCR\tesseract.exe",
        ]

        for path in common_paths:
            if Path(path).exists():
                return path

        # Fall back to PATH
        return "tesseract"


# Global settings instance
settings = Settings()


# Language mappings for UI
SUPPORTED_LANGUAGES = {
    "auto": "Auto Detect",
    "en": "English",
    "ja": "Japanese",
    "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)",
    "ko": "Korean",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "ru": "Russian",
    "ar": "Arabic",
    "hi": "Hindi",
    "th": "Thai",
    "vi": "Vietnamese",
}

# Tesseract language code mappings
TESSERACT_LANG_CODES = {
    "en": "eng",
    "ja": "jpn",
    "zh-CN": "chi_sim",
    "zh-TW": "chi_tra",
    "ko": "kor",
    "es": "spa",
    "fr": "fra",
    "de": "deu",
    "it": "ita",
    "pt": "por",
    "ru": "rus",
    "ar": "ara",
    "hi": "hin",
    "th": "tha",
    "vi": "vie",
}
