from PySide6 import QtWidgets, QtCore, QtGui
from openpyxl import Workbook, load_workbook
from Cache import Cache
from openpyxl.worksheet.worksheet import Worksheet
from pathlib import Path
from EditDialog import SheetErrors
import re
import Style


class ColumnPicker(QtWidgets.QWidget):
    columnSelected = QtCore.Signal(int, str)
    selectorMode = QtCore.Signal()
    currentIndex: int

    def __init__(self, rows: list[str], color: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.color = color
        self.currentIndex = None
        layout = QtWidgets.QHBoxLayout(self)
        selectorButton = QtWidgets.QPushButton("")
        selectorButton.setIcon(QtGui.QIcon(":resources/color-picker.svg"))
        layout.addWidget(selectorButton)
        self._comboBox = QtWidgets.QComboBox()
        layout.addWidget(self._comboBox)
        self._comboBox.addItems(rows)
        self._comboBox.setCurrentIndex(-1)
        self._comboBox.currentIndexChanged.connect(
            lambda: self.selectColumn(self._comboBox.currentIndex())
        )
        selectorButton.clicked.connect(lambda: self.selectorMode.emit())

    def selectColumn(self, row: int):
        self.currentIndex = row
        self._comboBox.setCurrentIndex(row)
        self.columnSelected.emit(row, self.color)


class ConfigurationDialog(QtWidgets.QDialog):
    def recolorColumn(self, column: int, color: str | None):
        if color in self._columnColors:
            prev_col = self._columnColors.index(color)
            if (
                self._registeredName.currentIndex == prev_col
                and color != self._registeredName.color
            ):
                self.recolorColumn(prev_col, self._registeredName.color)
            elif self._tin.currentIndex == prev_col and color != self._tin.color:
                self.recolorColumn(prev_col, self._tin.color)
            elif (
                self._address.currentIndex == prev_col and color != self._address.color
            ):
                self.recolorColumn(prev_col, self._address.color)
            elif (
                self._grossTaxable.currentIndex == prev_col
                and color != self._grossTaxable.color
            ):
                self.recolorColumn(prev_col, self._grossTaxable.color)
            else:
                self._columnColors[prev_col] = None
                for i in range(self.model.rowCount()):
                    self.model.item(i, prev_col).setBackground(QtGui.QBrush())
        self._columnColors[column] = color
        col = QtGui.QColor(color)
        for i in range(self.model.rowCount()):
            self.model.item(i, column).setBackground(col)

    _inSelectMode: bool
    _selectedPicker: ColumnPicker

    def enterSelectMode(self, picker: ColumnPicker):
        self._inSelectMode = True
        QtWidgets.QApplication.setOverrideCursor(
            QtGui.QCursor(QtGui.QPixmap(":resources/color-picker.svg"))
        )
        self._selectedPicker = picker

    def leaveSelectMode(self):
        self._inSelectMode = False
        QtWidgets.QApplication.restoreOverrideCursor()

    def tableHovered(self, index: QtCore.QModelIndex):
        if self._inSelectMode:
            self.recolorColumn(
                index.column(), Style.darkTable[self._selectedPicker.color]
            )

    def tableClicked(self, index: QtCore.QModelIndex):
        if self._inSelectMode:
            self._selectedPicker.selectColumn(index.column())
            self.leaveSelectMode()

    def setStart(self, start: int):
        start -= 1
        for col in range(self.model.columnCount()):
            for row in range(start):
                self.model.item(row, col).setForeground(
                    QtGui.QBrush(QtGui.QColor("#90FFFFFF"))
                )
            for row in range(start, self.endInput.value()):
                self.model.item(row, col).setData(None, QtCore.Qt.ForegroundRole)

    def setEnd(self, end: int):
        for col in range(self.model.columnCount()):
            for row in range(self.startInput.value(), end):
                self.model.item(row, col).setData(None, QtCore.Qt.ForegroundRole)
            for row in range(end + 1, self.model.rowCount()):
                self.model.item(row, col).setForeground(
                    QtGui.QBrush(QtGui.QColor("#90FFFFFF"))
                )

    _src_worksheet: Worksheet

    def __init__(self, path: Path, src_worksheet: Worksheet, cache: Cache):
        super().__init__()

        def toColNum(col: int) -> str:
            out = ""

            while col > 0:
                rem = col % 26
                out = chr(rem + ord("A") - 1) + out
                col = col // 26
            return out

        self._inSelectMode = False
        self.setWindowTitle("Configure Table")
        self.setWindowModality(QtCore.Qt.ApplicationModal)

        topLevel = QtWidgets.QGridLayout(self)

        self.previewTable = QtWidgets.QTableView()
        topLevel.addWidget(self.previewTable, 0, 0, 1, 4)
        self.model = QtGui.QStandardItemModel()
        self.previewTable.setModel(self.model)
        columns = [toColNum(i) for i in range(1, src_worksheet.max_column + 1)]
        self._columnColors = [None for _ in columns]
        self.model.setHorizontalHeaderLabels(columns)

        self.previewTable.setMouseTracking(True)
        self.previewTable.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.previewTable.entered.connect(self.tableHovered)
        self.previewTable.clicked.connect(self.tableClicked)

        def formatSheetItem(x) -> str:
            if isinstance(x, int):
                return f"{x}.00"
            elif isinstance(x, float):
                return f"{x:.2f}"
            else:
                return x

        for row in src_worksheet.iter_rows():
            self.model.appendRow(
                [
                    QtGui.QStandardItem(formatSheetItem(row[i].value))
                    for i in range(src_worksheet.max_column)
                ]
            )

        topLevel.addWidget(
            QtWidgets.QLabel("Select the proper column for each data entry"), 1, 0, 1, 4
        )

        self._registeredName = ColumnPicker(columns, Style.red)
        self._registeredName.setObjectName("registeredName")
        topLevel.addWidget(QtWidgets.QLabel("Registered Name"), 2, 0, 1, 1)
        topLevel.addWidget(self._registeredName, 3, 0, 1, 1)
        self._registeredName.columnSelected.connect(self.recolorColumn)
        self._registeredName.selectorMode.connect(
            lambda: self.enterSelectMode(self._registeredName)
        )

        self._tin = ColumnPicker(columns, Style.orange)
        self._tin.setObjectName("tin")
        topLevel.addWidget(QtWidgets.QLabel("TIN"), 2, 1, 1, 1)
        topLevel.addWidget(self._tin, 3, 1, 1, 1)
        self._tin.columnSelected.connect(self.recolorColumn)
        self._tin.selectorMode.connect(lambda: self.enterSelectMode(self._tin))

        self._address = ColumnPicker(columns, Style.yellow)
        self._address.setObjectName("address")
        topLevel.addWidget(QtWidgets.QLabel("Address"), 2, 2, 1, 1)
        topLevel.addWidget(self._address, 3, 2, 1, 1)
        self._address.columnSelected.connect(self.recolorColumn)
        self._address.selectorMode.connect(lambda: self.enterSelectMode(self._address))

        self._grossTaxable = ColumnPicker(columns, Style.green)
        self._grossTaxable.setObjectName("grossTaxable")
        topLevel.addWidget(QtWidgets.QLabel("Gross Taxable"), 2, 3, 1, 1)
        topLevel.addWidget(self._grossTaxable, 3, 3, 1, 1)
        self._grossTaxable.columnSelected.connect(self.recolorColumn)
        self._grossTaxable.selectorMode.connect(
            lambda: self.enterSelectMode(self._grossTaxable)
        )

        topLevel.addWidget(QtWidgets.QLabel("Start:"), 4, 0, 1, 1)
        self.startInput = QtWidgets.QSpinBox()
        self.startInput.setRange(1, self.model.rowCount())
        self.startInput.valueChanged.connect(self.setStart)
        topLevel.addWidget(self.startInput, 4, 1, 1, 1)
        topLevel.addWidget(QtWidgets.QLabel("End:"), 4, 2, 1, 1)
        self.endInput = QtWidgets.QSpinBox()
        self.endInput.setValue(self.model.rowCount())
        self.endInput.setRange(1, self.model.rowCount())
        self.endInput.valueChanged.connect(self.setEnd)
        topLevel.addWidget(self.endInput, 4, 3, 1, 1)

        buttons = QtWidgets.QHBoxLayout()
        cancel = QtWidgets.QPushButton("&Cancel")
        cancel.clicked.connect(self.close)
        done = QtWidgets.QPushButton("&Done")
        done.clicked.connect(self.saveConfiguration)
        buttons.addWidget(cancel)
        buttons.addWidget(done)
        topLevel.addLayout(buttons, 5, 0, 1, 4)

    def _createSheet(self):
        invalidRows = []
        dest_worksheet = Worksheet()
        reg_name_i = self._registeredName.currentIndex
        tin_i = self._tin.currentIndex
        address_i = self._address.currentIndex
        gross_tax_i = self._grossTaxable.currentIndex

        text_regex = re.compile(r"[a-zA-Z0-9 ]+")
        tin_regex = re.compile(r"\d\d\d-\d\d\d-\d\d\d")

        for row in self._src_worksheet.iter_rows():
            errors = []
            if row[reg_name_i].value is None:
                errors.append((SheetErrors.EMPTY, reg_name_i))
            elif not isinstance(row[reg_name_i].value, str):
                errors.append((SheetErrors.WRONGTYPE, reg_name_i))
            else:
                if len(row[reg_name_i].value) > 40:
                    errors.append((SheetErrors.TOOLONG, reg_name_i))
                if text_regex.fullmatch(row[reg_name_i].value) is None:
                    errors.append((SheetErrors.INVALID, reg_name_i))

            if row[tin_i].value is None:
                errors.append(SheetErrors.EMPTY)
            elif not isinstance(row[tin_i].value, str):
                errors.append(SheetErrors.WRONGTYPE)
            else:
                if tin_regex.match(row[tin_i].value) is None:
                    errors.append(SheetErrors.INVALID)

            if row[address_i].value is None:
                errors.append((SheetErrors.EMPTY, address_i))
            elif not isinstance(row[address_i].value, str):
                errors.append((SheetErrors.WRONGTYPE, address_i))
            else:
                if len(row[address_i].value) > 80:
                    errors.append((SheetErrors.TOOLONG, address_i))
                if text_regex.fullmatch(row[address_i].value) is None:
                    errors.append((SheetErrors.INVALID, address_i))

            if row[gross_tax_i].value is None:
                errors.append(SheetErrors.EMPTY)
            elif not isinstance(row[gross_tax_i].value, float) and not isinstance(
                row[gross_tax_i].value, int
            ):
                errors.append(SheetErrors.WRONGTYPE)
        if len(errors) > 0:
            SheetErrors.append((row[0].row, errors))

    def saveConfiguration(self):
        if self._registeredName.currentIndex is None:
            msgBox = QtWidgets.QMessageBox()
            msgBox.setIcon(QtWidgets.QMessageBox.Warning)
            msgBox.setText("Select a column for Registered Name")
            msgBox.exec()
            return
        if self._tin.currentIndex is None:
            msgBox = QtWidgets.QMessageBox()
            msgBox.setIcon(QtWidgets.QMessageBox.Warning)
            msgBox.setText("Select a column for TIN")
            msgBox.exec()
            return
        if self._address.currentIndex is None:
            msgBox = QtWidgets.QMessageBox()
            msgBox.setIcon(QtWidgets.QMessageBox.Warning)
            msgBox.setText("Select a column for Address")
            msgBox.exec()
            return
        if self._grossTaxable.currentIndex is None:
            msgBox = QtWidgets.QMessageBox()
            msgBox.setIcon(QtWidgets.QMessageBox.Warning)
            msgBox.setText("Select a column for Gross Taxable")
            msgBox.exec()
            return
        sheet = self._createSheet()

    def closeEvent(self, event):
        self.leaveSelectMode()
        event.accept()
