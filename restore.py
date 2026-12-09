"""USB detection and stock iOS restore through libimobiledevice tools."""

from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import subprocess


class RestoreError(Exception):
    """An actionable detection or restore failure."""


@dataclass(frozen=True)
class RecoveryDevice:
    product: str
    ecid: str
    name: str


def tool_path(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise RestoreError(f"{name} is missing. See the README for installation.")
    return str(Path(path).resolve())


def detect_iphone() -> RecoveryDevice:
    try:
        result = subprocess.run(
            [tool_path("irecovery"), "--query"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RestoreError("USB detection timed out. Reconnect your iPhone and try again.") from error

    if result.returncode:
        raise RestoreError(
            "Could not read the iPhone over USB. Check recovery mode, the cable, "
            "and your computer's USB permissions."
        )

    fields = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            fields[key.strip()] = value.strip()
    if fields.get("MODE") != "Recovery":
        raise RestoreError("Put the iPhone in recovery mode. Look for a cable and computer on its screen.")

    product = fields.get("PRODUCT", "")
    ecid = fields.get("ECID", "").lower()
    if not re.fullmatch(r"iPhone[0-9]+,[0-9]+", product):
        raise RestoreError("The connected device could not be identified as an iPhone.")
    if not re.fullmatch(r"0x[0-9a-f]{1,16}", ecid) or not int(ecid, 16):
        raise RestoreError("Could not read the iPhone's hardware ID. Reconnect it and try again.")

    return RecoveryDevice(product, hex(int(ecid, 16)), fields.get("NAME") or product)


def erase_and_restore(device: RecoveryDevice, report) -> None:
    restore = tool_path("idevicerestore")
    current = detect_iphone()
    if (current.ecid, current.product) != (device.ecid, device.product):
        raise RestoreError("The connected iPhone changed. Detect it again before restoring.")

    workdir = Path.home() / ".kaddam" / "restore"
    workdir.mkdir(parents=True, exist_ok=True)
    command = [restore, "--ecid", device.ecid, "--latest", "--erase", "--no-input"]
    with subprocess.Popen(
        command,
        cwd=workdir,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    ) as process:
        for line in process.stdout:
            line = line.strip()
            if line:
                report(line)
        exit_code = process.wait()

    if exit_code:
        raise RestoreError(f"Restore exited with code {exit_code}. See the restore log for details.")
