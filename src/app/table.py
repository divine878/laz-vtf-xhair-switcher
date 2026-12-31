from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from src.utils import get_association

from utils import get_app, get_xhair_from_cfg

class Table(QTableWidget):
  def __init__(self):
    super().__init__(0, 2)

    self.setHorizontalHeaderLabels(['Weapon', 'Crosshair'])
    self.verticalHeader().hide()
    self.setColumnWidth(0, self.width() // 2)
    self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    self.setMinimumWidth(400)
    self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
    self.verticalHeader().setDefaultSectionSize(20)
    self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

    self.itemSelectionChanged.connect(
      lambda: get_app().WeaponSelectSignal.emit([x.text() for x in self.selectedItems()])
    )

  def populate(self, cfgs, display_type):
    """ Populate contents of the main table using the parsed configs """
    if len(cfgs) == 0:
      self.setRowCount(0)

    if len(cfgs) > 0:
      header = self.horizontalHeader()

      # Remember whatever sort the user currently has applied (if any) so it
      # can be restored after the rows are rebuilt below
      had_sort = self.isSortingEnabled()
      sort_section = header.sortIndicatorSection()
      sort_order = header.sortIndicatorOrder()

      self.setRowCount(len(cfgs))
      self.setSortingEnabled(False)

      i = 0
      for key, cfg in cfgs.items():
        data = get_association(key)
        label = "{}: {}".format(data["class"], data["display"]) if display_type else key
        self.setItem(i, 0, QTableWidgetItem(label))
        self.setItem(i, 1, QTableWidgetItem(get_xhair_from_cfg(cfg)))
        i += 1

      if had_sort and sort_section >= 0:
        header.setSortIndicator(sort_section, sort_order)
      else:
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)

      self.setSortingEnabled(True)
