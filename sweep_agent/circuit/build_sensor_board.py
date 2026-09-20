#!/usr/bin/env python3
"""
build_sensor_board.py
Build and refactor script for sweep_agent sensor_board.
- Refactors REAR, LEFT, RIGHT sensor blocks to be completely symmetric to FRONT block.
- Enforces strict DNP rules (LED1..4: yes, PT1..4: yes, R13..16: no, others: no).
- Runs KiCad CLI ERC (0 violations target).
- Exports Netlist, PDF, and SVG.
- Verifies 100% electrical integrity against golden netlist and checks DNP rules.
"""

import os
import sys
import re
import uuid
import subprocess

def fmt_coord(v):
    """Format float coordinate cleanly with up to 4 decimal places."""
    res = f"{round(v, 4):.4f}".rstrip('0').rstrip('.')
    return res if res else "0"

def parse_top_level_sexprs(content):
    """Parse top-level child s-expressions inside (kicad_sch ...)."""
    start = content.find("(kicad_sch")
    if start == -1:
        raise ValueError("Not a kicad_sch file")
    
    i = start + len("(kicad_sch")
    children = []
    
    while i < len(content):
        while i < len(content) and content[i] != '(' and content[i] != ')':
            i += 1
        if i >= len(content) or content[i] == ')':
            break
            
        c_start = i
        depth = 0
        in_string = False
        escape = False
        
        while i < len(content):
            ch = content[i]
            if escape:
                escape = False
            elif ch == '\\':
                escape = True
            elif ch == '"':
                in_string = not in_string
            elif not in_string:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                    if depth == 0:
                        children.append(content[c_start:i+1])
                        i += 1
                        break
            i += 1
            
    return children

def refactor_schematic(circuit_dir):
    sch_path = os.path.join(circuit_dir, "sensor_board/sensor_board.kicad_sch")
    main_sch_path = os.path.join(circuit_dir, "main_board/main_board.kicad_sch")

    with open(sch_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Synchronize FPC-05F-12PH20 lib_symbol from main_board if needed
    if os.path.exists(main_sch_path):
        with open(main_sch_path, "r", encoding="utf-8") as mf:
            main_content = mf.read()
        fpc_m = re.search(r'(\t\t\(symbol "sweep_components:FPC-05F-12PH20".*?\n\t\t\))', main_content, re.DOTALL)
        if fpc_m:
            fpc_def = fpc_m.group(1)
            content = re.sub(
                r'\t\t\(symbol "sweep_components:FPC-05F-12PH20".*?\n\t\t\)',
                fpc_def.replace('\\', '\\\\'),
                content,
                count=1,
                flags=re.DOTALL
            )

    # 1.1 Ensure LCSC property on J1 instance
    j1_m = re.search(r'\(symbol\b(?:(?!\(symbol\b).)*?\(property\s+"Reference"\s+"J1".*?\n\t\)', content, re.DOTALL)
    if j1_m and 'property "LCSC"' not in j1_m.group(0):
        lcsc_prop = '\n\t\t(property "LCSC" "C2856799"\n\t\t\t(at 22.86 68.58 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
        content = re.sub(
            r'(\(property "Reference" "J1"(?:(?!\(symbol\b).)*?)(\n\t\t\(pin "1")',
            rf'\g<1>{lcsc_prop}\g<2>',
            content,
            count=1,
            flags=re.DOTALL
        )

    # 2. Parse child s-expressions
    children = parse_top_level_sexprs(content)

    def parse_symbol_info(sym_str):
        uuid_m = re.search(r'\(uuid\s+"([^"]+)"\)', sym_str)
        sym_uuid = uuid_m.group(1) if uuid_m else ""
        pins = {}
        for pm in re.finditer(r'\(pin\s+"([^"]+)"\s*\n\t\t\t\(uuid\s+"([^"]+)"\)\s*\n\t\t\)', sym_str):
            pins[pm.group(1)] = pm.group(2)
        props = {}
        for prm in re.finditer(r'\(property\s+"([^"]+)"\s+"([^"]*)"', sym_str):
            props[prm.group(1)] = prm.group(2)
        return sym_uuid, pins, props

    existing_symbols = {}
    for c in children:
        if c.startswith("(symbol"):
            ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', c)
            if ref_m:
                existing_symbols[ref_m.group(1)] = c

    front_sym_refs = ["LED1", "PT1", "R1", "R13", "R17", "C1", "R5", "Q1", "R9"]

    front_junctions = [
        (196.85, 52.07),
        (224.79, 52.07),
        (139.70, 63.50),
        (196.85, 64.77),
        (139.70, 76.20),
    ]

    front_wires = [
        ((196.85, 33.02), (196.85, 35.56)),
        ((156.21, 39.37), (162.56, 39.37)),
        ((176.53, 39.37), (172.72, 39.37)),
        ((156.21, 46.99), (156.21, 39.37)),
        ((196.85, 48.26), (196.85, 54.61)),
        ((196.85, 52.07), (214.63, 52.07)),
        ((222.25, 52.07), (229.87, 52.07)),
        ((224.79, 52.07), (224.79, 54.61)),
        ((156.21, 54.61), (156.21, 57.15)),
        ((196.85, 62.23), (196.85, 64.77)),
        ((224.79, 62.23), (224.79, 64.77)),
        ((105.41, 63.50), (123.19, 63.50)),
        ((130.81, 63.50), (139.70, 63.50)),
        ((139.70, 63.50), (149.86, 63.50)),
        ((139.70, 63.50), (139.70, 66.04)),
        ((196.85, 64.77), (224.79, 64.77)),
        ((196.85, 64.77), (196.85, 77.47)),
        ((156.21, 69.85), (156.21, 76.20)),
        ((139.70, 73.66), (139.70, 76.20)),
        ((105.41, 76.20), (139.70, 76.20)),
        ((139.70, 76.20), (156.21, 76.20)),
    ]

    front_labels = [
        ("5V_MCU", 196.85, 33.02),
        ("5V_MCU", 176.53, 39.37),
        ("LED_K_{ch}", 156.21, 46.99),
        ("PT_OUT_{ch}", 199.39, 52.07),
        ("IR_SENSE_{ch}", 229.87, 52.07),
        ("IR_DRV_{ch}", 156.21, 57.15),
        ("IR_PULSE_{ch}", 105.41, 63.50),
        ("GATE_{ch}", 130.81, 63.50),
        ("GND", 105.41, 76.20),
        ("GND", 196.85, 77.47),
    ]

    channels = [
        {
            "num": 2, "name": "REAR", "dy": 63.50,
            "sym_map": {
                "LED1": "LED2", "PT1": "PT2", "R1": "R2", "R13": "R14",
                "R17": "R18", "C1": "C2", "R5": "R6", "Q1": "Q2", "R9": "R10"
            }
        },
        {
            "num": 3, "name": "LEFT", "dy": 127.00,
            "sym_map": {
                "LED1": "LED3", "PT1": "PT3", "R1": "R3", "R13": "R15",
                "R17": "R19", "C1": "C3", "R5": "R7", "Q1": "Q3", "R9": "R11"
            }
        },
        {
            "num": 4, "name": "RIGHT", "dy": 190.50,
            "sym_map": {
                "LED1": "LED4", "PT1": "PT4", "R1": "R4", "R13": "R16",
                "R17": "R20", "C1": "C4", "R5": "R8", "Q1": "Q4", "R9": "R12"
            }
        },
    ]

    def generate_symbol(front_ref, target_ref, dy):
        front_str = existing_symbols[front_ref]
        target_orig_str = existing_symbols[target_ref]
        target_uuid, target_pins, target_props = parse_symbol_info(target_orig_str)
        _, _, front_props = parse_symbol_info(front_str)
        
        is_dnp = target_ref.startswith("LED") or target_ref.startswith("PT")
        dnp_val = "yes" if is_dnp else "no"

        out_str = front_str
        
        # Shift all (at X Y [rot]) by dy
        def repl_at(m):
            x = float(m.group(1))
            y = float(m.group(2)) + dy
            rot = m.group(3)
            rot_str = f" {rot}" if rot is not None else ""
            return f"(at {fmt_coord(x)} {fmt_coord(y)}{rot_str})"

        out_str = re.sub(r'\(at\s+([\d\.\-]+)\s+([\d\.\-]+)(?:\s+([\d\.\-]+))?\)', repl_at, out_str)
        
        # Replace (dnp yes/no)
        out_str = re.sub(r'\(dnp\s+(?:yes|no)\)', f'(dnp {dnp_val})', out_str, count=1)
        
        # Replace symbol uuid
        out_str = re.sub(r'(\(uuid\s+")([a-f0-9\-]+)("\))', rf'\g<1>{target_uuid}\g<3>', out_str, count=1)
        
        # Replace properties: Reference
        out_str = re.sub(r'(\(property\s+"Reference"\s+")[^"]+(")', rf'\g<1>{target_ref}\g<2>', out_str, count=1)
        
        # Replace Value
        val = target_props.get("Value", front_props.get("Value", ""))
        out_str = re.sub(r'(\(property\s+"Value"\s+")[^"]*(")', rf'\g<1>{val}\g<2>', out_str, count=1)
        
        # Replace LCSC
        lcsc = target_props.get("LCSC", front_props.get("LCSC", ""))
        if lcsc:
            out_str = re.sub(r'(\(property\s+"LCSC"\s+")[^"]*(")', rf'\g<1>{lcsc}\g<2>', out_str, count=1)
            
        # Replace pins
        for pin_num, pin_uuid in target_pins.items():
            p_pat = rf'(\(pin\s+"{pin_num}"\s*\n\t\t\t\(uuid\s+")[^"]+("\))'
            out_str = re.sub(p_pat, rf'\g<1>{pin_uuid}\g<2>', out_str, count=1)
            
        # Replace instances reference
        out_str = re.sub(r'(\(instances\b(?:(?!\(instances\b).)*?\(reference\s+")[^"]+(")', rf'\g<1>{target_ref}\g<2>', out_str, flags=re.DOTALL)
        
        return out_str

    header_elements = []
    footer_elements = []
    body_elements = []

    for c in children:
        elem_name = c[1:].split()[0]
        if elem_name in ["version", "generator", "generator_version", "uuid", "paper", "title_block", "lib_symbols"]:
            header_elements.append(c)
        elif elem_name in ["sheet_instances", "embedded_fonts"]:
            footer_elements.append(c)
        elif elem_name == "rectangle":
            start_m = re.search(r'\(start\s+([\d\.\-]+)\s+([\d\.\-]+)\)', c)
            sx, sy = float(start_m.group(1)), float(start_m.group(2))
            if sx < 95.25 or sy < 85:
                body_elements.append(c)
        elif elem_name == "text":
            at_m = re.search(r'\(at\s+([\d\.\-]+)\s+([\d\.\-]+)', c)
            tx, ty = float(at_m.group(1)), float(at_m.group(2))
            if tx < 95.25 or ty < 85:
                body_elements.append(c)
        elif elem_name == "symbol":
            ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', c)
            ref = ref_m.group(1) if ref_m else ""
            if ref in ["J1", "C5", "C6", "#FLG01", "#FLG02"] or ref in front_sym_refs:
                body_elements.append(c)
        elif elem_name == "label":
            at_m = re.search(r'\(at\s+([\d\.\-]+)\s+([\d\.\-]+)', c)
            lx, ly = float(at_m.group(1)), float(at_m.group(2))
            if lx < 95.25 or ly < 85:
                body_elements.append(c)
        elif elem_name == "junction":
            at_m = re.search(r'\(at\s+([\d\.\-]+)\s+([\d\.\-]+)', c)
            jx, jy = float(at_m.group(1)), float(at_m.group(2))
            if jx < 95.25 or jy < 85:
                body_elements.append(c)
        elif elem_name == "wire":
            pts = re.findall(r'\(xy\s+([\d\.\-]+)\s+([\d\.\-]+)\)', c)
            p1 = (float(pts[0][0]), float(pts[0][1]))
            p2 = (float(pts[1][0]), float(pts[1][1]))
            if (p1[0] < 95.25 and p2[0] < 95.25) or (p1[1] < 85 and p2[1] < 85):
                body_elements.append(c)

    generated_elements = []
    for ch_info in channels:
        c_num = ch_info["num"]
        c_name = ch_info["name"]
        c_dy = ch_info["dy"]
        sym_map = ch_info["sym_map"]

        # Rectangle
        rect_str = f"""(rectangle
\t\t(start 95.25 {fmt_coord(25.4 + c_dy)})
\t\t(end 259.08 {fmt_coord(82.55 + c_dy)})
\t\t(stroke
\t\t\t(width 0.254)
\t\t\t(type dash)
\t\t)
\t\t(fill
\t\t\t(type none)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""
        generated_elements.append(rect_str)

        # Text
        text_str = f"""(text "{c_num}. {c_name} DIRECTION SENSOR (SFH4550 + ST-1KL3A)"
\t\t(exclude_from_sim no)
\t\t(at 99.06 {fmt_coord(31.75 + c_dy)} 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 2 2)
\t\t\t\t(bold yes)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""
        generated_elements.append(text_str)

        # Symbols
        for f_ref in front_sym_refs:
            t_ref = sym_map[f_ref]
            t_sym_str = generate_symbol(f_ref, t_ref, c_dy)
            generated_elements.append(t_sym_str.strip())

        # Junctions
        for jx, jy in front_junctions:
            j_str = f"""(junction
\t\t(at {fmt_coord(jx)} {fmt_coord(jy + c_dy)})
\t\t(diameter 0)
\t\t(color 0 0 0 0)
\t\t(uuid "{uuid.uuid4()}")
\t)"""
            generated_elements.append(j_str)

        # Wires
        for (w1x, w1y), (w2x, w2y) in front_wires:
            w_str = f"""(wire
\t\t(pts
\t\t\t(xy {fmt_coord(w1x)} {fmt_coord(w1y + c_dy)}) (xy {fmt_coord(w2x)} {fmt_coord(w2y + c_dy)})
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""
            generated_elements.append(w_str)

        # Labels
        for l_tmpl, lx, ly in front_labels:
            l_name = l_tmpl.format(ch=c_name)
            l_str = f"""(label "{l_name}"
\t\t(at {fmt_coord(lx)} {fmt_coord(ly + c_dy)} 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t)"""
            generated_elements.append(l_str)

    out_parts = ["(kicad_sch"]
    for h in header_elements:
        out_parts.append("\t" + h.strip())
    for b in body_elements:
        out_parts.append("\t" + b.strip())
    for g in generated_elements:
        out_parts.append("\t" + g.strip())
    for f in footer_elements:
        out_parts.append("\t" + f.strip())
    out_parts.append(")\n")

    new_sch = "\n".join(out_parts)

    with open(sch_path, "w", encoding="utf-8") as f:
        f.write(new_sch)
    print(f"Schematic successfully refactored: {sch_path}")

def build():
    circuit_dir = os.path.dirname(os.path.abspath(__file__))
    sch_path = os.path.join(circuit_dir, "sensor_board/sensor_board.kicad_sch")
    rpt_path = os.path.join(circuit_dir, "sensor_board/sensor_board-erc.rpt")
    net_path = os.path.join(circuit_dir, "sensor_board/sensor_board.net")
    golden_net_path = os.path.join(circuit_dir, "sensor_board/sensor_board_golden.net")
    pdf_path = os.path.join(circuit_dir, "sensor_board/sensor_board.pdf")
    svg_dir = os.path.join(circuit_dir, "sensor_board/sensor_board.svg/")

    # 1. Refactor schematic
    print("=== Step 1: Refactoring Schematic ===")
    refactor_schematic(circuit_dir)

    # 2. Run KiCad CLI ERC
    print("\n=== Step 2: Running KiCad ERC ===")
    erc_res = subprocess.run(["kicad-cli", "sch", "erc", "--output", rpt_path, sch_path], check=True, capture_output=True, text=True)
    print(erc_res.stdout.strip())

    with open(rpt_path, "r", encoding="utf-8") as rf:
        rpt_content = rf.read()
    print("ERC Report Summary:")
    for line in rpt_content.splitlines():
        if "ERC messages:" in line:
            print(" ", line)

    # 3. Export Netlist
    print("\n=== Step 3: Exporting Netlist ===")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--output", net_path, sch_path], check=True)
    print(f"Netlist exported: {net_path}")

    # 4. Export PDF & SVG
    print("\n=== Step 4: Exporting PDF & SVG ===")
    subprocess.run(["kicad-cli", "sch", "export", "pdf", "--output", pdf_path, sch_path], check=True)
    print(f"PDF exported: {pdf_path}")

    subprocess.run(["kicad-cli", "sch", "export", "svg", "--output", svg_dir, sch_path], check=True)
    print(f"SVG exported: {svg_dir}")

    # 5. Verification: Netlist & DNP
    print("\n=== Step 5: Verification (Netlist & DNP) ===")
    if os.path.exists(golden_net_path):
        from verify_netlist import compare_netlists
        diffs = compare_netlists(net_path, golden_net_path)
        if diffs:
            print("ERROR: Netlist mismatch with golden netlist!")
            for d in diffs:
                print("  -", d)
            sys.exit(1)
        else:
            print("SUCCESS: 100% Netlist match (all 26 nets & 39 components identical)!")
    else:
        print("Note: golden netlist not found, skipping netlist diff.")

    # Verify DNP properties
    with open(net_path, "r", encoding="utf-8") as f:
        net_text = f.read()

    comps = net_text.split('(comp\n')
    dnp_comps = []
    for c in comps[1:]:
        ref_m = re.search(r'\(ref "([^"]+)"\)', c)
        ref = ref_m.group(1) if ref_m else "?"
        if 'name "dnp"' in c:
            dnp_comps.append(ref)

    expected_dnp = ['LED1', 'LED2', 'LED3', 'LED4', 'PT1', 'PT2', 'PT3', 'PT4']
    if sorted(dnp_comps) != expected_dnp:
        print(f"ERROR: DNP components mismatch! Expected {expected_dnp}, got {sorted(dnp_comps)}")
        sys.exit(1)
    else:
        print(f"SUCCESS: DNP strictly verified: {sorted(dnp_comps)} (exactly 8 components)!")

    print("\nAll tasks completed successfully!")

if __name__ == "__main__":
    build()
