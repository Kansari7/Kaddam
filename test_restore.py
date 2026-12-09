from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from restore import RecoveryDevice, RestoreError, detect_iphone, erase_and_restore


DEVICE = RecoveryDevice("iPhone15,4", "0x1234", "iPhone 15")
USB_QUERY = "ECID: 0x0000000000001234\nMODE: Recovery\nPRODUCT: iPhone15,4\nNAME: iPhone 15\n"


class RestoreTests(unittest.TestCase):
    @patch("restore.tool_path", return_value="/tools/irecovery")
    @patch("restore.subprocess.run")
    def test_detect_only_identified_iphone_in_recovery_mode(self, run, _tool_path):
        run.return_value = subprocess.CompletedProcess([], 0, USB_QUERY)
        self.assertEqual(detect_iphone(), DEVICE)
        self.assertEqual(run.call_args.args[0], ["/tools/irecovery", "--query"])
        for source, replacement in (
            ("Recovery", "DFU"),
            ("iPhone15,4", "iPad14,1"),
            ("0x0000000000001234", "0x0"),
        ):
            with self.subTest(replacement=replacement):
                run.return_value.stdout = USB_QUERY.replace(source, replacement)
                with self.assertRaises(RestoreError):
                    detect_iphone()

    @patch("restore.tool_path", return_value="/tools/idevicerestore")
    @patch("restore.detect_iphone", return_value=RecoveryDevice("iPhone15,4", "0x1235", "iPhone 15"))
    @patch("restore.subprocess.Popen")
    def test_changed_iphone_blocks_erase(self, popen, _detect_iphone, _tool_path):
        with self.assertRaisesRegex(RestoreError, "connected iPhone changed"):
            erase_and_restore(DEVICE, self.fail)
        popen.assert_not_called()

    @patch("restore.tool_path", return_value="/tools/idevicerestore")
    @patch("restore.detect_iphone", return_value=DEVICE)
    @patch("restore.subprocess.Popen")
    def test_restore_targets_detected_iphone_and_checks_exit_status(self, popen, _detect, _tool_path):
        process = MagicMock()
        process.stdout = ["Restoring…\n", "\n"]
        popen.return_value.__enter__.return_value = process
        lines = []
        with TemporaryDirectory() as temporary, patch("restore.Path.home", return_value=Path(temporary)):
            process.wait.return_value = 0
            erase_and_restore(DEVICE, lines.append)
            self.assertEqual(lines, ["Restoring…"])
            self.assertEqual(
                popen.call_args.args[0],
                ["/tools/idevicerestore", "--ecid", "0x1234", "--latest", "--erase", "--no-input"],
            )
            process.wait.return_value = 1
            with self.assertRaisesRegex(RestoreError, "exited with code 1"):
                erase_and_restore(DEVICE, lines.append)


if __name__ == "__main__":
    unittest.main()
