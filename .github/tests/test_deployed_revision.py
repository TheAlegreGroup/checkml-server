"""Select deployment evidence without trusting an arbitrary live Space marker."""

from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from deployed_revision import deployed_commit


class DeployedRevisionTests(unittest.TestCase):
    def setUp(self):
        self.run = {
            "id": 10, "head_sha": "deployed", "head_branch": "main", "event": "push",
            "head_repository": {"full_name": "TheAlegreGroup/checkml-server"},
            "conclusion": "success", "html_url": "https://github.com/example/actions/runs/10",
        }
        self.comparison = {"status": "ahead", "merge_base_commit": {"sha": "deployed"}}
        self.job = {"name": "Deploy main to Hugging Face", "conclusion": "success"}

    def resolve(self, read, base="base"):
        return deployed_commit(read, "TheAlegreGroup/checkml-server", base)

    def test_successful_ancestor_is_selected_when_new_main_has_not_deployed(self):
        read = Mock(side_effect=[{"workflow_runs": [self.run]}, self.comparison, {"jobs": [self.job]}])
        self.assertEqual(self.resolve(read), "deployed")
        self.assertIn("status=success", read.call_args_list[0].args[0])
        self.assertEqual(read.call_args_list[1].args[0], "compare/deployed...base")

    def test_deployed_base_does_not_need_an_ancestry_request(self):
        read = Mock(side_effect=[{"workflow_runs": [self.run]}, {"jobs": [self.job]}])
        self.assertEqual(self.resolve(read, base="deployed"), "deployed")
        self.assertEqual(read.call_count, 2)

    def test_pr_fork_failed_or_non_main_runs_cannot_supply_deployment_evidence(self):
        for field, value in (("event", "pull_request"), ("head_branch", "feature"),
                             ("conclusion", "failure"), ("head_repository", {"full_name": "fork/checkml"})):
            invalid = {**self.run, field: value}
            read = Mock(return_value={"workflow_runs": [invalid]})
            with self.subTest(field=field), self.assertRaisesRegex(RuntimeError, "No successful main deployment"):
                self.resolve(read)
            self.assertEqual(read.call_count, 1)

    def test_non_ancestor_deployments_are_rejected(self):
        for comparison in ({"status": "behind"}, {"status": "diverged"},
                           {"status": "ahead", "merge_base_commit": {"sha": "unrelated"}}):
            read = Mock(side_effect=[{"workflow_runs": [self.run]}, comparison])
            with self.subTest(comparison=comparison), self.assertRaises(RuntimeError):
                self.resolve(read)

    def test_skipped_failed_or_unrelated_deployment_jobs_cannot_pass(self):
        for job in ({**self.job, "conclusion": "skipped"}, {**self.job, "conclusion": "failure"},
                    {**self.job, "name": "Validate CheckML"}):
            read = Mock(side_effect=[{"workflow_runs": [self.run]}, self.comparison, {"jobs": [job]}])
            with self.subTest(job=job), self.assertRaises(RuntimeError):
                self.resolve(read)

    def test_newest_successful_deployment_wins_and_dispatch_is_supported(self):
        newer = {**self.run, "id": 11, "head_sha": "base", "event": "workflow_dispatch"}
        read = Mock(side_effect=[{"workflow_runs": [newer, self.run]}, {"jobs": [self.job]}])
        self.assertEqual(self.resolve(read), "base")
        self.assertEqual(read.call_count, 2)

    def test_search_continues_after_a_run_without_a_successful_deployment(self):
        newer = {**self.run, "id": 11, "head_sha": "base"}
        read = Mock(side_effect=[{"workflow_runs": [newer, self.run]}, {"jobs": []},
                                 self.comparison, {"jobs": [self.job]}])
        self.assertEqual(self.resolve(read), "deployed")

    def test_run_and_job_lists_are_paginated(self):
        invalid = {**self.run, "event": "pull_request"}
        read = Mock(side_effect=[{"workflow_runs": [invalid] * 100}, {"workflow_runs": [self.run]},
                                 self.comparison, {"jobs": [{"name": "other"}] * 100}, {"jobs": [self.job]}])
        self.assertEqual(self.resolve(read), "deployed")
        self.assertIn("page=2", read.call_args_list[1].args[0])
        self.assertIn("page=2", read.call_args_list[4].args[0])

    def test_no_evidence_or_api_failure_fails_closed(self):
        with self.assertRaises(RuntimeError):
            self.resolve(Mock(return_value={"workflow_runs": []}))
        with self.assertRaises(OSError):
            self.resolve(Mock(side_effect=OSError("API unavailable")))


if __name__ == "__main__":
    unittest.main()
