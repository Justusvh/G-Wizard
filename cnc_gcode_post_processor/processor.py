from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .parser import parse_program, parse_tokens


@dataclass
class ProcessSettings:
    safe_rapid_conversion: bool = True
    feed_override: float = 1.0
    spindle_override: float = 1.0
    x_offset: float = 0.0
    y_offset: float = 0.0
    z_offset: float = 0.0
    start_code: List[str] = field(default_factory=lambda: ['G21', 'G90'])
    end_code: List[str] = field(default_factory=lambda: ['M2'])
    replacement_rules: Dict[str, str] = field(default_factory=dict)
    tool_change_sequence: List[str] = field(default_factory=lambda: ['M5', 'G91', 'G0 Z10', 'G90'])
    replace_tool_change: bool = False


@dataclass
class ProcessedRow:
    line_number: int
    original: str
    modified: str
    meaning: str
    status: str
    reason: str
    severity: str
    source_identity: str


def _rewrite_motion(line: str, command: str) -> str:
    tokens = re.findall(r'([A-Za-z])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)', line)
    if not tokens:
        return line

    output: List[str] = []
    for letter, value in tokens:
        letter_upper = letter.upper()
        if letter_upper == 'G':
            output.append(f'G{int(float(command.replace("G", "")))}')
        elif letter_upper == 'F':
            continue
        else:
            output.append(f'{letter_upper}{value}')

    return ' '.join(output).strip()


def _apply_replacement_rules(original: str, rules: Dict[str, str]) -> str:
    modified = original
    for key, value in rules.items():
        if key and key in modified:
            modified = modified.replace(key, value)
    return modified


def _apply_feed_override(line: str, settings: ProcessSettings) -> str:
    if settings.feed_override == 1.0:
        return line
    pattern = re.compile(r'F\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')
    return pattern.sub(lambda m: f'F{float(m.group(1)) * settings.feed_override:g}', line)


def _apply_spindle_override(line: str, settings: ProcessSettings) -> str:
    if settings.spindle_override == 1.0:
        return line
    pattern = re.compile(r'S\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')
    return pattern.sub(lambda m: f'S{float(m.group(1)) * settings.spindle_override:g}', line)


def _apply_xyz_offset(line: str, settings: ProcessSettings) -> str:
    if not line.strip():
        return line
    pattern = re.compile(r'([XYZ])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')

    def repl(match: re.Match[str]) -> str:
        letter = match.group(1).upper()
        value = float(match.group(2))
        offset_value = {'X': settings.x_offset, 'Y': settings.y_offset, 'Z': settings.z_offset}.get(letter, 0.0)
        return f'{letter}{value + offset_value:g}'

    return pattern.sub(repl, line)


def _replace_tool_change(line: str, settings: ProcessSettings) -> str:
    if not settings.replace_tool_change:
        return line
    if 'M6' in line.upper():
        return '; Manual tool change sequence\n' + '\n'.join(settings.tool_change_sequence)
    return line


def process_program(program_text: str, settings: ProcessSettings | None = None) -> Tuple[str, List[ProcessedRow], List[str]]:
    settings = settings or ProcessSettings()
    parsed = parse_program(program_text)
    output_lines: List[str] = []
    rows: List[ProcessedRow] = []
    warnings: List[str] = []

    for row in parsed:
        if row.is_empty:
            output_lines.append(row.raw)
            rows.append(ProcessedRow(row.source_line_number, row.raw, row.raw, row.meaning, 'UNCHANGED', '', 'INFO', 'SOURCE'))
            continue

        if row.is_comment:
            output_lines.append(row.raw)
            rows.append(ProcessedRow(row.source_line_number, row.raw, row.raw, row.meaning, 'UNCHANGED', 'Comment preserved', 'INFO', 'SOURCE'))
            continue

        modified = row.raw
        status = 'UNCHANGED'
        reason = ''
        severity = 'INFO'

        if settings.safe_rapid_conversion and row.safe_to_convert_to_rapid:
            modified = _rewrite_motion(modified, 'G0')
            status = 'MODIFIED'
            reason = 'Safe travel move converted to rapid'
            severity = 'WARNING'

        modified = _apply_feed_override(modified, settings)
        modified = _apply_spindle_override(modified, settings)
        modified = _apply_xyz_offset(modified, settings)
        modified = _apply_replacement_rules(modified, settings.replacement_rules)
        modified = _replace_tool_change(modified, settings)

        if modified != row.raw and status == 'UNCHANGED':
            status = 'MODIFIED'
            reason = 'Adjusted by active settings'
            severity = 'INFO'

        if 'G0' in modified.upper() and 'F' in modified.upper() and settings.safe_rapid_conversion:
            warnings.append(f'Line {row.source_line_number}: rapid conversion retained a feed-value for review.')

        output_lines.append(modified)
        rows.append(ProcessedRow(row.source_line_number, row.raw, modified, row.meaning, status, reason, severity, 'SOURCE'))

    if settings.start_code:
        output_lines = settings.start_code + output_lines
    if settings.end_code:
        output_lines = output_lines + settings.end_code

    return '\n'.join(output_lines), rows, warnings


def get_job_statistics(program_text: str) -> Dict[str, float]:
    parsed = parse_program(program_text)
    stats = {'line_count': 0, 'motion_lines': 0, 'feed_lines': 0, 'rapid_lines': 0}
    for row in parsed:
        if row.is_empty or row.is_comment:
            continue
        stats['line_count'] += 1
        if any(axis in row.tokens for axis in 'XYZ'):
            stats['motion_lines'] += 1
        if row.meaning == 'Feed move':
            stats['feed_lines'] += 1
        if row.meaning == 'Rapid move':
            stats['rapid_lines'] += 1
    return stats


def set_fast_travel_z(program_text: str, z_height: float) -> Tuple[str, int]:
    lines = program_text.splitlines()
    output: List[str] = []
    changed = 0
    z_pattern = re.compile(r'([Zz])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('(') or stripped.startswith(';'):
            output.append(line)
            continue

        tokens = parse_tokens(stripped.upper())
        if 'G' in tokens and tokens['G'] == 0:
            if z_pattern.search(line):
                updated = z_pattern.sub(f'Z{z_height:g}', line, count=1)
            else:
                updated = f'{line.rstrip()} Z{z_height:g}'
            if updated != line:
                changed += 1
            output.append(updated)
        else:
            output.append(line)

    return '\n'.join(output), changed


def set_spindle_speed(program_text: str, spindle_speed: float) -> Tuple[str, int]:
    lines = program_text.splitlines()
    output: List[str] = []
    changed = 0
    s_pattern = re.compile(r'([Ss])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('(') or stripped.startswith(';'):
            output.append(line)
            continue

        tokens = parse_tokens(stripped.upper())
        if 'M' in tokens and int(round(tokens['M'])) in {3, 4}:
            if s_pattern.search(line):
                updated = s_pattern.sub(f'S{spindle_speed:g}', line, count=1)
            else:
                updated = f'{line.rstrip()} S{spindle_speed:g}'
            if updated != line:
                changed += 1
            output.append(updated)
        else:
            output.append(line)

    return '\n'.join(output), changed


def set_plunge_feed(program_text: str, feed_rate: float) -> Tuple[str, int]:
    lines = program_text.splitlines()
    output: List[str] = []
    changed = 0
    f_pattern = re.compile(r'([Ff])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('(') or stripped.startswith(';'):
            output.append(line)
            continue

        tokens = parse_tokens(stripped.upper())
        is_linear_move = 'G' in tokens and int(round(tokens['G'])) == 1
        has_plunge_z = 'Z' in tokens and tokens['Z'] < 0
        if is_linear_move and has_plunge_z:
            if f_pattern.search(line):
                updated = f_pattern.sub(f'F{feed_rate:g}', line, count=1)
            else:
                updated = f'{line.rstrip()} F{feed_rate:g}'
            if updated != line:
                changed += 1
            output.append(updated)
        else:
            output.append(line)

    return '\n'.join(output), changed


def insert_safe_start_block(program_text: str, safe_start_lines: List[str]) -> Tuple[str, int]:
    block = [line.strip() for line in safe_start_lines if line.strip()]
    if not block:
        return program_text, 0
    prefix = '\n'.join(block)
    if not program_text.strip():
        return prefix, len(block)
    return f'{prefix}\n{program_text}', len(block)


def normalize_line_numbers(program_text: str, start: int = 10, step: int = 10) -> Tuple[str, int]:
    lines = program_text.splitlines()
    output: List[str] = []
    number = start
    changed = 0
    n_pattern = re.compile(r'^\s*[Nn]\d+\s*')

    for line in lines:
        if not line.strip():
            output.append(line)
            continue
        body = n_pattern.sub('', line, count=1).strip()
        updated = f'N{number} {body}'
        if updated != line:
            changed += 1
        output.append(updated)
        number += step

    return '\n'.join(output), changed
