# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypSeldir(DGSElement):
    """PowerFactory TypSeldir protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'relaymodel', 'dir1pos', 'dir2pos', 'dir3pos', 'dir4pos', 'dir5pos', 'rs50P32P', 'rs50GFP', 'rs50GRP', 'rZ0F', 'rZ0R', 'rZ0', 'rphi0', 'rs50LP', 'ra0', 'rs50QF', 'rs50QR', 'rZ2F', 'rZ2R', 'rZm', 'rphi', 'ra2', 'rk2', 'iSchemeStatus', 'Ts', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "TypSeldir"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("relaymodel", "a:20", "relaymodel", py_name="relaymodel"),
        DgsProperty("dir1pos", "a:20", "dir1pos", py_name="dir1pos"),
        DgsProperty("dir2pos", "a:20", "dir2pos", py_name="dir2pos"),
        DgsProperty("dir3pos", "a:20", "dir3pos", py_name="dir3pos"),
        DgsProperty("dir4pos", "a:20", "dir4pos", py_name="dir4pos"),
        DgsProperty("dir5pos", "a:20", "dir5pos", py_name="dir5pos"),
        DgsProperty("rs50P32P", "a:80", "rs50P32P", py_name="rs50P32P"),
        DgsProperty("rs50GFP", "a:80", "rs50GFP", py_name="rs50GFP"),
        DgsProperty("rs50GRP", "a:80", "rs50GRP", py_name="rs50GRP"),
        DgsProperty("rZ0F", "a:80", "rZ0F", py_name="rZ0F"),
        DgsProperty("rZ0R", "a:80", "rZ0R", py_name="rZ0R"),
        DgsProperty("rZ0", "a:80", "rZ0", py_name="rZ0"),
        DgsProperty("rphi0", "a:80", "rphi0", py_name="rphi0"),
        DgsProperty("rs50LP", "a:80", "rs50LP", py_name="rs50LP"),
        DgsProperty("ra0", "a:80", "ra0", py_name="ra0"),
        DgsProperty("rs50QF", "a:80", "rs50QF", py_name="rs50QF"),
        DgsProperty("rs50QR", "a:80", "rs50QR", py_name="rs50QR"),
        DgsProperty("rZ2F", "a:80", "rZ2F", py_name="rZ2F"),
        DgsProperty("rZ2R", "a:80", "rZ2R", py_name="rZ2R"),
        DgsProperty("rZm", "a:80", "rZm", py_name="rZm"),
        DgsProperty("rphi", "a:80", "rphi", py_name="rphi"),
        DgsProperty("ra2", "a:80", "ra2", py_name="ra2"),
        DgsProperty("rk2", "a:80", "rk2", py_name="rk2"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize TypSeldir fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.relaymodel: str = ""
        self.dir1pos: str = ""
        self.dir2pos: str = ""
        self.dir3pos: str = ""
        self.dir4pos: str = ""
        self.dir5pos: str = ""
        self.rs50P32P: str = ""
        self.rs50GFP: str = ""
        self.rs50GRP: str = ""
        self.rZ0F: str = ""
        self.rZ0R: str = ""
        self.rZ0: str = ""
        self.rphi0: str = ""
        self.rs50LP: str = ""
        self.ra0: str = ""
        self.rs50QF: str = ""
        self.rs50QR: str = ""
        self.rZ2F: str = ""
        self.rZ2R: str = ""
        self.rZm: str = ""
        self.rphi: str = ""
        self.ra2: str = ""
        self.rk2: str = ""
        self.iSchemeStatus: int = 0
        self.Ts: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
