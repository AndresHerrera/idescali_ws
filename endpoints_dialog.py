# -*- coding: utf-8 -*-

import os
from qgis.PyQt import uic
from qgis.PyQt.QtWidgets import QDialog

FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), 'endpoints_dialog_base.ui'))


class EndpointsDialog(QDialog, FORM_CLASS):
    def __init__(self, parent=None):
        super(EndpointsDialog, self).__init__(parent)
        self.setupUi(self)
