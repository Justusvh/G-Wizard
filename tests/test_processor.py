from cnc_gcode_post_processor.processor import ProcessSettings, get_job_statistics, process_program


def test_process_program_converts_safe_travel_move():
    source = "G21\nG90\nG1 X0 Y0 Z0 F100\nG1 X20 Y10 Z0 F100\nM2\n"
    modified, rows, warnings = process_program(source, ProcessSettings(safe_rapid_conversion=True))
    assert 'G0 X20 Y10 Z0' in modified
    assert any(row.status == 'MODIFIED' for row in rows)
    assert warnings == []


def test_process_program_applies_overrides_and_offsets():
    source = "G21\nG90\nG1 X0 Y0 F100\nM3 S1000\nM2\n"
    modified, _, _ = process_program(
        source,
        ProcessSettings(
            safe_rapid_conversion=True,
            feed_override=1.2,
            spindle_override=1.5,
            x_offset=5.0,
            y_offset=2.0,
            z_offset=1.0,
        ),
    )
    assert 'F120' in modified
    assert 'S1500' in modified
    assert 'X5' in modified


def test_get_job_statistics_counts_motion_lines():
    source = "G21\nG90\nG1 X0 Y0 F100\nG1 X20 Y10 F100\nM2\n"
    stats = get_job_statistics(source)
    assert stats['line_count'] == 5
    assert stats['motion_lines'] >= 2


def test_safe_rapid_conversion_can_be_disabled():
    source = "G21\nG90\nG1 X0 Y0 Z0 F100\nM2\n"
    modified, rows, _ = process_program(source, ProcessSettings(safe_rapid_conversion=False))
    assert 'G1 X0 Y0 Z0 F100' in modified
    assert rows[2].status == 'UNCHANGED'
