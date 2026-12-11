from database.connection import get_connection
from datetime import datetime


class LoanRepository:
    @staticmethod
    def find_tool_by_serial(
        serial_number: str,
    ) -> dict | None:
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    t.id,
                    t.serial_number,
                    t.name,
                    t.description,
                    t.status,
                    t.is_loaned,
                    t.is_active,
                    t.next_calibration_date
                FROM tools AS t
                WHERE UPPER(t.serial_number) = UPPER(?)
                """,
                (serial_number.strip(),),
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_all_active_employees() -> list[dict]:
        """Obtiene todos los empleados activos para el autocompletado."""
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    employee_number,
                    full_name,
                    position,
                    department,
                    area,
                    leader,
                    email
                FROM employees
                WHERE is_active = 1
                ORDER BY full_name
                """
            ).fetchall()

        return [dict(row) for row in rows]

    @staticmethod
    def find_employee_by_number_or_name(
        search_query: str,
    ) -> dict | None:
        """Busca un empleado por número exacto o nombre completo."""
        query_clean = search_query.strip()

        if " - " in query_clean:
            query_clean = query_clean.split(" - ", 1)[0].strip()

        if not query_clean:
            return None

        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    employee_number,
                    full_name,
                    position,
                    department,
                    area,
                    leader,
                    email,
                    is_active
                FROM employees
                WHERE UPPER(employee_number) = UPPER(?)
                OR UPPER(full_name) = UPPER(?)
                LIMIT 1
                """,
                (query_clean, query_clean),
            ).fetchone()

        return dict(row) if row else None

    @staticmethod
    def get_active_loans_count_by_employee(employee_id: int) -> int:
        """Retorna la cantidad de préstamos activos que tiene un empleado."""
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) as active_count
                FROM loans
                WHERE employee_id = ? AND is_active = 1
                """,
                (employee_id,),
            ).fetchone()

            return row["active_count"] if row else 0

    @staticmethod
    def get_active_loan_by_tool(
        tool_id: int,
    ) -> dict | None:
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    l.id,
                    l.tool_id,
                    l.employee_id,
                    l.checkout_at,
                    l.due_date,
                    l.observations,
                    e.employee_number,
                    e.full_name,
                    e.department,
                    t.serial_number,
                    t.name AS tool_name,
                    t.description AS tool_description
                FROM loans AS l
                INNER JOIN employees AS e
                    ON e.id = l.employee_id
                INNER JOIN tools AS t
                    ON t.id = l.tool_id
                WHERE l.tool_id = ?
                    AND l.is_active = 1
                LIMIT 1
                """,
                (tool_id,),
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create_loan(
        tool_id: int,
        employee_number: str,
        observations: str,
        due_date: str | None = None,
    ) -> None:
        normalized_number = employee_number.strip()

        if " - " in normalized_number:
            normalized_number = normalized_number.split(" - ", 1)[0].strip()

        if not normalized_number:
            raise ValueError("El número de empleado es obligatorio.")

        current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with get_connection() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")

                tool = connection.execute(
                    """
                    SELECT
                        id,
                        status,
                        is_loaned,
                        is_active
                    FROM tools
                    WHERE id = ?
                    """,
                    (tool_id,),
                ).fetchone()

                if tool is None:
                    raise ValueError("No se encontró la herramienta.")

                if not bool(tool["is_active"]):
                    raise ValueError("La herramienta está inactiva.")

                if bool(tool["is_loaned"]):
                    raise ValueError("La herramienta ya está prestada.")

                if tool["status"] != "Disponible":
                    raise ValueError(
                        "La herramienta no está disponible para préstamo."
                    )

                employee = connection.execute(
                    """
                    SELECT
                        id,
                        is_active
                    FROM employees
                    WHERE UPPER(employee_number) = UPPER(?)
                    """,
                    (normalized_number,),
                ).fetchone()

                if employee is None:
                    raise ValueError(
                        "No se encontró el empleado en la base de datos. "
                        "Verifica el número de empleado o actualiza la lista desde "
                        "Administración — Importar Empleados."
                    )

                if not bool(employee["is_active"]):
                    raise ValueError(
                        "El empleado está inactivo y no puede recibir préstamos."
                    )

                employee_id = int(employee["id"])

                connection.execute(
                    """
                    INSERT INTO loans (
                        employee_id,
                        tool_id,
                        checkout_at,
                        due_date,
                        is_active,
                        observations
                    )
                    VALUES (?, ?, ?, ?, 1, ?)
                    """,
                    (
                        employee_id,
                        tool_id,
                        current_datetime,
                        due_date,
                        observations.strip() or None,
                    ),
                )

                result = connection.execute(
                    """
                    UPDATE tools
                    SET
                        is_loaned = 1,
                        updated_at = ?
                    WHERE id = ?
                    AND is_loaned = 0
                    AND is_active = 1
                    AND status = 'Disponible'
                    """,
                    (current_datetime, tool_id),
                )

                if result.rowcount != 1:
                    raise ValueError(
                        "La herramienta cambió de estado y no pudo registrarse "
                        "el préstamo."
                    )

                connection.commit()

            except Exception:
                connection.rollback()
                raise

    @staticmethod
    def return_tool(
        loan_id: int,
        observations: str,
    ) -> None:
        current_datetime = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        with get_connection() as connection:
            connection.execute("BEGIN IMMEDIATE")

            loan = connection.execute(
                """
                SELECT id, tool_id, observations, is_active
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()

            if loan is None:
                raise ValueError("No se encontró el préstamo.")

            if not bool(loan["is_active"]):
                raise ValueError("El préstamo ya fue cerrado.")

            original_observations = (loan["observations"] or "").strip()
            return_observations = observations.strip()
            combined_observations = original_observations

            if return_observations:
                return_text = f"Devolución: {return_observations}"
                if combined_observations:
                    combined_observations += f"\n{return_text}"
                else:
                    combined_observations = return_text

            result = connection.execute(
                """
                UPDATE loans
                SET returned_at = ?, is_active = 0, return_status = 'Devuelta', observations = ?
                WHERE id = ? AND is_active = 1
                """,
                (current_datetime, combined_observations or None, loan_id),
            )

            if result.rowcount != 1:
                raise ValueError(
                    "El préstamo ya fue cerrado o cambió mientras se procesaba la devolución."
                )

            connection.execute(
                """
                UPDATE tools
                SET is_loaned = 0, updated_at = ?
                WHERE id = ?
                """,
                (current_datetime, loan["tool_id"]),
            )

            connection.commit()

    @staticmethod
    def get_loan_history(limit: int = 500) -> list[dict]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    l.id,
                    l.checkout_at,
                    l.due_date,
                    l.returned_at,
                    l.return_status,
                    l.observations,
                    e.employee_number,
                    t.serial_number,
                    t.name AS tool_name
                FROM loans AS l
                INNER JOIN employees AS e ON e.id = l.employee_id
                INNER JOIN tools AS t ON t.id = l.tool_id
                WHERE l.is_active = 0
                ORDER BY l.returned_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_recent_loans(limit: int = 100) -> list[dict]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    l.id,
                    l.checkout_at,
                    l.due_date,
                    l.returned_at,
                    l.is_active,
                    l.observations,
                    e.employee_number,
                    t.serial_number,
                    t.name AS tool_name
                FROM loans AS l
                INNER JOIN employees AS e ON e.id = l.employee_id
                INNER JOIN tools AS t ON t.id = l.tool_id
                WHERE l.is_active = 1
                ORDER BY l.checkout_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            return [dict(row) for row in rows]