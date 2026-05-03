from .config_editor import ConfigEditorWidget
from .path_mapping_dialog import PathMappingDialog
from .diff_editor import DiffEditorWidget
from .folder_comparison import FolderComparisonWidget
from .comparison_dialog import FileComparisonDialog
from .batch_modify_dialog import BatchModifyDialog
from .global_search_widget import GlobalSearchWidget
from .history_dialog import HistoryDialog
from .history_detail_dialog import HistoryDetailDialog
from .document_viewer_widget import DocumentViewerWidget

__all__ = [
    'ConfigEditorWidget', 'PathMappingDialog',
    'DiffEditorWidget', 'FolderComparisonWidget', 'FileComparisonDialog',
    'BatchModifyDialog', 'GlobalSearchWidget',
    'HistoryDialog', 'HistoryDetailDialog', 'DocumentViewerWidget'
]
