from PySide6 import QtWidgets, QtGui
from openpyxl.worksheet.worksheet import Worksheet
import Style
from Cache import Cache

from Utils import SheetError, formatSheetItem


class EditDialog(QtWidgets.QDialog):
    def __init__(
        self,
        # first int is row index (1-indexed)
        # second int is column index (0-indexed)
        sheetErrors: list[(int, list[(SheetError, int)])],
        sheet: Worksheet,
        cache: Cache,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        toplevel = QtWidgets.QGridLayout(self)
        self.table = QtWidgets.QTableView()
        self.model = QtGui.QStandardItemModel()

        self.model.setHorizontalHeaderLabels(
            [
                "Registered Name",
                "TIN",
                "Gross Taxable",
                "Substreet",
                "District",
            ]
        )
        self.table.setModel(self.model)

        self.fix = QtWidgets.QPushButton("&Fix Selected")
        self.fixall = QtWidgets.QPushButton("Fix &All")
        self.done_btn = QtWidgets.QPushButton("&Done")

        vertical_labels = []
        for row, errs in sheetErrors:
            rows = [QtGui.QStandardItem(formatSheetItem(x.value)) for x in sheet[row]]
            for err, col in errs:
                rows[col].setBackground(QtGui.QColor(Style.red))
                print(len(rows[col].toolTip))
                # rows[col].setToolTip(str(err))
            self.model.appendRow(rows)
            vertical_labels.append(str(row))
        self.model.setVerticalHeaderLabels(vertical_labels)

        toplevel.addWidget(QtWidgets.QLabel("Fix the following "), 0, 0, 1, 2)
        toplevel.addWidget(self.table, 1, 0, 1, 2)
        toplevel.addWidget(self.fix, 2, 0, 1, 1)
        toplevel.addWidget(self.fixall, 2, 1, 1, 1)
        toplevel.addWidget(self.done_btn, 3, 0, 1, 2)
