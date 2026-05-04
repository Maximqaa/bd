# services/auth_service.py
import hashlib
import logging
from typing import Tuple, Optional
from database.connection import Database

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode('utf-8')).hexdigest()

    def authenticate(self, login: str, password: str) -> Tuple[bool, Optional[str]]:
        """
        Возвращает (успех, сообщение_об_ошибке/None).
        """
        query = "SELECT PasswordHash FROM Users WHERE Login = ?"
        rows = self.db.execute_query(query, (login,))
        if not rows:
            logger.warning(f"Пользователь не найден: {login}")
            return False, "Неверный логин или пароль"

        stored_hash = rows[0][0]
        if stored_hash != self._hash_password(password):
            logger.warning(f"Неверный пароль для: {login}")
            return False, "Неверный логин или пароль"

        logger.info(f"Успешный вход: {login}")
        return True, None