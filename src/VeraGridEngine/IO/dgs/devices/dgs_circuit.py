# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import Tuple, List

from VeraGridEngine.IO.dgs.devices._parsing import split_dgs_line
from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty
from VeraGridEngine.IO.dgs.devices.branches.elmbranch import ElmBranch
from VeraGridEngine.IO.dgs.devices.branches.elmcoup import ElmCoup
from VeraGridEngine.IO.dgs.devices.branches.elmlne import ElmLne
from VeraGridEngine.IO.dgs.devices.branches.elmlnesec import ElmLnesec
from VeraGridEngine.IO.dgs.devices.branches.elmscap import ElmScap
from VeraGridEngine.IO.dgs.devices.branches.elmsind import ElmSind
from VeraGridEngine.IO.dgs.devices.branches.elmtow import ElmTow
from VeraGridEngine.IO.dgs.devices.branches.elmtr2 import ElmTr2
from VeraGridEngine.IO.dgs.devices.branches.elmtr3 import ElmTr3
from VeraGridEngine.IO.dgs.devices.branches.elmtr4 import ElmTr4
from VeraGridEngine.IO.dgs.devices.branches.elmzpu import ElmZpu
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.characteristics.chamat import ChaMat
from VeraGridEngine.IO.dgs.devices.characteristics.chapol import ChaPol
from VeraGridEngine.IO.dgs.devices.characteristics.charef import ChaRef
from VeraGridEngine.IO.dgs.devices.characteristics.chascalar import ChaScalar
from VeraGridEngine.IO.dgs.devices.characteristics.chavec import ChaVec
from VeraGridEngine.IO.dgs.devices.characteristics.tricont import TriCont
from VeraGridEngine.IO.dgs.devices.characteristics.tridisc import TriDisc
from VeraGridEngine.IO.dgs.devices.characteristics.trifreq import TriFreq
from VeraGridEngine.IO.dgs.devices.characteristics.tritime import TriTime
from VeraGridEngine.IO.dgs.devices.commands.comaddlabel import ComAddlabel
from VeraGridEngine.IO.dgs.devices.commands.comaddon import ComAddon
from VeraGridEngine.IO.dgs.devices.commands.comarcreport import ComArcreport
from VeraGridEngine.IO.dgs.devices.commands.comauditreport import ComAuditreport
from VeraGridEngine.IO.dgs.devices.commands.combalance import ComBalance
from VeraGridEngine.IO.dgs.devices.commands.comboundary import ComBoundary
from VeraGridEngine.IO.dgs.devices.commands.comcheck import ComCheck
from VeraGridEngine.IO.dgs.devices.commands.comcheckctrl import ComCheckctrl
from VeraGridEngine.IO.dgs.devices.commands.comcimexp import ComCimexp
from VeraGridEngine.IO.dgs.devices.commands.comck import ComCk
from VeraGridEngine.IO.dgs.devices.commands.comcntreport import ComCntreport
from VeraGridEngine.IO.dgs.devices.commands.comcoordreport import ComCoordreport
from VeraGridEngine.IO.dgs.devices.commands.comcosim import ComCosim
from VeraGridEngine.IO.dgs.devices.commands.comcosimsetup import ComCosimsetup
from VeraGridEngine.IO.dgs.devices.commands.comdbupd import ComDbupd
from VeraGridEngine.IO.dgs.devices.commands.comdiff import ComDiff
from VeraGridEngine.IO.dgs.devices.commands.comdiffoutage import ComDiffoutage
from VeraGridEngine.IO.dgs.devices.commands.comdocu import ComDocu
from VeraGridEngine.IO.dgs.devices.commands.comdpl import ComDpl
from VeraGridEngine.IO.dgs.devices.commands.comdsl2mod import ComDsl2mod
from VeraGridEngine.IO.dgs.devices.commands.comecho import ComEcho
from VeraGridEngine.IO.dgs.devices.commands.comed import ComEd
from VeraGridEngine.IO.dgs.devices.commands.comexport import ComExport
from VeraGridEngine.IO.dgs.devices.commands.comexppsse import ComExppsse
from VeraGridEngine.IO.dgs.devices.commands.comfeedertool import ComFeedertool
from VeraGridEngine.IO.dgs.devices.commands.comfmuexport import ComFmuexport
from VeraGridEngine.IO.dgs.devices.commands.comfreqresp import ComFreqresp
from VeraGridEngine.IO.dgs.devices.commands.comfrequency import ComFrequency
from VeraGridEngine.IO.dgs.devices.commands.comfsweep import ComFsweep
from VeraGridEngine.IO.dgs.devices.commands.comgrp import ComGrp
from VeraGridEngine.IO.dgs.devices.commands.comheatmap import ComHeatmap
from VeraGridEngine.IO.dgs.devices.commands.comhist import ComHist
from VeraGridEngine.IO.dgs.devices.commands.comhldf import ComHldf
from VeraGridEngine.IO.dgs.devices.commands.comident import ComIdent
from VeraGridEngine.IO.dgs.devices.commands.comimport import ComImport
from VeraGridEngine.IO.dgs.devices.commands.cominc import ComInc
from VeraGridEngine.IO.dgs.devices.commands.cominterfconf import ComInterfconf
from VeraGridEngine.IO.dgs.devices.commands.comldf import ComLdf
from VeraGridEngine.IO.dgs.devices.commands.comloadsnapshot import ComLoadsnapshot
from VeraGridEngine.IO.dgs.devices.commands.commod import ComMod
from VeraGridEngine.IO.dgs.devices.commands.commodres import ComModres
from VeraGridEngine.IO.dgs.devices.commands.comnew import ComNew
from VeraGridEngine.IO.dgs.devices.commands.comnmink import ComNmink
from VeraGridEngine.IO.dgs.devices.commands.comnntrain import ComNntrain
from VeraGridEngine.IO.dgs.devices.commands.comopf import ComOpf
from VeraGridEngine.IO.dgs.devices.commands.comoutage import ComOutage
from VeraGridEngine.IO.dgs.devices.commands.compfdexport import ComPfdexport
from VeraGridEngine.IO.dgs.devices.commands.compfdimport import ComPfdimport
from VeraGridEngine.IO.dgs.devices.commands.comprjdiff import ComPrjdiff
from VeraGridEngine.IO.dgs.devices.commands.comprotreport import ComProtreport
from VeraGridEngine.IO.dgs.devices.commands.compsse import ComPsse
from VeraGridEngine.IO.dgs.devices.commands.compython import ComPython
from VeraGridEngine.IO.dgs.devices.commands.comrel3 import ComRel3
from VeraGridEngine.IO.dgs.devices.commands.comreport import ComReport
from VeraGridEngine.IO.dgs.devices.commands.comres import ComRes
from VeraGridEngine.IO.dgs.devices.commands.comreset import ComReset
from VeraGridEngine.IO.dgs.devices.commands.comrndest import ComRndest
from VeraGridEngine.IO.dgs.devices.commands.comset import ComSet
from VeraGridEngine.IO.dgs.devices.commands.comseteval import ComSeteval
from VeraGridEngine.IO.dgs.devices.commands.comsgllayout import ComSgllayout
from VeraGridEngine.IO.dgs.devices.commands.comsh import ComSh
from VeraGridEngine.IO.dgs.devices.commands.comshc import ComShc
from VeraGridEngine.IO.dgs.devices.commands.comshcsweep import ComShcsweep
from VeraGridEngine.IO.dgs.devices.commands.comshctrace import ComShctrace
from VeraGridEngine.IO.dgs.devices.commands.comsim import ComSim
from VeraGridEngine.IO.dgs.devices.commands.comsimoutage import ComSimoutage
from VeraGridEngine.IO.dgs.devices.commands.comstatsim import ComStatsim
from VeraGridEngine.IO.dgs.devices.commands.comstep import ComStep
from VeraGridEngine.IO.dgs.devices.commands.comstepres import ComStepres
from VeraGridEngine.IO.dgs.devices.commands.comsto import ComSto
from VeraGridEngine.IO.dgs.devices.commands.comvsag import ComVsag
from VeraGridEngine.IO.dgs.devices.commands.comvstab import ComVstab
from VeraGridEngine.IO.dgs.devices.commands.comwr import ComWr
from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.blkdiv import BlkDiv
from VeraGridEngine.IO.dgs.devices.controls.blkfrom import BlkFrom
from VeraGridEngine.IO.dgs.devices.controls.blkgoto import BlkGoto
from VeraGridEngine.IO.dgs.devices.controls.blkmul import BlkMul
from VeraGridEngine.IO.dgs.devices.controls.blkref import BlkRef
from VeraGridEngine.IO.dgs.devices.controls.blksig import BlkSig
from VeraGridEngine.IO.dgs.devices.controls.blkslot import BlkSlot
from VeraGridEngine.IO.dgs.devices.controls.blksum import BlkSum
from VeraGridEngine.IO.dgs.devices.controls.blkswt import BlkSwt
from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.controls.elmcompare import ElmCompare
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl
from VeraGridEngine.IO.dgs.devices.controls.elmphi import ElmPhi
from VeraGridEngine.IO.dgs.devices.controls.optcomshc import OptComshc
from VeraGridEngine.IO.dgs.devices.controls.optelmasm import OptElmasm
from VeraGridEngine.IO.dgs.devices.controls.optelmconreq import OptElmconreq
from VeraGridEngine.IO.dgs.devices.controls.optelmgenstat import OptElmgenstat
from VeraGridEngine.IO.dgs.devices.controls.optelmlnesec import OptElmlnesec
from VeraGridEngine.IO.dgs.devices.controls.optelmlod import OptElmlod
from VeraGridEngine.IO.dgs.devices.controls.optelmpvsys import OptElmpvsys
from VeraGridEngine.IO.dgs.devices.controls.optelmscap import OptElmscap
from VeraGridEngine.IO.dgs.devices.controls.optelmshnt import OptElmshnt
from VeraGridEngine.IO.dgs.devices.controls.optelmsind import OptElmsind
from VeraGridEngine.IO.dgs.devices.controls.optelmstactrl import OptElmstactrl
from VeraGridEngine.IO.dgs.devices.controls.optelmsvs import OptElmsvs
from VeraGridEngine.IO.dgs.devices.controls.optelmsym import OptElmsym
from VeraGridEngine.IO.dgs.devices.controls.optelmxnet import OptElmxnet
from VeraGridEngine.IO.dgs.devices.controls.optintform import OptIntform
from VeraGridEngine.IO.dgs.devices.controls.opttypasmo import OptTypasmo
from VeraGridEngine.IO.dgs.devices.controls.opttypcab import OptTypcab
from VeraGridEngine.IO.dgs.devices.controls.opttypcabmult import OptTypcabmult
from VeraGridEngine.IO.dgs.devices.controls.opttypcon import OptTypcon
from VeraGridEngine.IO.dgs.devices.controls.opttyplne import OptTyplne
from VeraGridEngine.IO.dgs.devices.controls.opttyplod import OptTyplod
from VeraGridEngine.IO.dgs.devices.controls.opttyplodind import OptTyplodind
from VeraGridEngine.IO.dgs.devices.controls.opttyprec import OptTyprec
from VeraGridEngine.IO.dgs.devices.controls.opttypsym import OptTypsym
from VeraGridEngine.IO.dgs.devices.controls.opttyptow import OptTyptow
from VeraGridEngine.IO.dgs.devices.controls.opttyptr2 import OptTyptr2
from VeraGridEngine.IO.dgs.devices.controls.opttyptr3 import OptTyptr3
from VeraGridEngine.IO.dgs.devices.controls.opttyptr4 import OptTyptr4
from VeraGridEngine.IO.dgs.devices.controls.relbiasidiff import RelBiasidiff
from VeraGridEngine.IO.dgs.devices.controls.relchar import RelChar
from VeraGridEngine.IO.dgs.devices.controls.relctadapt import RelCtadapt
from VeraGridEngine.IO.dgs.devices.controls.reldir import RelDir
from VeraGridEngine.IO.dgs.devices.controls.reldisbl import RelDisbl
from VeraGridEngine.IO.dgs.devices.controls.reldisdir import RelDisdir
from VeraGridEngine.IO.dgs.devices.controls.reldisloadenc import RelDisloadenc
from VeraGridEngine.IO.dgs.devices.controls.reldismho import RelDismho
from VeraGridEngine.IO.dgs.devices.controls.reldispoly import RelDispoly
from VeraGridEngine.IO.dgs.devices.controls.reldispspoly import RelDispspoly
from VeraGridEngine.IO.dgs.devices.controls.relfdetabb import RelFdetabb
from VeraGridEngine.IO.dgs.devices.controls.relfdetaegalst import RelFdetaegalst
from VeraGridEngine.IO.dgs.devices.controls.relfdetalst import RelFdetalst
from VeraGridEngine.IO.dgs.devices.controls.relfdetect import RelFdetect
from VeraGridEngine.IO.dgs.devices.controls.relfdetsie import RelFdetsie
from VeraGridEngine.IO.dgs.devices.controls.relfmeas import RelFmeas
from VeraGridEngine.IO.dgs.devices.controls.relfrq import RelFrq
from VeraGridEngine.IO.dgs.devices.controls.relfuse import RelFuse
from VeraGridEngine.IO.dgs.devices.controls.relioc import RelIoc
from VeraGridEngine.IO.dgs.devices.controls.rellogdip import RelLogdip
from VeraGridEngine.IO.dgs.devices.controls.rellogic import RelLogic
from VeraGridEngine.IO.dgs.devices.controls.rellslogic import RelLslogic
from VeraGridEngine.IO.dgs.devices.controls.relmeasure import RelMeasure
from VeraGridEngine.IO.dgs.devices.controls.relrecl import RelRecl
from VeraGridEngine.IO.dgs.devices.controls.relseldir import RelSeldir
from VeraGridEngine.IO.dgs.devices.controls.reltimer import RelTimer
from VeraGridEngine.IO.dgs.devices.controls.reltoc import RelToc
from VeraGridEngine.IO.dgs.devices.controls.relulim import RelUlim
from VeraGridEngine.IO.dgs.devices.controls.relzpol import RelZpol
from VeraGridEngine.IO.dgs.devices.events.evttap import EvtTap
from VeraGridEngine.IO.dgs.devices.events.intevt import IntEvt
from VeraGridEngine.IO.dgs.devices.events.intevtqds import IntEvtqds
from VeraGridEngine.IO.dgs.devices.events.intevtshc import IntEvtshc
from VeraGridEngine.IO.dgs.devices.graphics.intgrf import IntGrf
from VeraGridEngine.IO.dgs.devices.graphics.intgrfcon import IntGrfcon
from VeraGridEngine.IO.dgs.devices.graphics.intgrfgroup import IntGrfgroup
from VeraGridEngine.IO.dgs.devices.graphics.intgrflayer import IntGrflayer
from VeraGridEngine.IO.dgs.devices.graphics.intgrfnet import IntGrfnet
from VeraGridEngine.IO.dgs.devices.graphics.intsstage import IntSstage
from VeraGridEngine.IO.dgs.devices.injections.elmasm import ElmAsm
from VeraGridEngine.IO.dgs.devices.injections.elmbattery import ElmBattery
from VeraGridEngine.IO.dgs.devices.injections.elmdcibi import ElmDcibi
from VeraGridEngine.IO.dgs.devices.injections.elmdcu import ElmDcu
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.injections.elmlod import ElmLod
from VeraGridEngine.IO.dgs.devices.injections.elmlodlv import ElmLodlv
from VeraGridEngine.IO.dgs.devices.injections.elmlodlvp import ElmLodlvp
from VeraGridEngine.IO.dgs.devices.injections.elmpvsys import ElmPvsys
from VeraGridEngine.IO.dgs.devices.injections.elmshnt import ElmShnt
from VeraGridEngine.IO.dgs.devices.injections.elmshntctrl import ElmShntctrl
from VeraGridEngine.IO.dgs.devices.injections.elmsvs import ElmSvs
from VeraGridEngine.IO.dgs.devices.injections.elmsym import ElmSym
from VeraGridEngine.IO.dgs.devices.injections.elmvac import ElmVac
from VeraGridEngine.IO.dgs.devices.injections.elmvsc import ElmVsc
from VeraGridEngine.IO.dgs.devices.injections.elmvscmono import ElmVscmono
from VeraGridEngine.IO.dgs.devices.injections.elmxnet import ElmXnet
from VeraGridEngine.IO.dgs.devices.internal.intacscheme import IntAcscheme
from VeraGridEngine.IO.dgs.devices.internal.intarea import IntArea
from VeraGridEngine.IO.dgs.devices.internal.intbbone import IntBbone
from VeraGridEngine.IO.dgs.devices.internal.intbmu import IntBmu
from VeraGridEngine.IO.dgs.devices.internal.intboundary import IntBoundary
from VeraGridEngine.IO.dgs.devices.internal.intcablay import IntCablay
from VeraGridEngine.IO.dgs.devices.internal.intcase import IntCase
from VeraGridEngine.IO.dgs.devices.internal.intcircuit import IntCircuit
from VeraGridEngine.IO.dgs.devices.internal.intcmpfold import IntCmpfold
from VeraGridEngine.IO.dgs.devices.internal.intcolouring import IntColouring
from VeraGridEngine.IO.dgs.devices.internal.intcolpalette import IntColpalette
from VeraGridEngine.IO.dgs.devices.internal.intdependency import IntDependency
from VeraGridEngine.IO.dgs.devices.internal.intdislm import IntDislm
from VeraGridEngine.IO.dgs.devices.internal.intdplmap import IntDplmap
from VeraGridEngine.IO.dgs.devices.internal.intdplvec import IntDplvec
from VeraGridEngine.IO.dgs.devices.internal.intdvar import IntDvar
from VeraGridEngine.IO.dgs.devices.internal.intfaultgrp import IntFaultgrp
from VeraGridEngine.IO.dgs.devices.internal.intfeeder import IntFeeder
from VeraGridEngine.IO.dgs.devices.internal.intfilt import IntFilt
from VeraGridEngine.IO.dgs.devices.internal.intfiltset import IntFiltset
from VeraGridEngine.IO.dgs.devices.internal.intfltcases import IntFltcases
from VeraGridEngine.IO.dgs.devices.internal.intfltgroups import IntFltgroups
from VeraGridEngine.IO.dgs.devices.internal.intfolder import IntFolder
from VeraGridEngine.IO.dgs.devices.internal.intfont import IntFont
from VeraGridEngine.IO.dgs.devices.internal.intform import IntForm
from VeraGridEngine.IO.dgs.devices.internal.intformsel import IntFormsel
from VeraGridEngine.IO.dgs.devices.internal.intmat import IntMat
from VeraGridEngine.IO.dgs.devices.internal.intmeteostat import IntMeteostat
from VeraGridEngine.IO.dgs.devices.internal.intmon import IntMon
from VeraGridEngine.IO.dgs.devices.internal.intmonsel import IntMonsel
from VeraGridEngine.IO.dgs.devices.internal.intoperator import IntOperator
from VeraGridEngine.IO.dgs.devices.internal.intopt import IntOpt
from VeraGridEngine.IO.dgs.devices.internal.intowner import IntOwner
from VeraGridEngine.IO.dgs.devices.internal.intpath import IntPath
from VeraGridEngine.IO.dgs.devices.internal.intplot import IntPlot
from VeraGridEngine.IO.dgs.devices.internal.intplotstyles import IntPlotstyles
from VeraGridEngine.IO.dgs.devices.internal.intprj import IntPrj
from VeraGridEngine.IO.dgs.devices.internal.intprjfolder import IntPrjfolder
from VeraGridEngine.IO.dgs.devices.internal.intqlim import IntQlim
from VeraGridEngine.IO.dgs.devices.internal.intqpcurve import IntQpcurve
from VeraGridEngine.IO.dgs.devices.internal.intrasfolder import IntRasfolder
from VeraGridEngine.IO.dgs.devices.internal.intrasgroups import IntRasgroups
from VeraGridEngine.IO.dgs.devices.internal.intref import IntRef
from VeraGridEngine.IO.dgs.devices.internal.introute import IntRoute
from VeraGridEngine.IO.dgs.devices.internal.intrunarrange import IntRunarrange
from VeraGridEngine.IO.dgs.devices.internal.intscales import IntScales
from VeraGridEngine.IO.dgs.devices.internal.intscenario import IntScenario
from VeraGridEngine.IO.dgs.devices.internal.intscheme import IntScheme
from VeraGridEngine.IO.dgs.devices.internal.intscn import IntScn
from VeraGridEngine.IO.dgs.devices.internal.intsdel import IntSdel
from VeraGridEngine.IO.dgs.devices.internal.intssfolder import IntSsfolder
from VeraGridEngine.IO.dgs.devices.internal.intstyle import IntStyle
from VeraGridEngine.IO.dgs.devices.internal.intsubset import IntSubset
from VeraGridEngine.IO.dgs.devices.internal.intswitching import IntSwitching
from VeraGridEngine.IO.dgs.devices.internal.intsym import IntSym
from VeraGridEngine.IO.dgs.devices.internal.inttemplate import IntTemplate
from VeraGridEngine.IO.dgs.devices.internal.intthrating import IntThrating
from VeraGridEngine.IO.dgs.devices.internal.inttrigger import IntTrigger
from VeraGridEngine.IO.dgs.devices.internal.intunit import IntUnit
from VeraGridEngine.IO.dgs.devices.internal.intvec import IntVec
from VeraGridEngine.IO.dgs.devices.internal.intversion import IntVersion
from VeraGridEngine.IO.dgs.devices.internal.intversionman import IntVersionman
from VeraGridEngine.IO.dgs.devices.internal.intviewbookmark import IntViewbookmark
from VeraGridEngine.IO.dgs.devices.internal.intwdt import IntWdt
from VeraGridEngine.IO.dgs.devices.internal.intzone import IntZone
from VeraGridEngine.IO.dgs.devices.measurements.stact import StaCt
from VeraGridEngine.IO.dgs.devices.measurements.staimea import StaImea
from VeraGridEngine.IO.dgs.devices.measurements.stapqmea import StaPqmea
from VeraGridEngine.IO.dgs.devices.measurements.stavmea import StaVmea
from VeraGridEngine.IO.dgs.devices.measurements.stavt import StaVt
from VeraGridEngine.IO.dgs.devices.other.elmboundary import ElmBoundary
from VeraGridEngine.IO.dgs.devices.other.elmcabsys import ElmCabsys
from VeraGridEngine.IO.dgs.devices.other.elmclock import ElmClock
from VeraGridEngine.IO.dgs.devices.other.elmfeeder import ElmFeeder
from VeraGridEngine.IO.dgs.devices.other.elmfile import ElmFile
from VeraGridEngine.IO.dgs.devices.other.elmfolder import ElmFolder
from VeraGridEngine.IO.dgs.devices.other.elmfrl import ElmFrl
from VeraGridEngine.IO.dgs.devices.other.elmgndswt import ElmGndswt
from VeraGridEngine.IO.dgs.devices.other.elmmdl import ElmMdl
from VeraGridEngine.IO.dgs.devices.other.elmmut import ElmMut
from VeraGridEngine.IO.dgs.devices.other.elmnec import ElmNec
from VeraGridEngine.IO.dgs.devices.other.elmoperator import ElmOperator
from VeraGridEngine.IO.dgs.devices.other.elmowner import ElmOwner
from VeraGridEngine.IO.dgs.devices.other.elmpco__17 import ElmPco__17
from VeraGridEngine.IO.dgs.devices.other.elmpco__2 import ElmPco__2
from VeraGridEngine.IO.dgs.devices.other.elmpco__4 import ElmPco__4
from VeraGridEngine.IO.dgs.devices.other.elmpmu__1 import ElmPmu__1
from VeraGridEngine.IO.dgs.devices.other.elmpmu__17 import ElmPmu__17
from VeraGridEngine.IO.dgs.devices.other.elmpmu__6 import ElmPmu__6
from VeraGridEngine.IO.dgs.devices.other.elmrec import ElmRec
from VeraGridEngine.IO.dgs.devices.other.elmrelay import ElmRelay
from VeraGridEngine.IO.dgs.devices.other.elmres import ElmRes
from VeraGridEngine.IO.dgs.devices.other.elmsamp import ElmSamp
from VeraGridEngine.IO.dgs.devices.other.elmsecctrl import ElmSecctrl
from VeraGridEngine.IO.dgs.devices.other.elmstactrl import ElmStactrl
from VeraGridEngine.IO.dgs.devices.other.elmvalve import ElmValve
from VeraGridEngine.IO.dgs.devices.other.elmvco__1 import ElmVco__1
from VeraGridEngine.IO.dgs.devices.other.fundistest import FunDistest
from VeraGridEngine.IO.dgs.devices.other.general import General
from VeraGridEngine.IO.dgs.devices.other.grppage import GrpPage
from VeraGridEngine.IO.dgs.devices.other.matrix import Matrix
from VeraGridEngine.IO.dgs.devices.other.pltaxis import PltAxis
from VeraGridEngine.IO.dgs.devices.other.pltcomplexdata import PltComplexdata
from VeraGridEngine.IO.dgs.devices.other.pltdataseries import PltDataseries
from VeraGridEngine.IO.dgs.devices.other.plteigenmode import PltEigenmode
from VeraGridEngine.IO.dgs.devices.other.plteigenvalues import PltEigenvalues
from VeraGridEngine.IO.dgs.devices.other.pltlegend import PltLegend
from VeraGridEngine.IO.dgs.devices.other.pltlinebarplot import PltLinebarplot
from VeraGridEngine.IO.dgs.devices.other.plttitle import PltTitle
from VeraGridEngine.IO.dgs.devices.other.pltvectorplot import PltVectorplot
from VeraGridEngine.IO.dgs.devices.other.visbdia import VisBdia
from VeraGridEngine.IO.dgs.devices.other.visbitmap import VisBitmap
from VeraGridEngine.IO.dgs.devices.other.visbutton import VisButton
from VeraGridEngine.IO.dgs.devices.other.viscursor import VisCursor
from VeraGridEngine.IO.dgs.devices.other.visdefcrv import VisDefcrv
from VeraGridEngine.IO.dgs.devices.other.visdraw import VisDraw
from VeraGridEngine.IO.dgs.devices.other.visdrawpq import VisDrawpq
from VeraGridEngine.IO.dgs.devices.other.viseigen import VisEigen
from VeraGridEngine.IO.dgs.devices.other.visfft import VisFft
from VeraGridEngine.IO.dgs.devices.other.visgrfnet import VisGrfnet
from VeraGridEngine.IO.dgs.devices.other.vishrm import VisHrm
from VeraGridEngine.IO.dgs.devices.other.vislegend import VisLegend
from VeraGridEngine.IO.dgs.devices.other.vismagndiffplt import VisMagndiffplt
from VeraGridEngine.IO.dgs.devices.other.vismeas import VisMeas
from VeraGridEngine.IO.dgs.devices.other.vismodbar import VisModbar
from VeraGridEngine.IO.dgs.devices.other.vismodphasor import VisModphasor
from VeraGridEngine.IO.dgs.devices.other.visocplot import VisOcplot
from VeraGridEngine.IO.dgs.devices.other.vispath import VisPath
from VeraGridEngine.IO.dgs.devices.other.vispcompdiffplt import VisPcompdiffplt
from VeraGridEngine.IO.dgs.devices.other.vispdc import VisPdc
from VeraGridEngine.IO.dgs.devices.other.visplot import VisPlot
from VeraGridEngine.IO.dgs.devices.other.visplot2 import VisPlot2
from VeraGridEngine.IO.dgs.devices.other.visplottz import VisPlottz
from VeraGridEngine.IO.dgs.devices.other.vissweepplot import VisSweepplot
from VeraGridEngine.IO.dgs.devices.other.visswitch import VisSwitch
from VeraGridEngine.IO.dgs.devices.other.vistext import VisText
from VeraGridEngine.IO.dgs.devices.other.vistitle import VisTitle
from VeraGridEngine.IO.dgs.devices.other.visvalue import VisValue
from VeraGridEngine.IO.dgs.devices.other.visvec import VisVec
from VeraGridEngine.IO.dgs.devices.other.visvsag import VisVsag
from VeraGridEngine.IO.dgs.devices.other.visxvalue import VisXvalue
from VeraGridEngine.IO.dgs.devices.other.visxyplot import VisXyplot
from VeraGridEngine.IO.dgs.devices.settings.setautofilter import SetAutofilter
from VeraGridEngine.IO.dgs.devices.settings.setchavec import SetChavec
from VeraGridEngine.IO.dgs.devices.settings.setcolours import SetColours
from VeraGridEngine.IO.dgs.devices.settings.setcolscheme import SetColscheme
from VeraGridEngine.IO.dgs.devices.settings.setdataext import SetDataext
from VeraGridEngine.IO.dgs.devices.settings.setdeskpage import SetDeskpage
from VeraGridEngine.IO.dgs.devices.settings.setdesktop import SetDesktop
from VeraGridEngine.IO.dgs.devices.settings.setfeedertools import SetFeedertools
from VeraGridEngine.IO.dgs.devices.settings.setfilt import SetFilt
from VeraGridEngine.IO.dgs.devices.settings.setfold import SetFold
from VeraGridEngine.IO.dgs.devices.settings.setfoldflex import SetFoldflex
from VeraGridEngine.IO.dgs.devices.settings.setfoldform import SetFoldform
from VeraGridEngine.IO.dgs.devices.settings.setfoldpage import SetFoldpage
from VeraGridEngine.IO.dgs.devices.settings.setformat import SetFormat
from VeraGridEngine.IO.dgs.devices.settings.setgrfpage import SetGrfpage
from VeraGridEngine.IO.dgs.devices.settings.setlevelvis import SetLevelvis
from VeraGridEngine.IO.dgs.devices.settings.setprj import SetPrj
from VeraGridEngine.IO.dgs.devices.settings.setscenario import SetScenario
from VeraGridEngine.IO.dgs.devices.settings.setscenariosel import SetScenariosel
from VeraGridEngine.IO.dgs.devices.settings.setselect import SetSelect
from VeraGridEngine.IO.dgs.devices.settings.setsymbols import SetSymbols
from VeraGridEngine.IO.dgs.devices.settings.settabgroup import SetTabgroup
from VeraGridEngine.IO.dgs.devices.settings.settime import SetTime
from VeraGridEngine.IO.dgs.devices.settings.settitm import SetTitm
from VeraGridEngine.IO.dgs.devices.settings.settransf import SetTransf
from VeraGridEngine.IO.dgs.devices.settings.settrigger import SetTrigger
from VeraGridEngine.IO.dgs.devices.settings.setvariable import SetVariable
from VeraGridEngine.IO.dgs.devices.settings.setviewbookmark import SetViewbookmark
from VeraGridEngine.IO.dgs.devices.settings.setvilytaxis import SetVilytaxis
from VeraGridEngine.IO.dgs.devices.settings.setvilytpage import SetVilytpage
from VeraGridEngine.IO.dgs.devices.settings.setvilytplot import SetVilytplot
from VeraGridEngine.IO.dgs.devices.settings.setvilytvalue import SetVilytvalue
from VeraGridEngine.IO.dgs.devices.settings.setvitxt import SetVitxt
from VeraGridEngine.IO.dgs.devices.substations.elmarea import ElmArea
from VeraGridEngine.IO.dgs.devices.substations.elmnet import ElmNet
from VeraGridEngine.IO.dgs.devices.substations.elmsite import ElmSite
from VeraGridEngine.IO.dgs.devices.substations.elmsubstat import ElmSubstat
from VeraGridEngine.IO.dgs.devices.substations.elmterm import ElmTerm
from VeraGridEngine.IO.dgs.devices.substations.elmzone import ElmZone
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic
from VeraGridEngine.IO.dgs.devices.types.typasm import TypAsm
from VeraGridEngine.IO.dgs.devices.types.typasmo import TypAsmo
from VeraGridEngine.IO.dgs.devices.types.typbar import TypBar
from VeraGridEngine.IO.dgs.devices.types.typbiasidiff import TypBiasidiff
from VeraGridEngine.IO.dgs.devices.types.typcab import TypCab
from VeraGridEngine.IO.dgs.devices.types.typcabmult import TypCabmult
from VeraGridEngine.IO.dgs.devices.types.typcabsys import TypCabsys
from VeraGridEngine.IO.dgs.devices.types.typchar import TypChar
from VeraGridEngine.IO.dgs.devices.types.typchatoc import TypChatoc
from VeraGridEngine.IO.dgs.devices.types.typcon import TypCon
from VeraGridEngine.IO.dgs.devices.types.typct import TypCt
from VeraGridEngine.IO.dgs.devices.types.typctadapt import TypCtadapt
from VeraGridEngine.IO.dgs.devices.types.typdir import TypDir
from VeraGridEngine.IO.dgs.devices.types.typdisbl import TypDisbl
from VeraGridEngine.IO.dgs.devices.types.typdisdir import TypDisdir
from VeraGridEngine.IO.dgs.devices.types.typdisloadenc import TypDisloadenc
from VeraGridEngine.IO.dgs.devices.types.typdismho import TypDismho
from VeraGridEngine.IO.dgs.devices.types.typdispoly import TypDispoly
from VeraGridEngine.IO.dgs.devices.types.typdispspoly import TypDispspoly
from VeraGridEngine.IO.dgs.devices.types.typfdetabb import TypFdetabb
from VeraGridEngine.IO.dgs.devices.types.typfdetaegalst import TypFdetaegalst
from VeraGridEngine.IO.dgs.devices.types.typfdetalst import TypFdetalst
from VeraGridEngine.IO.dgs.devices.types.typfdetect import TypFdetect
from VeraGridEngine.IO.dgs.devices.types.typfdetsie import TypFdetsie
from VeraGridEngine.IO.dgs.devices.types.typflicker import TypFlicker
from VeraGridEngine.IO.dgs.devices.types.typfmeas import TypFmeas
from VeraGridEngine.IO.dgs.devices.types.typfrl import TypFrl
from VeraGridEngine.IO.dgs.devices.types.typfrq import TypFrq
from VeraGridEngine.IO.dgs.devices.types.typfuse import TypFuse
from VeraGridEngine.IO.dgs.devices.types.typgeo import TypGeo
from VeraGridEngine.IO.dgs.devices.types.typhmccur import TypHmccur
from VeraGridEngine.IO.dgs.devices.types.typioc import TypIoc
from VeraGridEngine.IO.dgs.devices.types.typlne import TypLne
from VeraGridEngine.IO.dgs.devices.types.typlod import TypLod
from VeraGridEngine.IO.dgs.devices.types.typlodind import TypLodind
from VeraGridEngine.IO.dgs.devices.types.typlodwecc import TypLodwecc
from VeraGridEngine.IO.dgs.devices.types.typlogdip import TypLogdip
from VeraGridEngine.IO.dgs.devices.types.typlogic import TypLogic
from VeraGridEngine.IO.dgs.devices.types.typmdl import TypMdl
from VeraGridEngine.IO.dgs.devices.types.typmeasure import TypMeasure
from VeraGridEngine.IO.dgs.devices.types.typrec import TypRec
from VeraGridEngine.IO.dgs.devices.types.typrecl import TypRecl
from VeraGridEngine.IO.dgs.devices.types.typrelay import TypRelay
from VeraGridEngine.IO.dgs.devices.types.typseldir import TypSeldir
from VeraGridEngine.IO.dgs.devices.types.typsind import TypSind
from VeraGridEngine.IO.dgs.devices.types.typswitch import TypSwitch
from VeraGridEngine.IO.dgs.devices.types.typsym import TypSym
from VeraGridEngine.IO.dgs.devices.types.typtimer import TypTimer
from VeraGridEngine.IO.dgs.devices.types.typtoc import TypToc
from VeraGridEngine.IO.dgs.devices.types.typtow import TypTow
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2
from VeraGridEngine.IO.dgs.devices.types.typtr3 import TypTr3
from VeraGridEngine.IO.dgs.devices.types.typtr4 import TypTr4
from VeraGridEngine.IO.dgs.devices.types.typulim import TypUlim
from VeraGridEngine.IO.dgs.devices.types.typvt import TypVt
from VeraGridEngine.IO.dgs.devices.types.typvtsec import TypVtsec
from VeraGridEngine.IO.dgs.devices.types.typzpol import TypZpol

from VeraGridEngine.IO.dgs.devices.dgs_events import DgsEventDeclaration, DgsEventKind, DgsEventOrigin, get_dgs_event_kind



import math
import csv
import io
from itertools import chain
from pathlib import Path

from typing import Any, Dict, Iterator, List, Type, Optional, Tuple

from VeraGridEngine.basic_structures import Logger


def parse_header(line: str) -> Tuple[str, Dict[str, int]]:
    """
    Parse $$ header line and return property -> index map.
    """
    element_type = line[2:].split(";", 1)[0]
    parts = line.strip().split(';')[1:]  # skip $$ElementType
    header_map: Dict[str, int] = {}

    for i, name_stub in enumerate(parts):
        name_stub = parts[i]
        stubs = name_stub.split("(")
        prop_name = stubs[0] if len(stubs) > 0 else name_stub
        header_map[prop_name] = i

        # PowerFactory exports commonly use 'FID' as the unique identifier column.
        # The DGS device schema uses the python attribute name 'ID'. Map both.
        if prop_name == 'FID':
            header_map['ID'] = i

    return element_type, header_map


def event_field_type(name: str) -> str:
    """Select a DGS column type for a programmatically created event field.

    :param name: Event field name.
    :return: DGS column type.
    """
    if name in ("fold_id", "p_target", "p_from", "p_switch"):
        return "p"
    elif name in ("time", "dP", "dQ", "newP", "newQ", "t_ramp", "addmt", "v_lim", "R_f", "X_f", "L_f", "shcLocation",
                  "d_2ndph", "d_3rdph", "d_nph"):
        return "r"
    elif name in ("outserv", "mtime", "hrtime", "opt_evt", "powerChange", "iopt_src", "iopt_type", "iopt_load",
                  "iStage", "i_sysmat", "eventHandling", "i_switch", "i_allph", "i_a", "i_b", "i_c",
                  "i_n", "i_inst", "i_phase", "i_open", "i_scheme", "ctrl_type", "i_halfw", "i_larlow",
                  "i_what", "i_value", "ioutlnkcomp", "i_shc", "i_p2psc", "i_pspgf", "i_p2pgf", "iApplyShc",
                  "ZfaultInp", "lneshcbus", "i_clearShc",
                  "iSchemeStatus", "gnrl_modif", "tDateTime"):
        return "i"
    else:
        return "a"


def _elm_sind_initial_resistance_envelope_is_declared(
        elements: List[ElmSind],
) -> bool:
    """Validate and select the ``ElmSind.s:Rin`` output envelope.

    A DGS table owns one header for every row. Consequently, a legacy table
    cannot be mixed with enriched rows without changing the meaning of its
    missing resistance evidence. Validation occurs before the output file is
    opened so a rejected table cannot leave a truncated artifact.

    :param elements: Series-impedance rows scheduled for serialization.
    :return: Whether the output table must declare ``s:Rin``.
    :raises ValueError: If enriched and legacy rows are mixed or an enriched
        resistance is invalid.
    """
    declared_count: int = 0
    element: ElmSind
    for element in elements:
        if element.initial_resistance_column_declared:
            declared_count += 1
        else:
            pass

    if declared_count == 0:
        return False
    else:
        if declared_count == len(elements):
            for element in elements:
                if (
                        element.Rin is not None
                        and math.isfinite(element.Rin)
                        and element.Rin > 0.0
                ):
                    pass
                else:
                    raise ValueError(
                        "Cannot write an enriched ElmSind table with an invalid s:Rin value"
                    )
            return True
        else:
            raise ValueError(
                "Cannot write one ElmSind table with mixed legacy and enriched s:Rin evidence"
            )


class DgsUnmappedObject:
    """Retain extracted source data for a class without a DGS element model."""

    __slots__ = ("ID", "fold_id", "class_name", "attributes", "source_offset")

    def __init__(self, object_id: str, parent_id: str, class_name: str,
                 attributes: Dict[str, Any], source_offset: int) -> None:
        """Store the extracted object without assigning unverified meanings.

        :param object_id: Source object identifier.
        :param parent_id: Source parent identifier, or an empty string.
        :param class_name: PowerFactory class name.
        :param attributes: Extracted source fields, including validated arrays and references.
        :param source_offset: Byte offset in the decoded source payload.
        :return: None.
        """
        self.ID: str = object_id
        self.fold_id: str = parent_id
        self.class_name: str = class_name
        self.attributes: Dict[str, Any] = attributes
        self.source_offset: int = source_offset


class DgsCircuit:
    """Strongly-typed container for a PowerFactory DGS file."""
    __slots__ = (
        "events",
        "unmapped_objects",
        "unknown_class_row_counts",
        "pfd_external_references",
        "pfd_resolved_external_references",
        "simulation_event_folders",
        "event_folder_parents",
        "_id_counter",
        "_element_index",
        "_duplicate_element_ids",
        "_element_index_signature",
        "generals",
        "blkdefs",
        "blkdivs",
        "blkfroms",
        "blkgotos",
        "blkmuls",
        "blkrefs",
        "blksigs",
        "blkslots",
        "blksums",
        "comldfs",
        "comress",
        "comreports",
        "comexports",
        "comsets",
        "comimports",
        "compsses",
        "combalances",
        "comvstabs",
        "comsimoutages",
        "comopfs",
        "comfsweeps",
        "intvecs",
        "commods",
        "comhldfs",
        "comwrs",
        "compfdimports",
        "settimes",
        "comresets",
        "comnews",
        "comstepress",
        "comdiffs",
        "comdocus",
        "setdesktops",
        "settabgroups",
        "elmshntctrls",
        "typasms",
        "setprjs",
        "comdsl2mods",
        "comprjdiffs",
        "elmfiles",
        "elmfrls",
        "intdvars",
        "elmcompares",
        "intcolpalettes",
        "intfonts",
        "setvilytpages",
        "inttriggers",
        "setdataexts",
        "setscenarios",
        "intplotstyless",
        "intfiltsets",
        "setviewbookmarks",
        "intrasgroupss",
        "intrasfolders",
        "intevtqdss",
        "intdependencys",
        "intcablays",
        "intbbones",
        "setsymbolss",
        "setfoldpages",
        "setfoldforms",
        "intunits",
        "intstyles",
        "intscaless",
        "intopts",
        "intmeteostats",
        "intfltgroupss",
        "intfltcasess",
        "intcolourings",
        "fundistests",
        "comidents",
        "comcosimsetups",
        "comcosims",
        "intssfolders",
        "setvariables",
        "setchavecs",
        "intdislms",
        "comnntrains",
        "settransfs",
        "comvsags",
        "comshctraces",
        "comsetevals",
        "comdiffoutages",
        "comcntreports",
        "comaddons",
        "comaddlabels",
        "comshcsweeps",
        "comprotreports",
        "comfreqresps",
        "comfeedertools",
        "comcoordreports",
        "comcks",
        "comsgllayouts",
        "commodress",
        "comloadsnapshots",
        "cominterfconfs",
        "comheatmaps",
        "comgrps",
        "comexppsses",
        "compfdexports",
        "setcolschemes",
        "setcolourss",
        "opttyptr4s",
        "opttyptr3s",
        "opttyptr2s",
        "opttyptows",
        "opttypsyms",
        "opttyprecs",
        "opttyplodinds",
        "opttyplods",
        "opttyplnes",
        "opttypcons",
        "opttypcabmults",
        "opttypcabs",
        "opttypasmos",
        "optintforms",
        "optelmxnets",
        "optelmsyms",
        "optelmsvss",
        "optelmstactrls",
        "optelmsinds",
        "optelmshnts",
        "optelmscaps",
        "optelmpvsyss",
        "optelmlods",
        "optelmlnesecs",
        "optelmgenstats",
        "optelmconreqs",
        "optelmasms",
        "optcomshcs",
        "setfoldflexs",
        "setfolds",
        "intversionmans",
        "intfilts",
        "intcmpfolds",
        "intzones",
        "introutes",
        "intpaths",
        "intowners",
        "intoperators",
        "intfeeders",
        "intcircuits",
        "intboundarys",
        "intbmus",
        "intareas",
        "comshs",
        "comeds",
        "comnminks",
        "comhists",
        "comdbupds",
        "comcheckctrls",
        "comchecks",
        "intdplvecs",
        "intdplmaps",
        "grppages",
        "setdeskpages",
        "intplots",
        "comsteps",
        "comincs",
        "comechos",
        "comsims",
        "comshcs",
        "blkswts",
        "elmcomps",
        "elmfolders",
        "elmsecctrls",
        "typlodinds",
        "intfaultgrps",
        "chascalars",
        "typfdetaegalsts",
        "settriggers",
        "relfdetaegalsts",
        "typfdetalsts",
        "relfdetalsts",
        "typrecs",
        "elmrecs",
        "elmdcus",
        "elmpmu__17s",
        "elmpmu__1s",
        "elmpco__2s",
        "elmvco__1s",
        "elmpmu__6s",
        "elmpco__4s",
        "elmpco__17s",
        "elmmuts",
        "setautofilters",
        "intviewbookmarks",
        "elmoperators",
        "elmdsls",
        "elmmdls",
        "typmdls",
        "comcimexps",
        "comfrequencys",
        "comfmuexports",
        "elmbranches",
        "charefs",
        "chavecs",
        "elmasms",
        "elmcoups",
        "elmcabsyss",
        "elmclocks",
        "elmdcibis",
        "elmbatteries",
        "elmvalves",
        "elmfeeders",
        "elmgenstats",
        "elmgndswts",
        "elmpvsyss",
        "elmvscs",
        "elmvscmonos",
        "elmlnes",
        "elmtows",
        "elmsinds",
        "elmlnesecs",
        "elmvacs",
        "elmlods",
        "elmlodlvs",
        "elmlodlvps",
        "elmnets",
        "elmphis",
        "elmshnts",
        "elmsvss",
        "elmzpus",
        "elmscaps",
        "elmsites",
        "elmstactrls",
        "elmsubstats",
        "elmsyms",
        "elmterms",
        "elmtr2s",
        "intqlims",
        "intqpcurves",
        "intthratings",
        "elmtr3s",
        "elmtr4s",
        "elmxnets",
        "elmzones",
        "elmareas",
        "elmboundaries",
        "elmrelays",
        "elmowners",
        "elmnecs",
        "intfolders",
        "intcases",
        "intscenarios",
        "intprjs",
        "intscns",
        "intevtshcs",
        "intacschemes",
        "intsyms",
        "intprjfolders",
        "intrefs",
        "inttemplates",
        "intgrfs",
        "intmats",
        "intgrfcons",
        "intgrfgroups",
        "intgrfnets",
        "matrixes",
        "relfuses",
        "relfrqs",
        "rellslogics",
        "rellogics",
        "reliocs",
        "reltocs",
        "typiocs",
        "typtocs",
        "relchars",
        "relctadapts",
        "reldisbls",
        "reldisloadencs",
        "typchars",
        "typctadapts",
        "typdisbls",
        "typdisloadencs",
        "reldirs",
        "reldisdirs",
        "relzpols",
        "typdirs",
        "typdisdirs",
        "typzpols",
        "reldismhos",
        "reldispolys",
        "relfdetects",
        "typdismhos",
        "typdispolys",
        "typfdetects",
        "rellogdips",
        "typlogdips",
        "relmeasures",
        "typmeasures",
        "reltimers",
        "typtimers",
        "chamats",
        "tridiscs",
        "trifreqs",
        "typrelays",
        "typchatocs",
        "intwdts",
        "setlevelvis_settings",
        "intsdels",
        "intrunarranges",
        "intsubsets",
        "chapols",
        "typvtsecs",
        "typbars",
        "typfrls",
        "typflickers",
        "intschemes",
        "intsstages",
        "intevts",
        "intgrflayers",
        "vistitles",
        "visbuttons",
        "vislegends",
        "settitms",
        "pltaxes",
        "setformats",
        "setgrfpages",
        "setvitxts",
        "comdpls",
        "compythons",
        "intformsels",
        "intforms",
        "intmons",
        "intmonsels",
        "setselects",
        "setfilts",
        "relulims",
        "relrecls",
        "typrecls",
        "relbiasidiffs",
        "typbiasidiffs",
        "relfdetsies",
        "typfdetsies",
        "reldispspolys",
        "typdispspolys",
        "relfdetabbs",
        "typfdetabbs",
        "relseldirs",
        "typseldirs",
        "comoutages",
        "elmsamps",
        "elmresults",
        "setvilytaxes",
        "setvilytplots",
        "setvilytvalues",
        "visplots",
        "visplot2s",
        "visxvalues",
        "visvalues",
        "vismeass",
        "comrel3s",
        "tritimes",
        "visdefcrvs",
        "visbitmaps",
        "evttaps",
        "comboundarys",
        "triconts",
        "typlodweccs",
        "visvsags",
        "visvecs",
        "vistexts",
        "visswitchs",
        "vissweepplots",
        "visplottzs",
        "vispdcs",
        "vispcompdiffplts",
        "vispaths",
        "visocplots",
        "vismodphasors",
        "vismodbars",
        "vismagndiffplts",
        "vishrms",
        "visgrfnets",
        "visffts",
        "viseigens",
        "visdrawpqs",
        "visdraws",
        "visbdias",
        "viscursors",
        "intswitchings",
        "setscenariosels",
        "setfeedertoolss",
        "comauditreports",
        "comstos",
        "comrndests",
        "comstatsims",
        "comarcreports",
        "intversions",
        "plteigenvaluess",
        "pltcomplexdatas",
        "plteigenmodes",
        "pltvectorplots",
        "visxyplots",
        "pltdataseries",
        "pltlinebarplots",
        "plttitles",
        "pltlegends",
        "typulims",
        "relfmeas",
        "typfmeas",
        "typlogics",
        "typfrqs",
        "stacubics",
        "stacts",
        "staimeas",
        "stapqmeas",
        "staswitchs",
        "stavmeas",
        "stavts",
        "typswitches",
        "typasmos",
        "typcts",
        "typfuses",
        "typcabs",
        "typhmccurs",
        "typcabmults",
        "typcabsys",
        "typcons",
        "typgeos",
        "typlnes",
        "typtows",
        "typsinds",
        "typlods",
        "typsyms",
        "typtr2s",
        "typtr3s",
        "typtr4s",
        "typvts",
        "_CLASS_TO_LIST",
        "logger",
    )

    _ELEMENT_CLASSES: List[Type[DGSElement]] = [
        General,
        BlkDef,
        BlkDiv,
        BlkFrom,
        BlkGoto,
        BlkMul,
        BlkRef,
        BlkSig,
        BlkSlot,
        BlkSum,
        BlkSwt,
        ChaRef,
        ChaVec,
        ComLdf,
        ComRes,
        ComReport,
        ComExport,
        ComSet,
        ComImport,
        ComPsse,
        ComBalance,
        ComVstab,
        ComSimoutage,
        ComOpf,
        ComFsweep,
        IntVec,
        ComMod,
        ComHldf,
        ComWr,
        ComPfdimport,
        SetTime,
        ComReset,
        ComNew,
        ComStepres,
        ComDiff,
        ComDocu,
        SetDesktop,
        SetTabgroup,
        ElmShntctrl,
        TypAsm,
        SetPrj,
        ComDsl2mod,
        ComPrjdiff,
        ElmFile,
        ElmFrl,
        IntDvar,
        ElmCompare,
        IntColpalette,
        IntFont,
        SetVilytpage,
        IntTrigger,
        SetDataext,
        SetScenario,
        IntPlotstyles,
        IntFiltset,
        SetViewbookmark,
        IntRasgroups,
        IntRasfolder,
        IntEvtqds,
        IntDependency,
        IntCablay,
        IntBbone,
        SetSymbols,
        SetFoldpage,
        SetFoldform,
        IntUnit,
        IntStyle,
        IntScales,
        IntOpt,
        IntMeteostat,
        IntFltgroups,
        IntFltcases,
        IntColouring,
        FunDistest,
        ComIdent,
        ComCosimsetup,
        ComCosim,
        IntSsfolder,
        SetVariable,
        SetChavec,
        IntDislm,
        ComNntrain,
        SetTransf,
        ComVsag,
        ComShctrace,
        ComSeteval,
        ComDiffoutage,
        ComCntreport,
        ComAddon,
        ComAddlabel,
        ComShcsweep,
        ComProtreport,
        ComFreqresp,
        ComFeedertool,
        ComCoordreport,
        ComCk,
        ComSgllayout,
        ComModres,
        ComLoadsnapshot,
        ComInterfconf,
        ComHeatmap,
        ComGrp,
        ComExppsse,
        ComPfdexport,
        SetColscheme,
        SetColours,
        OptTyptr4,
        OptTyptr3,
        OptTyptr2,
        OptTyptow,
        OptTypsym,
        OptTyprec,
        OptTyplodind,
        OptTyplod,
        OptTyplne,
        OptTypcon,
        OptTypcabmult,
        OptTypcab,
        OptTypasmo,
        OptIntform,
        OptElmxnet,
        OptElmsym,
        OptElmsvs,
        OptElmstactrl,
        OptElmsind,
        OptElmshnt,
        OptElmscap,
        OptElmpvsys,
        OptElmlod,
        OptElmlnesec,
        OptElmgenstat,
        OptElmconreq,
        OptElmasm,
        OptComshc,
        SetFoldflex,
        SetFold,
        IntVersionman,
        IntFilt,
        IntCmpfold,
        IntZone,
        IntRoute,
        IntPath,
        IntOwner,
        IntOperator,
        IntFeeder,
        IntCircuit,
        IntBoundary,
        IntBmu,
        IntArea,
        ComSh,
        ComEd,
        ComNmink,
        ComHist,
        ComDbupd,
        ComCheckctrl,
        ComCheck,
        IntDplvec,
        IntDplmap,
        GrpPage,
        SetDeskpage,
        IntPlot,
        ComStep,
        ComInc,
        ComEcho,
        ComSim,
        ComShc,
        ElmComp,
        ElmFolder,
        ElmSecctrl,
        TypLodind,
        IntFaultgrp,
        ChaScalar,
        TypFdetaegalst,
        SetTrigger,
        RelFdetaegalst,
        TypFdetalst,
        RelFdetalst,
        TypRec,
        ElmRec,
        ElmDcu,
        ElmPmu__17,
        ElmPmu__1,
        ElmPco__2,
        ElmVco__1,
        ElmPmu__6,
        ElmPco__4,
        ElmPco__17,
        ElmMut,
        SetAutofilter,
        IntViewbookmark,
        ElmOperator,
        ElmDsl,
        ElmMdl,
        TypMdl,
        ComCimexp,
        ComFrequency,
        ComFmuexport,
        ElmBranch,
        ElmAsm,
        ElmCoup,
        ElmCabsys,
        ElmClock,
        ElmDcibi,
        ElmBattery,
        ElmValve,
        ElmFeeder,
        ElmGenstat,
        ElmGndswt,
        ElmPvsys,
        # Alex review required: recognize both VSC formats as declarative DGS elements.
        ElmVsc,
        ElmVscmono,
        ElmLne,
        ElmTow,
        ElmZpu,
        ElmScap,
        ElmSind,
        ElmLnesec,
        ElmVac,
        ElmLod,
        ElmLodlv,
        ElmLodlvp,
        ElmNet,
        ElmPhi,
        ElmShnt,
        ElmSvs,
        ElmSite,
        ElmStactrl,
        ElmSubstat,
        ElmSym,
        ElmTerm,
        ElmTr2,
        IntQlim,
        IntQpcurve,
        IntThrating,
        ElmTr3,
        ElmTr4,
        ElmXnet,
        ElmZone,
        ElmArea,
        ElmBoundary,
        ElmRelay,
        ElmOwner,
        ElmNec,
        IntFolder,
        IntCase,
        IntScenario,
        IntPrj,
        IntScn,
        IntEvtshc,
        IntAcscheme,
        IntSym,
        IntPrjfolder,
        IntRef,
        IntTemplate,
        IntGrf,
        IntMat,
        IntGrfcon,
        IntGrfgroup,
        IntGrfnet,
        Matrix,
        RelFuse,
        RelFrq,
        RelLslogic,
        RelLogic,
        RelIoc,
        RelToc,
        TypIoc,
        TypToc,
        RelChar,
        RelCtadapt,
        RelDisbl,
        RelDisloadenc,
        TypChar,
        TypCtadapt,
        TypDisbl,
        TypDisloadenc,
        RelDir,
        RelDisdir,
        RelZpol,
        TypDir,
        TypDisdir,
        TypZpol,
        RelDismho,
        RelDispoly,
        RelFdetect,
        TypDismho,
        TypDispoly,
        TypFdetect,
        RelLogdip,
        TypLogdip,
        RelMeasure,
        TypMeasure,
        RelTimer,
        TypTimer,
        ChaMat,
        TriDisc,
        TriFreq,
        TypRelay,
        TypChatoc,
        IntWdt,
        SetLevelvis,
        IntSdel,
        IntRunarrange,
        IntSubset,
        ChaPol,
        TypVtsec,
        TypBar,
        TypFrl,
        TypFlicker,
        IntScheme,
        IntSstage,
        IntEvt,
        IntGrflayer,
        VisTitle,
        VisButton,
        VisLegend,
        SetTitm,
        PltAxis,
        SetFormat,
        SetGrfpage,
        SetVitxt,
        ComDpl,
        ComPython,
        IntFormsel,
        IntForm,
        IntMon,
        IntMonsel,
        SetSelect,
        SetFilt,
        RelUlim,
        RelRecl,
        TypRecl,
        RelBiasidiff,
        TypBiasidiff,
        RelFdetsie,
        TypFdetsie,
        RelDispspoly,
        TypDispspoly,
        RelFdetabb,
        TypFdetabb,
        RelSeldir,
        TypSeldir,
        ComOutage,
        ElmSamp,
        ElmRes,
        SetVilytaxis,
        SetVilytplot,
        SetVilytvalue,
        VisPlot,
        VisPlot2,
        VisXvalue,
        VisValue,
        VisMeas,
        ComRel3,
        TriTime,
        VisDefcrv,
        VisBitmap,
        EvtTap,
        ComBoundary,
        TriCont,
        TypLodwecc,
        VisVsag,
        VisVec,
        VisText,
        VisSwitch,
        VisSweepplot,
        VisPlottz,
        VisPdc,
        VisPcompdiffplt,
        VisPath,
        VisOcplot,
        VisModphasor,
        VisModbar,
        VisMagndiffplt,
        VisHrm,
        VisGrfnet,
        VisFft,
        VisEigen,
        VisDrawpq,
        VisDraw,
        VisBdia,
        VisCursor,
        IntSwitching,
        SetScenariosel,
        SetFeedertools,
        ComAuditreport,
        ComSto,
        ComRndest,
        ComStatsim,
        ComArcreport,
        IntVersion,
        PltEigenvalues,
        PltComplexdata,
        PltEigenmode,
        PltVectorplot,
        VisXyplot,
        PltDataseries,
        PltLinebarplot,
        PltTitle,
        PltLegend,
        TypUlim,
        RelFmeas,
        TypFmeas,
        TypLogic,
        TypFrq,
        StaCubic,
        StaCt,
        StaImea,
        StaPqmea,
        StaSwitch,
        StaVmea,
        StaVt,
        TypSwitch,
        TypAsmo,
        TypCt,
        TypFuse,
        TypCab,
        TypHmccur,
        TypCabmult,
        TypCabsys,
        TypCon,
        TypGeo,
        TypLne,
        TypTow,
        TypSind,
        TypLod,
        TypSym,
        TypTr2,
        TypTr3,
        TypTr4,
        TypVt,
    ]

    ELEMENT_CLASS_BY_KIND: Dict[str, Type[DGSElement]] = {
        cls.element_type: cls for cls in _ELEMENT_CLASSES
    }

    def __init__(self) -> None:
        """Allocate independent source collections.

        :return: None.
        """
        # Keep event ownership separate: a DSL-local event is a definition,
        # whereas an IntEvt child belongs to the scheduled simulation queue.
        self.events: List[DgsEventDeclaration] = list()
        self.unmapped_objects: List[DgsUnmappedObject] = list()
        # DGS class name -> number of rows dropped because the class has no element model.
        self.unknown_class_row_counts: Dict[str, int] = dict()
        self.pfd_external_references: Dict[str, str] = dict()
        self.pfd_resolved_external_references: set[str] = set()
        self.simulation_event_folders: set[str] = set()
        self.event_folder_parents: Dict[str, str | None] = dict()
        self._id_counter = 0
        # Shared FID index, rebuilt only when an element list changes. The
        # conversion asks for this index thousands of times on large grids.
        self._element_index: Dict[str, DGSElement] | None = None
        self._duplicate_element_ids: List[str] = list()
        self._element_index_signature: Tuple[int, ...] = tuple()

        self.generals: List[General] = list()
        self.blkdefs: List[BlkDef] = list()
        self.blkdivs: List[BlkDiv] = list()
        self.blkfroms: List[BlkFrom] = list()
        self.blkgotos: List[BlkGoto] = list()
        self.blkmuls: List[BlkMul] = list()
        self.blkrefs: List[BlkRef] = list()
        self.blksigs: List[BlkSig] = list()
        self.blkslots: List[BlkSlot] = list()
        self.blksums: List[BlkSum] = list()
        self.comldfs: List[ComLdf] = list()
        self.comress: List[ComRes] = list()
        self.comreports: List[ComReport] = list()
        self.comexports: List[ComExport] = list()
        self.comsets: List[ComSet] = list()
        self.comimports: List[ComImport] = list()
        self.compsses: List[ComPsse] = list()
        self.combalances: List[ComBalance] = list()
        self.comvstabs: List[ComVstab] = list()
        self.comsimoutages: List[ComSimoutage] = list()
        self.comopfs: List[ComOpf] = list()
        self.comfsweeps: List[ComFsweep] = list()
        self.intvecs: List[IntVec] = list()
        self.commods: List[ComMod] = list()
        self.comhldfs: List[ComHldf] = list()
        self.comwrs: List[ComWr] = list()
        self.compfdimports: List[ComPfdimport] = list()
        self.settimes: List[SetTime] = list()
        self.comresets: List[ComReset] = list()
        self.comnews: List[ComNew] = list()
        self.comstepress: List[ComStepres] = list()
        self.comdiffs: List[ComDiff] = list()
        self.comdocus: List[ComDocu] = list()
        self.setdesktops: List[SetDesktop] = list()
        self.settabgroups: List[SetTabgroup] = list()
        self.elmshntctrls: List[ElmShntctrl] = list()
        self.typasms: List[TypAsm] = list()
        self.setprjs: List[SetPrj] = list()
        self.comdsl2mods: List[ComDsl2mod] = list()
        self.comprjdiffs: List[ComPrjdiff] = list()
        self.elmfiles: List[ElmFile] = list()
        self.elmfrls: List[ElmFrl] = list()
        self.intdvars: List[IntDvar] = list()
        self.elmcompares: List[ElmCompare] = list()
        self.intcolpalettes: List[IntColpalette] = list()
        self.intfonts: List[IntFont] = list()
        self.setvilytpages: List[SetVilytpage] = list()
        self.inttriggers: List[IntTrigger] = list()
        self.setdataexts: List[SetDataext] = list()
        self.setscenarios: List[SetScenario] = list()
        self.intplotstyless: List[IntPlotstyles] = list()
        self.intfiltsets: List[IntFiltset] = list()
        self.setviewbookmarks: List[SetViewbookmark] = list()
        self.intrasgroupss: List[IntRasgroups] = list()
        self.intrasfolders: List[IntRasfolder] = list()
        self.intevtqdss: List[IntEvtqds] = list()
        self.intdependencys: List[IntDependency] = list()
        self.intcablays: List[IntCablay] = list()
        self.intbbones: List[IntBbone] = list()
        self.setsymbolss: List[SetSymbols] = list()
        self.setfoldpages: List[SetFoldpage] = list()
        self.setfoldforms: List[SetFoldform] = list()
        self.intunits: List[IntUnit] = list()
        self.intstyles: List[IntStyle] = list()
        self.intscaless: List[IntScales] = list()
        self.intopts: List[IntOpt] = list()
        self.intmeteostats: List[IntMeteostat] = list()
        self.intfltgroupss: List[IntFltgroups] = list()
        self.intfltcasess: List[IntFltcases] = list()
        self.intcolourings: List[IntColouring] = list()
        self.fundistests: List[FunDistest] = list()
        self.comidents: List[ComIdent] = list()
        self.comcosimsetups: List[ComCosimsetup] = list()
        self.comcosims: List[ComCosim] = list()
        self.intssfolders: List[IntSsfolder] = list()
        self.setvariables: List[SetVariable] = list()
        self.setchavecs: List[SetChavec] = list()
        self.intdislms: List[IntDislm] = list()
        self.comnntrains: List[ComNntrain] = list()
        self.settransfs: List[SetTransf] = list()
        self.comvsags: List[ComVsag] = list()
        self.comshctraces: List[ComShctrace] = list()
        self.comsetevals: List[ComSeteval] = list()
        self.comdiffoutages: List[ComDiffoutage] = list()
        self.comcntreports: List[ComCntreport] = list()
        self.comaddons: List[ComAddon] = list()
        self.comaddlabels: List[ComAddlabel] = list()
        self.comshcsweeps: List[ComShcsweep] = list()
        self.comprotreports: List[ComProtreport] = list()
        self.comfreqresps: List[ComFreqresp] = list()
        self.comfeedertools: List[ComFeedertool] = list()
        self.comcoordreports: List[ComCoordreport] = list()
        self.comcks: List[ComCk] = list()
        self.comsgllayouts: List[ComSgllayout] = list()
        self.commodress: List[ComModres] = list()
        self.comloadsnapshots: List[ComLoadsnapshot] = list()
        self.cominterfconfs: List[ComInterfconf] = list()
        self.comheatmaps: List[ComHeatmap] = list()
        self.comgrps: List[ComGrp] = list()
        self.comexppsses: List[ComExppsse] = list()
        self.compfdexports: List[ComPfdexport] = list()
        self.setcolschemes: List[SetColscheme] = list()
        self.setcolourss: List[SetColours] = list()
        self.opttyptr4s: List[OptTyptr4] = list()
        self.opttyptr3s: List[OptTyptr3] = list()
        self.opttyptr2s: List[OptTyptr2] = list()
        self.opttyptows: List[OptTyptow] = list()
        self.opttypsyms: List[OptTypsym] = list()
        self.opttyprecs: List[OptTyprec] = list()
        self.opttyplodinds: List[OptTyplodind] = list()
        self.opttyplods: List[OptTyplod] = list()
        self.opttyplnes: List[OptTyplne] = list()
        self.opttypcons: List[OptTypcon] = list()
        self.opttypcabmults: List[OptTypcabmult] = list()
        self.opttypcabs: List[OptTypcab] = list()
        self.opttypasmos: List[OptTypasmo] = list()
        self.optintforms: List[OptIntform] = list()
        self.optelmxnets: List[OptElmxnet] = list()
        self.optelmsyms: List[OptElmsym] = list()
        self.optelmsvss: List[OptElmsvs] = list()
        self.optelmstactrls: List[OptElmstactrl] = list()
        self.optelmsinds: List[OptElmsind] = list()
        self.optelmshnts: List[OptElmshnt] = list()
        self.optelmscaps: List[OptElmscap] = list()
        self.optelmpvsyss: List[OptElmpvsys] = list()
        self.optelmlods: List[OptElmlod] = list()
        self.optelmlnesecs: List[OptElmlnesec] = list()
        self.optelmgenstats: List[OptElmgenstat] = list()
        self.optelmconreqs: List[OptElmconreq] = list()
        self.optelmasms: List[OptElmasm] = list()
        self.optcomshcs: List[OptComshc] = list()
        self.setfoldflexs: List[SetFoldflex] = list()
        self.setfolds: List[SetFold] = list()
        self.intversionmans: List[IntVersionman] = list()
        self.intfilts: List[IntFilt] = list()
        self.intcmpfolds: List[IntCmpfold] = list()
        self.intzones: List[IntZone] = list()
        self.introutes: List[IntRoute] = list()
        self.intpaths: List[IntPath] = list()
        self.intowners: List[IntOwner] = list()
        self.intoperators: List[IntOperator] = list()
        self.intfeeders: List[IntFeeder] = list()
        self.intcircuits: List[IntCircuit] = list()
        self.intboundarys: List[IntBoundary] = list()
        self.intbmus: List[IntBmu] = list()
        self.intareas: List[IntArea] = list()
        self.comshs: List[ComSh] = list()
        self.comeds: List[ComEd] = list()
        self.comnminks: List[ComNmink] = list()
        self.comhists: List[ComHist] = list()
        self.comdbupds: List[ComDbupd] = list()
        self.comcheckctrls: List[ComCheckctrl] = list()
        self.comchecks: List[ComCheck] = list()
        self.intdplvecs: List[IntDplvec] = list()
        self.intdplmaps: List[IntDplmap] = list()
        self.grppages: List[GrpPage] = list()
        self.setdeskpages: List[SetDeskpage] = list()
        self.intplots: List[IntPlot] = list()
        self.comsteps: List[ComStep] = list()
        self.comincs: List[ComInc] = list()
        self.comechos: List[ComEcho] = list()
        self.comsims: List[ComSim] = list()
        self.comshcs: List[ComShc] = list()
        self.blkswts: List[BlkSwt] = list()
        self.elmcomps: List[ElmComp] = list()
        self.elmfolders: List[ElmFolder] = list()
        self.elmsecctrls: List[ElmSecctrl] = list()
        self.typlodinds: List[TypLodind] = list()
        self.intfaultgrps: List[IntFaultgrp] = list()
        self.chascalars: List[ChaScalar] = list()
        self.typfdetaegalsts: List[TypFdetaegalst] = list()
        self.settriggers: List[SetTrigger] = list()
        self.relfdetaegalsts: List[RelFdetaegalst] = list()
        self.typfdetalsts: List[TypFdetalst] = list()
        self.relfdetalsts: List[RelFdetalst] = list()
        self.typrecs: List[TypRec] = list()
        self.elmrecs: List[ElmRec] = list()
        self.elmdcus: List[ElmDcu] = list()
        self.elmpmu__17s: List[ElmPmu__17] = list()
        self.elmpmu__1s: List[ElmPmu__1] = list()
        self.elmpco__2s: List[ElmPco__2] = list()
        self.elmvco__1s: List[ElmVco__1] = list()
        self.elmpmu__6s: List[ElmPmu__6] = list()
        self.elmpco__4s: List[ElmPco__4] = list()
        self.elmpco__17s: List[ElmPco__17] = list()
        self.elmmuts: List[ElmMut] = list()
        self.setautofilters: List[SetAutofilter] = list()
        self.intviewbookmarks: List[IntViewbookmark] = list()
        self.elmoperators: List[ElmOperator] = list()
        self.elmdsls: List[ElmDsl] = list()
        self.elmmdls: List[ElmMdl] = list()
        self.typmdls: List[TypMdl] = list()
        self.comcimexps: List[ComCimexp] = list()
        self.comfrequencys: List[ComFrequency] = list()
        self.comfmuexports: List[ComFmuexport] = list()
        self.elmbranches: List[ElmBranch] = list()
        self.charefs: List[ChaRef] = list()
        self.chavecs: List[ChaVec] = list()
        self.elmasms: List[ElmAsm] = list()
        self.elmcoups: List[ElmCoup] = list()
        self.elmcabsyss: List[ElmCabsys] = list()
        self.elmclocks: List[ElmClock] = list()
        self.elmdcibis: List[ElmDcibi] = list()
        self.elmvalves: List[ElmValve] = list()
        self.elmfeeders: List[ElmFeeder] = list()
        self.elmgenstats: List[ElmGenstat] = list()
        self.elmgndswts: List[ElmGndswt] = list()
        self.elmpvsyss: List[ElmPvsys] = list()
        # Alex review required: discard transient collections after creating the final VSC devices.
        self.elmvscs: List[ElmVsc] = list()
        self.elmvscmonos: List[ElmVscmono] = list()
        self.elmlnes: List[ElmLne] = list()
        self.elmtows: List[ElmTow] = list()
        self.elmsinds: List[ElmSind] = list()
        self.elmlnesecs: List[ElmLnesec] = list()
        self.elmbatteries: List[ElmBattery] = list()
        self.elmvacs: List[ElmVac] = list()
        self.elmlods: List[ElmLod] = list()
        self.elmlodlvs: List[ElmLodlv] = list()
        self.elmlodlvps: List[ElmLodlvp] = list()
        self.elmnets: List[ElmNet] = list()
        self.elmphis: List[ElmPhi] = list()
        self.elmshnts: List[ElmShnt] = list()
        self.elmsvss: List[ElmSvs] = list()
        self.elmzpus: List[ElmZpu] = list()
        self.elmscaps: List[ElmScap] = list()
        self.elmsites: List[ElmSite] = list()
        self.elmstactrls: List[ElmStactrl] = list()
        self.elmsubstats: List[ElmSubstat] = list()
        self.elmsyms: List[ElmSym] = list()
        self.elmterms: List[ElmTerm] = list()
        self.elmtr2s: List[ElmTr2] = list()
        self.intqlims: List[IntQlim] = list()
        self.intqpcurves: List[IntQpcurve] = list()
        self.intthratings: List[IntThrating] = list()
        self.elmtr3s: List[ElmTr3] = list()
        self.elmtr4s: List[ElmTr4] = list()
        self.elmxnets: List[ElmXnet] = list()
        self.elmzones: List[ElmZone] = list()
        self.elmareas: List[ElmArea] = list()
        self.elmboundaries: List[ElmBoundary] = list()
        self.elmrelays: List[ElmRelay] = list()
        self.elmowners: List[ElmOwner] = list()
        self.elmnecs: List[ElmNec] = list()
        self.intfolders: List[IntFolder] = list()
        self.intcases: List[IntCase] = list()
        self.intscenarios: List[IntScenario] = list()
        self.intprjs: List[IntPrj] = list()
        self.intscns: List[IntScn] = list()
        self.intevtshcs: List[IntEvtshc] = list()
        self.intacschemes: List[IntAcscheme] = list()
        self.intsyms: List[IntSym] = list()
        self.intprjfolders: List[IntPrjfolder] = list()
        self.intrefs: List[IntRef] = list()
        self.inttemplates: List[IntTemplate] = list()
        self.intgrfs: List[IntGrf] = list()
        self.intmats: List[IntMat] = list()
        self.intgrfcons: List[IntGrfcon] = list()
        self.intgrfgroups: List[IntGrfgroup] = list()
        self.intgrfnets: List[IntGrfnet] = list()
        self.matrixes: List[Matrix] = list()
        self.relfuses: List[RelFuse] = list()
        self.relfrqs: List[RelFrq] = list()
        self.rellslogics: List[RelLslogic] = list()
        self.rellogics: List[RelLogic] = list()
        self.reliocs: List[RelIoc] = list()
        self.reltocs: List[RelToc] = list()
        self.typiocs: List[TypIoc] = list()
        self.typtocs: List[TypToc] = list()
        self.relchars: List[RelChar] = list()
        self.relctadapts: List[RelCtadapt] = list()
        self.reldisbls: List[RelDisbl] = list()
        self.reldisloadencs: List[RelDisloadenc] = list()
        self.typchars: List[TypChar] = list()
        self.typctadapts: List[TypCtadapt] = list()
        self.typdisbls: List[TypDisbl] = list()
        self.typdisloadencs: List[TypDisloadenc] = list()
        self.reldirs: List[RelDir] = list()
        self.reldisdirs: List[RelDisdir] = list()
        self.relzpols: List[RelZpol] = list()
        self.typdirs: List[TypDir] = list()
        self.typdisdirs: List[TypDisdir] = list()
        self.typzpols: List[TypZpol] = list()
        self.reldismhos: List[RelDismho] = list()
        self.reldispolys: List[RelDispoly] = list()
        self.relfdetects: List[RelFdetect] = list()
        self.typdismhos: List[TypDismho] = list()
        self.typdispolys: List[TypDispoly] = list()
        self.typfdetects: List[TypFdetect] = list()
        self.rellogdips: List[RelLogdip] = list()
        self.typlogdips: List[TypLogdip] = list()
        self.relmeasures: List[RelMeasure] = list()
        self.typmeasures: List[TypMeasure] = list()
        self.reltimers: List[RelTimer] = list()
        self.typtimers: List[TypTimer] = list()
        self.chamats: List[ChaMat] = list()
        self.tridiscs: List[TriDisc] = list()
        self.trifreqs: List[TriFreq] = list()
        self.typrelays: List[TypRelay] = list()
        self.typchatocs: List[TypChatoc] = list()
        self.intwdts: List[IntWdt] = list()
        self.setlevelvis_settings: List[SetLevelvis] = list()
        self.intsdels: List[IntSdel] = list()
        self.intrunarranges: List[IntRunarrange] = list()
        self.intsubsets: List[IntSubset] = list()
        self.chapols: List[ChaPol] = list()
        self.typvtsecs: List[TypVtsec] = list()
        self.typbars: List[TypBar] = list()
        self.typfrls: List[TypFrl] = list()
        self.typflickers: List[TypFlicker] = list()
        self.intschemes: List[IntScheme] = list()
        self.intsstages: List[IntSstage] = list()
        self.intevts: List[IntEvt] = list()
        self.intgrflayers: List[IntGrflayer] = list()
        self.vistitles: List[VisTitle] = list()
        self.visbuttons: List[VisButton] = list()
        self.vislegends: List[VisLegend] = list()
        self.settitms: List[SetTitm] = list()
        self.pltaxes: List[PltAxis] = list()
        self.setformats: List[SetFormat] = list()
        self.setgrfpages: List[SetGrfpage] = list()
        self.setvitxts: List[SetVitxt] = list()
        self.comdpls: List[ComDpl] = list()
        self.compythons: List[ComPython] = list()
        self.intformsels: List[IntFormsel] = list()
        self.intforms: List[IntForm] = list()
        self.intmons: List[IntMon] = list()
        self.intmonsels: List[IntMonsel] = list()
        self.setselects: List[SetSelect] = list()
        self.setfilts: List[SetFilt] = list()
        self.relulims: List[RelUlim] = list()
        self.relrecls: List[RelRecl] = list()
        self.typrecls: List[TypRecl] = list()
        self.relbiasidiffs: List[RelBiasidiff] = list()
        self.typbiasidiffs: List[TypBiasidiff] = list()
        self.relfdetsies: List[RelFdetsie] = list()
        self.typfdetsies: List[TypFdetsie] = list()
        self.reldispspolys: List[RelDispspoly] = list()
        self.typdispspolys: List[TypDispspoly] = list()
        self.relfdetabbs: List[RelFdetabb] = list()
        self.typfdetabbs: List[TypFdetabb] = list()
        self.relseldirs: List[RelSeldir] = list()
        self.typseldirs: List[TypSeldir] = list()
        self.comoutages: List[ComOutage] = list()
        self.elmsamps: List[ElmSamp] = list()
        self.elmresults: List[ElmRes] = list()
        self.setvilytaxes: List[SetVilytaxis] = list()
        self.setvilytplots: List[SetVilytplot] = list()
        self.setvilytvalues: List[SetVilytvalue] = list()
        self.visplots: List[VisPlot] = list()
        self.visplot2s: List[VisPlot2] = list()
        self.visxvalues: List[VisXvalue] = list()
        self.visvalues: List[VisValue] = list()
        self.vismeass: List[VisMeas] = list()
        self.comrel3s: List[ComRel3] = list()
        self.tritimes: List[TriTime] = list()
        self.visdefcrvs: List[VisDefcrv] = list()
        self.visbitmaps: List[VisBitmap] = list()
        self.evttaps: List[EvtTap] = list()
        self.comboundarys: List[ComBoundary] = list()
        self.triconts: List[TriCont] = list()
        self.typlodweccs: List[TypLodwecc] = list()
        self.visvsags: List[VisVsag] = list()
        self.visvecs: List[VisVec] = list()
        self.vistexts: List[VisText] = list()
        self.visswitchs: List[VisSwitch] = list()
        self.vissweepplots: List[VisSweepplot] = list()
        self.visplottzs: List[VisPlottz] = list()
        self.vispdcs: List[VisPdc] = list()
        self.vispcompdiffplts: List[VisPcompdiffplt] = list()
        self.vispaths: List[VisPath] = list()
        self.visocplots: List[VisOcplot] = list()
        self.vismodphasors: List[VisModphasor] = list()
        self.vismodbars: List[VisModbar] = list()
        self.vismagndiffplts: List[VisMagndiffplt] = list()
        self.vishrms: List[VisHrm] = list()
        self.visgrfnets: List[VisGrfnet] = list()
        self.visffts: List[VisFft] = list()
        self.viseigens: List[VisEigen] = list()
        self.visdrawpqs: List[VisDrawpq] = list()
        self.visdraws: List[VisDraw] = list()
        self.visbdias: List[VisBdia] = list()
        self.viscursors: List[VisCursor] = list()
        self.intswitchings: List[IntSwitching] = list()
        self.setscenariosels: List[SetScenariosel] = list()
        self.setfeedertoolss: List[SetFeedertools] = list()
        self.comauditreports: List[ComAuditreport] = list()
        self.comstos: List[ComSto] = list()
        self.comrndests: List[ComRndest] = list()
        self.comstatsims: List[ComStatsim] = list()
        self.comarcreports: List[ComArcreport] = list()
        self.intversions: List[IntVersion] = list()
        self.plteigenvaluess: List[PltEigenvalues] = list()
        self.pltcomplexdatas: List[PltComplexdata] = list()
        self.plteigenmodes: List[PltEigenmode] = list()
        self.pltvectorplots: List[PltVectorplot] = list()
        self.visxyplots: List[VisXyplot] = list()
        self.pltdataseries: List[PltDataseries] = list()
        self.pltlinebarplots: List[PltLinebarplot] = list()
        self.plttitles: List[PltTitle] = list()
        self.pltlegends: List[PltLegend] = list()
        self.typulims: List[TypUlim] = list()
        self.relfmeas: List[RelFmeas] = list()
        self.typfmeas: List[TypFmeas] = list()
        self.typlogics: List[TypLogic] = list()
        self.typfrqs: List[TypFrq] = list()
        self.stacubics: List[StaCubic] = list()
        self.stacts: List[StaCt] = list()
        self.staimeas: List[StaImea] = list()
        self.stapqmeas: List[StaPqmea] = list()
        self.staswitchs: List[StaSwitch] = list()
        self.stavmeas: List[StaVmea] = list()
        self.stavts: List[StaVt] = list()
        self.typswitches: List[TypSwitch] = list()
        self.typasmos: List[TypAsmo] = list()
        self.typcts: List[TypCt] = list()
        self.typfuses: List[TypFuse] = list()
        self.typcabs: List[TypCab] = list()
        self.typhmccurs: List[TypHmccur] = list()
        self.typcabmults: List[TypCabmult] = list()
        self.typcabsys: List[TypCabsys] = list()
        self.typcons: List[TypCon] = list()
        self.typgeos: List[TypGeo] = list()
        self.typlnes: List[TypLne] = list()
        self.typtows: List[TypTow] = list()
        self.typsinds: List[TypSind] = list()
        self.typlods: List[TypLod] = list()
        self.typsyms: List[TypSym] = list()
        self.typtr2s: List[TypTr2] = list()
        self.typtr3s: List[TypTr3] = list()
        self.typtr4s: List[TypTr4] = list()
        self.typvts: List[TypVt] = list()

        self._CLASS_TO_LIST: Dict[Type[DGSElement], List[DGSElement]] = {
            General: self.generals,
            BlkDef: self.blkdefs,
            BlkDiv: self.blkdivs,
            BlkFrom: self.blkfroms,
            BlkGoto: self.blkgotos,
            BlkMul: self.blkmuls,
            BlkRef: self.blkrefs,
            BlkSig: self.blksigs,
            BlkSlot: self.blkslots,
            BlkSum: self.blksums,
            BlkSwt: self.blkswts,
            ChaRef: self.charefs,
            ChaVec: self.chavecs,
            ComLdf: self.comldfs,
            ComRes: self.comress,
            ComReport: self.comreports,
            ComExport: self.comexports,
            ComSet: self.comsets,
            ComImport: self.comimports,
            ComPsse: self.compsses,
            ComBalance: self.combalances,
            ComVstab: self.comvstabs,
            ComSimoutage: self.comsimoutages,
            ComOpf: self.comopfs,
            ComFsweep: self.comfsweeps,
            IntVec: self.intvecs,
            ComMod: self.commods,
            ComHldf: self.comhldfs,
            ComWr: self.comwrs,
            ComPfdimport: self.compfdimports,
            SetTime: self.settimes,
            ComReset: self.comresets,
            ComNew: self.comnews,
            ComStepres: self.comstepress,
            ComDiff: self.comdiffs,
            ComDocu: self.comdocus,
            SetDesktop: self.setdesktops,
            SetTabgroup: self.settabgroups,
            ElmShntctrl: self.elmshntctrls,
            TypAsm: self.typasms,
            SetPrj: self.setprjs,
            ComDsl2mod: self.comdsl2mods,
            ComPrjdiff: self.comprjdiffs,
            ElmFile: self.elmfiles,
            ElmFrl: self.elmfrls,
            IntDvar: self.intdvars,
            ElmCompare: self.elmcompares,
            IntColpalette: self.intcolpalettes,
            IntFont: self.intfonts,
            SetVilytpage: self.setvilytpages,
            IntTrigger: self.inttriggers,
            SetDataext: self.setdataexts,
            SetScenario: self.setscenarios,
            IntPlotstyles: self.intplotstyless,
            IntFiltset: self.intfiltsets,
            SetViewbookmark: self.setviewbookmarks,
            IntRasgroups: self.intrasgroupss,
            IntRasfolder: self.intrasfolders,
            IntEvtqds: self.intevtqdss,
            IntDependency: self.intdependencys,
            IntCablay: self.intcablays,
            IntBbone: self.intbbones,
            SetSymbols: self.setsymbolss,
            SetFoldpage: self.setfoldpages,
            SetFoldform: self.setfoldforms,
            IntUnit: self.intunits,
            IntStyle: self.intstyles,
            IntScales: self.intscaless,
            IntOpt: self.intopts,
            IntMeteostat: self.intmeteostats,
            IntFltgroups: self.intfltgroupss,
            IntFltcases: self.intfltcasess,
            IntColouring: self.intcolourings,
            FunDistest: self.fundistests,
            ComIdent: self.comidents,
            ComCosimsetup: self.comcosimsetups,
            ComCosim: self.comcosims,
            IntSsfolder: self.intssfolders,
            SetVariable: self.setvariables,
            SetChavec: self.setchavecs,
            IntDislm: self.intdislms,
            ComNntrain: self.comnntrains,
            SetTransf: self.settransfs,
            ComVsag: self.comvsags,
            ComShctrace: self.comshctraces,
            ComSeteval: self.comsetevals,
            ComDiffoutage: self.comdiffoutages,
            ComCntreport: self.comcntreports,
            ComAddon: self.comaddons,
            ComAddlabel: self.comaddlabels,
            ComShcsweep: self.comshcsweeps,
            ComProtreport: self.comprotreports,
            ComFreqresp: self.comfreqresps,
            ComFeedertool: self.comfeedertools,
            ComCoordreport: self.comcoordreports,
            ComCk: self.comcks,
            ComSgllayout: self.comsgllayouts,
            ComModres: self.commodress,
            ComLoadsnapshot: self.comloadsnapshots,
            ComInterfconf: self.cominterfconfs,
            ComHeatmap: self.comheatmaps,
            ComGrp: self.comgrps,
            ComExppsse: self.comexppsses,
            ComPfdexport: self.compfdexports,
            SetColscheme: self.setcolschemes,
            SetColours: self.setcolourss,
            OptTyptr4: self.opttyptr4s,
            OptTyptr3: self.opttyptr3s,
            OptTyptr2: self.opttyptr2s,
            OptTyptow: self.opttyptows,
            OptTypsym: self.opttypsyms,
            OptTyprec: self.opttyprecs,
            OptTyplodind: self.opttyplodinds,
            OptTyplod: self.opttyplods,
            OptTyplne: self.opttyplnes,
            OptTypcon: self.opttypcons,
            OptTypcabmult: self.opttypcabmults,
            OptTypcab: self.opttypcabs,
            OptTypasmo: self.opttypasmos,
            OptIntform: self.optintforms,
            OptElmxnet: self.optelmxnets,
            OptElmsym: self.optelmsyms,
            OptElmsvs: self.optelmsvss,
            OptElmstactrl: self.optelmstactrls,
            OptElmsind: self.optelmsinds,
            OptElmshnt: self.optelmshnts,
            OptElmscap: self.optelmscaps,
            OptElmpvsys: self.optelmpvsyss,
            OptElmlod: self.optelmlods,
            OptElmlnesec: self.optelmlnesecs,
            OptElmgenstat: self.optelmgenstats,
            OptElmconreq: self.optelmconreqs,
            OptElmasm: self.optelmasms,
            OptComshc: self.optcomshcs,
            SetFoldflex: self.setfoldflexs,
            SetFold: self.setfolds,
            IntVersionman: self.intversionmans,
            IntFilt: self.intfilts,
            IntCmpfold: self.intcmpfolds,
            IntZone: self.intzones,
            IntRoute: self.introutes,
            IntPath: self.intpaths,
            IntOwner: self.intowners,
            IntOperator: self.intoperators,
            IntFeeder: self.intfeeders,
            IntCircuit: self.intcircuits,
            IntBoundary: self.intboundarys,
            IntBmu: self.intbmus,
            IntArea: self.intareas,
            ComSh: self.comshs,
            ComEd: self.comeds,
            ComNmink: self.comnminks,
            ComHist: self.comhists,
            ComDbupd: self.comdbupds,
            ComCheckctrl: self.comcheckctrls,
            ComCheck: self.comchecks,
            IntDplvec: self.intdplvecs,
            IntDplmap: self.intdplmaps,
            GrpPage: self.grppages,
            SetDeskpage: self.setdeskpages,
            IntPlot: self.intplots,
            ComStep: self.comsteps,
            ComInc: self.comincs,
            ComEcho: self.comechos,
            ComSim: self.comsims,
            ComShc: self.comshcs,
            ElmComp: self.elmcomps,
            ElmFolder: self.elmfolders,
            ElmSecctrl: self.elmsecctrls,
            TypLodind: self.typlodinds,
            IntFaultgrp: self.intfaultgrps,
            ChaScalar: self.chascalars,
            TypFdetaegalst: self.typfdetaegalsts,
            SetTrigger: self.settriggers,
            RelFdetaegalst: self.relfdetaegalsts,
            TypFdetalst: self.typfdetalsts,
            RelFdetalst: self.relfdetalsts,
            TypRec: self.typrecs,
            ElmRec: self.elmrecs,
            ElmDcu: self.elmdcus,
            ElmPmu__17: self.elmpmu__17s,
            ElmPmu__1: self.elmpmu__1s,
            ElmPco__2: self.elmpco__2s,
            ElmVco__1: self.elmvco__1s,
            ElmPmu__6: self.elmpmu__6s,
            ElmPco__4: self.elmpco__4s,
            ElmPco__17: self.elmpco__17s,
            ElmMut: self.elmmuts,
            SetAutofilter: self.setautofilters,
            IntViewbookmark: self.intviewbookmarks,
            ElmOperator: self.elmoperators,
            ElmDsl: self.elmdsls,
            ElmMdl: self.elmmdls,
            TypMdl: self.typmdls,
            ComCimexp: self.comcimexps,
            ComFrequency: self.comfrequencys,
            ComFmuexport: self.comfmuexports,
            ElmBranch: self.elmbranches,
            ElmAsm: self.elmasms,
            ElmCoup: self.elmcoups,
            ElmCabsys: self.elmcabsyss,
            ElmClock: self.elmclocks,
            ElmDcibi: self.elmdcibis,
            ElmValve: self.elmvalves,
            ElmFeeder: self.elmfeeders,
            ElmGenstat: self.elmgenstats,
            ElmGndswt: self.elmgndswts,
            ElmPvsys: self.elmpvsyss,
            # Alex review required: route each VSC table into its typed import collection.
            ElmVsc: self.elmvscs,
            ElmVscmono: self.elmvscmonos,
            ElmLne: self.elmlnes,
            ElmTow: self.elmtows,
            ElmZpu: self.elmzpus,
            ElmScap: self.elmscaps,
            ElmSind: self.elmsinds,
            ElmLnesec: self.elmlnesecs,
            ElmBattery: self.elmbatteries,
            ElmVac: self.elmvacs,
            ElmLod: self.elmlods,
            ElmLodlv: self.elmlodlvs,
            ElmLodlvp: self.elmlodlvps,
            ElmNet: self.elmnets,
            ElmPhi: self.elmphis,
            ElmShnt: self.elmshnts,
            ElmSvs: self.elmsvss,
            ElmSite: self.elmsites,
            ElmStactrl: self.elmstactrls,
            ElmSubstat: self.elmsubstats,
            ElmSym: self.elmsyms,
            ElmTerm: self.elmterms,
            ElmTr2: self.elmtr2s,
            IntQlim: self.intqlims,
            IntQpcurve: self.intqpcurves,
            IntThrating: self.intthratings,
            ElmTr3: self.elmtr3s,
            ElmTr4: self.elmtr4s,
            ElmXnet: self.elmxnets,
            ElmZone: self.elmzones,
            ElmArea: self.elmareas,
            ElmBoundary: self.elmboundaries,
            ElmRelay: self.elmrelays,
            ElmOwner: self.elmowners,
            ElmNec: self.elmnecs,
            IntFolder: self.intfolders,
            IntCase: self.intcases,
            IntScenario: self.intscenarios,
            IntPrj: self.intprjs,
            IntScn: self.intscns,
            IntEvtshc: self.intevtshcs,
            IntAcscheme: self.intacschemes,
            IntSym: self.intsyms,
            IntPrjfolder: self.intprjfolders,
            IntRef: self.intrefs,
            IntTemplate: self.inttemplates,
            IntGrf: self.intgrfs,
            IntMat: self.intmats,
            IntGrfcon: self.intgrfcons,
            IntGrfgroup: self.intgrfgroups,
            IntGrfnet: self.intgrfnets,
            Matrix: self.matrixes,
            RelFuse: self.relfuses,
            RelFrq: self.relfrqs,
            RelLslogic: self.rellslogics,
            RelLogic: self.rellogics,
            RelIoc: self.reliocs,
            RelToc: self.reltocs,
            TypIoc: self.typiocs,
            TypToc: self.typtocs,
            RelChar: self.relchars,
            RelCtadapt: self.relctadapts,
            RelDisbl: self.reldisbls,
            RelDisloadenc: self.reldisloadencs,
            TypChar: self.typchars,
            TypCtadapt: self.typctadapts,
            TypDisbl: self.typdisbls,
            TypDisloadenc: self.typdisloadencs,
            RelDir: self.reldirs,
            RelDisdir: self.reldisdirs,
            RelZpol: self.relzpols,
            TypDir: self.typdirs,
            TypDisdir: self.typdisdirs,
            TypZpol: self.typzpols,
            RelDismho: self.reldismhos,
            RelDispoly: self.reldispolys,
            RelFdetect: self.relfdetects,
            TypDismho: self.typdismhos,
            TypDispoly: self.typdispolys,
            TypFdetect: self.typfdetects,
            RelLogdip: self.rellogdips,
            TypLogdip: self.typlogdips,
            RelMeasure: self.relmeasures,
            TypMeasure: self.typmeasures,
            RelTimer: self.reltimers,
            TypTimer: self.typtimers,
            ChaMat: self.chamats,
            TriDisc: self.tridiscs,
            TriFreq: self.trifreqs,
            TypRelay: self.typrelays,
            TypChatoc: self.typchatocs,
            IntWdt: self.intwdts,
            SetLevelvis: self.setlevelvis_settings,
            IntSdel: self.intsdels,
            IntRunarrange: self.intrunarranges,
            IntSubset: self.intsubsets,
            ChaPol: self.chapols,
            TypVtsec: self.typvtsecs,
            TypBar: self.typbars,
            TypFrl: self.typfrls,
            TypFlicker: self.typflickers,
            IntScheme: self.intschemes,
            IntSstage: self.intsstages,
            IntEvt: self.intevts,
            IntGrflayer: self.intgrflayers,
            VisTitle: self.vistitles,
            VisButton: self.visbuttons,
            VisLegend: self.vislegends,
            SetTitm: self.settitms,
            PltAxis: self.pltaxes,
            SetFormat: self.setformats,
            SetGrfpage: self.setgrfpages,
            SetVitxt: self.setvitxts,
            ComDpl: self.comdpls,
            ComPython: self.compythons,
            IntFormsel: self.intformsels,
            IntForm: self.intforms,
            IntMon: self.intmons,
            IntMonsel: self.intmonsels,
            SetSelect: self.setselects,
            SetFilt: self.setfilts,
            RelUlim: self.relulims,
            RelRecl: self.relrecls,
            TypRecl: self.typrecls,
            RelBiasidiff: self.relbiasidiffs,
            TypBiasidiff: self.typbiasidiffs,
            RelFdetsie: self.relfdetsies,
            TypFdetsie: self.typfdetsies,
            RelDispspoly: self.reldispspolys,
            TypDispspoly: self.typdispspolys,
            RelFdetabb: self.relfdetabbs,
            TypFdetabb: self.typfdetabbs,
            RelSeldir: self.relseldirs,
            TypSeldir: self.typseldirs,
            ComOutage: self.comoutages,
            ElmSamp: self.elmsamps,
            ElmRes: self.elmresults,
            SetVilytaxis: self.setvilytaxes,
            SetVilytplot: self.setvilytplots,
            SetVilytvalue: self.setvilytvalues,
            VisPlot: self.visplots,
            VisPlot2: self.visplot2s,
            VisXvalue: self.visxvalues,
            VisValue: self.visvalues,
            VisMeas: self.vismeass,
            ComRel3: self.comrel3s,
            TriTime: self.tritimes,
            VisDefcrv: self.visdefcrvs,
            VisBitmap: self.visbitmaps,
            EvtTap: self.evttaps,
            ComBoundary: self.comboundarys,
            TriCont: self.triconts,
            TypLodwecc: self.typlodweccs,
            VisVsag: self.visvsags,
            VisVec: self.visvecs,
            VisText: self.vistexts,
            VisSwitch: self.visswitchs,
            VisSweepplot: self.vissweepplots,
            VisPlottz: self.visplottzs,
            VisPdc: self.vispdcs,
            VisPcompdiffplt: self.vispcompdiffplts,
            VisPath: self.vispaths,
            VisOcplot: self.visocplots,
            VisModphasor: self.vismodphasors,
            VisModbar: self.vismodbars,
            VisMagndiffplt: self.vismagndiffplts,
            VisHrm: self.vishrms,
            VisGrfnet: self.visgrfnets,
            VisFft: self.visffts,
            VisEigen: self.viseigens,
            VisDrawpq: self.visdrawpqs,
            VisDraw: self.visdraws,
            VisBdia: self.visbdias,
            VisCursor: self.viscursors,
            IntSwitching: self.intswitchings,
            SetScenariosel: self.setscenariosels,
            SetFeedertools: self.setfeedertoolss,
            ComAuditreport: self.comauditreports,
            ComSto: self.comstos,
            ComRndest: self.comrndests,
            ComStatsim: self.comstatsims,
            ComArcreport: self.comarcreports,
            IntVersion: self.intversions,
            PltEigenvalues: self.plteigenvaluess,
            PltComplexdata: self.pltcomplexdatas,
            PltEigenmode: self.plteigenmodes,
            PltVectorplot: self.pltvectorplots,
            VisXyplot: self.visxyplots,
            PltDataseries: self.pltdataseries,
            PltLinebarplot: self.pltlinebarplots,
            PltTitle: self.plttitles,
            PltLegend: self.pltlegends,
            TypUlim: self.typulims,
            RelFmeas: self.relfmeas,
            TypFmeas: self.typfmeas,
            TypLogic: self.typlogics,
            TypFrq: self.typfrqs,
            StaCubic: self.stacubics,
            StaCt: self.stacts,
            StaImea: self.staimeas,
            StaPqmea: self.stapqmeas,
            StaSwitch: self.staswitchs,
            StaVmea: self.stavmeas,
            StaVt: self.stavts,
            TypSwitch: self.typswitches,
            TypAsmo: self.typasmos,
            TypCt: self.typcts,
            TypFuse: self.typfuses,
            TypCab: self.typcabs,
            TypHmccur: self.typhmccurs,
            TypCabmult: self.typcabmults,
            TypCabsys: self.typcabsys,
            TypCon: self.typcons,
            TypGeo: self.typgeos,
            TypLne: self.typlnes,
            TypTow: self.typtows,
            TypSind: self.typsinds,
            TypLod: self.typlods,
            TypSym: self.typsyms,
            TypTr2: self.typtr2s,
            TypTr3: self.typtr3s,
            TypTr4: self.typtr4s,
            TypVt: self.typvts,
        }

        self.logger = Logger()

    def new_id(self) -> str:
        """

        :return:
        """
        self._id_counter += 1
        return str(self._id_counter)

    def get_all_elements_iter(self) -> Iterator[DGSElement]:
        """Iterate over every parsed DGS element in schema order.

        This public boundary lets import layers build exact FID indexes without
        reaching into the circuit's private class registry.

        :return: Iterator over all parsed DGS elements.
        """
        element_list: List[DGSElement]
        element: DGSElement
        for element_list in self._CLASS_TO_LIST.values():
            for element in element_list:
                yield element

    def add_element_cubicles(self, element_id: str, dgs_buses: List[ElmTerm]):
        """
        Add cubicles + their StaSwitch objects.
        IMPORTANT: Import expects StaSwitch.fold_id == StaCubic.ID.
        """
        for i, b in enumerate(dgs_buses):
            c = StaCubic()
            c.ID = self.new_id()
            c.loc_name = f"StaCubic_{c.ID}"
            c.obj_id = element_id
            c.obj_bus = i
            c.fold_id = b.ID
            c.it2p1 = 0
            c.it2p2 = 1
            c.it2p3 = 2
            self.stacubics.append(c)

            # Create the switch that belongs to this cubicle
            sw = StaSwitch()
            sw.ID = self.new_id()
            sw.loc_name = f"StaSwitch_{sw.ID}"
            sw.fold_id = c.ID  # points to StaCubic.ID
            sw.on_off = 1  # default closed
            sw.typ_id = ""
            sw.iUse = 0
            sw.for_name = ""
            sw.aUsage = "cbk"  # matches typical PF exports
            self.staswitchs.append(sw)

    def parse_dgs(self, path: str) -> None:
        """
        Parse a DGS file and populate the typed lists.
        """
        path2 = Path(path)
        current_cls: Optional[Type[DGSElement]] = None
        header_map: Dict[str, int] | None = None
        value_event_kind: DgsEventKind | None = None
        is_event_folder: bool = False
        event_field_types: Dict[str, str] = dict()
        # Class of the current table, kept so rows of classes without an
        # element model can still be counted for the import diagnostics.
        normalized_element_type: str = ""

        with path2.open("r", encoding="utf-8", errors="ignore", newline="") as f:
            for raw_line in f:
                line = raw_line.strip()

                if line == "" or line.startswith("*"):
                    # Empty line or comment
                    pass

                elif line.startswith("$$"):
                    # Header line
                    element_type, header_map = parse_header(line)
                    value_event_kind = get_dgs_event_kind(element_type)
                    is_event_folder = element_type == "IntEvt"
                    event_field_types = dict()
                    if value_event_kind is not None:
                        for column in line.split(";")[1:]:
                            field_name, separator, field_type = column.partition("(")
                            if separator and field_type.endswith(")"):
                                event_field_types[field_name] = field_type[:-1]
                                if field_name == "FID":
                                    event_field_types["ID"] = field_type[:-1]
                                else:
                                    pass
                            else:
                                pass
                    else:
                        pass
                    if element_type in ("ElmPhi__pll", "ElmPhi__Pll"):
                        # PowerFactory exposes the implementation suffix on
                        # some native PLL exports. Both names share the exact
                        # declarative ElmPhi row contract.
                        normalized_element_type = "ElmPhi"
                    else:
                        normalized_element_type = element_type
                    current_cls = self.ELEMENT_CLASS_BY_KIND.get(
                        normalized_element_type,
                        None,
                    )

                else:
                    # A quoted DGS field may span physical lines; consume one
                    # complete CSV record before dispatching to element parsers.
                    record_parts: List[str] = next(csv.reader(chain((raw_line,), f), delimiter=";", strict=True))
                    record_buffer: io.StringIO = io.StringIO(newline="")
                    csv.writer(record_buffer, delimiter=";", lineterminator="\n").writerow(record_parts)
                    line = record_buffer.getvalue()[:-1]
                    if (value_event_kind is not None or is_event_folder) and header_map is not None:
                        event_parts: List[str] = split_dgs_line(line)
                        event_fields: Dict[str, str] = dict()
                        event_key: str
                        event_column: int
                        for event_key, event_column in header_map.items():
                            if event_column < len(event_parts):
                                field_type: str | None = event_field_types.get(event_key, None)
                                if (value_event_kind is not None and field_type is not None
                                        and field_type.startswith("a") and event_key not in ("ID", "FID", "OP")):
                                    event_fields[event_key] = event_parts[event_column]
                                else:
                                    event_fields[event_key] = event_parts[event_column].strip()
                            else:
                                pass
                        if value_event_kind is not None:
                            self.events.append(DgsEventDeclaration(value_event_kind, event_fields,
                                                                   field_types=event_field_types))
                        else:
                            folder_id: str | None = event_fields.get("ID", None)
                            if folder_id is not None:
                                self.simulation_event_folders.add(folder_id)
                                self.event_folder_parents[folder_id] = event_fields.get("fold_id", None)
                                self.intevts.append(IntEvt.parse_line(line, header_map))
                            else:
                                pass
                    elif current_cls is not None:
                        obj = current_cls.parse_line(line=line, header_map=header_map)

                        if obj is not None:
                            if isinstance(obj, ElmSind):
                                if header_map is not None:
                                    # Preserve whether the source declared the
                                    # enriched physical-resistance envelope so
                                    # invalid data cannot masquerade as legacy.
                                    obj.initial_resistance_column_declared = (
                                        "s:Rin" in header_map
                                    )
                                else:
                                    obj.initial_resistance_column_declared = False
                            else:
                                pass
                            objects_lst = self._CLASS_TO_LIST[current_cls]
                            objects_lst.append(obj)
                        else:
                            pass
                    else:
                        # The class has no element model, so the row cannot be
                        # parsed. Count it so the importer can report the
                        # dropped equipment instead of losing it silently.
                        self.unknown_class_row_counts[normalized_element_type] = (
                            self.unknown_class_row_counts.get(normalized_element_type, 0) + 1)

    def write_dgs(self, path: str) -> None:
        """Write the circuit to a declarative DGS file.

        :param path: Destination DGS path.
        :return: None.
        """
        path2 = Path(path)
        opaque_instruments: int = (sum(item.raw_pfd_payload is not None for item in self.typcts)
                                   + sum(item.raw_pfd_payload is not None for item in self.typvts)
                                   + sum(item.raw_pfd_payload is not None for item in self.elmscaps)
                                   + sum(item.raw_pfd_payload is not None for item in self.typswitches)
                                   + sum(item.raw_pfd_payload is not None for item in self.elmvalves))
        if opaque_instruments:
            self.logger.add_warning("Some PFD instrument, switch, valve or series-capacitor data cannot be serialized to DGS",
                                    value=opaque_instruments, device_class="TypCt/TypVt/TypSwitch/ElmValve/ElmScap")
        else:
            pass
        opaque_motor_reactor: int = (sum(item.raw_pfd_payload is not None for item in self.elmasms)
                                    + sum(item.raw_pfd_payload is not None for item in self.elmsinds)
                                    + sum(item.raw_pfd_payload is not None for item in self.typasmos))
        if opaque_motor_reactor:
            self.logger.add_warning("Some PFD induction-machine or reactor data cannot be serialized to DGS",
                                    value=opaque_motor_reactor, device_class="ElmAsm/ElmSind/TypAsmo")
        else:
            pass
        opaque_characteristics: int = sum(item.raw_pfd_payload is not None for item in self.chavecs)
        opaque_characteristics += sum(item.raw_pfd_payload is not None for item in self.chamats)
        opaque_characteristics += sum(item.raw_pfd_payload is not None for item in self.typchatocs)
        if opaque_characteristics:
            self.logger.add_warning("Some PFD characteristic-vector data cannot be serialized to DGS",
                                    value=opaque_characteristics, device_class="ChaVec/ChaMat/TypChatoc")
        else:
            pass
        opaque_voltage_sources: int = sum(source.raw_pfd_payload is not None for source in self.elmvacs)
        if opaque_voltage_sources:
            self.logger.add_warning("Some PFD voltage-source data cannot be serialized to DGS",
                                    value=opaque_voltage_sources, device_class="ElmVac")
        else:
            pass
        opaque_models: int = sum(bool(model.attrs or model.dataExtBlob or model.raw_pfd_payload is not None)
                                 for model in self.elmmdls)
        if opaque_models:
            self.logger.add_warning("PFD external model binary data cannot be serialized to DGS",
                                    value=opaque_models, device_class="ElmMdl")
        else:
            pass
        opaque_model_types: int = sum(model.raw_pfd_payload is not None or bool(model.dataExtBlob) for model in self.typmdls)
        if opaque_model_types:
            self.logger.add_warning("Some PFD model-type source data cannot be serialized to DGS",
                                    value=opaque_model_types, device_class="TypMdl")
        else:
            pass
        opaque_model_commands: int = (sum(item.raw_pfd_payload is not None for item in self.comcimexps)
                                      + sum(item.raw_pfd_payload is not None for item in self.comfrequencys)
                                      + sum(item.raw_pfd_payload is not None for item in self.comfmuexports))
        if opaque_model_commands:
            self.logger.add_warning("Some PFD command source data cannot be serialized to DGS", value=opaque_model_commands,
                                    device_class="ComCimexp/ComFrequency/ComFmuexport")
        else:
            pass
        elm_sind_resistance_declared: bool = (
            _elm_sind_initial_resistance_envelope_is_declared(
                elements=self.elmsinds,
            )
        )
        opaque_scripts: int = sum(bool(script.encScript or script.encScriptExt or script.dataExtBlob
                                       or script.raw_pfd_payload is not None) for script in self.comdpls)
        if opaque_scripts:
            self.logger.add_warning("Opaque PFD script data cannot be serialized to DGS",
                                    value=opaque_scripts, device_class="ComDpl")
        else:
            pass
        opaque_python: int = sum(bool(script.dataExtBlob or script.raw_pfd_payload is not None)
                                 for script in self.compythons)
        if opaque_python:
            self.logger.add_warning("Opaque PFD Python command data cannot be serialized to DGS",
                                    value=opaque_python, device_class="ComPython")
        else:
            pass
        opaque_ratings: int = sum(rating.raw_pfd_payload is not None for rating in self.intthratings)
        if opaque_ratings:
            self.logger.add_warning("Opaque thermal rating source data cannot be written to DGS",
                                    value=opaque_ratings, device_class="IntThrating")
        else:
            pass
        opaque_curves: int = sum(curve.raw_pfd_payload is not None for curve in self.intqlims)
        opaque_curves += sum(curve.raw_pfd_payload is not None for curve in self.intqpcurves)
        opaque_matrices: int = sum(matrix.raw_pfd_payload is not None for matrix in self.intmats)
        if opaque_curves or opaque_matrices:
            self.logger.add_warning("Opaque PFD capability or matrix data cannot be written to DGS",
                                    value=opaque_curves + opaque_matrices)
        else:
            pass
        opaque_cable_systems: int = sum(cable.raw_pfd_payload is not None for cable in self.elmcabsyss)
        if opaque_cable_systems:
            self.logger.add_warning("Opaque PFD cable-system data cannot be serialized to DGS",
                                    value=opaque_cable_systems, device_class="ElmCabsys")
        else:
            pass
        opaque_symbols: int = sum(symbol.raw_pfd_payload is not None for symbol in self.intsyms)
        if opaque_symbols:
            self.logger.add_warning("Original PFD symbol payloads cannot be serialized to DGS",
                                    value=opaque_symbols, device_class="IntSym")
        else:
            pass
        opaque_frequency_scales: int = sum(item.raw_pfd_payload is not None for item in self.trifreqs)
        if opaque_frequency_scales:
            self.logger.add_warning("Opaque PFD frequency scale data cannot be serialized to DGS",
                                    value=opaque_frequency_scales, device_class="TriFreq")
        else:
            pass
        opaque_discrete_scales: int = sum(item.raw_pfd_payload is not None for item in self.tridiscs)
        if opaque_discrete_scales:
            self.logger.add_warning("Opaque PFD discrete scale data cannot be serialized to DGS",
                                    value=opaque_discrete_scales, device_class="TriDisc")
        else:
            pass
        opaque_elmoperators: int = sum(item.raw_pfd_payload is not None for item in self.elmoperators)
        if opaque_elmoperators:
            self.logger.add_warning("Opaque PFD ElmOperator data cannot be serialized to DGS",
                                    value=opaque_elmoperators, device_class="ElmOperator")
        else:
            pass
        opaque_intviewbookmarks: int = sum(item.raw_pfd_payload is not None for item in self.intviewbookmarks)
        if opaque_intviewbookmarks:
            self.logger.add_warning("Opaque PFD IntViewbookmark data cannot be serialized to DGS",
                                    value=opaque_intviewbookmarks, device_class="IntViewbookmark")
        else:
            pass
        opaque_setautofilters: int = sum(item.raw_pfd_payload is not None for item in self.setautofilters)
        if opaque_setautofilters:
            self.logger.add_warning("Opaque PFD SetAutofilter data cannot be serialized to DGS",
                                    value=opaque_setautofilters, device_class="SetAutofilter")
        else:
            pass
        opaque_mutual_data: int = sum(item.raw_pfd_payload is not None for item in self.elmmuts)
        if opaque_mutual_data:
            self.logger.add_warning("Opaque PFD mutual data cannot be serialized to DGS",
                                    value=opaque_mutual_data, device_class="ElmMut")
        else:
            pass
        opaque_equipment_folders: int = sum(item.raw_pfd_payload is not None for item in self.elmfolders)
        if opaque_equipment_folders:
            self.logger.add_warning("Opaque PFD equipment folder data cannot be serialized to DGS",
                                    value=opaque_equipment_folders, device_class="ElmFolder")
        else:
            pass
        opaque_harmonic_types: int = sum(item.raw_pfd_payload is not None for item in self.typhmccurs)
        if opaque_harmonic_types:
            self.logger.add_warning("Original PFD harmonic spectrum payloads cannot be serialized to DGS",
                                    value=opaque_harmonic_types, device_class="TypHmccur")
        else:
            pass
        opaque_multicore_cables: int = sum(cable.raw_pfd_payload is not None for cable in self.typcabmults)
        if opaque_multicore_cables:
            self.logger.add_warning("Original PFD multicore cable payloads cannot be serialized to DGS",
                                    value=opaque_multicore_cables, device_class="TypCabmult")
        else:
            pass
        opaque_physical_cables: int = sum(cable.raw_pfd_payload is not None for cable in self.typcabs)
        if opaque_physical_cables:
            self.logger.add_warning("Some PFD physical cable source data cannot be serialized to DGS",
                                    value=opaque_physical_cables, device_class="TypCab")
        else:
            pass
        opaque_tower_types: int = sum(tower.raw_pfd_payload is not None for tower in self.typtows)
        opaque_towers: int = sum(tower.raw_pfd_payload is not None for tower in self.elmtows)
        if opaque_tower_types or opaque_towers:
            self.logger.add_warning("Some PFD tower source data cannot yet be fully serialized to DGS",
                                    value=opaque_tower_types + opaque_towers, device_class="TypTow/ElmTow")
        else:
            pass
        opaque_cable_types: int = sum(cable.raw_pfd_payload is not None for cable in self.typcabsys)
        if opaque_cable_types:
            self.logger.add_warning("Opaque PFD cable-system type data cannot be serialized to DGS",
                                    value=opaque_cable_types, device_class="TypCabsys")
        else:
            pass
        opaque_clocks: int = sum(clock.raw_pfd_payload is not None for clock in self.elmclocks)
        if opaque_clocks:
            self.logger.add_warning("Opaque PFD clock data cannot be serialized to DGS",
                                    value=opaque_clocks, device_class="ElmClock")
        else:
            pass
        opaque_comshcs: int = sum(item.raw_pfd_payload is not None for item in self.comshcs)
        if opaque_comshcs:
            self.logger.add_warning("Opaque PFD ComShc data cannot be serialized to DGS",
                                    value=opaque_comshcs, device_class="ComShc")
        else:
            pass
        opaque_comsims: int = sum(item.raw_pfd_payload is not None for item in self.comsims)
        if opaque_comsims:
            self.logger.add_warning("Opaque PFD ComSim data cannot be serialized to DGS",
                                    value=opaque_comsims, device_class="ComSim")
        else:
            pass
        opaque_comechos: int = sum(item.raw_pfd_payload is not None for item in self.comechos)
        if opaque_comechos:
            self.logger.add_warning("Opaque PFD ComEcho data cannot be serialized to DGS",
                                    value=opaque_comechos, device_class="ComEcho")
        else:
            pass
        opaque_comincs: int = sum(item.raw_pfd_payload is not None for item in self.comincs)
        if opaque_comincs:
            self.logger.add_warning("Opaque PFD ComInc data cannot be serialized to DGS",
                                    value=opaque_comincs, device_class="ComInc")
        else:
            pass
        opaque_comsteps: int = sum(item.raw_pfd_payload is not None for item in self.comsteps)
        if opaque_comsteps:
            self.logger.add_warning("Opaque PFD ComStep data cannot be serialized to DGS",
                                    value=opaque_comsteps, device_class="ComStep")
        else:
            pass
        opaque_intplots: int = sum(item.raw_pfd_payload is not None for item in self.intplots)
        if opaque_intplots:
            self.logger.add_warning("Opaque PFD IntPlot data cannot be serialized to DGS",
                                    value=opaque_intplots, device_class="IntPlot")
        else:
            pass
        opaque_setdeskpages: int = sum(item.raw_pfd_payload is not None for item in self.setdeskpages)
        if opaque_setdeskpages:
            self.logger.add_warning("Opaque PFD SetDeskpage data cannot be serialized to DGS",
                                    value=opaque_setdeskpages, device_class="SetDeskpage")
        else:
            pass
        opaque_grppages: int = sum(item.raw_pfd_payload is not None for item in self.grppages)
        if opaque_grppages:
            self.logger.add_warning("Opaque PFD GrpPage data cannot be serialized to DGS",
                                    value=opaque_grppages, device_class="GrpPage")
        else:
            pass
        opaque_intdplmaps: int = sum(item.raw_pfd_payload is not None for item in self.intdplmaps)
        if opaque_intdplmaps:
            self.logger.add_warning("Opaque PFD IntDplmap data cannot be serialized to DGS",
                                    value=opaque_intdplmaps, device_class="IntDplmap")
        else:
            pass
        opaque_intdplvecs: int = sum(item.raw_pfd_payload is not None for item in self.intdplvecs)
        if opaque_intdplvecs:
            self.logger.add_warning("Opaque PFD IntDplvec data cannot be serialized to DGS",
                                    value=opaque_intdplvecs, device_class="IntDplvec")
        else:
            pass
        opaque_intacschemes: int = sum(item.raw_pfd_payload is not None for item in self.intacschemes)
        if opaque_intacschemes:
            self.logger.add_warning("Opaque PFD IntAcscheme data cannot be serialized to DGS",
                                    value=opaque_intacschemes, device_class="IntAcscheme")
        else:
            pass
        opaque_intevtshcs: int = sum(item.raw_pfd_payload is not None for item in self.intevtshcs)
        if opaque_intevtshcs:
            self.logger.add_warning("Opaque PFD IntEvtshc data cannot be serialized to DGS",
                                    value=opaque_intevtshcs, device_class="IntEvtshc")
        else:
            pass
        opaque_intscns: int = sum(item.raw_pfd_payload is not None for item in self.intscns)
        if opaque_intscns:
            self.logger.add_warning("Opaque PFD IntScn data cannot be serialized to DGS",
                                    value=opaque_intscns, device_class="IntScn")
        else:
            pass
        opaque_comchecks: int = sum(item.raw_pfd_payload is not None for item in self.comchecks)
        if opaque_comchecks:
            self.logger.add_warning("Opaque PFD ComCheck data cannot be serialized to DGS",
                                    value=opaque_comchecks, device_class="ComCheck")
        else:
            pass
        opaque_comcheckctrls: int = sum(item.raw_pfd_payload is not None for item in self.comcheckctrls)
        if opaque_comcheckctrls:
            self.logger.add_warning("Opaque PFD ComCheckctrl data cannot be serialized to DGS",
                                    value=opaque_comcheckctrls, device_class="ComCheckctrl")
        else:
            pass
        opaque_psse_balance: int = sum(item.raw_pfd_payload is not None for group in (self.compsses, self.combalances) for item in group)
        if opaque_psse_balance:
            self.logger.add_warning("Opaque PFD import or phase-balance data cannot be serialized to DGS",
                                    value=opaque_psse_balance, device_class="ComPsse/ComBalance")
        else:
            pass
        opaque_comimports: int = sum(item.raw_pfd_payload is not None for item in self.comimports)
        if opaque_comimports:
            self.logger.add_warning("Opaque PFD ComImport data cannot be serialized to DGS",
                                    value=opaque_comimports, device_class="ComImport")
        else:
            pass
        opaque_comsets: int = sum(item.raw_pfd_payload is not None for item in self.comsets)
        if opaque_comsets:
            self.logger.add_warning("Opaque PFD ComSet data cannot be serialized to DGS",
                                    value=opaque_comsets, device_class="ComSet")
        else:
            pass
        opaque_comfsweeps: int = sum(item.raw_pfd_payload is not None for item in self.comfsweeps)
        if opaque_comfsweeps:
            self.logger.add_warning("Opaque PFD ComFsweep data cannot be serialized to DGS",
                                    value=opaque_comfsweeps, device_class="ComFsweep")
        else:
            pass
        opaque_comopfs: int = sum(item.raw_pfd_payload is not None for item in self.comopfs)
        if opaque_comopfs:
            self.logger.add_warning("Opaque PFD ComOpf data cannot be serialized to DGS",
                                    value=opaque_comopfs, device_class="ComOpf")
        else:
            pass
        opaque_comsimoutages: int = sum(item.raw_pfd_payload is not None for item in self.comsimoutages)
        if opaque_comsimoutages:
            self.logger.add_warning("Opaque PFD ComSimoutage data cannot be serialized to DGS",
                                    value=opaque_comsimoutages, device_class="ComSimoutage")
        else:
            pass
        opaque_comvstabs: int = sum(item.raw_pfd_payload is not None for item in self.comvstabs)
        if opaque_comvstabs:
            self.logger.add_warning("Opaque PFD ComVstab data cannot be serialized to DGS",
                                    value=opaque_comvstabs, device_class="ComVstab")
        else:
            pass
        opaque_comdbupds: int = sum(item.raw_pfd_payload is not None for item in self.comdbupds)
        if opaque_comdbupds:
            self.logger.add_warning("Opaque PFD ComDbupd data cannot be serialized to DGS",
                                    value=opaque_comdbupds, device_class="ComDbupd")
        else:
            pass
        opaque_comhists: int = sum(item.raw_pfd_payload is not None for item in self.comhists)
        if opaque_comhists:
            self.logger.add_warning("Opaque PFD ComHist data cannot be serialized to DGS",
                                    value=opaque_comhists, device_class="ComHist")
        else:
            pass
        opaque_comnminks: int = sum(item.raw_pfd_payload is not None for item in self.comnminks)
        if opaque_comnminks:
            self.logger.add_warning("Opaque PFD ComNmink data cannot be serialized to DGS",
                                    value=opaque_comnminks, device_class="ComNmink")
        else:
            pass
        opaque_intvecs: int = sum(item.raw_pfd_payload is not None for item in self.intvecs)
        if opaque_intvecs:
            self.logger.add_warning("Opaque PFD IntVec data cannot be serialized to DGS",
                                    value=opaque_intvecs, device_class="IntVec")
        else:
            pass
        opaque_comhldfs: int = sum(item.raw_pfd_payload is not None for item in self.comhldfs)
        if opaque_comhldfs:
            self.logger.add_warning("Opaque PFD ComHldf data cannot be serialized to DGS",
                                    value=opaque_comhldfs, device_class="ComHldf")
        else:
            pass
        opaque_commods: int = sum(item.raw_pfd_payload is not None for item in self.commods)
        if opaque_commods:
            self.logger.add_warning("Opaque PFD ComMod data cannot be serialized to DGS",
                                    value=opaque_commods, device_class="ComMod")
        else:
            pass
        opaque_compfdimports: int = sum(item.raw_pfd_payload is not None for item in self.compfdimports)
        if opaque_compfdimports:
            self.logger.add_warning("Opaque PFD ComPfdimport data cannot be serialized to DGS",
                                    value=opaque_compfdimports, device_class="ComPfdimport")
        else:
            pass
        opaque_comwrs: int = sum(item.raw_pfd_payload is not None for item in self.comwrs)
        if opaque_comwrs:
            self.logger.add_warning("Opaque PFD ComWr data cannot be serialized to DGS",
                                    value=opaque_comwrs, device_class="ComWr")
        else:
            pass
        opaque_comeds: int = sum(item.raw_pfd_payload is not None for item in self.comeds)
        if opaque_comeds:
            self.logger.add_warning("Opaque PFD ComEd data cannot be serialized to DGS",
                                    value=opaque_comeds, device_class="ComEd")
        else:
            pass
        opaque_comshs: int = sum(item.raw_pfd_payload is not None for item in self.comshs)
        if opaque_comshs:
            self.logger.add_warning("Opaque PFD ComSh data cannot be serialized to DGS",
                                    value=opaque_comshs, device_class="ComSh")
        else:
            pass
        opaque_intareas: int = sum(item.raw_pfd_payload is not None for item in self.intareas)
        if opaque_intareas:
            self.logger.add_warning("Opaque PFD IntArea data cannot be serialized to DGS",
                                    value=opaque_intareas, device_class="IntArea")
        else:
            pass
        opaque_intbmus: int = sum(item.raw_pfd_payload is not None for item in self.intbmus)
        if opaque_intbmus:
            self.logger.add_warning("Opaque PFD IntBmu data cannot be serialized to DGS",
                                    value=opaque_intbmus, device_class="IntBmu")
        else:
            pass
        opaque_intboundarys: int = sum(item.raw_pfd_payload is not None for item in self.intboundarys)
        if opaque_intboundarys:
            self.logger.add_warning("Opaque PFD IntBoundary data cannot be serialized to DGS",
                                    value=opaque_intboundarys, device_class="IntBoundary")
        else:
            pass
        opaque_intcircuits: int = sum(item.raw_pfd_payload is not None for item in self.intcircuits)
        if opaque_intcircuits:
            self.logger.add_warning("Opaque PFD IntCircuit data cannot be serialized to DGS",
                                    value=opaque_intcircuits, device_class="IntCircuit")
        else:
            pass
        opaque_intfeeders: int = sum(item.raw_pfd_payload is not None for item in self.intfeeders)
        if opaque_intfeeders:
            self.logger.add_warning("Opaque PFD IntFeeder data cannot be serialized to DGS",
                                    value=opaque_intfeeders, device_class="IntFeeder")
        else:
            pass
        opaque_intoperators: int = sum(item.raw_pfd_payload is not None for item in self.intoperators)
        if opaque_intoperators:
            self.logger.add_warning("Opaque PFD IntOperator data cannot be serialized to DGS",
                                    value=opaque_intoperators, device_class="IntOperator")
        else:
            pass
        opaque_intowners: int = sum(item.raw_pfd_payload is not None for item in self.intowners)
        if opaque_intowners:
            self.logger.add_warning("Opaque PFD IntOwner data cannot be serialized to DGS",
                                    value=opaque_intowners, device_class="IntOwner")
        else:
            pass
        opaque_intpaths: int = sum(item.raw_pfd_payload is not None for item in self.intpaths)
        if opaque_intpaths:
            self.logger.add_warning("Opaque PFD IntPath data cannot be serialized to DGS",
                                    value=opaque_intpaths, device_class="IntPath")
        else:
            pass
        opaque_introutes: int = sum(item.raw_pfd_payload is not None for item in self.introutes)
        if opaque_introutes:
            self.logger.add_warning("Opaque PFD IntRoute data cannot be serialized to DGS",
                                    value=opaque_introutes, device_class="IntRoute")
        else:
            pass
        opaque_intzones: int = sum(item.raw_pfd_payload is not None for item in self.intzones)
        if opaque_intzones:
            self.logger.add_warning("Opaque PFD IntZone data cannot be serialized to DGS",
                                    value=opaque_intzones, device_class="IntZone")
        else:
            pass
        opaque_intcmpfolds: int = sum(item.raw_pfd_payload is not None for item in self.intcmpfolds)
        if opaque_intcmpfolds:
            self.logger.add_warning("Opaque PFD IntCmpfold data cannot be serialized to DGS",
                                    value=opaque_intcmpfolds, device_class="IntCmpfold")
        else:
            pass
        opaque_intfilts: int = sum(item.raw_pfd_payload is not None for item in self.intfilts)
        if opaque_intfilts:
            self.logger.add_warning("Opaque PFD IntFilt data cannot be serialized to DGS",
                                    value=opaque_intfilts, device_class="IntFilt")
        else:
            pass
        opaque_intversionmans: int = sum(item.raw_pfd_payload is not None for item in self.intversionmans)
        if opaque_intversionmans:
            self.logger.add_warning("Opaque PFD IntVersionman data cannot be serialized to DGS",
                                    value=opaque_intversionmans, device_class="IntVersionman")
        else:
            pass
        opaque_setfolds: int = sum(item.raw_pfd_payload is not None for item in self.setfolds)
        if opaque_setfolds:
            self.logger.add_warning("Opaque PFD SetFold data cannot be serialized to DGS",
                                    value=opaque_setfolds, device_class="SetFold")
        else:
            pass
        opaque_setfoldflexs: int = sum(item.raw_pfd_payload is not None for item in self.setfoldflexs)
        if opaque_setfoldflexs:
            self.logger.add_warning("Opaque PFD SetFoldflex data cannot be serialized to DGS",
                                    value=opaque_setfoldflexs, device_class="SetFoldflex")
        else:
            pass
        opaque_optcomshcs: int = sum(item.raw_pfd_payload is not None for item in self.optcomshcs)
        if opaque_optcomshcs:
            self.logger.add_warning("Opaque PFD OptComshc data cannot be serialized to DGS",
                                    value=opaque_optcomshcs, device_class="OptComshc")
        else:
            pass
        opaque_optelmasms: int = sum(item.raw_pfd_payload is not None for item in self.optelmasms)
        if opaque_optelmasms:
            self.logger.add_warning("Opaque PFD OptElmasm data cannot be serialized to DGS",
                                    value=opaque_optelmasms, device_class="OptElmasm")
        else:
            pass
        opaque_optelmconreqs: int = sum(item.raw_pfd_payload is not None for item in self.optelmconreqs)
        if opaque_optelmconreqs:
            self.logger.add_warning("Opaque PFD OptElmconreq data cannot be serialized to DGS",
                                    value=opaque_optelmconreqs, device_class="OptElmconreq")
        else:
            pass
        opaque_optelmgenstats: int = sum(item.raw_pfd_payload is not None for item in self.optelmgenstats)
        if opaque_optelmgenstats:
            self.logger.add_warning("Opaque PFD OptElmgenstat data cannot be serialized to DGS",
                                    value=opaque_optelmgenstats, device_class="OptElmgenstat")
        else:
            pass
        opaque_optelmlnesecs: int = sum(item.raw_pfd_payload is not None for item in self.optelmlnesecs)
        if opaque_optelmlnesecs:
            self.logger.add_warning("Opaque PFD OptElmlnesec data cannot be serialized to DGS",
                                    value=opaque_optelmlnesecs, device_class="OptElmlnesec")
        else:
            pass
        opaque_optelmlods: int = sum(item.raw_pfd_payload is not None for item in self.optelmlods)
        if opaque_optelmlods:
            self.logger.add_warning("Opaque PFD OptElmlod data cannot be serialized to DGS",
                                    value=opaque_optelmlods, device_class="OptElmlod")
        else:
            pass
        opaque_optelmpvsyss: int = sum(item.raw_pfd_payload is not None for item in self.optelmpvsyss)
        if opaque_optelmpvsyss:
            self.logger.add_warning("Opaque PFD OptElmpvsys data cannot be serialized to DGS",
                                    value=opaque_optelmpvsyss, device_class="OptElmpvsys")
        else:
            pass
        opaque_optelmscaps: int = sum(item.raw_pfd_payload is not None for item in self.optelmscaps)
        if opaque_optelmscaps:
            self.logger.add_warning("Opaque PFD OptElmscap data cannot be serialized to DGS",
                                    value=opaque_optelmscaps, device_class="OptElmscap")
        else:
            pass
        opaque_optelmshnts: int = sum(item.raw_pfd_payload is not None for item in self.optelmshnts)
        if opaque_optelmshnts:
            self.logger.add_warning("Opaque PFD OptElmshnt data cannot be serialized to DGS",
                                    value=opaque_optelmshnts, device_class="OptElmshnt")
        else:
            pass
        opaque_optelmsinds: int = sum(item.raw_pfd_payload is not None for item in self.optelmsinds)
        if opaque_optelmsinds:
            self.logger.add_warning("Opaque PFD OptElmsind data cannot be serialized to DGS",
                                    value=opaque_optelmsinds, device_class="OptElmsind")
        else:
            pass
        opaque_optelmstactrls: int = sum(item.raw_pfd_payload is not None for item in self.optelmstactrls)
        if opaque_optelmstactrls:
            self.logger.add_warning("Opaque PFD OptElmstactrl data cannot be serialized to DGS",
                                    value=opaque_optelmstactrls, device_class="OptElmstactrl")
        else:
            pass
        opaque_optelmsvss: int = sum(item.raw_pfd_payload is not None for item in self.optelmsvss)
        if opaque_optelmsvss:
            self.logger.add_warning("Opaque PFD OptElmsvs data cannot be serialized to DGS",
                                    value=opaque_optelmsvss, device_class="OptElmsvs")
        else:
            pass
        opaque_optelmsyms: int = sum(item.raw_pfd_payload is not None for item in self.optelmsyms)
        if opaque_optelmsyms:
            self.logger.add_warning("Opaque PFD OptElmsym data cannot be serialized to DGS",
                                    value=opaque_optelmsyms, device_class="OptElmsym")
        else:
            pass
        opaque_optelmxnets: int = sum(item.raw_pfd_payload is not None for item in self.optelmxnets)
        if opaque_optelmxnets:
            self.logger.add_warning("Opaque PFD OptElmxnet data cannot be serialized to DGS",
                                    value=opaque_optelmxnets, device_class="OptElmxnet")
        else:
            pass
        opaque_optintforms: int = sum(item.raw_pfd_payload is not None for item in self.optintforms)
        if opaque_optintforms:
            self.logger.add_warning("Opaque PFD OptIntform data cannot be serialized to DGS",
                                    value=opaque_optintforms, device_class="OptIntform")
        else:
            pass
        opaque_opttypasmos: int = sum(item.raw_pfd_payload is not None for item in self.opttypasmos)
        if opaque_opttypasmos:
            self.logger.add_warning("Opaque PFD OptTypasmo data cannot be serialized to DGS",
                                    value=opaque_opttypasmos, device_class="OptTypasmo")
        else:
            pass
        opaque_opttypcabs: int = sum(item.raw_pfd_payload is not None for item in self.opttypcabs)
        if opaque_opttypcabs:
            self.logger.add_warning("Opaque PFD OptTypcab data cannot be serialized to DGS",
                                    value=opaque_opttypcabs, device_class="OptTypcab")
        else:
            pass
        opaque_opttypcabmults: int = sum(item.raw_pfd_payload is not None for item in self.opttypcabmults)
        if opaque_opttypcabmults:
            self.logger.add_warning("Opaque PFD OptTypcabmult data cannot be serialized to DGS",
                                    value=opaque_opttypcabmults, device_class="OptTypcabmult")
        else:
            pass
        opaque_opttypcons: int = sum(item.raw_pfd_payload is not None for item in self.opttypcons)
        if opaque_opttypcons:
            self.logger.add_warning("Opaque PFD OptTypcon data cannot be serialized to DGS",
                                    value=opaque_opttypcons, device_class="OptTypcon")
        else:
            pass
        opaque_opttyplnes: int = sum(item.raw_pfd_payload is not None for item in self.opttyplnes)
        if opaque_opttyplnes:
            self.logger.add_warning("Opaque PFD OptTyplne data cannot be serialized to DGS",
                                    value=opaque_opttyplnes, device_class="OptTyplne")
        else:
            pass
        opaque_opttyplods: int = sum(item.raw_pfd_payload is not None for item in self.opttyplods)
        if opaque_opttyplods:
            self.logger.add_warning("Opaque PFD OptTyplod data cannot be serialized to DGS",
                                    value=opaque_opttyplods, device_class="OptTyplod")
        else:
            pass
        opaque_opttyplodinds: int = sum(item.raw_pfd_payload is not None for item in self.opttyplodinds)
        if opaque_opttyplodinds:
            self.logger.add_warning("Opaque PFD OptTyplodind data cannot be serialized to DGS",
                                    value=opaque_opttyplodinds, device_class="OptTyplodind")
        else:
            pass
        opaque_opttyprecs: int = sum(item.raw_pfd_payload is not None for item in self.opttyprecs)
        if opaque_opttyprecs:
            self.logger.add_warning("Opaque PFD OptTyprec data cannot be serialized to DGS",
                                    value=opaque_opttyprecs, device_class="OptTyprec")
        else:
            pass
        opaque_opttypsyms: int = sum(item.raw_pfd_payload is not None for item in self.opttypsyms)
        if opaque_opttypsyms:
            self.logger.add_warning("Opaque PFD OptTypsym data cannot be serialized to DGS",
                                    value=opaque_opttypsyms, device_class="OptTypsym")
        else:
            pass
        opaque_opttyptows: int = sum(item.raw_pfd_payload is not None for item in self.opttyptows)
        if opaque_opttyptows:
            self.logger.add_warning("Opaque PFD OptTyptow data cannot be serialized to DGS",
                                    value=opaque_opttyptows, device_class="OptTyptow")
        else:
            pass
        opaque_opttyptr2s: int = sum(item.raw_pfd_payload is not None for item in self.opttyptr2s)
        if opaque_opttyptr2s:
            self.logger.add_warning("Opaque PFD OptTyptr2 data cannot be serialized to DGS",
                                    value=opaque_opttyptr2s, device_class="OptTyptr2")
        else:
            pass
        opaque_opttyptr3s: int = sum(item.raw_pfd_payload is not None for item in self.opttyptr3s)
        if opaque_opttyptr3s:
            self.logger.add_warning("Opaque PFD OptTyptr3 data cannot be serialized to DGS",
                                    value=opaque_opttyptr3s, device_class="OptTyptr3")
        else:
            pass
        opaque_opttyptr4s: int = sum(item.raw_pfd_payload is not None for item in self.opttyptr4s)
        if opaque_opttyptr4s:
            self.logger.add_warning("Opaque PFD OptTyptr4 data cannot be serialized to DGS",
                                    value=opaque_opttyptr4s, device_class="OptTyptr4")
        else:
            pass
        opaque_setcolourss: int = sum(item.raw_pfd_payload is not None for item in self.setcolourss)
        if opaque_setcolourss:
            self.logger.add_warning("Opaque PFD SetColours data cannot be serialized to DGS",
                                    value=opaque_setcolourss, device_class="SetColours")
        else:
            pass
        opaque_setcolschemes: int = sum(item.raw_pfd_payload is not None for item in self.setcolschemes)
        if opaque_setcolschemes:
            self.logger.add_warning("Opaque PFD SetColscheme data cannot be serialized to DGS",
                                    value=opaque_setcolschemes, device_class="SetColscheme")
        else:
            pass
        opaque_compfdexports: int = sum(item.raw_pfd_payload is not None for item in self.compfdexports)
        if opaque_compfdexports:
            self.logger.add_warning("Opaque PFD ComPfdexport data cannot be serialized to DGS",
                                    value=opaque_compfdexports, device_class="ComPfdexport")
        else:
            pass
        opaque_comexppsses: int = sum(item.raw_pfd_payload is not None for item in self.comexppsses)
        if opaque_comexppsses:
            self.logger.add_warning("Opaque PFD ComExppsse data cannot be serialized to DGS",
                                    value=opaque_comexppsses, device_class="ComExppsse")
        else:
            pass
        opaque_pltvectorplots: int = sum(item.raw_pfd_payload is not None for item in self.pltvectorplots)
        if opaque_pltvectorplots:
            self.logger.add_warning("Opaque PFD PltVectorplot data cannot be serialized to DGS",
                                    value=opaque_pltvectorplots, device_class="PltVectorplot")
        else:
            pass
        opaque_plteigenmodes: int = sum(item.raw_pfd_payload is not None for item in self.plteigenmodes)
        if opaque_plteigenmodes:
            self.logger.add_warning("Opaque PFD PltEigenmode data cannot be serialized to DGS",
                                    value=opaque_plteigenmodes, device_class="PltEigenmode")
        else:
            pass
        opaque_pltcomplexdatas: int = sum(item.raw_pfd_payload is not None for item in self.pltcomplexdatas)
        if opaque_pltcomplexdatas:
            self.logger.add_warning("Opaque PFD PltComplexdata data cannot be serialized to DGS",
                                    value=opaque_pltcomplexdatas, device_class="PltComplexdata")
        else:
            pass
        opaque_plteigenvaluess: int = sum(item.raw_pfd_payload is not None for item in self.plteigenvaluess)
        if opaque_plteigenvaluess:
            self.logger.add_warning("Opaque PFD PltEigenvalues data cannot be serialized to DGS",
                                    value=opaque_plteigenvaluess, device_class="PltEigenvalues")
        else:
            pass
        opaque_intversions: int = sum(item.raw_pfd_payload is not None for item in self.intversions)
        if opaque_intversions:
            self.logger.add_warning("Opaque PFD IntVersion data cannot be serialized to DGS",
                                    value=opaque_intversions, device_class="IntVersion")
        else:
            pass
        opaque_comarcreports: int = sum(item.raw_pfd_payload is not None for item in self.comarcreports)
        if opaque_comarcreports:
            self.logger.add_warning("Opaque PFD ComArcreport data cannot be serialized to DGS",
                                    value=opaque_comarcreports, device_class="ComArcreport")
        else:
            pass
        opaque_comstatsims: int = sum(item.raw_pfd_payload is not None for item in self.comstatsims)
        if opaque_comstatsims:
            self.logger.add_warning("Opaque PFD ComStatsim data cannot be serialized to DGS",
                                    value=opaque_comstatsims, device_class="ComStatsim")
        else:
            pass
        opaque_comrndests: int = sum(item.raw_pfd_payload is not None for item in self.comrndests)
        if opaque_comrndests:
            self.logger.add_warning("Opaque PFD ComRndest data cannot be serialized to DGS",
                                    value=opaque_comrndests, device_class="ComRndest")
        else:
            pass
        opaque_comstos: int = sum(item.raw_pfd_payload is not None for item in self.comstos)
        if opaque_comstos:
            self.logger.add_warning("Opaque PFD ComSto data cannot be serialized to DGS",
                                    value=opaque_comstos, device_class="ComSto")
        else:
            pass
        opaque_comauditreports: int = sum(item.raw_pfd_payload is not None for item in self.comauditreports)
        if opaque_comauditreports:
            self.logger.add_warning("Opaque PFD ComAuditreport data cannot be serialized to DGS",
                                    value=opaque_comauditreports, device_class="ComAuditreport")
        else:
            pass
        opaque_setfeedertoolss: int = sum(item.raw_pfd_payload is not None for item in self.setfeedertoolss)
        if opaque_setfeedertoolss:
            self.logger.add_warning("Opaque PFD SetFeedertools data cannot be serialized to DGS",
                                    value=opaque_setfeedertoolss, device_class="SetFeedertools")
        else:
            pass
        opaque_setscenariosels: int = sum(item.raw_pfd_payload is not None for item in self.setscenariosels)
        if opaque_setscenariosels:
            self.logger.add_warning("Opaque PFD SetScenariosel data cannot be serialized to DGS",
                                    value=opaque_setscenariosels, device_class="SetScenariosel")
        else:
            pass
        opaque_intswitchings: int = sum(item.raw_pfd_payload is not None for item in self.intswitchings)
        if opaque_intswitchings:
            self.logger.add_warning("Opaque PFD IntSwitching data cannot be serialized to DGS",
                                    value=opaque_intswitchings, device_class="IntSwitching")
        else:
            pass
        opaque_viscursors: int = sum(item.raw_pfd_payload is not None for item in self.viscursors)
        if opaque_viscursors:
            self.logger.add_warning("Opaque PFD VisCursor data cannot be serialized to DGS",
                                    value=opaque_viscursors, device_class="VisCursor")
        else:
            pass
        opaque_visbdias: int = sum(item.raw_pfd_payload is not None for item in self.visbdias)
        if opaque_visbdias:
            self.logger.add_warning("Opaque PFD VisBdia data cannot be serialized to DGS",
                                    value=opaque_visbdias, device_class="VisBdia")
        else:
            pass
        opaque_visdraws: int = sum(item.raw_pfd_payload is not None for item in self.visdraws)
        if opaque_visdraws:
            self.logger.add_warning("Opaque PFD VisDraw data cannot be serialized to DGS",
                                    value=opaque_visdraws, device_class="VisDraw")
        else:
            pass
        opaque_visdrawpqs: int = sum(item.raw_pfd_payload is not None for item in self.visdrawpqs)
        if opaque_visdrawpqs:
            self.logger.add_warning("Opaque PFD VisDrawpq data cannot be serialized to DGS",
                                    value=opaque_visdrawpqs, device_class="VisDrawpq")
        else:
            pass
        opaque_viseigens: int = sum(item.raw_pfd_payload is not None for item in self.viseigens)
        if opaque_viseigens:
            self.logger.add_warning("Opaque PFD VisEigen data cannot be serialized to DGS",
                                    value=opaque_viseigens, device_class="VisEigen")
        else:
            pass
        opaque_visffts: int = sum(item.raw_pfd_payload is not None for item in self.visffts)
        if opaque_visffts:
            self.logger.add_warning("Opaque PFD VisFft data cannot be serialized to DGS",
                                    value=opaque_visffts, device_class="VisFft")
        else:
            pass
        opaque_visgrfnets: int = sum(item.raw_pfd_payload is not None for item in self.visgrfnets)
        if opaque_visgrfnets:
            self.logger.add_warning("Opaque PFD VisGrfnet data cannot be serialized to DGS",
                                    value=opaque_visgrfnets, device_class="VisGrfnet")
        else:
            pass
        opaque_vishrms: int = sum(item.raw_pfd_payload is not None for item in self.vishrms)
        if opaque_vishrms:
            self.logger.add_warning("Opaque PFD VisHrm data cannot be serialized to DGS",
                                    value=opaque_vishrms, device_class="VisHrm")
        else:
            pass
        opaque_vismagndiffplts: int = sum(item.raw_pfd_payload is not None for item in self.vismagndiffplts)
        if opaque_vismagndiffplts:
            self.logger.add_warning("Opaque PFD VisMagndiffplt data cannot be serialized to DGS",
                                    value=opaque_vismagndiffplts, device_class="VisMagndiffplt")
        else:
            pass
        opaque_vismodbars: int = sum(item.raw_pfd_payload is not None for item in self.vismodbars)
        if opaque_vismodbars:
            self.logger.add_warning("Opaque PFD VisModbar data cannot be serialized to DGS",
                                    value=opaque_vismodbars, device_class="VisModbar")
        else:
            pass
        opaque_vismodphasors: int = sum(item.raw_pfd_payload is not None for item in self.vismodphasors)
        if opaque_vismodphasors:
            self.logger.add_warning("Opaque PFD VisModphasor data cannot be serialized to DGS",
                                    value=opaque_vismodphasors, device_class="VisModphasor")
        else:
            pass
        opaque_visocplots: int = sum(item.raw_pfd_payload is not None for item in self.visocplots)
        if opaque_visocplots:
            self.logger.add_warning("Opaque PFD VisOcplot data cannot be serialized to DGS",
                                    value=opaque_visocplots, device_class="VisOcplot")
        else:
            pass
        opaque_vispaths: int = sum(item.raw_pfd_payload is not None for item in self.vispaths)
        if opaque_vispaths:
            self.logger.add_warning("Opaque PFD VisPath data cannot be serialized to DGS",
                                    value=opaque_vispaths, device_class="VisPath")
        else:
            pass
        opaque_vispcompdiffplts: int = sum(item.raw_pfd_payload is not None for item in self.vispcompdiffplts)
        if opaque_vispcompdiffplts:
            self.logger.add_warning("Opaque PFD VisPcompdiffplt data cannot be serialized to DGS",
                                    value=opaque_vispcompdiffplts, device_class="VisPcompdiffplt")
        else:
            pass
        opaque_vispdcs: int = sum(item.raw_pfd_payload is not None for item in self.vispdcs)
        if opaque_vispdcs:
            self.logger.add_warning("Opaque PFD VisPdc data cannot be serialized to DGS",
                                    value=opaque_vispdcs, device_class="VisPdc")
        else:
            pass
        opaque_visplottzs: int = sum(item.raw_pfd_payload is not None for item in self.visplottzs)
        if opaque_visplottzs:
            self.logger.add_warning("Opaque PFD VisPlottz data cannot be serialized to DGS",
                                    value=opaque_visplottzs, device_class="VisPlottz")
        else:
            pass
        opaque_vissweepplots: int = sum(item.raw_pfd_payload is not None for item in self.vissweepplots)
        if opaque_vissweepplots:
            self.logger.add_warning("Opaque PFD VisSweepplot data cannot be serialized to DGS",
                                    value=opaque_vissweepplots, device_class="VisSweepplot")
        else:
            pass
        opaque_visswitchs: int = sum(item.raw_pfd_payload is not None for item in self.visswitchs)
        if opaque_visswitchs:
            self.logger.add_warning("Opaque PFD VisSwitch data cannot be serialized to DGS",
                                    value=opaque_visswitchs, device_class="VisSwitch")
        else:
            pass
        opaque_vistexts: int = sum(item.raw_pfd_payload is not None for item in self.vistexts)
        if opaque_vistexts:
            self.logger.add_warning("Opaque PFD VisText data cannot be serialized to DGS",
                                    value=opaque_vistexts, device_class="VisText")
        else:
            pass
        opaque_visvecs: int = sum(item.raw_pfd_payload is not None for item in self.visvecs)
        if opaque_visvecs:
            self.logger.add_warning("Opaque PFD VisVec data cannot be serialized to DGS",
                                    value=opaque_visvecs, device_class="VisVec")
        else:
            pass
        opaque_visvsags: int = sum(item.raw_pfd_payload is not None for item in self.visvsags)
        if opaque_visvsags:
            self.logger.add_warning("Opaque PFD VisVsag data cannot be serialized to DGS",
                                    value=opaque_visvsags, device_class="VisVsag")
        else:
            pass
        opaque_typlodweccs: int = sum(item.raw_pfd_payload is not None for item in self.typlodweccs)
        if opaque_typlodweccs:
            self.logger.add_warning("Opaque PFD TypLodwecc data cannot be serialized to DGS",
                                    value=opaque_typlodweccs, device_class="TypLodwecc")
        else:
            pass
        opaque_triconts: int = sum(item.raw_pfd_payload is not None for item in self.triconts)
        if opaque_triconts:
            self.logger.add_warning("Opaque PFD TriCont data cannot be serialized to DGS",
                                    value=opaque_triconts, device_class="TriCont")
        else:
            pass
        opaque_comboundarys: int = sum(item.raw_pfd_payload is not None for item in self.comboundarys)
        if opaque_comboundarys:
            self.logger.add_warning("Opaque PFD ComBoundary data cannot be serialized to DGS",
                                    value=opaque_comboundarys, device_class="ComBoundary")
        else:
            pass
        opaque_evttaps: int = sum(item.raw_pfd_payload is not None for item in self.evttaps)
        if opaque_evttaps:
            self.logger.add_warning("Opaque PFD EvtTap data cannot be serialized to DGS",
                                    value=opaque_evttaps, device_class="EvtTap")
        else:
            pass
        opaque_visbitmaps: int = sum(item.raw_pfd_payload is not None for item in self.visbitmaps)
        if opaque_visbitmaps:
            self.logger.add_warning("Opaque PFD VisBitmap data cannot be serialized to DGS",
                                    value=opaque_visbitmaps, device_class="VisBitmap")
        else:
            pass
        opaque_visdefcrvs: int = sum(item.raw_pfd_payload is not None for item in self.visdefcrvs)
        if opaque_visdefcrvs:
            self.logger.add_warning("Opaque PFD VisDefcrv data cannot be serialized to DGS",
                                    value=opaque_visdefcrvs, device_class="VisDefcrv")
        else:
            pass
        opaque_tritimes: int = sum(item.raw_pfd_payload is not None for item in self.tritimes)
        if opaque_tritimes:
            self.logger.add_warning("Opaque PFD TriTime data cannot be serialized to DGS",
                                    value=opaque_tritimes, device_class="TriTime")
        else:
            pass
        opaque_comrel3s: int = sum(item.raw_pfd_payload is not None for item in self.comrel3s)
        if opaque_comrel3s:
            self.logger.add_warning("Opaque PFD ComRel3 data cannot be serialized to DGS",
                                    value=opaque_comrel3s, device_class="ComRel3")
        else:
            pass
        opaque_vismeass: int = sum(item.raw_pfd_payload is not None for item in self.vismeass)
        if opaque_vismeass:
            self.logger.add_warning("Opaque PFD VisMeas data cannot be serialized to DGS",
                                    value=opaque_vismeass, device_class="VisMeas")
        else:
            pass
        opaque_visvalues: int = sum(item.raw_pfd_payload is not None for item in self.visvalues)
        if opaque_visvalues:
            self.logger.add_warning("Opaque PFD VisValue data cannot be serialized to DGS",
                                    value=opaque_visvalues, device_class="VisValue")
        else:
            pass
        opaque_visxvalues: int = sum(item.raw_pfd_payload is not None for item in self.visxvalues)
        if opaque_visxvalues:
            self.logger.add_warning("Opaque PFD VisXvalue data cannot be serialized to DGS",
                                    value=opaque_visxvalues, device_class="VisXvalue")
        else:
            pass
        opaque_visplot2s: int = sum(item.raw_pfd_payload is not None for item in self.visplot2s)
        if opaque_visplot2s:
            self.logger.add_warning("Opaque PFD VisPlot2 data cannot be serialized to DGS",
                                    value=opaque_visplot2s, device_class="VisPlot2")
        else:
            pass
        opaque_comgrps: int = sum(item.raw_pfd_payload is not None for item in self.comgrps)
        if opaque_comgrps:
            self.logger.add_warning("Opaque PFD ComGrp data cannot be serialized to DGS",
                                    value=opaque_comgrps, device_class="ComGrp")
        else:
            pass
        opaque_comheatmaps: int = sum(item.raw_pfd_payload is not None for item in self.comheatmaps)
        if opaque_comheatmaps:
            self.logger.add_warning("Opaque PFD ComHeatmap data cannot be serialized to DGS",
                                    value=opaque_comheatmaps, device_class="ComHeatmap")
        else:
            pass
        opaque_cominterfconfs: int = sum(item.raw_pfd_payload is not None for item in self.cominterfconfs)
        if opaque_cominterfconfs:
            self.logger.add_warning("Opaque PFD ComInterfconf data cannot be serialized to DGS",
                                    value=opaque_cominterfconfs, device_class="ComInterfconf")
        else:
            pass
        opaque_comloadsnapshots: int = sum(item.raw_pfd_payload is not None for item in self.comloadsnapshots)
        if opaque_comloadsnapshots:
            self.logger.add_warning("Opaque PFD ComLoadsnapshot data cannot be serialized to DGS",
                                    value=opaque_comloadsnapshots, device_class="ComLoadsnapshot")
        else:
            pass
        opaque_commodress: int = sum(item.raw_pfd_payload is not None for item in self.commodress)
        if opaque_commodress:
            self.logger.add_warning("Opaque PFD ComModres data cannot be serialized to DGS",
                                    value=opaque_commodress, device_class="ComModres")
        else:
            pass
        opaque_comsgllayouts: int = sum(item.raw_pfd_payload is not None for item in self.comsgllayouts)
        if opaque_comsgllayouts:
            self.logger.add_warning("Opaque PFD ComSgllayout data cannot be serialized to DGS",
                                    value=opaque_comsgllayouts, device_class="ComSgllayout")
        else:
            pass
        opaque_comcks: int = sum(item.raw_pfd_payload is not None for item in self.comcks)
        if opaque_comcks:
            self.logger.add_warning("Opaque PFD ComCk data cannot be serialized to DGS",
                                    value=opaque_comcks, device_class="ComCk")
        else:
            pass
        opaque_comcoordreports: int = sum(item.raw_pfd_payload is not None for item in self.comcoordreports)
        if opaque_comcoordreports:
            self.logger.add_warning("Opaque PFD ComCoordreport data cannot be serialized to DGS",
                                    value=opaque_comcoordreports, device_class="ComCoordreport")
        else:
            pass
        opaque_comfeedertools: int = sum(item.raw_pfd_payload is not None for item in self.comfeedertools)
        if opaque_comfeedertools:
            self.logger.add_warning("Opaque PFD ComFeedertool data cannot be serialized to DGS",
                                    value=opaque_comfeedertools, device_class="ComFeedertool")
        else:
            pass
        opaque_comfreqresps: int = sum(item.raw_pfd_payload is not None for item in self.comfreqresps)
        if opaque_comfreqresps:
            self.logger.add_warning("Opaque PFD ComFreqresp data cannot be serialized to DGS",
                                    value=opaque_comfreqresps, device_class="ComFreqresp")
        else:
            pass
        opaque_comprotreports: int = sum(item.raw_pfd_payload is not None for item in self.comprotreports)
        if opaque_comprotreports:
            self.logger.add_warning("Opaque PFD ComProtreport data cannot be serialized to DGS",
                                    value=opaque_comprotreports, device_class="ComProtreport")
        else:
            pass
        opaque_comshcsweeps: int = sum(item.raw_pfd_payload is not None for item in self.comshcsweeps)
        if opaque_comshcsweeps:
            self.logger.add_warning("Opaque PFD ComShcsweep data cannot be serialized to DGS",
                                    value=opaque_comshcsweeps, device_class="ComShcsweep")
        else:
            pass
        opaque_comaddlabels: int = sum(item.raw_pfd_payload is not None for item in self.comaddlabels)
        if opaque_comaddlabels:
            self.logger.add_warning("Opaque PFD ComAddlabel data cannot be serialized to DGS",
                                    value=opaque_comaddlabels, device_class="ComAddlabel")
        else:
            pass
        opaque_comaddons: int = sum(item.raw_pfd_payload is not None for item in self.comaddons)
        if opaque_comaddons:
            self.logger.add_warning("Opaque PFD ComAddon data cannot be serialized to DGS",
                                    value=opaque_comaddons, device_class="ComAddon")
        else:
            pass
        opaque_comcntreports: int = sum(item.raw_pfd_payload is not None for item in self.comcntreports)
        if opaque_comcntreports:
            self.logger.add_warning("Opaque PFD ComCntreport data cannot be serialized to DGS",
                                    value=opaque_comcntreports, device_class="ComCntreport")
        else:
            pass
        opaque_comdiffoutages: int = sum(item.raw_pfd_payload is not None for item in self.comdiffoutages)
        if opaque_comdiffoutages:
            self.logger.add_warning("Opaque PFD ComDiffoutage data cannot be serialized to DGS",
                                    value=opaque_comdiffoutages, device_class="ComDiffoutage")
        else:
            pass
        opaque_comsetevals: int = sum(item.raw_pfd_payload is not None for item in self.comsetevals)
        if opaque_comsetevals:
            self.logger.add_warning("Opaque PFD ComSeteval data cannot be serialized to DGS",
                                    value=opaque_comsetevals, device_class="ComSeteval")
        else:
            pass
        opaque_comshctraces: int = sum(item.raw_pfd_payload is not None for item in self.comshctraces)
        if opaque_comshctraces:
            self.logger.add_warning("Opaque PFD ComShctrace data cannot be serialized to DGS",
                                    value=opaque_comshctraces, device_class="ComShctrace")
        else:
            pass
        opaque_comvsags: int = sum(item.raw_pfd_payload is not None for item in self.comvsags)
        if opaque_comvsags:
            self.logger.add_warning("Opaque PFD ComVsag data cannot be serialized to DGS",
                                    value=opaque_comvsags, device_class="ComVsag")
        else:
            pass
        opaque_settransfs: int = sum(item.raw_pfd_payload is not None for item in self.settransfs)
        if opaque_settransfs:
            self.logger.add_warning("Opaque PFD SetTransf data cannot be serialized to DGS",
                                    value=opaque_settransfs, device_class="SetTransf")
        else:
            pass
        opaque_comnntrains: int = sum(item.raw_pfd_payload is not None for item in self.comnntrains)
        if opaque_comnntrains:
            self.logger.add_warning("Opaque PFD ComNntrain data cannot be serialized to DGS",
                                    value=opaque_comnntrains, device_class="ComNntrain")
        else:
            pass
        opaque_intdislms: int = sum(item.raw_pfd_payload is not None for item in self.intdislms)
        if opaque_intdislms:
            self.logger.add_warning("Opaque PFD IntDislm data cannot be serialized to DGS",
                                    value=opaque_intdislms, device_class="IntDislm")
        else:
            pass
        opaque_setchavecs: int = sum(item.raw_pfd_payload is not None for item in self.setchavecs)
        if opaque_setchavecs:
            self.logger.add_warning("Opaque PFD SetChavec data cannot be serialized to DGS",
                                    value=opaque_setchavecs, device_class="SetChavec")
        else:
            pass
        opaque_setvariables: int = sum(item.raw_pfd_payload is not None for item in self.setvariables)
        if opaque_setvariables:
            self.logger.add_warning("Opaque PFD SetVariable data cannot be serialized to DGS",
                                    value=opaque_setvariables, device_class="SetVariable")
        else:
            pass
        opaque_intssfolders: int = sum(item.raw_pfd_payload is not None for item in self.intssfolders)
        if opaque_intssfolders:
            self.logger.add_warning("Opaque PFD IntSsfolder data cannot be serialized to DGS",
                                    value=opaque_intssfolders, device_class="IntSsfolder")
        else:
            pass
        opaque_comcosims: int = sum(item.raw_pfd_payload is not None for item in self.comcosims)
        if opaque_comcosims:
            self.logger.add_warning("Opaque PFD ComCosim data cannot be serialized to DGS",
                                    value=opaque_comcosims, device_class="ComCosim")
        else:
            pass
        opaque_comcosimsetups: int = sum(item.raw_pfd_payload is not None for item in self.comcosimsetups)
        if opaque_comcosimsetups:
            self.logger.add_warning("Opaque PFD ComCosimsetup data cannot be serialized to DGS",
                                    value=opaque_comcosimsetups, device_class="ComCosimsetup")
        else:
            pass
        opaque_comidents: int = sum(item.raw_pfd_payload is not None for item in self.comidents)
        if opaque_comidents:
            self.logger.add_warning("Opaque PFD ComIdent data cannot be serialized to DGS",
                                    value=opaque_comidents, device_class="ComIdent")
        else:
            pass
        opaque_fundistests: int = sum(item.raw_pfd_payload is not None for item in self.fundistests)
        if opaque_fundistests:
            self.logger.add_warning("Opaque PFD FunDistest data cannot be serialized to DGS",
                                    value=opaque_fundistests, device_class="FunDistest")
        else:
            pass
        opaque_intcolourings: int = sum(item.raw_pfd_payload is not None for item in self.intcolourings)
        if opaque_intcolourings:
            self.logger.add_warning("Opaque PFD IntColouring data cannot be serialized to DGS",
                                    value=opaque_intcolourings, device_class="IntColouring")
        else:
            pass
        opaque_intfltcasess: int = sum(item.raw_pfd_payload is not None for item in self.intfltcasess)
        if opaque_intfltcasess:
            self.logger.add_warning("Opaque PFD IntFltcases data cannot be serialized to DGS",
                                    value=opaque_intfltcasess, device_class="IntFltcases")
        else:
            pass
        opaque_intfltgroupss: int = sum(item.raw_pfd_payload is not None for item in self.intfltgroupss)
        if opaque_intfltgroupss:
            self.logger.add_warning("Opaque PFD IntFltgroups data cannot be serialized to DGS",
                                    value=opaque_intfltgroupss, device_class="IntFltgroups")
        else:
            pass
        opaque_intmeteostats: int = sum(item.raw_pfd_payload is not None for item in self.intmeteostats)
        if opaque_intmeteostats:
            self.logger.add_warning("Opaque PFD IntMeteostat data cannot be serialized to DGS",
                                    value=opaque_intmeteostats, device_class="IntMeteostat")
        else:
            pass
        opaque_intopts: int = sum(item.raw_pfd_payload is not None for item in self.intopts)
        if opaque_intopts:
            self.logger.add_warning("Opaque PFD IntOpt data cannot be serialized to DGS",
                                    value=opaque_intopts, device_class="IntOpt")
        else:
            pass
        opaque_intscaless: int = sum(item.raw_pfd_payload is not None for item in self.intscaless)
        if opaque_intscaless:
            self.logger.add_warning("Opaque PFD IntScales data cannot be serialized to DGS",
                                    value=opaque_intscaless, device_class="IntScales")
        else:
            pass
        opaque_intstyles: int = sum(item.raw_pfd_payload is not None for item in self.intstyles)
        if opaque_intstyles:
            self.logger.add_warning("Opaque PFD IntStyle data cannot be serialized to DGS",
                                    value=opaque_intstyles, device_class="IntStyle")
        else:
            pass
        opaque_intunits: int = sum(item.raw_pfd_payload is not None for item in self.intunits)
        if opaque_intunits:
            self.logger.add_warning("Opaque PFD IntUnit data cannot be serialized to DGS",
                                    value=opaque_intunits, device_class="IntUnit")
        else:
            pass
        opaque_setfoldforms: int = sum(item.raw_pfd_payload is not None for item in self.setfoldforms)
        if opaque_setfoldforms:
            self.logger.add_warning("Opaque PFD SetFoldform data cannot be serialized to DGS",
                                    value=opaque_setfoldforms, device_class="SetFoldform")
        else:
            pass
        opaque_setfoldpages: int = sum(item.raw_pfd_payload is not None for item in self.setfoldpages)
        if opaque_setfoldpages:
            self.logger.add_warning("Opaque PFD SetFoldpage data cannot be serialized to DGS",
                                    value=opaque_setfoldpages, device_class="SetFoldpage")
        else:
            pass
        opaque_setsymbolss: int = sum(item.raw_pfd_payload is not None for item in self.setsymbolss)
        if opaque_setsymbolss:
            self.logger.add_warning("Opaque PFD SetSymbols data cannot be serialized to DGS",
                                    value=opaque_setsymbolss, device_class="SetSymbols")
        else:
            pass
        opaque_intbbones: int = sum(item.raw_pfd_payload is not None for item in self.intbbones)
        if opaque_intbbones:
            self.logger.add_warning("Opaque PFD IntBbone data cannot be serialized to DGS",
                                    value=opaque_intbbones, device_class="IntBbone")
        else:
            pass
        opaque_intcablays: int = sum(item.raw_pfd_payload is not None for item in self.intcablays)
        if opaque_intcablays:
            self.logger.add_warning("Opaque PFD IntCablay data cannot be serialized to DGS",
                                    value=opaque_intcablays, device_class="IntCablay")
        else:
            pass
        opaque_intdependencys: int = sum(item.raw_pfd_payload is not None for item in self.intdependencys)
        if opaque_intdependencys:
            self.logger.add_warning("Opaque PFD IntDependency data cannot be serialized to DGS",
                                    value=opaque_intdependencys, device_class="IntDependency")
        else:
            pass
        opaque_intevtqdss: int = sum(item.raw_pfd_payload is not None for item in self.intevtqdss)
        if opaque_intevtqdss:
            self.logger.add_warning("Opaque PFD IntEvtqds data cannot be serialized to DGS",
                                    value=opaque_intevtqdss, device_class="IntEvtqds")
        else:
            pass
        opaque_intrasfolders: int = sum(item.raw_pfd_payload is not None for item in self.intrasfolders)
        if opaque_intrasfolders:
            self.logger.add_warning("Opaque PFD IntRasfolder data cannot be serialized to DGS",
                                    value=opaque_intrasfolders, device_class="IntRasfolder")
        else:
            pass
        opaque_intrasgroupss: int = sum(item.raw_pfd_payload is not None for item in self.intrasgroupss)
        if opaque_intrasgroupss:
            self.logger.add_warning("Opaque PFD IntRasgroups data cannot be serialized to DGS",
                                    value=opaque_intrasgroupss, device_class="IntRasgroups")
        else:
            pass
        opaque_setviewbookmarks: int = sum(item.raw_pfd_payload is not None for item in self.setviewbookmarks)
        if opaque_setviewbookmarks:
            self.logger.add_warning("Opaque PFD SetViewbookmark data cannot be serialized to DGS",
                                    value=opaque_setviewbookmarks, device_class="SetViewbookmark")
        else:
            pass
        opaque_intfiltsets: int = sum(item.raw_pfd_payload is not None for item in self.intfiltsets)
        if opaque_intfiltsets:
            self.logger.add_warning("Opaque PFD IntFiltset data cannot be serialized to DGS",
                                    value=opaque_intfiltsets, device_class="IntFiltset")
        else:
            pass
        opaque_intplotstyless: int = sum(item.raw_pfd_payload is not None for item in self.intplotstyless)
        if opaque_intplotstyless:
            self.logger.add_warning("Opaque PFD IntPlotstyles data cannot be serialized to DGS",
                                    value=opaque_intplotstyless, device_class="IntPlotstyles")
        else:
            pass
        opaque_setscenarios: int = sum(item.raw_pfd_payload is not None for item in self.setscenarios)
        if opaque_setscenarios:
            self.logger.add_warning("Opaque PFD SetScenario data cannot be serialized to DGS",
                                    value=opaque_setscenarios, device_class="SetScenario")
        else:
            pass
        opaque_typflickers: int = sum(item.raw_pfd_payload is not None for item in self.typflickers)
        if opaque_typflickers:
            self.logger.add_warning("Opaque PFD TypFlicker data cannot be serialized to DGS",
                                    value=opaque_typflickers, device_class="TypFlicker")
        else:
            pass
        opaque_typfrls: int = sum(item.raw_pfd_payload is not None for item in self.typfrls)
        if opaque_typfrls:
            self.logger.add_warning("Opaque PFD TypFrl data cannot be serialized to DGS",
                                    value=opaque_typfrls, device_class="TypFrl")
        else:
            pass
        opaque_setdataexts: int = sum(item.raw_pfd_payload is not None or bool(item.currentClassManager)
                                      for item in self.setdataexts)
        if opaque_setdataexts:
            self.logger.add_warning("PFD external-data class-manager bytes cannot be serialized to DGS",
                                    value=opaque_setdataexts, device_class="SetDataext")
        else:
            pass
        opaque_inttriggers: int = sum(item.raw_pfd_payload is not None for item in self.inttriggers)
        if opaque_inttriggers:
            self.logger.add_warning("Opaque PFD IntTrigger data cannot be serialized to DGS",
                                    value=opaque_inttriggers, device_class="IntTrigger")
        else:
            pass
        opaque_setvilytpages: int = sum(item.raw_pfd_payload is not None for item in self.setvilytpages)
        if opaque_setvilytpages:
            self.logger.add_warning("Opaque PFD SetVilytpage data cannot be serialized to DGS",
                                    value=opaque_setvilytpages, device_class="SetVilytpage")
        else:
            pass
        opaque_intfonts: int = sum(item.raw_pfd_payload is not None for item in self.intfonts)
        if opaque_intfonts:
            self.logger.add_warning("Opaque PFD IntFont data cannot be serialized to DGS",
                                    value=opaque_intfonts, device_class="IntFont")
        else:
            pass
        opaque_intcolpalettes: int = sum(item.raw_pfd_payload is not None for item in self.intcolpalettes)
        if opaque_intcolpalettes:
            self.logger.add_warning("Opaque PFD IntColpalette data cannot be serialized to DGS",
                                    value=opaque_intcolpalettes, device_class="IntColpalette")
        else:
            pass
        opaque_elmcompares: int = sum(item.raw_pfd_payload is not None for item in self.elmcompares)
        if opaque_elmcompares:
            self.logger.add_warning("Opaque PFD ElmCompare data cannot be serialized to DGS",
                                    value=opaque_elmcompares, device_class="ElmCompare")
        else:
            pass
        opaque_intdvars: int = sum(item.raw_pfd_payload is not None for item in self.intdvars)
        if opaque_intdvars:
            self.logger.add_warning("Opaque PFD IntDvar data cannot be serialized to DGS",
                                    value=opaque_intdvars, device_class="IntDvar")
        else:
            pass
        opaque_elmfrls: int = sum(item.raw_pfd_payload is not None for item in self.elmfrls)
        if opaque_elmfrls:
            self.logger.add_warning("Opaque PFD ElmFrl data cannot be serialized to DGS",
                                    value=opaque_elmfrls, device_class="ElmFrl")
        else:
            pass
        opaque_elmfiles: int = sum(item.raw_pfd_payload is not None for item in self.elmfiles)
        if opaque_elmfiles:
            self.logger.add_warning("Opaque PFD ElmFile data cannot be serialized to DGS",
                                    value=opaque_elmfiles, device_class="ElmFile")
        else:
            pass
        opaque_comprjdiffs: int = sum(item.raw_pfd_payload is not None for item in self.comprjdiffs)
        if opaque_comprjdiffs:
            self.logger.add_warning("Opaque PFD ComPrjdiff data cannot be serialized to DGS",
                                    value=opaque_comprjdiffs, device_class="ComPrjdiff")
        else:
            pass
        opaque_comdsl2mods: int = sum(item.raw_pfd_payload is not None for item in self.comdsl2mods)
        if opaque_comdsl2mods:
            self.logger.add_warning("Opaque PFD ComDsl2mod data cannot be serialized to DGS",
                                    value=opaque_comdsl2mods, device_class="ComDsl2mod")
        else:
            pass
        opaque_setprjs: int = sum(item.raw_pfd_payload is not None for item in self.setprjs)
        if opaque_setprjs:
            self.logger.add_warning("Opaque PFD SetPrj data cannot be serialized to DGS",
                                    value=opaque_setprjs, device_class="SetPrj")
        else:
            pass
        opaque_typasms: int = sum(item.raw_pfd_payload is not None for item in self.typasms)
        if opaque_typasms:
            self.logger.add_warning("Opaque PFD TypAsm data cannot be serialized to DGS",
                                    value=opaque_typasms, device_class="TypAsm")
        else:
            pass
        opaque_elmshntctrls: int = sum(item.raw_pfd_payload is not None for item in self.elmshntctrls)
        if opaque_elmshntctrls:
            self.logger.add_warning("Opaque PFD ElmShntctrl data cannot be serialized to DGS",
                                    value=opaque_elmshntctrls, device_class="ElmShntctrl")
        else:
            pass
        opaque_settabgroups: int = sum(item.raw_pfd_payload is not None for item in self.settabgroups)
        if opaque_settabgroups:
            self.logger.add_warning("Opaque PFD SetTabgroup data cannot be serialized to DGS",
                                    value=opaque_settabgroups, device_class="SetTabgroup")
        else:
            pass
        opaque_setdesktops: int = sum(item.raw_pfd_payload is not None for item in self.setdesktops)
        if opaque_setdesktops:
            self.logger.add_warning("Opaque PFD SetDesktop data cannot be serialized to DGS",
                                    value=opaque_setdesktops, device_class="SetDesktop")
        else:
            pass
        opaque_comdocus: int = sum(item.raw_pfd_payload is not None for item in self.comdocus)
        if opaque_comdocus:
            self.logger.add_warning("Opaque PFD ComDocu data cannot be serialized to DGS",
                                    value=opaque_comdocus, device_class="ComDocu")
        else:
            pass
        opaque_comdiffs: int = sum(item.raw_pfd_payload is not None for item in self.comdiffs)
        if opaque_comdiffs:
            self.logger.add_warning("Opaque PFD ComDiff data cannot be serialized to DGS",
                                    value=opaque_comdiffs, device_class="ComDiff")
        else:
            pass
        opaque_comstepress: int = sum(item.raw_pfd_payload is not None for item in self.comstepress)
        if opaque_comstepress:
            self.logger.add_warning("Opaque PFD ComStepres data cannot be serialized to DGS",
                                    value=opaque_comstepress, device_class="ComStepres")
        else:
            pass
        opaque_comnews: int = sum(item.raw_pfd_payload is not None for item in self.comnews)
        if opaque_comnews:
            self.logger.add_warning("Opaque PFD ComNew data cannot be serialized to DGS",
                                    value=opaque_comnews, device_class="ComNew")
        else:
            pass
        opaque_comresets: int = sum(item.raw_pfd_payload is not None for item in self.comresets)
        if opaque_comresets:
            self.logger.add_warning("Opaque PFD ComReset data cannot be serialized to DGS",
                                    value=opaque_comresets, device_class="ComReset")
        else:
            pass
        opaque_settimes: int = sum(item.raw_pfd_payload is not None for item in self.settimes)
        if opaque_settimes:
            self.logger.add_warning("Opaque PFD SetTime data cannot be serialized to DGS",
                                    value=opaque_settimes, device_class="SetTime")
        else:
            pass
        opaque_exports: int = sum(item.raw_pfd_payload is not None for item in self.comexports)
        if opaque_exports:
            self.logger.add_warning("Opaque PFD export-command data cannot be serialized to DGS",
                                    value=opaque_exports, device_class="ComExport")
        else:
            pass
        opaque_reports: int = sum(item.raw_pfd_payload is not None for item in self.comreports)
        if opaque_reports:
            self.logger.add_warning("Opaque PFD report data cannot be serialized to DGS",
                                    value=opaque_reports, device_class="ComReport")
        else:
            pass
        opaque_result_exports: int = sum(item.raw_pfd_payload is not None for item in self.comress)
        if opaque_result_exports:
            self.logger.add_warning("Opaque PFD result-export data cannot be serialized to DGS",
                                    value=opaque_result_exports, device_class="ComRes")
        else:
            pass
        opaque_intprjs: int = sum(item.raw_pfd_payload is not None for item in self.intprjs)
        if opaque_intprjs:
            self.logger.add_warning("Opaque PFD IntPrj data cannot be serialized to DGS",
                                    value=opaque_intprjs, device_class="IntPrj")
        else:
            pass
        opaque_intscenarios: int = sum(item.raw_pfd_payload is not None for item in self.intscenarios)
        if opaque_intscenarios:
            self.logger.add_warning("Opaque PFD IntScenario data cannot be serialized to DGS",
                                    value=opaque_intscenarios, device_class="IntScenario")
        else:
            pass
        legacy_dynamic_count: int = (len(self.elmpco__4s) + len(self.elmpco__17s)
                                     + len(self.elmpmu__6s) + len(self.elmvco__1s) + len(self.elmpco__2s)
                                     + len(self.elmpmu__1s) + len(self.elmpmu__17s))
        if legacy_dynamic_count:
            self.logger.add_warning("Legacy dynamic-model subtype DGS export has not been verified in PowerFactory",
                                    value=legacy_dynamic_count)
        else:
            pass
        opaque_study_cases: int = sum(item.raw_pfd_payload is not None for item in self.intcases)
        if opaque_study_cases:
            self.logger.add_warning("Opaque PFD study-case data cannot be serialized to DGS",
                                    value=opaque_study_cases, device_class="IntCase")
        else:
            pass
        opaque_elmpco__17s: int = sum(item.raw_pfd_payload is not None for item in self.elmpco__17s)
        if opaque_elmpco__17s:
            self.logger.add_warning("Opaque PFD ElmPco__17 data cannot be serialized to DGS",
                                    value=opaque_elmpco__17s, device_class="ElmPco__17")
        else:
            pass
        opaque_elmpco__4s: int = sum(item.raw_pfd_payload is not None for item in self.elmpco__4s)
        if opaque_elmpco__4s:
            self.logger.add_warning("Opaque PFD ElmPco__4 data cannot be serialized to DGS",
                                    value=opaque_elmpco__4s, device_class="ElmPco__4")
        else:
            pass
        opaque_elmpmu__6s: int = sum(item.raw_pfd_payload is not None for item in self.elmpmu__6s)
        if opaque_elmpmu__6s:
            self.logger.add_warning("Opaque PFD ElmPmu__6 data cannot be serialized to DGS",
                                    value=opaque_elmpmu__6s, device_class="ElmPmu__6")
        else:
            pass
        opaque_elmvco__1s: int = sum(item.raw_pfd_payload is not None for item in self.elmvco__1s)
        if opaque_elmvco__1s:
            self.logger.add_warning("Opaque PFD ElmVco__1 data cannot be serialized to DGS",
                                    value=opaque_elmvco__1s, device_class="ElmVco__1")
        else:
            pass
        opaque_elmpco__2s: int = sum(item.raw_pfd_payload is not None for item in self.elmpco__2s)
        if opaque_elmpco__2s:
            self.logger.add_warning("Opaque PFD ElmPco__2 data cannot be serialized to DGS",
                                    value=opaque_elmpco__2s, device_class="ElmPco__2")
        else:
            pass
        opaque_elmpmu__1s: int = sum(item.raw_pfd_payload is not None for item in self.elmpmu__1s)
        if opaque_elmpmu__1s:
            self.logger.add_warning("Opaque PFD ElmPmu__1 data cannot be serialized to DGS",
                                    value=opaque_elmpmu__1s, device_class="ElmPmu__1")
        else:
            pass
        opaque_elmpmu__17s: int = sum(item.raw_pfd_payload is not None for item in self.elmpmu__17s)
        if opaque_elmpmu__17s:
            self.logger.add_warning("Opaque PFD ElmPmu__17 data cannot be serialized to DGS",
                                    value=opaque_elmpmu__17s, device_class="ElmPmu__17")
        else:
            pass
        opaque_elmdcus: int = sum(item.raw_pfd_payload is not None for item in self.elmdcus)
        if opaque_elmdcus:
            self.logger.add_warning("Opaque PFD ElmDcu data cannot be serialized to DGS",
                                    value=opaque_elmdcus, device_class="ElmDcu")
        else:
            pass
        opaque_elmrecs: int = sum(item.raw_pfd_payload is not None for item in self.elmrecs)
        if opaque_elmrecs:
            self.logger.add_warning("Opaque PFD ElmRec data cannot be serialized to DGS",
                                    value=opaque_elmrecs, device_class="ElmRec")
        else:
            pass
        opaque_typrecs: int = sum(item.raw_pfd_payload is not None for item in self.typrecs)
        if opaque_typrecs:
            self.logger.add_warning("Opaque PFD TypRec data cannot be serialized to DGS",
                                    value=opaque_typrecs, device_class="TypRec")
        else:
            pass
        opaque_relfdetalsts: int = sum(item.raw_pfd_payload is not None for item in self.relfdetalsts)
        if opaque_relfdetalsts:
            self.logger.add_warning("Opaque PFD RelFdetalst data cannot be serialized to DGS",
                                    value=opaque_relfdetalsts, device_class="RelFdetalst")
        else:
            pass
        opaque_typfdetalsts: int = sum(item.raw_pfd_payload is not None for item in self.typfdetalsts)
        if opaque_typfdetalsts:
            self.logger.add_warning("Opaque PFD TypFdetalst data cannot be serialized to DGS",
                                    value=opaque_typfdetalsts, device_class="TypFdetalst")
        else:
            pass
        opaque_relfdetaegalsts: int = sum(item.raw_pfd_payload is not None for item in self.relfdetaegalsts)
        if opaque_relfdetaegalsts:
            self.logger.add_warning("Opaque PFD RelFdetaegalst data cannot be serialized to DGS",
                                    value=opaque_relfdetaegalsts, device_class="RelFdetaegalst")
        else:
            pass
        opaque_settriggers: int = sum(item.raw_pfd_payload is not None for item in self.settriggers)
        if opaque_settriggers:
            self.logger.add_warning("Opaque PFD SetTrigger data cannot be serialized to DGS",
                                    value=opaque_settriggers, device_class="SetTrigger")
        else:
            pass
        opaque_typfdetaegalsts: int = sum(item.raw_pfd_payload is not None for item in self.typfdetaegalsts)
        if opaque_typfdetaegalsts:
            self.logger.add_warning("Opaque PFD TypFdetaegalst data cannot be serialized to DGS",
                                    value=opaque_typfdetaegalsts, device_class="TypFdetaegalst")
        else:
            pass
        opaque_chascalars: int = sum(item.raw_pfd_payload is not None for item in self.chascalars)
        if opaque_chascalars:
            self.logger.add_warning("Opaque PFD ChaScalar data cannot be serialized to DGS",
                                    value=opaque_chascalars, device_class="ChaScalar")
        else:
            pass
        opaque_intfaultgrps: int = sum(item.raw_pfd_payload is not None for item in self.intfaultgrps)
        if opaque_intfaultgrps:
            self.logger.add_warning("Opaque PFD IntFaultgrp data cannot be serialized to DGS",
                                    value=opaque_intfaultgrps, device_class="IntFaultgrp")
        else:
            pass
        opaque_typlodinds: int = sum(item.raw_pfd_payload is not None for item in self.typlodinds)
        if opaque_typlodinds:
            self.logger.add_warning("Opaque PFD TypLodind data cannot be serialized to DGS",
                                    value=opaque_typlodinds, device_class="TypLodind")
        else:
            pass
        opaque_secondary: int = sum(item.raw_pfd_payload is not None for item in self.elmsecctrls)
        if opaque_secondary:
            self.logger.add_warning("Opaque PFD secondary-controller data cannot be serialized to DGS",
                                    value=opaque_secondary, device_class="ElmSecctrl")
        else:
            pass
        opaque_legends: int = sum(item.raw_pfd_payload is not None for item in self.vislegends)
        if opaque_legends:
            self.logger.add_warning("Opaque PFD legend data cannot be serialized to DGS",
                                    value=opaque_legends, device_class="VisLegend")
        else:
            pass
        opaque_buttons: int = sum(button.raw_pfd_payload is not None for button in self.visbuttons)
        if opaque_buttons:
            self.logger.add_warning("Opaque PFD button data cannot be serialized to DGS",
                                    value=opaque_buttons, device_class="VisButton")
        else:
            pass
        opaque_folders: int = sum(folder.raw_pfd_payload is not None for folder in self.intprjfolders)
        if opaque_folders:
            self.logger.add_warning("Opaque PFD project folder data cannot be serialized to DGS",
                                    value=opaque_folders, device_class="IntPrjfolder")
        else:
            pass
        pfd_pv_count: int = sum(pv.raw_pfd_payload is not None for pv in self.elmpvsyss)
        if pfd_pv_count:
            self.logger.add_warning("Some photovoltaic PFD source fields are not written to DGS",
                                    value=pfd_pv_count, device_class="ElmPvsys")
        else:
            pass

        with path2.open("w", encoding="utf-8") as f:

            comment = "*" * 80 + "\n"
            comment += "* Created with VeraGrid\n"
            comment += "*" * 80 + "\n"
            f.write(comment + "\n")

            for cls in self._ELEMENT_CLASSES:
                objects: List[DGSElement] = self._CLASS_TO_LIST[cls]

                if len(objects) > 0:
                    output_properties: List[DgsProperty] = list()
                    extra_headers: List[str] = list()
                    vector_widths: List[int] = list()
                    matrix_rows: int = 0
                    matrix_columns: int = 0
                    rating_matrix_sizes: List[Tuple[int, int]] = list()
                    prop: DgsProperty
                    for prop in cls.properties_list:
                        omit_legacy_resistance: bool = (
                                cls is ElmSind
                                and not elm_sind_resistance_declared
                                and prop.name == "s:Rin"
                        )
                        omit_cable_array: bool = (cls is TypCabsys and prop.name.split(':', 1)[0]
                                                  in ("pcab_c", "nphas", "xy_c", "dInom"))
                        omit_tower_array: bool = (cls is TypTow and prop.name.split(':', 1)[0] in
                                                  ("pcond_e", "pcond_c", "nphas", "ktrto", "xy_e", "xy_c",
                                                   "R_c0", "X_c0", "R_c1", "X_c1", "B_c0", "B_c1", "G_c0", "G_c1"))
                        omit_graphic_attributes: bool = cls is IntGrf and prop.name.split(':', 1)[0] == "sAttr"
                        omit_characteristic_vector: bool = cls is ChaVec and prop.name.split(':', 1)[0] == "vector"
                        omit_instrument_taps: bool = cls in (TypCt, TypVt) and prop.name.split(':', 1)[0] in ("primtaps", "sectaps")
                        if omit_legacy_resistance or omit_cable_array or omit_tower_array or omit_graphic_attributes or omit_characteristic_vector or omit_instrument_taps:
                            pass
                        else:
                            output_properties.append(prop)

                    # Variable-width protection settings share one table header.
                    if cls in (TypCt, TypVt):
                        instrument_tap_widths: List[int] = list()
                        for name in (("primtaps", "sectaps") if cls is TypCt else ("primtaps",)):
                            width = max((len(item.primtaps if name == "primtaps" else item.sectaps)
                                         for item in objects), default=0)
                            instrument_tap_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is ChaVec:
                        characteristic_width: int = max((max(len(item.vector), min(item.vector_SIZEROW, 3))
                                                         for item in self.chavecs), default=0)
                        extra_headers.append("vector:SIZEROW(i)")
                        for index in range(characteristic_width):
                            extra_headers.append(f"vector:{index}(r)")
                    elif cls is IntGrf:
                        graphic_attribute_width: int = max((max(len(graphic.sAttr), min(graphic.sAttr_SIZEROW, 3))
                                                            for graphic in self.intgrfs), default=0)
                        extra_headers.append("sAttr:SIZEROW(i)")
                        for index in range(graphic_attribute_width):
                            extra_headers.append(f"sAttr:{index}(a)")
                    elif cls is RelLslogic:
                        for name in ("shed", "Tbreak", "iout", "pLoad"):
                            width: int = 0
                            for protection in self.rellslogics:
                                if name == "shed":
                                    width = max(width, len(protection.shed))
                                elif name == "Tbreak":
                                    width = max(width, len(protection.Tbreak))
                                elif name == "iout":
                                    width = max(width, len(protection.iout))
                                else:
                                    width = max(width, len(protection.pLoad))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            column_type: str = "p" if name == "pLoad" else "r"
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({column_type})")
                    elif cls is RelLogic:
                        for name in ("iout", "pSwitch"):
                            width = 0
                            for protection_logic in self.rellogics:
                                if name == "iout":
                                    width = max(width, len(protection_logic.iout))
                                else:
                                    width = max(width, len(protection_logic.pSwitch))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            column_type = "p" if name == "pSwitch" else "r"
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({column_type})")
                    elif cls is RelLogdip:
                        for name in ("iout", "pSwitch"):
                            width = 0
                            for logic in self.rellogdips:
                                if name == "iout":
                                    width = max(width, len(logic.iout))
                                else:
                                    width = max(width, len(logic.pSwitch))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            column_type = "r" if name == "iout" else "p"
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({column_type})")
                        for name in ("sTripsig", "sLogic"):
                            width = 0
                            for logic in self.rellogdips:
                                value = logic.sTripsig if name == "sTripsig" else logic.sLogic
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is TypLogdip:
                        for name in ("sInput", "sOutput", "sOutTrip", "sDefLogic"):
                            width = 0
                            for logic_type in self.typlogdips:
                                if name == "sInput":
                                    value = logic_type.sInput
                                elif name == "sOutput":
                                    value = logic_type.sOutput
                                elif name == "sOutTrip":
                                    value = logic_type.sOutTrip
                                else:
                                    value = logic_type.sDefLogic
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is TypChar:
                        for name in ("pcharac", "prcharac"):
                            width = 0
                            for characteristic_type in self.typchars:
                                if name == "pcharac":
                                    width = max(width, len(characteristic_type.pcharac))
                                else:
                                    width = max(width, len(characteristic_type.prcharac))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(p)")
                    elif cls is TypToc:
                        for name in ("pcharac", "prcharac"):
                            width = 0
                            for overcurrent_type in self.typtocs:
                                if name == "pcharac":
                                    width = max(width, len(overcurrent_type.pcharac))
                                else:
                                    width = max(width, len(overcurrent_type.prcharac))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(p)")
                    elif cls is SetLevelvis:
                        for name in ("rPrioCols", "rPrioScals"):
                            width = 0
                            for visibility in self.setlevelvis_settings:
                                if name == "rPrioCols":
                                    width = max(width, len(visibility.rPrioCols))
                                else:
                                    width = max(width, len(visibility.rPrioScals))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is IntGrflayer:
                        for name in ("loadGenPrioColsR", "loadGenPrioScalsR"):
                            width = 0
                            for layer in self.intgrflayers:
                                if name == "loadGenPrioColsR":
                                    width = max(width, len(layer.loadGenPrioColsR))
                                else:
                                    width = max(width, len(layer.loadGenPrioScalsR))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls in (VisTitle, VisButton, VisLegend):
                        for index in range(4):
                            extra_headers.append(f"Position:{index}(r)")
                    elif cls is SetTitm:
                        width = max((len(settings.tit_bmp.split("\n")) if settings.tit_bmp else 0
                                     for settings in self.settitms), default=0)
                        vector_widths.append(width)
                        extra_headers.append("tit_bmp:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"tit_bmp:{index}(a)")
                    elif cls is IntScheme:
                        for name in ("desc", "sRepres"):
                            width = 0
                            for scheme in self.intschemes:
                                value = scheme.desc if name == "desc" else scheme.sRepres
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is IntSym:
                        for vector_index, name in enumerate(("rX", "rY")):
                            width = max((len((symbol.rX, symbol.rY)[vector_index]) for symbol in self.intsyms), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        width = max((len(symbol.sGeos.split("\n")) if symbol.sGeos else 0
                                     for symbol in self.intsyms), default=0)
                        vector_widths.append(width)
                        extra_headers.append("sGeos:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"sGeos:{index}(a)")
                    elif cls is IntPrjfolder:
                        width = max((len(folder.desc.split("\n")) if folder.desc else 0
                                     for folder in self.intprjfolders), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                    elif cls is IntSstage:
                        width = max((len(stage.desc.split("\n")) if stage.desc else 0
                                     for stage in self.intsstages), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                    elif cls is IntEvt:
                        width = max((len(folder.desc.split("\n")) if folder.desc else 0
                                     for folder in self.intevts), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                    elif cls is ComDpl:
                        dpl_text_names: Tuple[str, ...] = ("typemetadata_version", "typemetadata_key", "typemetadata_changeLog",
                                                            "xDesc", "xScript", "xNotes")
                        dpl_array_names: Tuple[str, ...] = ("obj_name", "obj_desc", "IntType",
                                                             "IntName", "IntExpr", "IntUnit",
                                                             "IntDesc", "IntResType", "IntResName",
                                                             "IntResExpr", "IntResDynModPar", "IntResUnit",
                                                             "IntResDesc")
                        dpl_text_widths: List[int] = [0] * len(dpl_text_names)
                        dpl_array_widths: List[int] = [0] * len(dpl_array_names)
                        dpl_ref_width: int = 0
                        for script in self.comdpls:
                            for index, value in enumerate((script.typemetadata_version, script.typemetadata_key, script.typemetadata_changeLog,
                                                           script.xDesc, script.xScript, script.xNotes)):
                                dpl_text_widths[index] = max(dpl_text_widths[index], len(value.split("\n")) if value else 0)
                            for index, vector in enumerate((script.obj_name, script.obj_desc, script.IntType,
                                                            script.IntName, script.IntExpr, script.IntUnit,
                                                            script.IntDesc, script.IntResType, script.IntResName,
                                                            script.IntResExpr, script.IntResDynModPar, script.IntResUnit,
                                                            script.IntResDesc)):
                                dpl_array_widths[index] = max(dpl_array_widths[index], len(vector))
                            dpl_ref_width = max(dpl_ref_width, len(script.obj_id))
                        for name, width in zip(dpl_text_names, dpl_text_widths):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        for name, width in zip(dpl_array_names, dpl_array_widths):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        vector_widths.append(dpl_ref_width)
                        extra_headers.append("obj_id:SIZEROW(i)")
                        for index in range(dpl_ref_width):
                            extra_headers.append(f"obj_id:{index}(p)")
                    elif cls is ComPython:
                        python_text_names: Tuple[str, ...] = ("typemetadata_version", "typemetadata_key", "typemetadata_changeLog",
                                                               "xScript", "xDesc", "xNotes")
                        python_array_names: Tuple[str, ...] = ("IntType", "IntName", "IntExpr", "IntUnit", "IntDesc",
                                                                "obj_name", "obj_desc", "IntResType", "IntResName",
                                                                "IntResExpr", "IntResUnit", "IntResDesc")
                        python_widths: List[int] = [0] * 19
                        for script in self.compythons:
                            for index, value in enumerate((script.typemetadata_version, script.typemetadata_key,
                                                           script.typemetadata_changeLog, script.xScript, script.xDesc, script.xNotes)):
                                python_widths[index] = max(python_widths[index], len(value.split("\n")) if value else 0)
                            for index, vector in enumerate((script.IntType, script.IntName, script.IntExpr, script.IntUnit,
                                                            script.IntDesc, script.obj_name, script.obj_desc, script.IntResType,
                                                            script.IntResName, script.IntResExpr, script.IntResUnit, script.IntResDesc), 6):
                                python_widths[index] = max(python_widths[index], len(vector))
                            python_widths[18] = max(python_widths[18], len(script.obj_id))
                        for names, code in ((python_text_names, "a"), (python_array_names, "a"), (("obj_id",), "p")):
                            for name in names:
                                width = python_widths[len(vector_widths)]
                                vector_widths.append(width)
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for index in range(width):
                                    extra_headers.append(f"{name}:{index}({code})")
                    elif cls is IntFormsel:
                        text_names: Tuple[str, ...] = ("otar_bas_s", "otar_ldf_s", "otar_ldf_r", "otar_shc_s",
                                                       "otar_shc_r", "otar_pro_s", "otar_pro_r", "otar_hrm_s",
                                                       "otar_hrm_r", "otar_rms_s", "otar_rms_r", "otar_emt_r",
                                                       "otar_opf_s", "otar_opf_r", "otar_shcf_s", "otar_shcf_r",
                                                       "otar_rel_s", "otar_sans_s", "otar_sans_r", "otar_s613_s")
                        form_names: Tuple[str, ...] = ("form_bas_s", "form_ldf_s", "form_ldf_r", "form_shc_s",
                                                       "form_shc_r", "form_pro_s", "form_pro_r", "form_hrm_s",
                                                       "form_hrm_r", "form_rms_s", "form_rms_r", "form_emt_r",
                                                       "form_opf_s", "form_opf_r", "form_shcf_s", "form_shcf_r",
                                                       "all_forms", "brc_forms", "nod_forms", "form_this",
                                                       "form_rel_s", "form_sans_s", "form_sans_r", "form_s613_s")
                        text_widths: List[int] = [0] * len(text_names)
                        form_widths: List[int] = [0] * len(form_names)
                        for selection in self.intformsels:
                            for index, value in enumerate((selection.otar_bas_s, selection.otar_ldf_s, selection.otar_ldf_r,
                                                           selection.otar_shc_s, selection.otar_shc_r, selection.otar_pro_s,
                                                           selection.otar_pro_r, selection.otar_hrm_s, selection.otar_hrm_r,
                                                           selection.otar_rms_s, selection.otar_rms_r, selection.otar_emt_r,
                                                           selection.otar_opf_s, selection.otar_opf_r, selection.otar_shcf_s,
                                                           selection.otar_shcf_r, selection.otar_rel_s, selection.otar_sans_s,
                                                           selection.otar_sans_r, selection.otar_s613_s)):
                                text_widths[index] = max(text_widths[index], len(value.split("\n")) if value else 0)
                            for index, vector in enumerate((selection.form_bas_s, selection.form_ldf_s, selection.form_ldf_r,
                                                            selection.form_shc_s, selection.form_shc_r, selection.form_pro_s,
                                                            selection.form_pro_r, selection.form_hrm_s, selection.form_hrm_r,
                                                            selection.form_rms_s, selection.form_rms_r, selection.form_emt_r,
                                                            selection.form_opf_s, selection.form_opf_r, selection.form_shcf_s,
                                                            selection.form_shcf_r, selection.all_forms, selection.brc_forms,
                                                            selection.nod_forms, selection.form_this, selection.form_rel_s,
                                                            selection.form_sans_s, selection.form_sans_r, selection.form_s613_s)):
                                form_widths[index] = max(form_widths[index], len(vector))
                        for name, width in zip(text_names, text_widths):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        for name, width in zip(form_names, form_widths):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(p)")
                    elif cls is IntForm:
                        width = max((len(form.lstr.split("\n")) if form.lstr else 0
                                     for form in self.intforms), default=0)
                        vector_widths.append(width)
                        extra_headers.append("lstr:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"lstr:{index}(a)")
                    elif cls is IntMon:
                        width = max((len(monitor.vars) for monitor in self.intmons), default=0)
                        vector_widths.append(width)
                        extra_headers.append("vars:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"vars:{index}(a)")
                    elif cls is TypRelay:
                        for name in ("pblk", "ptyp"):
                            width = 0
                            for relay_type in self.typrelays:
                                if name == "pblk":
                                    width = max(width, len(relay_type.pblk))
                                else:
                                    width = max(width, len(relay_type.ptyp))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(p)")
                        for name in ("typemetadata_version", "typemetadata_key", "typemetadata_changeLog",
                                     "sCopyright", "desc"):
                            width = 0
                            for relay_type in self.typrelays:
                                if name == "typemetadata_version":
                                    value = relay_type.typemetadata_version
                                elif name == "typemetadata_key":
                                    value = relay_type.typemetadata_key
                                elif name == "typemetadata_changeLog":
                                    value = relay_type.typemetadata_changeLog
                                elif name == "sCopyright":
                                    value = relay_type.sCopyright
                                else:
                                    value = relay_type.desc
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is ElmPvsys:
                        for vector_index, name in enumerate(ElmPvsys.numeric_names):
                            width = max((len(item.numeric_vectors()[vector_index]) for item in self.elmpvsyss), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is ComPfdimport:
                        width = max((len(item.cbFileImports) if item.cbFileImports is not None else 0 for item in self.compfdimports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("cbFileImports:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"cbFileImports:{index}(r)")
                        width = max((len(item.fileNames) if item.fileNames is not None else 0 for item in self.compfdimports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("fileNames:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"fileNames:{index}(a)")
                    elif cls is SetTabgroup:
                        width = max((len(item.tabSet) for item in self.settabgroups), default=0)
                        vector_widths.append(width)
                        extra_headers.append("tabSet:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"tabSet:{index}(p)")
                    elif cls is ComSh:
                        width = max((len(item.pSelGen) for item in self.comshs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("pSelGen:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"pSelGen:{index}(p)")
                    elif cls is ElmShntctrl:
                        width = max((len(item.pcap) for item in self.elmshntctrls), default=0)
                        vector_widths.append(width)
                        extra_headers.append("pcap:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"pcap:{index}(p)")
                    elif cls is TypAsm:
                        for name in ("rrttb", "x1stb", "x2stb"):
                            if name == "rrttb":
                                width = max((len(item.rrttb) for item in self.typasms), default=0)
                            elif name == "x1stb":
                                width = max((len(item.x1stb) for item in self.typasms), default=0)
                            else:
                                width = max((len(item.x2stb) for item in self.typasms), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is ComRel3:
                        width = max((len(item.restoration) for item in self.comrel3s), default=0)
                        vector_widths.append(width)
                        extra_headers.append("restoration:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"restoration:{index}(i)")
                    elif cls is TriTime:
                        for name, code in (("scale", "r"), ("scaleUTC", "a")):
                            if name == "scale":
                                width = max((len(item.scale) for item in self.tritimes), default=0)
                            else:
                                width = max((len(item.scaleUTC) for item in self.tritimes), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({code})")
                    elif cls is SetPrj:
                        for name in ("sSubstTyp", "sSiteTypes"):
                            if name == "sSubstTyp":
                                width = max((len(item.sSubstTyp) for item in self.setprjs), default=0)
                            else:
                                width = max((len(item.sSiteTypes) for item in self.setprjs), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is ElmFile:
                        widths: List[int] = [max((len(item.icol) for item in self.elmfiles), default=0),
                                             max((len(item.afac) for item in self.elmfiles), default=0),
                                             max((len(item.bfac) for item in self.elmfiles), default=0),
                                             max((len(item.object) for item in self.elmfiles), default=0)]
                        for name, width, tpe in zip(("icol", "afac", "bfac", "object"), widths, ("i", "r", "r", "p")):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls is SetColours:
                        colour_widths: List[int] = [0] * (len(SetColours.vector_names) + 1)
                        for colour_settings in self.setcolourss:
                            for index, vector in enumerate(colour_settings.vectors()):
                                colour_widths[index] = max(colour_widths[index], len(vector))
                            colour_widths[-1] = max(colour_widths[-1], len(colour_settings.pBoundary))
                        for index, name in enumerate(SetColours.vector_names):
                            width = colour_widths[index]
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            tpe = "i" if name in ("tripcol", "iBBCol") else "r"
                            for vector_index in range(width):
                                extra_headers.append(f"{name}:{vector_index}({tpe})")
                        vector_widths.append(colour_widths[-1])
                        extra_headers.append("pBoundary:SIZEROW(i)")
                        for vector_index in range(colour_widths[-1]):
                            extra_headers.append(f"pBoundary:{vector_index}(p)")
                    elif cls is SetColscheme:
                        colour_widths: List[int] = [0] * 4
                        for scheme in self.setcolschemes:
                            for index, vector in enumerate((scheme.energizing, scheme.alarm, scheme.colouring, scheme.udefColouring)):
                                colour_widths[index] = max(colour_widths[index], len(vector))
                        for name, width, tpe in zip(("energizing", "alarm", "colouring", "udefColouring"), colour_widths, ("i", "i", "i", "p")):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls is ComPfdexport:
                        widths: List[int] = [max((len(item.versionExport) for item in self.compfdexports), default=0),
                                             max((len(item.g_objects) for item in self.compfdexports), default=0),
                                             max((len(item.versionVersion) for item in self.compfdexports), default=0)]
                        for name, width, tpe in zip(("versionExport", "g_objects", "versionVersion"), widths, ("r", "p", "p")):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                        for name, width, tpe in (("cbFileExports", max((len(item.cbFileExports) if item.cbFileExports is not None else 0 for item in self.compfdexports), default=0), "r"),
                                                 ("fileNames", max((len(item.fileNames) if item.fileNames is not None else 0 for item in self.compfdexports), default=0), "a")):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls in (ComCosim, ComCosimsetup):
                        if cls is ComCosim:
                            cosim_numeric_names = ComCosim.numeric_names
                            cosim_reference_names = ComCosim.reference_names
                            cosim_objects = self.comcosims
                        else:
                            cosim_numeric_names = ComCosimsetup.numeric_names
                            cosim_reference_names = ComCosimsetup.reference_names
                            cosim_objects = self.comcosimsetups
                        cosim_widths: List[int] = [0] * (len(cosim_numeric_names) + len(cosim_reference_names))
                        for cosim in cosim_objects:
                            for index, vector in enumerate(cosim.numeric_vectors()):
                                cosim_widths[index] = max(cosim_widths[index], len(vector))
                            for index, vector in enumerate(cosim.reference_vectors(), len(cosim_numeric_names)):
                                cosim_widths[index] = max(cosim_widths[index], len(vector))
                        for vector_index, name in enumerate(cosim_numeric_names + cosim_reference_names):
                            width = cosim_widths[vector_index]
                            vector_widths.append(width)
                            tpe = "r" if vector_index < len(cosim_numeric_names) else "p"
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls is ComIdent:
                        ident_widths: List[int] = [0] * 7
                        for ident in self.comidents:
                            for index, vector in enumerate((ident.tmpVals, ident.imode, ident.init, ident.imode_ldf,
                                                            ident.init_ldf, ident.pelm, ident.pelm_ldf)):
                                ident_widths[index] = max(ident_widths[index], len(vector))
                        for name, width, tpe in zip(("tmpVals", "imode", "init", "imode_ldf", "init_ldf", "pelm", "pelm_ldf"),
                                                    ident_widths, ("r", "r", "r", "r", "r", "p", "p")):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls is FunDistest:
                        width = max((len(item.tmpVals) for item in self.fundistests), default=0)
                        vector_widths.append(width)
                        extra_headers.append("tmpVals:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"tmpVals:{index}(r)")
                    elif cls is IntColpalette:
                        width = max((len(item.colours) for item in self.intcolpalettes), default=0)
                        vector_widths.append(width)
                        extra_headers.append("colours:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"colours:{index}(r)")
                    elif cls is ElmCompare:
                        for name in ("qz", "tmpVals"):
                            if name == "qz":
                                width = max((len(item.qz) for item in self.elmcompares), default=0)
                            else:
                                width = max((len(item.tmpVals) for item in self.elmcompares), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is ComDiff:
                        for name in ("deltaval", "deltacol"):
                            if name == "deltaval":
                                width = max((len(item.deltaval) for item in self.comdiffs), default=0)
                            else:
                                width = max((len(item.deltacol) for item in self.comdiffs), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is ComHldf:
                        width = max((len(item.hrm_userdef1) for item in self.comhldfs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("hrm_userdef1:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"hrm_userdef1:{index}(r)")
                        width = max((len(item.alpha_userdef1) for item in self.comhldfs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("alpha_userdef1:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"alpha_userdef1:{index}(r)")
                        width = max((len(item.hrm_userdef2) for item in self.comhldfs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("hrm_userdef2:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"hrm_userdef2:{index}(r)")
                        width = max((len(item.alpha_userdef2) for item in self.comhldfs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("alpha_userdef2:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"alpha_userdef2:{index}(r)")
                    elif cls is IntVec:
                        width = max((len(item.V) for item in self.intvecs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("V:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"V:{index}(r)")
                    elif cls is ComSimoutage:
                        width = max((len(item.studyTime) for item in self.comsimoutages), default=0)
                        vector_widths.append(width)
                        extra_headers.append("studyTime:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"studyTime:{index}(r)")
                        width = max((len(item.bIgnoreTime) for item in self.comsimoutages), default=0)
                        vector_widths.append(width)
                        extra_headers.append("bIgnoreTime:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"bIgnoreTime:{index}(r)")
                        width = max((len(item.timePhases) for item in self.comsimoutages), default=0)
                        vector_widths.append(width)
                        extra_headers.append("timePhases:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"timePhases:{index}(r)")
                    elif cls is ComImport:
                        width = max((len(item.generalKey) for item in self.comimports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("generalKey:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"generalKey:{index}(a)")
                        width = max((len(item.generalValue) for item in self.comimports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("generalValue:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"generalValue:{index}(a)")
                    elif cls is ComExport:
                        width = max((len(item.generalKey) for item in self.comexports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("generalKey:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"generalKey:{index}(a)")
                        width = max((len(item.generalValue) for item in self.comexports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("generalValue:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"generalValue:{index}(a)")
                    elif cls is ComReport:
                        width = max((len(item.vecReports) for item in self.comreports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("vecReports:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"vecReports:{index}(p)")
                        width = max((len(item.fltGroupings) for item in self.comreports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("fltGroupings:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"fltGroupings:{index}(p)")
                        width = max((len(item.custFilters) for item in self.comreports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("custFilters:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"custFilters:{index}(p)")
                        width = max((len(item.paramsReport) for item in self.comreports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("paramsReport:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"paramsReport:{index}(p)")
                        width = max((len(item.dependencyObj) for item in self.comreports), default=0)
                        vector_widths.append(width)
                        extra_headers.append("dependencyObj:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"dependencyObj:{index}(p)")
                    elif cls is ComRes:
                        width = max((len(item.element) for item in self.comress), default=0)
                        vector_widths.append(width)
                        extra_headers.append("element:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"element:{index}(p)")
                        width = max((len(item.resultobj) for item in self.comress), default=0)
                        vector_widths.append(width)
                        extra_headers.append("resultobj:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"resultobj:{index}(p)")
                    elif cls is IntPrj:
                        width = max((len(item.share_a) for item in self.intprjs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("share_a:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"share_a:{index}(r)")
                        width = max((len(item.share_g) for item in self.intprjs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("share_g:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"share_g:{index}(p)")
                        width = max((len(item.project_id) for item in self.intprjs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("project_id:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"project_id:{index}(p)")
                        width = max((len(item.version_id) for item in self.intprjs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("version_id:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"version_id:{index}(p)")
                        width = max((len(item.project_mapped) for item in self.intprjs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("project_mapped:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"project_mapped:{index}(a)")
                        width = max((len(item.fkey_prefix) for item in self.intprjs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("fkey_prefix:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"fkey_prefix:{index}(a)")
                    elif cls is IntCase:
                        for vector_name in ("toolbars", "toolboxgroups", "toolboxes"):
                            if vector_name == "toolbars":
                                width = max((len(item.toolbars) for item in self.intcases), default=0)
                            elif vector_name == "toolboxgroups":
                                width = max((len(item.toolboxgroups) for item in self.intcases), default=0)
                            else:
                                width = max((len(item.toolboxes) for item in self.intcases), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{vector_name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{vector_name}:{index}(p)")
                    elif cls is TypRec:
                        width = max((len(item.Im_iv) for item in self.typrecs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("Im_iv:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"Im_iv:{index}(r)")
                        width = max((len(item.Vm_iv) for item in self.typrecs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("Vm_iv:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"Vm_iv:{index}(r)")
                    elif cls is ElmSecctrl:
                        width = max((len(item.vpp) for item in self.elmsecctrls), default=0)
                        vector_widths.append(width)
                        extra_headers.append("vpp:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"vpp:{index}(r)")
                        width = max((len(item.psym) for item in self.elmsecctrls), default=0)
                        vector_widths.append(width)
                        extra_headers.append("psym:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"psym:{index}(p)")
                    elif cls is TriFreq:
                        width = max((len(item.scale) for item in self.trifreqs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("scale:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"scale:{index}(r)")
                        width = max((len(item.desc.split("\n")) if item.desc else 0 for item in self.trifreqs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                    elif cls is TriDisc:
                        for name in ("cases", "desc"):
                            width = 0
                            for scale in self.tridiscs:
                                value = scale.cases if name == "cases" else scale.desc
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is IntQpcurve:
                        for index, name in enumerate(("P", "Q", "Ppu", "Qpu")):
                            width = max((len((curve.P, curve.Q, curve.Ppu, curve.Qpu)[index])
                                         for curve in self.intqpcurves), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(r)")
                        for index, name in enumerate(("desc", "cimRdfId")):
                            width = max((len(value.split("\n")) if value else 0 for value in
                                         ((curve.pfd_desc, curve.cimRdfId)[index] for curve in self.intqpcurves)), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(a)")
                    elif cls is IntMat:
                        for characteristic_matrix in self.intmats:
                            matrix_rows = max(matrix_rows, len(characteristic_matrix.matrix))
                            matrix_columns = max(matrix_columns, max((len(row) for row in characteristic_matrix.matrix), default=0))
                        extra_headers.extend(("M:SIZEROW(i)", "M:SIZECOL(i)"))
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"M:{row_index}:{column_index}(r)")
                        for index, name in enumerate(("RowLabels", "ColLabels")):
                            width = max((len(value.split("\n")) if value else 0 for value in
                                         ((matrix.pfd_row_labels, matrix.pfd_column_labels)[index]
                                          for matrix in self.intmats)), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(a)")
                    elif cls is IntQlim:
                        for index, name in enumerate(("cap_P", "cap_Qmn", "cap_Qmx", "cap_Ppu", "cap_Qmnpu", "cap_Qmxpu",
                                                      "volevel", "volevelpu", "psetpoin", "psetpoinpu")):
                            width = 0
                            for curve in self.intqlims:
                                curve_vectors: Tuple[List[float | None], ...] = (curve.cap_P or (curve.active_power if curve.inputmod != 1 else list()),
                                                 curve.cap_Qmn or (curve.reactive_power_min if curve.inputmod != 1 else list()),
                                                 curve.cap_Qmx or (curve.reactive_power_max if curve.inputmod != 1 else list()),
                                                 curve.cap_Ppu or (curve.active_power if curve.inputmod == 1 else list()),
                                                 curve.cap_Qmnpu or (curve.reactive_power_min if curve.inputmod == 1 else list()),
                                                 curve.cap_Qmxpu or (curve.reactive_power_max if curve.inputmod == 1 else list()),
                                                 curve.volevel, curve.volevelpu, curve.psetpoin, curve.psetpoinpu)
                                width = max(width, len(curve_vectors[index]))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(r)")
                        for index, name in enumerate(("MatrixQmax", "MatQmaxpu", "MatrixQmin", "MatQminpu")):
                            rows: int = 0
                            columns: int = 0
                            for curve in self.intqlims:
                                curve_matrix: List[List[float | None]] = (curve.MatrixQmax, curve.MatQmaxpu, curve.MatrixQmin, curve.MatQminpu)[index]
                                rows = max(rows, len(curve_matrix))
                                columns = max(columns, max((len(row) for row in curve_matrix), default=0))
                            rating_matrix_sizes.append((rows, columns))
                            extra_headers.extend((f"{name}:SIZEROW(i)", f"{name}:SIZECOL(i)"))
                            for row_index in range(rows):
                                for column_index in range(columns):
                                    extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                        width = max((len(curve.pfd_desc.split("\n")) if curve.pfd_desc else 0
                                     for curve in self.intqlims), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for column_index in range(width):
                            extra_headers.append(f"desc:{column_index}(a)")
                    elif cls is TypHmccur:
                        for vector_index, name in enumerate(TypHmccur.vector_names):
                            width = max((len(item.vectors()[vector_index]) for item in self.typhmccurs), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        matrix_rows = max((len(item.k012mat) for item in self.typhmccurs), default=0)
                        matrix_columns = max((max(item.k012mat_columns, max((len(row) for row in item.k012mat), default=0))
                                              for item in self.typhmccurs), default=0)
                        extra_headers.append("k012mat:SIZEROW(i)")
                        extra_headers.append("k012mat:SIZECOL(i)")
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"k012mat:{row_index}:{column_index}(r)")
                        for text_index, name in enumerate(TypHmccur.text_names):
                            width = max((len(item.texts()[text_index].split("\n")) if item.texts()[text_index] else 0
                                         for item in self.typhmccurs), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is TypCabmult:
                        for vector_index, name in enumerate(TypCabmult.vector_names):
                            width = max((len(cable.vectors()[vector_index]) for cable in self.typcabmults), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        matrix_rows = max((len(cable.Polar_c) for cable in self.typcabmults), default=0)
                        matrix_columns = max((len(row) for cable in self.typcabmults for row in cable.Polar_c), default=0)
                        extra_headers.append("Polar_c:SIZEROW(i)")
                        extra_headers.append("Polar_c:SIZECOL(i)")
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"Polar_c:{row_index}:{column_index}(r)")
                        for text_index, name in enumerate(TypCabmult.text_names):
                            width = max((len(cable.texts()[text_index].split("\n")) if cable.texts()[text_index] else 0
                                         for cable in self.typcabmults), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is TypCab:
                        for name in ("materialCond", "materialIns"):
                            if name == "materialCond":
                                width = max((len(cable.materialCond) for cable in self.typcabs), default=0)
                            else:
                                width = max((len(cable.materialIns) for cable in self.typcabs), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        width = max((len(cable.pfd_desc.split("\n")) if cable.pfd_desc else 0
                                     for cable in self.typcabs), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                        for array_index, name in enumerate(TypCab.source_array_names):
                            width = max((len(cable.source_arrays()[array_index]) for cable in self.typcabs), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                    elif cls is TypCabsys:
                        for vector_index, name in enumerate(TypCabsys.vector_names):
                            width = max((len(cable.vectors()[vector_index]) for cable in self.typcabsys), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        for matrix_index, name in enumerate(TypCabsys.matrix_names):
                            rows = max((len((cable.coordinates(), cable.Polar_c)[matrix_index])
                                        for cable in self.typcabsys), default=0)
                            columns = max((len(row) for cable in self.typcabsys
                                           for row in (cable.coordinates(), cable.Polar_c)[matrix_index]), default=0)
                            rating_matrix_sizes.append((rows, columns))
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            extra_headers.append(f"{name}:SIZECOL(i)")
                            for row_index in range(rows):
                                for column_index in range(columns):
                                    extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                        width = max((len(cable.cable_references()) for cable in self.typcabsys), default=0)
                        vector_widths.append(width)
                        extra_headers.append("pcab_c:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"pcab_c:{index}(p)")
                        width = max((len(cable.desc.split("\n")) if cable.desc else 0
                                     for cable in self.typcabsys), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                    elif cls is TypTow:
                        for index, name in enumerate(("pcond_e", "pcond_c", "nphas", "ktrto")):
                            width = max((len((tower.pcond_e, tower.pcond_c, tower.nphas, tower.ktrto)[index])
                                         for tower in self.typtows), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                tpe = "p" if index < 2 else "r"
                                extra_headers.append(f"{name}:{column_index}({tpe})")
                        for index, name in enumerate(("xy_e", "xy_c", "R_c0", "X_c0", "R_c1", "X_c1",
                                                      "B_c0", "B_c1", "G_c0", "G_c1")):
                            rows = max((len((tower.xy_e, tower.xy_c, tower.R_c0, tower.X_c0, tower.R_c1,
                                             tower.X_c1, tower.B_c0, tower.B_c1, tower.G_c0, tower.G_c1)[index])
                                        for tower in self.typtows), default=0)
                            columns = max((len(row) for tower in self.typtows
                                           for row in (tower.xy_e, tower.xy_c, tower.R_c0, tower.X_c0, tower.R_c1,
                                                       tower.X_c1, tower.B_c0, tower.B_c1, tower.G_c0, tower.G_c1)[index]), default=0)
                            columns = max(columns, max(((tower.xy_e_SIZECOL, tower.xy_c_SIZECOL, tower.R_c0_SIZECOL,
                                                        tower.X_c0_SIZECOL, tower.R_c1_SIZECOL, tower.X_c1_SIZECOL,
                                                        tower.B_c0_SIZECOL, tower.B_c1_SIZECOL, tower.G_c0_SIZECOL,
                                                        tower.G_c1_SIZECOL)[index] for tower in self.typtows), default=0))
                            rating_matrix_sizes.append((rows, columns))
                            extra_headers.extend((f"{name}:SIZEROW(i)", f"{name}:SIZECOL(i)"))
                            for row_index in range(rows):
                                for column_index in range(columns):
                                    extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                    elif cls is ElmTow:
                        for index, name in enumerate(("pGeo", "pCon_e", "plines", "pCon_c", "dpolar", "dphasing", "ctransp")):
                            width = max((len((tower.pGeo, tower.pCon_e, tower.plines, tower.pCon_c,
                                              tower.dpolar, tower.dphasing, tower.ctransp)[index])
                                         for tower in self.elmtows), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                tpe = "p" if index < 4 else "r"
                                extra_headers.append(f"{name}:{column_index}({tpe})")
                    elif cls is ElmCabsys:
                        for vector_index, name in enumerate(ElmCabsys.vector_names):
                            width = max((len(cable.vectors()[vector_index]) for cable in self.elmcabsyss), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        for matrix_index, name in enumerate(ElmCabsys.matrix_names):
                            rows = max((len(cable.matrices()[matrix_index]) for cable in self.elmcabsyss), default=0)
                            columns = max((len(row) for cable in self.elmcabsyss
                                           for row in cable.matrices()[matrix_index]), default=0)
                            rating_matrix_sizes.append((rows, columns))
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            extra_headers.append(f"{name}:SIZECOL(i)")
                            for row_index in range(rows):
                                for column_index in range(columns):
                                    extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                        width = max((len(cable.plines) for cable in self.elmcabsyss), default=0)
                        vector_widths.append(width)
                        extra_headers.append("plines:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"plines:{index}(p)")
                        width = max((len(cable.desc.split("\n")) if cable.desc else 0
                                     for cable in self.elmcabsyss), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                    elif cls is IntThrating:
                        for index, name in enumerate(("preload", "duration", "configTa", "configWind", "configSolar")):
                            width = max((len((rating.preload, rating.duration, rating.configTa, rating.configWind,
                                              rating.configSolar)[index]) for rating in self.intthratings), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(r)")
                        for index, name in enumerate(("MyMatrix", "contRatMat")):
                            rows: int = 0
                            columns: int = 0
                            for rating in self.intthratings:
                                rating_matrix: List[List[float | None]] = (rating.MyMatrix, rating.contRatMat)[index]
                                rows = max(rows, len(rating_matrix))
                                columns = max(columns, max((len(row) for row in rating_matrix), default=0))
                            rating_matrix_sizes.append((rows, columns))
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            extra_headers.append(f"{name}:SIZECOL(i)")
                            for row_index in range(rows):
                                for column_index in range(columns):
                                    extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                        for index, name in enumerate(("desc", "typemetadata_version", "typemetadata_key", "typemetadata_changeLog")):
                            width = max((len(value.split("\n")) if value else 0 for value in
                                         ((rating.pfd_desc, rating.typemetadata_version, rating.typemetadata_key,
                                           rating.typemetadata_changeLog)[index] for rating in self.intthratings)), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(a)")
                    elif cls is ChaMat:
                        for characteristic in self.chamats:
                            matrix_rows = max(matrix_rows, len(characteristic.matrix))
                            matrix_columns = max(matrix_columns, characteristic.matrix_SIZECOL)
                            for matrix_row in characteristic.matrix:
                                matrix_columns = max(matrix_columns, len(matrix_row))
                        extra_headers.append("matrix:SIZEROW(i)")
                        extra_headers.append("matrix:SIZECOL(i)")
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"matrix:{row_index}:{column_index}(r)")
                        for name in ("typemetadata_version", "typemetadata_key", "typemetadata_changeLog", "desc"):
                            width = 0
                            for characteristic in self.chamats:
                                if name == "typemetadata_version":
                                    value = characteristic.typemetadata_version
                                elif name == "typemetadata_key":
                                    value = characteristic.typemetadata_key
                                elif name == "typemetadata_changeLog":
                                    value = characteristic.typemetadata_changeLog
                                else:
                                    value = characteristic.desc
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is TypChatoc:
                        for characteristic in self.typchatocs:
                            matrix_rows = max(matrix_rows, len(characteristic.vmat))
                            matrix_columns = max(matrix_columns, characteristic.vmat_SIZECOL)
                            for matrix_row in characteristic.vmat:
                                matrix_columns = max(matrix_columns, len(matrix_row))
                        extra_headers.append("vmat:SIZEROW(i)")
                        extra_headers.append("vmat:SIZECOL(i)")
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"vmat:{row_index}:{column_index}(r)")
                        for name in ("typemetadata_version", "typemetadata_key", "typemetadata_changeLog", "expr"):
                            width = 0
                            for characteristic in self.typchatocs:
                                if name == "typemetadata_version":
                                    value = characteristic.typemetadata_version
                                elif name == "typemetadata_key":
                                    value = characteristic.typemetadata_key
                                elif name == "typemetadata_changeLog":
                                    value = characteristic.typemetadata_changeLog
                                else:
                                    value = characteristic.expr
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls is IntMonsel:
                        width = max((len(selection.mon_ptrs) for selection in self.intmonsels), default=0)
                        vector_widths.append(width)
                        extra_headers.append("mon_ptrs:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"mon_ptrs:{index}(p)")
                    elif cls is SetFilt:
                        for name in ("objset", "expr", "sInFold", "ptrName"):
                            width = 0
                            for filt in self.setfilts:
                                if name == "objset":
                                    value = filt.objset
                                elif name == "expr":
                                    value = filt.expr
                                elif name == "sInFold":
                                    value = filt.sInFold
                                else:
                                    value = filt.ptrName
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                    elif cls in (ChaPol, TypVtsec, TypBar, TypFrl, TypFlicker):
                        type_widths: List[int] = [0, 0, 0, 0]
                        if cls is ChaPol:
                            for characteristic in self.chapols:
                                for index, value in enumerate((characteristic.typemetadata_version, characteristic.typemetadata_key,
                                                               characteristic.typemetadata_changeLog, characteristic.desc)):
                                    type_widths[index] = max(type_widths[index], len(value.split("\n")) if value else 0)
                        elif cls is TypVtsec:
                            for voltage_type in self.typvtsecs:
                                for index, value in enumerate((voltage_type.typemetadata_version, voltage_type.typemetadata_key,
                                                               voltage_type.typemetadata_changeLog, voltage_type.desc)):
                                    type_widths[index] = max(type_widths[index], len(value.split("\n")) if value else 0)
                        elif cls is TypFlicker:
                            for flicker_type in self.typflickers:
                                for index, value in enumerate((flicker_type.typemetadata_version, flicker_type.typemetadata_key,
                                                               flicker_type.typemetadata_changeLog, flicker_type.desc)):
                                    type_widths[index] = max(type_widths[index], len(value.split("\n")) if value else 0)
                        elif cls is TypFrl:
                            for shedding_type in self.typfrls:
                                for index, value in enumerate((shedding_type.typemetadata_version, shedding_type.typemetadata_key,
                                                               shedding_type.typemetadata_changeLog, shedding_type.desc)):
                                    type_widths[index] = max(type_widths[index], len(value.split("\n")) if value else 0)
                        else:
                            for bar_type in self.typbars:
                                for index, value in enumerate((bar_type.typemetadata_version, bar_type.typemetadata_key,
                                                               bar_type.typemetadata_changeLog, bar_type.desc)):
                                    type_widths[index] = max(type_widths[index], len(value.split("\n")) if value else 0)
                        for name, width in zip(("typemetadata_version", "typemetadata_key", "typemetadata_changeLog", "desc"), type_widths):
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        if cls is TypFlicker:
                            for index, name in enumerate(TypFlicker.vector_names):
                                width = max((len(item.curves()[index]) for item in self.typflickers), default=0)
                                vector_widths.append(width)
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for value_index in range(width):
                                    extra_headers.append(f"{name}:{value_index}(r)")
                        elif cls is TypFrl:
                            for index, name in enumerate(TypFrl.vector_names):
                                width = max((len(item.curves()[index]) for item in self.typfrls), default=0)
                                vector_widths.append(width)
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for value_index in range(width):
                                    extra_headers.append(f"{name}:{value_index}(r)")
                        elif cls is TypVtsec:
                            width = max((len(voltage_type.sectaps) for voltage_type in self.typvtsecs), default=0)
                            vector_widths.append(width)
                            extra_headers.append("sectaps:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"sectaps:{index}(r)")
                        else:
                            pass
                    elif cls is IntSubset:
                        for name in ("desc", "paraminfo"):
                            width = 0
                            for subset in self.intsubsets:
                                value = subset.desc if name == "desc" else subset.paraminfo
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        width = max((len(subset.pOpd) for subset in self.intsubsets), default=0)
                        vector_widths.append(width)
                        extra_headers.append("pOpd:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"pOpd:{index}(p)")
                    elif cls is IntRunarrange:
                        width = max((len(arrangement.desc.split("\n")) if arrangement.desc else 0
                                     for arrangement in self.intrunarranges), default=0)
                        vector_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"desc:{index}(a)")
                        width = max((len(arrangement.pOpd) for arrangement in self.intrunarranges), default=0)
                        vector_widths.append(width)
                        extra_headers.append("pOpd:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"pOpd:{index}(p)")
                    elif cls is PltTitle:
                        width = max((len(title.titleString.split("\n")) if title.titleString else 0
                                     for title in self.plttitles), default=0)
                        vector_widths.append(width)
                        extra_headers.append("titleString:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"titleString:{index}(a)")
                    elif cls is PltDataseries:
                        numeric_names: Tuple[str, ...] = ("curveTableVisible", "curveTableNormalise", "curveTableNormValue",
                            "curveTableAxisIndexY", "curveTableNormaliseX", "curveTableNormValueX", "curveTableAxisIndexX",
                            "curveTableColor", "curveTableLineStyle", "curveTableLineWidth", "curveTableSampleMarker",
                            "curveTableShape", "curveTableFillStyle")
                        series_text_names: Tuple[str, ...] = ("harmonicStandard", "harmonicLimits")
                        series_array_names: Tuple[str, ...] = ("curveVariableStore", "curveAngleStore", "curveVariableStoreX", "curveTableLabel")
                        series_ref_names: Tuple[str, ...] = ("curveTableResultFile", "curveTableElement", "curveFunctionStore",
                                                             "curveTableElementX", "discreteBarAxisElements")
                        series_widths: List[int] = [0] * 24
                        for series in self.pltdataseries:
                            numeric_vectors = (series.curveTableVisible, series.curveTableNormalise, series.curveTableNormValue,
                                series.curveTableAxisIndexY, series.curveTableNormaliseX, series.curveTableNormValueX,
                                series.curveTableAxisIndexX, series.curveTableColor, series.curveTableLineStyle,
                                series.curveTableLineWidth, series.curveTableSampleMarker, series.curveTableShape,
                                series.curveTableFillStyle)
                            text_values = (series.harmonicStandard, series.harmonicLimits)
                            text_arrays = (series.curveVariableStore, series.curveAngleStore, series.curveVariableStoreX,
                                           series.curveTableLabel)
                            reference_vectors = (series.curveTableResultFile, series.curveTableElement, series.curveFunctionStore,
                                                 series.curveTableElementX, series.discreteBarAxisElements)
                            for index, vector in enumerate(numeric_vectors):
                                series_widths[index] = max(series_widths[index], len(vector))
                            for index, value in enumerate(text_values, len(numeric_vectors)):
                                series_widths[index] = max(series_widths[index], len(value.split("\n")) if value else 0)
                            for index, vector in enumerate(text_arrays, len(numeric_vectors) + len(text_values)):
                                series_widths[index] = max(series_widths[index], len(vector))
                            for index, vector in enumerate(reference_vectors, len(numeric_vectors) + len(text_values) + len(text_arrays)):
                                series_widths[index] = max(series_widths[index], len(vector))
                        for names, code in ((numeric_names, "r"), (series_text_names, "a"),
                                            (series_array_names, "a"), (series_ref_names, "p")):
                            for name in names:
                                width = series_widths[len(vector_widths)]
                                vector_widths.append(width)
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for index in range(width):
                                    extra_headers.append(f"{name}:{index}({code})")
                    elif cls is IntSwitching:
                        matrix_rows = max((len(item.MyMatrix) for item in self.intswitchings), default=0)
                        matrix_columns = max((max(item.matrix_columns, max((len(row) for row in item.MyMatrix), default=0))
                                              for item in self.intswitchings), default=0)
                        extra_headers.extend(("MyMatrix:SIZEROW(i)", "MyMatrix:SIZECOL(i)"))
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"MyMatrix:{row_index}:{column_index}(r)")
                        for name in ("Switches", "Faults"):
                            if name == "Switches":
                                width = max((len(item.Switches) for item in self.intswitchings), default=0)
                            else:
                                width = max((len(item.Faults) for item in self.intswitchings), default=0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(p)")
                    elif cls in (VisMeas, VisValue, VisXvalue, VisCursor):
                        for index in range(4):
                            extra_headers.append(f"Position:{index}(r)")
                    elif cls in (VisBdia, VisDraw, VisDrawpq, VisEigen, VisFft, VisGrfnet, VisHrm, VisMagndiffplt, VisModbar, VisModphasor, VisOcplot, VisPath, VisPcompdiffplt, VisPdc, VisPlottz, VisSweepplot, VisSwitch, VisText, VisVec, VisVsag, VisBitmap, VisDefcrv):
                        if cls is VisBdia:
                            special_plot_objects = self.visbdias
                            special_numeric_names, special_reference_names = VisBdia.numeric_names, VisBdia.reference_names
                        elif cls is VisDraw:
                            special_plot_objects = self.visdraws
                            special_numeric_names, special_reference_names = VisDraw.numeric_names, VisDraw.reference_names
                        elif cls is VisDrawpq:
                            special_plot_objects = self.visdrawpqs
                            special_numeric_names, special_reference_names = VisDrawpq.numeric_names, VisDrawpq.reference_names
                        elif cls is VisEigen:
                            special_plot_objects = self.viseigens
                            special_numeric_names, special_reference_names = VisEigen.numeric_names, VisEigen.reference_names
                        elif cls is VisFft:
                            special_plot_objects = self.visffts
                            special_numeric_names, special_reference_names = VisFft.numeric_names, VisFft.reference_names
                        elif cls is VisGrfnet:
                            special_plot_objects = self.visgrfnets
                            special_numeric_names, special_reference_names = VisGrfnet.numeric_names, VisGrfnet.reference_names
                        elif cls is VisHrm:
                            special_plot_objects = self.vishrms
                            special_numeric_names, special_reference_names = VisHrm.numeric_names, VisHrm.reference_names
                        elif cls is VisMagndiffplt:
                            special_plot_objects = self.vismagndiffplts
                            special_numeric_names, special_reference_names = VisMagndiffplt.numeric_names, VisMagndiffplt.reference_names
                        elif cls is VisModbar:
                            special_plot_objects = self.vismodbars
                            special_numeric_names, special_reference_names = VisModbar.numeric_names, VisModbar.reference_names
                        elif cls is VisModphasor:
                            special_plot_objects = self.vismodphasors
                            special_numeric_names, special_reference_names = VisModphasor.numeric_names, VisModphasor.reference_names
                        elif cls is VisOcplot:
                            special_plot_objects = self.visocplots
                            special_numeric_names, special_reference_names = VisOcplot.numeric_names, VisOcplot.reference_names
                        elif cls is VisPath:
                            special_plot_objects = self.vispaths
                            special_numeric_names, special_reference_names = VisPath.numeric_names, VisPath.reference_names
                        elif cls is VisPcompdiffplt:
                            special_plot_objects = self.vispcompdiffplts
                            special_numeric_names, special_reference_names = VisPcompdiffplt.numeric_names, VisPcompdiffplt.reference_names
                        elif cls is VisPdc:
                            special_plot_objects = self.vispdcs
                            special_numeric_names, special_reference_names = VisPdc.numeric_names, VisPdc.reference_names
                        elif cls is VisPlottz:
                            special_plot_objects = self.visplottzs
                            special_numeric_names, special_reference_names = VisPlottz.numeric_names, VisPlottz.reference_names
                        elif cls is VisSweepplot:
                            special_plot_objects = self.vissweepplots
                            special_numeric_names, special_reference_names = VisSweepplot.numeric_names, VisSweepplot.reference_names
                        elif cls is VisSwitch:
                            special_plot_objects = self.visswitchs
                            special_numeric_names, special_reference_names = VisSwitch.numeric_names, VisSwitch.reference_names
                        elif cls is VisText:
                            special_plot_objects = self.vistexts
                            special_numeric_names, special_reference_names = VisText.numeric_names, VisText.reference_names
                        elif cls is VisVec:
                            special_plot_objects = self.visvecs
                            special_numeric_names, special_reference_names = VisVec.numeric_names, VisVec.reference_names
                        elif cls is VisVsag:
                            special_plot_objects = self.visvsags
                            special_numeric_names, special_reference_names = VisVsag.numeric_names, VisVsag.reference_names
                        elif cls is VisBitmap:
                            special_plot_objects = self.visbitmaps
                            special_numeric_names, special_reference_names = VisBitmap.numeric_names, VisBitmap.reference_names
                        else:
                            special_plot_objects = self.visdefcrvs
                            special_numeric_names, special_reference_names = VisDefcrv.numeric_names, VisDefcrv.reference_names
                        special_widths: List[int] = [0] * (len(special_numeric_names) + len(special_reference_names))
                        for special_plot in special_plot_objects:
                            for index, vector in enumerate(special_plot.numeric_vectors()):
                                special_widths[index] = max(special_widths[index], len(vector))
                            for index, vector in enumerate(special_plot.reference_vectors(), len(special_numeric_names)):
                                special_widths[index] = max(special_widths[index], len(vector))
                        for vector_index, name in enumerate(special_numeric_names + special_reference_names):
                            width = special_widths[vector_index]
                            vector_widths.append(width)
                            tpe = "r" if vector_index < len(special_numeric_names) else "p"
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                        for index in range(4):
                            extra_headers.append(f"Position:{index}(r)")
                    elif cls in (TypLodwecc, TriCont, ComBoundary, EvtTap):
                        if cls is TypLodwecc:
                            special_plot_objects = self.typlodweccs
                            special_numeric_names, special_reference_names = TypLodwecc.numeric_names, TypLodwecc.reference_names
                        elif cls is TriCont:
                            special_plot_objects = self.triconts
                            special_numeric_names, special_reference_names = TriCont.numeric_names, TriCont.reference_names
                        elif cls is ComBoundary:
                            special_plot_objects = self.comboundarys
                            special_numeric_names, special_reference_names = ComBoundary.numeric_names, ComBoundary.reference_names
                        else:
                            special_plot_objects = self.evttaps
                            special_numeric_names, special_reference_names = EvtTap.numeric_names, EvtTap.reference_names
                        special_widths: List[int] = [0] * (len(special_numeric_names) + len(special_reference_names))
                        for special_plot in special_plot_objects:
                            for index, vector in enumerate(special_plot.numeric_vectors()):
                                special_widths[index] = max(special_widths[index], len(vector))
                            for index, vector in enumerate(special_plot.reference_vectors(), len(special_numeric_names)):
                                special_widths[index] = max(special_widths[index], len(vector))
                        for vector_index, name in enumerate(special_numeric_names + special_reference_names):
                            width = special_widths[vector_index]
                            vector_widths.append(width)
                            tpe = "r" if vector_index < len(special_numeric_names) else "p"
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls in (ComArcreport, ComStatsim, ComRndest, ComSto, ComAuditreport, SetFeedertools, SetScenariosel):
                        if cls is ComArcreport:
                            special_plot_objects = self.comarcreports
                            special_numeric_names, special_reference_names = ComArcreport.numeric_names, ComArcreport.reference_names
                        elif cls is ComStatsim:
                            special_plot_objects = self.comstatsims
                            special_numeric_names, special_reference_names = ComStatsim.numeric_names, ComStatsim.reference_names
                        elif cls is ComRndest:
                            special_plot_objects = self.comrndests
                            special_numeric_names, special_reference_names = ComRndest.numeric_names, ComRndest.reference_names
                        elif cls is ComSto:
                            special_plot_objects = self.comstos
                            special_numeric_names, special_reference_names = ComSto.numeric_names, ComSto.reference_names
                        elif cls is ComAuditreport:
                            special_plot_objects = self.comauditreports
                            special_numeric_names, special_reference_names = ComAuditreport.numeric_names, ComAuditreport.reference_names
                        elif cls is SetFeedertools:
                            special_plot_objects = self.setfeedertoolss
                            special_numeric_names, special_reference_names = SetFeedertools.numeric_names, SetFeedertools.reference_names
                        else:
                            special_plot_objects = self.setscenariosels
                            special_numeric_names, special_reference_names = SetScenariosel.numeric_names, SetScenariosel.reference_names
                        special_widths: List[int] = [0] * (len(special_numeric_names) + len(special_reference_names))
                        for special_plot in special_plot_objects:
                            for index, vector in enumerate(special_plot.numeric_vectors()):
                                special_widths[index] = max(special_widths[index], len(vector))
                            for index, vector in enumerate(special_plot.reference_vectors(), len(special_numeric_names)):
                                special_widths[index] = max(special_widths[index], len(vector))
                        for vector_index, name in enumerate(special_numeric_names + special_reference_names):
                            width = special_widths[vector_index]
                            vector_widths.append(width)
                            tpe = "r" if vector_index < len(special_numeric_names) else "p"
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls in (PltVectorplot, PltEigenmode, PltComplexdata, PltEigenvalues):
                        if cls is PltVectorplot:
                            special_plot_objects = self.pltvectorplots
                            special_numeric_names, special_reference_names = PltVectorplot.numeric_names, PltVectorplot.reference_names
                        elif cls is PltEigenmode:
                            special_plot_objects = self.plteigenmodes
                            special_numeric_names, special_reference_names = PltEigenmode.numeric_names, PltEigenmode.reference_names
                        elif cls is PltComplexdata:
                            special_plot_objects = self.pltcomplexdatas
                            special_numeric_names, special_reference_names = PltComplexdata.numeric_names, PltComplexdata.reference_names
                        else:
                            special_plot_objects = self.plteigenvaluess
                            special_numeric_names, special_reference_names = PltEigenvalues.numeric_names, PltEigenvalues.reference_names
                        special_widths: List[int] = [0] * (len(special_numeric_names) + len(special_reference_names))
                        for special_plot in special_plot_objects:
                            for index, vector in enumerate(special_plot.numeric_vectors()):
                                special_widths[index] = max(special_widths[index], len(vector))
                            for index, vector in enumerate(special_plot.reference_vectors(), len(special_numeric_names)):
                                special_widths[index] = max(special_widths[index], len(vector))
                        for vector_index, name in enumerate(special_numeric_names + special_reference_names):
                            width = special_widths[vector_index]
                            vector_widths.append(width)
                            tpe = "r" if vector_index < len(special_numeric_names) else "p"
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({tpe})")
                    elif cls is VisPlot2:
                        plot2_numeric_names: Tuple[str, ...] = ("Color", "Style", "Width", "dIsNom", "dValNom", "cIdx", "iPlot")
                        plot2_text_names: Tuple[str, ...] = ("Variable", "Variablex", "userdesc", "descx")
                        plot2_reference_names: Tuple[str, ...] = ("ResFile", "pObjs")
                        plot2_widths: List[int] = [0] * (len(plot2_numeric_names) + len(plot2_text_names) + len(plot2_reference_names))
                        for plot2 in self.visplot2s:
                            numeric_vectors = (plot2.Color, plot2.Style, plot2.Width, plot2.dIsNom, plot2.dValNom, plot2.cIdx, plot2.iPlot)
                            text_values = (plot2.Variable, plot2.Variablex, plot2.userdesc, plot2.descx)
                            reference_vectors = (plot2.ResFile, plot2.pObjs)
                            for index, vector in enumerate(numeric_vectors):
                                plot2_widths[index] = max(plot2_widths[index], len(vector))
                            for index, value in enumerate(text_values, len(numeric_vectors)):
                                plot2_widths[index] = max(plot2_widths[index], len(value.split("\n")) if value else 0)
                            for index, vector in enumerate(reference_vectors, len(numeric_vectors) + len(text_values)):
                                plot2_widths[index] = max(plot2_widths[index], len(vector))
                        for index in range(4):
                            extra_headers.append(f"Position:{index}(r)")
                        for names, code in ((plot2_numeric_names, "r"), (plot2_text_names, "a"), (plot2_reference_names, "p")):
                            for name in names:
                                width = plot2_widths[len(vector_widths)]
                                vector_widths.append(width)
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for index in range(width):
                                    extra_headers.append(f"{name}:{index}({code})")
                    elif cls is VisPlot or cls is VisXyplot:
                        if cls is VisPlot:
                            plot_numeric_names: Tuple[str, ...] = ("Color", "Style", "Width", "Height", "Brush",
                                                                    "dIsNom", "dValNom", "cIdx")
                            plot_text_names: Tuple[str, ...] = ("Variable", "Objectx", "Variablex", "userdesc", "descx", "fullLimits")
                            plot_reference_names: Tuple[str, ...] = ("ResFile", "funObj", "Elements", "pObjs")
                        else:
                            plot_numeric_names = ("x_min", "x_max", "y_min", "y_max", "vColor", "vStyle", "vWidth", "cIdx",
                                                  "x_off", "y_off", "dIsNom", "dValNom", "dIsNomX", "dValNomX")
                            plot_text_names = ("unit", "xVar", "yVar", "userdy", "userdx")
                            plot_reference_names = ("pxObj", "pyObj", "ResFile")
                        plot_widths: List[int] = [0] * (len(plot_numeric_names) + len(plot_text_names) + len(plot_reference_names))
                        if cls is VisPlot:
                            for plot in self.visplots:
                                numeric_vectors = (plot.Color, plot.Style, plot.Width, plot.Height, plot.Brush,
                                                   plot.dIsNom, plot.dValNom, plot.cIdx)
                                text_values = (plot.Variable, plot.Objectx, plot.Variablex, plot.userdesc, plot.descx, plot.fullLimits)
                                reference_vectors = (plot.ResFile, plot.funObj, plot.Elements, plot.pObjs)
                                for index, vector in enumerate(numeric_vectors):
                                    plot_widths[index] = max(plot_widths[index], len(vector))
                                for index, value in enumerate(text_values, len(numeric_vectors)):
                                    plot_widths[index] = max(plot_widths[index], len(value.split("\n")) if value else 0)
                                for index, vector in enumerate(reference_vectors, len(numeric_vectors) + len(text_values)):
                                    plot_widths[index] = max(plot_widths[index], len(vector))
                        else:
                            for plot_xy in self.visxyplots:
                                numeric_vectors = (plot_xy.x_min, plot_xy.x_max, plot_xy.y_min, plot_xy.y_max, plot_xy.vColor,
                                                   plot_xy.vStyle, plot_xy.vWidth, plot_xy.cIdx, plot_xy.x_off, plot_xy.y_off,
                                                   plot_xy.dIsNom, plot_xy.dValNom, plot_xy.dIsNomX, plot_xy.dValNomX)
                                text_values = (plot_xy.unit, plot_xy.xVar, plot_xy.yVar, plot_xy.userdy, plot_xy.userdx)
                                reference_vectors = (plot_xy.pxObj, plot_xy.pyObj, plot_xy.ResFile)
                                for index, vector in enumerate(numeric_vectors):
                                    plot_widths[index] = max(plot_widths[index], len(vector))
                                for index, value in enumerate(text_values, len(numeric_vectors)):
                                    plot_widths[index] = max(plot_widths[index], len(value.split("\n")) if value else 0)
                                for index, vector in enumerate(reference_vectors, len(numeric_vectors) + len(text_values)):
                                    plot_widths[index] = max(plot_widths[index], len(vector))
                        for index in range(4):
                            extra_headers.append(f"Position:{index}(r)")
                        for names, code in ((plot_numeric_names, "r"), (plot_text_names, "a"), (plot_reference_names, "p")):
                            for name in names:
                                width = plot_widths[len(vector_widths)]
                                vector_widths.append(width)
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for index in range(width):
                                    extra_headers.append(f"{name}:{index}({code})")
                    elif cls is ElmRes:
                        for name in ("desc", "cases", "header"):
                            width = 0
                            for result in self.elmresults:
                                if name == "desc":
                                    value = result.desc
                                elif name == "cases":
                                    value = result.cases
                                else:
                                    value = result.header
                                width = max(width, len(value.split("\n")) if value else 0)
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        for name in ("pXObjs", "pObjs", "pObjects", "pXObjects"):
                            width = 0
                            for result in self.elmresults:
                                if name == "pXObjs":
                                    width = max(width, len(result.pXObjs))
                                elif name == "pObjs":
                                    width = max(width, len(result.pObjs))
                                elif name == "pObjects":
                                    width = max(width, len(result.pObjects))
                                else:
                                    width = max(width, len(result.pXObjects))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(p)")
                    elif cls is ComOutage:
                        for name in ("IntState", "Elms", "Nodes", "Couplers", "CouplersClose", "Faults", "pSWSC"):
                            width = 0
                            for outage in self.comoutages:
                                if name == "IntState":
                                    width = max(width, len(outage.IntState))
                                elif name == "Elms":
                                    width = max(width, len(outage.Elms))
                                elif name == "Nodes":
                                    width = max(width, len(outage.Nodes))
                                elif name == "Couplers":
                                    width = max(width, len(outage.Couplers))
                                elif name == "CouplersClose":
                                    width = max(width, len(outage.CouplersClose))
                                elif name == "Faults":
                                    width = max(width, len(outage.Faults))
                                else:
                                    width = max(width, len(outage.pSWSC))
                            vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}({'r' if name == 'IntState' else 'p'})")
                    elif cls is RelRecl or cls is TypRecl:
                        if cls is RelRecl:
                            matrix_name: str = "ilogic"
                            for relay in self.relrecls:
                                matrix_rows = max(matrix_rows, len(relay.ilogic))
                                for matrix_row in relay.ilogic:
                                    matrix_columns = max(matrix_columns, len(matrix_row))
                        else:
                            matrix_name = "ilogicpos"
                            for relay_type in self.typrecls:
                                matrix_rows = max(matrix_rows, len(relay_type.ilogicpos))
                                for matrix_row in relay_type.ilogicpos:
                                    matrix_columns = max(matrix_columns, len(matrix_row))
                        extra_headers.append(f"{matrix_name}:SIZEROW(i)")
                        extra_headers.append(f"{matrix_name}:SIZECOL(i)")
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"{matrix_name}:{row_index}:{column_index}(r)")
                        if cls is TypRecl:
                            width = max((len(relay_type.blockid.split("\n")) if relay_type.blockid else 0
                                         for relay_type in self.typrecls), default=0)
                            vector_widths.append(width)
                            extra_headers.append("blockid:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"blockid:{index}(a)")
                        else:
                            pass
                    elif cls is TypLogic:
                        for logic in self.typlogics:
                            matrix_rows = max(matrix_rows, len(logic.imat))
                            for matrix_row in logic.imat:
                                matrix_columns = max(matrix_columns, len(matrix_row))
                        extra_headers.append("imat:SIZEROW(i)")
                        extra_headers.append("imat:SIZECOL(i)")
                        for row_index in range(matrix_rows):
                            for column_index in range(matrix_columns):
                                extra_headers.append(f"imat:{row_index}:{column_index}(r)")
                    else:
                        pass

                    tower_text_widths: List[int] = list()
                    if cls is TypTow:
                        for index, name in enumerate(("desc", "typemetadata_version", "typemetadata_key",
                                                      "typemetadata_changeLog", "desc_c")):
                            width = max((len((tower.pfd_description.split("\n") if tower.pfd_description else list(),
                                              tower.pfd_metadata_version.split("\n") if tower.pfd_metadata_version else list(),
                                              tower.pfd_metadata_key.split("\n") if tower.pfd_metadata_key else list(),
                                              tower.pfd_metadata_change_log.split("\n") if tower.pfd_metadata_change_log else list(),
                                              tower.pfd_description_components)[index]) for tower in self.typtows), default=0)
                            tower_text_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(a)")
                    elif cls is ElmTow:
                        width = max((len(tower.pfd_description.split("\n")) if tower.pfd_description else 0
                                     for tower in self.elmtows), default=0)
                        tower_text_widths.append(width)
                        extra_headers.append("desc:SIZEROW(i)")
                        for column_index in range(width):
                            extra_headers.append(f"desc:{column_index}(a)")
                    else:
                        pass

                    tower_extra_vectors: List[Tuple[str, int]] = list()
                    tower_extra_matrices: List[Tuple[str, int, int]] = list()
                    if cls is TypTow or cls is ElmTow or cls is ElmVac or cls is ElmAsm:
                        tower_objects: List[TypTow | ElmTow | ElmVac | ElmAsm] = self.typtows if cls is TypTow else (self.elmtows if cls is ElmTow else (self.elmvacs if cls is ElmVac else self.elmasms))
                        for name in cls.pfd_extra_vector_names:
                            width = max((len(tower.pfd_vectors.get(name, list())) for tower in tower_objects), default=0)
                            if width:
                                tower_extra_vectors.append((name, width))
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for index in range(width):
                                    extra_headers.append(f"{name}:{index}(r)")
                            else:
                                pass
                        for name in cls.pfd_extra_matrix_names:
                            rows = max((len(tower.pfd_matrices.get(name, list())) for tower in tower_objects), default=0)
                            columns = max((len(row) for tower in tower_objects
                                           for row in tower.pfd_matrices.get(name, list())), default=0)
                            columns = max(columns, max((tower.pfd_matrix_columns.get(name, 0)
                                                        for tower in tower_objects), default=0))
                            if rows or columns:
                                tower_extra_matrices.append((name, rows, columns))
                                extra_headers.extend((f"{name}:SIZEROW(i)", f"{name}:SIZECOL(i)"))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                            else:
                                pass
                    else:
                        pass

                    equipment_matrix_sizes: List[Tuple[str, int, int]] = list()
                    if cls is ElmTr2:
                        for index, name in enumerate(("mTaps", "coldloadtab2")):
                            rows = max((len((item.mTaps, item.coldloadtab2)[index]) for item in self.elmtr2s), default=0)
                            columns = max((len(row) for item in self.elmtr2s
                                           for row in (item.mTaps, item.coldloadtab2)[index]), default=0)
                            columns = max(columns, max((item.pfd_matrix_columns.get(name, 0) for item in self.elmtr2s), default=0))
                            equipment_matrix_sizes.append((name, rows, columns))
                    elif cls is ElmShnt:
                        rows = max((len(item.mTaps) for item in self.elmshnts), default=0)
                        columns = max((len(row) for item in self.elmshnts for row in item.mTaps), default=0)
                        columns = max(columns, max((item.pfd_matrix_columns.get("mTaps", 0) for item in self.elmshnts), default=0))
                        equipment_matrix_sizes.append(("mTaps", rows, columns))
                    else:
                        pass
                    for name, rows, columns in equipment_matrix_sizes:
                        extra_headers.extend((f"{name}:SIZEROW(i)", f"{name}:SIZECOL(i)"))
                        for row_index in range(rows):
                            for column_index in range(columns):
                                extra_headers.append(f"{name}:{row_index}:{column_index}(r)")
                    line_coordinate_rows: int = 0
                    line_coordinate_columns: int = 0
                    line_tmat_rows: int = 0
                    line_tmat_columns: int = 0
                    if cls is ElmLne:
                        line_coordinate_rows = max((len(item.GPScoords) for item in self.elmlnes), default=0)
                        line_coordinate_columns = max((len(row) for item in self.elmlnes for row in item.GPScoords), default=0)
                        for row_index in range(line_coordinate_rows):
                            for column_index in range(line_coordinate_columns):
                                extra_headers.append(f"GPScoords:{row_index}:{column_index}(r)")
                        line_tmat_rows = max((len(item.tmat) for item in self.elmlnes), default=0)
                        line_tmat_columns = max((len(row) for item in self.elmlnes for row in item.tmat), default=0)
                        line_tmat_columns = max(line_tmat_columns, max((item.tmat_SIZECOL for item in self.elmlnes), default=0))
                        extra_headers.extend(("tmat:SIZEROW(i)", "tmat:SIZECOL(i)"))
                        for row_index in range(line_tmat_rows):
                            for column_index in range(line_tmat_columns):
                                extra_headers.append(f"tmat:{row_index}:{column_index}(r)")
                    else:
                        pass
                    station_reference_width: int = 0
                    station_shunt_width: int = 0
                    if cls is ElmStactrl:
                        station_reference_width = max((len(item.psym) for item in self.elmstactrls), default=0)
                        station_shunt_width = max((len(item.pshunts) for item in self.elmstactrls), default=0)
                        extra_headers.append("psym:SIZEROW(i)")
                        for index in range(station_reference_width):
                            extra_headers.append(f"psym:{index}(p)")
                        extra_headers.append("pshunts:SIZEROW(i)")
                        for index in range(station_shunt_width):
                            extra_headers.append(f"pshunts:{index}(p)")
                    else:
                        pass
                    generator_reference_widths: List[int] = list()
                    if cls in (ElmSym, ElmGenstat, ElmAsm):
                        generators: List[ElmSym | ElmGenstat | ElmAsm] = self.elmsyms if cls is ElmSym else (self.elmgenstats if cls is ElmGenstat else self.elmasms)
                        for index, name in enumerate(("pCharYrMW", "pCharYrWS")):
                            width = max((len((item.pCharYrMW, item.pCharYrWS)[index]) for item in generators), default=0)
                            generator_reference_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(p)")
                    else:
                        pass
                    protection_vector_widths: List[int] = list()
                    if cls is ElmBoundary:
                        for index, name in enumerate(("iorient", "cubicles")):
                            width = max((len((item.iorient, item.cubicles)[index]) for item in self.elmboundaries), default=0)
                            protection_vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                tpe = "r" if index == 0 else "p"
                                extra_headers.append(f"{name}:{column_index}({tpe})")
                    elif cls is ElmRelay:
                        width = max((len(item.pelm) for item in self.elmrelays), default=0)
                        protection_vector_widths.append(width)
                        extra_headers.append("pelm:SIZEROW(i)")
                        for column_index in range(width):
                            extra_headers.append(f"pelm:{column_index}(p)")
                    else:
                        pass
                    model_type_widths: List[int] = list()
                    if cls is TypMdl:
                        for name in TypMdl.pfd_vector_names:
                            width = max((len(item.pfd_vectors.get(name, list())) for item in self.typmdls), default=0)
                            model_type_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(r)")
                        for name in TypMdl.pfd_text_vector_names:
                            width = max((len(item.pfd_text_vectors.get(name, list())) for item in self.typmdls), default=0)
                            model_type_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for index in range(width):
                                extra_headers.append(f"{name}:{index}(a)")
                        width = max((len(item.applyLocalInit) for item in self.typmdls), default=0)
                        model_type_widths.append(width)
                        extra_headers.append("applyLocalInit:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"applyLocalInit:{index}(i)")
                        width = max((len(item.blockTypeRef) for item in self.typmdls), default=0)
                        model_type_widths.append(width)
                        extra_headers.append("blockTypeRef:SIZEROW(i)")
                        for index in range(width):
                            extra_headers.append(f"blockTypeRef:{index}(p)")
                    else:
                        pass
                    frequency_widths: List[int] = list()
                    if cls is ComFrequency:
                        for index, name in enumerate(ComFrequency.pfd_reference_names):
                            width = max((len((item.inputRes, item.inputElt)[index]) for item in self.comfrequencys), default=0)
                            frequency_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                extra_headers.append(f"{name}:{column_index}(p)")
                    else:
                        pass
                    model_array_width: int = 0
                    if cls is ElmMdl:
                        model_array_width = max((len(item.arrayObject) for item in self.elmmdls), default=0)
                        extra_headers.append("arrayObject:SIZEROW(i)")
                        for column_index in range(model_array_width):
                            extra_headers.append(f"arrayObject:{column_index}(p)")
                    else:
                        pass
                    composite_vector_widths: List[int] = list()
                    if cls is ElmComp:
                        for index, name in enumerate(("pblk", "pelm", "contents")):
                            width = max((len((item.pblk, item.pelm, item.contents)[index]) for item in self.elmcomps), default=0)
                            composite_vector_widths.append(width)
                            extra_headers.append(f"{name}:SIZEROW(i)")
                            for column_index in range(width):
                                tpe = "a" if name == "contents" else "p"
                                extra_headers.append(f"{name}:{column_index}({tpe})")
                    else:
                        pass
                    block_equation_width: int = 0
                    if cls is BlkDef:
                        block_equation_width = max((len(item.pfd_equations.split("\n")) if item.pfd_equations is not None
                                                    else len(item.equations_raw) for item in self.blkdefs), default=0)
                        extra_headers.append("sAddEquat:SIZEROW(i)")
                        for index in range(block_equation_width):
                            extra_headers.append(f"sAddEquat:{index}(a)")
                    else:
                        pass
                    type_extra_vectors: List[Tuple[str, int]] = list()
                    if cls in (TypTr2, TypTr3, TypSym, ElmSym, ElmStactrl, ElmGenstat, ElmLne, ElmShnt, ElmScap, ElmSind, TypAsmo, ElmAsm, TypSwitch):
                        type_objects: List[DGSElement] = objects
                        for name in cls.pfd_vector_names:
                            width = max((len(item.pfd_vectors.get(name, list())) for item in type_objects), default=0)
                            if cls is ElmStactrl and name == "vqq":
                                width = max(width, max((len(item.vqq) for item in self.elmstactrls), default=0))
                            elif cls is ElmSym and name in ("cap_P", "cap_Qmn", "cap_Qmx"):
                                position: int = ("cap_P", "cap_Qmn", "cap_Qmx").index(name)
                                width = max(width, max((len((item.cap_P, item.cap_Qmn, item.cap_Qmx)[position])
                                                        for item in self.elmsyms), default=0))
                            elif cls is TypSym and name in ("satv", "satse", "satvq", "satseq"):
                                position = ("satv", "satse", "satvq", "satseq").index(name)
                                width = max(width, max((len((item.saturation_voltage_points, item.saturation_excitation_points,
                                                             item.saturation_q_voltage_points, item.saturation_q_excitation_points)[position])
                                                        for item in self.typsyms), default=0))
                            else:
                                pass
                            if width:
                                type_extra_vectors.append((name, width))
                                extra_headers.append(f"{name}:SIZEROW(i)")
                                for index in range(width):
                                    extra_headers.append(f"{name}:{index}(r)")
                            else:
                                pass
                    else:
                        pass

                    header = "$$" + cls.element_type + ";" + ";".join(
                        f"{prop.name}({prop.dgs_type})"
                        for prop in output_properties
                    )
                    if extra_headers:
                        header += ";" + ";".join(extra_headers)
                    else:
                        pass
                    f.write(header + "\n")

                    comment = "*" * 80 + "\n"
                    for prp in output_properties:
                        comment += f"* {prp.name}: {prp.dgs_type}: {prp.description}\n"

                    comment += "*" * 80
                    f.write(comment + "\n")

                    for obj in objects:
                        if isinstance(obj, ElmLne) and obj.GPScoords:
                            obj.GPScoords_SIZEROW = len(obj.GPScoords)
                            obj.GPScoords_SIZECOL = max((len(row) for row in obj.GPScoords), default=0)
                        else:
                            pass
                        serialized_line: str = obj.to_dgs_line()
                        if isinstance(obj, (TypCt, TypVt)):
                            original_values: List[str] = next(csv.reader(io.StringIO(serialized_line), delimiter=";"))
                            scalar_values: List[str] = [value for prop, value in zip(cls.properties_list, original_values)
                                                        if prop in output_properties]
                            instrument_vectors: tuple = (obj.primtaps, obj.sectaps) if isinstance(obj, TypCt) else (obj.primtaps,)
                            for vector, width in zip(instrument_vectors, instrument_tap_widths):
                                scalar_values.append(str(len(vector)))
                                for index in range(width):
                                    scalar_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            instrument_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(instrument_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(scalar_values)
                            serialized_line = instrument_buffer.getvalue()[:-1]
                        elif isinstance(obj, ChaVec):
                            original_values: List[str] = next(csv.reader(io.StringIO(serialized_line), delimiter=";"))
                            scalar_values: List[str] = [value for prop, value in zip(cls.properties_list, original_values)
                                                        if prop in output_properties]
                            characteristic_values: List[float | None] = obj.vector
                            if not characteristic_values and obj.vector_SIZEROW > 0:
                                characteristic_values = [obj.vector_0, obj.vector_1, obj.vector_2][:obj.vector_SIZEROW]
                            else:
                                pass
                            scalar_values.append(str(len(characteristic_values)))
                            for index in range(characteristic_width):
                                scalar_values.append(str(characteristic_values[index]) if index < len(characteristic_values)
                                                     and characteristic_values[index] is not None else "")
                            characteristic_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(characteristic_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(scalar_values)
                            serialized_line = characteristic_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntGrf):
                            original_values: List[str] = next(csv.reader(io.StringIO(serialized_line), delimiter=";"))
                            scalar_values: List[str] = [value for prop, value in zip(cls.properties_list, original_values)
                                                        if prop in output_properties]
                            graphic_attributes: List[str] = obj.sAttr
                            if not graphic_attributes and obj.sAttr_SIZEROW > 0:
                                graphic_attributes = [obj.sAttr_0, obj.sAttr_1, obj.sAttr_2][:obj.sAttr_SIZEROW]
                            else:
                                pass
                            graphic_values: List[str] = [str(len(graphic_attributes))]
                            for index in range(graphic_attribute_width):
                                graphic_values.append(graphic_attributes[index] if index < len(graphic_attributes) else "")
                            graphic_buffer: io.StringIO = io.StringIO(newline="")
                            scalar_values.extend(graphic_values)
                            csv.writer(graphic_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(scalar_values)
                            serialized_line = graphic_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypTow):
                            original_values: List[str] = next(csv.reader(io.StringIO(serialized_line), delimiter=";"))
                            scalar_values: List[str] = [value for prop, value in zip(cls.properties_list, original_values)
                                                        if prop in output_properties]
                            scalar_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(scalar_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(scalar_values)
                            serialized_line = scalar_buffer.getvalue()[:-1]
                            extra_values = list()
                            for vector, width in zip((obj.pcond_e, obj.pcond_c, obj.nphas, obj.ktrto), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for matrix, declared_columns, (rows, columns) in zip(
                                    (obj.xy_e, obj.xy_c, obj.R_c0, obj.X_c0, obj.R_c1, obj.X_c1, obj.B_c0, obj.B_c1, obj.G_c0, obj.G_c1),
                                    (obj.xy_e_SIZECOL, obj.xy_c_SIZECOL, obj.R_c0_SIZECOL, obj.X_c0_SIZECOL, obj.R_c1_SIZECOL,
                                     obj.X_c1_SIZECOL, obj.B_c0_SIZECOL, obj.B_c1_SIZECOL, obj.G_c0_SIZECOL, obj.G_c1_SIZECOL), rating_matrix_sizes):
                                extra_values.append(str(len(matrix)))
                                extra_values.append(str(max(declared_columns, max((len(row) for row in matrix), default=0))))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        extra_values.append(str(matrix[row_index][column_index])
                                                            if row_index < len(matrix) and column_index < len(matrix[row_index]) else "")
                            for lines, width in zip((obj.pfd_description.split("\n") if obj.pfd_description else list(),
                                                     obj.pfd_metadata_version.split("\n") if obj.pfd_metadata_version else list(),
                                                     obj.pfd_metadata_key.split("\n") if obj.pfd_metadata_key else list(),
                                                     obj.pfd_metadata_change_log.split("\n") if obj.pfd_metadata_change_log else list(),
                                                     obj.pfd_description_components), tower_text_widths):
                                extra_values.append(str(len(lines)))
                                for index in range(width):
                                    extra_values.append(lines[index] if index < len(lines) else "")
                            tower_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(tower_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + tower_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypCabsys):
                            original_values: List[str] = next(csv.reader(io.StringIO(serialized_line), delimiter=";"))
                            scalar_values: List[str] = [value for prop, value in zip(cls.properties_list, original_values)
                                                        if prop.name.split(':', 1)[0]
                                                        not in ("pcab_c", "nphas", "xy_c", "dInom")]
                            scalar_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(scalar_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(scalar_values)
                            serialized_line = scalar_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, RelLslogic):
                            # Pad each vector to the shared header without changing its declared length.
                            extra_values: List[str] = list()
                            for vector, width in zip((obj.shed, obj.Tbreak, obj.iout, obj.pLoad), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, RelLogic):
                            extra_values = list()
                            for vector, width in zip((obj.iout, obj.pSwitch), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, RelLogdip):
                            extra_values = list()
                            for vector, width in zip((obj.iout, obj.pSwitch), vector_widths[:2]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip((obj.sTripsig, obj.sLogic), vector_widths[2:]):
                                logic_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(logic_lines)))
                                for index in range(width):
                                    extra_values.append(logic_lines[index] if index < len(logic_lines) else "")
                            logic_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(logic_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + logic_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypLogdip):
                            extra_values = list()
                            for value, width in zip((obj.sInput, obj.sOutput, obj.sOutTrip, obj.sDefLogic),
                                                    vector_widths):
                                logic_lines = value.split("\n") if value else list()
                                extra_values.append(str(len(logic_lines)))
                                for index in range(width):
                                    extra_values.append(logic_lines[index] if index < len(logic_lines) else "")
                            logic_buffer = io.StringIO(newline="")
                            csv.writer(logic_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + logic_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypChar):
                            extra_values = list()
                            for vector, width in zip((obj.pcharac, obj.prcharac), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, TypToc):
                            extra_values = list()
                            for vector, width in zip((obj.pcharac, obj.prcharac), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, SetLevelvis):
                            extra_values = list()
                            for vector, width in zip((obj.rPrioCols, obj.rPrioScals), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, IntGrflayer):
                            extra_values = list()
                            for vector, width in zip((obj.loadGenPrioColsR, obj.loadGenPrioScalsR), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, (VisTitle, VisButton, VisLegend)):
                            extra_values = list()
                            for index in range(4):
                                if index < len(obj.Position) and obj.Position[index] is not None:
                                    extra_values.append(str(obj.Position[index]))
                                else:
                                    extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, SetTitm):
                            bitmap_lines: List[str] = obj.tit_bmp.split("\n") if obj.tit_bmp else list()
                            extra_values = [str(len(bitmap_lines))]
                            for index in range(vector_widths[0]):
                                extra_values.append(bitmap_lines[index] if index < len(bitmap_lines) else "")
                            bitmap_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(bitmap_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + bitmap_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntScheme):
                            extra_values = list()
                            for value, width in zip((obj.desc, obj.sRepres), vector_widths):
                                scheme_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(scheme_lines)))
                                for index in range(width):
                                    extra_values.append(scheme_lines[index] if index < len(scheme_lines) else "")
                            scheme_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(scheme_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + scheme_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntSym):
                            extra_values = list()
                            for vector, width in zip((obj.rX, obj.rY), vector_widths[:2]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            symbol_lines: List[str] = obj.sGeos.split("\n") if obj.sGeos else list()
                            extra_values.append(str(len(symbol_lines)))
                            for index in range(vector_widths[2]):
                                extra_values.append(symbol_lines[index] if index < len(symbol_lines) else "")
                            symbol_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(symbol_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + symbol_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntPrjfolder):
                            folder_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values = [str(len(folder_lines))]
                            for index in range(vector_widths[0]):
                                extra_values.append(folder_lines[index] if index < len(folder_lines) else "")
                            folder_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(folder_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + folder_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntSstage):
                            stage_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values = [str(len(stage_lines))]
                            for index in range(vector_widths[0]):
                                extra_values.append(stage_lines[index] if index < len(stage_lines) else "")
                            stage_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(stage_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + stage_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntEvt):
                            description_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values = [str(len(description_lines))]
                            for index in range(vector_widths[0]):
                                extra_values.append(description_lines[index] if index < len(description_lines) else "")
                            description_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(description_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + description_buffer.getvalue()[:-1]
                        elif isinstance(obj, ComDpl):
                            extra_values = list()
                            for value, width in zip((obj.typemetadata_version, obj.typemetadata_key, obj.typemetadata_changeLog,
                                                     obj.xDesc, obj.xScript, obj.xNotes), vector_widths[:6]):
                                dpl_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(dpl_lines)))
                                for index in range(width):
                                    extra_values.append(dpl_lines[index] if index < len(dpl_lines) else "")
                            for vector, width in zip((obj.obj_name, obj.obj_desc, obj.IntType,
                                                      obj.IntName, obj.IntExpr, obj.IntUnit,
                                                      obj.IntDesc, obj.IntResType, obj.IntResName,
                                                      obj.IntResExpr, obj.IntResDynModPar, obj.IntResUnit,
                                                      obj.IntResDesc), vector_widths[6:19]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            extra_values.append(str(len(obj.obj_id)))
                            for index in range(vector_widths[19]):
                                if index < len(obj.obj_id) and obj.obj_id[index] is not None:
                                    extra_values.append(str(obj.obj_id[index]))
                                else:
                                    extra_values.append("")
                            dpl_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(dpl_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + dpl_buffer.getvalue()[:-1]
                        elif isinstance(obj, ComPython):
                            extra_values = list()
                            for value, width in zip((obj.typemetadata_version, obj.typemetadata_key, obj.typemetadata_changeLog,
                                                     obj.xScript, obj.xDesc, obj.xNotes), vector_widths[:6]):
                                python_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(python_lines)))
                                for index in range(width):
                                    extra_values.append(python_lines[index] if index < len(python_lines) else "")
                            for vector, width in zip((obj.IntType, obj.IntName, obj.IntExpr, obj.IntUnit, obj.IntDesc,
                                                      obj.obj_name, obj.obj_desc, obj.IntResType, obj.IntResName,
                                                      obj.IntResExpr, obj.IntResUnit, obj.IntResDesc), vector_widths[6:18]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            extra_values.append(str(len(obj.obj_id)))
                            for index in range(vector_widths[18]):
                                if index < len(obj.obj_id) and obj.obj_id[index] is not None:
                                    extra_values.append(str(obj.obj_id[index]))
                                else:
                                    extra_values.append("")
                            python_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(python_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + python_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntFormsel):
                            extra_values = list()
                            for value, width in zip((obj.otar_bas_s, obj.otar_ldf_s, obj.otar_ldf_r,
                                                     obj.otar_shc_s, obj.otar_shc_r, obj.otar_pro_s,
                                                     obj.otar_pro_r, obj.otar_hrm_s, obj.otar_hrm_r,
                                                     obj.otar_rms_s, obj.otar_rms_r, obj.otar_emt_r,
                                                     obj.otar_opf_s, obj.otar_opf_r, obj.otar_shcf_s,
                                                     obj.otar_shcf_r, obj.otar_rel_s, obj.otar_sans_s,
                                                     obj.otar_sans_r, obj.otar_s613_s), vector_widths[:20]):
                                selection_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(selection_lines)))
                                for index in range(width):
                                    extra_values.append(selection_lines[index] if index < len(selection_lines) else "")
                            for vector, width in zip((obj.form_bas_s, obj.form_ldf_s, obj.form_ldf_r,
                                                      obj.form_shc_s, obj.form_shc_r, obj.form_pro_s,
                                                      obj.form_pro_r, obj.form_hrm_s, obj.form_hrm_r,
                                                      obj.form_rms_s, obj.form_rms_r, obj.form_emt_r,
                                                      obj.form_opf_s, obj.form_opf_r, obj.form_shcf_s,
                                                      obj.form_shcf_r, obj.all_forms, obj.brc_forms,
                                                      obj.nod_forms, obj.form_this, obj.form_rel_s,
                                                      obj.form_sans_s, obj.form_sans_r, obj.form_s613_s), vector_widths[20:]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            selection_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(selection_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + selection_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntForm):
                            format_lines: List[str] = obj.lstr.split("\n") if obj.lstr else list()
                            extra_values = [str(len(format_lines))]
                            for index in range(vector_widths[0]):
                                if index < len(format_lines):
                                    extra_values.append(format_lines[index])
                                else:
                                    extra_values.append("")
                            format_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(format_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + format_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntMon):
                            extra_values = [str(len(obj.vars))]
                            for index in range(vector_widths[0]):
                                if index < len(obj.vars):
                                    extra_values.append(obj.vars[index])
                                else:
                                    extra_values.append("")
                            monitor_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(monitor_buffer, delimiter=";", lineterminator="\n").writerow(extra_values)
                            serialized_line += ";" + monitor_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypRelay):
                            extra_values = list()
                            for vector, width in zip((obj.pblk, obj.ptyp), vector_widths[:2]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip((obj.typemetadata_version, obj.typemetadata_key,
                                                     obj.typemetadata_changeLog, obj.sCopyright, obj.desc),
                                                    vector_widths[2:]):
                                relay_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(relay_lines)) if value is not None else "*")
                                for index in range(width):
                                    extra_values.append(relay_lines[index] if index < len(relay_lines) else "")
                            relay_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(relay_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + relay_buffer.getvalue()[:-1]
                        elif isinstance(obj, ElmPvsys):
                            extra_values = list()
                            for vector, width in zip(obj.numeric_vectors(), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComPfdimport):
                            extra_values = [str(len(obj.cbFileImports)) if obj.cbFileImports is not None else "*"]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.cbFileImports[index]) if obj.cbFileImports is not None and index < len(obj.cbFileImports) and obj.cbFileImports[index] is not None else "")
                            extra_values.append(str(len(obj.fileNames)) if obj.fileNames is not None else "*")
                            for index in range(vector_widths[1]):
                                extra_values.append(obj.fileNames[index] if obj.fileNames is not None and index < len(obj.fileNames) else "")
                            import_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(import_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + import_buffer.getvalue()[:-1]
                        elif isinstance(obj, SetTabgroup):
                            extra_values = [str(len(obj.tabSet))]
                            for index in range(vector_widths[0]):
                                extra_values.append(obj.tabSet[index] if index < len(obj.tabSet) and obj.tabSet[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComSh):
                            extra_values = [str(len(obj.pSelGen))]
                            for index in range(vector_widths[0]):
                                extra_values.append(obj.pSelGen[index] if index < len(obj.pSelGen) and obj.pSelGen[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ElmShntctrl):
                            extra_values = [str(len(obj.pcap))]
                            for index in range(vector_widths[0]):
                                extra_values.append(obj.pcap[index] if index < len(obj.pcap) and obj.pcap[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, TypAsm):
                            extra_values = list()
                            for vector, width in zip((obj.rrttb, obj.x1stb, obj.x2stb), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComRel3):
                            extra_values = [str(len(obj.restoration))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.restoration[index]) if index < len(obj.restoration) and obj.restoration[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, TriTime):
                            extra_values = list()
                            for vector, width in zip((obj.scale, obj.scaleUTC), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            time_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(time_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + time_buffer.getvalue()[:-1]
                        elif isinstance(obj, SetPrj):
                            extra_values = list()
                            for vector, width in zip((obj.sSubstTyp, obj.sSiteTypes), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            project_settings_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(project_settings_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + project_settings_buffer.getvalue()[:-1]
                        elif isinstance(obj, ElmFile):
                            extra_values = list()
                            for vector, width in zip((obj.icol, obj.afac, obj.bfac, obj.object), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, SetColours):
                            extra_values = list()
                            for vector, width in zip(obj.vectors(), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            extra_values.append(str(len(obj.pBoundary)))
                            for index in range(vector_widths[-1]):
                                extra_values.append(obj.pBoundary[index] if index < len(obj.pBoundary) and obj.pBoundary[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, SetColscheme):
                            extra_values = list()
                            for vector, width in zip((obj.energizing, obj.alarm, obj.colouring, obj.udefColouring), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComPfdexport):
                            extra_values = list()
                            for vector, width in zip((obj.versionExport, obj.g_objects, obj.versionVersion), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for vector, width in zip((obj.cbFileExports, obj.fileNames), vector_widths[3:]):
                                extra_values.append(str(len(vector)) if vector is not None else "*")
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if vector is not None and index < len(vector) and vector[index] is not None else "")
                            export_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(export_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + export_buffer.getvalue()[:-1]
                        elif isinstance(obj, (ComCosim, ComCosimsetup)):
                            extra_values = list()
                            for vector, width in zip(obj.numeric_vectors(), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for vector, width in zip(obj.reference_vectors(), vector_widths[len(obj.numeric_names):]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComIdent):
                            extra_values = list()
                            for vector, width in zip((obj.tmpVals, obj.imode, obj.init, obj.imode_ldf,
                                                      obj.init_ldf, obj.pelm, obj.pelm_ldf), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, FunDistest):
                            extra_values = [str(len(obj.tmpVals))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.tmpVals[index]) if index < len(obj.tmpVals) and obj.tmpVals[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, IntColpalette):
                            extra_values = [str(len(obj.colours))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.colours[index]) if index < len(obj.colours) and obj.colours[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ElmCompare):
                            extra_values = list()
                            for vector, width in zip((obj.qz, obj.tmpVals), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComDiff):
                            extra_values = list()
                            for vector, width in zip((obj.deltaval, obj.deltacol), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComHldf):
                            extra_values = list()
                            for vector, width in zip((obj.hrm_userdef1, obj.alpha_userdef1,
                                                      obj.hrm_userdef2, obj.alpha_userdef2), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, IntVec):
                            extra_values = [str(len(obj.V))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.V[index]) if index < len(obj.V) and obj.V[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComSimoutage):
                            extra_values = list()
                            for vector, width in zip((obj.studyTime, obj.bIgnoreTime, obj.timePhases), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComImport):
                            extra_values = list()
                            for vector, width in zip((obj.generalKey, obj.generalValue), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            import_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(import_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + import_buffer.getvalue()[:-1]
                        elif isinstance(obj, ComExport):
                            extra_values = list()
                            for vector, width in zip((obj.generalKey, obj.generalValue), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            export_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(export_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + export_buffer.getvalue()[:-1]
                        elif isinstance(obj, ComReport):
                            extra_values = list()
                            for vector, width in zip((obj.vecReports, obj.fltGroupings, obj.custFilters,
                                                      obj.paramsReport, obj.dependencyObj), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ComRes):
                            extra_values = list()
                            for vector, width in zip((obj.element, obj.resultobj), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, IntPrj):
                            extra_values = [str(len(obj.share_a))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.share_a[index]) if index < len(obj.share_a) and obj.share_a[index] is not None else "")
                            for vector, width in zip((obj.share_g, obj.project_id, obj.version_id), vector_widths[1:4]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            for vector, width in zip((obj.project_mapped, obj.fkey_prefix), vector_widths[4:]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            project_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(project_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + project_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntCase):
                            extra_values = list()
                            for vector, width in zip((obj.toolbars, obj.toolboxgroups, obj.toolboxes), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, TypRec):
                            extra_values = list()
                            for vector, width in zip((obj.Im_iv, obj.Vm_iv), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, ElmSecctrl):
                            extra_values = [str(len(obj.vpp))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.vpp[index]) if index < len(obj.vpp) and obj.vpp[index] is not None else "")
                            extra_values.append(str(len(obj.psym)))
                            for index in range(vector_widths[1]):
                                extra_values.append(obj.psym[index] if index < len(obj.psym) and obj.psym[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, TriFreq):
                            extra_values = [str(len(obj.scale))]
                            for index in range(vector_widths[0]):
                                extra_values.append(str(obj.scale[index]) if index < len(obj.scale) and obj.scale[index] is not None else "")
                            scale_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values.append(str(len(scale_lines)))
                            for index in range(vector_widths[1]):
                                extra_values.append(scale_lines[index] if index < len(scale_lines) else "")
                            scale_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(scale_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + scale_buffer.getvalue()[:-1]
                        elif isinstance(obj, TriDisc):
                            extra_values = list()
                            for value, width in zip((obj.cases, obj.desc), vector_widths):
                                scale_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(scale_lines)))
                                for index in range(width):
                                    extra_values.append(scale_lines[index] if index < len(scale_lines) else "")
                            scale_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(scale_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + scale_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntQpcurve):
                            extra_values = list()
                            for vector, width in zip((obj.P, obj.Q, obj.Ppu, obj.Qpu), vector_widths[:4]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for value, width in zip((obj.pfd_desc, obj.cimRdfId), vector_widths[4:]):
                                curve_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(curve_lines)))
                                for index in range(width):
                                    extra_values.append(curve_lines[index] if index < len(curve_lines) else "")
                            curve_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(curve_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + curve_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntMat):
                            extra_values = [str(len(obj.matrix)), str(max((len(row) for row in obj.matrix), default=0))]
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.matrix) and column_index < len(obj.matrix[row_index])
                                            and obj.matrix[row_index][column_index] is not None):
                                        extra_values.append(str(obj.matrix[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip((obj.pfd_row_labels, obj.pfd_column_labels), vector_widths):
                                label_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(label_lines)))
                                for index in range(width):
                                    extra_values.append(label_lines[index] if index < len(label_lines) else "")
                            matrix_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(matrix_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + matrix_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntQlim):
                            extra_values = list()
                            curve_vectors = (obj.cap_P or (obj.active_power if obj.inputmod != 1 else list()),
                                             obj.cap_Qmn or (obj.reactive_power_min if obj.inputmod != 1 else list()),
                                             obj.cap_Qmx or (obj.reactive_power_max if obj.inputmod != 1 else list()),
                                             obj.cap_Ppu or (obj.active_power if obj.inputmod == 1 else list()),
                                             obj.cap_Qmnpu or (obj.reactive_power_min if obj.inputmod == 1 else list()),
                                             obj.cap_Qmxpu or (obj.reactive_power_max if obj.inputmod == 1 else list()),
                                             obj.volevel, obj.volevelpu, obj.psetpoin, obj.psetpoinpu)
                            for vector, width in zip(curve_vectors, vector_widths[:10]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for curve_matrix, (rows, columns) in zip((obj.MatrixQmax, obj.MatQmaxpu, obj.MatrixQmin,
                                                                      obj.MatQminpu), rating_matrix_sizes):
                                extra_values.append(str(len(curve_matrix)))
                                extra_values.append(str(max((len(row) for row in curve_matrix), default=0)))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        if (row_index < len(curve_matrix) and column_index < len(curve_matrix[row_index])
                                                and curve_matrix[row_index][column_index] is not None):
                                            extra_values.append(str(curve_matrix[row_index][column_index]))
                                        else:
                                            extra_values.append("")
                            curve_lines: List[str] = obj.pfd_desc.split("\n") if obj.pfd_desc else list()
                            extra_values.append(str(len(curve_lines)))
                            for index in range(vector_widths[10]):
                                extra_values.append(curve_lines[index] if index < len(curve_lines) else "")
                            curve_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(curve_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + curve_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypHmccur):
                            extra_values = list()
                            for vector, width in zip(obj.vectors(), vector_widths[:len(TypHmccur.vector_names)]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            extra_values.append(str(len(obj.k012mat)))
                            extra_values.append(str(max(obj.k012mat_columns, max((len(row) for row in obj.k012mat), default=0))))
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.k012mat) and column_index < len(obj.k012mat[row_index])
                                            and obj.k012mat[row_index][column_index] is not None):
                                        extra_values.append(str(obj.k012mat[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip(obj.texts(), vector_widths[len(TypHmccur.vector_names):]):
                                text_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(text_lines)))
                                for index in range(width):
                                    extra_values.append(text_lines[index] if index < len(text_lines) else "")
                            harmonic_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(harmonic_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + harmonic_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypCabmult):
                            extra_values = list()
                            for vector, width in zip(obj.vectors(), vector_widths[:len(TypCabmult.vector_names)]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            extra_values.append(str(len(obj.Polar_c)))
                            extra_values.append(str(max((len(row) for row in obj.Polar_c), default=0)))
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.Polar_c) and column_index < len(obj.Polar_c[row_index])
                                            and obj.Polar_c[row_index][column_index] is not None):
                                        extra_values.append(str(obj.Polar_c[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip(obj.texts(), vector_widths[len(TypCabmult.vector_names):]):
                                text_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(text_lines)))
                                for index in range(width):
                                    extra_values.append(text_lines[index] if index < len(text_lines) else "")
                            multicore_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(multicore_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + multicore_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypCab):
                            extra_values = list()
                            for vector, width in zip((obj.materialCond, obj.materialIns), vector_widths[:2]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            physical_description: List[str] = obj.pfd_desc.split("\n") if obj.pfd_desc else list()
                            extra_values.append(str(len(physical_description)))
                            for index in range(vector_widths[2]):
                                extra_values.append(physical_description[index] if index < len(physical_description) else "")
                            for vector, width in zip(obj.source_arrays(), vector_widths[3:]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            physical_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(physical_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + physical_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypCabsys):
                            extra_values = list()
                            for vector, width in zip(obj.vectors(), vector_widths[:len(TypCabsys.vector_names)]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for cable_matrix, (rows, columns) in zip((obj.coordinates(), obj.Polar_c), rating_matrix_sizes):
                                extra_values.append(str(len(cable_matrix)))
                                extra_values.append(str(max((len(row) for row in cable_matrix), default=0)))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        if (row_index < len(cable_matrix) and column_index < len(cable_matrix[row_index])
                                                and cable_matrix[row_index][column_index] is not None):
                                            extra_values.append(str(cable_matrix[row_index][column_index]))
                                        else:
                                            extra_values.append("")
                            cable_references: List[str | None] = obj.cable_references()
                            extra_values.append(str(len(cable_references)))
                            for index in range(vector_widths[-2]):
                                extra_values.append(cable_references[index] if index < len(cable_references) and cable_references[index] is not None else "")
                            description_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values.append(str(len(description_lines)))
                            for index in range(vector_widths[-1]):
                                extra_values.append(description_lines[index] if index < len(description_lines) else "")
                            cable_type_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(cable_type_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + cable_type_buffer.getvalue()[:-1]
                        elif isinstance(obj, ElmTow):
                            extra_values = list()
                            for vector, width in zip((obj.pGeo, obj.pCon_e, obj.plines, obj.pCon_c,
                                                      obj.dpolar, obj.dphasing, obj.ctransp), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            description_lines: List[str] = obj.pfd_description.split("\n") if obj.pfd_description else list()
                            extra_values.append(str(len(description_lines)))
                            for index in range(tower_text_widths[0]):
                                extra_values.append(description_lines[index] if index < len(description_lines) else "")
                            tower_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(tower_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + tower_buffer.getvalue()[:-1]
                        elif isinstance(obj, ElmCabsys):
                            extra_values = list()
                            for vector, width in zip(obj.vectors(), vector_widths[:len(ElmCabsys.vector_names)]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for cable_matrix, (rows, columns) in zip(obj.matrices(), rating_matrix_sizes):
                                extra_values.append(str(len(cable_matrix)))
                                extra_values.append(str(max((len(row) for row in cable_matrix), default=0)))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        if (row_index < len(cable_matrix) and column_index < len(cable_matrix[row_index])
                                                and cable_matrix[row_index][column_index] is not None):
                                            extra_values.append(str(cable_matrix[row_index][column_index]))
                                        else:
                                            extra_values.append("")
                            extra_values.append(str(len(obj.plines)))
                            for index in range(vector_widths[-2]):
                                extra_values.append(obj.plines[index] if index < len(obj.plines) and obj.plines[index] is not None else "")
                            cable_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values.append(str(len(cable_lines)))
                            for index in range(vector_widths[-1]):
                                extra_values.append(cable_lines[index] if index < len(cable_lines) else "")
                            cable_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(cable_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + cable_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntThrating):
                            extra_values = list()
                            for vector, width in zip((obj.preload, obj.duration, obj.configTa, obj.configWind,
                                                      obj.configSolar), vector_widths[:5]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for rating_matrix, (rows, columns) in zip((obj.MyMatrix, obj.contRatMat), rating_matrix_sizes):
                                extra_values.append(str(len(rating_matrix)))
                                extra_values.append(str(max((len(row) for row in rating_matrix), default=0)))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        if (row_index < len(rating_matrix) and column_index < len(rating_matrix[row_index])
                                                and rating_matrix[row_index][column_index] is not None):
                                            extra_values.append(str(rating_matrix[row_index][column_index]))
                                        else:
                                            extra_values.append("")
                            for value, width in zip((obj.pfd_desc, obj.typemetadata_version, obj.typemetadata_key,
                                                     obj.typemetadata_changeLog), vector_widths[5:]):
                                rating_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(rating_lines)))
                                for index in range(width):
                                    extra_values.append(rating_lines[index] if index < len(rating_lines) else "")
                            rating_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(rating_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + rating_buffer.getvalue()[:-1]
                        elif isinstance(obj, ChaMat):
                            extra_values = [str(len(obj.matrix)), str(max(obj.matrix_SIZECOL, max((len(row) for row in obj.matrix), default=0)))]
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.matrix) and column_index < len(obj.matrix[row_index])
                                            and obj.matrix[row_index][column_index] is not None):
                                        extra_values.append(str(obj.matrix[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip((obj.typemetadata_version, obj.typemetadata_key,
                                                     obj.typemetadata_changeLog, obj.desc), vector_widths):
                                matrix_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(matrix_lines)))
                                for index in range(width):
                                    extra_values.append(matrix_lines[index] if index < len(matrix_lines) else "")
                            matrix_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(matrix_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + matrix_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypChatoc):
                            extra_values = [str(len(obj.vmat)), str(max(obj.vmat_SIZECOL, max((len(row) for row in obj.vmat), default=0)))]
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.vmat) and column_index < len(obj.vmat[row_index])
                                            and obj.vmat[row_index][column_index] is not None):
                                        extra_values.append(str(obj.vmat[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip((obj.typemetadata_version, obj.typemetadata_key,
                                                     obj.typemetadata_changeLog, obj.expr), vector_widths):
                                lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(lines)))
                                for index in range(width):
                                    extra_values.append(lines[index] if index < len(lines) else "")
                            characteristic_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(characteristic_buffer, delimiter=";", lineterminator="\n",
                                       quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + characteristic_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntMonsel):
                            extra_values = [str(len(obj.mon_ptrs))]
                            for index in range(vector_widths[0]):
                                if index < len(obj.mon_ptrs) and obj.mon_ptrs[index] is not None:
                                    extra_values.append(str(obj.mon_ptrs[index]))
                                else:
                                    extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, SetFilt):
                            extra_values = list()
                            for value, width in zip((obj.objset, obj.expr, obj.sInFold, obj.ptrName), vector_widths):
                                filter_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(filter_lines)) if value is not None else "*")
                                for index in range(width):
                                    extra_values.append(filter_lines[index] if index < len(filter_lines) else "")
                            filter_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(filter_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + filter_buffer.getvalue()[:-1]
                        elif isinstance(obj, (ChaPol, TypVtsec, TypBar)):
                            extra_values = list()
                            for value, width in zip((obj.typemetadata_version, obj.typemetadata_key,
                                                     obj.typemetadata_changeLog, obj.desc), vector_widths[:4]):
                                metadata_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(metadata_lines)))
                                for index in range(width):
                                    extra_values.append(metadata_lines[index] if index < len(metadata_lines) else "")
                            if isinstance(obj, (TypFrl, TypFlicker)):
                                for curve, width in zip(obj.curves(), vector_widths[4:]):
                                    extra_values.append(str(len(curve)))
                                    for index in range(width):
                                        extra_values.append(str(curve[index]) if index < len(curve) and curve[index] is not None else "")
                            elif isinstance(obj, TypVtsec):
                                extra_values.append(str(len(obj.sectaps)))
                                for index in range(vector_widths[4]):
                                    if index < len(obj.sectaps) and obj.sectaps[index] is not None:
                                        extra_values.append(str(obj.sectaps[index]))
                                    else:
                                        extra_values.append("")
                            else:
                                pass
                            electrical_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(electrical_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + electrical_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntSubset):
                            extra_values = list()
                            for value, width in zip((obj.desc, obj.paraminfo), vector_widths[:2]):
                                subset_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(subset_lines)))
                                for index in range(width):
                                    extra_values.append(subset_lines[index] if index < len(subset_lines) else "")
                            extra_values.append(str(len(obj.pOpd)))
                            for index in range(vector_widths[2]):
                                if index < len(obj.pOpd) and obj.pOpd[index] is not None:
                                    extra_values.append(str(obj.pOpd[index]))
                                else:
                                    extra_values.append("")
                            subset_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(subset_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + subset_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntRunarrange):
                            arrangement_lines: List[str] = obj.desc.split("\n") if obj.desc else list()
                            extra_values = [str(len(arrangement_lines))]
                            for index in range(vector_widths[0]):
                                extra_values.append(arrangement_lines[index] if index < len(arrangement_lines) else "")
                            extra_values.append(str(len(obj.pOpd)))
                            for index in range(vector_widths[1]):
                                if index < len(obj.pOpd) and obj.pOpd[index] is not None:
                                    extra_values.append(str(obj.pOpd[index]))
                                else:
                                    extra_values.append("")
                            arrangement_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(arrangement_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + arrangement_buffer.getvalue()[:-1]
                        elif isinstance(obj, PltTitle):
                            title_lines: List[str] = obj.titleString.split("\n") if obj.titleString else list()
                            extra_values = [str(len(title_lines))]
                            for index in range(vector_widths[0]):
                                extra_values.append(title_lines[index] if index < len(title_lines) else "")
                            title_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(title_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + title_buffer.getvalue()[:-1]
                        elif isinstance(obj, PltDataseries):
                            numeric_vectors = (obj.curveTableVisible, obj.curveTableNormalise, obj.curveTableNormValue,
                                obj.curveTableAxisIndexY, obj.curveTableNormaliseX, obj.curveTableNormValueX,
                                obj.curveTableAxisIndexX, obj.curveTableColor, obj.curveTableLineStyle,
                                obj.curveTableLineWidth, obj.curveTableSampleMarker, obj.curveTableShape, obj.curveTableFillStyle)
                            text_values = (obj.harmonicStandard, obj.harmonicLimits)
                            text_arrays = (obj.curveVariableStore, obj.curveAngleStore, obj.curveVariableStoreX, obj.curveTableLabel)
                            reference_vectors = (obj.curveTableResultFile, obj.curveTableElement, obj.curveFunctionStore,
                                                 obj.curveTableElementX, obj.discreteBarAxisElements)
                            extra_values = list()
                            for vector, width in zip(numeric_vectors, vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip(text_values, vector_widths[13:15]):
                                series_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(series_lines)))
                                for index in range(width):
                                    extra_values.append(series_lines[index] if index < len(series_lines) else "")
                            for vector, width in zip(text_arrays, vector_widths[15:19]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) else "")
                            for vector, width in zip(reference_vectors, vector_widths[19:]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            series_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(series_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + series_buffer.getvalue()[:-1]
                        elif isinstance(obj, IntSwitching):
                            extra_values = [str(len(obj.MyMatrix)), str(max(obj.matrix_columns, max((len(row) for row in obj.MyMatrix), default=0)))]
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.MyMatrix) and column_index < len(obj.MyMatrix[row_index])
                                            and obj.MyMatrix[row_index][column_index] is not None):
                                        extra_values.append(str(obj.MyMatrix[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            for vector, width in zip((obj.Switches, obj.Faults), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, (VisMeas, VisValue, VisXvalue, VisCursor)):
                            extra_values = list()
                            for index in range(4):
                                extra_values.append(str(obj.Position[index]) if index < len(obj.Position) and obj.Position[index] is not None else "")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, (VisBdia, VisDraw, VisDrawpq, VisEigen, VisFft, VisGrfnet, VisHrm, VisMagndiffplt, VisModbar, VisModphasor, VisOcplot, VisPath, VisPcompdiffplt, VisPdc, VisPlottz, VisSweepplot, VisSwitch, VisText, VisVec, VisVsag, VisBitmap, VisDefcrv)):
                            extra_values = list()
                            for vector, width in zip(obj.numeric_vectors(), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for vector, width in zip(obj.reference_vectors(), vector_widths[len(obj.numeric_names):]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            for index in range(4):
                                extra_values.append(str(obj.Position[index]) if index < len(obj.Position) and obj.Position[index] is not None else "")
                            if extra_values:
                                serialized_line += ";" + ";".join(extra_values)
                            else:
                                pass
                        elif isinstance(obj, (TypLodwecc, TriCont, ComBoundary, EvtTap, ComArcreport, ComStatsim, ComRndest, ComSto, ComAuditreport, SetFeedertools, SetScenariosel, PltVectorplot, PltEigenmode, PltComplexdata, PltEigenvalues)):
                            extra_values = list()
                            for vector, width in zip(obj.numeric_vectors(), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for vector, width in zip(obj.reference_vectors(), vector_widths[len(obj.numeric_names):]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            if extra_values:
                                serialized_line += ";" + ";".join(extra_values)
                            else:
                                pass
                        elif isinstance(obj, VisPlot2):
                            numeric_vectors = (obj.Color, obj.Style, obj.Width, obj.dIsNom, obj.dValNom, obj.cIdx, obj.iPlot)
                            text_values = (obj.Variable, obj.Variablex, obj.userdesc, obj.descx)
                            reference_vectors = (obj.ResFile, obj.pObjs)
                            extra_values = list()
                            for index in range(4):
                                extra_values.append(str(obj.Position[index]) if index < len(obj.Position) and obj.Position[index] is not None else "")
                            for vector, width in zip(numeric_vectors, vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            for value, width in zip(text_values, vector_widths[len(numeric_vectors):]):
                                plot2_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(plot2_lines)))
                                for index in range(width):
                                    extra_values.append(plot2_lines[index] if index < len(plot2_lines) else "")
                            for vector, width in zip(reference_vectors, vector_widths[len(numeric_vectors) + len(text_values):]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    extra_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            plot2_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(plot2_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + plot2_buffer.getvalue()[:-1]
                        elif isinstance(obj, (VisPlot, VisXyplot)):
                            if isinstance(obj, VisPlot):
                                numeric_vectors = (obj.Color, obj.Style, obj.Width, obj.Height, obj.Brush,
                                                   obj.dIsNom, obj.dValNom, obj.cIdx)
                                text_values = (obj.Variable, obj.Objectx, obj.Variablex, obj.userdesc, obj.descx, obj.fullLimits)
                                reference_vectors = (obj.ResFile, obj.funObj, obj.Elements, obj.pObjs)
                            else:
                                numeric_vectors = (obj.x_min, obj.x_max, obj.y_min, obj.y_max, obj.vColor, obj.vStyle,
                                                   obj.vWidth, obj.cIdx, obj.x_off, obj.y_off, obj.dIsNom, obj.dValNom,
                                                   obj.dIsNomX, obj.dValNomX)
                                text_values = (obj.unit, obj.xVar, obj.yVar, obj.userdy, obj.userdx)
                                reference_vectors = (obj.pxObj, obj.pyObj, obj.ResFile)
                            extra_values = list()
                            for index in range(4):
                                if index < len(obj.Position) and obj.Position[index] is not None:
                                    extra_values.append(str(obj.Position[index]))
                                else:
                                    extra_values.append("")
                            for vector, width in zip(numeric_vectors, vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            for value, width in zip(text_values, vector_widths[len(numeric_vectors):]):
                                plot_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(plot_lines)))
                                for index in range(width):
                                    extra_values.append(plot_lines[index] if index < len(plot_lines) else "")
                            for vector, width in zip(reference_vectors, vector_widths[len(numeric_vectors) + len(text_values):]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            plot_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(plot_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + plot_buffer.getvalue()[:-1]
                        elif isinstance(obj, ElmRes):
                            extra_values = list()
                            for value, width in zip((obj.desc, obj.cases, obj.header), vector_widths[:3]):
                                result_lines: List[str] = value.split("\n") if value else list()
                                extra_values.append(str(len(result_lines)))
                                for index in range(width):
                                    extra_values.append(result_lines[index] if index < len(result_lines) else "")
                            for vector, width in zip((obj.pXObjs, obj.pObjs, obj.pObjects, obj.pXObjects), vector_widths[3:]):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            result_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(result_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + result_buffer.getvalue()[:-1]
                        elif isinstance(obj, ComOutage):
                            extra_values = list()
                            for vector, width in zip((obj.IntState, obj.Elms, obj.Nodes, obj.Couplers,
                                                      obj.CouplersClose, obj.Faults, obj.pSWSC), vector_widths):
                                extra_values.append(str(len(vector)))
                                for index in range(width):
                                    if index < len(vector) and vector[index] is not None:
                                        extra_values.append(str(vector[index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        elif isinstance(obj, (RelRecl, TypRecl)):
                            if isinstance(obj, RelRecl):
                                recloser_matrix: List[List[float | None]] = obj.ilogic
                            else:
                                recloser_matrix = obj.ilogicpos
                            extra_values = [str(len(recloser_matrix)),
                                            str(max((len(row) for row in recloser_matrix), default=0))]
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(recloser_matrix)
                                            and column_index < len(recloser_matrix[row_index])
                                            and recloser_matrix[row_index][column_index] is not None):
                                        extra_values.append(str(recloser_matrix[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            if isinstance(obj, TypRecl):
                                block_lines: List[str] = obj.blockid.split("\n") if obj.blockid else list()
                                extra_values.append(str(len(block_lines)))
                                for index in range(vector_widths[0]):
                                    extra_values.append(block_lines[index] if index < len(block_lines) else "")
                            else:
                                pass
                            recloser_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(recloser_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(extra_values)
                            serialized_line += ";" + recloser_buffer.getvalue()[:-1]
                        elif isinstance(obj, TypLogic):
                            extra_values = [str(len(obj.imat)), str(max((len(row) for row in obj.imat), default=0))]
                            for row_index in range(matrix_rows):
                                for column_index in range(matrix_columns):
                                    if (row_index < len(obj.imat) and column_index < len(obj.imat[row_index])
                                            and obj.imat[row_index][column_index] is not None):
                                        extra_values.append(str(obj.imat[row_index][column_index]))
                                    else:
                                        extra_values.append("")
                            serialized_line += ";" + ";".join(extra_values)
                        else:
                            pass
                        if isinstance(obj, (TypTow, ElmTow, ElmVac, ElmAsm)) and (tower_extra_vectors or tower_extra_matrices):
                            tower_extra_values: List[str] = list()
                            for name, width in tower_extra_vectors:
                                tower_vector: List[float] = obj.pfd_vectors.get(name, list())
                                tower_extra_values.append(str(len(tower_vector)))
                                for index in range(width):
                                    tower_extra_values.append(str(tower_vector[index]) if index < len(tower_vector) and tower_vector[index] is not None else "")
                            for name, rows, columns in tower_extra_matrices:
                                tower_matrix: List[List[float]] = obj.pfd_matrices.get(name, list())
                                tower_extra_values.append(str(len(tower_matrix)))
                                tower_extra_values.append(str(max(obj.pfd_matrix_columns.get(name, 0),
                                                                  max((len(row) for row in tower_matrix), default=0))))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        if row_index < len(tower_matrix) and column_index < len(tower_matrix[row_index]) and tower_matrix[row_index][column_index] is not None:
                                            tower_extra_values.append(str(tower_matrix[row_index][column_index]))
                                        else:
                                            tower_extra_values.append("")
                            tower_extra_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(tower_extra_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(tower_extra_values)
                            serialized_line += ";" + tower_extra_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, (ElmTr2, ElmShnt)):
                            equipment_values: List[str] = list()
                            equipment_matrices: tuple = ((obj.mTaps, obj.coldloadtab2) if isinstance(obj, ElmTr2)
                                                        else (obj.mTaps,))
                            for matrix, (name, rows, columns) in zip(equipment_matrices, equipment_matrix_sizes):
                                equipment_values.append(str(len(matrix)))
                                equipment_values.append(str(max(obj.pfd_matrix_columns.get(name, 0),
                                                                max((len(row) for row in matrix), default=0))))
                                for row_index in range(rows):
                                    for column_index in range(columns):
                                        if row_index < len(matrix) and column_index < len(matrix[row_index]) and matrix[row_index][column_index] is not None:
                                            equipment_values.append(str(matrix[row_index][column_index]))
                                        else:
                                            equipment_values.append("")
                            serialized_line += ";" + ";".join(equipment_values)
                        else:
                            pass
                        if isinstance(obj, ElmLne) and line_coordinate_rows and line_coordinate_columns:
                            coordinate_values: List[str] = list()
                            for row_index in range(line_coordinate_rows):
                                for column_index in range(line_coordinate_columns):
                                    if (row_index < len(obj.GPScoords) and column_index < len(obj.GPScoords[row_index])
                                            and obj.GPScoords[row_index][column_index] is not None):
                                        coordinate_values.append(str(obj.GPScoords[row_index][column_index]))
                                    else:
                                        coordinate_values.append("")
                            serialized_line += ";" + ";".join(coordinate_values)
                        else:
                            pass
                        if isinstance(obj, ElmLne):
                            line_matrix_values: List[str] = [str(len(obj.tmat)),
                                                             str(max(obj.tmat_SIZECOL, max((len(row) for row in obj.tmat), default=0)))]
                            for row_index in range(line_tmat_rows):
                                for column_index in range(line_tmat_columns):
                                    if row_index < len(obj.tmat) and column_index < len(obj.tmat[row_index]) and obj.tmat[row_index][column_index] is not None:
                                        line_matrix_values.append(str(obj.tmat[row_index][column_index]))
                                    else:
                                        line_matrix_values.append("")
                            serialized_line += ";" + ";".join(line_matrix_values)
                        else:
                            pass
                        if isinstance(obj, ElmStactrl):
                            station_values: List[str] = [str(len(obj.psym))]
                            for index in range(station_reference_width):
                                station_values.append(obj.psym[index] if index < len(obj.psym) and obj.psym[index] is not None else "")
                            station_values.append(str(len(obj.pshunts)))
                            for index in range(station_shunt_width):
                                station_values.append(obj.pshunts[index] if index < len(obj.pshunts) and obj.pshunts[index] is not None else "")
                            station_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(station_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(station_values)
                            serialized_line += ";" + station_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, (ElmSym, ElmGenstat, ElmAsm)):
                            generator_values: List[str] = list()
                            for references, width in zip((obj.pCharYrMW, obj.pCharYrWS), generator_reference_widths):
                                generator_values.append(str(len(references)))
                                for index in range(width):
                                    generator_values.append(references[index] if index < len(references) and references[index] is not None else "")
                            generator_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(generator_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(generator_values)
                            serialized_line += ";" + generator_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, (ElmBoundary, ElmRelay)):
                            protection_vectors: tuple = (obj.iorient, obj.cubicles) if isinstance(obj, ElmBoundary) else (obj.pelm,)
                            protection_values: List[str] = list()
                            for vector, width in zip(protection_vectors, protection_vector_widths):
                                protection_values.append(str(len(vector)))
                                for index in range(width):
                                    protection_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            protection_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(protection_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(protection_values)
                            serialized_line += ";" + protection_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, TypMdl):
                            model_type_values: List[str] = list()
                            model_type_vectors: List[list] = [obj.pfd_vectors.get(name, list()) for name in TypMdl.pfd_vector_names]
                            model_type_vectors.extend(obj.pfd_text_vectors.get(name, list()) for name in TypMdl.pfd_text_vector_names)
                            model_type_vectors.append(obj.applyLocalInit)
                            model_type_vectors.append(obj.blockTypeRef)
                            for vector, width in zip(model_type_vectors, model_type_widths):
                                model_type_values.append(str(len(vector)))
                                for index in range(width):
                                    model_type_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            model_type_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(model_type_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(model_type_values)
                            serialized_line += ";" + model_type_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, ComFrequency):
                            frequency_values: List[str] = list()
                            for vector, width in zip((obj.inputRes, obj.inputElt), frequency_widths):
                                frequency_values.append(str(len(vector)))
                                for index in range(width):
                                    frequency_values.append(vector[index] if index < len(vector) and vector[index] is not None else "")
                            frequency_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(frequency_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(frequency_values)
                            serialized_line += ";" + frequency_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, ElmMdl):
                            model_values: List[str] = [str(len(obj.arrayObject))]
                            for index in range(model_array_width):
                                model_values.append(obj.arrayObject[index] if index < len(obj.arrayObject) and obj.arrayObject[index] is not None else "")
                            model_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(model_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(model_values)
                            serialized_line += ";" + model_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, ElmComp):
                            composite_values: List[str] = list()
                            for vector, width in zip((obj.pblk, obj.pelm, obj.contents), composite_vector_widths):
                                composite_values.append(str(len(vector)))
                                for index in range(width):
                                    composite_values.append(str(vector[index]) if index < len(vector) and vector[index] is not None else "")
                            composite_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(composite_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(composite_values)
                            serialized_line += ";" + composite_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, BlkDef):
                            block_lines: List[str] = obj.pfd_equations.split("\n") if obj.pfd_equations is not None else obj.equations_raw
                            block_values: List[str] = [str(len(block_lines))]
                            for index in range(block_equation_width):
                                block_values.append(block_lines[index] if index < len(block_lines) else "")
                            block_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(block_buffer, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL).writerow(block_values)
                            serialized_line += ";" + block_buffer.getvalue()[:-1]
                        else:
                            pass
                        if isinstance(obj, (TypTr2, TypTr3, TypSym, ElmSym, ElmStactrl, ElmGenstat, ElmLne, ElmShnt, ElmScap, ElmSind, TypAsmo, ElmAsm, TypSwitch)) and type_extra_vectors:
                            type_extra_values: List[str] = list()
                            for name, width in type_extra_vectors:
                                type_vector: List[float] = obj.pfd_vectors.get(name, list())
                                if isinstance(obj, ElmStactrl) and name == "vqq":
                                    type_vector = obj.vqq
                                elif isinstance(obj, ElmSym) and name in ("cap_P", "cap_Qmn", "cap_Qmx"):
                                    position = ("cap_P", "cap_Qmn", "cap_Qmx").index(name)
                                    type_vector = (obj.cap_P, obj.cap_Qmn, obj.cap_Qmx)[position]
                                elif isinstance(obj, TypSym) and name in ("satv", "satse", "satvq", "satseq"):
                                    position = ("satv", "satse", "satvq", "satseq").index(name)
                                    type_vector = (obj.saturation_voltage_points, obj.saturation_excitation_points,
                                                   obj.saturation_q_voltage_points, obj.saturation_q_excitation_points)[position]
                                else:
                                    pass
                                type_extra_values.append(str(len(type_vector)))
                                for index in range(width):
                                    type_extra_values.append(str(type_vector[index]) if index < len(type_vector) and type_vector[index] is not None else "")
                            serialized_line += ";" + ";".join(type_extra_values)
                        else:
                            pass
                        if cls is ElmSind and not elm_sind_resistance_declared:
                            serialized_parts: List[str] = split_dgs_line(
                                serialized_line
                            )
                            output_parts: List[str] = list()
                            property_index: int
                            for property_index, prop in enumerate(
                                    cls.properties_list
                            ):
                                if prop.name == "s:Rin":
                                    pass
                                else:
                                    output_parts.append(
                                        serialized_parts[property_index]
                                    )
                            output_parts.extend(serialized_parts[len(cls.properties_list):])
                            row_buffer: io.StringIO = io.StringIO(newline="")
                            csv.writer(row_buffer, delimiter=";", lineterminator="\n").writerow(output_parts)
                            f.write(row_buffer.getvalue())
                        else:
                            f.write(serialized_line + "\n")

                    f.write("\n")

            # Preserve explicitly registered queues even when no typed folder was supplied.
            typed_folder_ids: set[str] = {folder.ID for folder in self.intevts}
            missing_folders: set[str] = self.simulation_event_folders - typed_folder_ids
            if missing_folders:
                f.write("$$IntEvt;FID(a:40);fold_id(p)\n")
                folder_writer = csv.writer(f, delimiter=";", lineterminator="\n")
                for folder_id in sorted(missing_folders):
                    folder_writer.writerow((folder_id, self.event_folder_parents.get(folder_id, None) or ""))
                f.write("\n")
            else:
                pass

            # Tables with different exported columns retain their individual schemas.
            event_groups: Dict[Tuple[DgsEventKind, Tuple[Tuple[str, str], ...]], List[DgsEventDeclaration]] = dict()
            for event in self.events:
                if event.origin == DgsEventOrigin.Table and event.kind is not None:
                    columns: List[Tuple[str, str]] = list()
                    for name in event.fields:
                        if name == "FID" and "ID" in event.fields:
                            pass
                        else:
                            declared_type: str | None = event.field_types.get(name, None)
                            columns.append((name, declared_type if declared_type is not None else event_field_type(name)))
                    group_key: Tuple[DgsEventKind, Tuple[Tuple[str, str], ...]] = (event.kind, tuple(columns))
                    group: List[DgsEventDeclaration] | None = event_groups.get(group_key, None)
                    if group is None:
                        event_groups[group_key] = [event]
                    else:
                        group.append(event)
                else:
                    pass
            for (kind, columns), group in event_groups.items():
                f.write("$$" + kind.value + ";" + ";".join(
                    f"{'FID' if name == 'ID' else name}({column_type})" for name, column_type in columns) + "\n")
                event_writer = csv.writer(f, delimiter=";", lineterminator="\n", quoting=csv.QUOTE_ALL)
                for event in group:
                    event_writer.writerow([event.fields[name] for name, _ in columns])
                f.write("\n")

    def _element_lists_signature(self) -> Tuple[int, ...]:
        """Summarise the element lists so a stale shared index is detected.

        Appending, removing or replacing a list changes its identity or length.

        :return: Identity and length of every element list, in schema order.
        """
        signature: List[int] = list()
        element_list: List[DGSElement]
        for element_list in self._CLASS_TO_LIST.values():
            signature.append(id(element_list))
            signature.append(len(element_list))
        return tuple(signature)

    def get_shared_element_index(self) -> Tuple[Dict[str, DGSElement], List[str]]:
        """Return the circuit's FID index, rebuilding it only after list changes.

        The returned dictionary is shared by every caller and must not be
        modified; copy it before adding or removing entries. For a duplicated
        FID the index keeps the last element in schema order.

        :return: FID lookup without empty identifiers, and the duplicated FIDs.
        """
        signature: Tuple[int, ...] = self._element_lists_signature()
        if self._element_index is None or signature != self._element_index_signature:
            # The lists changed since the last build (or there was none), so
            # walk every element once and remember the shape it was built for.
            element_by_id: Dict[str, DGSElement] = dict()
            duplicates: List[str] = list()
            element: DGSElement
            for element in self.get_all_elements_iter():
                if element.ID == "":
                    pass
                elif element.ID in element_by_id:
                    duplicates.append(element.ID)
                    element_by_id[element.ID] = element
                else:
                    element_by_id[element.ID] = element
            self._element_index = element_by_id
            self._duplicate_element_ids = duplicates
            self._element_index_signature = signature
        else:
            pass
        return self._element_index, self._duplicate_element_ids

    def build_dgs_element_index(self) -> Dict[str, DGSElement]:
        """
        Build an exact FID lookup over every parsed DGS class.

        :return: DGS element lookup keyed by FID, owned by the caller.
        """
        shared_index: Dict[str, DGSElement]
        shared_index, _duplicates = self.get_shared_element_index()
        return dict(shared_index)
