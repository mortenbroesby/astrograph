import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = (ROOT / ".github/pull_request_template.md").read_text()
BODY = """## Outcome and scope
Agents can verify a PR description before opening the PR.
## Acceptance criteria
An unchanged template fails with actionable diagnostics.
## Verification
Ran the checker on a completed body and a blank template.
## Confidence, assumptions and fit with the vision
- **Delivery confidence (0–100%)** — 95% because the CLI exercises both cases.
- **Fit with the vision** — Reviewers can inspect concrete evidence.
- **Assumptions** — The author uses GitHub Markdown. Tested with the default template.
- **Challenge** — Comment-only content would be invisible. It failed the test.
## Remaining work
Observe the hosted job on a body edit.
"""


class PullRequestBodyTest(unittest.TestCase):
    def check(self, body):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "body.md"
            path.write_text(body)
            return subprocess.run([sys.executable, str(ROOT / "engineering/pr_body.py"), str(path)],
                                  capture_output=True, text=True, check=False)

    def test_completed_body(self):
        self.assertEqual(self.check(BODY).returncode, 0)

    def test_unfilled_or_incomplete_body(self):
        for body, diagnostic in [
            ("```markdown\n" + BODY + "```", "Outcome and scope"),
            (TEMPLATE, "Outcome and scope"),
            (BODY.replace("## Verification", "## Notes"), "Verification"),
            (BODY.replace("95% because the CLI exercises both cases.", "95%"), "Delivery confidence"),
            (BODY.replace("95% because", "195% because"), "Delivery confidence"),
            (BODY.replace("Observe the hosted job on a body edit.", "<!-- coming soon -->"), "Remaining work"),
            (BODY.replace("The author uses GitHub Markdown. Tested with the default template.", "TBD"), "Assumptions"),
            (BODY.replace("Comment-only content would be invisible. It failed the test.", ""), "Challenge"),
        ]:
            with self.subTest(diagnostic=diagnostic):
                result = self.check(body)
                self.assertEqual(result.returncode, 1)
                self.assertIn(diagnostic, result.stderr)
