from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List

TOKEN_RE = re.compile(r'([A-Za-z])\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)')


@dataclass
class ModalState:
    absolute_xyz: bool = True
    units_mm: bool = True
    spindle_on: bool = False
    feed_rate: float | None = None
    current_x: float = 0.0
    current_y: float = 0.0
    current_z: float = 0.0


@dataclass
class ParsedLine:
    source_line_number: int
    raw: str
    text: str
    tokens: Dict[str, float]
    commands: List[str]
    is_comment: bool = False
    is_empty: bool = False
    meaning: str = ''
    safe_to_convert_to_rapid: bool = False


def parse_tokens(line: str) -> Dict[str, float]:
    tokens: Dict[str, float] = {}
    for match in TOKEN_RE.finditer(line):
        code = match.group(1).upper()
        value = float(match.group(2))
        tokens[code] = value
    return tokens


def _line_meaning(tokens: Dict[str, float]) -> str:
    if 'G' in tokens:
        g = int(tokens['G']) if float(tokens['G']).is_integer() else int(round(tokens['G']))
        if g == 0:
            return 'Rapid move'
        if g == 1:
            return 'Feed move'
        if g == 2:
            return 'Clockwise arc'
        if g == 3:
            return 'Counter-clockwise arc'
        if g == 20:
            return 'Inches'
        if g == 21:
            return 'Millimetres'
        if g == 90:
            return 'Absolute coordinates'
        if g == 91:
            return 'Incremental coordinates'
        if g == 92:
            return 'Coordinate preset'

    if 'M' in tokens:
        m = int(tokens['M']) if float(tokens['M']).is_integer() else int(round(tokens['M']))
        if m == 2:
            return 'Program end'
        if m == 3:
            return 'Spindle on CW'
        if m == 4:
            return 'Spindle on CCW'
        if m == 5:
            return 'Spindle stop'
        if m == 6:
            return 'Tool change'

    if any(axis in tokens for axis in 'XYZ'):
        return 'Axis motion'

    return 'Command'


def parse_program(program: str) -> List[ParsedLine]:
    state = ModalState()
    parsed: List[ParsedLine] = []

    for source_line_number, raw in enumerate(program.splitlines(), start=1):
        text = raw.strip()
        if not text:
            parsed.append(ParsedLine(source_line_number, raw, text, {}, [], is_empty=True, meaning='Blank'))
            continue

        upper = text.upper()
        if upper.startswith('(') or upper.startswith(';'):
            parsed.append(ParsedLine(source_line_number, raw, text, {}, [], is_comment=True, meaning='Comment'))
            continue

        tokens = parse_tokens(upper)
        commands = sorted(tokens.keys())
        meaning = _line_meaning(tokens)

        safe_to_convert = (
            'G' in tokens
            and tokens['G'] == 1
            and any(axis in tokens for axis in 'XYZ')
            and not state.spindle_on
            and state.feed_rate is not None
            and state.feed_rate <= 300
            and state.absolute_xyz
        )

        if 'G' in tokens:
            g = int(tokens['G']) if float(tokens['G']).is_integer() else int(round(tokens['G']))
            if g == 90:
                state.absolute_xyz = True
            elif g == 91:
                state.absolute_xyz = False
            elif g == 92:
                if 'X' in tokens:
                    state.current_x = tokens['X']
                if 'Y' in tokens:
                    state.current_y = tokens['Y']
                if 'Z' in tokens:
                    state.current_z = tokens['Z']
            elif g in {20, 21}:
                state.units_mm = g == 21
            elif g in {0, 1, 2, 3}:
                if 'F' in tokens:
                    state.feed_rate = tokens['F']
                if 'X' in tokens:
                    state.current_x = tokens['X'] if state.absolute_xyz else state.current_x + tokens['X']
                if 'Y' in tokens:
                    state.current_y = tokens['Y'] if state.absolute_xyz else state.current_y + tokens['Y']
                if 'Z' in tokens:
                    state.current_z = tokens['Z'] if state.absolute_xyz else state.current_z + tokens['Z']

        if 'M' in tokens:
            m = int(tokens['M']) if float(tokens['M']).is_integer() else int(round(tokens['M']))
            if m == 3:
                state.spindle_on = True
            elif m == 5:
                state.spindle_on = False

        parsed.append(
            ParsedLine(
                source_line_number=source_line_number,
                raw=raw,
                text=text,
                tokens=tokens,
                commands=commands,
                meaning=meaning,
                safe_to_convert_to_rapid=safe_to_convert,
            )
        )

    return parsed
