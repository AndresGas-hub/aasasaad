from database.connection import get_connection


class IpadLoanRepository:
    @staticmethod
    def get_employee(employee_number: str) -> dict | None:
        employee_number = employee_number.strip()
        if not employee_number:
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
                    email
                FROM employees
                WHERE employee_number = ?
                  AND is_active = 1
                """,
                (employee_number,),
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_loan(serial_number: str, employee_number: str) -> None:
        serial_number = serial_number.strip()
        employee_number = employee_number.strip()

        if not serial_number:
            raise ValueError("El número de serie del iPad es obligatorio.")
        if not employee_number:
            raise ValueError("El número de empleado es obligatorio.")

        with get_connection() as connection:
            employee = connection.execute(
                """
                SELECT id
                FROM employees
                WHERE employee_number = ?
                  AND is_active = 1
                """,
                (employee_number,),
            ).fetchone()

            if not employee:
                raise ValueError("El número de empleado no existe o está inactivo.")

            active_loan = connection.execute(
                """
                SELECT 1
                FROM ipad_loans
                WHERE serial_number = ?
                  AND is_active = 1
                """,
                (serial_number,),
            ).fetchone()

            if active_loan:
                raise ValueError("Este iPad ya tiene un préstamo activo.")

            connection.execute(
                """
                INSERT INTO ipad_loans (
                    serial_number,
                    employee_id
                )
                VALUES (?, ?)
                """,
                (serial_number, employee["id"]),
            )
            connection.commit()

    @staticmethod
    def return_ipad(serial_number: str) -> None:
        serial_number = serial_number.strip()
        if not serial_number:
            raise ValueError("El número de serie del iPad es obligatorio.")

        with get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE ipad_loans
                SET returned_at = CURRENT_TIMESTAMP,
                    is_active = 0
                WHERE serial_number = ?
                  AND is_active = 1
                """,
                (serial_number,),
            )

            if cursor.rowcount == 0:
                raise ValueError("No existe un préstamo activo para este iPad.")

            connection.commit()

    @staticmethod
    def get_active_loans() -> list[dict]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    il.id,
                    il.serial_number,
                    il.checkout_at,
                    e.employee_number,
                    e.full_name,
                    e.department,
                    e.area
                FROM ipad_loans AS il
                INNER JOIN employees AS e
                    ON e.id = il.employee_id
                WHERE il.is_active = 1
                ORDER BY il.checkout_at DESC, il.id DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def count_active_loans() -> int:
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM ipad_loans
                WHERE is_active = 1
                """
            ).fetchone()
            return int(row["total"])
