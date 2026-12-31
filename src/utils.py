from audioop import reverse
import os
import re
import struct
import sys

from PyQt6.QtWidgets import QApplication

from constants.constants import FOLDER_PATH, DATA_DIR, MAX_VTF_VERSION, DXT_FORMATS, DXT1_ONE_BIT_ALPHA_FORMAT, CROSSHAIR_KEYS
from constants.regex import RE_WEAPON
from constants.associations import weapon_associations, reverse_associations

from vtf2img import Parser

# generate a (probably) unique hash to append to the
# backup folders' names to give each folder a unique name
def gen_hash():
    import hashlib
    import time

    ha = hashlib.sha1()
    ha.update(str(time.time()).encode("utf-8"))

    return ha.hexdigest()[:15]

def get_scripts_path():
    return "{}/scripts".format(FOLDER_PATH)

def read_cfgs(dirname):
  if not os.path.isdir(dirname):
    return None

  files = [f for f in os.listdir(dirname) if os.path.isfile(os.path.join(dirname, f))]
  res = []

  for filename in files:
    wep = re.search(RE_WEAPON, filename)

    if not wep:
      continue

    filepath = "{}/{}".format(dirname, filename)

    # surrogateescape keeps any bytes that aren't valid UTF-8 intact, so they can be written back unchanged
    try:
      with open(filepath, "r", encoding="utf-8", errors="surrogateescape") as f:
        lines = f.readlines()
    except OSError:
      lines = None

    res += [{
      "path": filepath,
      "name": wep.group(1),
      "contents": lines
    }]

  return res

def get_xhairs(path):
  if not os.path.isdir(path):
      return []

  files = [f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f))]

  return [{ "path": os.path.join(path, x), "name": x[:-4] } for x in list(filter(lambda x: x.lower().endswith(".vtf"), files))]

def get_xhairs_without_vmt(path, xhairs):
  """ Names of the crosshairs that are missing their .vmt file, which TF2 needs to show them """
  if not xhairs:
    return []

  files = [f.lower() for f in os.listdir(path)]

  return [x["name"] for x in xhairs if "{}.vmt".format(x["name"].lower()) not in files]


def get_xhair_from_cfg(cfg):
  return cfg["WeaponData"]["TextureData"]["\"crosshair\""]["file"].split('/')[-1]

def get_vtf_dimensions(path):
  """ Return (width, height) of a VTF file by reading just its header, or None if it can't be read """
  try:
    header = Parser(path).header
    return (header.width, header.height)
  except Exception:
    return None

def get_unsupported_reason(path):
  """ Why TF2 can't load a VTF file (a key of UNSUPPORTED_XHAIR_LOGS), or None if it can or the file can't be read """
  try:
    with open(path, "rb") as f:
      signature, major, minor, width, height, image_format = struct.unpack("<4sII4xHH32xI", f.read(56))
  except (OSError, struct.error):
    return None

  if signature != b"VTF\0":
    return None

  if (major, minor) > MAX_VTF_VERSION:
    return "version"

  if image_format == DXT1_ONE_BIT_ALPHA_FORMAT:
    return "format"

  # These are stored in blocks of 4x4 pixels
  if image_format in DXT_FORMATS and (width % 4 or height % 4):
    return "size"

  return None

def get_unsupported_xhairs(xhairs):
  """ The crosshairs that TF2 can't load, as { name: reason } """
  reasons = {x["name"]: get_unsupported_reason(x["path"]) for x in xhairs}

  return {name: reason for name, reason in reasons.items() if reason}

def change_xhair_in_cfg(cfg, xhair, xhair_path=None):
  crosshair = cfg["WeaponData"]["TextureData"]["\"crosshair\""]
  crosshair["file"] = "vgui/replay/thumbnails/{}".format(xhair)

  if xhair_path:
    dimensions = get_vtf_dimensions(xhair_path)

    if dimensions:
      width, height = dimensions
      crosshair["x"] = "0"
      crosshair["y"] = "0"
      crosshair["width"] = str(width)
      crosshair["height"] = str(height)

def get_crosshair_values(cfg):
  """ Everything about a script's crosshair that applying another one would change """
  crosshair = cfg["WeaponData"]["TextureData"]["\"crosshair\""]
  return {key: crosshair[key] for key in CROSSHAIR_KEYS if key in crosshair}

def set_crosshair_values(cfg, values):
  """ Put back what get_crosshair_values returned """
  crosshair = cfg["WeaponData"]["TextureData"]["\"crosshair\""]

  for key in CROSSHAIR_KEYS:
    if key in values:
      crosshair[key] = values[key]
    else:
      crosshair.pop(key, None)

def write_cfg(lines, cfg_path, xhair):
  xhair_path = os.path.join(cfg_path, "scripts", "{}.txt".format(xhair))

  if not os.path.exists(xhair_path):
    return

  with open(xhair_path, 'w') as f:
    f.close()

  with open(xhair_path, 'a', encoding="utf-8", errors="surrogateescape") as f:
    f.write("".join(lines).rstrip("\n"))

def is_cfg_changed(lines, cfg_path, xhair):
  """ Whether write_cfg would change what's in the file """
  try:
    with open(os.path.join(cfg_path, "scripts", "{}.txt".format(xhair)), "r", encoding="utf-8", errors="surrogateescape") as f:
      return f.read() != "".join(lines).rstrip("\n")
  except OSError:
    return True

def initialize_local_storage():
    # Initialize local storage directory
    if not os.path.isdir(DATA_DIR):
      os.mkdir(DATA_DIR)

    preview_path = "{}/previews".format(DATA_DIR)
    if not os.path.isdir(preview_path):
      os.mkdir(preview_path)

# Prepare entries for display by filtering out any extra files and sorting
def prepare_entries(path):
  cfgs = read_cfgs(path)

  if cfgs is None:
      return []

  entries = [x for x in cfgs if x["name"] in weapon_associations]

  return entries

def format_path_by_os(path):
    is_windows = os.name == 'nt'
    delim = "\\" if is_windows else "/"

    return path.replace("\\", delim).replace("/", delim)

def resource_path(relative_path):
    base_path = getattr(sys, '_MEIPASS', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    return os.path.join(base_path, relative_path)


def get_association(weapon):
  ''' Get weapon data, either from a tf_weapon string or by the display name '''

  if weapon in weapon_associations:
    return weapon_associations[weapon]
  elif weapon in reverse_associations:
    return reverse_associations[weapon]

  return None

def get_weapon_code(str):
  ''' Convert display to weapon code, or return code if passed in '''
  data = get_association(str)

  if not data:
    return None

  return data["code"]

def get_app():
  return QApplication.instance()
