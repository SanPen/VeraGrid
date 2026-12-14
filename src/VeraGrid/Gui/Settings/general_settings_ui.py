# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'general_settings_ui.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDateTimeEdit,
    QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QSizePolicy, QSpacerItem,
    QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_GeneralSettingsWidget(object):
    def setupUi(self, GeneralSettingsWidget):
        if not GeneralSettingsWidget.objectName():
            GeneralSettingsWidget.setObjectName(u"GeneralSettingsWidget")
        GeneralSettingsWidget.resize(424, 356)
        GeneralSettingsWidget.setMinimumSize(QSize(0, 0))
        self.verticalLayout_12 = QGridLayout(GeneralSettingsWidget)
        self.verticalLayout_12.setObjectName(u"verticalLayout_12")
        self.verticalLayout_12.setContentsMargins(9, 9, 9, 9)
        self.frame_41 = QFrame(GeneralSettingsWidget)
        self.frame_41.setObjectName(u"frame_41")
        self.frame_41.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_41.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_13 = QHBoxLayout(self.frame_41)
        self.horizontalLayout_13.setObjectName(u"horizontalLayout_13")
        self.horizontalLayout_13.setContentsMargins(0, 0, 0, 0)
        self.label_68 = QLabel(self.frame_41)
        self.label_68.setObjectName(u"label_68")
        self.label_68.setMinimumSize(QSize(24, 24))
        self.label_68.setMaximumSize(QSize(24, 24))
        self.label_68.setPixmap(QPixmap(u":/Icons/icons/gear.png"))
        self.label_68.setScaledContents(False)

        self.horizontalLayout_13.addWidget(self.label_68)

        self.label_69 = QLabel(self.frame_41)
        self.label_69.setObjectName(u"label_69")
        palette = QPalette()
        brush = QBrush(QColor(85, 87, 83, 255))
        brush.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush)
        palette.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush)
        brush1 = QBrush(QColor(190, 190, 190, 255))
        brush1.setStyle(Qt.BrushStyle.SolidPattern)
        palette.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.label_69.setPalette(palette)
        font = QFont()
        font.setPointSize(16)
        self.label_69.setFont(font)
        self.label_69.setTextFormat(Qt.TextFormat.PlainText)
        self.label_69.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.label_69.setWordWrap(True)

        self.horizontalLayout_13.addWidget(self.label_69)


        self.verticalLayout_12.addWidget(self.frame_41, 0, 0, 1, 1)

        self.line_5 = QFrame(GeneralSettingsWidget)
        self.line_5.setObjectName(u"line_5")
        palette1 = QPalette()
        brush2 = QBrush(QColor(186, 189, 182, 255))
        brush2.setStyle(Qt.BrushStyle.SolidPattern)
        palette1.setBrush(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, brush2)
        palette1.setBrush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, brush1)
        self.line_5.setPalette(palette1)
        self.line_5.setFrameShadow(QFrame.Shadow.Plain)
        self.line_5.setLineWidth(4)
        self.line_5.setFrameShape(QFrame.Shape.HLine)

        self.verticalLayout_12.addWidget(self.line_5, 1, 0, 1, 1)

        self.frame_25 = QFrame(GeneralSettingsWidget)
        self.frame_25.setObjectName(u"frame_25")
        self.frame_25.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_25.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout = QGridLayout(self.frame_25)
        self.gridLayout.setObjectName(u"gridLayout")
        self.gridLayout.setContentsMargins(0, 0, 0, 0)
        self.label_101 = QLabel(self.frame_25)
        self.label_101.setObjectName(u"label_101")

        self.gridLayout.addWidget(self.label_101, 7, 0, 1, 1)

        self.label_48 = QLabel(self.frame_25)
        self.label_48.setObjectName(u"label_48")

        self.gridLayout.addWidget(self.label_48, 13, 2, 1, 1)

        self.label_57 = QLabel(self.frame_25)
        self.label_57.setObjectName(u"label_57")

        self.gridLayout.addWidget(self.label_57, 3, 0, 1, 1)

        self.fbase_doubleSpinBox = QDoubleSpinBox(self.frame_25)
        self.fbase_doubleSpinBox.setObjectName(u"fbase_doubleSpinBox")
        self.fbase_doubleSpinBox.setDecimals(0)
        self.fbase_doubleSpinBox.setMinimum(50.000000000000000)
        self.fbase_doubleSpinBox.setMaximum(60.000000000000000)
        self.fbase_doubleSpinBox.setSingleStep(10.000000000000000)

        self.gridLayout.addWidget(self.fbase_doubleSpinBox, 4, 1, 1, 2)

        self.label_24 = QLabel(self.frame_25)
        self.label_24.setObjectName(u"label_24")

        self.gridLayout.addWidget(self.label_24, 9, 0, 1, 1)

        self.grid_name_line_edit = QLineEdit(self.frame_25)
        self.grid_name_line_edit.setObjectName(u"grid_name_line_edit")

        self.gridLayout.addWidget(self.grid_name_line_edit, 2, 0, 1, 3)

        self.language_label = QLabel(self.frame_25)
        self.language_label.setObjectName(u"language_label")

        self.gridLayout.addWidget(self.language_label, 11, 0, 1, 1)

        self.frame_37 = QFrame(self.frame_25)
        self.frame_37.setObjectName(u"frame_37")
        self.frame_37.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_37.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_19 = QHBoxLayout(self.frame_37)
        self.horizontalLayout_19.setObjectName(u"horizontalLayout_19")
        self.horizontalLayout_19.setContentsMargins(0, 0, 0, 0)

        self.gridLayout.addWidget(self.frame_37, 16, 1, 1, 1)

        self.label_58 = QLabel(self.frame_25)
        self.label_58.setObjectName(u"label_58")

        self.gridLayout.addWidget(self.label_58, 4, 0, 1, 1)

        self.sbase_doubleSpinBox = QDoubleSpinBox(self.frame_25)
        self.sbase_doubleSpinBox.setObjectName(u"sbase_doubleSpinBox")
        self.sbase_doubleSpinBox.setDecimals(0)
        self.sbase_doubleSpinBox.setMinimum(1.000000000000000)
        self.sbase_doubleSpinBox.setMaximum(10000000000000000000.000000000000000)
        self.sbase_doubleSpinBox.setValue(100.000000000000000)

        self.gridLayout.addWidget(self.sbase_doubleSpinBox, 3, 1, 1, 2)

        self.snapshot_dateTimeEdit = QDateTimeEdit(self.frame_25)
        self.snapshot_dateTimeEdit.setObjectName(u"snapshot_dateTimeEdit")
        self.snapshot_dateTimeEdit.setCalendarPopup(True)

        self.gridLayout.addWidget(self.snapshot_dateTimeEdit, 7, 1, 1, 2)

        self.engineComboBox = QComboBox(self.frame_25)
        self.engineComboBox.setObjectName(u"engineComboBox")

        self.gridLayout.addWidget(self.engineComboBox, 9, 1, 1, 2)

        self.language_combo_box = QComboBox(self.frame_25)
        self.language_combo_box.setObjectName(u"language_combo_box")

        self.gridLayout.addWidget(self.language_combo_box, 11, 1, 1, 2)

        self.label_82 = QLabel(self.frame_25)
        self.label_82.setObjectName(u"label_82")

        self.gridLayout.addWidget(self.label_82, 0, 0, 1, 3)

        self.dark_mode_checkBox = QCheckBox(self.frame_25)
        self.dark_mode_checkBox.setObjectName(u"dark_mode_checkBox")

        self.gridLayout.addWidget(self.dark_mode_checkBox, 12, 0, 1, 3)

        self.saveResultsCheckBox = QCheckBox(self.frame_25)
        self.saveResultsCheckBox.setObjectName(u"saveResultsCheckBox")

        self.gridLayout.addWidget(self.saveResultsCheckBox, 17, 0, 1, 3)

        self.label_39 = QLabel(self.frame_25)
        self.label_39.setObjectName(u"label_39")

        self.gridLayout.addWidget(self.label_39, 18, 0, 1, 1)

        self.file_information_label = QLabel(self.frame_25)
        self.file_information_label.setObjectName(u"file_information_label")
        self.file_information_label.setWordWrap(True)
        self.file_information_label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse|Qt.TextInteractionFlag.TextSelectableByKeyboard|Qt.TextInteractionFlag.TextSelectableByMouse)

        self.gridLayout.addWidget(self.file_information_label, 18, 1, 1, 2)

        self.model_version_label = QLabel(self.frame_25)
        self.model_version_label.setObjectName(u"model_version_label")

        self.gridLayout.addWidget(self.model_version_label, 19, 0, 1, 3)

        self.user_name_label = QLabel(self.frame_25)
        self.user_name_label.setObjectName(u"user_name_label")

        self.gridLayout.addWidget(self.user_name_label, 20, 0, 1, 3)

        self.grid_idtag_label = QLabel(self.frame_25)
        self.grid_idtag_label.setObjectName(u"grid_idtag_label")

        self.gridLayout.addWidget(self.grid_idtag_label, 21, 0, 1, 3)


        self.verticalLayout_12.addWidget(self.frame_25, 2, 0, 1, 1)

        self.hspacer_GeneralSettingsWidget = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.verticalLayout_12.addItem(self.hspacer_GeneralSettingsWidget, 0, 1, 1, 1)

        self.vspacer_GeneralSettingsWidget = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_12.addItem(self.vspacer_GeneralSettingsWidget, 3, 0, 1, 1)


        self.retranslateUi(GeneralSettingsWidget)

        QMetaObject.connectSlotsByName(GeneralSettingsWidget)
    # setupUi

    def retranslateUi(self, GeneralSettingsWidget):
        self.label_68.setText("")
        self.label_69.setText(QCoreApplication.translate("GeneralSettingsWidget", u"General settings", None))
        self.label_101.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Snapshot time", None))
        self.label_48.setText("")
        self.label_57.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Base power", None))
#if QT_CONFIG(tooltip)
        self.fbase_doubleSpinBox.setToolTip(QCoreApplication.translate("GeneralSettingsWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">System frequency</span></p><p>This only has an effect in the program when computing lines' per-unit impedance from ohm values.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.fbase_doubleSpinBox.setSuffix(QCoreApplication.translate("GeneralSettingsWidget", u" Hz", None))
        self.label_24.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Engine", None))
#if QT_CONFIG(tooltip)
        self.grid_name_line_edit.setToolTip(QCoreApplication.translate("GeneralSettingsWidget", u"Name of the grid model", None))
#endif // QT_CONFIG(tooltip)
        self.grid_name_line_edit.setPlaceholderText(QCoreApplication.translate("GeneralSettingsWidget", u"Name of the grid", None))
        self.language_label.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Language", None))
        self.label_58.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Frequency", None))
#if QT_CONFIG(tooltip)
        self.sbase_doubleSpinBox.setToolTip(QCoreApplication.translate("GeneralSettingsWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Base power</span></p><p>Despite all the bibliography, changing this number to anything other than 100 MVA, might change the meaning of what sensible per-unit voltage are.</p><p>So, don't touch it. To have power in kW, use the option at the loads, geneerators, etc.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.sbase_doubleSpinBox.setSuffix(QCoreApplication.translate("GeneralSettingsWidget", u" MVA", None))
#if QT_CONFIG(tooltip)
        self.engineComboBox.setToolTip(QCoreApplication.translate("GeneralSettingsWidget", u"Engine to be used when available", None))
#endif // QT_CONFIG(tooltip)
        self.label_82.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Grid name", None))
        self.dark_mode_checkBox.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Dark mode", None))
#if QT_CONFIG(tooltip)
        self.saveResultsCheckBox.setToolTip(QCoreApplication.translate("GeneralSettingsWidget", u"If checked, the results are stored inside the VeraGrid file in a compressed format.", None))
#endif // QT_CONFIG(tooltip)
        self.saveResultsCheckBox.setText(QCoreApplication.translate("GeneralSettingsWidget", u"Save results in .veragrid files", None))
        self.label_39.setText(QCoreApplication.translate("GeneralSettingsWidget", u"File path", None))
        self.file_information_label.setText(QCoreApplication.translate("GeneralSettingsWidget", u"...", None))
        self.model_version_label.setText(QCoreApplication.translate("GeneralSettingsWidget", u"...", None))
        self.user_name_label.setText(QCoreApplication.translate("GeneralSettingsWidget", u"...", None))
        self.grid_idtag_label.setText(QCoreApplication.translate("GeneralSettingsWidget", u"...", None))
        pass
    # retranslateUi

