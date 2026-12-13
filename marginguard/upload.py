"""Bounded browser intake. Source files are temporary and never kept in reports."""
import base64
import binascii
from pathlib import Path
import tempfile
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from openpyxl.utils.cell import coordinate_to_tuple
from openpyxl.utils.exceptions import InvalidFileException
from .audit import HEADERS, read_rows, reconcile

MAX_FILE = 2 * 1024 * 1024
MAX_BODY = 9 * 1024 * 1024
MAX_ROWS = 5000
MAX_COLS = 64
MAX_EXPANDED = 16 * 1024 * 1024


def validate_xlsx(path):
    with ZipFile(path) as archive:
        parts = archive.infolist()
        if len(parts) > 400 or len({p.filename for p in parts}) != len(parts):
            raise ValueError("Invalid XLSX package")
        if sum(p.file_size for p in parts) > MAX_EXPANDED:
            raise ValueError("XLSX expands above 16 MB")
        for part in parts:
            if not part.filename.lower().endswith((".xml", ".rels")):
                continue
            data = archive.read(part).decode("utf-8-sig")
            if "\x00" in data or "<!DOCTYPE" in data or "<!ENTITY" in data:
                raise ValueError("XLSX XML declarations are not supported")
            if not part.filename.startswith("xl/worksheets/"):
                continue
            for node in ElementTree.fromstring(data).iter():
                tag = node.tag.rsplit("}", 1)[-1]
                if tag in {"c", "dimension"}:
                    coordinate = node.get("r" if tag == "c" else "ref", "A1").split(":")[-1]
                    row, col = coordinate_to_tuple(coordinate)
                    if row > MAX_ROWS + 1 or col > MAX_COLS:
                        raise ValueError("Worksheet exceeds 5000 rows or 64 columns")
                if tag == "row" and int(node.get("r", "1")) > MAX_ROWS + 1:
                    raise ValueError("Worksheet exceeds 5000 rows")


def inspect_upload(payload):
    if not isinstance(payload, dict) or set(payload) != set(HEADERS):
        raise ValueError("Нужны три файла: заказ, накладная и счёт.")
    parsed = {}
    labels = {"orders": "Заказ", "deliveries": "Накладная", "invoices": "Счёт"}
    with tempfile.TemporaryDirectory(prefix="marginguard-import-") as directory:
        for kind in HEADERS:
            try:
                entry = payload[kind]
                if not isinstance(entry, dict) or set(entry) != {"name", "data"}:
                    raise ValueError("неверный формат загрузки")
                name, encoded = entry["name"], entry["data"]
                extension = Path(name).suffix.lower() if isinstance(name, str) and len(name) <= 255 else ""
                if extension not in {".csv", ".xlsx"}:
                    raise ValueError("поддерживаются только CSV и XLSX")
                if not isinstance(encoded, str) or len(encoded) > ((MAX_FILE + 2) // 3) * 4:
                    raise ValueError("файл больше 2 МиБ")
                raw = base64.b64decode(encoded, validate=True)
                if not 0 < len(raw) <= MAX_FILE:
                    raise ValueError("пустой файл или размер выше 2 МиБ")
                path = Path(directory) / (kind + extension)
                path.write_bytes(raw)
                if extension == ".xlsx":
                    validate_xlsx(path)
                rows = read_rows(path, kind)
                if len(rows) > MAX_ROWS:
                    raise ValueError("больше 5000 строк")
                if not rows:
                    raise ValueError("нет строк данных")
                parsed[kind] = rows
            except (BadZipFile, binascii.Error, UnicodeError, InvalidFileException,
                    ElementTree.ParseError, KeyError, IndexError, TypeError, RuntimeError) as exc:
                raise ValueError(f"{labels[kind]}: повреждённый или неподдерживаемый файл.") from exc
            except ValueError as exc:
                raise ValueError(f"{labels[kind]}: {str(exc)[:220]}") from exc
    return reconcile(parsed)
