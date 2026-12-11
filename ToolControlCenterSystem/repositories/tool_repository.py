from datetime import datetime, timedelta

from database.connection import get_connection


class ToolRepository:
    VALID_STATUSES = {
        "Disponible",
        "Mantenimiento",
        "Calibracion",
        "Danada",
    }

    @staticmethod
    def get_all() -> list[dict]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    serial_number,
                    name,
                    description,
                    status,
                    is_loaned,
                    is_active,
                    last_calibration_date,
                    next_calibration_date
                FROM tools
                WHERE is_active = 1
                ORDER BY name, serial_number
                """
            ).fetchall()

        return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(tool_id: int) -> dict | None:
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    serial_number,
                    name,
                    description,
                    status,
                    is_loaned,
                    is_active,
                    last_calibration_date,
                    next_calibration_date
                FROM tools
                WHERE id = ?
                AND is_active = 1
                """,
                (tool_id,),
            ).fetchone()

        return dict(row) if row else None

    @staticmethod
    def create(
        serial_number: str,
        name: str,
        description: str,
        status: str,
        last_calibration_date: str | None,
        next_calibration_date: str | None,
    ) -> None:
        if status not in ToolRepository.VALID_STATUSES:
            raise ValueError(
                "El estado seleccionado no es válido."
            )

        current_datetime = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO tools (
                    serial_number,
                    name,
                    description,
                    status,
                    is_loaned,
                    is_active,
                    last_calibration_date,
                    next_calibration_date,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, 0, 1, ?, ?, ?, ?)
                """,
                (
                    serial_number.strip(),
                    name.strip(),
                    description.strip(),
                    status,
                    last_calibration_date,
                    next_calibration_date,
                    current_datetime,
                    current_datetime,
                ),
            )

            connection.commit()

    @staticmethod
    def update(
        tool_id: int,
        serial_number: str,
        name: str,
        description: str,
        status: str,
        last_calibration_date: str | None,
        next_calibration_date: str | None,
    ) -> None:
        if status not in ToolRepository.VALID_STATUSES:
            raise ValueError(
                "El estado seleccionado no es válido."
            )

        current_datetime = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        with get_connection() as connection:
            tool = connection.execute(
                """
                SELECT
                    id,
                    is_loaned,
                    is_active
                FROM tools
                WHERE id = ?
                """,
                (tool_id,),
            ).fetchone()

            if tool is None:
                raise ValueError(
                    "No se encontró la herramienta."
                )

            if not bool(tool["is_active"]):
                raise ValueError(
                    "La herramienta está desactivada."
                )

            result = connection.execute(
                """
                UPDATE tools
                SET
                    serial_number = ?,
                    name = ?,
                    description = ?,
                    status = ?,
                    last_calibration_date = ?,
                    next_calibration_date = ?,
                    updated_at = ?
                WHERE id = ?
                AND is_active = 1
                """,
                (
                    serial_number.strip(),
                    name.strip(),
                    description.strip(),
                    status,
                    last_calibration_date,
                    next_calibration_date,
                    current_datetime,
                    tool_id,
                ),
            )

            if result.rowcount != 1:
                raise ValueError(
                    "No se pudo actualizar la herramienta."
                )

            connection.commit()

    @staticmethod
    def update_status(
        tool_id: int,
        status: str,
    ) -> None:
        if status not in ToolRepository.VALID_STATUSES:
            raise ValueError(
                "El estado seleccionado no es válido."
            )

        current_datetime = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        with get_connection() as connection:
            result = connection.execute(
                """
                UPDATE tools
                SET
                    status = ?,
                    updated_at = ?
                WHERE id = ?
                  AND is_active = 1
                  AND is_loaned = 0
                """,
                (
                    status,
                    current_datetime,
                    tool_id,
                ),
            )

            if result.rowcount != 1:
                raise ValueError(
                    "No se encontró la herramienta, "
                    "está desactivada o está prestada."
                )

            connection.commit()

    @staticmethod
    def deactivate(tool_id: int) -> None:
        """
        Desactiva una herramienta sin eliminarla físicamente.
        No permite desactivar herramientas prestadas.
        """
        current_datetime = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        with get_connection() as connection:
            connection.execute("BEGIN IMMEDIATE")

            tool = connection.execute(
                """
                SELECT
                    id,
                    serial_number,
                    is_active,
                    is_loaned
                FROM tools
                WHERE id = ?
                """,
                (tool_id,),
            ).fetchone()

            if tool is None:
                raise ValueError(
                    "No se encontró la herramienta."
                )

            if not bool(tool["is_active"]):
                raise ValueError(
                    "La herramienta ya está desactivada."
                )

            if bool(tool["is_loaned"]):
                raise ValueError(
                    "No se puede eliminar una herramienta "
                    "mientras tenga un préstamo activo."
                )

            active_loan = connection.execute(
                """
                SELECT id
                FROM loans
                WHERE tool_id = ?
                  AND is_active = 1
                LIMIT 1
                """,
                (tool_id,),
            ).fetchone()

            if active_loan is not None:
                raise ValueError(
                    "No se puede eliminar la herramienta "
                    "porque tiene un préstamo activo."
                )

            result = connection.execute(
                """
                UPDATE tools
                SET
                    is_active = 0,
                    updated_at = ?
                WHERE id = ?
                  AND is_active = 1
                  AND is_loaned = 0
                """,
                (
                    current_datetime,
                    tool_id,
                ),
            )

            if result.rowcount != 1:
                raise ValueError(
                    "No se pudo eliminar la herramienta."
                )

            connection.commit()

    @staticmethod
    def get_calibration_alerts() -> list[dict]:
        """
        Obtiene herramientas activas con calibración vencida
        o próxima a vencer dentro de 15 días.
        """
        limit_date = (
            datetime.now() + timedelta(days=15)
        ).strftime("%Y-%m-%d")

        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    serial_number,
                    name,
                    status,
                    next_calibration_date
                FROM tools
                WHERE is_active = 1
                  AND next_calibration_date IS NOT NULL
                  AND next_calibration_date <= ?
                ORDER BY next_calibration_date ASC
                """,
                (limit_date,),
            ).fetchall()

        return [dict(row) for row in rows]

    @staticmethod
    def get_dashboard_metrics() -> dict:
        """
        Obtiene los conteos de herramientas y préstamos
        para el Dashboard.
        """
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    COUNT(*) AS total_tools,
                    SUM(
                        CASE
                            WHEN is_loaned = 1
                            THEN 1
                            ELSE 0
                        END
                    ) AS loaned_tools,
                    SUM(
                        CASE
                            WHEN is_loaned = 0
                             AND status = 'Disponible'
                            THEN 1
                            ELSE 0
                        END
                    ) AS available_tools,
                    SUM(
                        CASE
                            WHEN status = 'Calibracion'
                            THEN 1
                            ELSE 0
                        END
                    ) AS calibration_tools,
                    SUM(
                        CASE
                            WHEN status = 'Mantenimiento'
                            THEN 1
                            ELSE 0
                        END
                    ) AS maintenance_tools,
                    SUM(
                        CASE
                            WHEN status = 'Danada'
                            THEN 1
                            ELSE 0
                        END
                    ) AS damaged_tools
                FROM tools
                WHERE is_active = 1
                """
            ).fetchone()

            pending_loans = connection.execute(
                """
                SELECT COUNT(*) AS count
                FROM loans
                WHERE is_active = 1
                """
            ).fetchone()["count"]

        return {
            "total_tools": row["total_tools"] or 0,
            "loaned_tools": row["loaned_tools"] or 0,
            "available_tools": row["available_tools"] or 0,
            "calibration_tools": (
                row["calibration_tools"] or 0
            ),
            "maintenance_tools": (
                row["maintenance_tools"] or 0
            ),
            "damaged_tools": row["damaged_tools"] or 0,
            "pending_loans": pending_loans or 0,
        }