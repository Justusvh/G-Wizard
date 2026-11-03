from cnc_gcode_post_processor.parser import parse_program


def test_parse_program_detects_meaning_and_commands():
    source = "G21\nG90\nG1 X10 Y20 F100\nM3 S1500\n"
    parsed = parse_program(source)
    assert parsed[2].meaning == 'Feed move'
    assert 'F' in parsed[2].tokens
    assert parsed[3].meaning == 'Spindle on CW'
