"""Global hotkey management for Windows."""

from typing import Callable, Optional

from n1_translate.config import settings


class HotkeyManager:
    """Manager for global hotkeys using the keyboard library."""

    def __init__(self):
        self._hotkeys: dict[str, tuple[str, Callable]] = {}
        self._is_listening = False
        self._keyboard_module = None

    def _ensure_keyboard(self):
        """Ensure keyboard module is loaded."""
        if self._keyboard_module is None:
            try:
                import keyboard
                self._keyboard_module = keyboard
            except ImportError:
                print("Warning: keyboard module not available")
                return False
        return True

    def register_hotkey(self, name: str, hotkey: str, callback: Callable) -> bool:
        """Register a global hotkey.

        Args:
            name: Unique name for the hotkey
            hotkey: Hotkey combination (e.g., "ctrl+shift+t")
            callback: Function to call when hotkey is pressed

        Returns:
            True if registration was successful
        """
        if not self._ensure_keyboard():
            return False

        try:
            # Unregister existing hotkey with same name
            if name in self._hotkeys:
                self.unregister_hotkey(name)

            # Register new hotkey
            self._keyboard_module.add_hotkey(hotkey, callback, suppress=False)
            self._hotkeys[name] = (hotkey, callback)
            return True

        except Exception as e:
            print(f"Failed to register hotkey '{name}' ({hotkey}): {e}")
            return False

    def unregister_hotkey(self, name: str) -> bool:
        """Unregister a hotkey by name.

        Args:
            name: Name of the hotkey to unregister

        Returns:
            True if unregistration was successful
        """
        if not self._ensure_keyboard():
            return False

        if name not in self._hotkeys:
            return False

        try:
            hotkey, _ = self._hotkeys[name]
            self._keyboard_module.remove_hotkey(hotkey)
            del self._hotkeys[name]
            return True

        except Exception as e:
            print(f"Failed to unregister hotkey '{name}': {e}")
            return False

    def unregister_all(self):
        """Unregister all hotkeys."""
        if not self._ensure_keyboard():
            return

        for name in list(self._hotkeys.keys()):
            self.unregister_hotkey(name)

    def get_registered_hotkeys(self) -> dict[str, str]:
        """Get dictionary of registered hotkey names and their key combinations."""
        return {name: hotkey for name, (hotkey, _) in self._hotkeys.items()}

    def is_hotkey_registered(self, name: str) -> bool:
        """Check if a hotkey is registered."""
        return name in self._hotkeys

    def update_hotkey(self, name: str, new_hotkey: str) -> bool:
        """Update an existing hotkey's key combination.

        Args:
            name: Name of the hotkey to update
            new_hotkey: New key combination

        Returns:
            True if update was successful
        """
        if name not in self._hotkeys:
            return False

        _, callback = self._hotkeys[name]
        return self.register_hotkey(name, new_hotkey, callback)


class AppHotkeyManager:
    """Application-specific hotkey manager with default hotkeys."""

    def __init__(self):
        self._manager = HotkeyManager()
        self._callbacks: dict[str, Optional[Callable]] = {
            "toggle": None,
            "select_region": None,
            "quit": None,
        }

    def set_toggle_callback(self, callback: Callable):
        """Set callback for toggle hotkey."""
        self._callbacks["toggle"] = callback
        self._register_if_callback("toggle", settings.hotkey_toggle)

    def set_select_region_callback(self, callback: Callable):
        """Set callback for select region hotkey."""
        self._callbacks["select_region"] = callback
        self._register_if_callback("select_region", settings.hotkey_select_region)

    def set_quit_callback(self, callback: Callable):
        """Set callback for quit hotkey."""
        self._callbacks["quit"] = callback
        self._register_if_callback("quit", settings.hotkey_quit)

    def _register_if_callback(self, name: str, hotkey: str):
        """Register hotkey if callback is set."""
        callback = self._callbacks.get(name)
        if callback:
            self._manager.register_hotkey(name, hotkey, callback)

    def register_all(self):
        """Register all hotkeys with their current callbacks."""
        if self._callbacks["toggle"]:
            self._manager.register_hotkey(
                "toggle", settings.hotkey_toggle, self._callbacks["toggle"]
            )
        if self._callbacks["select_region"]:
            self._manager.register_hotkey(
                "select_region", settings.hotkey_select_region, self._callbacks["select_region"]
            )
        if self._callbacks["quit"]:
            self._manager.register_hotkey(
                "quit", settings.hotkey_quit, self._callbacks["quit"]
            )

    def unregister_all(self):
        """Unregister all hotkeys."""
        self._manager.unregister_all()

    def get_hotkey_info(self) -> dict[str, str]:
        """Get information about configured hotkeys."""
        return {
            "toggle": settings.hotkey_toggle,
            "select_region": settings.hotkey_select_region,
            "quit": settings.hotkey_quit,
        }


# Singleton instance
_app_hotkey_manager: Optional[AppHotkeyManager] = None


def get_app_hotkey_manager() -> AppHotkeyManager:
    """Get or create the global app hotkey manager."""
    global _app_hotkey_manager
    if _app_hotkey_manager is None:
        _app_hotkey_manager = AppHotkeyManager()
    return _app_hotkey_manager
