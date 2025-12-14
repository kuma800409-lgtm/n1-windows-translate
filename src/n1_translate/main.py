"""Main entry point for N1 Windows Translate."""

import sys
from importlib.util import find_spec


def check_dependencies():
    """Check if required dependencies are available."""
    missing = []

    # Check required packages using find_spec
    packages = [
        ("PyQt6", "PyQt6"),
        ("PIL", "pillow"),
        ("mss", "mss"),
        ("keyboard", "keyboard"),
        ("deep_translator", "deep-translator"),
    ]

    for module_name, package_name in packages:
        if find_spec(module_name) is None:
            missing.append(package_name)

    if missing:
        print("Missing required dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nInstall with: pip install " + " ".join(missing))
        return False

    return True


def check_ocr():
    """Check OCR availability and print status."""
    from n1_translate.core.ocr_engine import get_ocr_manager

    ocr = get_ocr_manager()
    available = ocr.get_available_engines()

    if not available:
        print("\nWarning: No OCR engine available!")
        print("Please install Tesseract OCR:")
        print("  Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
        print("  Or use Windows 10/11 built-in OCR (requires winrt package)")
        return False

    print(f"OCR engines available: {', '.join(available)}")
    print(f"Using: {ocr.get_current_engine_name()}")
    return True


def main():
    """Main entry point."""
    # Check Python version
    if sys.version_info < (3, 9):
        print("Python 3.9 or higher is required")
        sys.exit(1)

    # Check dependencies
    if not check_dependencies():
        sys.exit(1)

    # Check OCR
    check_ocr()

    # Import and run the application
    from n1_translate.ui.main_window import run_app

    print("\nStarting N1 Windows Translate...")
    print("Use Ctrl+Shift+T to toggle translation")
    print("Use Ctrl+Shift+R to select region")
    print("Use Ctrl+Shift+Q to quit")
    print()

    sys.exit(run_app())


if __name__ == "__main__":
    main()
