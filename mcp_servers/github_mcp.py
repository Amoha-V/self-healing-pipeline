"""
mcp_servers/github_mcp.py
--------------------------
Wraps PyGithub to expose a clean MCP-style interface.
Agent calls methods; this handles the GitHub API details.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class GitHubMCP:
    """
    MCP-style wrapper around the GitHub API.
    All methods return plain dicts (as an MCP server would).
    """

    def __init__(self):
        self.token = os.getenv("GITHUB_TOKEN")
        self.repo_name = os.getenv("GITHUB_REPO")
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    def create_pull_request(
        self,
        branch: str,
        title: str,
        body: str,
        files: dict,  # {path: content}
    ) -> dict:
        """
        Agent asks: 'Create pull request with this fix'
        MCP handles: branch creation, file commit, PR open
        """
        if self.dry_run:
            return {
                "status": "dry_run",
                "branch": branch,
                "title": title,
                "files_committed": list(files.keys()),
                "pr_url": f"https://github.com/{self.repo_name}/pull/DRY_RUN",
            }

        try:
            from github import Github, GithubException
            g = Github(self.token)
            repo = g.get_repo(self.repo_name)
            default_branch = repo.default_branch
            sha = repo.get_git_ref(f"heads/{default_branch}").object.sha

            # Create branch
            try:
                repo.create_git_ref(ref=f"refs/heads/{branch}", sha=sha)
            except GithubException as e:
                if e.status != 422:
                    raise

            # Commit each file
            for path, content in files.items():
                try:
                    existing = repo.get_contents(path, ref=branch)
                    repo.update_file(path, f"fix: {title}", content, existing.sha, branch=branch)
                except GithubException:
                    repo.create_file(path, f"fix: {title}", content, branch=branch)

            # Open PR
            pr = repo.create_pull(title=title, body=body, head=branch, base=default_branch)
            return {
                "status": "success",
                "pr_url": pr.html_url,
                "pr_number": pr.number,
                "branch": branch,
            }

        except ImportError:
            return {"status": "error", "message": "pip install PyGithub"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def list_open_prs(self) -> dict:
        """Agent asks: 'List open PRs' — useful to avoid duplicates."""
        if self.dry_run:
            return {"prs": [], "note": "dry_run mode"}
        try:
            from github import Github
            g = Github(self.token)
            repo = g.get_repo(self.repo_name)
            prs = [{"number": pr.number, "title": pr.title, "branch": pr.head.ref}
                   for pr in repo.get_pulls(state="open")]
            return {"prs": prs}
        except Exception as e:
            return {"error": str(e)}
