c4-grid-viewer
=================

A lightweight C4 bump grid viewer for chiplet and multi-die packaging.

This tool reads a simple C4 CSV (x, y, net), snaps each bump to the nearest 
grid cell (with optional origin offset), and outputs:

- Excel grid view (each cell contains the net name)
- PNG matplotlib plot with optional net labels
- Face-up / face-down coordinate flip (flip_y)
- Configurable through YAML or CLI

Useful for quick documentation, sanity checks, and exchanging visual C4 data
between silicon, packaging, and layout teams.

-------------------------
FEATURES
-------------------------
- Simple CSV input (x, y, net)
- Grid pitch: uniform or (pitch_x, pitch_y)
- Optional origin offset (x0, y0)
- Face-down mode (flip_y): reverse y-axis for die flip
- Excel export (.xlsx)
- PNG scatter plot export (.png)
- YAML config support (CLI overrides YAML)
- Collision handling: "join" or "multi"

-------------------------
PROJECT STRUCTURE
-------------------------
c4-grid-viewer/
  c4_grid_viewer.py
  c4_config.yaml
  requirements.txt
  README.txt
  data/
    sample_c4.csv
  out/
    (generated files)

-------------------------
INPUT FORMAT (CSV)
-------------------------
x,y,net
0,0,VSS
150,0,RF_IN0_P
300,0,RF_IN0_N
0,150,GPIO_CLK
150,150,GPIO_EN
300,150,HSS_IN0_P
0,300,HSS_IN0_N
150,300,VDD
300,300,AGND

-------------------------
YAML CONFIG EXAMPLE (c4_config.yaml)
-------------------------
input: data/sample_c4.csv

grid:
  pitch: 150.0
  # pitch_x: 150.0
  # pitch_y: 150.0
  x0: 0.0
  y0: 0.0
  flip_y: true   # face-down view: true, face-up: false

output:
  xlsx: out/sample_grid.xlsx
  png: out/sample_plot.png

collision:
  mode: join
  sep: "|"
-------------------------
USAGE
-------------------------
Install dependencies:
  pip install -r requirements.txt

Run using YAML config:
  python c4_grid_viewer.py --config c4_config.yaml

Override pitch via CLI:
  python c4_grid_viewer.py --config c4_config.yaml --pitch 150

Full CLI example:
  python c4_grid_viewer.py --input data/sample_c4.csv --pitch 150 --x0 0 --y0 0 --flip-y --xlsx-out out/grid.xlsx --png-out out/plot.png

-------------------------
OUTPUT EXAMPLE
-------------------------
Excel (grid.xlsx):
  Grid where each (i, j) cell contains net names.

PNG (plot.png):
  - Plots x vs y
  - Optional text labels
  - Gridlines drawn from pitch
  - Supports face-up / face-down switching

-------------------------
LICENSE
-------------------------
MIT License.

This project is an independent open-source effort created outside any employer.
No proprietary or confidential information is included.
