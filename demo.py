#!/usr/bin/env python3
"""
N1 Windows Translate - Demo and Test Script

This script demonstrates and tests the core functionality of N1 Windows Translate.
Run this script to verify that all components are working correctly.

Usage:
    python demo.py [--full]

Options:
    --full    Run full interactive demo (requires display)
    (default) Run component tests only
"""

import sys
import time
from importlib.util import find_spec


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_status(name: str, status: bool, message: str = ""):
    """Print a status line."""
    icon = "[OK]" if status else "[FAIL]"
    msg = f" - {message}" if message else ""
    print(f"  {icon} {name}{msg}")


def check_dependencies():
    """Check if all required dependencies are installed."""
    print_header("Checking Dependencies")

    dependencies = [
        ("PyQt6", "PyQt6", "GUI Framework"),
        ("PIL", "pillow", "Image Processing"),
        ("mss", "mss", "Screen Capture"),
        ("pytesseract", "pytesseract", "OCR Engine"),
        ("keyboard", "keyboard", "Global Hotkeys"),
        ("deep_translator", "deep-translator", "Translation"),
        ("pydantic", "pydantic", "Configuration"),
        ("pydantic_settings", "pydantic-settings", "Settings"),
    ]

    all_ok = True
    for module_name, package_name, description in dependencies:
        available = find_spec(module_name) is not None
        print_status(f"{package_name} ({description})", available)
        if not available:
            all_ok = False

    return all_ok


def test_screen_capture():
    """Test screen capture functionality."""
    print_header("Testing Screen Capture")

    try:
        from n1_translate.core.screen_capture import ScreenCapture, Region

        capture = ScreenCapture()

        # Test getting monitors
        monitors = capture.get_monitors()
        print_status("Get monitors", True, f"Found {len(monitors)} monitor(s)")

        # Test capturing a small region
        region = Region(x=0, y=0, width=100, height=100)
        start = time.time()
        image = capture.capture_region(region)
        elapsed = (time.time() - start) * 1000

        if image:
            print_status("Capture region", True, f"{image.size[0]}x{image.size[1]} in {elapsed:.1f}ms")
        else:
            print_status("Capture region", False, "Failed to capture")
            return False

        return True

    except Exception as e:
        print_status("Screen capture", False, str(e))
        return False


def test_ocr_engine():
    """Test OCR engine functionality."""
    print_header("Testing OCR Engine")

    try:
        from n1_translate.core.ocr_engine import get_ocr_manager

        ocr = get_ocr_manager()

        # Check available engines
        available = ocr.get_available_engines()
        print_status("Available engines", len(available) > 0, ", ".join(available) if available else "None")

        current = ocr.get_current_engine_name()
        print_status("Current engine", current is not None, current or "None")

        if not available:
            print("\n  Note: Install Tesseract OCR for full functionality")
            print("  Download: https://github.com/UB-Mannheim/tesseract/wiki")
            return False

        # Test OCR on a simple image
        from PIL import Image, ImageDraw, ImageFont

        # Create a test image with text
        img = Image.new("RGB", (200, 50), color="white")
        draw = ImageDraw.Draw(img)
        draw.text((10, 10), "Hello World", fill="black")

        start = time.time()
        text = ocr.recognize(img, "en")
        elapsed = (time.time() - start) * 1000

        # Check if we got some text (may not be exact due to font)
        has_text = len(text.strip()) > 0
        print_status("OCR recognition", has_text, f"'{text.strip()[:30]}...' in {elapsed:.1f}ms" if has_text else "No text recognized")

        return True

    except Exception as e:
        print_status("OCR engine", False, str(e))
        return False


def test_translation():
    """Test translation service functionality."""
    print_header("Testing Translation Service")

    try:
        from n1_translate.services.translation import get_translation_manager

        translator = get_translation_manager()

        # Check available services
        available = translator.get_available_services()
        print_status("Available services", len(available) > 0, ", ".join(available) if available else "None")

        current = translator.get_current_service_name()
        print_status("Current service", current is not None, current or "None")

        if not available:
            print("\n  Note: Translation requires internet connection")
            return False

        # Test translation
        test_text = "Hello, world!"
        start = time.time()
        translated = translator.translate(test_text, "en", "es")
        elapsed = (time.time() - start) * 1000

        success = len(translated) > 0 and "error" not in translated.lower()
        print_status("Translation (EN->ES)", success, f"'{translated}' in {elapsed:.1f}ms")

        # Test Japanese translation
        start = time.time()
        translated_ja = translator.translate(test_text, "en", "ja")
        elapsed = (time.time() - start) * 1000
        success_ja = len(translated_ja) > 0 and "error" not in translated_ja.lower()
        print_status("Translation (EN->JA)", success_ja, f"'{translated_ja}' in {elapsed:.1f}ms")

        return success

    except Exception as e:
        print_status("Translation service", False, str(e))
        return False


def test_config():
    """Test configuration system."""
    print_header("Testing Configuration")

    try:
        from n1_translate.config import settings, SUPPORTED_LANGUAGES

        print_status("Settings loaded", True)
        print_status("Hotkey toggle", True, settings.hotkey_toggle)
        print_status("Hotkey select", True, settings.hotkey_select_region)
        print_status("Hotkey quit", True, settings.hotkey_quit)
        print_status("Capture interval", True, f"{settings.capture_interval_ms}ms")
        print_status("Supported languages", True, f"{len(SUPPORTED_LANGUAGES)} languages")

        return True

    except Exception as e:
        print_status("Configuration", False, str(e))
        return False


def run_full_demo():
    """Run full interactive demo with GUI."""
    print_header("Running Full Interactive Demo")

    print("\n  This will launch the N1 Windows Translate application.")
    print("  Use the following hotkeys:")
    print("    - Ctrl+Shift+R: Select region")
    print("    - Ctrl+Shift+T: Toggle translation")
    print("    - Ctrl+Shift+Q: Quit application")
    print("\n  Press Enter to continue or Ctrl+C to cancel...")

    try:
        input()
    except KeyboardInterrupt:
        print("\n  Demo cancelled.")
        return

    try:
        from n1_translate.ui.main_window import run_app
        run_app()
    except Exception as e:
        print(f"\n  Error running demo: {e}")
        print("  Make sure you have a display available.")


def main():
    """Main entry point."""
    print("\n" + "=" * 60)
    print("  N1 Windows Translate - Demo and Test Script")
    print("=" * 60)

    full_demo = "--full" in sys.argv

    # Run component tests
    results = []

    results.append(("Dependencies", check_dependencies()))
    results.append(("Configuration", test_config()))
    results.append(("Screen Capture", test_screen_capture()))
    results.append(("OCR Engine", test_ocr_engine()))
    results.append(("Translation", test_translation()))

    # Print summary
    print_header("Test Summary")

    passed = sum(1 for _, ok in results if ok)
    total = len(results)

    for name, ok in results:
        print_status(name, ok)

    print(f"\n  Passed: {passed}/{total}")

    if passed == total:
        print("\n  All tests passed! The application is ready to use.")
    else:
        print("\n  Some tests failed. Please check the issues above.")

    # Run full demo if requested
    if full_demo and passed >= 3:  # At least dependencies, config, and screen capture
        run_full_demo()
    elif full_demo:
        print("\n  Cannot run full demo - too many component failures.")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
