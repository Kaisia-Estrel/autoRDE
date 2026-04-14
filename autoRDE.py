#!/usr/bin/env python3

import resources_rc  # noqa: F401

import sys
from PySide6 import QtWidgets, QtCore, QtGui
from ConfigurationDialog import ConfigurationDialog
from Cache import Cache
from FileDrop import FileDrop
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.utils.exceptions import InvalidFileException


def clearLayout(layout: QtWidgets.QLayout):
    while layout.count():
        i = layout.takeAt(0)
        if i.widget():
            i.widget().deleteLater()
        elif i.layout():
            clearLayout(i.layout())


class ClickableWidget(QtWidgets.QWidget):
    clicked = QtCore.Signal(QtGui.QMouseEvent)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def mousePressEvent(self, event: QtGui.QMouseEvent):
        if event.button() == QtCore.Qt.LeftButton:
            self.clicked.emit(event)


class MainWindow(QtWidgets.QWidget):
    _cache: Cache

    _fileQueuePaths: dict[Path, QtWidgets.QHBoxLayout]
    _fileQueueBtnGroup: QtWidgets.QButtonGroup
    _fileQueueLayout: QtWidgets.QVBoxLayout
    _previewTableModel: QtGui.QStandardItemModel

    # Page 0 is the "Import file" page
    # Page 1 is the "Configure file" page
    # Page 2 is the data preview table
    _dataPreviewPanel: QtWidgets.QStackedLayout
    _currentFile: Path | None

    # The name of the worksheet, it is the same between the source workbook
    # and the cache workbook
    _focusedWorksheet: str

    _worksheets: QtWidgets.QWidget
    _worksheetsGroup: QtWidgets.QButtonGroup
    _openWorkbooks = dict[Path, Workbook]

    def focusOnWorksheet(self, worksheet_title: str):
        self._focusedWorksheet = worksheet_title
        if not self._cache.worksheetExists(self._currentFile, worksheet_title):
            self._dataPreviewPanel.setCurrentIndex(1)

    def focusOnFile(self, file: Path):
        if self._currentFile == file:
            return
        self._currentFile = file
        clearLayout(self._worksheets.layout())
        for ws in self._openWorkbooks[file].worksheets:
            button = QtWidgets.QPushButton(ws.title)
            button.setCheckable(True)
            button.clicked.connect(lambda: self.focusOnWorksheet(ws))
            self._worksheets.layout().addWidget(button)
            self._worksheetsGroup.addButton(button)
        self.focusOnWorksheet(self._openWorkbooks[file].active.title)

    def removeFromFileQueue(self, path: Path):
        self._openWorkbooks[path].close()
        self._openWorkbooks.pop(path)
        layout = self._fileQueuePaths[path]
        for i in range(self._fileQueueLayout.count()):
            item = self._fileQueueLayout.itemAt(i)
            if item.layout() is layout:
                self._fileQueuePaths.pop(path)
                self._fileQueueLayout.takeAt(i)
                clearLayout(layout)
                layout.deleteLater()
                break

    def addToFileQueue(self, files: list[str]):
        for file in files:
            path = Path(file).absolute()
            if path not in self._fileQueuePaths:
                try:
                    self._openWorkbooks[path] = load_workbook(path)
                except FileNotFoundError:
                    msgBox = QtWidgets.QMessageBox(self)
                    msgBox.setText(f"File '{path.name}' was not found.")
                    msgBox.setIcon(QtWidgets.QMessageBox.Warning)
                    msgBox.exec()
                    continue
                except InvalidFileException:
                    msgBox = QtWidgets.QMessageBox(self)
                    msgBox.setText(f"File '{path.name}' is not a valid excel file")
                    msgBox.setIcon(QtWidgets.QMessageBox.Warning)
                    msgBox.exec()
                    continue

                button = QtWidgets.QPushButton(path.name)
                button.setCheckable(True)
                button.clicked.connect(lambda: self.focusOnFile(path))
                self._fileQueueBtnGroup.addButton(button)

                deleteButton = QtWidgets.QPushButton("")
                deleteButton.setIcon(QtGui.QIcon(":resources/delete.svg"))
                deleteButton.clicked.connect(lambda: self.removeFromFileQueue(path))
                layout = QtWidgets.QHBoxLayout()
                layout.addWidget(button)
                layout.addWidget(deleteButton)
                self._fileQueueLayout.addLayout(layout)
                self._fileQueuePaths[path] = layout

                if self._currentFile is None:
                    button.setChecked(True)
                    self.focusOnFile(path)

            else:
                msgBox = QtWidgets.QMessageBox(self)
                msgBox.setText(f"{path.name} is already in the queue")
                msgBox.setIcon(QtWidgets.QMessageBox.Warning)
                msgBox.exec()

    def configureActive(self):
        ConfigurationDialog(
            self._currentFile,
            self._openWorkbooks[self._currentFile][self._focusedWorksheet],
            self._cache,
        ).exec()

    def __init__(self, cache: Cache):
        super().__init__()

        self._fileQueuePaths = {}
        self._cache = cache
        self._currentFile = None
        self._focusedWorksheet = None

        self._openWorkbooks = dict()

        topLevel = QtWidgets.QGridLayout(self)
        topLevel.setHorizontalSpacing(24)
        topLevel.setVerticalSpacing(36)

        controls = QtWidgets.QVBoxLayout()
        topLevel.addLayout(controls, 0, 0, 1, 1)

        entryTypesBox = QtWidgets.QGroupBox("Entry Type")
        entryTypes = QtWidgets.QHBoxLayout()
        entryTypesBox.setLayout(entryTypes)

        entryTypeSales = QtWidgets.QRadioButton("Sales")
        entryTypePurchases = QtWidgets.QRadioButton("Purchases")

        entryTypes.addWidget(entryTypeSales)
        entryTypes.addWidget(entryTypePurchases)

        controls.addWidget(entryTypesBox)

        fileInput = FileDrop("Drop or select Excel File")
        fileInput.filesSelected.connect(self.addToFileQueue)
        controls.addWidget(fileInput)

        self._fileQueueBtnGroup = QtWidgets.QButtonGroup()
        self._fileQueueBtnGroup.setExclusive(True)
        self._fileQueueLayout = QtWidgets.QVBoxLayout()
        self._fileQueueLayout.addWidget(QtWidgets.QLabel("Queue"))
        controls.addLayout(self._fileQueueLayout)

        configureButton = QtWidgets.QPushButton("&Configure Sheet")
        configureButton.clicked.connect(self.configureActive)
        controls.addWidget(configureButton)

        self._dataPreviewPanel = QtWidgets.QStackedLayout()
        topLevel.addLayout(self._dataPreviewPanel, 0, 1, 1, 1)

        # Shows up for unconfigured worksheets
        dataPreviewPage1 = ClickableWidget()
        dataPreviewPage1.clicked.connect(self.configureActive)
        dataPreviewPage1.setLayout(QtWidgets.QVBoxLayout())

        dataPreviewPage1.layout().addWidget(
            QtWidgets.QLabel("Configure sheet to continue")
        )

        configureButton2 = QtWidgets.QPushButton("Configure Sheet")
        configureButton2.clicked.connect(self.configureActive)
        dataPreviewPage1.layout().addWidget(configureButton2)

        dataPreviewPage2 = QtWidgets.QWidget()
        dataPreviewPage2.setLayout(QtWidgets.QVBoxLayout())
        self._previewTableModel = QtGui.QStandardItemModel(0, 5)
        self._previewTableModel.setHorizontalHeaderLabels(
            [
                "Registered Name",
                "TIN",
                "Street",
                "City",
                "Gross Taxable",
            ]
        )
        previewTable = QtWidgets.QTableView()
        previewTable.setModel(self._previewTableModel)
        dataPreviewPage2.layout().addWidget(previewTable)

        self._worksheetsGroup = QtWidgets.QButtonGroup()
        self._worksheetsGroup.setExclusive(True)
        self._worksheets = QtWidgets.QWidget()
        self._worksheets.setLayout(QtWidgets.QHBoxLayout())

        topLevel.addWidget(self._worksheets, 1, 1, 1, 1)
        # dataPreviewPage2.layout().addWidget(self._worksheets)

        page0 = FileDrop("Drop or select an Excel file to start")
        page0.filesSelected.connect(self.addToFileQueue)
        self._dataPreviewPanel.addWidget(page0)
        self._dataPreviewPanel.addWidget(dataPreviewPage1)
        self._dataPreviewPanel.addWidget(dataPreviewPage2)

        status = QtWidgets.QGridLayout()
        topLevel.addLayout(status, 2, 0, 1, 2)

        progress = QtWidgets.QLabel("Row: 1 / 100")
        status.addWidget(progress, 0, 0, 1, 1)

        status.addWidget(QtWidgets.QLabel("From:"), 0, 1, 1, 1)
        fromInput = QtWidgets.QLineEdit()
        status.addWidget(fromInput, 0, 2, 1, 1)

        status.addWidget(QtWidgets.QLabel("To:"), 0, 3, 1, 1)
        toInput = QtWidgets.QLineEdit()
        status.addWidget(toInput, 0, 4, 1, 1)

        runButton = QtWidgets.QPushButton("&Run")
        status.addWidget(runButton, 0, 5, 1, 1)

        progressBar = QtWidgets.QProgressBar(minimum=0, maximum=100)
        progressBar.setTextVisible(False)
        progressBar.setValue(23)
        status.addWidget(progressBar, 1, 0, 1, 6)


def main():
    app = QtWidgets.QApplication([])

    cache = Cache()

    style = QtCore.QFile(":resources/style.qss")
    style.open(QtCore.QFile.ReadOnly | QtCore.QFile.Text)
    app.setStyleSheet(bytes(style.readAll()).decode("UTF-8"))
    style.close()

    widget = MainWindow(cache)
    widget.setWindowTitle("AutoRDE")
    widget.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
