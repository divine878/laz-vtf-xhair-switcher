import os

FOLDER_PATH = ""
BACKUP_SCRIPTS = False
WEAPON_DISPLAY_TYPE = False

FONT_SIZE = 8
DATA_DIR = os.path.expanduser('~/.laz-vtf-crosshair-switcher/')
DATA_FILE_PATH = os.path.join(DATA_DIR, "data.txt")
PREVIEW_HASH_PATH = os.path.join(DATA_DIR, "preview_hash.txt")
LOGS_PATH = "xhs_logs.txt"

XHAIR_PREVIEW_PATH = "{}/preview/"  # Format with materials directory
XHAIR_PREVIEW_BG = '#aaa'

# Newest VTF version that TF2 can load
MAX_VTF_VERSION = (7, 4)

# The lines of a script's crosshair section that change when a crosshair is applied
CROSSHAIR_KEYS = ("file", "x", "y", "width", "height")

# Image format IDs used in VTF files
DXT_FORMATS = (13, 14, 15)
DXT1_ONE_BIT_ALPHA_FORMAT = 20

# Shown before the names of the crosshairs that TF2 can't load, for each reason
UNSUPPORTED_XHAIR_LOGS = {
  "version": "Hidden because TF2 doesn't support VTF versions above 7.4. Save these as 7.4 or lower to use them",
  "format": "Hidden because TF2 can't load the DXT1 One Bit Alpha format. Save these as DXT5 to use them",
  "size": "Hidden because TF2 can only load DXT crosshairs if the width and height are both multiples of 4. Resize these or save them as RGBA8888 to use them",
}

ASSET_ICON_APP = "assets/app.png"
ASSET_ICON_UNDO = "assets/undo.png"
ASSET_ICON_REDO = "assets/redo.png"
ASSET_ICON_REFRESH = "assets/refresh.png"

# TF2's own crosshairs are all in one picture, each script has the position of the one it uses
ASSET_DEFAULT_CROSSHAIRS = "assets/default_crosshairs.png"
DEFAULT_CROSSHAIRS_FILE = "sprites/crosshairs"
CUSTOM_CROSSHAIRS_FOLDER = "vgui/replay/thumbnails/"
ASSET_ICON_INFO = "assets/info.png"
ASSET_SAMPLE_SCRIPTS = "assets/sample-scripts"

APPLY_SELECTION = 'apply'
APPLY_CLASS = 'class'
APPLY_SLOT = 'slot'
APPLY_ALL = 'all'

BULK_APPLY_OPTIONS = {
  'select...': None,
  'All weapons of this class': APPLY_CLASS,
  'All weapons of this slot': APPLY_SLOT,
  'All weapons': APPLY_ALL
}

ITALIC_TAG = "<span style=\"font-style: italic;\">{}</span>"
BOLD_TAG = "<span style=\"font-weight: bold;\">{}</span>"
BLUE_TAG = "<span style=\"color: #0088dd\">{}</span>"

REQUIRED_CFG = {
  'WeaponData',
  'WeaponData.printname',
  'WeaponData.weight',
  'WeaponData.WeaponType',
  'WeaponData.bucket',
  'WeaponData.bucket_position',
  'WeaponData.SoundData',
  'WeaponData.TextureData',
  'WeaponData.TextureData."crosshair"',
  'WeaponData.TextureData."crosshair".file',
  'WeaponData.TextureData."crosshair".x',
  'WeaponData.TextureData."crosshair".y',
  'WeaponData.TextureData."crosshair".width',
  'WeaponData.TextureData."crosshair".height'
}
