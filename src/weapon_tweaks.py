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


def _try_read_lines(path):
  """ Same as _read_lines, but returns None for a file that can't be opened """
  try:
    return _read_lines(path)
  except OSError:
    return None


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


def _add_failed(failed, filename):
  if failed is not None and filename not in failed:
    failed.append(filename)


def get_current_explosion_values(scripts_dir, reference_weapon="tf_weapon_rocketlauncher"):
  """ Read the current live values from the user's scripts folder, for prefilling the dialog """
  path = os.path.join(scripts_dir, "{}.txt".format(reference_weapon))

  if not os.path.exists(path):
    return {}

  lines = _try_read_lines(path) or []
  values = {}

  for key in EXPLOSION_KEYS:
    val = _find_explosion_value(lines, key)
    if val is not None:
      values[key] = val

  return values


def apply_explosion_effects(scripts_dir, values, failed=None, backup=None):
  """
  values: dict of {key: new_value}. Keys with an empty/None value are skipped
  (left unchanged) rather than being blanked out.

  Only rewrites the matching "ExplosionEffect"/"ExplosionPlayerEffect"/"ExplosionWaterEffect"
  lines in each of the 6 target files - everything else in each file (formatting,
  comments, other keys, line endings) is left byte-for-byte untouched.

  Returns the list of weapon files that were actually modified. Files that couldn't be
  opened or saved are added to the failed list, if there is one.

  backup is called with the filename before it's changed. The file is left alone if it returns False.
  """
  keys_to_apply = {k: v for k, v in values.items() if v}

  if not keys_to_apply:
    return []

  changed_files = []

  for weapon in EXPLOSION_FILES:
    path = os.path.join(scripts_dir, "{}.txt".format(weapon))

    if not os.path.exists(path):
      continue

    lines = _try_read_lines(path)

    if lines is None:
      _add_failed(failed, "{}.txt".format(weapon))
      continue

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
      if backup and not backup("{}.txt".format(weapon)):
        _add_failed(failed, "{}.txt".format(weapon))
        continue

      try:
        _write_lines(path, lines)
      except OSError:
        _add_failed(failed, "{}.txt".format(weapon))
        continue

      changed_files.append(weapon)

  return changed_files


def _effect_pattern(key):
  """ Matches a firing effect line: optional "//", the key, its value and whatever comes after, quoted or not """
  return re.compile(
    r'^(?P<indent>\s*)(?P<comment>//\s*)?(?P<key>"{0}"|{0}(?![^\s"]))(?P<gap>[ \t]*)'
    r'(?P<value>"[^"]*"|(?!//)[^\s"{{}}]+)?(?P<rest>[ \t]*(?://.*)?)(?P<eol>\r?\n?)$'.format(re.escape(key)),
    re.IGNORECASE
  )


def _match_effect(line, key):
  """ Return the match for a firing effect line, or None if the line is something else """
  m = _effect_pattern(key).match(line)

  if not m:
    return None

  # Without any quotes, a commented line could also just be someone's note that mentions the key
  if m.group("comment") and '"' not in m.group("key") + (m.group("value") or "") \
      and not re.search(r'[_/\\]', m.group("value") or ""):
    return None

  return m


def _effect_value(m):
  return (m.group("value") or "").strip('"').strip()


def _build_effect_line(m, value, commented):
  """ Rebuild the line with quotes around the key and value, keeping everything else as it was """
  rest = m.group("rest")

  # With no value at all, the space before a comment was already counted as the one after the key
  if rest and not m.group("value"):
    rest = " " + rest.lstrip()

  return '{}{}"{}"{}"{}"{}{}'.format(
    m.group("indent"), (m.group("comment") or "// ") if commented else "", m.group("key").strip('"'),
    m.group("gap") or "\t", value, rest, m.group("eol")
  )


def _get_sample_effect(sample_dir, filename, key):
  """ The original value of a firing effect for this weapon, or None if the weapon doesn't have one """
  path = os.path.join(sample_dir, filename.lower())

  if not os.path.isfile(path):
    return None

  for line in _read_lines(path):
    m = _match_effect(line, key)

    if m and _effect_value(m):
      return _effect_value(m)

  return None


def _main_section_keys(lines):
  """ The (line number, lowercase key) of each setting directly inside WeaponData, commented out or not """
  found = []
  depth = 0

  for i, line in enumerate(lines):
    m = re.match(r'^\s*(?://\s*)?"?([a-z0-9_]+)"?[ \t]+"', line, re.IGNORECASE)

    if m and depth == 1:
      found.append((i, m.group(1).lower()))

    # Only count brackets that aren't inside quotes or a comment
    code = re.sub(r'"[^"]*"|//.*', '', line)
    depth += code.count("{") - code.count("}")

  return found


def _find_insert_position(lines, sample_lines, key):
  """ Where a missing setting belongs: right after the setting that comes before it in the sample script """
  existing = {name: i for i, name in _main_section_keys(lines)}
  before = []
  comments = []

  for i, name in _main_section_keys(sample_lines):
    if name == key.lower():
      # Comments right above the setting, e.g. "// Muzzleflash"
      while i > 0 and sample_lines[i - 1].strip().startswith("//"):
        i -= 1
        comments.append(sample_lines[i].strip())
      break
    before.append(name)

  for name in reversed(before):
    if name in existing:
      position = existing[name] + 1

      while position < len(lines) and lines[position].strip() in comments:
        position += 1

      return position

  # Otherwise put it at the top of the main section
  for i, line in enumerate(lines):
    if "{" in re.sub(r'"[^"]*"|//.*', '', line):
      return i + 1

  return None


def _add_missing_effect(lines, sample_dir, filename, key):
  """ Add a firing effect that was deleted from the script. Returns whether it was added """
  value = _get_sample_effect(sample_dir, filename, key)

  if not value or any(_match_effect(line, key) for line in lines):
    return False

  position = _find_insert_position(lines, _read_lines(os.path.join(sample_dir, filename.lower())), key)

  if position is None:
    return False

  previous = lines[position - 1]
  eol = "\r\n" if previous.endswith("\r\n") else "\n"
  indent = re.match(r'[ \t]*', previous).group(0) if "{" not in previous else "\t"
  lines.insert(position, '{}"{}"\t"{}"{}'.format(indent, key, value, eol))

  return True


def get_muzzleflash_state(scripts_dir, keys=None, sample_dir=None):
  """
  Scan all tf_weapon_*.txt files and infer the current overall on/off state of the given
  keys (default: both BrassModel and MuzzleFlashParticleEffect). A line counts as off if it's
  commented out or if its value is empty, which is how comfig.app turns these effects off.
  With sample_dir, lines that the sample script has but the user's script doesn't count as off too.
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

    lines = _try_read_lines(path) or []

    for key in keys:
      matches = [m for m in (_match_effect(line, key) for line in lines) if m]

      for m in matches:
        if m.group("comment") or not _effect_value(m):
          off_count += 1
        else:
          on_count += 1

      if not matches and sample_dir and _get_sample_effect(sample_dir, filename, key):
        off_count += 1

  if on_count == 0 and off_count == 0:
    return True

  return on_count >= off_count


def set_muzzleflash_enabled(scripts_dir, enabled, keys=None, sample_dir=None, failed=None, backup=None):
  """
  Comment (off) or uncomment (on) the given keys' lines across every tf_weapon_*.txt file
  in scripts_dir. keys defaults to both BrassModel and MuzzleFlashParticleEffect; pass
  [MUZZLEFLASH_KEY] or [BRASS_KEY] to control just one.

  When turning on, empty values are filled in and deleted lines are added back, both using the
  same weapon's script in sample_dir.
  Missing quotes are added. Comments after the value and everything else in the file are kept.

  Returns the list of filenames that were actually modified. Files that couldn't be opened
  or saved are added to the failed list, if there is one.

  backup is called with the filename before it's changed. The file is left alone if it returns False.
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

    lines = _try_read_lines(path)

    if lines is None:
      _add_failed(failed, filename)
      continue

    file_changed = False

    for i, line in enumerate(lines):
      for key in keys:
        m = _match_effect(line, key)

        if not m:
          continue

        value = _effect_value(m)
        commented = bool(m.group("comment"))

        if enabled:
          value = value or (_get_sample_effect(sample_dir, filename, key) if sample_dir else None)

          # Nothing to turn on if the original value isn't known
          if not value:
            continue

          commented = False
        elif value:
          commented = True

        new_line = _build_effect_line(m, value, commented)

        if new_line != line:
          lines[i] = new_line
          file_changed = True

    if enabled and sample_dir:
      for key in keys:
        if _add_missing_effect(lines, sample_dir, filename, key):
          file_changed = True

    if file_changed:
      if backup and not backup(filename):
        _add_failed(failed, filename)
        continue

      try:
        _write_lines(path, lines)
      except OSError:
        _add_failed(failed, filename)
        continue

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
      try:
        with open(path, "rb") as f:
          snapshot[filename] = f.read()
      except OSError:
        continue

  return snapshot


def restore_weapon_files(scripts_dir, files, backup=None):
  """ Write back a {filename: bytes} mapping exactly as it was captured. Returns the ones that couldn't be saved """
  failed = []

  for filename, data in files.items():
    if not RE_WEAPON_FILE.match(filename):
      continue

    if backup and not backup(filename):
      failed.append(filename)
      continue

    try:
      with open(os.path.join(scripts_dir, filename), "wb") as f:
        f.write(data)
    except OSError:
      failed.append(filename)

  return failed
