import os
import re

# The 6 weapon scripts that carry explosion effect keys
EXPLOSION_FILES = [
  "tf_weapon_cannon",
  "tf_weapon_grenadelauncher",
  "tf_weapon_pipebomblauncher",
  "tf_weapon_rocketlauncher",
  "tf_weapon_rocketlauncher_airstrike",
  "tf_weapon_rocketlauncher_directhit",
]

EXPLOSION_KEYS = ["ExplosionEffect", "ExplosionPlayerEffect", "ExplosionWaterEffect"]

MUZZLEFLASH_KEY = "MuzzleFlashParticleEffect"
BRASS_KEY = "BrassModel"

# Kept for anything that wants "both firing effects" at once
MUZZLEFLASH_KEYS = [BRASS_KEY, MUZZLEFLASH_KEY]

RE_WEAPON_FILE = re.compile(r'^tf_weapon_[a-zA-Z_]+\.txt$')


def _read_lines(path):
  # newline='' preserves each file's original line endings (\r\n) exactly, untouched
  with open(path, "r", encoding="utf-8", errors="surrogateescape", newline='') as f:
    return f.readlines()


def _write_lines(path, lines):
  with open(path, "w", encoding="utf-8", errors="surrogateescape", newline='') as f:
    f.writelines(lines)


def _explosion_pattern(key):
  # Matches only the `"KEY"   "value"` portion of the line - the surrounding
  # whitespace/newline outside that span is never touched
  return re.compile(r'("{}"\s*)"[^"]*"'.format(re.escape(key)))


def _find_explosion_value(lines, key):
  pattern = _explosion_pattern(key)

  for line in lines:
    m = pattern.search(line)
    if m:
      return m.group(0).split('"')[-2]

  return None


def get_explosion_defaults(sample_dir, reference_weapon="tf_weapon_rocketlauncher"):
  """ Read the default explosion effect values from the bundled sample script """
  path = os.path.join(sample_dir, "{}.txt".format(reference_weapon))

  if not os.path.exists(path):
    return {}

  lines = _read_lines(path)
  defaults = {}

  for key in EXPLOSION_KEYS:
    val = _find_explosion_value(lines, key)
    if val is not None:
      defaults[key] = val

  return defaults


def get_current_explosion_values(scripts_dir, reference_weapon="tf_weapon_rocketlauncher"):
  """ Read the current live values from the user's scripts folder, for prefilling the dialog """
  path = os.path.join(scripts_dir, "{}.txt".format(reference_weapon))

  if not os.path.exists(path):
    return {}

  lines = _read_lines(path)
  values = {}

  for key in EXPLOSION_KEYS:
    val = _find_explosion_value(lines, key)
    if val is not None:
      values[key] = val

  return values


def apply_explosion_effects(scripts_dir, values):
  """
  values: dict of {key: new_value}. Keys with an empty/None value are skipped
  (left unchanged) rather than being blanked out.

  Only rewrites the matching "ExplosionEffect"/"ExplosionPlayerEffect"/"ExplosionWaterEffect"
  lines in each of the 6 target files - everything else in each file (formatting,
  comments, other keys, line endings) is left byte-for-byte untouched.

  Returns the list of weapon files that were actually modified.
  """
  keys_to_apply = {k: v for k, v in values.items() if v}

  if not keys_to_apply:
    return []

  changed_files = []

  for weapon in EXPLOSION_FILES:
    path = os.path.join(scripts_dir, "{}.txt".format(weapon))

    if not os.path.exists(path):
      continue

    lines = _read_lines(path)
    file_changed = False

    for i, line in enumerate(lines):
      new_line = line

      for key, new_value in keys_to_apply.items():
        pattern = _explosion_pattern(key)

        def repl(m, new_value=new_value):
          return '{}"{}"'.format(m.group(1), new_value)

        replaced = pattern.sub(repl, new_line, count=1)

        if replaced != new_line:
          new_line = replaced
          file_changed = True

      lines[i] = new_line

    if file_changed:
      _write_lines(path, lines)
      changed_files.append(weapon)

  return changed_files


def _muzzleflash_prefix_match(line, key):
  """ Matches leading whitespace + optional existing "//" comment, right before the key """
  pattern = r'^(\s*)(//\s*)?(?="{}")'.format(re.escape(key))
  return re.match(pattern, line)


def get_muzzleflash_state(scripts_dir, keys=None):
  """
  Scan all tf_weapon_*.txt files and infer the current overall on/off state of the given
  keys (default: both BrassModel and MuzzleFlashParticleEffect). True = uncommented/on.
  Defaults to True if no matching lines are found anywhere.
  """
  keys = MUZZLEFLASH_KEYS if keys is None else keys
  on_count = 0
  off_count = 0

  if not os.path.isdir(scripts_dir):
    return True

  for filename in os.listdir(scripts_dir):
    if not RE_WEAPON_FILE.match(filename):
      continue

    path = os.path.join(scripts_dir, filename)

    if not os.path.isfile(path):
      continue

    for line in _read_lines(path):
      for key in keys:
        m = _muzzleflash_prefix_match(line, key)
        if m:
          if m.group(2):
            off_count += 1
          else:
            on_count += 1

  if on_count == 0 and off_count == 0:
    return True

  return on_count >= off_count


def set_muzzleflash_enabled(scripts_dir, enabled, keys=None):
  """
  Comment (off) or uncomment (on) the given keys' lines across every tf_weapon_*.txt file
  in scripts_dir. keys defaults to both BrassModel and MuzzleFlashParticleEffect; pass
  [MUZZLEFLASH_KEY] or [BRASS_KEY] to control just one. Only those keys' lines are ever
  touched; everything else in each file is left exactly as-is.

  Returns the list of filenames that were actually modified.
  """
  keys = MUZZLEFLASH_KEYS if keys is None else keys
  changed_files = []

  if not os.path.isdir(scripts_dir):
    return changed_files

  for filename in os.listdir(scripts_dir):
    if not RE_WEAPON_FILE.match(filename):
      continue

    path = os.path.join(scripts_dir, filename)

    if not os.path.isfile(path):
      continue

    lines = _read_lines(path)
    file_changed = False

    for i, line in enumerate(lines):
      for key in keys:
        m = _muzzleflash_prefix_match(line, key)

        if not m:
          continue

        indent, comment = m.group(1), m.group(2)
        rest_of_line = line[m.end():]

        if enabled and comment:
          lines[i] = "{}{}".format(indent, rest_of_line)
          file_changed = True
        elif not enabled and not comment:
          lines[i] = "{}// {}".format(indent, rest_of_line)
          file_changed = True

        line = lines[i]

    if file_changed:
      _write_lines(path, lines)
      changed_files.append(filename)

  return changed_files


def snapshot_weapon_files(scripts_dir):
  """ Raw bytes of every tf_weapon_*.txt in scripts_dir, keyed by filename (used for undo/redo) """
  snapshot = {}

  if not os.path.isdir(scripts_dir):
    return snapshot

  for filename in os.listdir(scripts_dir):
    path = os.path.join(scripts_dir, filename)

    if RE_WEAPON_FILE.match(filename) and os.path.isfile(path):
      with open(path, "rb") as f:
        snapshot[filename] = f.read()

  return snapshot


def restore_weapon_files(scripts_dir, files):
  """ Write back a {filename: bytes} mapping exactly as it was captured """
  for filename, data in files.items():
    if not RE_WEAPON_FILE.match(filename):
      continue

    with open(os.path.join(scripts_dir, filename), "wb") as f:
      f.write(data)
