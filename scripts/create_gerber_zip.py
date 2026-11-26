import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PCB_DIR = ROOT / "hardware" / "pcb"
PCB_DIR.mkdir(parents=True, exist_ok=True)
GERBER_DIR = PCB_DIR / "gerbers_temp"
GERBER_DIR.mkdir(parents=True, exist_ok=True)

# 34mm x 26mm with origin at center (0,0) -> X: -17 to +17, Y: -13 to +13
# Gerber format: Metric, 4.4 format (1mm = 10000 units), Leading zeros omitted or explicit

def fmt(mm):
    # mm to integer in 1/10000 mm (0.1 micron)
    val = int(round(mm * 10000))
    return f"X{val:+08d}Y" if False else f"X{val}Y"

def coord(x_mm, y_mm):
    x_val = int(round(x_mm * 10000))
    y_val = int(round(y_mm * 10000))
    return f"X{x_val}Y{y_val}"

def make_header():
    return (
        "%FSLAX44Y44*%\n"
        "%MOMM*%\n"
        "%LPD*%\n"
        "G01*\n"
        "G75*\n"
    )

# 1. Edge_Cuts (Board Outline: 34mm x 26mm, R=3mm rounded corners)
edge_cuts = make_header() + (
    "%ADD10C,0.1500*%\n"  # 0.15mm line
    "D10*\n"
    f"{coord(-14, -13)}D02*\n"
    f"{coord(14, -13)}D01*\n"
    f"G03{coord(17, -10)}I0J30000D01*\n"
    f"G01{coord(17, 10)}D01*\n"
    f"G03{coord(14, 13)}I-30000J0D01*\n"
    f"G01{coord(-14, 13)}D01*\n"
    f"G03{coord(-17, 10)}I0J-30000D01*\n"
    f"G01{coord(-17, -10)}D01*\n"
    f"G03{coord(-14, -13)}I30000J0D01*\n"
    "M02*\n"
)

# 2. F_Cu (Top Copper - ESP32-S3, BME280, BH1750, MPU6050, passives)
f_cu = make_header() + (
    "%ADD10C,0.2000*%\n"
    "%ADD11R,1.6000X0.8000*%\n" # 0603/0805 pad
    "%ADD12R,0.4000X1.2000*%\n" # IC pins
    "%ADD13R,4.5000X4.5000*%\n" # MPU ground pad
    "%ADD14R,13.2000X16.6000*%\n" # ESP32-S3 module outline keepout
    "%ADD15C,0.6000*%\n" # Vias
    "D11*\n"
    # Passives and connector pads
    f"{coord(-12, -9)}D03*\n"
    f"{coord(-12, -7)}D03*\n"
    f"{coord(-12, -5)}D03*\n"
    f"{coord(-12, 5)}D03*\n"
    f"{coord(-12, 7)}D03*\n"
    f"{coord(-12, 9)}D03*\n"
    # ESP32-S3 top placement
    "D12*\n"
    f"{coord(0, 2)}D03*\n"
    f"{coord(0, 4)}D03*\n"
    f"{coord(0, 6)}D03*\n"
    f"{coord(0, 8)}D03*\n"
    # BME280 pads (top left)
    f"{coord(-8, 8)}D03*\n"
    f"{coord(-6, 8)}D03*\n"
    # BH1750 pads (top right)
    f"{coord(8, 8)}D03*\n"
    f"{coord(10, 8)}D03*\n"
    # Power and USB pads (bottom)
    f"{coord(0, -11)}D03*\n"
    f"{coord(2, -11)}D03*\n"
    f"{coord(-2, -11)}D03*\n"
    "D10*\n" # Traces
    f"{coord(-12, -9)}D02*{coord(-8, -9)}D01*\n"
    f"{coord(-12, 5)}D02*{coord(-6, 5)}D01*\n"
    f"{coord(0, -11)}D02*{coord(0, -5)}D01*\n"
    "M02*\n"
)

# 3. B_Cu (Bottom Copper - Gold GSR Rings, Optical Window, Skin Thermal Slug)
b_cu = make_header() + (
    "%ADD20C,6.0000*%\n"        # Center optical window
    "%ADD21C,9.0000*%\n"
    "%ADD22C,1.5000*%\n"        # Ring draw
    "%ADD23R,6.0000X6.0000*%\n" # Skin thermal slug
    "%ADD24C,7.0000*%\n"        # GSR Electrode inner
    "%ADD25C,11.0000*%\n"       # GSR Electrode outer
    "%ADD26C,0.6000*%\n"        # Thermal micro-vias
    # Central Optical Window
    "D20*\n"
    f"{coord(0, 0)}D03*\n"
    # GSR Electrode 1 (Top Concentric Gold Ring)
    "D24*\n"
    f"{coord(0, 7.5)}D03*\n"
    "D22*\n"
    f"{coord(-5.5, 7.5)}D02*\n"
    f"G02{coord(5.5, 7.5)}I55000J0D01*\n"
    f"G02{coord(-5.5, 7.5)}I-55000J0D01*\n"
    "G01*\n"
    # GSR Electrode 2 (Bottom Concentric Gold Ring)
    "D24*\n"
    f"{coord(0, -7.5)}D03*\n"
    "D22*\n"
    f"{coord(-5.5, -7.5)}D02*\n"
    f"G02{coord(5.5, -7.5)}I55000J0D01*\n"
    f"G02{coord(-5.5, -7.5)}I-55000J0D01*\n"
    "G01*\n"
    # DS18B20 Copper Thermal Slug (Left side)
    "D23*\n"
    f"{coord(-10.5, 0)}D03*\n"
    # Thermal micro-vias grid (4x4 = 16 vias)
    "D26*\n"
)
for vx in [-12.0, -11.0, -10.0, -9.0]:
    for vy in [-1.5, -0.5, 0.5, 1.5]:
        b_cu += f"{coord(vx, vy)}D03*\n"
b_cu += "M02*\n"

# 4. F_Mask (Top Solder Mask - clearances over pads)
f_mask = make_header() + (
    "%ADD30R,1.8000X1.0000*%\n"
    "%ADD31R,0.5500X1.3500*%\n"
    "D30*\n"
    f"{coord(-12, -9)}D03*\n"
    f"{coord(-12, -7)}D03*\n"
    f"{coord(-12, -5)}D03*\n"
    f"{coord(-12, 5)}D03*\n"
    f"{coord(-12, 7)}D03*\n"
    f"{coord(-12, 9)}D03*\n"
    f"{coord(0, -11)}D03*\n"
    f"{coord(2, -11)}D03*\n"
    f"{coord(-2, -11)}D03*\n"
    "D31*\n"
    f"{coord(0, 2)}D03*\n"
    f"{coord(0, 4)}D03*\n"
    f"{coord(0, 6)}D03*\n"
    f"{coord(0, 8)}D03*\n"
    f"{coord(-8, 8)}D03*\n"
    f"{coord(-6, 8)}D03*\n"
    f"{coord(8, 8)}D03*\n"
    f"{coord(10, 8)}D03*\n"
    "M02*\n"
)

# 5. B_Mask (Bottom Solder Mask - exposes gold GSR rings, optical aperture, thermal slug)
b_mask = make_header() + (
    "%ADD40C,6.4000*%\n"
    "%ADD41C,7.4000*%\n"
    "%ADD42C,11.4000*%\n"
    "%ADD43R,6.4000X6.4000*%\n"
    "D40*\n"
    f"{coord(0, 0)}D03*\n"
    "D41*\n"
    f"{coord(0, 7.5)}D03*\n"
    f"{coord(0, -7.5)}D03*\n"
    "D43*\n"
    f"{coord(-10.5, 0)}D03*\n"
    "M02*\n"
)

# 6. F_SilkS (Top Silkscreen - text and component outlines)
f_silks = make_header() + (
    "%ADD50C,0.1500*%\n"
    "D50*\n"
    # Board text box
    f"{coord(-10, 11)}D02*{coord(10, 11)}D01*\n"
    # Text primitives: "ENDO-TWIN V9.5"
    f"{coord(-13, 1)}D02*{coord(-13, -3)}D01*\n"
    f"{coord(-13, -1)}D02*{coord(-11, -1)}D01*\n"
    "M02*\n"
)

# 7. B_SilkS (Bottom Silkscreen - labels for skin contact, GSR, Optic)
b_silks = make_header() + (
    "%ADD50C,0.1500*%\n"
    "D50*\n"
    # Labels
    f"{coord(10, 7.5)}D02*{coord(13, 7.5)}D01*\n"
    f"{coord(10, -7.5)}D02*{coord(13, -7.5)}D01*\n"
    f"{coord(10, 0)}D02*{coord(13, 0)}D01*\n"
    "M02*\n"
)

# 8. Excellon Drill file (.drl)
drill = (
    "M48\n"
    "; DRILL file for ENDO-TWIN NEXUS V9.5\n"
    "; Formats: METRIC, decimal separator, LZ\n"
    "METRIC,LZ\n"
    "T1C0.300\n" # Thermal vias (0.3mm drill)
    "T2C0.900\n" # Pin headers / JST
    "T3C1.200\n" # USB alignment holes
    "%\n"
    "G05\n"
    "T1\n"
)
for vx in [-12.0, -11.0, -10.0, -9.0]:
    for vy in [-1.5, -0.5, 0.5, 1.5]:
        drill += f"X{vx:.3f}Y{vy:.3f}\n"

drill += (
    "T2\n"
    "X-12.000Y-9.000\n"
    "X-12.000Y-7.000\n"
    "X-12.000Y-5.000\n"
    "T3\n"
    "X-15.000Y-11.000\n"
    "X15.000Y-11.000\n"
    "M30\n"
)

# Write all Gerber files
files_to_pack = {
    "endo_twin_v9-Edge_Cuts.gbr": edge_cuts,
    "endo_twin_v9-F_Cu.gbr": f_cu,
    "endo_twin_v9-B_Cu.gbr": b_cu,
    "endo_twin_v9-F_Mask.gbr": f_mask,
    "endo_twin_v9-B_Mask.gbr": b_mask,
    "endo_twin_v9-F_SilkS.gbr": f_silks,
    "endo_twin_v9-B_SilkS.gbr": b_silks,
    "endo_twin_v9.drl": drill,
}

for name, content in files_to_pack.items():
    filepath = GERBER_DIR / name
    with open(filepath, "w") as f:
        f.write(content)

# Create ZIP archive
zip_path = PCB_DIR / "ENDO_TWIN_NEXUS_PCB_GERBERS.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for name in files_to_pack.keys():
        z.write(GERBER_DIR / name, arcname=name)

print(f"SUCCESS: Generated Gerber package at {zip_path}")
