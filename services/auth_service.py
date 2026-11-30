"""Role & Permission Abstraction Service.

Manages user authentication and operational permissions (NORMAL USER vs ADMIN).
Emits role_changed signal when the active role transitions.
"""

from enum import Enum
from PySide6.QtCore import QObject, Signal


class UserRole(Enum):
    NORMAL_USER = "NORMAL USER"
    ADMIN = "ADMIN"


class AuthService(QObject):
    """
    Manages current user role and permissions.
    Emits role_changed signal whenever the active role transitions.
    """
    role_changed = Signal(str)

    DEFAULT_ADMIN_PASSWORDS = {"Universal123", "admin"}

    def __init__(self, initial_role: UserRole = UserRole.NORMAL_USER):
        super().__init__()
        self._current_role: UserRole = initial_role

    @property
    def current_role(self) -> UserRole:
        return self._current_role

    def is_admin(self) -> bool:
        return self._current_role == UserRole.ADMIN

    def can_modify_config(self) -> bool:
        return self.is_admin()

    def can_send_tx(self) -> bool:
        return self.is_admin()

    def can_control_actuator(self) -> bool:
        """Only Admin can command actuator angle, jog, or change operating modes."""
        return self.is_admin()

    def can_modify_weather_modes(self) -> bool:
        """Only Admin can modify weather mode thresholds, conflict overrides, or send manual TX."""
        return self.is_admin()

    def can_access_admin_panel(self) -> bool:
        return self.is_admin()

    def login(self, password: str) -> bool:
        """
        Attempts to authenticate as ADMIN using the provided password.
        Returns True on success, False otherwise.
        """
        if password.strip() in self.DEFAULT_ADMIN_PASSWORDS:
            self._current_role = UserRole.ADMIN
            self.role_changed.emit(self._current_role.value)
            return True
        return False

    def logout(self):
        """Reverts active role to NORMAL USER."""
        if self._current_role != UserRole.NORMAL_USER:
            self._current_role = UserRole.NORMAL_USER
            self.role_changed.emit(self._current_role.value)


auth_service = AuthService()
