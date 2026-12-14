# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'database_tab_ui.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDoubleSpinBox,
    QFrame, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QPushButton, QSizePolicy, QSlider,
    QSpacerItem, QSplitter, QTabWidget, QTableView,
    QTextEdit, QTreeView, QVBoxLayout, QWidget)
from VeraGrid.Gui.Icons.icons_rc import *

class Ui_DataBaseTabWidget(object):
    def setupUi(self, DataBaseTabWidget):
        if not DataBaseTabWidget.objectName():
            DataBaseTabWidget.setObjectName(u"DataBaseTabWidget")
        self.verticalLayout_8 = QVBoxLayout(DataBaseTabWidget)
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.verticalLayout_8.setContentsMargins(0, 0, 0, 0)
        self.dataStructuresSplitter = QSplitter(DataBaseTabWidget)
        self.dataStructuresSplitter.setObjectName(u"dataStructuresSplitter")
        self.dataStructuresSplitter.setOrientation(Qt.Orientation.Horizontal)
        self.frame_26 = QFrame(self.dataStructuresSplitter)
        self.frame_26.setObjectName(u"frame_26")
        self.frame_26.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_26.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_27 = QVBoxLayout(self.frame_26)
        self.verticalLayout_27.setObjectName(u"verticalLayout_27")
        self.verticalLayout_27.setContentsMargins(-1, 6, 0, 6)
        self.frame_62 = QFrame(self.frame_26)
        self.frame_62.setObjectName(u"frame_62")
        self.frame_62.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_62.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_21 = QHBoxLayout(self.frame_62)
        self.horizontalLayout_21.setObjectName(u"horizontalLayout_21")
        self.horizontalLayout_21.setContentsMargins(0, 0, 0, 0)
        self.device_tree_search_lineEdit = QLineEdit(self.frame_62)
        self.device_tree_search_lineEdit.setObjectName(u"device_tree_search_lineEdit")
        self.device_tree_search_lineEdit.setMinimumSize(QSize(120, 0))

        self.horizontalLayout_21.addWidget(self.device_tree_search_lineEdit)


        self.verticalLayout_27.addWidget(self.frame_62)

        self.dataStructuresTreeView = QTreeView(self.frame_26)
        self.dataStructuresTreeView.setObjectName(u"dataStructuresTreeView")
        self.dataStructuresTreeView.setMinimumSize(QSize(230, 0))
        self.dataStructuresTreeView.setMaximumSize(QSize(16777215, 16777215))
        self.dataStructuresTreeView.setAnimated(True)

        self.verticalLayout_27.addWidget(self.dataStructuresTreeView)

        self.dataStructuresSplitter.addWidget(self.frame_26)
        self.frame_38 = QFrame(self.dataStructuresSplitter)
        self.frame_38.setObjectName(u"frame_38")
        self.frame_38.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_38.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_26 = QVBoxLayout(self.frame_38)
        self.verticalLayout_26.setObjectName(u"verticalLayout_26")
        self.verticalLayout_26.setContentsMargins(0, 0, 0, 0)
        self.tabWidget_5 = QTabWidget(self.frame_38)
        self.tabWidget_5.setObjectName(u"tabWidget_5")
        self.tabWidget_5.setTabPosition(QTabWidget.TabPosition.East)
        self.tabWidget_5.setDocumentMode(True)
        self.tab_15 = QWidget()
        self.tab_15.setObjectName(u"tab_15")
        self.verticalLayout_20 = QVBoxLayout(self.tab_15)
        self.verticalLayout_20.setObjectName(u"verticalLayout_20")
        self.verticalLayout_20.setContentsMargins(0, 6, 8, 6)
        self.frame_54 = QFrame(self.tab_15)
        self.frame_54.setObjectName(u"frame_54")
        self.frame_54.setMinimumSize(QSize(0, 25))
        self.frame_54.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_54.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_28 = QHBoxLayout(self.frame_54)
        self.horizontalLayout_28.setObjectName(u"horizontalLayout_28")
        self.horizontalLayout_28.setContentsMargins(0, 0, 0, 0)
        self.smart_search_lineEdit = QLineEdit(self.frame_54)
        self.smart_search_lineEdit.setObjectName(u"smart_search_lineEdit")
        self.smart_search_lineEdit.setMinimumSize(QSize(120, 0))

        self.horizontalLayout_28.addWidget(self.smart_search_lineEdit)

        self.filter_pushButton = QPushButton(self.frame_54)
        self.filter_pushButton.setObjectName(u"filter_pushButton")
        icon = QIcon()
        icon.addFile(u":/Icons/icons/magnifying_glass.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.filter_pushButton.setIcon(icon)
        self.filter_pushButton.setFlat(True)

        self.horizontalLayout_28.addWidget(self.filter_pushButton)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_28.addItem(self.horizontalSpacer_2)

        self.dbFilterComboBox = QComboBox(self.frame_54)
        self.dbFilterComboBox.setObjectName(u"dbFilterComboBox")

        self.horizontalLayout_28.addWidget(self.dbFilterComboBox)

        self.structure_analysis_pushButton = QPushButton(self.frame_54)
        self.structure_analysis_pushButton.setObjectName(u"structure_analysis_pushButton")
        icon1 = QIcon()
        icon1.addFile(u":/Icons/icons/histogram.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.structure_analysis_pushButton.setIcon(icon1)
        self.structure_analysis_pushButton.setFlat(True)

        self.horizontalLayout_28.addWidget(self.structure_analysis_pushButton)


        self.verticalLayout_20.addWidget(self.frame_54)

        self.dataStructureTableView = QTableView(self.tab_15)
        self.dataStructureTableView.setObjectName(u"dataStructureTableView")

        self.verticalLayout_20.addWidget(self.dataStructureTableView)

        self.frame_9 = QFrame(self.tab_15)
        self.frame_9.setObjectName(u"frame_9")
        self.frame_9.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_9.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_25 = QHBoxLayout(self.frame_9)
        self.horizontalLayout_25.setObjectName(u"horizontalLayout_25")
        self.horizontalLayout_25.setContentsMargins(0, 0, 0, 0)
        self.goToTsPointComboBox = QComboBox(self.frame_9)
        self.goToTsPointComboBox.setObjectName(u"goToTsPointComboBox")
        self.goToTsPointComboBox.setMinimumSize(QSize(150, 0))

        self.horizontalLayout_25.addWidget(self.goToTsPointComboBox)

        self.goToTsPointButton = QPushButton(self.frame_9)
        self.goToTsPointButton.setObjectName(u"goToTsPointButton")
        icon2 = QIcon()
        icon2.addFile(u":/Icons/icons/time_series (search).png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.goToTsPointButton.setIcon(icon2)
        self.goToTsPointButton.setFlat(True)

        self.horizontalLayout_25.addWidget(self.goToTsPointButton)

        self.set_profile_state_button = QPushButton(self.frame_9)
        self.set_profile_state_button.setObjectName(u"set_profile_state_button")
        icon3 = QIcon()
        icon3.addFile(u":/Icons/icons/copy2left.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.set_profile_state_button.setIcon(icon3)
        self.set_profile_state_button.setFlat(True)

        self.horizontalLayout_25.addWidget(self.set_profile_state_button)

        self.db_step_slider = QSlider(self.frame_9)
        self.db_step_slider.setObjectName(u"db_step_slider")
        self.db_step_slider.setOrientation(Qt.Orientation.Horizontal)

        self.horizontalLayout_25.addWidget(self.db_step_slider)

        self.db_step_label = QLabel(self.frame_9)
        self.db_step_label.setObjectName(u"db_step_label")
        self.db_step_label.setMinimumSize(QSize(200, 0))
        self.db_step_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.horizontalLayout_25.addWidget(self.db_step_label)

        self.horizontalSpacer_9 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_25.addItem(self.horizontalSpacer_9)

        self.add_object_pushButton = QPushButton(self.frame_9)
        self.add_object_pushButton.setObjectName(u"add_object_pushButton")
        icon4 = QIcon()
        icon4.addFile(u":/Icons/icons/plus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.add_object_pushButton.setIcon(icon4)
        self.add_object_pushButton.setFlat(True)

        self.horizontalLayout_25.addWidget(self.add_object_pushButton)

        self.delete_selected_objects_pushButton = QPushButton(self.frame_9)
        self.delete_selected_objects_pushButton.setObjectName(u"delete_selected_objects_pushButton")
        icon5 = QIcon()
        icon5.addFile(u":/Icons/icons/minus.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.delete_selected_objects_pushButton.setIcon(icon5)
        self.delete_selected_objects_pushButton.setFlat(True)

        self.horizontalLayout_25.addWidget(self.delete_selected_objects_pushButton)


        self.verticalLayout_20.addWidget(self.frame_9)

        icon6 = QIcon()
        icon6.addFile(u":/Icons/icons/data.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_5.addTab(self.tab_15, icon6, "")
        self.tab_2 = QWidget()
        self.tab_2.setObjectName(u"tab_2")
        self.verticalLayout_11 = QVBoxLayout(self.tab_2)
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.verticalLayout_11.setContentsMargins(0, 6, 8, 6)
        self.frame_17 = QFrame(self.tab_2)
        self.frame_17.setObjectName(u"frame_17")
        self.frame_17.setMaximumSize(QSize(16777215, 16777215))
        self.frame_17.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_17.setFrameShadow(QFrame.Shadow.Plain)
        self.horizontalLayout_9 = QHBoxLayout(self.frame_17)
        self.horizontalLayout_9.setObjectName(u"horizontalLayout_9")
        self.horizontalLayout_9.setContentsMargins(0, 0, 0, 0)
        self.associationsComboBox = QComboBox(self.frame_17)
        self.associationsComboBox.setObjectName(u"associationsComboBox")
        self.associationsComboBox.setMinimumSize(QSize(250, 0))

        self.horizontalLayout_9.addWidget(self.associationsComboBox)

        self.association_units_label = QLabel(self.frame_17)
        self.association_units_label.setObjectName(u"association_units_label")

        self.horizontalLayout_9.addWidget(self.association_units_label)

        self.horizontalSpacer_8 = QSpacerItem(794, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_9.addItem(self.horizontalSpacer_8)


        self.verticalLayout_11.addWidget(self.frame_17)

        self.frame_20 = QFrame(self.tab_2)
        self.frame_20.setObjectName(u"frame_20")
        self.frame_20.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_20.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_14 = QVBoxLayout(self.frame_20)
        self.verticalLayout_14.setObjectName(u"verticalLayout_14")
        self.verticalLayout_14.setContentsMargins(0, 0, 0, 0)
        self.associationsTableView = QTableView(self.frame_20)
        self.associationsTableView.setObjectName(u"associationsTableView")

        self.verticalLayout_14.addWidget(self.associationsTableView)


        self.verticalLayout_11.addWidget(self.frame_20)

        icon7 = QIcon()
        icon7.addFile(u":/Icons/icons/area_transfer.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_5.addTab(self.tab_2, icon7, "")
        self.tab_16 = QWidget()
        self.tab_16.setObjectName(u"tab_16")
        self.verticalLayout_42 = QVBoxLayout(self.tab_16)
        self.verticalLayout_42.setObjectName(u"verticalLayout_42")
        self.verticalLayout_42.setContentsMargins(0, 6, 8, 6)
        self.frame = QFrame(self.tab_16)
        self.frame.setObjectName(u"frame")
        self.frame.setFrameShape(QFrame.Shape.NoFrame)
        self.frame.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout = QHBoxLayout(self.frame)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.horizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.time_series_scenario_comboBox = QComboBox(self.frame)
        self.time_series_scenario_comboBox.setObjectName(u"time_series_scenario_comboBox")
        self.time_series_scenario_comboBox.setMinimumSize(QSize(150, 0))

        self.horizontalLayout.addWidget(self.time_series_scenario_comboBox)

        self.device_type_magnitude_comboBox = QComboBox(self.frame)
        self.device_type_magnitude_comboBox.setObjectName(u"device_type_magnitude_comboBox")
        self.device_type_magnitude_comboBox.setMinimumSize(QSize(250, 0))

        self.horizontalLayout.addWidget(self.device_type_magnitude_comboBox)

        self.new_profiles_structure_pushButton = QPushButton(self.frame)
        self.new_profiles_structure_pushButton.setObjectName(u"new_profiles_structure_pushButton")
        icon8 = QIcon()
        icon8.addFile(u":/Icons/icons/new.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.new_profiles_structure_pushButton.setIcon(icon8)
        self.new_profiles_structure_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.new_profiles_structure_pushButton)

        self.delete_profiles_structure_pushButton = QPushButton(self.frame)
        self.delete_profiles_structure_pushButton.setObjectName(u"delete_profiles_structure_pushButton")
        icon9 = QIcon()
        icon9.addFile(u":/Icons/icons/new (delete).png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.delete_profiles_structure_pushButton.setIcon(icon9)
        self.delete_profiles_structure_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.delete_profiles_structure_pushButton)

        self.edit_profiles_pushButton = QPushButton(self.frame)
        self.edit_profiles_pushButton.setObjectName(u"edit_profiles_pushButton")
        icon10 = QIcon()
        icon10.addFile(u":/Icons/icons/import_profiles.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.edit_profiles_pushButton.setIcon(icon10)
        self.edit_profiles_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.edit_profiles_pushButton)

        self.edit_profiles_from_models_pushButton = QPushButton(self.frame)
        self.edit_profiles_from_models_pushButton.setObjectName(u"edit_profiles_from_models_pushButton")
        icon11 = QIcon()
        icon11.addFile(u":/Icons/icons/import_models.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.edit_profiles_from_models_pushButton.setIcon(icon11)
        self.edit_profiles_from_models_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.edit_profiles_from_models_pushButton)

        self.crop_profiles_pushButton = QPushButton(self.frame)
        self.crop_profiles_pushButton.setObjectName(u"crop_profiles_pushButton")
        icon12 = QIcon()
        icon12.addFile(u":/Icons/icons/time_series_crop.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.crop_profiles_pushButton.setIcon(icon12)
        self.crop_profiles_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.crop_profiles_pushButton)

        self.crop_cluster_profiles_pushButton = QPushButton(self.frame)
        self.crop_cluster_profiles_pushButton.setObjectName(u"crop_cluster_profiles_pushButton")
        icon13 = QIcon()
        icon13.addFile(u":/Icons/icons/time_series_crop_cluster.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.crop_cluster_profiles_pushButton.setIcon(icon13)
        self.crop_cluster_profiles_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.crop_cluster_profiles_pushButton)

        self.horizontalSpacer = QSpacerItem(183, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)

        self.plot_time_series_pushButton = QPushButton(self.frame)
        self.plot_time_series_pushButton.setObjectName(u"plot_time_series_pushButton")
        icon14 = QIcon()
        icon14.addFile(u":/Icons/icons/plot.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.plot_time_series_pushButton.setIcon(icon14)
        self.plot_time_series_pushButton.setFlat(True)

        self.horizontalLayout.addWidget(self.plot_time_series_pushButton)


        self.verticalLayout_42.addWidget(self.frame)

        self.profiles_tableView = QTableView(self.tab_16)
        self.profiles_tableView.setObjectName(u"profiles_tableView")
        self.profiles_tableView.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.profiles_tableView.setAlternatingRowColors(True)
        self.profiles_tableView.setSelectionMode(QAbstractItemView.SelectionMode.ContiguousSelection)

        self.verticalLayout_42.addWidget(self.profiles_tableView)

        self.frame_12 = QFrame(self.tab_16)
        self.frame_12.setObjectName(u"frame_12")
        self.frame_12.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_12.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_4 = QHBoxLayout(self.frame_12)
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.horizontalLayout_4.setContentsMargins(0, 0, 0, 0)
        self.copy_profile_pushButton = QPushButton(self.frame_12)
        self.copy_profile_pushButton.setObjectName(u"copy_profile_pushButton")
        icon15 = QIcon()
        icon15.addFile(u":/Icons/icons/copy.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.copy_profile_pushButton.setIcon(icon15)
        self.copy_profile_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.copy_profile_pushButton)

        self.paste_profiles_pushButton = QPushButton(self.frame_12)
        self.paste_profiles_pushButton.setObjectName(u"paste_profiles_pushButton")
        icon16 = QIcon()
        icon16.addFile(u":/Icons/icons/paste.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.paste_profiles_pushButton.setIcon(icon16)
        self.paste_profiles_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.paste_profiles_pushButton)

        self.set_linear_combination_profile_pushButton = QPushButton(self.frame_12)
        self.set_linear_combination_profile_pushButton.setObjectName(u"set_linear_combination_profile_pushButton")
        icon17 = QIcon()
        icon17.addFile(u":/Icons/icons/copy2right.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.set_linear_combination_profile_pushButton.setIcon(icon17)
        self.set_linear_combination_profile_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.set_linear_combination_profile_pushButton)

        self.device_type_magnitude_comboBox_2 = QComboBox(self.frame_12)
        self.device_type_magnitude_comboBox_2.setObjectName(u"device_type_magnitude_comboBox_2")
        self.device_type_magnitude_comboBox_2.setMinimumSize(QSize(200, 0))

        self.horizontalLayout_4.addWidget(self.device_type_magnitude_comboBox_2)

        self.horizontalSpacer_13 = QSpacerItem(267, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_4.addItem(self.horizontalSpacer_13)

        self.profile_add_pushButton = QPushButton(self.frame_12)
        self.profile_add_pushButton.setObjectName(u"profile_add_pushButton")
        self.profile_add_pushButton.setIcon(icon4)
        self.profile_add_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.profile_add_pushButton)

        self.profile_subtract_pushButton = QPushButton(self.frame_12)
        self.profile_subtract_pushButton.setObjectName(u"profile_subtract_pushButton")
        self.profile_subtract_pushButton.setIcon(icon5)
        self.profile_subtract_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.profile_subtract_pushButton)

        self.profile_multiply_pushButton = QPushButton(self.frame_12)
        self.profile_multiply_pushButton.setObjectName(u"profile_multiply_pushButton")
        icon18 = QIcon()
        icon18.addFile(u":/Icons/icons/multiply.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.profile_multiply_pushButton.setIcon(icon18)
        self.profile_multiply_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.profile_multiply_pushButton)

        self.profile_divide_pushButton = QPushButton(self.frame_12)
        self.profile_divide_pushButton.setObjectName(u"profile_divide_pushButton")
        icon19 = QIcon()
        icon19.addFile(u":/Icons/icons/divide.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.profile_divide_pushButton.setIcon(icon19)
        self.profile_divide_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.profile_divide_pushButton)

        self.set_profile_value_pushButton = QPushButton(self.frame_12)
        self.set_profile_value_pushButton.setObjectName(u"set_profile_value_pushButton")
        icon20 = QIcon()
        icon20.addFile(u":/Icons/icons/copy2up.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.set_profile_value_pushButton.setIcon(icon20)
        self.set_profile_value_pushButton.setFlat(True)

        self.horizontalLayout_4.addWidget(self.set_profile_value_pushButton)

        self.profile_factor_doubleSpinBox = QDoubleSpinBox(self.frame_12)
        self.profile_factor_doubleSpinBox.setObjectName(u"profile_factor_doubleSpinBox")
        self.profile_factor_doubleSpinBox.setMinimum(-999999.000000000000000)
        self.profile_factor_doubleSpinBox.setMaximum(9999999.000000000000000)
        self.profile_factor_doubleSpinBox.setValue(1.000000000000000)

        self.horizontalLayout_4.addWidget(self.profile_factor_doubleSpinBox)


        self.verticalLayout_42.addWidget(self.frame_12)

        icon21 = QIcon()
        icon21.addFile(u":/Icons/icons/time_series.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_5.addTab(self.tab_16, icon21, "")
        self.commentsTab = QWidget()
        self.commentsTab.setObjectName(u"commentsTab")
        self.verticalLayout_18 = QVBoxLayout(self.commentsTab)
        self.verticalLayout_18.setObjectName(u"verticalLayout_18")
        self.comments_textEdit = QTextEdit(self.commentsTab)
        self.comments_textEdit.setObjectName(u"comments_textEdit")

        self.verticalLayout_18.addWidget(self.comments_textEdit)

        icon22 = QIcon()
        icon22.addFile(u":/Icons/icons/edit.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.tabWidget_5.addTab(self.commentsTab, icon22, "")

        self.verticalLayout_26.addWidget(self.tabWidget_5)

        self.dataStructuresSplitter.addWidget(self.frame_38)

        self.verticalLayout_8.addWidget(self.dataStructuresSplitter)


        self.retranslateUi(DataBaseTabWidget)

        self.tabWidget_5.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(DataBaseTabWidget)
    # setupUi

    def retranslateUi(self, DataBaseTabWidget):
#if QT_CONFIG(tooltip)
        self.device_tree_search_lineEdit.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p>Type anything to search the device. </p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.device_tree_search_lineEdit.setPlaceholderText(QCoreApplication.translate("DataBaseTabWidget", u"Search device type", None))
#if QT_CONFIG(tooltip)
        self.smart_search_lineEdit.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p>Type anything to search on the name property. </p><p><br/></p><p>For more advanced searches you can compose a filter expression:</p><p><span style=\" font-weight:700;\">Subjects:</span></p><p>col, idx, val, colobj, idxobj</p><p>colobj and idxobj allow accessing the objects that may be represented at the index or the columns. With these you can access their internal properties for filtering.</p><p>If none is specified idxobj is taken</p><p><span style=\" font-weight:700;\">Operators:</span></p><p>&gt;, &lt;, &gt;=, &lt;=, !=, =, like, notlike, starts, ends</p><p><span style=\" font-weight:700;\">Examples:</span></p><p>Filter all object names that are similar to 'alba' and their Vnom property &gt; 200</p><p>-&gt; idx<span style=\" font-style:italic;\">obj.name like alba and idxobj.Vnom &gt; 200</span></p><p><span style=\" font-style:italic;\">Equivalently:</span></p><p><span style=\" font-style:italic;\">-&gt; name like alba and Vnom &gt; 200</span></p><p>[Enter] to search </p></body></html"
                        ">", None))
#endif // QT_CONFIG(tooltip)
        self.smart_search_lineEdit.setPlaceholderText(QCoreApplication.translate("DataBaseTabWidget", u"Device smart search", None))
#if QT_CONFIG(tooltip)
        self.filter_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Smart filter", None))
#endif // QT_CONFIG(tooltip)
        self.filter_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.structure_analysis_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Histogram</span></p><p>Run the histogram analysis of the selected data structure</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.structure_analysis_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.goToTsPointComboBox.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Select the time series point to search", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.goToTsPointButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Search and navigate to the selected time series point", None))
#endif // QT_CONFIG(tooltip)
        self.goToTsPointButton.setText("")
#if QT_CONFIG(tooltip)
        self.set_profile_state_button.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Snapshot</span></p><p>Assign the values of the selected time step into the snapshot</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.set_profile_state_button.setText("")
#if QT_CONFIG(tooltip)
        self.db_step_slider.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Time slider</span></p><p>Move this time slider to select the appropriate time slot to view.</p><p>The first position sets the snapshot values, the rest attend to the time series values.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.db_step_label.setText(QCoreApplication.translate("DataBaseTabWidget", u"Snapshot", None))
#if QT_CONFIG(tooltip)
        self.add_object_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Add new object", None))
#endif // QT_CONFIG(tooltip)
        self.add_object_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.delete_selected_objects_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Delete selection", None))
#endif // QT_CONFIG(tooltip)
        self.delete_selected_objects_pushButton.setText("")
        self.tabWidget_5.setTabText(self.tabWidget_5.indexOf(self.tab_15), QCoreApplication.translate("DataBaseTabWidget", u"Objects", None))
        self.association_units_label.setText(QCoreApplication.translate("DataBaseTabWidget", u"...", None))
        self.tabWidget_5.setTabText(self.tabWidget_5.indexOf(self.tab_2), QCoreApplication.translate("DataBaseTabWidget", u"Associations", None))
#if QT_CONFIG(tooltip)
        self.time_series_scenario_comboBox.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Scenario selection", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.device_type_magnitude_comboBox.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Magnitude with profile", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.new_profiles_structure_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Create profiles</span></p><p>This will create all the object's profiles</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.new_profiles_structure_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.delete_profiles_structure_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Delete profiles</span></p><p>This will delete all the profiles and leave the snapshot.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.delete_profiles_structure_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.edit_profiles_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Import profiles</span></p><p>Import from data in CSV or Excel files</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.edit_profiles_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.edit_profiles_from_models_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Import profiles from grid models. </span></p><p>This is, load many individual grids in any of the supported VeraGrid formats and take the operational data from them, aplying them to all the profiles.</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.edit_profiles_from_models_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.crop_profiles_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p>Time series  crop to the selected time interval</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.crop_profiles_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.crop_cluster_profiles_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p>Time series crop to the clusteres time indices.</p><p>For that you need cluster simulation in memory</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.crop_cluster_profiles_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.plot_time_series_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Plot the selected object's profile", None))
#endif // QT_CONFIG(tooltip)
        self.plot_time_series_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.copy_profile_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Copy data</span></p><p>Copy displayed profile</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.copy_profile_pushButton.setStatusTip("")
#endif // QT_CONFIG(statustip)
        self.copy_profile_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.paste_profiles_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Paste data</span></p><p>Paste clipboard into the displayed profile</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.paste_profiles_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.set_linear_combination_profile_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"<html><head/><body><p><span style=\" font-weight:700;\">Copy profile</span></p><p>Copy the current profile into the profile selected by the drop-down selector</p></body></html>", None))
#endif // QT_CONFIG(tooltip)
        self.set_linear_combination_profile_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.device_type_magnitude_comboBox_2.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Profile where to copy the current profile", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.profile_add_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Add value to the profile", None))
#endif // QT_CONFIG(tooltip)
        self.profile_add_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.profile_subtract_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Subtract value from the profile", None))
#endif // QT_CONFIG(tooltip)
        self.profile_subtract_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.profile_multiply_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Multiply the profile by a value", None))
#endif // QT_CONFIG(tooltip)
        self.profile_multiply_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.profile_divide_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Divide the profile by a value", None))
#endif // QT_CONFIG(tooltip)
        self.profile_divide_pushButton.setText("")
#if QT_CONFIG(tooltip)
        self.set_profile_value_pushButton.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Set the value to all or to the selection", None))
#endif // QT_CONFIG(tooltip)
        self.set_profile_value_pushButton.setText("")
        self.tabWidget_5.setTabText(self.tabWidget_5.indexOf(self.tab_16), QCoreApplication.translate("DataBaseTabWidget", u"Time series", None))
#if QT_CONFIG(tooltip)
        self.comments_textEdit.setToolTip(QCoreApplication.translate("DataBaseTabWidget", u"Write here some comments about the grid", None))
#endif // QT_CONFIG(tooltip)
        self.comments_textEdit.setPlaceholderText(QCoreApplication.translate("DataBaseTabWidget", u"Type here your comments about the model", None))
        self.tabWidget_5.setTabText(self.tabWidget_5.indexOf(self.commentsTab), QCoreApplication.translate("DataBaseTabWidget", u"Comments", None))
        pass
    # retranslateUi

