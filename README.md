# N1 Windows Translate

Real-time screen translation for Windows 10/11. Capture any region of your screen and get instant translations with OCR.

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Demo

![N1 Translate Demo](docs/demo.gif)

**Quick Demo**: Run the demo script to test all components:
```bash
python demo.py        # Run component tests
python demo.py --full # Run full interactive demo
```

## Features

- **Global Hotkey Activation**: Start/stop translation with customizable hotkeys
- **Click-and-Drag Region Selection**: Select any area on any monitor
- **Continuous OCR + Translation**: Real-time translation with 0.5-1 second delay target
- **Multi-Language Support**: Japanese, Chinese (Simplified/Traditional), Korean, English, and European languages
- **Floating Overlay**: Non-intrusive overlay window displaying translated text
- **System Tray Integration**: Runs in background, minimal disruption to games/apps

## Use Cases

- **Game Translation**: Translate game subtitles, UI elements, and dialogue in real-time
- **Web/Document Translation**: Quickly translate web pages, PDFs, or any on-screen text
- **Video/Streaming**: Translate subtitles from videos or live streams
- **Manga/Comics**: Translate text in images and comics

## Requirements

- Windows 10 or Windows 11
- Python 3.9 or higher
- Tesseract OCR (recommended) or Windows 10/11 built-in OCR

## Installation

### 1. Install Python Dependencies

```bash
# Clone the repository
git clone https://github.com/kuma800409-lgtm/n1-windows-translate.git
cd n1-windows-translate

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -e .
```

### 2. Install Tesseract OCR

Download and install Tesseract OCR for Windows:

1. Go to [Tesseract at UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)
2. Download the latest installer (e.g., `tesseract-ocr-w64-setup-5.x.x.exe`)
3. Run the installer
4. **Important**: During installation, select additional languages you need:
   - Japanese (`jpn`)
   - Chinese Simplified (`chi_sim`)
   - Chinese Traditional (`chi_tra`)
   - Korean (`kor`)
   - Any other languages you need

The default installation path is `C:\Program Files\Tesseract-OCR\tesseract.exe`

### 3. Verify Installation

```bash
# Check if Tesseract is installed
tesseract --version

# Run the application
n1-translate
```

## Usage

### Quick Start

1. **Launch the application**:
   ```bash
   n1-translate
   ```

2. **Select a region**: Press `Ctrl+Shift+R` or click "Select Region" button

3. **Start translation**: Press `Ctrl+Shift+T` or click "Start Translation" button

4. **View translations**: The floating overlay will show original text and translation

### Default Hotkeys

| Hotkey | Action |
|--------|--------|
| `Ctrl+Shift+T` | Toggle translation on/off |
| `Ctrl+Shift+R` | Select new region |
| `Ctrl+Shift+Q` | Quit application |

### Configuration

Configure the application through the Settings dialog or environment variables:

```bash
# Environment variables (optional)
set N1_SOURCE_LANGUAGE=auto
set N1_TARGET_LANGUAGE=en
set N1_CAPTURE_INTERVAL_MS=500
set N1_TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Supported Languages

**Source Languages** (OCR):
- Japanese, Chinese (Simplified/Traditional), Korean
- English, Spanish, French, German, Italian, Portuguese
- Russian, Arabic, Hindi, Thai, Vietnamese

**Target Languages** (Translation):
- All major languages supported by Google Translate

## Architecture

```
n1-windows-translate/
├── src/n1_translate/
│   ├── core/
│   │   ├── screen_capture.py   # Fast screen capture using mss
│   │   ├── ocr_engine.py       # OCR abstraction (Tesseract/Windows)
│   │   ├── hotkey_manager.py   # Global hotkey handling
│   │   └── translation_engine.py # Main translation orchestration
│   ├── services/
│   │   └── translation.py      # Translation API integration
│   ├── ui/
│   │   ├── main_window.py      # Main application window
│   │   ├── region_selector.py  # Region selection overlay
│   │   ├── translation_overlay.py # Translation display overlay
│   │   └── settings_dialog.py  # Settings configuration
│   ├── config.py               # Configuration management
│   └── main.py                 # Entry point
└── pyproject.toml              # Project configuration
```

## Performance

Target performance metrics:
- **Screen Capture**: < 10ms
- **OCR Processing**: 100-500ms (depends on region size and text complexity)
- **Translation**: 100-300ms (network dependent)
- **Total End-to-End**: 500-1000ms

Tips for better performance:
- Select smaller regions when possible
- Use a stable internet connection
- Adjust capture interval in settings (default: 500ms)

## Troubleshooting

### OCR Not Working

1. Verify Tesseract is installed: `tesseract --version`
2. Check the installation path in Settings
3. Ensure language packs are installed for your source language

### Hotkeys Not Working

1. Run the application as Administrator (required for global hotkeys in some games)
2. Check if another application is using the same hotkeys
3. Try changing hotkeys in Settings

### Translation Errors

1. Check your internet connection
2. Try switching translation service in Settings
3. Some text may not be recognized correctly by OCR

### Overlay Not Visible

1. Check if overlay is behind other windows
2. Try adjusting overlay opacity in Settings
3. Restart the application

## Development

### Setup Development Environment

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run linting
ruff check src/

# Run type checking
mypy src/

# Run tests
pytest
```

### Building Executable

```bash
# Install PyInstaller
pip install pyinstaller

# Build executable
pyinstaller --onefile --windowed --name "N1Translate" src/n1_translate/main.py
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) - Open source OCR engine
- [deep-translator](https://github.com/nidhaloff/deep-translator) - Translation API wrapper
- [mss](https://github.com/BoboTiG/python-mss) - Fast cross-platform screen capture
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) - GUI framework
