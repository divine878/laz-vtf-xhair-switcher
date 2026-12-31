from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from weapon_tweaks import EXPLOSION_KEYS, MUZZLEFLASH_KEY, BRASS_KEY, get_explosion_defaults, \
  get_current_explosion_values, apply_explosion_effects, \
  get_muzzleflash_state, set_muzzleflash_enabled, snapshot_weapon_files

EXPLOSION_LABELS = {
  "ExplosionEffect": "Explosion Effect",
  "ExplosionPlayerEffect": "Explosion Player Effect",
  "ExplosionWaterEffect": "Explosion Water Effect",
}


class WeaponTweaksDialog(QDialog):
  @staticmethod
  def show_dialog(parent, sample_dir, scripts_dir, backup=None):
    instance = WeaponTweaksDialog(parent, sample_dir, scripts_dir, backup)
    value = instance.exec()

    if value == QDialog.DialogCode.Accepted:
      return instance.result_summary

    return None

  def __init__(self, parent, sample_dir, scripts_dir, backup=None):
    super().__init__(parent)

    self.sample_dir = sample_dir
    self.scripts_dir = scripts_dir
    self.backup = backup
    self.result_summary = None

    self.setWindowTitle("Weapon Tweaks")
    self.setFixedSize(360, 420)

    main_layout = QVBoxLayout()

    # --- Section 1: Explosion effects ---
    explosion_group = QGroupBox("Explosion Effects")
    explosion_group.setToolTip(
      "Applies to: Cannon, Grenade Launcher, Stickybomb Launcher,\n"
      "Rocket Launcher, Airstrike, Direct Hit"
    )
    explosion_layout = QVBoxLayout()

    current_values = get_current_explosion_values(scripts_dir)

    self.explosion_inputs = {}

    # Only these are saved, so that other changes don't overwrite weapons with their own explosions
    self.edited_explosions = set()

    for key in EXPLOSION_KEYS:
      explosion_layout.addWidget(QLabel(EXPLOSION_LABELS[key]))

      edit = QLineEdit()
      edit.setText(current_values.get(key, ""))
      edit.setPlaceholderText("Leave blank to leave unchanged")

      edit.textEdited.connect(lambda _, key=key: self.edited_explosions.add(key))

      self.explosion_inputs[key] = edit
      explosion_layout.addWidget(edit)

    self.reset_button = QPushButton("Reset to Default")
    self.reset_button.clicked.connect(self.on_reset_clicked)
    explosion_layout.addWidget(self.reset_button)

    explosion_group.setLayout(explosion_layout)
    main_layout.addWidget(explosion_group)

    # --- Section 2: Firing effects (muzzle flash + shell ejection toggles) ---
    firing_group = QGroupBox("Firing Effects")
    firing_group.setToolTip("Applies to every weapon script")
    firing_layout = QVBoxLayout()

    self.muzzle_button = QPushButton()
    self.muzzle_button.setCheckable(True)
    self.muzzle_button.setChecked(get_muzzleflash_state(scripts_dir, [MUZZLEFLASH_KEY], sample_dir))
    self.muzzle_button.setToolTip("Turns the MuzzleFlashParticleEffect line on or off")
    self.muzzle_button.clicked.connect(self.update_toggle_texts)

    self.brass_button = QPushButton()
    self.brass_button.setCheckable(True)
    self.brass_button.setChecked(get_muzzleflash_state(scripts_dir, [BRASS_KEY], sample_dir))
    self.brass_button.setToolTip("Turns the BrassModel (ejected shell casing) line on or off")
    self.brass_button.clicked.connect(self.update_toggle_texts)

    self.update_toggle_texts()

    firing_layout.addWidget(self.muzzle_button)
    firing_layout.addWidget(self.brass_button)
    firing_group.setLayout(firing_layout)
    main_layout.addWidget(firing_group)

    main_layout.addStretch(1)

    # --- Save/Cancel ---
    self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    self.save_button = QPushButton("Save")
    self.button_box.addButton(self.save_button, QDialogButtonBox.ButtonRole.AcceptRole)
    self.save_button.clicked.connect(self.on_save_clicked)
    self.button_box.button(QDialogButtonBox.StandardButton.Cancel).clicked.connect(self.reject)

    main_layout.addWidget(self.button_box)

    self.setLayout(main_layout)

    # Start without a text box active, and let clicking an empty spot leave the one that is
    self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
    self.setFocus()

  def update_toggle_texts(self):
    self.muzzle_button.setText("Muzzle Flash: {}".format("ON" if self.muzzle_button.isChecked() else "OFF"))
    self.brass_button.setText("Shell Ejection: {}".format("ON" if self.brass_button.isChecked() else "OFF"))

  def on_reset_clicked(self):
    defaults = get_explosion_defaults(self.sample_dir)

    for key, edit in self.explosion_inputs.items():
      if key in defaults:
        edit.setText(defaults[key])
        self.edited_explosions.add(key)

  def on_save_clicked(self):
    values = {key: self.explosion_inputs[key].text().strip() for key in self.edited_explosions}
    before = snapshot_weapon_files(self.scripts_dir)
    failed = []
    explosion_files = apply_explosion_effects(self.scripts_dir, values, failed, self.backup)

    muzzle_enabled = self.muzzle_button.isChecked()
    muzzle_files = set_muzzleflash_enabled(self.scripts_dir, muzzle_enabled, [MUZZLEFLASH_KEY], self.sample_dir, failed, self.backup)

    brass_enabled = self.brass_button.isChecked()
    brass_files = set_muzzleflash_enabled(self.scripts_dir, brass_enabled, [BRASS_KEY], self.sample_dir, failed, self.backup)

    # Keep only the files that actually changed, so undo/redo can put them back
    after = snapshot_weapon_files(self.scripts_dir)
    changed = [f for f in after if before.get(f) != after[f]]

    self.result_summary = {
      "undo_before": {f: before[f] for f in changed if f in before},
      "undo_after": {f: after[f] for f in changed},
      "explosion_files": explosion_files,
      "explosion_values": {k: v for k, v in values.items() if v},
      "muzzle_enabled": muzzle_enabled,
      "muzzle_files": muzzle_files,
      "brass_enabled": brass_enabled,
      "brass_files": brass_files,
      "failed_files": failed,
    }

    self.done(QDialog.DialogCode.Accepted)
