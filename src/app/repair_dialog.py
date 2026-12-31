from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from app.dialog import Dialog
from utils import get_association

class RepairDialog(Dialog):
  @staticmethod
  def getWeaponsToRepair(parent, broken, missing, display_type=False):
    """ Show the dialog and return the (broken, missing) weapons the user picked """
    instance = RepairDialog(parent, broken, missing, display_type)

    if instance.exec() == QDialog.DialogCode.Accepted:
      return (instance.get_checked(instance.broken_chkboxes), instance.get_checked(instance.missing_chkboxes))

    return ([], [])

  def __init__(self, parent, broken=[], missing=[], display_type=False):
    super().__init__(parent)

    self.setWindowTitle("Repair Scripts")

    self.display_type = display_type
    self.main_layout = QVBoxLayout()
    self.broken_chkboxes = []
    self.missing_chkboxes = []

    self.button_box = QDialogButtonBox(self)
    self.button_box.accepted.connect(self.accept)
    self.button_box.rejected.connect(self.reject)

    if len(broken) > 0 or len(missing) > 0:
      self.setFixedSize(400, 420)
      self.button_box.setStandardButtons(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok)
      self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Repair")

      self.main_layout.addWidget(self.build_section(
        "Broken Scripts ({})".format(len(broken)),
        "Replaces the whole script and resets its crosshair",
        "No broken scripts found", broken, self.broken_chkboxes
      ))
      self.main_layout.addWidget(self.build_section(
        "Missing Scripts ({})".format(len(missing)),
        "Adds the default script, so the weapon shows up in the list",
        "No missing scripts found", missing, self.missing_chkboxes
      ))
    else:
      self.setFixedSize(260, 100)
      self.button_box.setStandardButtons(QDialogButtonBox.StandardButton.Ok)
      self.main_layout.addWidget(QLabel("No broken or missing scripts found"))

    self.main_layout.addWidget(self.button_box)
    self.setLayout(self.main_layout)

  def build_section(self, title, description, empty_text, weapons, chkboxes):
    """ Build a titled list of weapons with buttons that tick or untick all of them """
    group_box = QGroupBox(title)
    layout = QVBoxLayout()

    if len(weapons) == 0:
      layout.addWidget(QLabel(empty_text), 0, Qt.AlignmentFlag.AlignTop)
      group_box.setLayout(layout)
      return group_box

    scroll_content = QWidget()
    scroll_layout = QVBoxLayout()

    for weapon in weapons:
      chkbox = QCheckBox(self.get_label(weapon))
      chkbox.setProperty("weapon", weapon)
      scroll_layout.addWidget(chkbox)
      chkboxes.append(chkbox)

    scroll_layout.addStretch()
    scroll_content.setLayout(scroll_layout)

    scroll_area = QScrollArea()
    scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll_area.setWidgetResizable(True)
    scroll_area.setWidget(scroll_content)

    select_button = QPushButton("Select All")
    select_button.setAutoDefault(False)
    select_button.clicked.connect(lambda: self.set_all(chkboxes, True))

    deselect_button = QPushButton("Deselect All")
    deselect_button.setAutoDefault(False)
    deselect_button.setEnabled(False)
    deselect_button.clicked.connect(lambda: self.set_all(chkboxes, False))

    # Only usable while something in this section is ticked
    for chkbox in chkboxes:
      chkbox.toggled.connect(lambda: deselect_button.setEnabled(any(x.isChecked() for x in chkboxes)))

    button_layout = QHBoxLayout()
    button_layout.addStretch()
    button_layout.addWidget(select_button)
    button_layout.addWidget(deselect_button)

    description_label = QLabel(description)
    description_label.setWordWrap(True)

    layout.addWidget(description_label)
    layout.addWidget(scroll_area)
    layout.addLayout(button_layout)
    group_box.setLayout(layout)

    return group_box

  def get_label(self, weapon):
    """ Match how weapons are named in the main table """
    data = get_association(weapon) if self.display_type else None

    return "{}: {}".format(data["class"], data["display"]) if data else weapon

  def set_all(self, chkboxes, checked):
    for chkbox in chkboxes:
      chkbox.setChecked(checked)

  def get_checked(self, chkboxes):
    return [x.property("weapon") for x in chkboxes if x.isChecked()]
