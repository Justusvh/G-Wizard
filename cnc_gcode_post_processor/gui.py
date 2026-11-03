from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from .processor import ProcessSettings, ProcessedRow, process_program


class GCodeProcessorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle('CNC G-code Post Processor')
        self.resize(1200, 820)
        self.current_program = ''
        self.output_text = ''
        self.processed_rows: list[ProcessedRow] = []
        self._build_ui()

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

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(['Source line', 'Meaning', 'Original G-code', 'Modified G-code', 'Status'])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(self.table.SelectRows)
        layout.addWidget(self.table)

        controls = QHBoxLayout()
        load_button = QPushButton('Load G-code')
        load_button.clicked.connect(self.load_file)
        save_button = QPushButton('Save processed output')
        save_button.clicked.connect(self.save_output)
        controls.addWidget(load_button)
        controls.addWidget(save_button)
        layout.addLayout(controls)
        return root

    def _build_process_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)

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

        process_button = QPushButton('Reprocess')
        process_button.clicked.connect(self.apply_processing)
        layout.addWidget(process_button)
        return root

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

    def load_file(self) -> None:
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open G-code', '', 'G-code files (*.nc *.gcode *.tap *.txt)')
        if not file_name:
            return
        self.current_program = Path(file_name).read_text(encoding='utf-8', errors='ignore')
        self.apply_processing()

    def apply_processing(self) -> None:
        if not self.current_program:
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
    window = GCodeProcessorWindow()
    window.show()
    app.exec()
