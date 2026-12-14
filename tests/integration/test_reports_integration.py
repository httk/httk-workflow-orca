"""The stand-in ``orca.singlepoint`` workflow run, collected into an *httk-store* database.

Split off ``tests/module/test_reports.py``: collecting needs *httk-store*, which this
repository does not declare.
"""

import shlex
import sys
from pathlib import Path

import httk.store  # noqa: F401
import pytest
from orca_integration_support import run_singlepoint

from conftest import DATA
from httk.codes.orca import EH_TO_EV

# A stand-in ORCA for the workflow: checks it was given a written input, then
# prints the converged water fixture.
_STAND_IN = f"""import sys
text = open(sys.argv[1]).read()
assert text.startswith("! HF def2-SVP\\n") and "* xyz 0 1" in text, text
sys.stdout.write(open({str(DATA / "water_sp.out")!r}).read())
"""


@pytest.mark.slow
def test_stand_in_orca_singlepoint_workflow_runs_and_collects(
    tmp_path: Path, installed_plugin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    script = tmp_path / "stand_in_orca.py"
    script.write_text(_STAND_IN, encoding="utf-8")
    energy = run_singlepoint(tmp_path, shlex.join([sys.executable, str(script)]), capsys, keywords="HF def2-SVP")
    assert energy == pytest.approx(-75.960185412345 * EH_TO_EV)
