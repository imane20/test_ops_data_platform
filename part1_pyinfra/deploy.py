from pyinfra.operations import files, systemd

# A stable place to deploy our app artifacts (script + unit file)
APP_DIR = "/opt/metrics-collector"

# First operation: create the directory (idempotent)
files.directory(
    name="Ensure metrics-collector app directory exists",
    path=APP_DIR,
    present=True,
    user="root",
    group="root",
    mode="755",
    _sudo=True,
)

unit_file = files.put(
    name="Install systemd unit file",
    src="part1_pyinfra/metrics-collector.service",
    dest="/etc/systemd/system/metrics-collector.service",
    user="root",
    group="root",
    mode="644",
    _sudo=True,
)



files.put(
    name="Install metrics collector application script",
    src="part1_pyinfra/metrics_collector.py",
    dest=f"{APP_DIR}/metrics_collector.py",
    user="root",
    group="root",
    mode="755",
    _sudo=True,
)

systemd.daemon_reload(
    name="Reload systemd daemon to pick up unit file changes",
    _sudo=True,
    _if=unit_file.did_change,
)


systemd.service(
    name="Enable and start metrics-collector service",
    service="metrics-collector",
    running=True,
    enabled=True,
    _sudo=True,
)
