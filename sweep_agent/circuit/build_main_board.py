#!/usr/bin/env python3
import sys
import os
import re
import uuid
import subprocess

sys.path.append(os.path.dirname(__file__))
from sch_builder import extract_sexp_block_at

def insert_lib_symbol(content, sym_str, sym_name):
    ls_idx = content.find("(lib_symbols")
    if ls_idx == -1:
        raise ValueError("(lib_symbols block not found in schematic")
    _, ls_end = extract_sexp_block_at(content, ls_idx)
    if sym_name in content[ls_idx:ls_end]:
        return content, ls_end

    close_paren_idx = ls_end - 1
    assert content[close_paren_idx] == ")"

    insert_idx = close_paren_idx
    while insert_idx > ls_idx and content[insert_idx - 1] in " \t\r\n":
        insert_idx -= 1

    new_content = content[:insert_idx] + "\n" + sym_str.rstrip() + "\n\t)" + content[ls_end:]
    _, new_ls_end = extract_sexp_block_at(new_content, ls_idx)
    return new_content, new_ls_end

def build():
    circuit_dir = os.path.dirname(os.path.abspath(__file__))
    sch_path = os.path.join(circuit_dir, "main_board/main_board.kicad_sch")
    rpt_path = os.path.join(circuit_dir, "main_board/main_board-erc.rpt")
    net_path = os.path.join(circuit_dir, "main_board/main_board.net")
    pdf_path = os.path.join(circuit_dir, "main_board/main_board.pdf")
    svg_dir = os.path.join(circuit_dir, "main_board/main_board.svg/")

    with open(sch_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update Block 3 title & comments
    content = re.sub(
        r'\(text "3\. (?:5|5\.5)V_SERVO [^"]+"\n',
        '(text "3. 5.5V_SERVO POL POWER SUPPLY (MURATA OKL-T/6-W12N-C)"\n',
        content
    )
    content = re.sub(
        r'\(text "トリム抵抗計算.*?\n\t\t\(exclude_from_sim',
        lambda m: '(text "トリム抵抗計算\\nR_TRIM = 5.91 / (V_OUT - 0.591)\\n       = 5.91 / (5.5 - 0.591) = 1.204k -> 1.2k (5.516V)"\n\t\t(exclude_from_sim',
        content,
        flags=re.DOTALL
    )

    # 2. Add OKL-T_6-W12N-C to lib_symbols if not already present
    okl_n_sym = """\t\t(symbol "sweep_components:OKL-T_6-W12N-C"
\t\t\t(pin_names
\t\t\t\t(offset 1.016)
\t\t\t)
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom yes)
\t\t\t(on_board yes)
\t\t\t(in_pos_files yes)
\t\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t\t(property "Reference" "U"
\t\t\t\t(at -12.7 13.97 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Value" "OKL-T/6-W12N-C"
\t\t\t\t(at 2.54 13.97 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Footprint" "sweep_footprints:OKL-T_6-W12N-C"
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
\t\t\t(property "Datasheet" "https://www.murata.com/products/productdata/8807027146782/okl-t6-w12.pdf"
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
\t\t\t(property "Description" "6A Non-Isolated PoL DC-DC Converter, Negative Logic"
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
\t\t\t(property "LCSC" "C6248591"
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
\t\t\t(symbol "OKL-T_6-W12N-C_0_1"
\t\t\t\t(rectangle
\t\t\t\t\t(start -15.24 12.7)
\t\t\t\t\t(end 15.24 -12.7)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type background)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "OKL-T_6-W12N-C_1_1"
\t\t\t\t(pin input line
\t\t\t\t\t(at -17.78 5.08 0)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "ON/OFF"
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
\t\t\t\t(pin power_in line
\t\t\t\t\t(at -17.78 10.16 0)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "VIN"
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
\t\t\t\t(pin power_in line
\t\t\t\t\t(at -17.78 -10.16 0)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "GND"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "3"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin power_out line
\t\t\t\t\t(at 17.78 10.16 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "VOUT"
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
\t\t\t\t(pin input line
\t\t\t\t\t(at 17.78 5.08 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "SENSE"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "5"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin passive line
\t\t\t\t\t(at 17.78 -5.08 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "TRIM"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "6"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin power_in line
\t\t\t\t\t(at 17.78 -10.16 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "GND"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "7"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin no_connect line
\t\t\t\t\t(at -7.62 -15.24 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "NC"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "8"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin no_connect line
\t\t\t\t\t(at -2.54 -15.24 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "NC"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "9"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin no_connect line
\t\t\t\t\t(at 2.54 -15.24 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "NC"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "10"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin no_connect line
\t\t\t\t\t(at 7.62 -15.24 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "NC"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "11"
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

    content, ls_end = insert_lib_symbol(content, okl_n_sym, "sweep_components:OKL-T_6-W12N-C")


    # 2b. Add SW_DIP_SPSTx01 to lib_symbols if not already present
    sw_dip_sym = """\t\t(symbol "sweep_components:SW_DIP_SPSTx01"
\t\t\t(pin_names
\t\t\t\t(offset 0)
\t\t\t\t(hide yes)
\t\t\t)
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom yes)
\t\t\t(on_board yes)
\t\t\t(in_pos_files yes)
\t\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t\t(property "Reference" "SW"
\t\t\t\t(at 0 3.81 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Value" "SW_DIP_SPSTx01"
\t\t\t\t(at 0 -3.81 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Footprint" "Button_Switch_SMD:SW_DIP_SPSTx01_Slide_9.78x4.72mm_W8.61mm_P2.54mm"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Datasheet" ""
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Description" "1-Position SMD Slide DIP Switch (RS-485 Termination ON/OFF)"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "LCSC" "C600988"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "SW_DIP_SPSTx01_0_0"
\t\t\t\t(circle
\t\t\t\t\t(center -2.032 0)
\t\t\t\t\t(radius 0.508)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type none)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(polyline
\t\t\t\t\t(pts
\t\t\t\t\t\t(xy -1.524 0.127) (xy 2.3622 1.1684)
\t\t\t\t\t)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type none)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(circle
\t\t\t\t\t(center 2.032 0)
\t\t\t\t\t(radius 0.508)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type none)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "SW_DIP_SPSTx01_0_1"
\t\t\t\t(rectangle
\t\t\t\t\t(start -3.81 2.54)
\t\t\t\t\t(end 3.81 -2.54)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type background)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "SW_DIP_SPSTx01_1_1"
\t\t\t\t(pin passive line
\t\t\t\t\t(at -7.62 0 0)
\t\t\t\t\t(length 5.08)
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
\t\t\t\t\t(at 7.62 0 180)
\t\t\t\t\t(length 5.08)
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

    content, ls_end = insert_lib_symbol(content, sw_dip_sym, "sweep_components:SW_DIP_SPSTx01")


    # 3. Locate and delete Q2, R5, and update U2
    symbol_spans = []
    for m in re.finditer(r"\n[\t ]*\(symbol\s+\(lib_id", content[ls_end:]):
        idx = ls_end + m.start() + content[ls_end + m.start():].find("(")
        block, end_idx = extract_sexp_block_at(content, idx)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
        if ref_m:
            symbol_spans.append((ref_m.group(1), idx, end_idx, block))

    for ref, idx, end_idx, block in sorted(symbol_spans, key=lambda x: x[1], reverse=True):
        if ref in ["Q2", "R5"]:
            ws_idx = idx
            while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
                ws_idx -= 1
            content = content[:ws_idx] + content[end_idx:]
        elif ref == "U2":
            u2_new = block
            u2_new = re.sub(r'\(lib_id "sweep_components:OKL-T_6-W12[PN]-C"\)', '(lib_id "sweep_components:OKL-T_6-W12N-C")', u2_new)
            u2_new = re.sub(r'\(property "Value" "OKL-T/6-W12[PN]-C"', '(property "Value" "OKL-T/6-W12N-C"', u2_new)
            u2_new = re.sub(r'\(property "Footprint" "sweep_footprints:OKL-T_6-W12[PN]-C"', '(property "Footprint" "sweep_footprints:OKL-T_6-W12N-C"', u2_new)
            u2_new = re.sub(r'\(property "Description" "[^"]*"', '(property "Description" "6A Non-Isolated PoL DC-DC Converter, Negative Logic"', u2_new)
            if '(property "LCSC"' in u2_new:
                u2_new = re.sub(r'\(property "LCSC" "[^"]*"', '(property "LCSC" "C6248591"', u2_new)
            else:
                u2_new = u2_new.replace(
                    '(property "Description"',
                    '(property "LCSC" "C6248591" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n\t\t(property "Description"'
                )
            content = content[:idx] + u2_new + content[end_idx:]
        elif ref == "R3":
            r3_new = block
            r3_new = re.sub(r'\(property "Value" "[^"]*"', '(property "Value" "1.2k"', r3_new)
            r3_new = re.sub(r'\(property "Description" "[^"]*"', '(property "Description" "Resistor 1.2k 1% (OKL Trim for 5.5V Output)"', r3_new)
            if '(property "LCSC"' in r3_new:
                r3_new = re.sub(r'\(property "LCSC" "[^"]*"', '(property "LCSC" "C22765"', r3_new)
            else:
                r3_new = r3_new.replace(
                    '(property "Description"',
                    '(property "LCSC" "C22765" (at 252.73 -95.25 0) (hide yes) (effects (font (size 1.27 1.27))))\n\t\t(property "Description"'
                )
            content = content[:idx] + r3_new + content[end_idx:]
        elif ref == "SW1":
            sw1_new = """\t(symbol
\t\t(lib_id "sweep_components:SW_DIP_SPSTx01")
\t\t(at 121.92 160.02 0)
\t\t(unit 1)
\t\t(body_style 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(dnp no)
\t\t(uuid "71283302-1975-4601-afdd-889fa851b963")
\t\t(property "Reference" "SW1"
\t\t\t(at 121.92 155.575 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Value" "DSIC01LS-P"
\t\t\t(at 121.92 157.48 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Footprint" "Button_Switch_SMD:SW_DIP_SPSTx01_Slide_9.78x4.72mm_W8.61mm_P2.54mm"
\t\t\t(at 121.92 160.02 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at 121.92 160.02 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" "1-Position SMD Slide DIP Switch (RS-485 Termination ON/OFF)"
\t\t\t(at 121.92 160.02 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "LCSC" "C600988"
\t\t\t(at 121.92 160.02 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(pin "1"
\t\t\t(uuid "c51d4d22-5348-4100-a68c-cd682499e836")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "3d4699e8-5dec-4ba8-a7be-cfd58ff5f772")
\t\t)
\t\t(instances
\t\t\t(project "main_board"
\t\t\t\t(path "/e2c7a401-9876-4d2b-b8fa-531a7c093a11"
\t\t\t\t\t(reference "SW1")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)"""
            content = content[:idx] + sw1_new + content[end_idx:]
        elif ref == "R6":
            r6_new = block
            r6_new = re.sub(r'\(at [-\d.]+ [-\d.]+ [-\d.]+\)', '(at 106.68 156.21 0)', r6_new, count=1)
            r6_new = re.sub(r'\(property "Reference" "R6"\s+\(at [-\d.]+ [-\d.]+ [-\d.]+\)', '(property "Reference" "R6" (at 104.14 156.21 90)', r6_new)
            r6_new = re.sub(r'\(property "Value" "120"\s+\(at [-\d.]+ [-\d.]+ [-\d.]+\)', '(property "Value" "120" (at 109.22 156.21 90)', r6_new)
            r6_new = re.sub(r'\(property "Footprint" "[^"]*"\s+\(at [-\d.]+ [-\d.]+ [-\d.]+\)', '(property "Footprint" "Resistor_SMD:R_0805_2012Metric" (at 106.68 157.99 90)', r6_new)
            r6_new = re.sub(r'\(property "Datasheet" "[^"]*"\s+\(at [-\d.]+ [-\d.]+ [-\d.]+\)', '(property "Datasheet" "" (at 106.68 156.21 0)', r6_new)
            r6_new = re.sub(r'\(property "Description" "[^"]*"\s+\(at [-\d.]+ [-\d.]+ [-\d.]+\)', '(property "Description" "Resistor" (at 106.68 156.21 0)', r6_new)
            content = content[:idx] + r6_new + content[end_idx:]

    # 4. Remove obsolete wires
    wires_to_remove = [
        ((270.51, 48.26), (270.51, 41.91)),
        ((270.51, 55.88), (270.51, 59.69)),
        ((270.51, 62.23), (270.51, 59.69)),
        ((270.51, 59.69), (279.4, 59.69)),
        ((279.4, 59.69), (279.4, 68.58)),
        ((285.75, 62.23), (285.75, 52.07)),
        ((285.75, 52.07), (320.04, 52.07)),
        ((285.75, 74.93), (285.75, 81.28)),
        ((270.51, 81.28), (285.75, 81.28)),
        ((285.75, 81.28), (285.75, 86.36)),
        # Old SW1 (SK12D07VG3) & R6 RS-485 termination wires
        ((101.6, 151.13), (106.68, 151.13)),
        ((106.68, 151.13), (106.68, 152.4)),
        ((106.68, 151.13), (111.76, 151.13)),
        ((106.68, 160.02), (106.68, 162.56)),
        ((66.04, 152.4), (86.36, 152.4)),
        ((106.68, 162.56), (66.04, 162.56)),
        ((73.66, 154.94), (73.66, 152.4)),
        ((73.66, 162.56), (73.66, 165.1)),
        ((73.66, 180.34), (73.66, 182.88)),
        ((82.55, 182.88), (73.66, 182.88)),
        ((73.66, 182.88), (68.58, 182.88)),
        ((68.58, 182.88), (68.58, 162.56)),
        ((68.58, 162.56), (66.04, 162.56)),
        ((88.9, 162.56), (82.55, 162.56)),
        ((88.9, 162.56), (99.06, 162.56)),
        ((66.04, 152.4), (99.06, 152.4)),
        ((82.55, 162.56), (82.55, 182.88)),
        # J1 Pin 28 old wire
        ((212.09, 273.05), (222.25, 273.05)),
    ]

    wire_spans = []
    for m in re.finditer(r"\n[\t ]*\(wire\s+\(pts\s+\(xy\s+([-\d.]+)\s+([-\d.]+)\)\s+\(xy\s+([-\d.]+)\s+([-\d.]+)\)", content):
        x1, y1, x2, y2 = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))
        for w1, w2 in wires_to_remove:
            if (abs(x1 - w1[0]) < 0.01 and abs(y1 - w1[1]) < 0.01 and abs(x2 - w2[0]) < 0.01 and abs(y2 - w2[1]) < 0.01) or \
               (abs(x1 - w2[0]) < 0.01 and abs(y1 - w2[1]) < 0.01 and abs(x2 - w1[0]) < 0.01 and abs(y2 - w1[1]) < 0.01):
                idx = m.start() + content[m.start():].find("(")
                block, end_idx = extract_sexp_block_at(content, idx)
                wire_spans.append((idx, end_idx))
                break

    for idx, end_idx in sorted(wire_spans, key=lambda x: x[0], reverse=True):
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # Remove obsolete labels
    labels_to_remove = [
        ("5V_MCU", 270.51, 41.91),
        ("Q2_GATE", 270.51, 59.69),
        ("GND", 285.75, 86.36),
        ("RS485_TERM_MID", 111.76, 151.13),
    ]
    label_spans = []
    for m in re.finditer(r'\n[\t ]*\(label\s+"([^"]+)"\s+\(at\s+([-\d.]+)\s+([-\d.]+)', content):
        lname, lx, ly = m.group(1), float(m.group(2)), float(m.group(3))
        for rname, rx, ry in labels_to_remove:
            if lname == rname and abs(lx - rx) < 0.01 and abs(ly - ry) < 0.01:
                idx = m.start() + content[m.start():].find("(")
                block, end_idx = extract_sexp_block_at(content, idx)
                label_spans.append((idx, end_idx))
                break

    for idx, end_idx in sorted(label_spans, key=lambda x: x[0], reverse=True):
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # Remove obsolete junctions
    junctions_to_remove = [
        (270.51, 59.69),
        (285.75, 81.28),
        (106.68, 151.13),
        (73.66, 152.4),
        (73.66, 182.88),
    ]
    junction_spans = []
    for m in re.finditer(r'\n[\t ]*\(junction\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)', content):
        jx, jy = float(m.group(1)), float(m.group(2))
        for rx, ry in junctions_to_remove:
            if abs(jx - rx) < 0.01 and abs(jy - ry) < 0.01:
                idx = m.start() + content[m.start():].find("(")
                block, end_idx = extract_sexp_block_at(content, idx)
                junction_spans.append((idx, end_idx))
                break

    for idx, end_idx in sorted(junction_spans, key=lambda x: x[0], reverse=True):
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # Remove obsolete no_connects
    noconnects_to_remove = [
        (101.6, 153.67),
    ]
    nc_spans = []
    for m in re.finditer(r'\n[\t ]*\(no_connect\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)', content):
        ncx, ncy = float(m.group(1)), float(m.group(2))
        for rx, ry in noconnects_to_remove:
            if abs(ncx - rx) < 0.01 and abs(ncy - ry) < 0.01:
                idx = m.start() + content[m.start():].find("(")
                block, end_idx = extract_sexp_block_at(content, idx)
                nc_spans.append((idx, end_idx))
                break

    for idx, end_idx in sorted(nc_spans, key=lambda x: x[0], reverse=True):
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # 5. Check if new single FET Q1 wires are already present; if not, add them
    has_drain_wire = bool(re.search(r'\(xy 270\.51 62\.23\)\s+\(xy 270\.51 52\.07\)', content))
    if not has_drain_wire:
        new_wires = [
            ((270.51, 62.23), (270.51, 52.07)), # Q1 Pin 3 (Drain) up to Y=52.07
            ((270.51, 52.07), (320.04, 52.07)), # Horizontal to U2 Pin 1 (ON/OFF)
            ((270.51, 81.28), (270.51, 86.36)), # Q1 Source GND to GND label
        ]

        wire_blocks = []
        for p1, p2 in new_wires:
            u = str(uuid.uuid4())
            wire_blocks.append(f"""\t(wire
\t\t(pts
\t\t\t(xy {p1[0]} {p1[1]}) (xy {p2[0]} {p2[1]})
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u}")
\t)""")

        u_lbl = str(uuid.uuid4())
        new_lbl = f"""\t(label "GND"
\t\t(at 270.51 86.36 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{u_lbl}")
\t)"""

        u_junc = str(uuid.uuid4())
        new_junc = f"""\t(junction
\t\t(at 270.51 81.28)
\t\t(diameter 0)
\t\t(color 0 0 0 0)
\t\t(uuid "{u_junc}")
\t)"""

        sheet_idx = content.find("\n\t(sheet_instances")
        inserted_text = "\n" + "\n".join(wire_blocks) + "\n" + new_lbl + "\n" + new_junc
        content = content[:sheet_idx] + inserted_text + content[sheet_idx:]

    # 5b. Check if new SW1 wires are already present; if not, add them
    has_sw1_wires = bool(re.search(r'\(xy 106\.68 160\.02\)\s+\(xy 114\.3 160\.02\)', content))
    if not has_sw1_wires:
        sw1_new_wires = [
            ((66.04, 152.4), (106.68, 152.4)),    # RS485_A extended to R6 Pin 1
            ((106.68, 160.02), (114.3, 160.02)),  # R6 Pin 2 to SW1 Pin 1
            ((129.54, 160.02), (129.54, 162.56)), # SW1 Pin 2 down to RS485_B
            ((66.04, 162.56), (129.54, 162.56)),  # RS485_B extended to meet SW1 Pin 2 drop
        ]

        wire_blocks = []
        for p1, p2 in sw1_new_wires:
            u = str(uuid.uuid4())
            wire_blocks.append(f"""\t(wire
\t\t(pts
\t\t\t(xy {p1[0]} {p1[1]}) (xy {p2[0]} {p2[1]})
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u}")
\t)""")

        sheet_idx = content.find("\n\t(sheet_instances")
        inserted_text = "\n" + "\n".join(wire_blocks)
        content = content[:sheet_idx] + inserted_text + content[sheet_idx:]

    # 5c. Add SW1 Pin 2 junction at (129.54, 162.56) if not present
    has_sw1_junc = bool(re.search(r'\(junction\s+\(at 129\.54 162\.56\)', content))
    if not has_sw1_junc:
        u_j = str(uuid.uuid4())
        sw1_junc_str = f"""\t(junction
\t\t(at 129.54 162.56)
\t\t(diameter 0)
\t\t(color 0 0 0 0)
\t\t(uuid "{u_j}")
\t)"""
        sheet_idx = content.find("\n\t(sheet_instances")
        content = content[:sheet_idx] + "\n" + sw1_junc_str + content[sheet_idx:]

    # 5d. USB Back-flow Protection: Replace D6 (SS34) with U5 (MAX40200AUK+T ideal diode)
    #
    # Strategy:
    # - If D6 (SS34) exists, remove it along with its dedicated wires, label, and note text
    # - If U5 (MAX40200AUK+T) does not exist, add it with correct connections
    # - The MAX40200AUK lib_symbol must be in lib_symbols (added if absent)

    # --- STEP A: Remove D6 (SS34) component and any remnants ---
    has_d6 = bool(re.search(r'\(property "Reference" "D6"', content))
    if has_d6:
        print("Removing D6 (SS34) component...")
        for m in re.finditer(r"\n[\t ]*\(symbol\s+\(lib_id", content[ls_end:]):
            idx = ls_end + m.start() + content[ls_end + m.start():].find("(")
            block, end_idx = extract_sexp_block_at(content, idx)
            ref_m = re.search(r'\(property "Reference" "D6"', block)
            if ref_m:
                ws_idx = idx
                while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
                    ws_idx -= 1
                content = content[:ws_idx] + content[end_idx:]
                break
        print("D6 (SS34) symbol removed.")

    # Always remove any old D6 dedicated wires: J1->D6 (212.09,273.05)→(227.33,273.05) and D6->label (234.95,273.05)→(242.57,273.05)
    d6_wires_to_remove = [
        ((212.09, 273.05), (227.33, 273.05)),
        ((234.95, 273.05), (242.57, 273.05)),
    ]
    d6_wire_spans = []
    for m in re.finditer(r"\n[\t ]*\(wire\s+\(pts\s+\(xy\s+([-\d.]+)\s+([-\d.]+)\)\s+\(xy\s+([-\d.]+)\s+([-\d.]+)\)", content):
        x1, y1, x2, y2 = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))
        for w1, w2 in d6_wires_to_remove:
            if (abs(x1 - w1[0]) < 0.01 and abs(y1 - w1[1]) < 0.01 and abs(x2 - w2[0]) < 0.01 and abs(y2 - w2[1]) < 0.01) or \
               (abs(x1 - w2[0]) < 0.01 and abs(y1 - w2[1]) < 0.01 and abs(x2 - w1[0]) < 0.01 and abs(y2 - w1[1]) < 0.01):
                idx = m.start() + content[m.start():].find("(")
                block, end_idx = extract_sexp_block_at(content, idx)
                d6_wire_spans.append((idx, end_idx))
                break
    for idx, end_idx in sorted(d6_wire_spans, key=lambda x: x[0], reverse=True):
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # Remove D6's 5V_MCU label at (242.57, 273.05) if present
    d6_label_m = re.search(r'\n[\t ]*\(label "5V_MCU"\s+\(at 242\.57 273\.05', content)
    if d6_label_m:
        idx = d6_label_m.start() + content[d6_label_m.start():].find("(")
        block, end_idx = extract_sexp_block_at(content, idx)
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # Remove D6's SS34 note text if present
    d6_text_m = re.search(r'\n[\t ]*\(text "USB Back-flow Protection Diode', content)
    if d6_text_m:
        idx = d6_text_m.start() + content[d6_text_m.start():].find("(")
        block, end_idx = extract_sexp_block_at(content, idx)
        ws_idx = idx
        while ws_idx > 0 and content[ws_idx - 1] in " \t\r\n":
            ws_idx -= 1
        content = content[:ws_idx] + content[end_idx:]

    # --- STEP B: Add MAX40200AUK lib_symbol if not present ---

    max40200_sym = """\t\t(symbol "sweep_components:MAX40200AUK"
\t\t\t(pin_names
\t\t\t\t(offset 1.016)
\t\t\t)
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom yes)
\t\t\t(on_board yes)
\t\t\t(in_pos_files yes)
\t\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t\t(property "Reference" "U"
\t\t\t\t(at -7.62 6.35 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Value" "MAX40200AUK+T"
\t\t\t\t(at 0 6.35 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Footprint" "Package_TO_SOT_SMD:SOT-23-5"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Datasheet" "https://datasheets.maximintegrated.com/en/ds/MAX40200.pdf"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Description" "Ultra-Low Voltage Drop Ideal Diode, 1.5V-5.5V, 1A, SOT-23-5"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "LCSC" "C2649430"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "MAX40200AUK_0_1"
\t\t\t\t(rectangle
\t\t\t\t\t(start -7.62 5.08)
\t\t\t\t\t(end 7.62 -5.08)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0.254)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type background)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "MAX40200AUK_1_1"
\t\t\t\t(pin power_out line
\t\t\t\t\t(at -10.16 0 0)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "OUT"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "5"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin power_in line
\t\t\t\t\t(at 10.16 2.54 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "IN"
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
\t\t\t\t(pin input line
\t\t\t\t\t(at 10.16 -2.54 180)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "EN"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "3"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(pin power_in line
\t\t\t\t\t(at 0 -7.62 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "GND"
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
\t\t\t\t(pin passive line
\t\t\t\t\t(at 5.08 -7.62 90)
\t\t\t\t\t(length 2.54)
\t\t\t\t\t(name "NC"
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
\t\t\t)
\t\t\t(embedded_fonts no)
\t\t)"""

    content, ls_end = insert_lib_symbol(content, max40200_sym, "sweep_components:MAX40200AUK")

    # --- STEP C: Add U5 (MAX40200AUK+T) if not present ---
    # U5 placed at (236.22, 273.05), 0 degrees rotation
    # Pin positions (symbol-relative offset + placement):
    #   Pin 5 OUT:  (-10.16,  0.00) → abs (226.06, 273.05) → wire to J1 Pin 28 at (212.09, 273.05)
    #   Pin 1 IN:   (+10.16, +2.54) → abs (246.38, 270.51) → wire → junction at (251.46,270.51) → 5V_MCU label
    #   Pin 3 EN:   (+10.16, -2.54) → abs (246.38, 275.59) → wire → junction at (251.46,270.51) (shared with IN)
    #   Pin 2 GND:  (  0.00, -7.62) → abs (236.22, 280.67) → wire → GND label at (236.22, 285.75)
    #   Pin 4 NC:   ( +5.08, -7.62) → abs (241.30, 280.67) → no_connect mark
    has_u5 = bool(re.search(r'\(property "Reference" "U5"', content))
    if not has_u5:
        print("Adding U5 (MAX40200AUK+T)...")
        u5_sym = f"""\t(symbol
\t\t(lib_id "sweep_components:MAX40200AUK")
\t\t(at 236.22 273.05 0)
\t\t(unit 1)
\t\t(body_style 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(dnp no)
\t\t(uuid "{uuid.uuid4()}")
\t\t(property "Reference" "U5"
\t\t\t(at 236.22 265.43 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Value" "MAX40200AUK+T"
\t\t\t(at 236.22 267.97 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Footprint" "Package_TO_SOT_SMD:SOT-23-5"
\t\t\t(at 236.22 273.05 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" "https://datasheets.maximintegrated.com/en/ds/MAX40200.pdf"
\t\t\t(at 236.22 273.05 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" "Ultra-Low Voltage Drop Ideal Diode, 1.5V-5.5V, 1A, SOT-23-5"
\t\t\t(at 236.22 273.05 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "LCSC" "C2649430"
\t\t\t(at 236.22 273.05 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(pin "1"
\t\t\t(uuid "{uuid.uuid4()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uuid.uuid4()}")
\t\t)
\t\t(pin "3"
\t\t\t(uuid "{uuid.uuid4()}")
\t\t)
\t\t(pin "4"
\t\t\t(uuid "{uuid.uuid4()}")
\t\t)
\t\t(pin "5"
\t\t\t(uuid "{uuid.uuid4()}")
\t\t)
\t\t(instances
\t\t\t(project "main_board"
\t\t\t\t(path "/e2c7a401-9876-4d2b-b8fa-531a7c093a11"
\t\t\t\t\t(reference "U5")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)"""

        # Wires for U5:
        #   (212.09,273.05)→(226.06,273.05): J1 Pin28 → U5 Pin5 OUT
        #   (246.38,270.51)→(251.46,270.51): U5 Pin1 IN → junction
        #   (246.38,275.59)→(251.46,275.59): U5 Pin3 EN → junction (Y shared via vertical)
        #   (251.46,270.51)→(251.46,275.59): vertical join IN and EN
        #   (251.46,270.51)→(256.54,270.51): junction → 5V_MCU label
        #   (236.22,280.67)→(236.22,285.75): U5 Pin2 GND → GND label
        u5_wires = [
            ((212.09, 273.05), (226.06, 273.05)),
            ((246.38, 270.51), (251.46, 270.51)),
            ((246.38, 275.59), (251.46, 275.59)),
            ((251.46, 270.51), (251.46, 275.59)),
            ((251.46, 270.51), (256.54, 270.51)),
            ((236.22, 280.67), (236.22, 285.75)),
        ]
        u5_wire_blocks = []
        for p1, p2 in u5_wires:
            u5_wire_blocks.append(f"""\t(wire
\t\t(pts
\t\t\t(xy {p1[0]} {p1[1]}) (xy {p2[0]} {p2[1]})
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)""")

        # Junction at (251.46, 270.51) — IN/EN common node
        u5_junc = f"""\t(junction
\t\t(at 251.46 270.51)
\t\t(diameter 0)
\t\t(color 0 0 0 0)
\t\t(uuid "{uuid.uuid4()}")
\t)"""

        # no_connect for Pin 4 NC at (241.30, 280.67)
        u5_nc = f"""\t(no_connect
\t\t(at 241.30 280.67)
\t\t(uuid "{uuid.uuid4()}")
\t)"""

        # Labels
        u5_mbus_label = f"""\t(label "MBUS_5V_IN"
\t\t(at 219.71 273.05 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""

        u5_5vmcu_label = f"""\t(label "5V_MCU"
\t\t(at 256.54 270.51 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""

        u5_gnd_label = f"""\t(label "GND"
\t\t(at 236.22 285.75 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""

        u5_note = f"""\t(text "Ideal Diode USB Back-flow Protection\\nMAX40200AUK+T (SOT-23-5, Vf\\u224843mV@500mA)\\nThermal: +5.5\\u00b0C rise @ 500mA, TSD margin >88\\u00b0C"
\t\t(exclude_from_sim no)
\t\t(at 212.09 292.10 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left top)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""

        sheet_idx = content.find("\n\t(sheet_instances")
        u5_insert = ("\n" + u5_sym + "\n" + "\n".join(u5_wire_blocks) + "\n"
                     + u5_junc + "\n" + u5_nc + "\n"
                     + u5_mbus_label + "\n" + u5_5vmcu_label + "\n" + u5_gnd_label + "\n"
                     + u5_note)
        content = content[:sheet_idx] + u5_insert + content[sheet_idx:]
        print("U5 (MAX40200AUK+T) added successfully.")
    else:
        print("U5 (MAX40200AUK+T) already present, skipping add.")

    with open(sch_path, "w", encoding="utf-8") as f:
        f.write(content)

    print("Main board schematic updated successfully.")

    # 6. Run KiCad CLI ERC
    print("Running KiCad ERC...")
    erc_res = subprocess.run(["kicad-cli", "sch", "erc", "--output", rpt_path, sch_path], check=True, capture_output=True, text=True)
    print(erc_res.stdout.strip())

    # 7. Export Netlist
    print("Exporting Netlist...")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--output", net_path, sch_path], check=True)
    print(f"Netlist exported: {net_path}")

    # 8. Export PDF
    print("Exporting PDF...")
    subprocess.run(["kicad-cli", "sch", "export", "pdf", "--output", pdf_path, sch_path], check=True)
    print(f"PDF exported: {pdf_path}")

    # 9. Export SVG
    print("Exporting SVG...")
    subprocess.run(["kicad-cli", "sch", "export", "svg", "--output", svg_dir, sch_path], check=True)
    print(f"SVG exported: {svg_dir}")

if __name__ == "__main__":
    build()
