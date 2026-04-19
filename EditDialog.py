from PySide6 import QtWidgets, QtGui, QtCore
from openpyxl.worksheet.worksheet import Worksheet
import Style
from Cache import Cache
import re

from Utils import (
    SheetError,
    formatSheetItem,
    toColNum,
    validateAddress,
    validateGrossTax,
    validateRegName,
    validateTin,
)


def formatError(err: SheetError) -> str:
    return str(err)


class EditDialog(QtWidgets.QDialog):
    def __init__(
        self,
        # first int is row index (1-indexed, follows openpyxl sheet)
        # second int is column index (0-indexed)
        sheet_errors: dict[int, dict[int, set[SheetError]]],
        sheet: Worksheet,
        cache: Cache,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.sheet_errors = sheet_errors
        self.to_delete = set()
        self.sheet = sheet
        self.cache = cache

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
        self.fix.clicked.connect(
            lambda: self.fixSelection(self.table.selectedIndexes())
        )
        self.fixall = QtWidgets.QPushButton("Fix &All")
        self.fixall.clicked.connect(lambda: self.fixAll())
        self.done_btn = QtWidgets.QPushButton("&Done")
        self.done_btn.clicked.connect(self.saveSheet)
        self.cancel = QtWidgets.QPushButton("&Cancel")
        self.cancel.clicked.connect(self.close)

        self.delete_selected = QtWidgets.QPushButton("D&elete Selected")
        self.delete_selected.clicked.connect(self.deleteSelection)
        self.undelete_selected = QtWidgets.QPushButton("Undelete Selected")
        self.undelete_selected.clicked.connect(self.undeleteSelection)
        self.delete_invalid = QtWidgets.QPushButton("Delete &Invalid")
        self.delete_invalid.clicked.connect(self.deleteInvalid)

        vertical_labels = [x for x in self.sheet_errors.keys()]
        self.sheet_to_widget = dict((x, i) for i, x in enumerate(vertical_labels))
        self.widget_to_sheet = dict((i, x) for i, x in enumerate(vertical_labels))

        for row, errs in self.sheet_errors.items():
            self.model.appendRow(
                [QtGui.QStandardItem(formatSheetItem(x.value)) for x in sheet[row]]
            )
        self.model.setVerticalHeaderLabels([str(x) for x in vertical_labels])

        self.highlightErrors()
        self.model.itemChanged.connect(self.cellEdited)

        toplevel.addWidget(QtWidgets.QLabel("Fix the following "), 0, 0, 1, 3)
        toplevel.addWidget(self.table, 1, 0, 1, 3)

        toplevel.addWidget(self.fix, 2, 0, 1, 1)
        toplevel.addWidget(self.fixall, 2, 1, 1, 2)

        toplevel.addWidget(self.delete_selected, 3, 0, 1, 1)
        toplevel.addWidget(self.undelete_selected, 3, 1, 1, 1)
        toplevel.addWidget(self.delete_invalid, 3, 2, 1, 1)

        toplevel.addWidget(self.cancel, 4, 1, 1, 1)
        toplevel.addWidget(self.done_btn, 4, 2, 1, 1)

    def highlightErrors(self):
        for row, errs in self.sheet_errors.items():
            if self.sheet_to_widget[row] in self.to_delete:
                continue
            for col, err in errs.items():
                cell = self.model.item(self.sheet_to_widget[row], col)
                cell.setBackground(QtGui.QColor(Style.red))
                cell.setToolTip("\n".join(formatError(x) for x in err))

    def cellEdited(self, cell: QtGui.QStandardItem):
        if cell.row() in self.to_delete:
            return
        sheet_cell = toColNum(cell.column() + 1) + str(self.widget_to_sheet[cell.row()])

        # Only call the rest of the function when the table cell
        # has been manually updated
        if cell.text() == str(self.sheet[sheet_cell]):
            return

        new_val = cell.text()

        err = None
        match cell.column():
            case 0:
                err = validateRegName(new_val)
            case 1:
                err = validateTin(new_val)
            case 2:
                err = validateGrossTax(new_val)
            case 3:
                err = validateAddress(new_val)
            case 4:
                err = validateAddress(new_val)
            case _:
                raise Exception("unexpected cell column")

        if len(err) == 0:
            cell.setBackground(QtGui.QBrush())
            cell.setToolTip("")

            try:
                self.sheet_errors[self.widget_to_sheet[cell.row()]].pop(cell.column())
                if len(self.sheet_errors[self.widget_to_sheet[cell.row()]]) == 0:
                    self.sheet_errors.pop(self.widget_to_sheet[cell.row()])

            except KeyError:
                pass

            # column 2 is gross taxable
            if cell.column() == 2:
                new_val = float(new_val)
            self.sheet[sheet_cell] = new_val
        else:
            cell.setBackground(QtGui.QColor(Style.red))
            cell.setToolTip("\n".join(formatError(x) for x in err))
            try:
                self.sheet_errors[self.widget_to_sheet[cell.row()]][cell.column()] = err
            except KeyError:
                self.sheet_errors[self.widget_to_sheet[cell.row()]] = {
                    cell.column(): err
                }

    def fixCell(self, cell_idx: QtCore.QModelIndex):
        errors = None
        try:
            errors = self.sheet_errors[self.widget_to_sheet[cell_idx.row()]][
                cell_idx.column()
            ]
        except KeyError:
            return True

        cell = self.model.itemFromIndex(cell_idx)

        if SheetError.EMPTY in errors:
            return False
        if SheetError.WRONGTYPE in errors:
            return False

        def removeInvalidChars(text):
            return re.sub(r"[^A-Za-z0-9 ]", "", text)

        tin_regex = re.compile(r"(\d\d\d)(\d\d\d)(\d\d\d)")
        match cell_idx.column():
            case 0:
                if SheetError.INVALID in errors:
                    removeInvalidChars(cell.text())
                elif SheetError.TOOLONG in errors:
                    cell.setText(cell.text()[:30])
                else:
                    return False
            case 1:
                if SheetError.INVALID in errors:
                    matches = tin_regex.match(cell.text())
                    if matches is not None:
                        cell.setText(
                            f"{matches.group(1)}-{matches.group(2)}-{matches.group(3)}"
                        )
                    else:
                        return False
            case 2:
                pass
            case 3:
                if SheetError.INVALID in errors:
                    removeInvalidChars(cell.text())
                elif SheetError.TOOLONG in errors:
                    cell.setText(cell.text()[:20])
                else:
                    return False
            case 4:
                if SheetError.INVALID in errors:
                    removeInvalidChars(cell.text())
                elif SheetError.TOOLONG in errors:
                    cell.setText(cell.text()[:20])
                else:
                    return False
            case _:
                raise Exception("unexpected cell column")

        return True

    def fixSelection(self, selection: list[QtCore.QModelIndex]):
        all_fixed = True
        for i in selection:
            all_fixed = self.fixCell(i) and all_fixed

        if not all_fixed:
            msg = QtWidgets.QMessageBox(self)
            msg.setIcon(QtWidgets.QMessageBox.Warning)
            msg.setText("Cannot fix all selected cells")
            msg.exec()

    def fixAll(self):
        all_fixed = True
        for i in range(self.model.rowCount()):
            for j in range(self.model.columnCount()):
                idx = self.model.index(i, j)
                all_fixed = self.fixCell(idx) and all_fixed

        if not all_fixed:
            msg = QtWidgets.QMessageBox(self)
            msg.setIcon(QtWidgets.QMessageBox.Warning)
            msg.setText("Cannot fix all cells")
            msg.exec()

    def deleteRow(self, row: int):
        self.to_delete.add(row)
        for col in range(self.model.columnCount()):
            self.model.item(row, col).setForeground(
                QtGui.QBrush(QtGui.QColor("#90FFFFFF"))
            )
            self.model.item(row, col).setBackground(
                QtGui.QBrush(QtGui.QColor("#555555"))
            )
            self.model.item(row, col).setToolTip("")

    def undeleteRow(self, row: int):
        self.to_delete.remove(row)
        for col in range(self.model.columnCount()):
            self.model.item(row, col).setData(None, QtCore.Qt.ForegroundRole)
            self.model.item(row, col).setBackground(QtGui.QBrush())
        self.highlightErrors()

    def deleteSelection(self):
        for idx in self.table.selectedIndexes():
            if idx.row() not in self.to_delete:
                self.deleteRow(idx.row())

    def undeleteSelection(self):
        for idx in self.table.selectedIndexes():
            if idx.row() in self.to_delete:
                self.undeleteRow(idx.row())

    def deleteInvalid(self):
        for row in self.sheet_errors:
            self.deleteRow(self.sheet_to_widget[row])

    def saveSheet(self):
        remaining_errors = dict(
            (k, v)
            for k, v in self.sheet_errors.items()
            if self.sheet_to_widget[k] not in self.to_delete
            if len(v) > 0
        )

        print(remaining_errors)

        if len(remaining_errors) == 0:
            for row in sorted(self.to_delete, reverse=True):
                sheet_row = self.widget_to_sheet[row]
                self.sheet.delete_rows(sheet_row)
            self.done(QtWidgets.QDialog.DialogCode.Accepted)
        else:
            msg = QtWidgets.QMessageBox(self)
            msg.setIcon(QtWidgets.QMessageBox.Warning)
            msg.setText("Cannot save sheet with errors")
            msg.exec()
