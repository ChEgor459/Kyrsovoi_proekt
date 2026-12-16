from PySide6.QtWidgets import QFileDialog

from services.ui_service import tr


def choose_image(parent, language, current_path=""):
    """Open the platform file picker for a project sketch or photograph."""
    filters = ";;".join(tr(language, key) for key in ("file_images_filter", "file_all_filter"))
    path, _ = QFileDialog.getOpenFileName(
        parent, tr(language, "file_dialog_title"), current_path, filters
    )
    return path
