# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'dynamic_editor_validation_dialog.ui'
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
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QApplication, QComboBox,
    QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
    QLabel, QPushButton, QSizePolicy, QSpacerItem,
    QTabWidget, QTableView, QVBoxLayout, QWidget)

class Ui_ValidationSectionDialog(object):
    def setupUi(self, ValidationSectionDialog):
        if not ValidationSectionDialog.objectName():
            ValidationSectionDialog.setObjectName(u"ValidationSectionDialog")
        ValidationSectionDialog.resize(920, 600)
        ValidationSectionDialog.setMinimumSize(QSize(700, 420))
        self.mainLayout = QVBoxLayout(ValidationSectionDialog)
        self.mainLayout.setSpacing(6)
        self.mainLayout.setObjectName(u"mainLayout")
        self.mainLayout.setContentsMargins(6, 6, 6, 6)
        self.tabWidget = QTabWidget(ValidationSectionDialog)
        self.tabWidget.setObjectName(u"tabWidget")
        self.validationTab = QWidget()
        self.validationTab.setObjectName(u"validationTab")
        self.validationLayout = QVBoxLayout(self.validationTab)
        self.validationLayout.setSpacing(6)
        self.validationLayout.setObjectName(u"validationLayout")
        self.validationLayout.setContentsMargins(6, 6, 6, 6)
        self.introLabel = QLabel(self.validationTab)
        self.introLabel.setObjectName(u"introLabel")
        self.introLabel.setWordWrap(True)

        self.validationLayout.addWidget(self.introLabel)

        self.summaryFilterLayout = QHBoxLayout()
        self.summaryFilterLayout.setSpacing(6)
        self.summaryFilterLayout.setObjectName(u"summaryFilterLayout")
        self.summaryLabel = QLabel(self.validationTab)
        self.summaryLabel.setObjectName(u"summaryLabel")
        font = QFont()
        font.setBold(True)
        self.summaryLabel.setFont(font)

        self.summaryFilterLayout.addWidget(self.summaryLabel)

        self.summaryHorizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.summaryFilterLayout.addItem(self.summaryHorizontalSpacer)

        self.filterLabel = QLabel(self.validationTab)
        self.filterLabel.setObjectName(u"filterLabel")

        self.summaryFilterLayout.addWidget(self.filterLabel)

        self.resultsFilterComboBox = QComboBox(self.validationTab)
        self.resultsFilterComboBox.setObjectName(u"resultsFilterComboBox")
        self.resultsFilterComboBox.setMinimumSize(QSize(220, 0))

        self.summaryFilterLayout.addWidget(self.resultsFilterComboBox)


        self.validationLayout.addLayout(self.summaryFilterLayout)

        self.resultsTableView = QTableView(self.validationTab)
        self.resultsTableView.setObjectName(u"resultsTableView")
        self.resultsTableView.setMinimumSize(QSize(0, 220))
        self.resultsTableView.setAlternatingRowColors(True)
        self.resultsTableView.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.resultsTableView.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.resultsTableView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.resultsTableView.setWordWrap(True)
        self.resultsTableView.horizontalHeader().setStretchLastSection(True)
        self.resultsTableView.verticalHeader().setVisible(False)

        self.validationLayout.addWidget(self.resultsTableView)

        self.emptyStateLabel = QLabel(self.validationTab)
        self.emptyStateLabel.setObjectName(u"emptyStateLabel")
        self.emptyStateLabel.setVisible(False)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.emptyStateLabel.sizePolicy().hasHeightForWidth())
        self.emptyStateLabel.setSizePolicy(sizePolicy)
        self.emptyStateLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.emptyStateLabel.setWordWrap(True)

        self.validationLayout.addWidget(self.emptyStateLabel)

        self.issuesButtonLayout = QHBoxLayout()
        self.issuesButtonLayout.setSpacing(6)
        self.issuesButtonLayout.setObjectName(u"issuesButtonLayout")
        self.showIssuesButton = QPushButton(self.validationTab)
        self.showIssuesButton.setObjectName(u"showIssuesButton")

        self.issuesButtonLayout.addWidget(self.showIssuesButton)

        self.issuesHorizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.issuesButtonLayout.addItem(self.issuesHorizontalSpacer)


        self.validationLayout.addLayout(self.issuesButtonLayout)

        self.tabWidget.addTab(self.validationTab, "")
        self.inspectTab = QWidget()
        self.inspectTab.setObjectName(u"inspectTab")
        self.inspectLayout = QVBoxLayout(self.inspectTab)
        self.inspectLayout.setSpacing(6)
        self.inspectLayout.setObjectName(u"inspectLayout")
        self.inspectLayout.setContentsMargins(6, 6, 6, 6)
        self.tabWidget.addTab(self.inspectTab, "")

        self.mainLayout.addWidget(self.tabWidget)

        self.buttonBox = QDialogButtonBox(ValidationSectionDialog)
        self.buttonBox.setObjectName(u"buttonBox")
        self.buttonBox.setOrientation(Qt.Orientation.Horizontal)
        self.buttonBox.setStandardButtons(QDialogButtonBox.StandardButton.Ok)

        self.mainLayout.addWidget(self.buttonBox)

#if QT_CONFIG(shortcut)
        self.filterLabel.setBuddy(self.resultsFilterComboBox)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(ValidationSectionDialog)
        self.buttonBox.accepted.connect(ValidationSectionDialog.accept)

        self.tabWidget.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(ValidationSectionDialog)
    # setupUi

    def retranslateUi(self, ValidationSectionDialog):
        ValidationSectionDialog.setWindowTitle(QCoreApplication.translate("ValidationSectionDialog", u"Model Validation and Inspection", None))
        self.introLabel.setText(QCoreApplication.translate("ValidationSectionDialog", u"Check the edited model's equation counts, variable names, parameter mappings, and variable initialization. This report is informational and does not block saving the model.", None))
        self.summaryLabel.setText("")
        self.filterLabel.setText(QCoreApplication.translate("ValidationSectionDialog", u"Show:", None))
#if QT_CONFIG(tooltip)
        self.resultsFilterComboBox.setToolTip(QCoreApplication.translate("ValidationSectionDialog", u"Filter validation results by check", None))
#endif // QT_CONFIG(tooltip)
        self.emptyStateLabel.setText(QCoreApplication.translate("ValidationSectionDialog", u"No validation results match this filter.", None))
#if QT_CONFIG(tooltip)
        self.showIssuesButton.setToolTip(QCoreApplication.translate("ValidationSectionDialog", u"Show issues in the model", None))
#endif // QT_CONFIG(tooltip)
        self.showIssuesButton.setText(QCoreApplication.translate("ValidationSectionDialog", u"Show Issues", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.validationTab), QCoreApplication.translate("ValidationSectionDialog", u"Validate", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.inspectTab), QCoreApplication.translate("ValidationSectionDialog", u"Inspect model", None))
    # retranslateUi

