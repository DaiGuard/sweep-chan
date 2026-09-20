#!/usr/bin/env python3
import sys
import os
import subprocess
import re
sys.path.append(os.path.dirname(__file__))
from sch_builder import SchBuilder

def g(val):
    return round(val * 1.27, 4)

def build():
    sch_file = "sweep_agent/circuit/battery_board/battery_board.kicad_sch"
    b = SchBuilder(sch_file)
    b.set_paper("A4")

    # Update Title Block in header
    b.header = re.sub(
        r'\(title "[^"]+"\)',
        '(title "sweep_agent Battery Board (10A SMD Fuse & 70A FET Power Switch)")',
        b.header
    )
    b.header = re.sub(
        r'\(comment 1 "[^"]+"\)',
        '(comment 1 "18350 2S Li-ion Battery Board with 10A SMD Fuse & 70A FET Power Switch")',
        b.header
    )

    # 1. Add JFC2410-2100TS library symbol to lib_symbols
    jfc_sym = """(symbol "sweep_components:JFC2410-2100TS"
\t\t\t(pin_numbers
\t\t\t\t(hide yes)
\t\t\t)
\t\t\t(pin_names
\t\t\t\t(offset 0)
\t\t\t)
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom yes)
\t\t\t(on_board yes)
\t\t\t(in_pos_files yes)
\t\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t\t(property "Reference" "F"
\t\t\t\t(at 0 2.54 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Value" "JFC2410-2100TS"
\t\t\t\t(at 0 -2.54 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Footprint" "sweep_footprints:Fuse_2410_6125Metric"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Datasheet" "https://datasheet.lcsc.com/lcsc/1811151445_Shenzhen-JDT-Fuse-JFC2410-2100TS_C136391.pdf"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Description" "SMD Fuse 2410 10A 125V Time-Lag / Slow Blow"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "LCSC" "C136391"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "JFC2410-2100TS_0_1"
\t\t\t\t(rectangle
\t\t\t\t\t(start -2.54 1.27)
\t\t\t\t\t(end 2.54 -1.27)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type background)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(polyline
\t\t\t\t\t(pts
\t\t\t\t\t\t(xy -2.54 0)
\t\t\t\t\t\t(xy 2.54 0)
\t\t\t\t\t)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "JFC2410-2100TS_1_1"
\t\t\t\t(pin passive line
\t\t\t\t\t(at -5.08 0 0)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "1"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "1"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin passive line
\t\t\t\t\t(at 5.08 0 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "2"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "2"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(embedded_fonts no)
\t\t)"""
    b.add_lib_symbol("sweep_components:JFC2410-2100TS", jfc_sym)

    # 2. Add Keystone_1098 library symbol to lib_symbols
    keystone_sym = """(symbol "sweep_components:Keystone_1098"
\t\t\t(pin_numbers
\t\t\t\t(hide no)
\t\t\t)
\t\t\t(pin_names
\t\t\t\t(offset 1.016)
\t\t\t)
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom yes)
\t\t\t(on_board yes)
\t\t\t(in_pos_files yes)
\t\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t\t(property "Reference" "BH"
\t\t\t\t(at 5.08 2.54 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t\t(justify left)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Value" "Keystone_1098"
\t\t\t\t(at 5.08 0 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t\t(justify left)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Footprint" "sweep_footprints:BatteryHolder_Keystone_1098_2x18350_SMD"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Datasheet" "https://www.keyelco.com/userAssets/file/M65-p52.pdf"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Description" "Dual-Cell 18350 Lithium-Ion Battery Holder SMD (Keystone Electronics 1098)"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "DigiKey" "36-1098-ND"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "Keystone_1098_0_1"
\t\t\t\t(rectangle
\t\t\t\t\t(start -3.81 3.81)
\t\t\t\t\t(end 3.81 0)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type background)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(rectangle
\t\t\t\t\t(start -3.81 -10.16)
\t\t\t\t\t(end 3.81 -13.97)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type background)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(polyline
\t\t\t\t\t(pts
\t\t\t\t\t\t(xy -4.445 4.445)
\t\t\t\t\t\t(xy 4.445 4.445)
\t\t\t\t\t\t(xy 4.445 -14.605)
\t\t\t\t\t\t(xy -4.445 -14.605)
\t\t\t\t\t\t(xy -4.445 4.445)
\t\t\t\t\t)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.15)
\t\t\t\t\t\t(type dash)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type none)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(text "BT2 (3.7V)"
\t\t\t\t\t(at 0 1.905 0)
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 0.8 0.8)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(text "BT1 (3.7V)"
\t\t\t\t\t(at 0 -12.065 0)
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 0.8 0.8)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "Keystone_1098_1_1"
\t\t\t\t(pin passive line
\t\t\t\t\t(at 0 6.35 270)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "BT2+"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t(number "3"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin passive line
\t\t\t\t\t(at 0 -2.54 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "BT2-"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "4"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin passive line
\t\t\t\t\t(at 0 -7.62 270)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "BT1+"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "1"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin passive line
\t\t\t\t\t(at 0 -16.51 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "BT1-"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "2"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(embedded_fonts no)
\t\t)"""
    b.add_lib_symbol("sweep_components:Keystone_1098", keystone_sym)

    # 3. Configure F1 instance
    f1_raw = f'''\t(symbol
\t\t(lib_id "sweep_components:JFC2410-2100TS")
\t\t(at {g(155):.2f} {g(45):.2f} 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(dnp no)
\t\t(uuid "03936993-4a11-4191-bbd4-5ea27b38466b")
\t\t(property "Reference" "F1"
\t\t\t(at {g(155):.2f} {g(42):.2f} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Value" "JFC2410-2100TS"
\t\t\t(at {g(155):.2f} {g(48):.2f} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Footprint" "sweep_footprints:Fuse_2410_6125Metric"
\t\t\t(at {g(155):.2f} {g(45):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" "https://datasheet.lcsc.com/lcsc/1811151445_Shenzhen-JDT-Fuse-JFC2410-2100TS_C136391.pdf"
\t\t\t(at {g(155):.2f} {g(45):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" "SMD Fuse 2410 10A 125V Time-Lag / Slow Blow"
\t\t\t(at {g(155):.2f} {g(45):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "LCSC" "C136391"
\t\t\t(at {g(155):.2f} {g(45):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(pin "1"
\t\t\t(uuid "07fb70d2-5c4a-4e63-8439-3a22b49eb968")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "aba4f7e3-7ed3-4f0e-b72b-c81064756310")
\t\t)
\t\t(instances
\t\t\t(project "battery_board"
\t\t\t\t(path "/b8f46e33-72ad-4d62-a551-3b7c89b271d1"
\t\t\t\t\t(reference "F1")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)'''
    b.symbols["F1"] = {
        'lib_id': "sweep_components:JFC2410-2100TS",
        'raw': f1_raw
    }

    # 4. Configure BH1 (Keystone 1098 Dual 18350) instance and remove BH2
    bh1_raw = f'''\t(symbol
\t\t(lib_id "sweep_components:Keystone_1098")
\t\t(at {g(28):.2f} {g(50):.2f} 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(dnp no)
\t\t(uuid "8cb477bb-7324-4b32-9982-5cd29991853d")
\t\t(property "Reference" "BH1"
\t\t\t(at {g(28) + 5.08:.2f} {g(50) - 2.54:.2f} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t\t(justify left)
\t\t\t)
\t\t)
\t\t(property "Value" "Keystone_1098"
\t\t\t(at {g(28) + 5.08:.2f} {g(50):.2f} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t\t(justify left)
\t\t\t)
\t\t)
\t\t(property "Footprint" "sweep_footprints:BatteryHolder_Keystone_1098_2x18350_SMD"
\t\t\t(at {g(28):.2f} {g(50):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" "https://www.keyelco.com/userAssets/file/M65-p52.pdf"
\t\t\t(at {g(28):.2f} {g(50):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" "Dual-Cell 18350 Lithium-Ion Battery Holder SMD (Keystone Electronics 1098)"
\t\t\t(at {g(28):.2f} {g(50):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "DigiKey" "36-1098-ND"
\t\t\t(at {g(28):.2f} {g(50):.2f} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(pin "1"
\t\t\t(uuid "69107379-0d6d-44c9-a028-c28be79ea4c1")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "4e15a136-d616-4fce-8ab1-b77bf937c1e5")
\t\t)
\t\t(pin "3"
\t\t\t(uuid "d098e7ae-c617-4c29-8c7a-887fadeceed9")
\t\t)
\t\t(pin "4"
\t\t\t(uuid "bd385710-f2b2-445d-ad91-aee4abe299dd")
\t\t)
\t\t(instances
\t\t\t(project "battery_board"
\t\t\t\t(path "/b8f46e33-72ad-4d62-a551-3b7c89b271d1"
\t\t\t\t\t(reference "BH1")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)'''
    if "BH2" in b.symbols:
        del b.symbols["BH2"]
    b.symbols["BH1"] = {
        'lib_id': "sweep_components:Keystone_1098",
        'raw': bh1_raw
    }

    # Layout Coordinates in Grid units (1 grid = 1.27 mm)
    # Block 1: Battery Input & Reverse Protection (X: 12 to 65, Y: 20 to 125)
    b.add_block_box((g(12), g(20)), (g(65), g(125)))
    b.add_title("1. BATTERY INPUT & REVERSE PROTECTION", (g(14), g(25)), size=2.0)

    # BH1 (Keystone 1098 Dual 18350): (28, 50)
    # Pin 3 (BT2+) at (28, 45), Pin 4 (BT2-) at (28, 52), Pin 1 (BT1+) at (28, 56), Pin 2 (BT1-) at (28, 63)
    b.place_symbol("BH1", g(28), g(50), rot=0)
    # Q1 (AOD403, TO-252): (50, 45) -> pin 3 (S) at (45, 45), pin 2 (D) at (55, 45), pin 1 (G) at (50, 50)
    b.place_symbol("Q1", g(50), g(45), rot=0)
    # #FLG02 (PWR_FLAG for GND): (20, 115)
    b.place_symbol("#FLG02", g(20), g(115), rot=0)

    # Block 2: 70A High-Side Power Switch (AOD403) (X: 68 to 138, Y: 20 to 125)
    b.add_block_box((g(68), g(20)), (g(138), g(125)))
    b.add_title("2. 70A HIGH-SIDE POWER SWITCH (AOD403)", (g(70), g(25)), size=2.0)

    # R1 (100k pull-up): (78, 58) -> pin 1 at (78, 55), pin 2 at (78, 61)
    b.place_symbol("R1", g(78), g(58), rot=0)
    # SW1 (SK12D07VG3): (78, 95) -> pin 1 at (72, 95), pin 2 at (84, 94), pin 3 at (84, 96)
    b.place_symbol("SW1", g(78), g(95), rot=0)
    # Q2 (AOD403, TO-252): (105, 45) -> pin 3 (S) at (100, 45), pin 2 (D) at (110, 45), pin 1 (G) at (105, 50)
    b.place_symbol("Q2", g(105), g(45), rot=0)

    # Block 3: 10A SMD FUSE & POWER OUTPUT (X: 141 to 225, Y: 20 to 125)
    b.add_block_box((g(141), g(20)), (g(225), g(125)))
    b.add_title("3. 10A SMD FUSE & POWER OUTPUT", (g(143), g(25)), size=2.0)

    # F1 (JFC2410-2100TS): (155, 45) -> pin 1 at (151, 45), pin 2 at (159, 45)
    # Note: F2 is completely removed (not placed)
    b.place_symbol("F1", g(155), g(45), rot=0)

    # #FLG01 (PWR_FLAG for V_OUT): (170, 38) -> pin 1 at (170, 38)
    b.place_symbol("#FLG01", g(170), g(38), rot=0)

    # D1 (Green LED): rot=90 at (182, 58) -> pin 2 (A) at (182, 55), pin 1 (K) at (182, 61)
    b.place_symbol("D1", g(182), g(58), rot=90)
    # R2 (2.0k resistor): rot=0 at (182, 75) -> pin 1 at (182, 72), pin 2 at (182, 78)
    b.place_symbol("R2", g(182), g(75), rot=0)

    # J1 (XT30PW-F): rot=0 at (208, 47) -> pin 1 (+) at (201, 45), pin 2 (-) at (201, 49)
    b.place_symbol("J1", g(208), g(47), rot=0)

    # ==================== WIRING (ALL IN GRID UNITS) ====================
    # --- GND Rail at bottom (Y_grid=115, Y = 146.05 mm) ---
    gnd_y = g(115)
    flg02_p1 = b.get_pin_pos("#FLG02", 1) # (g(20), gnd_y)
    j1_p2 = b.get_pin_pos("J1", 2)       # (g(201), g(49))

    # Main GND bus: from FLG02 (X=20) to J1 (X=201)
    b.add_wire(flg02_p1, (j1_p2[0], gnd_y))
    b.add_label("GND", (g(22), gnd_y), rot=0)

    # BH1 pin 2 (BT1-) -> down to GND rail
    bh1_p2 = b.get_pin_pos("BH1", 2)
    b.add_wire(bh1_p2, (bh1_p2[0], gnd_y))
    b.add_junction((bh1_p2[0], gnd_y))

    # BH1 pin 4 (BT2-) to BH1 pin 1 (BT1+) -> BATT_MID (straight vertical wire)
    bh1_p4 = b.get_pin_pos("BH1", 4)
    bh1_p1 = b.get_pin_pos("BH1", 1)
    b.add_wire(bh1_p4, bh1_p1)
    b.add_label("BATT_MID", (bh1_p1[0], g(54)), rot=0)

    # =========================================================================
    # MAIN POWER HIGH-CURRENT PATH: PERFECT HORIZONTAL STRAIGHT LINE AT Y = 57.15 mm (Y_grid=45)
    # BH1 Pin 3 (BT2+) -> Q1 -> Q2 -> F1 -> J1 (+)
    # =========================================================================
    pwr_y = g(45) # exactly 57.15 mm

    # 1. BH1 pin 3 (BT2+) to Q1 pin 3 (S) -> BATT_RAW (straight horizontal wire)
    bh1_p3 = b.get_pin_pos("BH1", 3) # (g(28), pwr_y)
    q1_p3 = b.get_pin_pos("Q1", 3)   # (g(45), pwr_y)
    b.add_wire(bh1_p3, q1_p3)
    b.add_label("BATT_RAW", (g(34), pwr_y), rot=0)

    # Q1 pin 1 (G) -> straight vertical wire down to GND rail
    q1_p1 = b.get_pin_pos("Q1", 1)
    b.add_wire(q1_p1, (q1_p1[0], gnd_y))
    b.add_junction((q1_p1[0], gnd_y))

    # 2. Q1 pin 2 (D) to Q2 pin 3 (S) -> V_PROT (straight horizontal wire)
    q1_p2 = b.get_pin_pos("Q1", 2) # (g(55), pwr_y)
    q2_p3 = b.get_pin_pos("Q2", 3) # (g(100), pwr_y)
    b.add_wire(q1_p2, q2_p3)
    b.add_label("V_PROT", (g(60), pwr_y), rot=0)

    # R1 pin 1 up to V_PROT (straight vertical tap)
    r1_p1 = b.get_pin_pos("R1", 1) # (g(78), g(55))
    b.add_wire(r1_p1, (r1_p1[0], pwr_y))
    b.add_junction((r1_p1[0], pwr_y))

    # --- SW_GATE Rail at Y_grid=72 (Y = 91.44 mm) ---
    sw_gate_y = g(72)
    sw1_p1 = b.get_pin_pos("SW1", 1)
    q2_p1 = b.get_pin_pos("Q2", 1)

    # SW_GATE bus from SW1 Pin 1 X to Q2 Pin 1 X
    b.add_wire((sw1_p1[0], sw_gate_y), (q2_p1[0], sw_gate_y))
    b.add_label("SW_GATE", (g(86), sw_gate_y), rot=0)

    # R1 pin 2 down to SW_GATE
    r1_p2 = b.get_pin_pos("R1", 2)
    b.add_wire(r1_p2, (r1_p2[0], sw_gate_y))
    b.add_junction((r1_p2[0], sw_gate_y))

    # SW1 pin 1 up to SW_GATE
    b.add_wire(sw1_p1, (sw1_p1[0], sw_gate_y))
    b.add_junction((sw1_p1[0], sw_gate_y))

    # SW1 pin 2 down to GND rail
    sw1_p2 = b.get_pin_pos("SW1", 2)
    b.add_wire(sw1_p2, (sw1_p2[0], gnd_y))
    b.add_junction((sw1_p2[0], gnd_y))

    # SW1 pin 3 no-connect
    sw1_p3 = b.get_pin_pos("SW1", 3)
    b.add_no_connect(sw1_p3)

    # Q2 pin 1 (G) down to SW_GATE
    b.add_wire(q2_p1, (q2_p1[0], sw_gate_y))
    b.add_junction((q2_p1[0], sw_gate_y))

    # 3. Q2 pin 2 (D) to F1 pin 1 -> V_SWITCHED (straight horizontal wire)
    q2_p2 = b.get_pin_pos("Q2", 2) # (g(110), pwr_y)
    f1_p1 = b.get_pin_pos("F1", 1) # (g(151), pwr_y)
    b.add_wire(q2_p2, f1_p1)
    b.add_label("V_SWITCHED", (g(125), pwr_y), rot=0)

    # 4. F1 pin 2 to J1 pin 1 (+) -> V_OUT (straight horizontal wire)
    f1_p2 = b.get_pin_pos("F1", 2) # (g(159), pwr_y)
    j1_p1 = b.get_pin_pos("J1", 1) # (g(201), pwr_y)
    b.add_wire(f1_p2, j1_p1)
    b.add_label("V_OUT", (g(163), pwr_y), rot=0)

    # PWR_FLAG #FLG01 to V_OUT (straight vertical tap down)
    flg01_p1 = b.get_pin_pos("#FLG01", 1) # (g(170), g(38))
    b.add_wire(flg01_p1, (flg01_p1[0], pwr_y))
    b.add_junction((flg01_p1[0], pwr_y))

    # D1 (Green LED) pin 2 (A) to V_OUT (straight vertical tap up)
    d1_p2 = b.get_pin_pos("D1", 2) # Anode at (g(182), g(55))
    d1_p1 = b.get_pin_pos("D1", 1) # Cathode at (g(182), g(61))
    b.add_wire(d1_p2, (d1_p2[0], pwr_y))
    b.add_junction((d1_p2[0], pwr_y))

    # R2 (2.0k)
    r2_p1 = b.get_pin_pos("R2", 1) # (g(182), g(72))
    r2_p2 = b.get_pin_pos("R2", 2) # (g(182), g(78))
    b.add_wire(d1_p1, r2_p1) # Net D1_K (straight vertical wire)
    b.add_label("D1_K", (d1_p1[0], g(66.5)), rot=0)
    b.add_wire(r2_p2, (r2_p2[0], gnd_y)) # Down to GND
    b.add_junction((r2_p2[0], gnd_y))

    # J1 pin 2 (-) down to GND
    b.add_wire(j1_p2, (j1_p2[0], gnd_y))
    b.add_junction((j1_p2[0], gnd_y))

    # Render and save
    rendered = b.render()
    with open(sch_file, 'w', encoding='utf-8') as f:
        f.write(rendered)

    print("Battery board schematic generated successfully.")

if __name__ == "__main__":
    build()

