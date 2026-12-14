"""Integration support of the ORCA tests: collecting a job into an *httk-store* database."""

import json
from pathlib import Path

import pytest

from conftest import DATA
from httk import store


def run_singlepoint(tmp_path: Path, command: str, capsys: pytest.CaptureFixture[str], **parameters: object) -> float:
    """Run and collect one ``orca.singlepoint`` job of water with *command*; return the stored energy in eV."""

    from httk.core import Run, TotalEnergyRecord
    from httk.core.cli import CLIContext
    from httk.workflow import TaskManager, Workspace
    from httk.workflow.collecting import job_records
    from httk.workflow.registry import register_workspace
    from httk.workflow.scaffold import new_job
    from httk.workflow.workflow_cli import command as workflow_command

    workspace = Workspace.initialize(tmp_path / "workspace")
    workspace.set_setting("orca.command", command)
    job = new_job(
        workspace, "orca.singlepoint", inputs={"molecule": DATA / "water.xyz"}, parameters=parameters, install=True
    )
    with TaskManager(workspace, heartbeat_interval=0.01) as manager:
        manager.run_until_idle(timeout=600.0)
    [record] = job_records(workspace, states=("succeeded", "failed"))
    assert (record.job_id, record.state) == (job.job_id, "succeeded"), record.failure

    register_workspace("orca", str(workspace.root))
    database = tmp_path / "results.sqlite"
    arguments = ["collect", "--workspace", "orca", "--into", str(database), "--id-base", "httk.test", "--no-id-ledger"]
    assert workflow_command(arguments, CLIContext("httk", tmp_path)) == 0
    report = json.loads(capsys.readouterr().out.splitlines()[0])
    assert set(report["outputs"]) == {"total_energy"} and report["stored"]["run"]

    with store.Backend.sqlite(database) as backend:
        searcher = store.SqlStore(backend).searcher()
        energies = [row.energy for row in searcher.results(energy=searcher.variable(TotalEnergyRecord))]
        searcher = store.SqlStore(backend).searcher()
        runs = list(searcher.results(run=searcher.variable(Run)))
    assert len(energies) == 1 and len(runs) == 1
    return float(energies[0].total_energy)
