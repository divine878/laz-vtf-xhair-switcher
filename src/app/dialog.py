from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

class Dialog(QDialog):
  """ A window where pressing Enter does nothing, so changes are only made by clicking a button """

  def __init__(self, parent=None):
    super().__init__(parent)

    # Lets clicking an empty spot leave a text box
    self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

  def showEvent(self, event):
    super().showEvent(event)

    # Qt picks a button for Enter when the window opens, so this can't be done any earlier
    for button in self.findChildren(QPushButton):
      button.setAutoDefault(False)
      button.setDefault(False)

    # Start without a text box or button already active
    self.setFocus()
