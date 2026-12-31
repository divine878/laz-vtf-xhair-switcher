import copy
import html
import sys
import os
import pickle
import shutil

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from constants.associations import weapon_associations
from constants.ui import PATHSELECT_INVALID_DIALOG_TEXT, PATHSELECT_INVALID_DIALOG_INFO_TEXT, \
  PATHSELECT_INVALID_DIALOG_TITLE
from constants.constants import DATA_FILE_PATH, ASSET_ICON_APP, ASSET_SAMPLE_SCRIPTS, APPLY_SELECTION,\
  APPLY_CLASS, APPLY_SLOT, APPLY_ALL, BULK_APPLY_OPTIONS, ITALIC_TAG, BOLD_TAG, UNSUPPORTED_XHAIR_LOGS, \
  DEFAULT_CROSSHAIRS_FILE, CUSTOM_CROSSHAIRS_FOLDER
from utils import get_association

from utils import change_xhair_in_cfg, prepare_entries, gen_hash, \
  get_xhair_from_cfg, get_xhairs, write_cfg, is_cfg_changed, format_path_by_os, \
  resource_path, initialize_local_storage, get_unsupported_xhairs, \
  get_crosshair_values, set_crosshair_values, get_xhairs_without_vmt
from parser import CfgParser

from app.controls import Controls
from app.logs import Logs
from app.table import Table
from app.top_bar import TopBar
from app.repair_dialog import RepairDialog
from app.weapon_tweaks_dialog import WeaponTweaksDialog
from app.crash_dialog import install_crash_handler, on_crash
from weapon_tweaks import restore_weapon_files


class CrosshairAppOptions:
  def __init__(self):
    self.cfg_path = ''
    self.backup_scripts = False
    self.weapon_display_type = False
    self.custom_apply_groups = {}
    self.history = CrosshairHistory()

    # History of the other crosshair folders, by path. Undoing in the wrong folder would change its scripts
    self.other_histories = {}

  def change_path(self, path):
    """ Switch to another crosshair folder and its own history """
    def get_key(x):
      return os.path.normcase(os.path.abspath(x))

    if self.cfg_path and get_key(path) != get_key(self.cfg_path):
      self.other_histories[get_key(self.cfg_path)] = self.history
      self.history = self.other_histories.pop(get_key(path), None) or CrosshairHistory()

    self.cfg_path = path

class CrosshairHistory:
  def __init__(self):
    self.undo_stack = []
    self.redo_stack = []

  def add_item(self, weapons_list, previous_list, current_list, log="Last action", previous_values=None, current_values=None):
    self.undo_stack.append({
      "weapons_list": weapons_list,
      "previous_list": previous_list,
      "current_list": current_list,
      "previous_values": previous_values,
      "current_values": current_values,
      "log": log
    })

    self.redo_stack = []

  def add_file_item(self, before, after, log="Last action"):
    """ History entry for changes made straight to script files (Weapon Tweaks) """
    self.undo_stack.append({
      "type": "files",
      "before": before,
      "after": after,
      "log": log
    })

    self.redo_stack = []

  def undo(self):
    if len(self.undo_stack) == 0:
      return None

    last_action = self.undo_stack.pop()
    self.redo_stack.append(last_action)

    return last_action

  def redo(self):
    if len(self.redo_stack) == 0:
      return None

    last_undid = self.redo_stack.pop()
    self.undo_stack.append(last_undid)

    return last_undid


class CrosshairApp(QApplication):
  OptionSignal = pyqtSignal(str, object)
  ApplySignal = pyqtSignal(str, str)
  WeaponSelectSignal = pyqtSignal(list)
  CrosshairChangeSignal = pyqtSignal(str)
  UndoRedoSignal = pyqtSignal(bool)
  LogSignal = pyqtSignal(str)
  PathChangeSignal = pyqtSignal()
  RepairScriptsSignal = pyqtSignal()
  WeaponTweaksSignal = pyqtSignal()
  RefreshSignal = pyqtSignal()

  def __init__(self):
    super().__init__([])

    self.window = QMainWindow()
    self.window.setWindowTitle('VTF Crosshair Changer')
    self.window.setGeometry(100, 100, 800, 400)
    self.window.move(60, 15)
    self.window.setWindowIcon(QIcon(resource_path(ASSET_ICON_APP)))

    self.wid = QWidget(self.window)
    self.window.setCentralWidget(self.wid)

    self.xhairs = []
    self.selected_items = []
    self.logs = []

    self.backup_hash = gen_hash()
    self.new_backups = []
    self.failed_backups = []

    self.options = CrosshairAppOptions()
    self.retrieve_options()

    if (not self.options.cfg_path or len(self.options.cfg_path) == 0):
      self.handle_path_select()

    self.build_gui()
    self.parser = CfgParser()

    self.initialize()

    self.OptionSignal.connect(self.on_option_changed)
    self.ApplySignal.connect(self.on_apply)
    self.WeaponSelectSignal.connect(self.on_weapon_selected)
    self.CrosshairChangeSignal.connect(self.on_xhair_selected)
    self.UndoRedoSignal.connect(self.on_undo_redo)
    self.LogSignal.connect(self.add_log)
    self.PathChangeSignal.connect(self.on_path_change)
    self.RepairScriptsSignal.connect(self.repair_scripts)
    self.WeaponTweaksSignal.connect(self.open_weapon_tweaks)
    self.RefreshSignal.connect(self.refresh)

    self.exec()
    self.write_options()

  def populate_table(self):
    self.table.populate(self.parser.cfgs, self.options.weapon_display_type)

  def initialize(self):
    xhairs_path = "{}/materials/vgui/replay/thumbnails".format(self.options.cfg_path)
    xhairs = get_xhairs(xhairs_path)

    # TF2 can't show these, so they can't be picked either
    self.hidden_xhairs = get_unsupported_xhairs(xhairs)
    self.xhairs = [x for x in xhairs if x["name"] not in self.hidden_xhairs]

    initialize_local_storage()
    self.parse_cfgs()
    failed_previews = self.controls.generate_previews(self.xhairs)

    self.log_failed("open", self.unreadable_scripts)

    if self.skipped_scripts:
      self.add_log("Left out so that nothing in them gets lost, because the app can't read every line. Put each setting on its own line: {}".format(ITALIC_TAG).format(
        ", ".join("{} ({})".format(name, html.escape(line)) for name, line in self.skipped_scripts.items())))

    if failed_previews:
      self.add_log("Couldn't create a preview for {}".format(ITALIC_TAG).format(", ".join(failed_previews)))

    for reason, log in UNSUPPORTED_XHAIR_LOGS.items():
      names = [name for name, hidden_reason in self.hidden_xhairs.items() if hidden_reason == reason]

      if names:
        self.add_log("{}: {}".format(log, ITALIC_TAG).format(", ".join(names)))

    without_vmt = get_xhairs_without_vmt(xhairs_path, self.xhairs)

    if without_vmt:
      self.add_log("These crosshairs won't work in TF2 because their .vmt file is missing: {}".format(ITALIC_TAG).format(", ".join(without_vmt)))

    missing = self.get_missing_xhairs()

    if missing:
      self.add_log("These crosshairs are missing, so pick new ones for the weapons that use them: {}".format(ITALIC_TAG).format(
        ", ".join("{} ({})".format(name, ", ".join(weapons)) for name, weapons in missing.items())))

    self.controls.selector.combo.clear()
    self.controls.selector.combo.addItems([x["name"] for x in self.xhairs])
    self.populate_table()
    self.top_bar.path.setText(self.options.cfg_path)

  def get_missing_xhairs(self):
    """ Custom crosshairs that weapons use but aren't in the crosshair folder, as { name: weapons } """
    missing = {}

    for weapon, cfg in self.parser.cfgs.items():
      file = get_crosshair_values(cfg)["file"].replace("\\", "/")

      # TF2's own crosshairs aren't supposed to be in the folder
      if not file.lower().startswith(CUSTOM_CROSSHAIRS_FOLDER):
        continue

      if not os.path.isfile(os.path.join(self.options.cfg_path, "materials", "{}.vtf".format(file))):
        missing.setdefault(get_xhair_from_cfg(cfg), []).append(weapon)

    return missing

  def refresh(self):
    """ Load everything from the crosshair folder again, like restarting the app would """
    xhair = self.controls.selector.combo.currentText()
    old_xhairs = [x["name"] for x in self.xhairs]

    self.logs.clear_logs()
    self.add_log("Refreshed crosshairs and weapon scripts")
    self.table.clearSelection()
    self.initialize()

    # Keep the same crosshair selected if it's still there
    self.controls.selector.combo.setCurrentIndex(max(self.controls.selector.combo.findText(xhair), 0))

    new_xhairs = [x["name"] for x in self.xhairs]
    added = [x for x in new_xhairs if x not in old_xhairs]
    # Ones that are now hidden are still in the folder, and already have their own message
    removed = [x for x in old_xhairs if x not in new_xhairs and x not in self.hidden_xhairs]

    if added:
      self.add_log("New crosshairs: {}".format(ITALIC_TAG).format(", ".join(added)))

    if removed:
      self.add_log("Removed crosshairs: {}".format(ITALIC_TAG).format(", ".join(removed)))

  def build_gui(self):
    """ Create layout and instantiate all  portions of the UI """
    self.layout = QGridLayout()

    self.logs = Logs()
    self.top_bar = TopBar(self.options.cfg_path)
    self.controls = Controls(self.options, self.xhairs)
    self.table = Table()

    self.controls.generate_previews(self.xhairs)
    self.controls.selector.bulk_combo.addItems(self.options.custom_apply_groups)

    self.layout.addLayout(self.top_bar, 0, 0, 1, 2)
    self.layout.addWidget(self.table, 1, 0)
    self.layout.addLayout(self.controls, 1, 1)
    self.layout.addWidget(self.logs, 2, 0, 1, 2)

    self.wid.setLayout(self.layout)
    self.window.show()


  def modify_weapon(self, weapon, xhair, values=None):
    """ Change the crosshair associated with a weapon in the relevant parsed config, then write to file.
    With values, exactly those are used instead of working them out from the crosshair.
    Returns False if the file couldn't be saved """
    cfg = copy.deepcopy(self.parser.cfgs[weapon])
    xhair_entry = next((x for x in self.xhairs if x["name"] == xhair), None)
    xhair_path = xhair_entry["path"] if xhair_entry else None

    if values:
      set_crosshair_values(cfg, values)
    else:
      change_xhair_in_cfg(cfg, xhair, xhair_path)

    lines = self.parser.reconstruct_cfg(cfg)

    # Applying the crosshair that's already there doesn't change anything, so it doesn't need a backup
    if is_cfg_changed(lines, self.options.cfg_path, weapon) and not self.backup_script("{}.txt".format(weapon)):
      return False

    try:
      write_cfg(lines, self.options.cfg_path, weapon)
    except OSError:
      return False

    self.parser.cfgs[weapon] = cfg
    return True

  def get_default_values(self, weapon, xhair):
    """ The crosshair from the weapon's default script, or None if that's not the given one """
    path = os.path.join(resource_path(ASSET_SAMPLE_SCRIPTS), "{}.txt".format(weapon))

    if not os.path.exists(path):
      return None

    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
      cfg = self.parser.parse_cfg(f.readlines())

    return get_crosshair_values(cfg) if get_xhair_from_cfg(cfg) == xhair else None

  def log_failed(self, action, files):
    """ Tell the user which files couldn't be opened or saved, if there are any """
    if files:
      self.add_log("Couldn't {} {}. Check that the files aren't read-only or open in another program".format(action, ITALIC_TAG).format(", ".join(files)))

  def handle_path_select(self):
    """ Show config path selection dialog and update options with selected path """
    path = str(QFileDialog.getExistingDirectory(self.window, "Select Crosshair Folder"))

    invalid_path = not path or len(path) == 0 or \
      not os.path.isdir("{}/scripts".format(path)) or \
      not os.path.isdir("{}/materials/vgui/replay/thumbnails".format(path))

    if invalid_path:
      if not self.options.cfg_path:
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setText(PATHSELECT_INVALID_DIALOG_TEXT)
        msg.setInformativeText(PATHSELECT_INVALID_DIALOG_INFO_TEXT)
        msg.setWindowTitle(PATHSELECT_INVALID_DIALOG_TITLE)
        msg.setStandardButtons(QMessageBox.StandardButton.Retry | QMessageBox.StandardButton.Close)
        sel = msg.exec()

        if sel == QMessageBox.StandardButton.Retry:
          self.handle_path_select()
        else:
          sys.exit()
    else:
      self.options.change_path(path)


  def parse_cfgs(self):
    """ Parse config files into internal OrderedDict representations """
    cfg_path = self.options.cfg_path

    if (not cfg_path or len(cfg_path) == 0):
      return

    self.entries = prepare_entries("{}/scripts".format(cfg_path))
    self.parser.cfgs = {}
    self.parser.invalid_scripts = []
    self.unreadable_scripts = []

    # Scripts with a line the app can't read, along with the first one. Applying a crosshair would delete it
    self.skipped_scripts = {}

    for entry in self.entries:
      label = entry["name"]

      # Not the same as broken, there may be nothing wrong with what's in it
      if entry["contents"] is None:
        self.unreadable_scripts.append(label)
        continue

      # A script that's too broken to read counts as invalid, so it can still be repaired
      self.parser.unread_lines = []

      try:
        parsed = self.parser.parse_cfg(entry["contents"])
        valid = self.parser.validate_cfg(parsed)
      except Exception:
        valid = False

      if valid and self.parser.unread_lines:
        self.skipped_scripts[label] = self.parser.unread_lines[0]
      elif valid:
        self.parser.cfgs[label] = parsed
      else:
        self.parser.invalid_scripts.append(label)


  def retrieve_options(self):
    """ Retrieve and unpickle stored options from the user directory """
    if os.path.exists(DATA_FILE_PATH):
      with open(DATA_FILE_PATH, "rb") as f:
        try:
          loaded = pickle.load(f)

          for k in loaded.__dict__.keys():
            setattr(self.options, k, getattr(loaded, k))

        except Exception:
          # Start with the default settings if the saved ones are damaged
          pass


  def write_options(self):
    """ Pickle and store options to the user directory """
    try:
      initialize_local_storage()

      with open(DATA_FILE_PATH, "wb") as f:
        pickle.dump(self.options, f)
    except OSError as e:
      QMessageBox.warning(None, "VTF Crosshair Changer", "Couldn't save your settings: {}".format(e.strerror))


  def add_log(self, log):
    self.logs.add_log(log)


  def backup_script(self, filename):
    """ Copy a script into the backup folder before it's changed, if the option is on. Every script is only
    copied the first time, so the backup keeps what it was like when the app was opened.
    Returns False if it couldn't be backed up, so that it can be left alone """
    scripts_path = os.path.join(self.options.cfg_path, "scripts")
    backup_path = os.path.join(scripts_path, "backup_{}".format(self.backup_hash))
    script = os.path.join(scripts_path, filename)
    backup = os.path.join(backup_path, filename)

    if not self.options.backup_scripts or not os.path.exists(script) or os.path.exists(backup):
      return True

    try:
      if not os.path.isdir(backup_path):
        os.mkdir(backup_path)

      # Copied under another name first, so that a half finished copy is never mistaken for a backup
      shutil.copyfile(script, backup + ".tmp")
      os.replace(backup + ".tmp", backup)
    except OSError:
      self.failed_backups.append(filename)
      return False

    self.new_backups.append(filename)
    return True

  def log_saved(self, failed):
    """ Tell the user what was backed up, and which scripts couldn't be backed up or saved """
    if self.new_backups:
      backup_path = os.path.join(self.options.cfg_path, "scripts", "backup_{}".format(self.backup_hash))
      self.add_log("Backed up {} to folder {}".format(ITALIC_TAG, ITALIC_TAG).format(", ".join(self.new_backups), format_path_by_os(backup_path)))

    if self.failed_backups:
      self.add_log("Not changed because they couldn't be backed up: {}".format(ITALIC_TAG).format(", ".join(self.failed_backups)))

    self.log_failed("save", [x for x in failed if x not in self.failed_backups and "{}.txt".format(x) not in self.failed_backups])

    self.new_backups = []
    self.failed_backups = []

  def get_missing_scripts(self):
    """ Weapons the app knows about that have no script in the crosshair folder """
    scripts_dir = os.path.join(self.options.cfg_path, "scripts")
    existing = [x.lower() for x in os.listdir(scripts_dir)] if os.path.isdir(scripts_dir) else []

    return [x for x in weapon_associations if "{}.txt".format(x) not in existing]

  def copy_sample_scripts(self, weapons, overwrite):
    """ Copy the default scripts for the given weapons into the crosshair folder. Returns the ones copied """
    sample_dir = resource_path(ASSET_SAMPLE_SCRIPTS)
    scripts_dir = os.path.join(self.options.cfg_path, "scripts")
    copied = []
    failed = []

    # The scripts folder itself could be missing too
    if weapons and not os.path.isdir(scripts_dir):
      try:
        os.mkdir(scripts_dir)
      except OSError:
        self.add_log("Couldn't create the scripts folder. Check that your crosshair folder still exists and isn't read-only")
        return copied

    for weapon in weapons:
      sample_path = os.path.join(sample_dir, "{}.txt".format(weapon))
      scripts_path = os.path.join(scripts_dir, "{}.txt".format(weapon))

      if not os.path.exists(sample_path) or (os.path.exists(scripts_path) and not overwrite):
        continue

      if not self.backup_script("{}.txt".format(weapon)):
        failed.append(weapon)
        continue

      try:
        shutil.copyfile(sample_path, scripts_path)
      except OSError:
        failed.append(weapon)
        continue

      copied.append(weapon)

    self.log_saved(failed)

    return copied

  def repair_scripts(self):
    broken, missing = RepairDialog.getWeaponsToRepair(
      self.wid, self.parser.invalid_scripts, self.get_missing_scripts(), self.options.weapon_display_type
    )

    repaired = self.copy_sample_scripts(broken, overwrite=True)
    added = self.copy_sample_scripts(missing, overwrite=False)

    if repaired:
      self.add_log("Repaired scripts for {}".format(ITALIC_TAG).format(", ".join(repaired)))

    if added:
      self.add_log("Added missing scripts for {}".format(ITALIC_TAG).format(", ".join(added)))

    if repaired or added:
      self.parse_cfgs()
      self.populate_table()


  def open_weapon_tweaks(self):
    sample_dir = resource_path(ASSET_SAMPLE_SCRIPTS)
    scripts_dir = os.path.join(self.options.cfg_path, "scripts")

    result = WeaponTweaksDialog.show_dialog(self.wid, sample_dir, scripts_dir, self.backup_script)

    if not result:
      return

    self.log_saved(result["failed_files"])

    if result["explosion_files"]:
      values_str = ", ".join("{}={}".format(k, v) for k, v in result["explosion_values"].items())
      self.add_log("Updated explosion effects ({}) for {}".format(values_str, ITALIC_TAG).format(", ".join(result["explosion_files"])))

    if result["muzzle_files"]:
      state = "Enabled" if result["muzzle_enabled"] else "Disabled"
      self.add_log("{} muzzle flash for {}".format(state, ITALIC_TAG).format(", ".join(result["muzzle_files"])))

    if result["brass_files"]:
      state = "Enabled" if result["brass_enabled"] else "Disabled"
      self.add_log("{} shell ejection for {}".format(state, ITALIC_TAG).format(", ".join(result["brass_files"])))

    if result["undo_before"]:
      parts = []

      if result["explosion_files"]:
        parts.append("explosion effects")

      if result["muzzle_files"]:
        parts.append("muzzle flash {}".format("on" if result["muzzle_enabled"] else "off"))

      if result["brass_files"]:
        parts.append("shell ejection {}".format("on" if result["brass_enabled"] else "off"))

      self.options.history.add_file_item(result["undo_before"], result["undo_after"], "Weapon Tweaks ({})".format(", ".join(parts)))

    self.parse_cfgs()
    self.populate_table()


  # --------- CALLBACKS ----------

  def on_option_changed(self, option, new_val):
    """ User has changed an option """

    if not hasattr(self.options, option):
      return

    if option == "weapon_display_type":
      setattr(self.options, option, new_val)
    elif option == "custom_apply_groups":
      (name, weapons) = new_val

      if not weapons:
        self.options.custom_apply_groups.pop(name, None)
      else:
        self.options.custom_apply_groups[name] = weapons

      self.controls.selector.bulk_combo.clear()
      self.controls.selector.bulk_combo.addItems(BULK_APPLY_OPTIONS.keys())
      self.controls.selector.bulk_combo.addItems(self.options.custom_apply_groups)
    else:
      setattr(self.options, option, new_val)

    self.parse_cfgs()
    self.populate_table()


  def on_apply(self, action_type, new_xhair):
    """ User has tried to apply a new crosshair to selected weapon(s) """
    changed = []
    failed = []
    all_weapons = weapon_associations.keys()

    def modify(wep):
      nonlocal changed

      # With several weapons selected, the same one can come up more than once
      if wep not in self.parser.cfgs or wep in failed or wep in [x[0] for x in changed]:
        return

      previous = get_xhair_from_cfg(self.parser.cfgs[wep])
      previous_values = get_crosshair_values(self.parser.cfgs[wep])

      if self.modify_weapon(wep, new_xhair):
        changed += [(wep, previous, previous_values, get_crosshair_values(self.parser.cfgs[wep]))]
      else:
        failed.append(wep)

    if action_type in self.options.custom_apply_groups:
      for wep in self.options.custom_apply_groups[action_type]:
        modify(wep)
    else:
      for weapon in [x[0] for x in self.selected_items]:
        data = get_association(weapon)

        if not data or data["code"] not in self.parser.cfgs:
          continue

        if action_type == APPLY_SELECTION:
          modify(data["code"])

        # These are "class" and "slot", the same names that the weapon list uses
        elif action_type in (APPLY_CLASS, APPLY_SLOT):
          for wep in all_weapons:
            if weapon_associations[wep][action_type] == data[action_type]:
              modify(wep)

        elif action_type == APPLY_ALL:
          for wep in all_weapons:
            modify(wep)

    log = ""
    self.log_saved(failed)

    if len(changed) > 0:
      if len(changed) == len(self.parser.cfgs):
        log = "Changed all weapons to {}".format(BOLD_TAG).format(new_xhair)
      else:
        log = "Changed {} to {}".format(ITALIC_TAG, BOLD_TAG).format(", ".join([x[0] for x in changed]), new_xhair)

      self.add_log(log)
      self.options.history.add_item([x[0] for x in changed], [x[1] for x in changed], [new_xhair] * len(changed), log,
        [x[2] for x in changed], [x[3] for x in changed])
      self.populate_table()

      if self.selected_items:
        self.update_weapon_preview()


  def on_weapon_selected(self, selected_items):
    """ User has selected a weapon in the table """
    self.selected_items = list(zip(selected_items[::2], selected_items[1::2]))

    self.update_weapon_preview()
    self.controls.update_info(selected_items[::2])


  def update_weapon_preview(self):
    """ Preview the crosshair that the selected weapons use now """
    weapons = [x[0] for x in self.selected_items]
    default = self.get_default_position(weapons)

    if default:
      self.controls.show_default_preview(*default)
      return

    codes = [(get_association(x) or {}).get("code") for x in weapons]
    self.controls.update_xhair_preview([get_xhair_from_cfg(self.parser.cfgs[x]) for x in codes if x in self.parser.cfgs])


  def get_default_position(self, weapons):
    """ Where the weapons' TF2 crosshair is in the default crosshairs picture (x, y, width, height),
    or None if they don't all use the same one """
    codes = [(get_association(x) or {}).get("code") for x in weapons]
    values = [get_crosshair_values(self.parser.cfgs[x]) for x in codes if x in self.parser.cfgs]

    if not values or values.count(values[0]) != len(values):
      return None

    if values[0]["file"].replace("\\", "/").lower() != DEFAULT_CROSSHAIRS_FILE:
      return None

    try:
      return tuple(int(values[0][key]) for key in ("x", "y", "width", "height"))
    except (KeyError, ValueError):
      return None


  def on_xhair_selected(self, xhair):
    """ User has selected a crosshair, either through the table or the selector """
    self.controls.update_xhair_preview([xhair])


  def on_undo_redo(self, undo = True):
    """ User has clicked undo or redo """
    item = self.options.history.undo() if undo else self.options.history.redo()

    if not item:
      return

    if item.get("type") == "files":
      scripts_dir = os.path.join(self.options.cfg_path, "scripts")
      files = item["before" if undo else "after"]
      failed = restore_weapon_files(scripts_dir, files, self.backup_script)
      self.log_saved(failed)

      if failed and len(failed) == len(files):
        self.cancel_undo_redo(undo)
        return

      self.add_log("{} `<span style=\"font-style: italic\">{}</span>`".format("Undid" if undo else "Redid", item["log"]))
      self.parse_cfgs()
      self.populate_table()

      if self.selected_items:
        self.update_weapon_preview()

      return

    weapons_list = item["weapons_list"]
    new_list = item["previous_list" if undo else "current_list"]
    values_list = item.get("previous_values" if undo else "current_values")
    log = item["log"]
    failed = []

    for i in range(len(weapons_list)):
      weapon = weapons_list[i]
      xhair = new_list[i]

      if weapon not in self.parser.cfgs:
        continue

      if values_list:
        values = values_list[i]
      elif any(x["name"] == xhair for x in self.xhairs):
        values = None
      else:
        # Saved by an older version, which only remembered the name
        values = self.get_default_values(weapon, xhair)

      if not self.modify_weapon(weapon, xhair, values):
        failed.append(weapon)

    self.log_saved(failed)

    if failed and len(failed) == len(weapons_list):
      self.cancel_undo_redo(undo)
      return

    self.add_log("{} `<span style=\"font-style: italic\">{}</span>`".format("Undid" if undo else "Redid", log))
    self.populate_table()

    if self.selected_items:
      self.update_weapon_preview()

  def cancel_undo_redo(self, undo):
    """ Nothing could be saved, so put the item back to let the user try again """
    if undo:
      self.options.history.redo()
    else:
      self.options.history.undo()

  def on_path_change(self):
    old_path = self.options.cfg_path

    self.handle_path_select()

    if old_path != self.options.cfg_path:
      self.initialize()
      self.add_log('Changed path to {}'.format(ITALIC_TAG).format(self.options.cfg_path))


def show_app():
  install_crash_handler()

  try:
    CrosshairApp()
  except Exception:
    on_crash(*sys.exc_info())
