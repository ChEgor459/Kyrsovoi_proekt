import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
from PySide6.QtWidgets import QApplication, QDialog
from views.admin_window import AdminConfirmDialog

class AdminFormsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def test_confirmation_can_cancel(self):
        dialog = AdminConfirmDialog("Удаление", "Подтвердите", language="ru")
        self.assertEqual(dialog.result(), 0)
        dialog.reject()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
    def test_confirmation_accepts(self):
        dialog = AdminConfirmDialog("Delete", "Confirm", language="en")
        dialog.accept()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)

if __name__ == "__main__": unittest.main()
