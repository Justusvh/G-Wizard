# Manual test checklist

1. Launch the app and open the sample file in `examples/simple_program.nc`.
2. Confirm the main Inspect tab shows a side-by-side comparison of the source and processed G-code.
3. Enable the safe rapid conversion option and verify travel-only motion is rewritten to G0.
4. Set feed and spindle override values and confirm the generated result reflects them.
5. Apply X/Y/Z offsets and confirm the output changes accordingly.
6. Toggle tool-change replacement and confirm the manual tool-change sequence is inserted.
7. Review warnings and confirm unsupported or uncertain commands stay unchanged.
8. Save the processed output to a new file and verify the original source file remains untouched.
9. Run the packaged standalone executable and confirm it launches without Python installed.
