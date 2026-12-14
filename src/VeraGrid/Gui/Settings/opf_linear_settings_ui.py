# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'opf_linear_settings_ui.ui'
##
## Created by: Qt User Interface Compiler version 6.11.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QSpacerItem, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_OpfLinearSettingsWidget(object):
    def setupUi(self, OpfLinearSettingsWidget):
        if not OpfLinearSettingsWidget.objectName():
            OpfLinearSettingsWidget.setObjectName(u"OpfLinearSettingsWidget")
        OpfLinearSettingsWidget.resize(490, 678)
        self.outerGrid_OpfLinearSettingsWidget = QGridLayout(OpfLinearSettingsWidget)
        self.outerGrid_OpfLinearSettingsWidget.setObjectName(u"outerGrid_OpfLinearSettingsWidget")
        self.outerGrid_OpfLinearSettingsWidget.setContentsMargins(9, 9, 9, 9)
        self.headerFrame_OpfLinearSettingsWidget = QFrame(OpfLinearSettingsWidget)
        self.headerFrame_OpfLinearSettingsWidget.setObjectName(u"headerFrame_OpfLinearSettingsWidget")
        self.headerFrame_OpfLinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.headerFrame_OpfLinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.headerLayout_OpfLinearSettingsWidget = QHBoxLayout(self.headerFrame_OpfLinearSettingsWidget)
        self.headerLayout_OpfLinearSettingsWidget.setObjectName(u"headerLayout_OpfLinearSettingsWidget")
        self.headerLayout_OpfLinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.headerIcon_OpfLinearSettingsWidget = QLabel(self.headerFrame_OpfLinearSettingsWidget)
        self.headerIcon_OpfLinearSettingsWidget.setObjectName(u"headerIcon_OpfLinearSettingsWidget")
        self.headerIcon_OpfLinearSettingsWidget.setMinimumSize(QSize(24, 24))
        self.headerIcon_OpfLinearSettingsWidget.setMaximumSize(QSize(24, 24))
        self.headerIcon_OpfLinearSettingsWidget.setPixmap(QPixmap(u":/Icons/icons/dcopf.png"))
        self.headerIcon_OpfLinearSettingsWidget.setScaledContents(False)

        self.headerLayout_OpfLinearSettingsWidget.addWidget(self.headerIcon_OpfLinearSettingsWidget)

        self.headerTitle_OpfLinearSettingsWidget = QLabel(self.headerFrame_OpfLinearSettingsWidget)
        self.headerTitle_OpfLinearSettingsWidget.setObjectName(u"headerTitle_OpfLinearSettingsWidget")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerTitle_OpfLinearSettingsWidget.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.headerTitle_OpfLinearSettingsWidget.setFont(font)

        self.headerLayout_OpfLinearSettingsWidget.addWidget(self.headerTitle_OpfLinearSettingsWidget)


        self.outerGrid_OpfLinearSettingsWidget.addWidget(self.headerFrame_OpfLinearSettingsWidget, 0, 0, 1, 1)

        self.headerLine_OpfLinearSettingsWidget = QFrame(OpfLinearSettingsWidget)
        self.headerLine_OpfLinearSettingsWidget.setObjectName(u"headerLine_OpfLinearSettingsWidget")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.headerLine_OpfLinearSettingsWidget.setPalette(palette1)
        self.headerLine_OpfLinearSettingsWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.headerLine_OpfLinearSettingsWidget.setLineWidth(4)
        self.headerLine_OpfLinearSettingsWidget.setFrameShape(QFrame.Shape.HLine)

        self.outerGrid_OpfLinearSettingsWidget.addWidget(self.headerLine_OpfLinearSettingsWidget, 1, 0, 1, 1)

        self.bodyFrame_OpfLinearSettingsWidget = QFrame(OpfLinearSettingsWidget)
        self.bodyFrame_OpfLinearSettingsWidget.setObjectName(u"bodyFrame_OpfLinearSettingsWidget")
        self.bodyFrame_OpfLinearSettingsWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.bodyFrame_OpfLinearSettingsWidget.setFrameShadow(QFrame.Shadow.Raised)
        self.vlayout_OpfLinearSettingsWidget = QGridLayout(self.bodyFrame_OpfLinearSettingsWidget)
        self.vlayout_OpfLinearSettingsWidget.setObjectName(u"vlayout_OpfLinearSettingsWidget")
        self.vlayout_OpfLinearSettingsWidget.setContentsMargins(0, 0, 0, 0)
        self.groupBox = QFrame(self.bodyFrame_OpfLinearSettingsWidget)
        self.groupBox.setObjectName(u"groupBox")
        font1 = QFont()
        font1.setPointSize(12)
        font1.setBold(False)
        self.groupBox.setFont(font1)
        self.groupBox.setFrameShape(QFrame.Shape.NoFrame)
        self.groupBox.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_18 = QGridLayout(self.groupBox)
        self.gridLayout_18.setObjectName(u"gridLayout_18")
        self.gridLayout_18.setContentsMargins(0, 0, 0, 0)
        self.opfZonalGroupByComboBox = QComboBox(self.groupBox)
        self.opfZonalGroupByComboBox.setObjectName(u"opfZonalGroupByComboBox")
        font2 = QFont()
        font2.setPointSize(10)
        font2.setBold(False)
        self.opfZonalGroupByComboBox.setFont(font2)

        self.gridLayout_18.addWidget(self.opfZonalGroupByComboBox, 4, 1, 1, 2)

        self.label_4 = QLabel(self.groupBox)
        self.label_4.setObjectName(u"label_4")
        self.label_4.setFont(font2)

        self.gridLayout_18.addWidget(self.label_4, 3, 0, 1, 1)

        self.verticalSpacer_18 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_18.addItem(self.verticalSpacer_18, 27, 0, 1, 1)

        self.frame_60 = QFrame(self.groupBox)
        self.frame_60.setObjectName(u"frame_60")
        self.frame_60.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_60.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_3 = QGridLayout(self.frame_60)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.gridLayout_3.setContentsMargins(0, 0, 0, 0)
        self.opfSpinningReserveCheckBox = QCheckBox(self.frame_60)
        self.opfSpinningReserveCheckBox.setObjectName(u"opfSpinningReserveCheckBox")
        self.opfSpinningReserveCheckBox.setFont(font2)

        self.gridLayout_3.addWidget(self.opfSpinningReserveCheckBox, 2, 0, 1, 2)

        self.opfConsiderUpDownTimeCheckBox = QCheckBox(self.frame_60)
        self.opfConsiderUpDownTimeCheckBox.setObjectName(u"opfConsiderUpDownTimeCheckBox")
        self.opfConsiderUpDownTimeCheckBox.setFont(font2)

        self.gridLayout_3.addWidget(self.opfConsiderUpDownTimeCheckBox, 1, 0, 1, 2)

        self.considerContingenciesOpfCheckBox = QCheckBox(self.frame_60)
        self.considerContingenciesOpfCheckBox.setObjectName(u"considerContingenciesOpfCheckBox")
        self.considerContingenciesOpfCheckBox.setFont(font2)

        self.gridLayout_3.addWidget(self.considerContingenciesOpfCheckBox, 3, 0, 1, 2)

        self.opfContingencyToleranceSpinBox = QDoubleSpinBox(self.frame_60)
        self.opfContingencyToleranceSpinBox.setObjectName(u"opfContingencyToleranceSpinBox")
        self.opfContingencyToleranceSpinBox.setFont(font2)
        self.opfContingencyToleranceSpinBox.setDecimals(4)
        self.opfContingencyToleranceSpinBox.setSingleStep(0.010000000000000)
        self.opfContingencyToleranceSpinBox.setValue(0.050000000000000)

        self.gridLayout_3.addWidget(self.opfContingencyToleranceSpinBox, 4, 1, 1, 1)

        self.opfConsiderRampsCheckBox = QCheckBox(self.frame_60)
        self.opfConsiderRampsCheckBox.setObjectName(u"opfConsiderRampsCheckBox")
        self.opfConsiderRampsCheckBox.setFont(font2)

        self.gridLayout_3.addWidget(self.opfConsiderRampsCheckBox, 0, 0, 1, 2)

        self.label_104 = QLabel(self.frame_60)
        self.label_104.setObjectName(u"label_104")
        self.label_104.setFont(font2)

        self.gridLayout_3.addWidget(self.label_104, 4, 0, 1, 1)


        self.gridLayout_18.addWidget(self.frame_60, 7, 0, 1, 3)

        self.label_15 = QLabel(self.groupBox)
        self.label_15.setObjectName(u"label_15")
        self.label_15.setFont(font2)

        self.gridLayout_18.addWidget(self.label_15, 5, 0, 1, 1)

        self.considerAncillaryServicesOpfCheckBox = QCheckBox(self.groupBox)
        self.considerAncillaryServicesOpfCheckBox.setObjectName(u"considerAncillaryServicesOpfCheckBox")
        self.considerAncillaryServicesOpfCheckBox.setFont(font2)

        self.gridLayout_18.addWidget(self.considerAncillaryServicesOpfCheckBox, 19, 0, 1, 3)

        self.label_103 = QLabel(self.groupBox)
        self.label_103.setObjectName(u"label_103")
        self.label_103.setFont(font2)

        self.gridLayout_18.addWidget(self.label_103, 4, 0, 1, 1)

        self.fixOpfCheckBox = QCheckBox(self.groupBox)
        self.fixOpfCheckBox.setObjectName(u"fixOpfCheckBox")
        self.fixOpfCheckBox.setFont(font2)

        self.gridLayout_18.addWidget(self.fixOpfCheckBox, 20, 0, 1, 3)

        self.mip_framework_comboBox = QComboBox(self.groupBox)
        self.mip_framework_comboBox.setObjectName(u"mip_framework_comboBox")
        self.mip_framework_comboBox.setFont(font2)

        self.gridLayout_18.addWidget(self.mip_framework_comboBox, 5, 1, 1, 1)

        self.label_9 = QLabel(self.groupBox)
        self.label_9.setObjectName(u"label_9")
        self.label_9.setFont(font2)

        self.gridLayout_18.addWidget(self.label_9, 0, 0, 1, 1)

        self.useGslkAsCostsOpfCheckBox = QCheckBox(self.groupBox)
        self.useGslkAsCostsOpfCheckBox.setObjectName(u"useGslkAsCostsOpfCheckBox")
        self.useGslkAsCostsOpfCheckBox.setFont(font2)

        self.gridLayout_18.addWidget(self.useGslkAsCostsOpfCheckBox, 21, 0, 1, 3)

        self.opf_time_grouping_comboBox = QComboBox(self.groupBox)
        self.opf_time_grouping_comboBox.setObjectName(u"opf_time_grouping_comboBox")
        self.opf_time_grouping_comboBox.setFont(font2)

        self.gridLayout_18.addWidget(self.opf_time_grouping_comboBox, 3, 1, 1, 2)

        self.approximateLossesOpfCheckBox = QCheckBox(self.groupBox)
        self.approximateLossesOpfCheckBox.setObjectName(u"approximateLossesOpfCheckBox")
        self.approximateLossesOpfCheckBox.setFont(font2)

        self.gridLayout_18.addWidget(self.approximateLossesOpfCheckBox, 22, 0, 1, 3)

        self.mip_solver_comboBox = QComboBox(self.groupBox)
        self.mip_solver_comboBox.setObjectName(u"mip_solver_comboBox")
        self.mip_solver_comboBox.setFont(font2)

        self.gridLayout_18.addWidget(self.mip_solver_comboBox, 5, 2, 1, 1)

        self.opfDispatchModeComboBox = QComboBox(self.groupBox)
        self.opfDispatchModeComboBox.setObjectName(u"opfDispatchModeComboBox")
        self.opfDispatchModeComboBox.setFont(font2)

        self.gridLayout_18.addWidget(self.opfDispatchModeComboBox, 0, 1, 1, 2)

        self.save_mip_checkBox = QCheckBox(self.groupBox)
        self.save_mip_checkBox.setObjectName(u"save_mip_checkBox")
        self.save_mip_checkBox.setFont(font2)

        self.gridLayout_18.addWidget(self.save_mip_checkBox, 23, 0, 1, 3)

        self.quadraticCostsOpfCheckBox = QCheckBox(self.groupBox)
        self.quadraticCostsOpfCheckBox.setObjectName(u"quadraticCostsOpfCheckBox")
        self.quadraticCostsOpfCheckBox.setFont(font2)

        self.gridLayout_18.addWidget(self.quadraticCostsOpfCheckBox, 24, 0, 1, 3)

        self.considerBranchAngleLimitsOpfCheckBox = QCheckBox(self.groupBox)
        self.considerBranchAngleLimitsOpfCheckBox.setObjectName(u"considerBranchAngleLimitsOpfCheckBox")
        self.considerBranchAngleLimitsOpfCheckBox.setFont(font2)

        self.gridLayout_18.addWidget(self.considerBranchAngleLimitsOpfCheckBox, 25, 0, 1, 3)


        self.vlayout_OpfLinearSettingsWidget.addWidget(self.groupBox, 0, 0, 1, 1)


        self.outerGrid_OpfLinearSettingsWidget.addWidget(self.bodyFrame_OpfLinearSettingsWidget, 2, 0, 1, 1)

        self.hspacer_OpfLinearSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.outerGrid_OpfLinearSettingsWidget.addItem(self.hspacer_OpfLinearSettingsWidget, 2, 1, 1, 1)

        self.vspacer_OpfLinearSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.outerGrid_OpfLinearSettingsWidget.addItem(self.vspacer_OpfLinearSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(OpfLinearSettingsWidget)

        QMetaObject.connectSlotsByName(OpfLinearSettingsWidget)
    # setupUi

    def retranslateUi(self, OpfLinearSettingsWidget):
        self.headerIcon_OpfLinearSettingsWidget.setText("")
        self.headerTitle_OpfLinearSettingsWidget.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"OPF Linear", None))
#if QT_CONFIG(tooltip)
        self.opfZonalGroupByComboBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"<html><head/><body><p>Choose the zonal grouping.<br/>When All (Copper plate) is selected, the branch restrictions are ignored</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.label_4.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Time grouping", None))
#if QT_CONFIG(tooltip)
        self.opfSpinningReserveCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider per-area generation spinning reserve", None))
#endif // QT_CONFIG(tooltip)
        self.opfSpinningReserveCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Spinning reserve", None))
#if QT_CONFIG(tooltip)
        self.opfConsiderUpDownTimeCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider generation minimum up/down time", None))
#endif // QT_CONFIG(tooltip)
        self.opfConsiderUpDownTimeCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider min up/down time", None))
#if QT_CONFIG(tooltip)
        self.considerContingenciesOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider the contingencies when dispatching", None))
#endif // QT_CONFIG(tooltip)
        self.considerContingenciesOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Compute contingencies", None))
#if QT_CONFIG(tooltip)
        self.opfContingencyToleranceSpinBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"LODF matrix tolerance choosing contingencies", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.opfConsiderRampsCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider generation ramps", None))
#endif // QT_CONFIG(tooltip)
        self.opfConsiderRampsCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider ramps", None))
        self.label_104.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Contingency tolerance", None))
        self.label_15.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"MIP framework", None))
#if QT_CONFIG(tooltip)
        self.considerAncillaryServicesOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"When checked, co-optimize AncillaryService reserve products in Linear OPF", None))
#endif // QT_CONFIG(tooltip)
        self.considerAncillaryServicesOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider ancillary services", None))
        self.label_103.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Zone grouping", None))
#if QT_CONFIG(tooltip)
        self.fixOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Fix infeasible problems and rey with the relaxed problem. Applies to OPF and NTC", None))
#endif // QT_CONFIG(tooltip)
        self.fixOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Fix infeasibilities and retry", None))
#if QT_CONFIG(tooltip)
        self.mip_framework_comboBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Choose the external mixed integer framework", None))
#endif // QT_CONFIG(tooltip)
        self.label_9.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Dispatch mode", None))
#if QT_CONFIG(tooltip)
        self.useGslkAsCostsOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Instead of using the generation, loads cost for dispatching, use the GLSK (Generation, Load Shift Keys)", None))
#endif // QT_CONFIG(tooltip)
        self.useGslkAsCostsOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Use GSLK as costs", None))
#if QT_CONFIG(tooltip)
        self.opf_time_grouping_comboBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"<html><head/><body><p>Choose the time grouping to possibly shorten the solution time.</p><p>This splits the time series by week, month, etc. and the subproblems are solved sequentially.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.approximateLossesOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"When checked, the branch losses will be aproximated by a factor r * rate / (V^2)", None))
#endif // QT_CONFIG(tooltip)
        self.approximateLossesOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Approximate losses", None))
#if QT_CONFIG(tooltip)
        self.mip_solver_comboBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"Choose the external mixed integer programming solver", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.opfDispatchModeComboBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"<html><head/><body><p>Select how the generation dispatch should behave</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.save_mip_checkBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"<html><head/><body><p>The program will save the MIP formulation and be displayed in the text tab of the results</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.save_mip_checkBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Report MIP formulation", None))
#if QT_CONFIG(tooltip)
        self.quadraticCostsOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"<html><head/><body><p>When checked, the generation costs will use the quadratic coefficients cost, which will trigger a more complex formulation to approximate the quadratic thermal generation curve. Otherwise a linear model is used.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.quadraticCostsOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Use quadratic costs", None))
#if QT_CONFIG(tooltip)
        self.considerBranchAngleLimitsOpfCheckBox.setToolTip(QCoreApplication.translate("OpfLinearSettingsWidget", u"When checked, enforce branch phase angle difference limits (angle_min <= theta_i - theta_j + phi_k <= angle_max)", None))
#endif // QT_CONFIG(tooltip)
        self.considerBranchAngleLimitsOpfCheckBox.setText(QCoreApplication.translate("OpfLinearSettingsWidget", u"Consider branch angle limits", None))
        pass
    # retranslateUi

