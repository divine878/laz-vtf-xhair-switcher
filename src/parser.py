import re
import string
import unicodedata
from collections import OrderedDict
from constants.regex import RE_BRACKET_OPEN, RE_BRACKET_CLOSE, RE_DATA, RE_COMMENT, RE_HEADER, RE_INLINE_COMMENT
from constants.constants import REQUIRED_CFG

# The names the app relies on (see REQUIRED_CFG), keyed by their plain lowercase form
CANONICAL_KEYS = { name.strip("\"").lower(): name for path in REQUIRED_CFG for name in path.split(".") }

def canonical_key(key):
  """ Scripts from other tools may quote or capitalize names differently, e.g. "SoundData" instead of SoundData """
  return CANONICAL_KEYS.get(key.strip("\"").lower(), key)

def get_header_sub_index(cfg, header_match, index):
  if (index >= len(cfg) - 2 or not header_match):
    return -1

  bracket_on_line = len(header_match.groups()) == 2
  bracket_next_line = re.search(RE_BRACKET_OPEN, cfg[index + 1])

  if bracket_on_line:
    return 1

  if bracket_next_line:
    return 2

  return -1

# From startIndex = index of open bracket + 1, search through lines to find corresponding close bracket
# If there are nested open brackets, take this into account by incrementing a count variable
def get_submap(cfg, start_index):
  count = 0
  for i in range(start_index, len(cfg)):
      ln = cfg[i]

      header_match = re.search(RE_HEADER, cfg[i])
      header_sub_index = get_header_sub_index(cfg, header_match, i)


      if header_sub_index > -1:
        count += 1
      elif re.search(RE_BRACKET_CLOSE, ln):
        count -= 1

      if count < 0:
        return cfg[start_index:i+1]

  return []


class CfgParser:
  def __init__(self):
    self.cfgs = OrderedDict()
    self.invalid_scripts = []
    self.unread_lines = []

  def parse_cfg(self, cfg):
    data_map = OrderedDict()

    if len(cfg) == 0:
        return {}

    # Set aside comments that follow something else on the same line. They're stored under "#inline_<key>"
    # so that reconstruct_cfg can put them back on the line they came from
    raw_cfg = cfg
    cfg = [re.sub(RE_INLINE_COMMENT, r'\1', ln) for ln in raw_cfg]

    it = 0
    cmts = 0

    while it < len(cfg):

        # Ignore invisible characters (e.g. a byte order mark), but keep accents and non-English letters
        ln = ''.join([char for char in cfg[it] if char in string.printable or unicodedata.category(char)[0] != 'C'])

        data_match = re.search(RE_DATA, ln)
        cmt_match = re.search(RE_COMMENT, ln)
        header_match = re.search(RE_HEADER, ln)
        header_sub_index = get_header_sub_index(cfg, header_match, it)

        inline_match = re.search(RE_INLINE_COMMENT, raw_cfg[it])
        inline_cmt = inline_match.group(2).strip() if inline_match else ""
        inline_key = None

        # Insert comment into map with special #comment_0 key format
        if cmt_match:
            # Take the text from the original line so that nothing in the comment is lost
            cmt_match = re.search(RE_COMMENT, raw_cfg[it]) or cmt_match
            data_map["#comment_{}".format(cmts)] = cmt_match.group(1).strip()
            cmts += 1

        # Found a nested map structure, recurse and increment "it" past the sub map
        elif header_sub_index > -1:
            # hack to ensure that "fWeaponData" or similar is still matched as a header
            header = header_match.group(1)
            header = "WeaponData" if "weapondata" in header.lower() else canonical_key(header)
            sub_start = it + header_sub_index
            sub_len = len(get_submap(cfg, sub_start))

            data_map[header] = self.parse_cfg(raw_cfg[sub_start:sub_start + sub_len])
            it += sub_len
            inline_key = header

        # Insert data into map
        elif data_match:
            value = data_match.group(2) if data_match.group(2) is not None else data_match.group(3)
            inline_key = canonical_key(data_match.group(1).strip("\""))
            data_map[inline_key] = value

        elif re.search(RE_BRACKET_OPEN, ln):
            inline_key = "{"

        elif re.search(RE_BRACKET_CLOSE, ln):
            inline_key = "}"

        # Anything else, like two settings on one line, would be missing from the file after it's saved again
        elif ln.strip():
            self.unread_lines.append(ln.strip())

        if inline_key and inline_cmt:
            data_map["#inline_{}".format(inline_key)] = inline_cmt

        it += 1

    return data_map

  def reconstruct_cfg(self, data_map, indent=0):
    lines = []

    # Comment that was on the same line as the given key or bracket, if there was one
    def inline(source, key):
        cmt = source.get("#inline_{}".format(key))
        return "\t// {}".format(cmt) if cmt else ""

    for key, value in data_map.items():
        if key.startswith('#inline_'):
            continue

        # Recursion for sub maps
        if type(value) is OrderedDict:
            tab = '\t'*indent
            lines.append(tab + key + inline(data_map, key) + "\n")
            lines.append(tab + "{" + inline(value, "{") + "\n")

            lines = lines + self.reconstruct_cfg(value, indent+1)
            lines.append(tab + "}" + inline(value, "}") + "\n")
        elif type(value) is str:
            # If the key/value pair indicates a comment, insert a newline and then the comment
            if key.startswith('#comment'):
                lines.append("{}// {}\n".format('\t'*indent, value.strip()))
            # Else insert the data in the correct format
            else:
                lines.append("{}\"{}\"\t\"{}\"{}\n".format('\t'*indent, key, value, inline(data_map, key)))

    return lines

  def validate_cfg(self, parsed_cfg):
    for check in REQUIRED_CFG:

      fields = check.split(".")
      dive = parsed_cfg

      for field in fields:
        if field not in dive:
          return False

        dive = dive[field]

    return True
