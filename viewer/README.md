# viewer — browser viewer for step2blend output

Static page: three.js loads `models/<stem>.glb` (produced by `tools/step2blend`) and shows the assembly tree
from the GLB's node hierarchy (`extras.object_name`, `kind`, `instance_index`). Click a part to select it;
hide / isolate / frame / show all; "Hide enclosure & base" hides the red XYZ-unit panels and grey base slabs
of the loaded assembly; explode slider pushes parts away from the model centre; 1.0 mm / 0.5 mm switches GLB.

Serve (homeserver, port 8080 — 3000 and 8000 are taken there):

    cd ~/Developer/graphical-troubleshooter && nohup python3 -m http.server 8080 --directory viewer > /tmp/viewer.log 2>&1 &

Then open http://homeserver.local:8080/ (LAN) or http://homeserver.example.ts.net:8080/ (Tailscale).
`models/` is git-ignored (46–68 MB GLBs); copy them from `06_CAD/` on the msi drive.

## Motion tab

Loads `models/<stem>.kinematics.json` (+ `.kinematics-candidates.json`). Groups = sets of part / assembly
names; joints = revolute or prismatic pivots between groups (nested via parent group). Sliders move the model
live (pivots are `Object3D`s the members are `attach()`ed to). "Save to server" writes the JSON back through
`serve.py` (`POST /api/kinematics/<stem>`, 5 backups kept in `models/_backup/`). The LaunchAgent now runs
`serve.py` instead of `http.server`.
