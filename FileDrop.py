from PySide6 import QtWidgets, QtCore


class FileDrop(QtWidgets.QWidget):
    filesSelected = QtCore.Signal(list)

    def __init__(self, title: str, *args, **kwargs):
        super().__init__(*args, **kwargs)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel(title))

        button = QtWidgets.QPushButton("&Select File")
        layout.addWidget(button)

        self.setAcceptDrops(True)
        button.clicked.connect(self.openFileDialog)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.openFileDialog()

    def dragLeaveEvent(self, event):
        self._setDropActive(False)

    def dragEnterEvent(self, event):
        self._setDropActive(True)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.filesSelected.emit(
            list(url.toLocalFile() for url in event.mimeData().urls())
        )

    def _setDropActive(self, active: bool):
        self.setProperty("dragActive", active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    @QtCore.Slot()
    def openFileDialog(self):
        selectedFiles = QtWidgets.QFileDialog.getOpenFileNames(
            self, "Select file", "", "Excel Files (*.xlsx)"
        )
        self.filesSelected.emit(selectedFiles[0])
