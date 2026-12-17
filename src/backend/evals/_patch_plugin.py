"""pytest plugin: apply the suggested voice fixes in memory, to run tests/test_voice.py against them.

    uv run --offline pytest -q -p evals._patch_plugin tests/test_voice.py
"""

from . import voice_fixes_preview

voice_fixes_preview.apply()
