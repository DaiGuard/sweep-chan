"""Exports course maze information from course.blend to course_map.json.

This script can be executed either:
1. Inside Blender's Python environment (e.g. via Blender MCP or CLI `blender -b ...`):
   Directly extracts wall visibility and writes course_map.json.
2. Directly from shell with Python (e.g. `uv run python -m sweep_sim.export_course_map`):
   Invokes Blender in background mode to perform the extraction.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys


def extract_course_map_data(bpy_module) -> dict:
    """Extracts 16x8 maze cell wall data from the active Blender scene."""
    bpy = bpy_module

    wall_empties = [
        o for o in bpy.data.objects if o.parent and o.parent.name == 'WallGroup'
    ]
    x_wall_present: dict[tuple[int, int], bool] = {}
    y_wall_present: dict[tuple[int, int], bool] = {}

    for we in wall_empties:
        children = [c for c in bpy.data.objects if c.parent == we]
        if not children:
            continue
        sub = children[0]
        lx = we.location.x
        lz = we.location.z
        ry = we.rotation_euler.y
        gx = round(lx / 180.0)
        gy = round(-lz / 180.0)
        is_x_wall = abs(ry - (-math.pi / 2)) < 0.1
        present = not sub.hide_viewport

        if is_x_wall:
            x_wall_present[(gx, gy)] = present
        else:
            y_wall_present[(gx, gy)] = present

    cells = []
    bitmask_grid = []

    for y in range(8):
        row_cells = []
        row_masks = []
        for x in range(16):
            n = bool(x_wall_present.get((x, y + 1), False))
            s = bool(x_wall_present.get((x, y), False))
            e = bool(y_wall_present.get((x + 1, y), False))
            w = bool(y_wall_present.get((x, y), False))

            mask = (1 if n else 0) | (2 if e else 0) | (4 if s else 0) | (8 if w else 0)

            row_cells.append({
                'x': x,
                'y': y,
                'walls': {
                    'north': n,
                    'east': e,
                    'south': s,
                    'west': w,
                },
                'bitmask': mask,
            })
            row_masks.append(mask)
        cells.append(row_cells)
        bitmask_grid.append(row_masks)

    return {
        'format_version': '1.0',
        'metadata': {
            'name': 'sweep_chan_course_16x8',
            'description': 'RoboSweep 16x8 maze course generated from course.blend',
            'cols': 16,
            'rows': 8,
            'cell_size_m': 0.18,
            'total_cells': 128,
            'coordinate_system': {
                'origin': 'south_west (cell 0,0)',
                'x_axis': 'east (+X: cols 0..15)',
                'y_axis': 'north (+Y: rows 0..7)',
            },
            'start_positions': [
                {'id': 'SW', 'x': 0, 'y': 0, 'name': 'South-West'},
                {'id': 'SE', 'x': 15, 'y': 0, 'name': 'South-East'},
                {'id': 'NW', 'x': 0, 'y': 7, 'name': 'North-West'},
                {'id': 'NE', 'x': 15, 'y': 7, 'name': 'North-East'},
            ],
            'bitmask_definition': {
                'NORTH': 1,
                'EAST': 2,
                'SOUTH': 4,
                'WEST': 8,
            },
        },
        'bitmask_grid': bitmask_grid,
        'cells': cells,
    }


def main() -> None:
    """Main entrypoint supporting both inside-Blender and standalone invocation."""
    script_dir = Path(__file__).resolve().parent
    # Workspace root: find models directory relative to script
    models_dir = script_dir.parents[2] / 'models' if (script_dir.parents[2] / 'models').exists() else script_dir.parents[1] / 'models'
    if not models_dir.exists():
        # Fallback to standard path
        models_dir = Path('/home/dai_guard/Workspaces/sweep-chan/sweep_sim/models')

    course_dir = models_dir / 'course'
    blend_file = course_dir / 'course.blend' if (course_dir / 'course.blend').exists() else models_dir / 'course.blend'
    json_file = course_dir / 'course_map.json' if course_dir.exists() else models_dir / 'course_map.json'

    # Check if running inside Blender
    try:
        import bpy  # pylint: disable=import-outside-toplevel
        is_blender = True
    except ImportError:
        is_blender = False

    if is_blender:
        print(f'Extracting course map data from active Blender scene...')
        data = extract_course_map_data(bpy)
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f'Successfully exported course map to: {json_file}')
    else:
        # Running from external Python: invoke Blender CLI
        print(f'Invoking Blender to extract course map from {blend_file}...')
        cmd = [
            'blender',
            '-b',
            str(blend_file),
            '--python',
            str(Path(__file__).resolve()),
        ]
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.returncode == 0:
            print(f'Course map export finished successfully: {json_file}')
        else:
            print(f'Error executing Blender: {result.stderr}', file=sys.stderr)
            sys.exit(result.returncode)


if __name__ == '__main__':
    main()
