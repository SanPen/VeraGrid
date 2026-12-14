# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'cgmes_export_gui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QListView, QPushButton, QSizePolicy, QSlider,
    QSpacerItem, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_CgmesExportDialog(object):
    def setupUi(self, CgmesExportDialog):
        if not CgmesExportDialog.objectName():
            CgmesExportDialog.setObjectName(u"CgmesExportDialog")
        CgmesExportDialog.resize(535, 624)
        self.verticalLayout_2 = QVBoxLayout(CgmesExportDialog)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout_2.setContentsMargins(16, 16, 16, 16)
        self.exportHeaderFrame = QFrame(CgmesExportDialog)
        self.exportHeaderFrame.setObjectName(u"exportHeaderFrame")
        self.exportHeaderFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.exportHeaderFrame.setMinimumSize(QSize(0, 24))
        self.exportHeaderFrame.setMaximumSize(QSize(16777215, 24))
        self.exportHeaderLayout = QHBoxLayout(self.exportHeaderFrame)
        self.exportHeaderLayout.setSpacing(6)
        self.exportHeaderLayout.setObjectName(u"exportHeaderLayout")
        self.exportHeaderLayout.setContentsMargins(0, 0, 0, 0)
        self.exportIconLabel = QLabel(self.exportHeaderFrame)
        self.exportIconLabel.setObjectName(u"exportIconLabel")
        self.exportIconLabel.setMinimumSize(QSize(24, 24))
        self.exportIconLabel.setMaximumSize(QSize(24, 24))
        self.exportIconLabel.setPixmap(QPixmap(u":/Icons/icons/cgmes.png"))
        self.exportIconLabel.setScaledContents(True)

        self.exportHeaderLayout.addWidget(self.exportIconLabel)

        self.exportTitleLabel = QLabel(self.exportHeaderFrame)
        self.exportTitleLabel.setObjectName(u"exportTitleLabel")
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.exportTitleLabel.setFont(font)
        self.exportTitleLabel.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.exportHeaderLayout.addWidget(self.exportTitleLabel)


        self.verticalLayout_2.addWidget(self.exportHeaderFrame)

        self.frame_79 = QFrame(CgmesExportDialog)
        self.frame_79.setObjectName(u"frame_79")
        self.frame_79.setMinimumSize(QSize(300, 0))
        self.frame_79.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_79.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout = QGridLayout(self.frame_79)
        self.gridLayout.setObjectName(u"gridLayout")
        self.label_90 = QLabel(self.frame_79)
        self.label_90.setObjectName(u"label_90")

        self.gridLayout.addWidget(self.label_90, 5, 0, 1, 2)

        self.cgmes_profiles_listView = QListView(self.frame_79)
        self.cgmes_profiles_listView.setObjectName(u"cgmes_profiles_listView")

        self.gridLayout.addWidget(self.cgmes_profiles_listView, 9, 0, 1, 2)

        self.label_time_slot = QLabel(self.frame_79)
        self.label_time_slot.setObjectName(u"label_time_slot")

        self.gridLayout.addWidget(self.label_time_slot, 2, 0, 1, 1)

        self.label_135 = QLabel(self.frame_79)
        self.label_135.setObjectName(u"label_135")

        self.gridLayout.addWidget(self.label_135, 0, 1, 1, 1)

        self.time_slot_slider = QSlider(self.frame_79)
        self.time_slot_slider.setObjectName(u"time_slot_slider")
        self.time_slot_slider.setMinimum(-1)
        self.time_slot_slider.setMaximum(-1)
        self.time_slot_slider.setOrientation(Qt.Orientation.Horizontal)

        self.gridLayout.addWidget(self.time_slot_slider, 3, 0, 1, 2)

        self.time_slot_label = QLabel(self.frame_79)
        self.time_slot_label.setObjectName(u"time_slot_label")

        self.gridLayout.addWidget(self.time_slot_label, 2, 1, 1, 1)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout.addItem(self.horizontalSpacer, 1, 2, 1, 1)

        self.label_export_mode = QLabel(self.frame_79)
        self.label_export_mode.setObjectName(u"label_export_mode")

        self.gridLayout.addWidget(self.label_export_mode, 0, 0, 1, 1)

        self.cgmes_export_mode_comboBox = QComboBox(self.frame_79)
        self.cgmes_export_mode_comboBox.setObjectName(u"cgmes_export_mode_comboBox")

        self.gridLayout.addWidget(self.cgmes_export_mode_comboBox, 1, 0, 1, 1)

        self.cgmes_single_profile_per_file_checkBox = QCheckBox(self.frame_79)
        self.cgmes_single_profile_per_file_checkBox.setObjectName(u"cgmes_single_profile_per_file_checkBox")

        self.gridLayout.addWidget(self.cgmes_single_profile_per_file_checkBox, 10, 0, 1, 2)

        self.selectCGMESBoundarySetButton = QPushButton(self.frame_79)
        self.selectCGMESBoundarySetButton.setObjectName(u"selectCGMESBoundarySetButton")
        self.selectCGMESBoundarySetButton.setMaximumSize(QSize(80, 16777215))

        self.gridLayout.addWidget(self.selectCGMESBoundarySetButton, 6, 1, 1, 1)

        self.cgmes_version_comboBox = QComboBox(self.frame_79)
        self.cgmes_version_comboBox.setObjectName(u"cgmes_version_comboBox")

        self.gridLayout.addWidget(self.cgmes_version_comboBox, 1, 1, 1, 1)

        self.cgmes_boundary_set_label = QLabel(self.frame_79)
        self.cgmes_boundary_set_label.setObjectName(u"cgmes_boundary_set_label")

        self.gridLayout.addWidget(self.cgmes_boundary_set_label, 6, 0, 1, 1)

        self.label_139 = QLabel(self.frame_79)
        self.label_139.setObjectName(u"label_139")

        self.gridLayout.addWidget(self.label_139, 8, 0, 1, 2)

        self.label_102 = QLabel(self.frame_79)
        self.label_102.setObjectName(u"label_102")

        self.gridLayout.addWidget(self.label_102, 7, 0, 1, 1)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout.addItem(self.verticalSpacer, 13, 0, 1, 1)

        self.cgmes_dc_as_hvdclines_checkBox = QCheckBox(self.frame_79)
        self.cgmes_dc_as_hvdclines_checkBox.setObjectName(u"cgmes_dc_as_hvdclines_checkBox")

        self.gridLayout.addWidget(self.cgmes_dc_as_hvdclines_checkBox, 12, 0, 1, 2)

        self.cgmes_map_regions_like_raw_checkBox = QCheckBox(self.frame_79)
        self.cgmes_map_regions_like_raw_checkBox.setObjectName(u"cgmes_map_regions_like_raw_checkBox")

        self.gridLayout.addWidget(self.cgmes_map_regions_like_raw_checkBox, 11, 0, 1, 2)


        self.verticalLayout_2.addWidget(self.frame_79)

        self.exportButtonFrame = QFrame(CgmesExportDialog)
        self.exportButtonFrame.setObjectName(u"exportButtonFrame")
        self.exportButtonFrame.setFrameShape(QFrame.Shape.NoFrame)
        self.exportButtonLayout = QHBoxLayout(self.exportButtonFrame)
        self.exportButtonLayout.setObjectName(u"exportButtonLayout")
        self.exportButtonLayout.setContentsMargins(0, 0, 0, 0)
        self.exportButtonSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.exportButtonLayout.addItem(self.exportButtonSpacer)

        self.exportButton = QPushButton(self.exportButtonFrame)
        self.exportButton.setObjectName(u"exportButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/savec.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.exportButton.setIcon(icon)

        self.exportButtonLayout.addWidget(self.exportButton)


        self.verticalLayout_2.addWidget(self.exportButtonFrame)


        self.retranslateUi(CgmesExportDialog)

        QMetaObject.connectSlotsByName(CgmesExportDialog)
    # setupUi

    def retranslateUi(self, CgmesExportDialog):
        CgmesExportDialog.setWindowTitle(QCoreApplication.translate("CgmesExportDialog", u"CGMES export", None))
        self.exportTitleLabel.setText(QCoreApplication.translate("CgmesExportDialog", u"CGMES Export", None))
        self.label_90.setText(QCoreApplication.translate("CgmesExportDialog", u"Boundary set", None))
        self.label_time_slot.setText(QCoreApplication.translate("CgmesExportDialog", u"Time slot", None))
        self.label_135.setText(QCoreApplication.translate("CgmesExportDialog", u"Export version", None))
        self.time_slot_label.setText(QCoreApplication.translate("CgmesExportDialog", u"Snapshot", None))
        self.label_export_mode.setText(QCoreApplication.translate("CgmesExportDialog", u"Export mode", None))
        self.cgmes_single_profile_per_file_checkBox.setText(QCoreApplication.translate("CgmesExportDialog", u"One file per profile", None))
#if QT_CONFIG(tooltip)
        self.selectCGMESBoundarySetButton.setToolTip(QCoreApplication.translate("CgmesExportDialog", u"Select the CGMES boundary set (single zip file)", None))
#endif // QT_CONFIG(tooltip)
        self.selectCGMESBoundarySetButton.setText(QCoreApplication.translate("CgmesExportDialog", u"Select", None))
#if QT_CONFIG(tooltip)
        self.cgmes_boundary_set_label.setToolTip(QCoreApplication.translate("CgmesExportDialog", u"Path of the CGMES default boundary set (single zip file)", None))
#endif // QT_CONFIG(tooltip)
        self.cgmes_boundary_set_label.setText(QCoreApplication.translate("CgmesExportDialog", u"...", None))
        self.label_139.setText(QCoreApplication.translate("CgmesExportDialog", u"Profiles to export", None))
        self.label_102.setText("")
#if QT_CONFIG(tooltip)
        self.cgmes_dc_as_hvdclines_checkBox.setToolTip(QCoreApplication.translate("CgmesExportDialog", u"<html><head/><body><p>Converters and DC lines in CGMES are attempted to be converted to the simplified HvdcLine objects in VeraGrid</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.cgmes_dc_as_hvdclines_checkBox.setText(QCoreApplication.translate("CgmesExportDialog", u"Treat DC equipement as HvdcLines", None))
#if QT_CONFIG(tooltip)
        self.cgmes_map_regions_like_raw_checkBox.setToolTip(QCoreApplication.translate("CgmesExportDialog", u"<html><head/><body><p>If active the CGMEs mapping will be:</p><p>GeographicalRegion &lt;-&gt; Area</p><p>SubGeographicalRegion &lt;-&gt; Zone</p><p>Otherwise:</p><p>GeographicalRegion &lt;-&gt; Country</p><p>SubGeographicalRegion &lt;-&gt; Community</p><p><br/></p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.cgmes_map_regions_like_raw_checkBox.setText(QCoreApplication.translate("CgmesExportDialog", u"Map regions like raw files", None))
        self.exportButton.setText(QCoreApplication.translate("CgmesExportDialog", u"Export", None))
    # retranslateUi
