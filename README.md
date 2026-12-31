# laz-vtf-crosshair-switcher

<p align="center">
  <img src="docs/images/main.png" alt="Main window">
</p>
<p align="center">
  <img src="docs/images/weapon-tweaks.png" alt="Weapon Tweaks">
  <img src="docs/images/repair-scripts.png" alt="Repair Scripts">
</p>

# Version
4.0

# Installation

Download the latest .exe and run it.

# Build
If you want to build the code yourself, make sure you have Python 3.10 and pip3 installed.
Clone the repo, cd into it, and type

```
pip install -r requirements.txt
```

Then, to generate an .exe output, type
```
pyinstaller crosshair.spec
```

You should see a crosshair.exe in a newly-created dist folder in that directory.

# Acknowledgments

Thanks to julienc91 for his vtf2img library (https://github.com/julienc91/vtf2img), which I yoinked into this codebase because PyInstaller was complaining about importing it as a module
