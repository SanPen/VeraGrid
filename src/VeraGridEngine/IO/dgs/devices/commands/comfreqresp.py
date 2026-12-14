# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComFreqresp(DGSElement):
    """PowerFactory ComFreqresp command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'pinsign', 'iSchemeStatus', 'iopt_unity', 'fr_outcase', 'iopt_bode', 'iopt_nyq', 'stepNum', 'startstep', 'endstep', 'iopt_robind', 'winnum', 'phswrp', 'savegrid', 'iopt_reuse', 'rndphs', 'optphs', 'trimfreq', 'dbgmod', 'iopt_osb', 'shwosbin', 'iopt_lin', 'iopt_osn', 'shwosnin', 'iopt_shwpos', 'iopt_amp', 'signaltype', 'samplerate', 'nSamples', 'shiftphase', 'iopt_evts', 'zeroinit', 'order', 'freq_step', 'Mmc', 'freqFrom', 'freqTo', 'freqAmp', 'freqPhs', 'magTol', 'phiTol', 'fundFreq', 'timeDelay', 'phaseShift', 'gnrl_modif', 'seedval', 'root_id', 'pcomp', 'pdslin', 'pelm', 'pinc', 'pResults', "raw_pfd_payload")
    element_type = "ComFreqresp"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('pinsign', 200), ('iSchemeStatus', 101), ('iopt_unity', 101), ('fr_outcase', 101), ('iopt_bode', 101), ('iopt_nyq', 101), ('stepNum', 101), ('startstep', 101), ('endstep', 101), ('iopt_robind', 101), ('winnum', 101), ('phswrp', 101), ('savegrid', 101), ('iopt_reuse', 101), ('rndphs', 101), ('optphs', 101), ('trimfreq', 101), ('dbgmod', 101), ('iopt_osb', 101), ('shwosbin', 101), ('iopt_lin', 101), ('iopt_osn', 101), ('shwosnin', 101), ('iopt_shwpos', 101), ('iopt_amp', 101), ('signaltype', 101), ('samplerate', 101), ('nSamples', 101), ('shiftphase', 101), ('iopt_evts', 101), ('zeroinit', 101), ('order', 102), ('freq_step', 102), ('Mmc', 102), ('freqFrom', 102), ('freqTo', 102), ('freqAmp', 102), ('freqPhs', 102), ('magTol', 102), ('phiTol', 102), ('fundFreq', 102), ('timeDelay', 102), ('phaseShift', 102), ('gnrl_modif', 104), ('seedval', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('pcomp', 400), ('pdslin', 400), ('pelm', 400), ('pinc', 400), ('pResults', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("pinsign", "a:60", "pinsign", py_name="pinsign"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_unity", "i", "iopt_unity", py_name="iopt_unity"),
        DgsProperty("fr_outcase", "i", "fr_outcase", py_name="fr_outcase"),
        DgsProperty("iopt_bode", "i", "iopt_bode", py_name="iopt_bode"),
        DgsProperty("iopt_nyq", "i", "iopt_nyq", py_name="iopt_nyq"),
        DgsProperty("stepNum", "i", "stepNum", py_name="stepNum"),
        DgsProperty("startstep", "i", "startstep", py_name="startstep"),
        DgsProperty("endstep", "i", "endstep", py_name="endstep"),
        DgsProperty("iopt_robind", "i", "iopt_robind", py_name="iopt_robind"),
        DgsProperty("winnum", "i", "winnum", py_name="winnum"),
        DgsProperty("phswrp", "i", "phswrp", py_name="phswrp"),
        DgsProperty("savegrid", "i", "savegrid", py_name="savegrid"),
        DgsProperty("iopt_reuse", "i", "iopt_reuse", py_name="iopt_reuse"),
        DgsProperty("rndphs", "i", "rndphs", py_name="rndphs"),
        DgsProperty("optphs", "i", "optphs", py_name="optphs"),
        DgsProperty("trimfreq", "i", "trimfreq", py_name="trimfreq"),
        DgsProperty("dbgmod", "i", "dbgmod", py_name="dbgmod"),
        DgsProperty("iopt_osb", "i", "iopt_osb", py_name="iopt_osb"),
        DgsProperty("shwosbin", "i", "shwosbin", py_name="shwosbin"),
        DgsProperty("iopt_lin", "i", "iopt_lin", py_name="iopt_lin"),
        DgsProperty("iopt_osn", "i", "iopt_osn", py_name="iopt_osn"),
        DgsProperty("shwosnin", "i", "shwosnin", py_name="shwosnin"),
        DgsProperty("iopt_shwpos", "i", "iopt_shwpos", py_name="iopt_shwpos"),
        DgsProperty("iopt_amp", "i", "iopt_amp", py_name="iopt_amp"),
        DgsProperty("signaltype", "i", "signaltype", py_name="signaltype"),
        DgsProperty("samplerate", "i", "samplerate", py_name="samplerate"),
        DgsProperty("nSamples", "i", "nSamples", py_name="nSamples"),
        DgsProperty("shiftphase", "i", "shiftphase", py_name="shiftphase"),
        DgsProperty("iopt_evts", "i", "iopt_evts", py_name="iopt_evts"),
        DgsProperty("zeroinit", "i", "zeroinit", py_name="zeroinit"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("freq_step", "r", "freq_step", py_name="freq_step"),
        DgsProperty("Mmc", "r", "Mmc", py_name="Mmc"),
        DgsProperty("freqFrom", "r", "freqFrom", py_name="freqFrom"),
        DgsProperty("freqTo", "r", "freqTo", py_name="freqTo"),
        DgsProperty("freqAmp", "r", "freqAmp", py_name="freqAmp"),
        DgsProperty("freqPhs", "r", "freqPhs", py_name="freqPhs"),
        DgsProperty("magTol", "r", "magTol", py_name="magTol"),
        DgsProperty("phiTol", "r", "phiTol", py_name="phiTol"),
        DgsProperty("fundFreq", "r", "fundFreq", py_name="fundFreq"),
        DgsProperty("timeDelay", "r", "timeDelay", py_name="timeDelay"),
        DgsProperty("phaseShift", "r", "phaseShift", py_name="phaseShift"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("seedval", "i", "seedval", py_name="seedval"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pcomp", "p", "pcomp", py_name="pcomp"),
        DgsProperty("pdslin", "p", "pdslin", py_name="pdslin"),
        DgsProperty("pelm", "p", "pelm", py_name="pelm"),
        DgsProperty("pinc", "p", "pinc", py_name="pinc"),
        DgsProperty("pResults", "p", "pResults", py_name="pResults"),
    ]

    def __init__(self) -> None:
        """Initialize source command settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.pinsign: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_unity: int = 0
        self.fr_outcase: int = 0
        self.iopt_bode: int = 0
        self.iopt_nyq: int = 0
        self.stepNum: int = 0
        self.startstep: int = 0
        self.endstep: int = 0
        self.iopt_robind: int = 0
        self.winnum: int = 0
        self.phswrp: int = 0
        self.savegrid: int = 0
        self.iopt_reuse: int = 0
        self.rndphs: int = 0
        self.optphs: int = 0
        self.trimfreq: int = 0
        self.dbgmod: int = 0
        self.iopt_osb: int = 0
        self.shwosbin: int = 0
        self.iopt_lin: int = 0
        self.iopt_osn: int = 0
        self.shwosnin: int = 0
        self.iopt_shwpos: int = 0
        self.iopt_amp: int = 0
        self.signaltype: int = 0
        self.samplerate: int = 0
        self.nSamples: int = 0
        self.shiftphase: int = 0
        self.iopt_evts: int = 0
        self.zeroinit: int = 0
        self.order: float = 0.0
        self.freq_step: float = 0.0
        self.Mmc: float = 0.0
        self.freqFrom: float = 0.0
        self.freqTo: float = 0.0
        self.freqAmp: float = 0.0
        self.freqPhs: float = 0.0
        self.magTol: float = 0.0
        self.phiTol: float = 0.0
        self.fundFreq: float = 0.0
        self.timeDelay: float = 0.0
        self.phaseShift: float = 0.0
        self.gnrl_modif: int = 0
        self.seedval: int = 0
        self.root_id: str | None = None
        self.pcomp: str | None = None
        self.pdslin: str | None = None
        self.pelm: str | None = None
        self.pinc: str | None = None
        self.pResults: str | None = None
        self.raw_pfd_payload: bytes | None = None
