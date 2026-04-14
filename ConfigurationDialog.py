from PySide6 import QtWidgets, QtCore, QtGui
from openpyxl import Workbook, load_workbook
from Cache import Cache
from openpyxl.worksheet.worksheet import Worksheet
from pathlib import Path


class RowPicker(QtWidgets.QWidget):
    rowSelected = QtCore.Signal(int)

    def __init__(self, rows: list[str], *args, **kwargs):
        super().__init__(*args, **kwargs)
        layout = QtWidgets.QHBoxLayout(self)
        selectorButton = QtWidgets.QPushButton("")
        selectorButton.setIcon(QtGui.QIcon(":resources/color-picker.svg"))
        layout.addWidget(selectorButton)
        comboBox = QtWidgets.QComboBox()
        layout.addWidget(comboBox)
        comboBox.addItems(rows)
        comboBox.setCurrentIndex(-1)
        comboBox.currentIndexChanged.connect(
            lambda: self.selectRow(comboBox.currentIndex())
        )

    def selectRow(self, row: int):
        self.rowSelected.emit(row)
        print("Selected " + str(row))


class ConfigurationDialog(QtWidgets.QDialog):
    def __init__(self, path: Path, src_worksheet: Worksheet, cache: Cache):
        super().__init__()

        def toColNum(col: int) -> str:
            out = ""

            while col > 0:
                rem = col % 26
                out = chr(rem + ord("A") - 1) + out
                col = col // 26
            return out

        self.setWindowTitle("Configure Table")
        self.setWindowModality(QtCore.Qt.ApplicationModal)

        self.topLevel = QtWidgets.QGridLayout(self)

        self.previewTable = QtWidgets.QTableView()
        self.topLevel.addWidget(self.previewTable, 0, 0, 1, 4)
        self.model = QtGui.QStandardItemModel()
        self.previewTable.setModel(self.model)
        rows = [toColNum(i) for i in range(1, src_worksheet.max_column + 1)]
        self.model.setHorizontalHeaderLabels(rows)

        for row in src_worksheet.iter_rows():
            self.model.appendRow(
                [
                    QtGui.QStandardItem(str(row[i].value))
                    for i in range(src_worksheet.max_column)
                ]
            )

        self.topLevel.addWidget(
            QtWidgets.QLabel("Select the proper column for each data entry"), 1, 0, 1, 4
        )

        self.topLevel.addWidget(QtWidgets.QLabel("Registered Name"), 2, 0, 1, 1)
        registeredName = RowPicker(rows)
        registeredName.rowSelected.connect(lambda i: self.recolorRow(i, "#FF0000"))

        self.topLevel.addWidget(registeredName, 3, 0, 1, 1)

        tin = RowPicker(rows)
        self.topLevel.addWidget(QtWidgets.QLabel("TIN"), 2, 1, 1, 1)
        self.topLevel.addWidget(tin, 3, 1, 1, 1)

        address = RowPicker(rows)
        self.topLevel.addWidget(QtWidgets.QLabel("Address"), 2, 2, 1, 1)
        self.topLevel.addWidget(address, 3, 2, 1, 1)

        grossTaxable = RowPicker(rows)
        self.topLevel.addWidget(QtWidgets.QLabel("Gross Taxable"), 2, 3, 1, 1)
        self.topLevel.addWidget(grossTaxable, 3, 3, 1, 1)

        buttons = QtWidgets.QHBoxLayout()
        cancel = QtWidgets.QPushButton("Cancel")
        done = QtWidgets.QPushButton("Done")
        buttons.addWidget(cancel)
        buttons.addWidget(done)
        self.topLevel.addLayout(buttons, 4, 0, 1, 4)
