from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QAbstractItemView,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from .processor import (
    ProcessSettings,
    ProcessedRow,
    process_program,
    set_fast_travel_z,
    set_plunge_feed,
    set_spindle_speed,
    insert_safe_start_block,
    normalize_line_numbers,
)


class GCodeProcessorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle('CNC G-code Post Processor')
        self.resize(1200, 820)
        self.original_program = ''
        self.current_program = ''
        self.output_text = ''
        self.processed_rows: list[ProcessedRow] = []
        self.dark_mode = True
        self.setAcceptDrops(True)
        self._build_ui()
        self._apply_theme()

    def _build_ui(self) -> None:
        tabs = QTabWidget()
        tabs.addTab(self._build_inspect_tab(), 'Inspect')
        tabs.addTab(self._build_process_tab(), 'Process')
        tabs.addTab(self._build_checks_tab(), 'Checks and statistics')
        tabs.addTab(self._build_reference_tab(), 'Reference and settings')
        self.setCentralWidget(tabs)

    def _build_inspect_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)

        controls = QHBoxLayout()
        load_button = QPushButton('Load G-code')
        load_button.clicked.connect(self.load_file)
        save_button = QPushButton('Save processed output')
        save_button.clicked.connect(self.save_output)
        self.theme_button = QPushButton('Toggle dark mode')
        self.theme_button.clicked.connect(self.toggle_theme)
        controls.addWidget(load_button)
        controls.addWidget(save_button)
        controls.addWidget(self.theme_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(['Source line', 'Meaning', 'Original G-code', 'Modified G-code', 'Status'])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        left_layout.addWidget(self.table)
        splitter.addWidget(left_panel)

        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_host = QWidget()
        settings_layout = QVBoxLayout(settings_host)
        self._build_settings_panel(settings_layout, include_convert_button=True)
        settings_scroll.setWidget(settings_host)
        settings_scroll.setMinimumWidth(360)
        splitter.addWidget(settings_scroll)
        splitter.setSizes([900, 420])
        return root

    def _build_process_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)
        note = QLabel(
            'Primary processing controls are now on the Inspect tab in the right-hand settings panel. '
            'Load a file, adjust settings, then click Convert.'
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
        return root

    def _build_settings_panel(self, layout: QVBoxLayout, include_convert_button: bool) -> None:

        rapid_group = QGroupBox('Safe rapid conversion')
        rapid_layout = QFormLayout(rapid_group)
        self.safe_rapid = self._add_check('Convert safe travel moves', True)
        rapid_layout.addRow('Convert safe travel moves', self.safe_rapid)
        layout.addWidget(rapid_group)

        overrides_group = QGroupBox('Overrides')
        overrides_layout = QFormLayout(overrides_group)
        self.feed_override = self._add_spin(10.0, 400.0, 100.0)
        self.spindle_override = self._add_spin(10.0, 400.0, 100.0)
        overrides_layout.addRow('Feed override (%)', self.feed_override)
        overrides_layout.addRow('Spindle override (%)', self.spindle_override)
        layout.addWidget(overrides_group)

        offsets_group = QGroupBox('XYZ offsets')
        offsets_layout = QFormLayout(offsets_group)
        self.x_offset = self._add_spin(-1000.0, 1000.0, 0.0)
        self.y_offset = self._add_spin(-1000.0, 1000.0, 0.0)
        self.z_offset = self._add_spin(-1000.0, 1000.0, 0.0)
        offsets_layout.addRow('X offset', self.x_offset)
        offsets_layout.addRow('Y offset', self.y_offset)
        offsets_layout.addRow('Z offset', self.z_offset)
        layout.addWidget(offsets_group)

        tool_group = QGroupBox('Tool changes')
        tool_layout = QFormLayout(tool_group)
        self.replace_tool_change = self._add_check('Replace M6 with manual sequence', False)
        tool_layout.addRow('Tool change replacement', self.replace_tool_change)

        self.tool_sequence_edit = QTextEdit('M5\nG91\nG0 Z10\nG90')
        tool_layout.addRow('Manual tool-change sequence', self.tool_sequence_edit)
        layout.addWidget(tool_group)

        start_end_group = QGroupBox('Start/end code')
        start_end_layout = QFormLayout(start_end_group)
        self.start_code_edit = QTextEdit('G21\nG90')
        self.end_code_edit = QTextEdit('M2')
        start_end_layout.addRow('Start code', self.start_code_edit)
        start_end_layout.addRow('End code', self.end_code_edit)
        layout.addWidget(start_end_group)

        rules_group = QGroupBox('Replacement rules')
        rules_layout = QFormLayout(rules_group)
        self.rules_edit = QTextEdit('G28 Z0 -> G92 Z0\nG0 Z0 -> G0 Z0.1')
        rules_layout.addRow('Rules (old -> new)', self.rules_edit)
        layout.addWidget(rules_group)

        shortcuts_group = QGroupBox('Document shortcuts')
        shortcuts_layout = QFormLayout(shortcuts_group)
        self.fast_travel_z_shortcut = self._add_spin(-1000.0, 1000.0, 5.0)
        self.plunge_feed_shortcut = self._add_spin(1.0, 50000.0, 120.0)
        self.spindle_speed_shortcut = self._add_spin(0.0, 100000.0, 1500.0)
        self.spindle_speed_shortcut.setDecimals(0)
        self.line_number_start_shortcut = self._add_int_spin(1, 1000000, 10)
        self.line_number_step_shortcut = self._add_int_spin(1, 1000000, 10)
        self.safe_start_block_edit = QTextEdit('G21\nG90\nG17\nG94')
        set_fast_travel_button = QPushButton('Set fast travel Z')
        set_fast_travel_button.clicked.connect(self.apply_fast_travel_shortcut)
        set_plunge_feed_button = QPushButton('Set plunge feed')
        set_plunge_feed_button.clicked.connect(self.apply_plunge_feed_shortcut)
        set_spindle_speed_button = QPushButton('Set spindle speed')
        set_spindle_speed_button.clicked.connect(self.apply_spindle_speed_shortcut)
        insert_safe_start_button = QPushButton('Insert safe start block')
        insert_safe_start_button.clicked.connect(self.apply_safe_start_block_shortcut)
        normalize_line_numbers_button = QPushButton('Normalize line numbers')
        normalize_line_numbers_button.clicked.connect(self.apply_normalize_line_numbers_shortcut)
        shortcuts_layout.addRow('Set fast travel to Z', self.fast_travel_z_shortcut)
        shortcuts_layout.addRow('', set_fast_travel_button)
        shortcuts_layout.addRow('Set plunge feed to F', self.plunge_feed_shortcut)
        shortcuts_layout.addRow('', set_plunge_feed_button)
        shortcuts_layout.addRow('Set spindle speed to S', self.spindle_speed_shortcut)
        shortcuts_layout.addRow('', set_spindle_speed_button)
        shortcuts_layout.addRow('Safe start block lines', self.safe_start_block_edit)
        shortcuts_layout.addRow('', insert_safe_start_button)
        shortcuts_layout.addRow('Line number start', self.line_number_start_shortcut)
        shortcuts_layout.addRow('Line number step', self.line_number_step_shortcut)
        shortcuts_layout.addRow('', normalize_line_numbers_button)
        layout.addWidget(shortcuts_group)

        if include_convert_button:
            self.convert_button = QPushButton('Convert')
            self.convert_button.setEnabled(False)
            self.convert_button.clicked.connect(self.apply_processing)
            self.convert_status_label = QLabel('Load a G-code file to enable conversion.')
            self.convert_status_label.setWordWrap(True)
            layout.addWidget(self.convert_button)
            layout.addWidget(self.convert_status_label)
        layout.addStretch(1)

    def _build_checks_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)
        self.issues_box = QTextEdit()
        self.issues_box.setReadOnly(True)
        layout.addWidget(self.issues_box)
        return root

    def _build_reference_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)
        ref = QTextEdit()
        ref.setReadOnly(True)
        ref.setPlainText(
            'G0 = Rapid move\n'
            'G1 = Feed move\n'
            'G90 = Absolute positioning\n'
            'G91 = Relative positioning\n'
            'G21 = Millimetres\n'
            'M3 = Spindle on\n'
            'M5 = Spindle stop\n'
            'M6 = Tool change\n'
            'M2 = Program end\n'
            'F = Feed rate\n'
            'S = Spindle speed\n'
            'The app preserves uncertain operations and warns instead of rewriting them silently.\n'
        )
        layout.addWidget(ref)
        return root

    def _add_check(self, label: str, default: bool) -> QCheckBox:
        cb = QCheckBox(label)
        cb.setChecked(default)
        return cb

    def _add_spin(self, minimum: float, maximum: float, default: float) -> QDoubleSpinBox:
        widget = QDoubleSpinBox()
        widget.setRange(minimum, maximum)
        widget.setValue(default)
        widget.setDecimals(2)
        widget.setSingleStep(1.0)
        return widget

    def _add_int_spin(self, minimum: int, maximum: int, default: int) -> QSpinBox:
        widget = QSpinBox()
        widget.setRange(minimum, maximum)
        widget.setValue(default)
        return widget

    def toggle_theme(self) -> None:
        self.dark_mode = not self.dark_mode
        self._apply_theme()

    def _apply_theme(self) -> None:
        palette = QPalette()
        if self.dark_mode:
            palette.setColor(QPalette.Window, QColor(18, 18, 18))
            palette.setColor(QPalette.WindowText, QColor(240, 240, 240))
            palette.setColor(QPalette.Base, QColor(28, 28, 28))
            palette.setColor(QPalette.AlternateBase, QColor(40, 40, 40))
            palette.setColor(QPalette.ToolTipBase, QColor(255, 255, 255))
            palette.setColor(QPalette.ToolTipText, QColor(0, 0, 0))
            palette.setColor(QPalette.Text, QColor(240, 240, 240))
            palette.setColor(QPalette.Button, QColor(53, 53, 53))
            palette.setColor(QPalette.ButtonText, QColor(240, 240, 240))
            palette.setColor(QPalette.Light, QColor(68, 68, 68))
            palette.setColor(QPalette.Midlight, QColor(52, 52, 52))
            palette.setColor(QPalette.Mid, QColor(42, 42, 42))
            palette.setColor(QPalette.Dark, QColor(18, 18, 18))
            palette.setColor(QPalette.Shadow, QColor(0, 0, 0))
            palette.setColor(QPalette.Highlight, QColor(70, 130, 180))
            palette.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
            palette.setColor(QPalette.Link, QColor(96, 180, 255))
            palette.setColor(QPalette.LinkVisited, QColor(148, 116, 255))
            stylesheet = '''
                QWidget { background-color: #121212; color: #f0f0f0; }
                QTableWidget, QTextEdit, QLineEdit, QPlainTextEdit { background-color: #1c1c1c; color: #f0f0f0; border: 1px solid #3d3d3d; }
                QPushButton { background-color: #3a3a3a; color: #f0f0f0; border: 1px solid #5b5b5b; padding: 6px 12px; }
                QTabWidget::pane { border: 1px solid #3d3d3d; top: -1px; }
                QTabWidget::tab-bar { alignment: left; }
                QTabBar::tab {
                    background-color: #202020;
                    color: #ffffff;
                    border: 1px solid #4f4f4f;
                    padding: 8px 14px;
                    margin-right: 2px;
                    font-weight: 600;
                }
                QTabBar::tab:selected {
                    background-color: #2f6fd6;
                    color: #ffffff;
                    border-color: #5f95e8;
                }
                QTabBar::tab:!selected {
                    background-color: #242424;
                    color: #f4f4f4;
                }
                QTabBar::tab:hover:!selected { background-color: #313131; }
                QTabBar::tab:disabled { color: #9a9a9a; }
                QCheckBox { color: #f5f5f5; }
                QGroupBox { border: 1px solid #3d3d3d; margin-top: 8px; }
                QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 3px; color: #ffffff; }
                QHeaderView::section { background-color: #2a2a2a; color: #f0f0f0; border: 1px solid #3d3d3d; }
            '''
        else:
            palette.setColor(QPalette.Window, QColor(240, 240, 240))
            palette.setColor(QPalette.WindowText, QColor(30, 30, 30))
            palette.setColor(QPalette.Base, QColor(255, 255, 255))
            palette.setColor(QPalette.AlternateBase, QColor(245, 245, 245))
            palette.setColor(QPalette.ToolTipBase, QColor(255, 255, 255))
            palette.setColor(QPalette.ToolTipText, QColor(0, 0, 0))
            palette.setColor(QPalette.Text, QColor(30, 30, 30))
            palette.setColor(QPalette.Button, QColor(230, 230, 230))
            palette.setColor(QPalette.ButtonText, QColor(30, 30, 30))
            palette.setColor(QPalette.Light, QColor(255, 255, 255))
            palette.setColor(QPalette.Midlight, QColor(245, 245, 245))
            palette.setColor(QPalette.Mid, QColor(220, 220, 220))
            palette.setColor(QPalette.Dark, QColor(180, 180, 180))
            palette.setColor(QPalette.Shadow, QColor(160, 160, 160))
            palette.setColor(QPalette.Highlight, QColor(76, 124, 192))
            palette.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
            palette.setColor(QPalette.Link, QColor(17, 118, 207))
            palette.setColor(QPalette.LinkVisited, QColor(93, 72, 171))
            stylesheet = '''
                QWidget { background-color: #f0f0f0; color: #1a1a1a; }
                QTableWidget, QTextEdit, QLineEdit, QPlainTextEdit { background-color: #ffffff; color: #1a1a1a; border: 1px solid #cfcfcf; }
                QPushButton { background-color: #e5e5e5; color: #1a1a1a; border: 1px solid #bdbdbd; padding: 6px 12px; }
                QTabWidget::pane { border: 1px solid #cfcfcf; top: -1px; }
                QTabWidget::tab-bar { alignment: left; }
                QTabBar::tab {
                    background-color: #dedede;
                    color: #111111;
                    border: 1px solid #bdbdbd;
                    padding: 8px 14px;
                    margin-right: 2px;
                    font-weight: 600;
                }
                QTabBar::tab:selected {
                    background-color: #2f6fd6;
                    color: #ffffff;
                    border-color: #2b5ca9;
                }
                QTabBar::tab:!selected {
                    background-color: #e2e2e2;
                    color: #111111;
                }
                QTabBar::tab:hover:!selected { background-color: #d6d6d6; }
                QTabBar::tab:disabled { color: #7f7f7f; }
                QGroupBox { border: 1px solid #cfcfcf; margin-top: 8px; }
                QHeaderView::section { background-color: #eaeaea; color: #1a1a1a; border: 1px solid #cfcfcf; }
            '''

        app = QApplication.instance()
        if app is not None:
            app.setPalette(palette)
            app.setStyleSheet(stylesheet)
        self.theme_button.setText('Toggle light mode' if self.dark_mode else 'Toggle dark mode')

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if not urls:
            return
        file_path = urls[0].toLocalFile()
        if file_path and Path(file_path).exists():
            loaded = Path(file_path).read_text(encoding='utf-8', errors='ignore')
            self.original_program = loaded
            self.current_program = loaded
            if hasattr(self, 'convert_button'):
                self.convert_button.setEnabled(True)
            self.apply_processing()
            event.acceptProposedAction()

    def _parse_multiline_text(self, widget: QTextEdit) -> list[str]:
        lines = []
        for line in widget.toPlainText().splitlines():
            cleaned = line.strip()
            if cleaned:
                lines.append(cleaned)
        return lines

    def _parse_replacement_rules(self, widget: QTextEdit) -> dict[str, str]:
        rules: dict[str, str] = {}
        for line in widget.toPlainText().splitlines():
            stripped = line.strip()
            if not stripped or '->' not in stripped:
                continue
            left, right = [part.strip() for part in stripped.split('->', 1)]
            if left and right:
                rules[left] = right
        return rules

    def _count_line_changes(self, source: str, modified: str) -> int:
        source_lines = source.splitlines()
        modified_lines = modified.splitlines()
        pair_count = min(len(source_lines), len(modified_lines))
        changed = 0
        for idx in range(pair_count):
            if source_lines[idx] != modified_lines[idx]:
                changed += 1
        changed += abs(len(source_lines) - len(modified_lines))
        return changed

    def load_file(self) -> None:
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open G-code', '', 'G-code files (*.nc *.gcode *.tap *.txt)')
        if not file_name:
            return
        loaded = Path(file_name).read_text(encoding='utf-8', errors='ignore')
        self.original_program = loaded
        self.current_program = loaded
        if hasattr(self, 'convert_button'):
            self.convert_button.setEnabled(True)
        self.apply_processing()

    def apply_fast_travel_shortcut(self) -> None:
        if not self.current_program:
            QMessageBox.warning(self, 'No file loaded', 'Load a G-code file before applying shortcut edits.')
            return
        updated, changed = set_fast_travel_z(self.current_program, self.fast_travel_z_shortcut.value())
        self.current_program = updated
        self.apply_processing()
        QMessageBox.information(self, 'Shortcut applied', f'Updated {changed} rapid-move lines.')

    def apply_spindle_speed_shortcut(self) -> None:
        if not self.current_program:
            QMessageBox.warning(self, 'No file loaded', 'Load a G-code file before applying shortcut edits.')
            return
        updated, changed = set_spindle_speed(self.current_program, self.spindle_speed_shortcut.value())
        self.current_program = updated
        self.apply_processing()
        QMessageBox.information(self, 'Shortcut applied', f'Updated {changed} spindle lines.')

    def apply_plunge_feed_shortcut(self) -> None:
        if not self.current_program:
            QMessageBox.warning(self, 'No file loaded', 'Load a G-code file before applying shortcut edits.')
            return
        updated, changed = set_plunge_feed(self.current_program, self.plunge_feed_shortcut.value())
        self.current_program = updated
        self.apply_processing()
        QMessageBox.information(self, 'Shortcut applied', f'Updated {changed} plunge-feed lines.')

    def apply_safe_start_block_shortcut(self) -> None:
        if not self.current_program:
            QMessageBox.warning(self, 'No file loaded', 'Load a G-code file before applying shortcut edits.')
            return
        safe_start_lines = self._parse_multiline_text(self.safe_start_block_edit)
        updated, changed = insert_safe_start_block(self.current_program, safe_start_lines)
        self.current_program = updated
        self.apply_processing()
        QMessageBox.information(self, 'Shortcut applied', f'Inserted {changed} safe-start lines.')

    def apply_normalize_line_numbers_shortcut(self) -> None:
        if not self.current_program:
            QMessageBox.warning(self, 'No file loaded', 'Load a G-code file before applying shortcut edits.')
            return
        updated, changed = normalize_line_numbers(
            self.current_program,
            self.line_number_start_shortcut.value(),
            self.line_number_step_shortcut.value(),
        )
        self.current_program = updated
        self.apply_processing()
        QMessageBox.information(self, 'Shortcut applied', f'Normalized {changed} line-number rows.')

    def apply_processing(self) -> None:
        if not self.current_program:
            QMessageBox.warning(self, 'No file loaded', 'Load a G-code file before converting.')
            return

        settings = ProcessSettings(
            safe_rapid_conversion=self.safe_rapid.isChecked(),
            feed_override=self.feed_override.value() / 100.0,
            spindle_override=self.spindle_override.value() / 100.0,
            x_offset=self.x_offset.value(),
            y_offset=self.y_offset.value(),
            z_offset=self.z_offset.value(),
            start_code=self._parse_multiline_text(self.start_code_edit),
            end_code=self._parse_multiline_text(self.end_code_edit),
            replacement_rules=self._parse_replacement_rules(self.rules_edit),
            tool_change_sequence=self._parse_multiline_text(self.tool_sequence_edit),
            replace_tool_change=self.replace_tool_change.isChecked(),
        )

        modified, rows, warnings = process_program(self.current_program, settings)
        self.output_text = modified
        self.processed_rows = rows
        self.table.setRowCount(0)
        for row in rows:
            current_row = self.table.rowCount()
            self.table.insertRow(current_row)
            self.table.setItem(current_row, 0, QTableWidgetItem(str(row.line_number)))
            self.table.setItem(current_row, 1, QTableWidgetItem(row.meaning))
            self.table.setItem(current_row, 2, QTableWidgetItem(row.original))
            self.table.setItem(current_row, 3, QTableWidgetItem(row.modified))
            self.table.setItem(current_row, 4, QTableWidgetItem(row.status))
        self.issues_box.setPlainText('\n'.join(warnings) if warnings else 'No warnings.')
        if hasattr(self, 'convert_status_label'):
            changed_count = sum(1 for row in rows if row.status != 'UNCHANGED')
            if changed_count == 0:
                baseline = self.original_program if self.original_program else self.current_program
                changed_count = self._count_line_changes(baseline, modified)
            converted_at = datetime.now().strftime('%H:%M:%S')
            self.convert_status_label.setText(
                f'Converted at {converted_at}: {len(rows)} rows processed, {changed_count} row(s) changed, {len(warnings)} warning(s).'
            )

    def save_output(self) -> None:
        if not self.output_text:
            QMessageBox.warning(self, 'No output', 'There is no processed output to save yet.')
            return
        file_name, _ = QFileDialog.getSaveFileName(self, 'Save processed output', 'processed_output.nc', 'G-code files (*.nc *.gcode *.txt)')
        if not file_name:
            return
        Path(file_name).write_text(self.output_text, encoding='utf-8')


def main() -> None:
    app = QApplication([])
    app.setStyle('Fusion')
    window = GCodeProcessorWindow()
    window.show()
    app.exec()
