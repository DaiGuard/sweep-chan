#!/usr/bin/env python3
import os
import re
import uuid
import subprocess

def extract_sexp_block_at(text, idx):
    depth = 0
    end_idx = idx
    for i in range(idx, len(text)):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                end_idx = i + 1
                break
    return text[idx:end_idx], end_idx

def get_pin_offset(sym_def_pin, rot=0):
    sx, sy = sym_def_pin
    rot = int(rot) % 360
    if rot == 0:
        return (sx, -sy)
    elif rot == 90:
        return (-sy, -sx)
    elif rot == 180:
        return (-sx, sy)
    elif rot == 270:
        return (sy, sx)
    else:
        raise ValueError(f"Unsupported rotation: {rot}")

class SchBuilder:
    def __init__(self, sch_path):
        self.sch_path = sch_path
        with open(sch_path, 'r', encoding='utf-8') as f:
            self.raw_content = f.read()

        # Parse header
        ls_idx = self.raw_content.find('(lib_symbols')
        self.header = self.raw_content[:ls_idx].strip()

        # Parse lib_symbols using sexp
        self.lib_symbols_text, ls_end = extract_sexp_block_at(self.raw_content, ls_idx)

        # Parse pin positions for each library symbol
        self.lib_pins = {}
        for sym_match in re.finditer(r'\t\t\(symbol "([^"]+)"(.*?)(?=\n\t\t\(symbol|\Z)', self.lib_symbols_text, re.DOTALL):
            sname = sym_match.group(1)
            body = sym_match.group(2)
            pins = {}
            for p in re.finditer(r'\(pin\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)\s+\(length\s+([-\d.]+)\).*?\(name\s+"([^"]*)".*?\(number\s+"([^"]+)"', body, re.DOTALL):
                pins[p.group(8)] = (float(p.group(3)), float(p.group(4)))
            self.lib_pins[sname] = pins

        # Parse all existing symbol instances from raw_content after ls_end
        self.symbols = {}
        for m in re.finditer(r'\n[\t ]*\(symbol\s+\(lib_id', self.raw_content[ls_end:]):
            rel_idx = m.start()
            s_idx = ls_end + rel_idx + self.raw_content[ls_end + rel_idx:].find('(')
            s_block, _ = extract_sexp_block_at(self.raw_content, s_idx)
            lib_id_m = re.search(r'\(lib_id "([^"]+)"\)', s_block)
            ref_m = re.search(r'\(property "Reference" "([^"]+)"', s_block)
            if lib_id_m and ref_m:
                ref = ref_m.group(1)
                self.symbols[ref] = {
                    'lib_id': lib_id_m.group(1),
                    'raw': s_block
                }

        self.placed_symbols = {}
        self.wires = []
        self.junctions = set()
        self.labels = []
        self.rectangles = []
        self.texts = []
        self.no_connects = []
        self.paper = "A4"

    def set_paper(self, paper_size):
        self.paper = paper_size

    def add_lib_symbol(self, sym_name, sym_body):
        pins = {}
        for p in re.finditer(r'\(pin\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)\s+\(length\s+([-\d.]+)\).*?\(name\s+"([^"]*)".*?\(number\s+"([^"]+)"', sym_body, re.DOTALL):
            pins[p.group(8)] = (float(p.group(3)), float(p.group(4)))
        self.lib_pins[sym_name] = pins
        # insert into lib_symbols_text before closing parenthesis
        idx = self.lib_symbols_text.rfind(')')
        if idx != -1:
            self.lib_symbols_text = self.lib_symbols_text[:idx] + '\n\t\t' + sym_body.strip() + '\n\t)'

    def update_symbol_property(self, ref, key, val):
        if ref not in self.symbols:
            raise KeyError(f"Symbol {ref} not found")
        s_raw = self.symbols[ref]['raw']
        pattern = rf'\(property\s+"{key}"\s+"[^"]*"'
        if re.search(pattern, s_raw):
            s_raw = re.sub(pattern, f'(property "{key}" "{val}"', s_raw, count=1)
        else:
            pin_idx = s_raw.find('(pin ')
            if pin_idx != -1:
                prop_str = f'\t\t(property "{key}" "{val}"\n\t\t\t(at 0 0 0)\n\t\t\t(effects (font (size 1.27 1.27)))\n\t\t)\n'
                s_raw = s_raw[:pin_idx] + prop_str + s_raw[pin_idx:]
        self.symbols[ref]['raw'] = s_raw

    def set_symbol_lib_id(self, ref, new_lib_id):
        if ref not in self.symbols:
            raise KeyError(f"Symbol {ref} not found")
        s_raw = self.symbols[ref]['raw']
        s_raw = re.sub(r'\(lib_id\s+"[^"]+"\)', f'(lib_id "{new_lib_id}")', s_raw, count=1)
        self.symbols[ref]['lib_id'] = new_lib_id
        self.symbols[ref]['raw'] = s_raw


    def place_symbol(self, ref, x, y, rot=0):
        if ref not in self.symbols:
            raise KeyError(f"Symbol {ref} not found in original schematic")
        sym_info = self.symbols[ref]
        lib_id = sym_info['lib_id']

        # Parse old at
        old_at_m = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', sym_info['raw'])
        old_x = float(old_at_m.group(1))
        old_y = float(old_at_m.group(2))
        old_rot = float(old_at_m.group(3)) if old_at_m.group(3) else 0.0

        raw = sym_info['raw']
        dx = x - old_x
        dy = y - old_y

        # Replace top-level (at x y rot)
        raw = re.sub(r'\(at\s+[-\d.]+\s+[-\d.]+(?:\s+[-\d.]+)?\)', f'(at {x:.2f} {y:.2f} {rot})', raw, count=1)

        # Update all property (at px py prot) positions inside this symbol
        def update_prop_at(match):
            px = float(match.group(1)) + dx
            py = float(match.group(2)) + dy
            prot = match.group(3) if match.group(3) else "0"
            return f'(at {px:.2f} {py:.2f} {prot})'

        def update_property(match):
            prop_content = match.group(0)
            return re.sub(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', update_prop_at, prop_content, count=1)

        raw = re.sub(r'\(property\s+"[^"]+"\s+"[^"]*"\s+\(at\s+[-\d.]+\s+[-\d.]+(?:\s+[-\d.]+)?\).*?\)', update_property, raw, flags=re.DOTALL)

        self.placed_symbols[ref] = {
            'x': x,
            'y': y,
            'rot': rot,
            'lib_id': lib_id,
            'raw': raw
        }

    def get_pin_pos(self, ref, pin_num):
        if ref not in self.placed_symbols:
            raise KeyError(f"Symbol {ref} has not been placed yet")
        pinfo = self.placed_symbols[ref]
        lib_id = pinfo['lib_id']
        pin_offsets = self.lib_pins[lib_id]
        if str(pin_num) not in pin_offsets:
            raise KeyError(f"Pin {pin_num} not in symbol {lib_id}")
        sx, sy = pin_offsets[str(pin_num)]
        dx, dy = get_pin_offset((sx, sy), pinfo['rot'])
        return (round(pinfo['x'] + dx, 2), round(pinfo['y'] + dy, 2))

    def add_wire(self, p1, p2):
        x1, y1 = round(p1[0], 2), round(p1[1], 2)
        x2, y2 = round(p2[0], 2), round(p2[1], 2)
        if (x1, y1) == (x2, y2):
            return
        self.wires.append(((x1, y1), (x2, y2)))

    def add_wire_path(self, pts):
        for i in range(len(pts) - 1):
            self.add_wire(pts[i], pts[i+1])

    def add_junction(self, p):
        self.junctions.add((round(p[0], 2), round(p[1], 2)))

    def add_label(self, name, p, rot=0):
        self.labels.append({
            'name': name,
            'x': round(p[0], 2),
            'y': round(p[1], 2),
            'rot': rot
        })

    def add_no_connect(self, p):
        self.no_connects.append((round(p[0], 2), round(p[1], 2)))

    def add_block_box(self, p1, p2):
        self.rectangles.append((
            min(p1[0], p2[0]), min(p1[1], p2[1]),
            max(p1[0], p2[0]), max(p1[1], p2[1])
        ))

    def add_title(self, text, p, size=2.5):
        self.texts.append({
            'text': text,
            'x': round(p[0], 2),
            'y': round(p[1], 2),
            'size': size
        })

    def render(self):
        hdr = re.sub(r'\(paper "[^"]+"\)', f'(paper "{self.paper}")', self.header)
        out = [hdr, '\t' + self.lib_symbols_text]

        # Add rectangles (boxes)
        for r in self.rectangles:
            u = str(uuid.uuid4())
            out.append(f'\t(rectangle\n\t\t(start {r[0]:.2f} {r[1]:.2f})\n\t\t(end {r[2]:.2f} {r[3]:.2f})\n\t\t(stroke\n\t\t\t(width 0.254)\n\t\t\t(type dash)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "{u}")\n\t)')

        # Add section titles
        for t in self.texts:
            u = str(uuid.uuid4())
            out.append(f'\t(text "{t["text"]}"\n\t\t(at {t["x"]:.2f} {t["y"]:.2f} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {t["size"]} {t["size"]})\n\t\t\t\t(bold yes)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{u}")\n\t)')

        # Add placed symbols
        for ref, sym in self.placed_symbols.items():
            out.append(sym['raw'])

        # Add junctions
        for j in sorted(self.junctions):
            u = str(uuid.uuid4())
            out.append(f'\t(junction\n\t\t(at {j[0]:.2f} {j[1]:.2f})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{u}")\n\t)')

        # Add no_connects
        for nc in self.no_connects:
            u = str(uuid.uuid4())
            out.append(f'\t(no_connect\n\t\t(at {nc[0]:.2f} {nc[1]:.2f})\n\t\t(uuid "{u}")\n\t)')

        # Add wires
        for w in self.wires:
            u = str(uuid.uuid4())
            out.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {w[0][0]:.2f} {w[0][1]:.2f}) (xy {w[1][0]:.2f} {w[1][1]:.2f})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{u}")\n\t)')

        # Add labels
        for l in self.labels:
            u = str(uuid.uuid4())
            out.append(f'\t(label "{l["name"]}"\n\t\t(at {l["x"]:.2f} {l["y"]:.2f} {l["rot"]})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{u}")\n\t)')

        out.append('\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n)')
        return '\n'.join(out)
