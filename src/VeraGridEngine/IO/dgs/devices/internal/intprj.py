# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, parse_dgs_reference_vector, parse_dgs_text_array, split_dgs_line



class IntPrj(DGSElement):
    """PowerFactory IntPrj project data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'appr_modby', 'clenexp', 'cspqexp', 'currency', 'tags', 'pfm_statname', 'iSchemeStatus', 'appr_status', 'share_allowCopy', 'ilenunit', 'iAutoSlack', 'deletionBehaviour', 'iStatus', 'iFlowOrient', 'iCalcSymComp', 'iAutoOufOfServ', 'der_noUpdates', 'der_mergeNtf', 'optionNotifyAgain', 'st_rec_all', 'st_rec_current', 'st_rec_versions', 'st_rec_recbin', 'st_rec_retention', 'st_rec_purgeable', 'st_retention', 'st_purgeauto', 'st_purgeautoprd', 'st_prjdel', 'st_prjdeldays', 'pfm_dsm', 'CTLimit', 'CTLimitNum', 'ComTradeUp', 'UpRepeat', 'online_open', 'onlineDig_open', 'close_plots', 'iBuildNo', 'iTowEarthRed', 'ctdTime', 'ctdDays', 'Sbase', 'rmin', 'gmin', 'ymodmin', 'gnrl_modif', 'appr_modif', 'iStartTime', 'iEndTime', 'base_versionId', 'der_mergeNtfTime', 'lastNotifiedVersionTime', 'st_rec_date', 'icreation', 'st_purgedate', 'st_activationdate', 'archiveDate', 'ctdStart', 'ctdEnd', 'desc', 'archivingComments', 'archivedBy', 'root_id', 'pCase', 'pfm_data_path', 'pfm_plots_path', 'pfm_func_path', 'pfm_online', 'pfm_onlineDig', 'pfm_auto_path', 'pMigrPrj', "share_a", "share_g", "project_id", "version_id", "project_mapped", "fkey_prefix", "customPrjDir", "pfm_files", "raw_pfd_payload")
    element_type = "IntPrj"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("clenexp", "a:6", "clenexp", py_name="clenexp"),
        DgsProperty("cspqexp", "a:6", "cspqexp", py_name="cspqexp"),
        DgsProperty("currency", "a:6", "currency", py_name="currency"),
        DgsProperty("tags", "a:510", "tags", py_name="tags"),
        DgsProperty("pfm_statname", "a:80", "pfm_statname", py_name="pfm_statname"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("share_allowCopy", "i", "share_allowCopy", py_name="share_allowCopy"),
        DgsProperty("ilenunit", "i", "ilenunit", py_name="ilenunit"),
        DgsProperty("iAutoSlack", "i", "iAutoSlack", py_name="iAutoSlack"),
        DgsProperty("deletionBehaviour", "i", "deletionBehaviour", py_name="deletionBehaviour", optional=True),
        DgsProperty("iStatus", "i", "iStatus", py_name="iStatus"),
        DgsProperty("iFlowOrient", "i", "iFlowOrient", py_name="iFlowOrient"),
        DgsProperty("iCalcSymComp", "i", "iCalcSymComp", py_name="iCalcSymComp"),
        DgsProperty("iAutoOufOfServ", "i", "iAutoOufOfServ", py_name="iAutoOufOfServ"),
        DgsProperty("der_noUpdates", "i", "der_noUpdates", py_name="der_noUpdates"),
        DgsProperty("der_mergeNtf", "i", "der_mergeNtf", py_name="der_mergeNtf"),
        DgsProperty("optionNotifyAgain", "i", "optionNotifyAgain", py_name="optionNotifyAgain"),
        DgsProperty("st_rec_all", "i", "st_rec_all", py_name="st_rec_all"),
        DgsProperty("st_rec_current", "i", "st_rec_current", py_name="st_rec_current"),
        DgsProperty("st_rec_versions", "i", "st_rec_versions", py_name="st_rec_versions"),
        DgsProperty("st_rec_recbin", "i", "st_rec_recbin", py_name="st_rec_recbin"),
        DgsProperty("st_rec_retention", "i", "st_rec_retention", py_name="st_rec_retention"),
        DgsProperty("st_rec_purgeable", "i", "st_rec_purgeable", py_name="st_rec_purgeable"),
        DgsProperty("st_retention", "i", "st_retention", py_name="st_retention"),
        DgsProperty("st_purgeauto", "i", "st_purgeauto", py_name="st_purgeauto"),
        DgsProperty("st_purgeautoprd", "i", "st_purgeautoprd", py_name="st_purgeautoprd"),
        DgsProperty("st_prjdel", "i", "st_prjdel", py_name="st_prjdel"),
        DgsProperty("st_prjdeldays", "i", "st_prjdeldays", py_name="st_prjdeldays"),
        DgsProperty("pfm_dsm", "i", "pfm_dsm", py_name="pfm_dsm"),
        DgsProperty("CTLimit", "i", "CTLimit", py_name="CTLimit"),
        DgsProperty("CTLimitNum", "i", "CTLimitNum", py_name="CTLimitNum"),
        DgsProperty("ComTradeUp", "i", "ComTradeUp", py_name="ComTradeUp"),
        DgsProperty("UpRepeat", "i", "UpRepeat", py_name="UpRepeat"),
        DgsProperty("online_open", "i", "online_open", py_name="online_open"),
        DgsProperty("onlineDig_open", "i", "onlineDig_open", py_name="onlineDig_open"),
        DgsProperty("close_plots", "i", "close_plots", py_name="close_plots"),
        DgsProperty("iBuildNo", "i", "iBuildNo", py_name="iBuildNo"),
        DgsProperty("iTowEarthRed", "i", "iTowEarthRed", py_name="iTowEarthRed"),
        DgsProperty("ctdTime", "i", "ctdTime", py_name="ctdTime"),
        DgsProperty("ctdDays", "i", "ctdDays", py_name="ctdDays"),
        DgsProperty("Sbase", "r", "Sbase", py_name="Sbase"),
        DgsProperty("rmin", "r", "rmin", py_name="rmin"),
        DgsProperty("gmin", "r", "gmin", py_name="gmin"),
        DgsProperty("ymodmin", "r", "ymodmin", py_name="ymodmin"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("iStartTime", "i", "iStartTime", py_name="iStartTime"),
        DgsProperty("iEndTime", "i", "iEndTime", py_name="iEndTime"),
        DgsProperty("base_versionId", "i", "base_versionId", py_name="base_versionId"),
        DgsProperty("der_mergeNtfTime", "i", "der_mergeNtfTime", py_name="der_mergeNtfTime"),
        DgsProperty("lastNotifiedVersionTime", "i", "lastNotifiedVersionTime", py_name="lastNotifiedVersionTime"),
        DgsProperty("st_rec_date", "i", "st_rec_date", py_name="st_rec_date"),
        DgsProperty("icreation", "i", "icreation", py_name="icreation"),
        DgsProperty("st_purgedate", "i", "st_purgedate", py_name="st_purgedate"),
        DgsProperty("st_activationdate", "i", "st_activationdate", py_name="st_activationdate"),
        DgsProperty("archiveDate", "i", "archiveDate", py_name="archiveDate"),
        DgsProperty("ctdStart", "i", "ctdStart", py_name="ctdStart"),
        DgsProperty("ctdEnd", "i", "ctdEnd", py_name="ctdEnd"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("archivingComments", "a:2048", "archivingComments", py_name="archivingComments"),
        DgsProperty("archivedBy", "a:2048", "archivedBy", py_name="archivedBy"),
        DgsProperty("customPrjDir", "a:2048", "Custom project directory", py_name="customPrjDir", optional=True),
        DgsProperty("pfm_files", "a:2048", "Project files", py_name="pfm_files"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pCase", "p", "pCase", py_name="pCase"),
        DgsProperty("pfm_data_path", "p", "pfm_data_path", py_name="pfm_data_path"),
        DgsProperty("pfm_plots_path", "p", "pfm_plots_path", py_name="pfm_plots_path"),
        DgsProperty("pfm_func_path", "p", "pfm_func_path", py_name="pfm_func_path"),
        DgsProperty("pfm_online", "p", "pfm_online", py_name="pfm_online"),
        DgsProperty("pfm_onlineDig", "p", "pfm_onlineDig", py_name="pfm_onlineDig"),
        DgsProperty("pfm_auto_path", "p", "pfm_auto_path", py_name="pfm_auto_path"),
        DgsProperty("pMigrPrj", "p", "pMigrPrj", py_name="pMigrPrj"),
    ]

    def __init__(self) -> None:
        """Initialize project fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.appr_modby: str = ""
        self.clenexp: str = ""
        self.cspqexp: str = ""
        self.currency: str = ""
        self.tags: str = ""
        self.pfm_statname: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.share_allowCopy: int = 0
        self.ilenunit: int = 0
        self.iAutoSlack: int = 0
        self.deletionBehaviour: int | None = None
        self.iStatus: int = 0
        self.iFlowOrient: int = 0
        self.iCalcSymComp: int = 0
        self.iAutoOufOfServ: int = 0
        self.der_noUpdates: int = 0
        self.der_mergeNtf: int = 0
        self.optionNotifyAgain: int = 0
        self.st_rec_all: int = 0
        self.st_rec_current: int = 0
        self.st_rec_versions: int = 0
        self.st_rec_recbin: int = 0
        self.st_rec_retention: int = 0
        self.st_rec_purgeable: int = 0
        self.st_retention: int = 0
        self.st_purgeauto: int = 0
        self.st_purgeautoprd: int = 0
        self.st_prjdel: int = 0
        self.st_prjdeldays: int = 0
        self.pfm_dsm: int = 0
        self.CTLimit: int = 0
        self.CTLimitNum: int = 0
        self.ComTradeUp: int = 0
        self.UpRepeat: int = 0
        self.online_open: int = 0
        self.onlineDig_open: int = 0
        self.close_plots: int = 0
        self.iBuildNo: int = 0
        self.iTowEarthRed: int = 0
        self.ctdTime: int = 0
        self.ctdDays: int = 0
        self.Sbase: float = 0.0
        self.rmin: float = 0.0
        self.gmin: float = 0.0
        self.ymodmin: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.iStartTime: int = 0
        self.iEndTime: int = 0
        self.base_versionId: int = 0
        self.der_mergeNtfTime: int = 0
        self.lastNotifiedVersionTime: int = 0
        self.st_rec_date: int = 0
        self.icreation: int = 0
        self.st_purgedate: int = 0
        self.st_activationdate: int = 0
        self.archiveDate: int = 0
        self.ctdStart: int = 0
        self.ctdEnd: int = 0
        self.desc: str = ""
        self.archivingComments: str = ""
        self.archivedBy: str = ""
        self.root_id: str | None = None
        self.pCase: str | None = None
        self.pfm_data_path: str | None = None
        self.pfm_plots_path: str | None = None
        self.pfm_func_path: str | None = None
        self.pfm_online: str | None = None
        self.pfm_onlineDig: str | None = None
        self.pfm_auto_path: str | None = None
        self.pMigrPrj: str | None = None
        self.share_a: List[float | None] = list()
        self.share_g: List[str | None] = list()
        self.project_id: List[str | None] = list()
        self.version_id: List[str | None] = list()
        self.project_mapped: List[str] = list()
        self.fkey_prefix: List[str] = list()
        self.customPrjDir: str | None = None
        self.pfm_files: str = ""
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntPrj:
        """Read project sharing and version references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed project.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntPrj = super().parse_line(line, header_map)
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        raw_comments: str | None = dgs_get(parts, header_map, "archivingComments")
        raw_archived_by: str | None = dgs_get(parts, header_map, "archivedBy")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        if raw_comments is not None and raw_comments != "*":
            obj.archivingComments = raw_comments
        else:
            pass
        if raw_archived_by is not None and raw_archived_by != "*":
            obj.archivedBy = raw_archived_by
        else:
            pass
        raw_directory: str | None = dgs_get(parts, header_map, "customPrjDir")
        raw_files: str | None = dgs_get(parts, header_map, "pfm_files")
        if raw_directory is not None and raw_directory not in ("", "*"):
            obj.customPrjDir = raw_directory
        else:
            pass
        if raw_files is not None and raw_files != "*":
            obj.pfm_files = raw_files
        else:
            pass
        obj.project_mapped = parse_dgs_text_array(parts, header_map, "project_mapped")
        obj.fkey_prefix = parse_dgs_text_array(parts, header_map, "fkey_prefix")
        obj.share_a = parse_dgs_float_vector(parts, header_map, "share_a")
        obj.share_g = parse_dgs_reference_vector(parts, header_map, "share_g")
        obj.project_id = parse_dgs_reference_vector(parts, header_map, "project_id")
        obj.version_id = parse_dgs_reference_vector(parts, header_map, "version_id")
        return obj
