# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'transformer_nw_impedances_editor.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QHBoxLayout, QHeaderView,
    QLabel, QPushButton, QSizePolicy, QSpacerItem,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

class Ui_TransformerNWImpedancesWidget(object):
    def setupUi(self, TransformerNWImpedancesWidget):
        if not TransformerNWImpedancesWidget.objectName():
            TransformerNWImpedancesWidget.setObjectName(u"TransformerNWImpedancesWidget")
        self.impedance_triplets_layout = QVBoxLayout(TransformerNWImpedancesWidget)
        self.impedance_triplets_layout.setObjectName(u"impedance_triplets_layout")
        self.description_label = QLabel(TransformerNWImpedancesWidget)
        self.description_label.setObjectName(u"description_label")
        self.description_label.setWordWrap(True)

        self.impedance_triplets_layout.addWidget(self.description_label)

        self.impedance_triplets_table = QTableWidget(TransformerNWImpedancesWidget)
        if (self.impedance_triplets_table.columnCount() < 4):
            self.impedance_triplets_table.setColumnCount(4)
        __qtablewidgetitem = QTableWidgetItem()
        self.impedance_triplets_table.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.impedance_triplets_table.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        __qtablewidgetitem2 = QTableWidgetItem()
        self.impedance_triplets_table.setHorizontalHeaderItem(2, __qtablewidgetitem2)
        __qtablewidgetitem3 = QTableWidgetItem()
        self.impedance_triplets_table.setHorizontalHeaderItem(3, __qtablewidgetitem3)
        self.impedance_triplets_table.setObjectName(u"impedance_triplets_table")
        self.impedance_triplets_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.impedance_triplets_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        self.impedance_triplets_layout.addWidget(self.impedance_triplets_table)

        self.impedance_triplets_buttons = QHBoxLayout()
        self.impedance_triplets_buttons.setObjectName(u"impedance_triplets_buttons")
        self.add_impedance_triplet_button = QPushButton(TransformerNWImpedancesWidget)
        self.add_impedance_triplet_button.setObjectName(u"add_impedance_triplet_button")

        self.impedance_triplets_buttons.addWidget(self.add_impedance_triplet_button)

        self.remove_impedance_triplet_button = QPushButton(TransformerNWImpedancesWidget)
        self.remove_impedance_triplet_button.setObjectName(u"remove_impedance_triplet_button")

        self.impedance_triplets_buttons.addWidget(self.remove_impedance_triplet_button)

        self.horizontal_spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.impedance_triplets_buttons.addItem(self.horizontal_spacer)

        self.apply_impedance_triplets_button = QPushButton(TransformerNWImpedancesWidget)
        self.apply_impedance_triplets_button.setObjectName(u"apply_impedance_triplets_button")

        self.impedance_triplets_buttons.addWidget(self.apply_impedance_triplets_button)


        self.impedance_triplets_layout.addLayout(self.impedance_triplets_buttons)


        self.retranslateUi(TransformerNWImpedancesWidget)

        QMetaObject.connectSlotsByName(TransformerNWImpedancesWidget)
    # setupUi

    def retranslateUi(self, TransformerNWImpedancesWidget):
        self.description_label.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"Each row defines the impedance between winding indices i and j in p.u.", None))
        ___qtablewidgetitem = self.impedance_triplets_table.horizontalHeaderItem(0)
        if ___qtablewidgetitem is not None:
            ___qtablewidgetitem.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"i", None))
        else:
            pass
        ___qtablewidgetitem1 = self.impedance_triplets_table.horizontalHeaderItem(1)
        if ___qtablewidgetitem1 is not None:
            ___qtablewidgetitem1.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"j", None))
        else:
            pass
        ___qtablewidgetitem2 = self.impedance_triplets_table.horizontalHeaderItem(2)
        if ___qtablewidgetitem2 is not None:
            ___qtablewidgetitem2.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"R (p.u.)", None))
        else:
            pass
        ___qtablewidgetitem3 = self.impedance_triplets_table.horizontalHeaderItem(3)
        if ___qtablewidgetitem3 is not None:
            ___qtablewidgetitem3.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"X (p.u.)", None))
        else:
            pass
        self.add_impedance_triplet_button.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"Add row", None))
        self.remove_impedance_triplet_button.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"Remove row", None))
        self.apply_impedance_triplets_button.setText(QCoreApplication.translate("TransformerNWImpedancesWidget", u"Apply", None))
        pass
    # retranslateUi

