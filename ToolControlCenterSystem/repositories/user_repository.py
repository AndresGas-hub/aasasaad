import hashlib
from database.connection import get_connection


class UserRepository:
    @staticmethod
    def authenticate(username: str, password_raw: str) -> dict | None:
        """Verifica las credenciales del usuario y retorna sus datos si es válido."""
        password_hash = hashlib.sha256(password_raw.encode("utf-8")).hexdigest()

        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    username,
                    role,
                    is_active
                FROM users
                WHERE LOWER(username) = LOWER(?)
                  AND password_hash = ?
                  AND is_active = 1
                """,
                (username.strip(), password_hash),
            ).fetchone()

            return dict(row) if row else None