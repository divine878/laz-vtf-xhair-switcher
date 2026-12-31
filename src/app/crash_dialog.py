import os
import re
import sys
import traceback

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

class CrashDialog(QDialog):
  def __init__(self, text):
    super().__init__()

    self.setWindowTitle("VTF Crosshair Changer")
    self.resize(600, 300)

    self.text = QPlainTextEdit(text)
    self.text.setReadOnly(True)
    self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
    self.text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

    # What went wrong is at the end, so start there
    self.text.moveCursor(QTextCursor.MoveOperation.End)
    self.text.moveCursor(QTextCursor.MoveOperation.StartOfLine)

    self.copy_button = QPushButton("Copy")
    self.copy_button.clicked.connect(lambda: QApplication.clipboard().setText(text))
    self.close_button = QPushButton("Close")
    self.close_button.clicked.connect(self.accept)

    buttons = QHBoxLayout()
    buttons.addStretch(1)
    buttons.addWidget(self.copy_button)
    buttons.addWidget(self.close_button)

    layout = QVBoxLayout()
    layout.addWidget(self.text)
    layout.addLayout(buttons)
    self.setLayout(layout)


def get_crash_text(exc_type, exc, tb):
  """ The full error, without the name of the user's account in any folder paths """
  text = "".join(traceback.format_exception(exc_type, exc, tb)).strip()

  return re.sub(r"(?i)([a-z]:[\\/]+users[\\/]+|/home/)[^\\/'\"\n]+", r"\1<user>", text)


is_crashing = False

def on_crash(exc_type, exc, tb):
  """ Show the error, then close the app so that it can't carry on in a bad state """
  global is_crashing

  if issubclass(exc_type, SystemExit):
    os._exit(exc.code if isinstance(exc.code, int) else 0)

  # Only the first error matters, anything after it is most likely caused by it
  if is_crashing:
    return

  is_crashing = True

  try:
    app = QApplication.instance() or QApplication([])
    app.restoreOverrideCursor()

    # Windows like the preview progress would stay open on top of this one, stuck
    for window in app.topLevelWidgets():
      if isinstance(window, QDialog):
        window.blockSignals(True)
        window.hide()

    CrashDialog(get_crash_text(exc_type, exc, tb)).exec()
  finally:
    os._exit(1)


def install_crash_handler():
  sys.excepthook = on_crash
