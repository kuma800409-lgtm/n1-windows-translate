"""Translation service abstraction supporting multiple backends."""

from abc import ABC, abstractmethod
from typing import Optional

from deep_translator import GoogleTranslator, LibreTranslator, MyMemoryTranslator

from n1_translate.config import SUPPORTED_LANGUAGES, settings


class TranslationService(ABC):
    """Abstract base class for translation services."""

    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate text from source to target language.

        Args:
            text: Text to translate
            source_lang: Source language code
            target_lang: Target language code

        Returns:
            Translated text
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get the name of the translation service."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the service is available."""
        pass

    @abstractmethod
    def get_supported_languages(self) -> dict[str, str]:
        """Get supported languages."""
        pass


class GoogleTranslateService(TranslationService):
    """Google Translate service using deep-translator."""

    def __init__(self):
        self._available: Optional[bool] = None

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate using Google Translate."""
        if not text.strip():
            return ""

        try:
            # Handle auto-detect
            if source_lang == "auto":
                source_lang = "auto"

            translator = GoogleTranslator(source=source_lang, target=target_lang)
            result = translator.translate(text)
            return result if result else ""

        except Exception as e:
            print(f"Google Translate error: {e}")
            return f"[Translation error: {e}]"

    def get_name(self) -> str:
        return "Google Translate"

    def is_available(self) -> bool:
        if self._available is not None:
            return self._available

        try:
            # Test with a simple translation
            translator = GoogleTranslator(source="en", target="es")
            translator.translate("test")
            self._available = True
        except Exception:
            self._available = False

        return self._available

    def get_supported_languages(self) -> dict[str, str]:
        return SUPPORTED_LANGUAGES


class MyMemoryTranslateService(TranslationService):
    """MyMemory translation service."""

    def __init__(self):
        self._available: Optional[bool] = None

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate using MyMemory."""
        if not text.strip():
            return ""

        try:
            # MyMemory doesn't support auto-detect well, default to English
            if source_lang == "auto":
                source_lang = "en"

            translator = MyMemoryTranslator(source=source_lang, target=target_lang)
            result = translator.translate(text)
            return result if result else ""

        except Exception as e:
            print(f"MyMemory Translate error: {e}")
            return f"[Translation error: {e}]"

    def get_name(self) -> str:
        return "MyMemory"

    def is_available(self) -> bool:
        if self._available is not None:
            return self._available

        try:
            translator = MyMemoryTranslator(source="en", target="es")
            translator.translate("test")
            self._available = True
        except Exception:
            self._available = False

        return self._available

    def get_supported_languages(self) -> dict[str, str]:
        return SUPPORTED_LANGUAGES


class LibreTranslateService(TranslationService):
    """LibreTranslate service (requires API endpoint)."""

    def __init__(self, api_url: str = "https://libretranslate.com"):
        self._api_url = api_url
        self._available: Optional[bool] = None

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate using LibreTranslate."""
        if not text.strip():
            return ""

        try:
            translator = LibreTranslator(
                source=source_lang if source_lang != "auto" else "auto",
                target=target_lang,
                base_url=self._api_url,
            )
            result = translator.translate(text)
            return result if result else ""

        except Exception as e:
            print(f"LibreTranslate error: {e}")
            return f"[Translation error: {e}]"

    def get_name(self) -> str:
        return "LibreTranslate"

    def is_available(self) -> bool:
        # LibreTranslate requires a server, assume not available by default
        return False

    def get_supported_languages(self) -> dict[str, str]:
        return SUPPORTED_LANGUAGES


class TranslationManager:
    """Manager for translation services with fallback support."""

    def __init__(self):
        self._services: dict[str, TranslationService] = {}
        self._current_service: Optional[TranslationService] = None
        self._initialize_services()

    def _initialize_services(self):
        """Initialize available translation services."""
        self._services["google"] = GoogleTranslateService()
        self._services["mymemory"] = MyMemoryTranslateService()
        self._services["libre"] = LibreTranslateService()

        # Set current service based on settings
        preferred = settings.translation_service
        if preferred in self._services and self._services[preferred].is_available():
            self._current_service = self._services[preferred]
        else:
            # Fall back to first available service
            for service in self._services.values():
                if service.is_available():
                    self._current_service = service
                    break

    def get_available_services(self) -> list[str]:
        """Get list of available translation service names."""
        return [name for name, service in self._services.items() if service.is_available()]

    def set_service(self, service_name: str) -> bool:
        """Set the current translation service.

        Args:
            service_name: Name of the service to use

        Returns:
            True if service was set successfully
        """
        if service_name in self._services and self._services[service_name].is_available():
            self._current_service = self._services[service_name]
            return True
        return False

    def get_current_service_name(self) -> Optional[str]:
        """Get the name of the current translation service."""
        if self._current_service:
            return self._current_service.get_name()
        return None

    def translate(
        self,
        text: str,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None,
    ) -> str:
        """Translate text using the current service.

        Args:
            text: Text to translate
            source_lang: Source language (defaults to settings)
            target_lang: Target language (defaults to settings)

        Returns:
            Translated text
        """
        if self._current_service is None:
            return "[No translation service available]"

        source = source_lang or settings.source_language
        target = target_lang or settings.target_language

        return self._current_service.translate(text, source, target)

    def get_supported_languages(self) -> dict[str, str]:
        """Get supported languages from current service."""
        if self._current_service:
            return self._current_service.get_supported_languages()
        return SUPPORTED_LANGUAGES


# Singleton instance
_translation_manager: Optional[TranslationManager] = None


def get_translation_manager() -> TranslationManager:
    """Get or create the global translation manager instance."""
    global _translation_manager
    if _translation_manager is None:
        _translation_manager = TranslationManager()
    return _translation_manager
