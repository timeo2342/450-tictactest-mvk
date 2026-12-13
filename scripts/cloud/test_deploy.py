import subprocess
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import deploy


def component(tag, mark):
    return {"tag": tag, "inputs": mark * 64, "sha256": mark * 64}


class DeploymentSelectionTest(unittest.TestCase):
    def test_annotated_release_is_verified_without_replacing_checkout_tag(self):
        def git(directory, *args):
            return subprocess.run(
                ["git", "-C", str(directory), "-c", "user.name=Test Fixture",
                 "-c", "user.email=fixture@example.test", "-c", "commit.gpgsign=false",
                 "-c", "tag.gpgSign=false", *args],
                check=True, capture_output=True, timeout=20,
            ).stdout

        with tempfile.TemporaryDirectory() as directory:
            origin = Path(directory) / "origin"
            checkout = Path(directory) / "checkout"
            origin.mkdir()
            git(origin, "init", "-b", "main")
            git(origin, "commit", "--allow-empty", "-m", "Release fixture")
            git(origin, "tag", "-a", "v1.1.0", "-m", "Annotated release tag")
            git(directory, "clone", "--no-local", "--no-tags", str(origin), str(checkout))
            git(checkout, "tag", "v1.1.0")
            local_tag = git(checkout, "rev-parse", "refs/tags/v1.1.0")
            remote_tag = git(origin, "rev-parse", "refs/tags/v1.1.0")
            self.assertNotEqual(local_tag, remote_tag)

            with patch.object(deploy, "command", side_effect=lambda _, *args: git(checkout, *args)):
                deploy.check_release_commit("v1.1.0", local_tag.decode().strip())
            self.assertEqual(git(checkout, "rev-parse", "refs/tags/v1.1.0"), local_tag)
            self.assertEqual(git(checkout, "rev-parse", "refs/tictactest/releases/v1.1.0"), remote_tag)

    def test_previous_candidate_is_pinned_even_after_a_hotfix(self):
        old = {"backend": component("v1.3.0", "a"), "frontend": component("v1.3.0", "b")}
        hotfix = {"backend": component("v1.2.1", "c"), "frontend": component("v1.2.0", "d")}
        self.assertEqual(deploy.select_staging({"components": old}, {"components": old},
                                               {"components": hotfix}), old)

    def test_promotion_compares_with_prod_after_skipped_release(self):
        prod = {"backend": component("v1.2.0", "a"), "frontend": component("v1.2.0", "b")}
        stage = {"backend": component("v1.3.0", "c"), "frontend": component("v1.4.0", "d")}
        self.assertEqual(deploy.components_to_upload(stage, {"components": prod}, False),
                         ["backend", "frontend"])
        unchanged_frontend = {**stage, "frontend": prod["frontend"]}
        self.assertEqual(deploy.components_to_upload(unchanged_frontend, {"components": prod}, False),
                         ["backend"])

    def test_same_version_requires_both_components_after_partial_failure(self):
        components = {"backend": component("v1.3.0", "a"), "frontend": component("v1.3.0", "b")}
        self.assertEqual(deploy.components_to_upload(components, {"components": components}, True),
                         ["backend", "frontend"])

    def test_rejected_release_in_history_is_not_approvable(self):
        previous = b'{"decision":"rejected","tag":"v1.3.0"}'
        with patch.object(deploy, "command", return_value=b"existing-commit\n"), \
                patch.object(deploy.subprocess, "run") as git:
            git.return_value.returncode = 0
            git.return_value.stdout = previous
            with self.assertRaisesRegex(ValueError, "was rejected"):
                deploy.read_decision("v1.3.0")

    def test_prod_stops_if_staging_has_a_partial_deployment(self):
        config = dict.fromkeys(deploy.CONFIG_KEYS, "test")
        config.update(CONFIG_REVISION="a" * 64, DELIVERY_BUCKET="prod-state")
        decision = {
            "manifest_sha256": "b" * 64, "prod_config_sha256": deploy.config_hash(config),
            "approved_at": (deploy.now() - timedelta(hours=1)).isoformat(),
            "passed": ["V1", "V2", "V3", "V4", "V5", "V6"],
            "author": "developer", "reviewer": "reviewer", "product_owner": "owner",
            "rollback_target": "maintenance",
        }
        with patch.dict(deploy.os.environ, {"STAGING_DELIVERY_BUCKET": "stage-state"}), \
                patch.object(deploy, "read_decision", return_value=decision), \
                patch.object(deploy, "aws_json", return_value={"TagSet": [{"Key": "Environment", "Value": "staging"}]}), \
                patch.object(deploy, "read_json", side_effect=[{"tag": "v1.3.0"}, {"tag": "v1.4.0"}]):
            with self.assertRaisesRegex(ValueError, "no longer runs"):
                deploy.protect_prod("v1.3.0", "promote", "b" * 64, config, None, None)


if __name__ == "__main__":
    unittest.main()
