# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Draw the 60-bus tutorial topology from its saved VeraGrid project."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen


def draw_topology(grid: MultiCircuit, output: Path) -> None:
    """Render each saved bus and branch with the study's protection locations.

    :param grid: Loaded tutorial circuit.
    :param output: Destination without a file extension.
    :return: None.
    """
    coordinates: dict[str, tuple[float, float]] = dict()
    for index in range(30):
        coordinates[f'T{index:02d}'] = (float(index), 0.0)
    for tag, tap, direction in (('A', 6, -1), ('B', 13, 1), ('C', 20, -1)):
        for index in range(1, 11):
            coordinates[f'{tag}{index:02d}'] = (float(tap), direction * float(index))
    fig: Figure
    ax: Axes
    fig, ax = plt.subplots(figsize=(18, 11), constrained_layout=True)
    for line in grid.lines:
        start: tuple[float, float] = coordinates[line.bus_from.name]
        end: tuple[float, float] = coordinates[line.bus_to.name]
        ax.plot([start[0], end[0]], [start[1], end[1]], color='#496579', linewidth=1.8, zorder=1)
    for switch in grid.switch_devices:
        start = coordinates[switch.bus_from.name]
        end = coordinates[switch.bus_to.name]
        ax.plot([start[0], end[0]], [start[1], end[1]], color='#bd5b23', linewidth=2.8, zorder=1)
        ax.scatter([(start[0] + end[0]) / 2], [(start[1] + end[1]) / 2], marker='s',
                   color='#bd5b23', s=48, zorder=3)
    for bus in grid.buses:
        x: float
        y: float
        x, y = coordinates[bus.name]
        ax.scatter([x], [y], color='#17384c', s=17, zorder=2)
        if bus.name.startswith('T'):
            ax.text(x, y - 0.35, bus.name, ha='center', va='top', fontsize=7.5, color='#223c4c')
        else:
            ax.text(x + 0.23, y, bus.name, ha='left', va='center', fontsize=8, color='#223c4c')
    for name, xy, offset in (('Head relay / breaker', (0.5, 0.0), (-1.0, 2.1)),
                             ('A fuse', (6.0, -0.5), (4.0, -2.0)),
                             ('Mid recloser', (8.5, 0.0), (8.0, 2.7)),
                             ('B fuse', (13.0, 0.5), (14.7, 1.8)),
                             ('Downstream relay / breaker', (16.5, 0.0), (16.0, 2.5)),
                             ('C fuse', (20.0, -0.5), (18.0, -2.0))):
        ax.annotate(name, xy=xy, xytext=offset, fontsize=9.2, color='#8b3d13',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#d8b09b'),
                    arrowprops=dict(arrowstyle='-', color='#bd5b23', linewidth=1.0), zorder=4)
    for name in ('A10', 'B10', 'C10', 'T29'):
        x, y = coordinates[name]
        ax.scatter([x], [y], marker='*', s=140, color='#c83939', edgecolor='white', linewidth=0.7, zorder=5)
    ax.text(0.0, 0.55, '11 kV source', fontsize=10, fontweight='bold', color='#17384c')
    ax.text(1.0, -11.2, 'Red stars: declared fault locations    Orange squares: controlled switches',
            fontsize=9, color='#334b5a')
    ax.set_title('60-bus radial distribution feeder: protection and fault locations', fontsize=15, fontweight='bold')
    ax.set_xlim(-1.8, 31.0)
    ax.set_ylim(-11.8, 11.8)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off')
    fig.savefig(output.with_suffix('.png'), dpi=180, facecolor='white')
    fig.savefig(output.with_suffix('.svg'), facecolor='white')
    plt.close(fig)


def main() -> None:
    """Load the tutorial project and write the documentation topology figure.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parent
    project: Path = directory / 'zero_to_hero_60.veragrid'
    output: Path = directory.parents[1] / 'doc' / 'md_source' / 'figures' / 'protection' / 'hero_60_topology'
    grid: MultiCircuit = FileOpen(str(project)).open()
    draw_topology(grid, output)
    print(f'Wrote {output}.png and .svg')


if __name__ == '__main__':
    main()
