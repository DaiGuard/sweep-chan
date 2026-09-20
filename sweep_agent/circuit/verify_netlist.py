#!/usr/bin/env python3
import sys
import re

def parse_netlist(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Parse components
    comps = {}
    comp_matches = re.findall(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]*)"\)\s+\(footprint "([^"]*)"\)', content)
    for ref, val, fp in comp_matches:
        comps[ref] = {'value': val, 'footprint': fp}

    # Parse nets
    nets = {}
    # Find all (net ...) blocks
    # Note: net blocks can have multiple nodes: (node (ref "...") (pin "..."))
    # Let us extract net blocks using regex or parentheses matching
    net_tokens = re.split(r'\(net\s+', content)
    for token in net_tokens[1:]:
        name_match = re.search(r'\(name "([^"]+)"\)', token)
        if not name_match:
            continue
        net_name = name_match.group(1)
        nodes = set()
        node_matches = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', token)
        for ref, pin in node_matches:
            nodes.add((ref, pin))
        nets[net_name] = nodes

    return comps, nets

def compare_netlists(file1, file2):
    comps1, nets1 = parse_netlist(file1)
    comps2, nets2 = parse_netlist(file2)

    diffs = []

    # Compare components
    if set(comps1.keys()) != set(comps2.keys()):
        diffs.append(f"Component refs mismatch: {set(comps1.keys()) ^ set(comps2.keys())}")
    else:
        for ref in comps1:
            if comps1[ref] != comps2[ref]:
                diffs.append(f"Component {ref} properties mismatch: {comps1[ref]} vs {comps2[ref]}")

    # Compare nets
    # In KiCad, auto-generated unconnected net names might have slight differences if uuids change,
    # but regular named nets and connected nets must match.
    # Actually, we want 100% net match!
    # For unconnected nets, e.g. unconnected-(SW1-Pad3), check if pin matches.
    
    # Map pin -> net name
    pin_to_net1 = {}
    for net, nodes in nets1.items():
        for ref, pin in nodes:
            pin_to_net1[(ref, pin)] = net

    pin_to_net2 = {}
    for net, nodes in nets2.items():
        for ref, pin in nodes:
            pin_to_net2[(ref, pin)] = net

    all_pins = set(pin_to_net1.keys()) | set(pin_to_net2.keys())
    for p in sorted(all_pins):
        n1 = pin_to_net1.get(p)
        n2 = pin_to_net2.get(p)
        if n1 != n2:
            # Check if both are unconnected pins of the same pad
            if n1 and n2 and "unconnected-" in n1 and "unconnected-" in n2:
                continue
            diffs.append(f"Pin {p[0]}.{p[1]} net mismatch: {n1} vs {n2}")

    # Check that connected node clusters match
    # For every net in nets1, find matching net in nets2
    for net1, nodes1 in nets1.items():
        if "unconnected-" in net1:
            continue
        if net1 not in nets2:
            diffs.append(f"Net '{net1}' present in {file1} but missing in {file2}")
        elif nodes1 != nets2[net1]:
            diffs.append(f"Net '{net1}' nodes mismatch:\n  File1: {sorted(nodes1)}\n  File2: {sorted(nets2[net1])}")

    for net2, nodes2 in nets2.items():
        if "unconnected-" in net2:
            continue
        if net2 not in nets1:
            diffs.append(f"Net '{net2}' present in {file2} but missing in {file1}")

    return diffs

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <file1.net> <file2.net>")
        sys.exit(1)

    diffs = compare_netlists(sys.argv[1], sys.argv[2])
    if diffs:
        print(f"FAILED: Found {len(diffs)} differences:")
        for d in diffs:
            print("  -", d)
        sys.exit(1)
    else:
        print("SUCCESS: Netlists are 100% identical in components, values, footprints, and net connections!")
        sys.exit(0)
