from PyQt6.QtWidgets import QFileDialog, QMessageBox


def info(parent, title, message):
    QMessageBox.information(parent, title, message)


def warning(parent, title, message):
    QMessageBox.warning(parent, title, message)


def error(parent, title, message):
    QMessageBox.critical(parent, title, message)


def confirm(parent, title, message, accept_text="Continuar"):
    dialog = QMessageBox(parent)
    dialog.setIcon(QMessageBox.Icon.Question)
    dialog.setWindowTitle(title)
    dialog.setText(message)
    dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    dialog.button(QMessageBox.StandardButton.Yes).setText(accept_text)
    dialog.button(QMessageBox.StandardButton.No).setText("Cancelar")
    return dialog.exec() == QMessageBox.StandardButton.Yes


def open_file(parent, title, file_filter):
    path, _ = QFileDialog.getOpenFileName(parent, title, "", file_filter)
    return path


def save_file(parent, title, default_name, file_filter):
    path, _ = QFileDialog.getSaveFileName(parent, title, default_name, file_filter)
    return path
