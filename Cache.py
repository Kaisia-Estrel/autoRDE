from PySide6.QtCore import QStandardPaths
from pathlib import Path
from pathvalidate import sanitize_filename
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.worksheet import Worksheet
import os


class Cache:
    _cache_location = (
        Path(QStandardPaths.writableLocation(QStandardPaths.CacheLocation)) / "AutoRDE"
    )

    def removeFromCache(self, path: Path):
        os.remove(path)

    def workbookExists(self, file: Path) -> bool:
        return (self._cache_location / sanitize_filename(str(file))).exists()

    def worksheetExists(self, file: Path, sheetname: str) -> bool:
        if not self.workbookExists(file):
            return False
        ws = load_workbook(self._cache_location / sanitize_filename(str(file)))
        return sheetname in ws.sheetnames

    # Returns none if file is not in cache or is otherwise not readable
    def getFromCache(self, file: Path, sheetname: str) -> Worksheet | None:
        try:
            workbook = load_workbook(
                self._cache_location / sanitize_filename(str(file))
            )
            if sheetname not in workbook.sheetnames:
                return None
            return workbook[sheetname]
        except FileNotFoundError:
            return None

    # Returns none if file is not in cache or is otherwise not readable
    def getWorkbookFromCache(self, file: Path) -> Workbook | None:
        try:
            workbook = load_workbook(
                self._cache_location / sanitize_filename(str(file))
            )
            return workbook
        except FileNotFoundError:
            return None

    def cacheAge(self, file: Path) -> float | None:
        return (self._cache_location / sanitize_filename(str(file))).stat().st_mtime

    def addToCache(self, file: Path, src_ws: Worksheet):
        if self.workbookExists(file):
            filename = sanitize_filename(str(file))
            cached_file_loc = self._cache_location / filename
            wb = load_workbook(cached_file_loc)
            if src_ws.title in wb.sheetnames:
                del wb[src_ws.title]
            dest_ws = wb.create_sheet(src_ws.title)
            for row in src_ws.iter_rows():
                for cell in row:
                    dest_ws[cell.coordinate] = cell.value
            wb.save(cached_file_loc)
            wb.close()
        else:
            filename = sanitize_filename(str(file))
            cached_file_loc = self._cache_location / filename
            wb = Workbook()
            dest_ws = wb.create_sheet(src_ws.title)
            for row in src_ws.iter_rows():
                for cell in row:
                    dest_ws[cell.coordinate] = cell.value
            wb.remove(wb.active)
            wb.save(cached_file_loc)
            wb.close()

    def __init__(self):
        if not self._cache_location.exists():
            self._cache_location.mkdir()
        elif not self._cache_location.is_dir():
            os.remove(self._cache_location)
            self._cache_location.mkdir()
