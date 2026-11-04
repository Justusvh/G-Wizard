from cnc_gcode_post_processor.processor import (
    ProcessSettings,
    get_job_statistics,
    insert_safe_start_block,
    normalize_line_numbers,
    process_program,
    set_fast_travel_z,
    set_plunge_feed,
    set_spindle_speed,
)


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


def test_row_status_marks_non_rapid_setting_changes():
    source = "G21\nG90\nG1 X1 Y2 F100\nM2\n"
    modified, rows, _ = process_program(
        source,
        ProcessSettings(
            safe_rapid_conversion=False,
            feed_override=1.1,
        ),
    )
    assert "F110" in modified
    assert any(row.status == "MODIFIED" for row in rows)


def test_set_fast_travel_z_updates_explicit_rapid_lines():
    source = "G0 X1 Y2\nG1 X3 Y4\nG00 Z1\n"
    updated, changed = set_fast_travel_z(source, 7.5)
    assert changed == 2
    assert "G0 X1 Y2 Z7.5" in updated
    assert "G00 Z7.5" in updated


def test_set_spindle_speed_updates_m3_m4_commands():
    source = "M3 S1000\nM4\nG1 X1 Y1\n"
    updated, changed = set_spindle_speed(source, 2400)
    assert changed == 2
    assert "M3 S2400" in updated
    assert "M4 S2400" in updated


def test_set_plunge_feed_updates_negative_z_g1_lines():
    source = "G1 X0 Y0 Z-0.2 F90\nG1 X1 Y1 Z0.1 F200\nG1 Z-1\n"
    updated, changed = set_plunge_feed(source, 150)
    assert changed == 2
    assert "G1 X0 Y0 Z-0.2 F150" in updated
    assert "G1 Z-1 F150" in updated
    assert "G1 X1 Y1 Z0.1 F200" in updated


def test_insert_safe_start_block_prepends_lines():
    source = "G1 X0 Y0\nM2\n"
    updated, changed = insert_safe_start_block(source, ["G21", "G90"])
    assert changed == 2
    assert updated.startswith("G21\nG90\n")
    assert updated.endswith("G1 X0 Y0\nM2\n")


def test_normalize_line_numbers_rewrites_existing_numbers():
    source = "N1 G21\nG90\nN300 M2\n"
    updated, changed = normalize_line_numbers(source, start=100, step=20)
    assert changed == 3
    assert updated == "N100 G21\nN120 G90\nN140 M2"
