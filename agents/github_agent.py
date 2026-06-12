"""
GitHub Agent
------------
Creates a branch, commits the fix script, and opens a Pull Request
with full context about what failed and how it was fixed.
If DRY_RUN=true, it prints the PR body instead of creating it.
"""

import os
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class GitHubAgent:
    def __init__(self):
        self.token = os.getenv("GITHUB_TOKEN")
        self.repo_name = os.getenv("GITHUB_REPO")
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    def run(
        self,
        repair_result: dict,
        validation_result: dict,
        root_cause: dict,
        schema_report: dict,
    ) -> dict:
        print("[GitHubAgent] Preparing Pull Request...")

        fix_script = repair_result.get("fix_script", "")
        fix_code = repair_result.get("fix_code", "")
        branch_name = self._branch_name(root_cause)
        pr_title = self._pr_title(root_cause)
        pr_body = self._build_pr_body(repair_result, validation_result, root_cause, schema_report)

        if self.dry_run:
            print("\n" + "="*60)
            print("DRY RUN — PR not created. Would have created:")
            print(f"Branch:  {branch_name}")
            print(f"Title:   {pr_title}")
            print("\nPR Body:")
            print(pr_body)
            print("="*60 + "\n")
            return {
                "status": "dry_run",
                "branch": branch_name,
                "pr_title": pr_title,
                "pr_body": pr_body,
            }

        return self._create_pr(fix_code, fix_script, branch_name, pr_title, pr_body)

    def _create_pr(self, fix_code, fix_script, branch_name, pr_title, pr_body):
        try:
            from github import Github, GithubException

            g = Github(self.token)
            repo = g.get_repo(self.repo_name)

            # Get default branch SHA
            default_branch = repo.default_branch
            ref = repo.get_git_ref(f"heads/{default_branch}")
            sha = ref.object.sha

            # Create new branch
            try:
                repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=sha)
                print(f"[GitHubAgent] Created branch: {branch_name}")
            except GithubException as e:
                if e.status == 422:
                    print(f"[GitHubAgent] Branch {branch_name} already exists, reusing.")
                else:
                    raise

            # Commit the fix file
            file_path = f"fixes/{Path(fix_script).name}"
            commit_message = f"fix: {pr_title}"

            try:
                existing = repo.get_contents(file_path, ref=branch_name)
                repo.update_file(file_path, commit_message, fix_code, existing.sha, branch=branch_name)
            except GithubException:
                repo.create_file(file_path, commit_message, fix_code, branch=branch_name)

            print(f"[GitHubAgent] Committed fix to {file_path}")

            # Open PR
            pr = repo.create_pull(
                title=pr_title,
                body=pr_body,
                head=branch_name,
                base=default_branch,
            )

            print(f"[GitHubAgent] ✅ PR opened: {pr.html_url}")
            return {
                "status": "success",
                "pr_url": pr.html_url,
                "pr_number": pr.number,
                "branch": branch_name,
            }

        except ImportError:
            return {"status": "error", "message": "PyGithub not installed. Run: pip install PyGithub"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def _branch_name(self, root_cause: dict) -> str:
        category = root_cause.get("category", "unknown").replace("_", "-")
        ts = datetime.utcnow().strftime("%Y%m%d-%H%M")
        return f"fix/agent-{category}-{ts}"

    def _pr_title(self, root_cause: dict) -> str:
        category = root_cause.get("category", "unknown")
        col = root_cause.get("affected_column")
        if col:
            return f"Auto-fix: {category} on column '{col}'"
        return f"Auto-fix: {category} in sales ETL pipeline"

    def _build_pr_body(self, repair_result, validation_result, root_cause, schema_report) -> str:
        issues = schema_report.get("issues", [])
        issues_str = "\n".join(f"- `{i['column']}`: {i['detail']}" for i in issues) or "None"
        validation_status = "✅ Passed" if validation_result.get("passed") else "❌ Failed"

        return f"""## 🤖 Self-Healing Pipeline — Automated Fix

This PR was opened automatically by the Self-Healing Data Pipeline Agent.

---

### 📊 Failure Summary

| Field | Value |
|---|---|
| Pipeline | `{schema_report.get('data_file', 'N/A')}` |
| Root Cause | `{root_cause.get('category')}` |
| Confidence | `{root_cause.get('confidence', 0):.0%}` |
| Affected Column | `{root_cause.get('affected_column', 'N/A')}` |

**Diagnosis:** {root_cause.get('summary', 'N/A')}

---

### 🔍 Schema Issues Detected

{issues_str}

---

### 🔧 Fix Applied

File: `{repair_result.get('fix_script', 'N/A')}`

Issues addressed: {', '.join(repair_result.get('issues_addressed', []))}

---

### ✅ Validation Result

Status: {validation_status}

Row count after fix: {validation_result.get('row_count', 'N/A')}

{("Remaining issues: " + str(validation_result.get('remaining_issues'))) if not validation_result.get('passed') else "All schema checks passed on staging data."}

---

*Generated at {datetime.utcnow().isoformat()} UTC by RepairAgent + Claude*
"""
