import json
import re
import shutil
import uuid
from pathlib import Path


class CatalogService:
    CATALOG_DIR = Path(r"G:\Share\Raul_Renteria\TCC")
    CATALOG_FILE = CATALOG_DIR / "catalog-data.js"
    IMAGES_DIR = CATALOG_DIR / "ImagesCatalogo"

    @classmethod
    def load_tools(cls) -> list[dict[str, str]]:
        if not cls.CATALOG_FILE.exists():
            raise FileNotFoundError(
                f"No se encontró el archivo:\n{cls.CATALOG_FILE}"
            )

        content = cls.CATALOG_FILE.read_text(encoding="utf-8-sig")

        match = re.search(
            r"window\.CATALOG_DATA\s*=\s*(\[.*\])\s*;?\s*$",
            content,
            re.DOTALL,
        )

        if match is None:
            raise ValueError(
                "El archivo catalog-data.js no tiene el formato esperado."
            )

        try:
            catalog_data = json.loads(match.group(1))
        except json.JSONDecodeError as error:
            raise ValueError(
                f"El archivo catalog-data.js contiene datos inválidos: {error}"
            ) from error

        if not isinstance(catalog_data, list):
            raise ValueError(
                "CATALOG_DATA debe contener una lista de herramientas."
            )

        tools: list[dict[str, str]] = []

        for item in catalog_data:
            if not isinstance(item, dict):
                continue

            tools.append(
                {
                    "name": str(item.get("name", "")).strip(),
                    "description": str(
                        item.get("description", "")
                    ).strip(),
                    "image": str(item.get("image", "")).strip(),
                }
            )

        return tools

    @classmethod
    def add_tool(
        cls,
        name: str,
        description: str,
        source_image_path: str,
    ) -> dict[str, str]:
        clean_name = name.strip()
        clean_description = description.strip()
        source_image = Path(source_image_path)

        if not clean_name:
            raise ValueError(
                "El nombre de la herramienta es obligatorio."
            )

        if not clean_description:
            raise ValueError(
                "La descripción de la herramienta es obligatoria."
            )

        if not source_image_path or not source_image.is_file():
            raise ValueError(
                "Debes seleccionar una imagen válida."
            )

        tools = cls.load_tools()

        duplicate = any(
            tool["name"].casefold() == clean_name.casefold()
            for tool in tools
        )

        if duplicate:
            raise ValueError(
                "Ya existe una herramienta con ese nombre."
            )

        cls.IMAGES_DIR.mkdir(parents=True, exist_ok=True)

        safe_name = cls._make_safe_filename(clean_name)
        unique_suffix = uuid.uuid4().hex[:8]
        extension = source_image.suffix.lower()

        destination_name = (
            f"{safe_name}_{unique_suffix}{extension}"
        )
        destination_path = cls.IMAGES_DIR / destination_name

        try:
            shutil.copy2(source_image, destination_path)

            tool = {
                "name": clean_name,
                "description": clean_description,
                "image": f"ImagesCatalogo/{destination_name}",
            }

            tools.append(tool)
            cls._save_tools(tools)

            return tool

        except Exception:
            if destination_path.exists():
                destination_path.unlink()

            raise

    @classmethod
    def delete_tool(cls, tool_index: int) -> dict[str, str]:
        tools = cls.load_tools()

        if tool_index < 0 or tool_index >= len(tools):
            raise IndexError(
                "La herramienta seleccionada ya no existe."
            )

        deleted_tool = tools.pop(tool_index)

        cls._save_tools(tools)
        cls._delete_local_image_if_unused(
            deleted_tool.get("image", ""),
            tools,
        )

        return deleted_tool

    @classmethod
    def _save_tools(
        cls,
        tools: list[dict[str, str]],
    ) -> None:
        cls.CATALOG_DIR.mkdir(parents=True, exist_ok=True)

        serialized_data = json.dumps(
            tools,
            ensure_ascii=False,
            indent=2,
        )

        content = (
            "window.CATALOG_DATA = "
            f"{serialized_data};\n"
        )

        temporary_file = cls.CATALOG_FILE.with_suffix(".tmp")

        try:
            temporary_file.write_text(
                content,
                encoding="utf-8",
            )
            temporary_file.replace(cls.CATALOG_FILE)
        finally:
            if temporary_file.exists():
                temporary_file.unlink()

    @classmethod
    def _delete_local_image_if_unused(
        cls,
        image_path: str,
        remaining_tools: list[dict[str, str]],
    ) -> None:
        normalized_image = image_path.replace("\\", "/").strip()

        if not normalized_image.startswith("ImagesCatalogo/"):
            return

        image_is_used = any(
            tool.get("image", "").replace("\\", "/").strip()
            == normalized_image
            for tool in remaining_tools
        )

        if image_is_used:
            return

        image_name = Path(normalized_image).name
        local_image_path = cls.IMAGES_DIR / image_name

        if local_image_path.is_file():
            try:
                local_image_path.unlink()
            except OSError:
                pass

    @staticmethod
    def _make_safe_filename(name: str) -> str:
        safe_name = re.sub(
            r"[^a-zA-Z0-9_-]+",
            "_",
            name.strip(),
        )

        safe_name = safe_name.strip("_")

        return safe_name or "herramienta"