import os
import tempfile
from unittest.mock import patch

from django.core.management import call_command
from django.test import override_settings

from zerver.lib.test_classes import ZulipTestCase


class RunTusdGCSTest(ZulipTestCase):
    def run_tusd(self, key_file: str) -> tuple[list[str], dict[str, str]]:
        # Not on the class: ZulipTestCase.tearDown needs LOCAL_UPLOADS_DIR.
        with (
            override_settings(
                LOCAL_UPLOADS_DIR=None,
                LOCAL_FILES_DIR=None,
                S3_AUTH_UPLOADS_BUCKET="uploads",
                S3_ENDPOINT_URL="https://storage.googleapis.com",
            ),
            patch("zerver.management.commands.runtusd.GCP_KEY_FILE", key_file),
            patch("os.execvpe") as mock_exec,
        ):
            call_command("runtusd", "9900")
        mock_exec.assert_called_once()
        _file, args, env = mock_exec.call_args.args
        return args, env

    def test_key_file(self) -> None:
        with tempfile.NamedTemporaryFile() as key_file:
            args, env = self.run_tusd(key_file.name)
            self.assertIn("-gcs-bucket=uploads", args)
            self.assertEqual(env["GCS_SERVICE_ACCOUNT_FILE"], key_file.name)

    def test_default_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            args, env = self.run_tusd(os.path.join(directory, "missing.json"))
        self.assertIn("-gcs-bucket=uploads", args)
        self.assertNotIn("GCS_SERVICE_ACCOUNT_FILE", env)
