import csv
import re
import unicodedata
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

from database.connection import get_connection


class EmployeeImporterService:
    SHEET_NAME = "Budget List"

    DATABASE_COLUMNS = [
        "employee_number",
        "full_name",
        "position",
        "department",
        "area",
        "leader",
        "email",
    ]

    REQUIRED_COLUMNS = {
        1: {
            "letter": "A",
            "field": "employee_number",
            "description": "Número de empleado",
            "accepted_headers": {
                "employee number",
                "employee no",
                "employee id",
                "emp number",
                "emp no",
                "emp id",
                "numero de empleado",
                "numero empleado",
                "no empleado",
                "num empleado",
                "Número",
            },
        },
        2: {
            "letter": "B",
            "field": "full_name",
            "description": "Nombre completo",
            "accepted_headers": {
                "full name",
                "employee name",
                "name",
                "nombre completo",
                "nombre",
                "Nombre",
            },
        },
        3: {
            "letter": "C",
            "field": "position",
            "description": "Puesto",
            "accepted_headers": {
                "position",
                "job position",
                "job title",
                "title",
                "puesto",
                "posicion",
                "Puesto",
            },
        },
        5: {
            "letter": "E",
            "field": "department",
            "description": "Departamento",
            "accepted_headers": {
                "department",
                "dept",
                "departamento",
                "Departamento",
            },
        },
        7: {
            "letter": "G",
            "field": "area",
            "description": "Área",
            "accepted_headers": {
                "area",
                "work area",
                "employee area",
                "Area",
            },
        },
        8: {
            "letter": "H",
            "field": "leader",
            "description": "Supervisor",
            "accepted_headers": {
                "leader",
                "direct leader",
                "supervisor",
                "manager",
                "lider",
                "lider directo",
                "supervisor name",
                "Supervisor",
            },
        },
        16: {
            "letter": "P",
            "field": "email",
            "description": "Correo electrónico",
            "accepted_headers": {
                "email",
                "e mail",
                "email address",
                "mail",
                "correo",
                "correo electronico",
                "Correo",
            },
        },
    }

    @staticmethod
    def clean_value(value: Any) -> str:
        """Convierte un valor de Excel en texto limpio."""
        if value is None:
            return ""

        if isinstance(value, float) and value.is_integer():
            return str(int(value))

        return str(value).strip()

    @staticmethod
    def normalize_header(value: Any) -> str:
        """Normaliza un encabezado para compararlo."""
        if value is None:
            return ""

        normalized = str(value).strip().lower()

        normalized = unicodedata.normalize("NFKD", normalized)
        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(character)
        )

        normalized = re.sub(r"[_\-/]+", " ", normalized)
        normalized = re.sub(r"[^a-z0-9 ]", "", normalized)
        normalized = re.sub(r"\s+", " ", normalized)

        return normalized.strip()

    @staticmethod
    def validate_columns(sheet) -> None:
        """
        Valida que las columnas requeridas existan y tengan el encabezado
        esperado en la primera fila.
        """
        if sheet.max_column < 16:
            raise ValueError(
                "El archivo no contiene todas las columnas requeridas.\n\n"
                f"Se esperaban al menos 16 columnas, hasta la columna P, "
                f"pero se encontraron {sheet.max_column}."
            )

        validation_errors: list[str] = []

        for column_number, configuration in (
            EmployeeImporterService.REQUIRED_COLUMNS.items()
        ):
            header_value = sheet.cell(
                row=1,
                column=column_number,
            ).value

            normalized_header = (
                EmployeeImporterService.normalize_header(header_value)
            )

            accepted_headers = {
                EmployeeImporterService.normalize_header(header)
                for header in configuration["accepted_headers"]
            }

            column_letter = configuration["letter"]
            description = configuration["description"]

            if not normalized_header:
                validation_errors.append(
                    f"Columna {column_letter}: el encabezado está vacío. "
                    f"Se esperaba '{description}'."
                )
                continue

            if normalized_header not in accepted_headers:
                validation_errors.append(
                    f"Columna {column_letter}: se encontró "
                    f"'{EmployeeImporterService.clean_value(header_value)}', "
                    f"pero se esperaba '{description}'."
                )

        if validation_errors:
            error_details = "\n".join(
                f"• {error}" for error in validation_errors
            )

            raise ValueError(
                "La estructura del archivo no corresponde al formato "
                "esperado para la hoja 'Budget List'.\n\n"
                f"{error_details}\n\n"
                "Columnas requeridas:\n"
                "• A: Número de empleado\n"
                "• B: Nombre completo\n"
                "• C: Puesto\n"
                "• E: Departamento\n"
                "• G: Área\n"
                "• H: Supervisor\n"
                "• P: Correo electrónico"
            )

    @staticmethod
    def read_excel_file(excel_path: str) -> pd.DataFrame:
        """
        Lee y limpia los empleados de la hoja 'Budget List'.

        Columnas utilizadas:
        A = Número de empleado
        B = Nombre completo
        C = Puesto
        E = Departamento
        G = Área
        H = Líder/Supervisor
        P = Correo electrónico
        """
        file_path = Path(excel_path)

        if not file_path.exists():
            raise FileNotFoundError(
                f"No se encontró el archivo seleccionado:\n{file_path}"
            )

        workbook = openpyxl.load_workbook(
            file_path,
            data_only=True,
            read_only=True,
        )

        try:
            if EmployeeImporterService.SHEET_NAME not in workbook.sheetnames:
                available_sheets = ", ".join(workbook.sheetnames)

                raise ValueError(
                    f"No se encontró la hoja "
                    f"'{EmployeeImporterService.SHEET_NAME}'.\n\n"
                    f"Hojas disponibles: {available_sheets}"
                )

            sheet = workbook[EmployeeImporterService.SHEET_NAME]

            EmployeeImporterService.validate_columns(sheet)

            cleaned_records: list[dict[str, str]] = []

            for row in sheet.iter_rows(
                min_row=2,
                min_col=1,
                max_col=16,
                values_only=True,
            ):
                if not row or all(value is None for value in row):
                    continue

                employee_number = (
                    EmployeeImporterService.clean_value(row[0])
                )
                full_name = EmployeeImporterService.clean_value(row[1])
                position = EmployeeImporterService.clean_value(row[2])
                department = EmployeeImporterService.clean_value(row[4])
                area = EmployeeImporterService.clean_value(row[6])
                leader = EmployeeImporterService.clean_value(row[7])
                email = EmployeeImporterService.clean_value(row[15]).lower()

                cleaned_records.append(
                    {
                        "employee_number": employee_number,
                        "full_name": full_name,
                        "position": position,
                        "department": department,
                        "area": area,
                        "leader": leader,
                        "email": email,
                    }
                )

            return pd.DataFrame(
                cleaned_records,
                columns=EmployeeImporterService.DATABASE_COLUMNS,
            )

        finally:
            workbook.close()

    @staticmethod
    def process_and_import(
        excel_path: str,
        temp_csv_path: str = "data/cleaned_employees.csv",
    ) -> tuple[int, int]:
        """
        Lee empleados desde Excel, valida las columnas, limpia los datos,
        genera un respaldo CSV e inserta o actualiza los registros en SQLite.

        Retorna:
            tuple[int, int]: Registros insertados y actualizados.
        """
        dataframe = EmployeeImporterService.read_excel_file(excel_path)

        valid_dataframe = dataframe[
            dataframe["employee_number"].str.strip().ne("")
            & dataframe["full_name"].str.strip().ne("")
        ].copy()

        if valid_dataframe.empty:
            raise ValueError(
                "El archivo no contiene empleados válidos.\n\n"
                "Cada empleado debe tener número de empleado y nombre completo."
            )

        valid_dataframe.drop_duplicates(
            subset=["employee_number"],
            keep="last",
            inplace=True,
        )

        cleaned_rows = valid_dataframe.to_dict(orient="records")

        csv_file = Path(temp_csv_path)
        csv_file.parent.mkdir(parents=True, exist_ok=True)

        with csv_file.open(
            mode="w",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=EmployeeImporterService.DATABASE_COLUMNS,
            )

            writer.writeheader()
            writer.writerows(cleaned_rows)

        inserted_count = 0
        updated_count = 0

        with get_connection() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")

                for employee in cleaned_rows:
                    employee_number = employee["employee_number"]
                    full_name = employee["full_name"]
                    position = employee["position"]
                    department = employee["department"]
                    area = employee["area"]
                    leader = employee["leader"]
                    email = employee["email"]

                    existing_employee = connection.execute(
                        """
                        SELECT id
                        FROM employees
                        WHERE employee_number = ?
                        """,
                        (employee_number,),
                    ).fetchone()

                    if existing_employee:
                        connection.execute(
                            """
                            UPDATE employees
                            SET
                                full_name = ?,
                                position = ?,
                                department = ?,
                                area = ?,
                                leader = ?,
                                email = ?,
                                is_active = 1,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE employee_number = ?
                            """,
                            (
                                full_name,
                                position,
                                department,
                                area,
                                leader,
                                email,
                                employee_number,
                            ),
                        )

                        updated_count += 1

                    else:
                        connection.execute(
                            """
                            INSERT INTO employees (
                                employee_number,
                                full_name,
                                position,
                                department,
                                area,
                                leader,
                                email,
                                is_active
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                            """,
                            (
                                employee_number,
                                full_name,
                                position,
                                department,
                                area,
                                leader,
                                email,
                            ),
                        )

                        inserted_count += 1

                connection.commit()

            except Exception:
                connection.rollback()
                raise

        return inserted_count, updated_count