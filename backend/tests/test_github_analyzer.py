import unittest
from unittest.mock import patch, AsyncMock, MagicMock
from services.github_analyzer import SEMANTIC_PREFIX_PATTERN, LAZY_COMMIT_PATTERN, analyze_github_profile
from models.github import GitHubAnalysisResponse, GitHubMetrics, RepoMetric


class TestGitHubAnalyzer(unittest.IsolatedAsyncioTestCase):

    def test_semantic_commit_pattern(self):
        self.assertTrue(bool(SEMANTIC_PREFIX_PATTERN.search("feat: add auth middleware")))
        self.assertTrue(bool(SEMANTIC_PREFIX_PATTERN.search("fix(api): resolve null pointer")))
        self.assertTrue(bool(SEMANTIC_PREFIX_PATTERN.search("docs: update README")))
        self.assertTrue(bool(SEMANTIC_PREFIX_PATTERN.search("chore: bump deps")))
        self.assertFalse(bool(SEMANTIC_PREFIX_PATTERN.search("update files")))
        self.assertFalse(bool(SEMANTIC_PREFIX_PATTERN.search("fixed bug")))

    def test_lazy_commit_pattern(self):
        self.assertTrue(bool(LAZY_COMMIT_PATTERN.search("update")))
        self.assertTrue(bool(LAZY_COMMIT_PATTERN.search("fixed")))
        self.assertTrue(bool(LAZY_COMMIT_PATTERN.search("wip")))
        self.assertTrue(bool(LAZY_COMMIT_PATTERN.search("asdf")))
        self.assertFalse(bool(LAZY_COMMIT_PATTERN.search("feat: implement dashboard")))

    @patch("services.github_analyzer.invoke_groq_llm")
    @patch("httpx.AsyncClient")
    async def test_analyze_github_profile_mock(self, mock_client_cls, mock_groq):
        mock_groq.return_value = {
            "choices": [{"message": {"content": "Forensic test summary."}}]
        }
        mock_client = AsyncMock()
        mock_client_cls.return_value.__aenter__.return_value = mock_client


        # Mock User Info Response
        mock_user_resp = MagicMock()
        mock_user_resp.status_code = 200
        mock_user_resp.json.return_value = {
            "login": "testuser",
            "public_repos": 5,
        }

        # Mock Repositories Response (1 original, 1 fork)
        mock_repos_resp = MagicMock()
        mock_repos_resp.status_code = 200
        mock_repos_resp.json.return_value = [
            {
                "name": "original-flagship",
                "fork": False,
                "stargazers_count": 15,
                "forks_count": 3,
                "size": 4500,
                "language": "Python",
                "created_at": "2024-01-01T00:00:00Z",
                "pushed_at": "2024-08-01T00:00:00Z",
                "description": "Awesome flagship python backend service",
            },
            {
                "name": "forked-repo",
                "fork": True,
                "stargazers_count": 100,
                "forks_count": 50,
                "size": 10000,
                "language": "JavaScript",
                "created_at": "2023-01-01T00:00:00Z",
                "pushed_at": "2023-05-01T00:00:00Z",
                "description": "Forked third party repo",
            },
        ]

        # Mock Events Response
        mock_events_resp = MagicMock()
        mock_events_resp.status_code = 200
        mock_events_resp.json.return_value = []

        # Mock PR Search Response
        mock_prs_resp = MagicMock()
        mock_prs_resp.status_code = 200
        mock_prs_resp.json.return_value = {"items": []}

        # Mock Repo Contents
        mock_contents_resp = MagicMock()
        mock_contents_resp.status_code = 200
        mock_contents_resp.json.return_value = [
            {"name": "tests", "type": "dir"},
            {"name": "requirements.txt", "type": "file"},
        ]

        # Mock Repo Commits
        mock_commits_resp = MagicMock()
        mock_commits_resp.status_code = 200
        mock_commits_resp.json.return_value = [
            {"commit": {"message": "feat: add initial architecture"}},
            {"commit": {"message": "fix: resolve memory leakage"}},
        ]
        mock_commits_resp.headers = {}

        def get_side_effect(url, *args, **kwargs):
            if "/users/testuser/repos" in url:
                return mock_repos_resp
            elif "/users/testuser/events" in url:
                return mock_events_resp
            elif "/search/issues" in url:
                return mock_prs_resp
            elif "/users/testuser" in url:
                return mock_user_resp
            elif "/contents" in url:
                return mock_contents_resp
            elif "/commits" in url:
                return mock_commits_resp
            return MagicMock(status_code=404)

        mock_client.get.side_effect = get_side_effect

        res = await analyze_github_profile("testuser")

        self.assertIsInstance(res, GitHubAnalysisResponse)
        self.assertEqual(res.username, "testuser")
        self.assertEqual(res.metrics.original_repos_count, 1)
        self.assertEqual(res.metrics.total_repos_scanned, 2)
        self.assertGreaterEqual(res.gpi_score, 0.0)
        self.assertLessEqual(res.gpi_score, 100.0)
        self.assertGreaterEqual(res.metrics.code_quality_score, 0.0)
        self.assertGreaterEqual(res.metrics.git_hygiene_score, 0.0)
        self.assertEqual(res.metrics.scoring_version, "2.0.0")
        self.assertIsNone(res.metrics.dependency_health_score)

    @patch("services.github_analyzer.invoke_groq_llm")
    @patch("httpx.AsyncClient")
    async def test_nested_tests_and_non_ci_github_dir(self, mock_client_cls, mock_groq):
        mock_groq.return_value = {"choices": [{"message": {"content": "Summary."}}]}
        mock_client = AsyncMock()
        mock_client_cls.return_value.__aenter__.return_value = mock_client

        user_resp = MagicMock(status_code=200)
        user_resp.json.return_value = {"login": "nesteddev", "public_repos": 1}

        repos_resp = MagicMock(status_code=200)
        repos_resp.json.return_value = [
            {
                "name": "monorepo",
                "fork": False,
                "default_branch": "main",
                "stargazers_count": 10,
                "forks_count": 2,
                "size": 2000,
                "language": "TypeScript",
                "created_at": "2024-01-01T00:00:00Z",
                "pushed_at": "2024-08-01T00:00:00Z",
                "description": "Monorepo with nested tests",
            }
        ]

        # Tree has .github/ISSUE_TEMPLATE/bug.md (NOT CI), nested tests, and package.json
        tree_resp = MagicMock(status_code=200)
        tree_resp.json.return_value = {
            "truncated": False,
            "tree": [
                {"path": ".github/ISSUE_TEMPLATE/bug.md", "type": "blob"},
                {"path": "packages/api/tests/test_routes.py", "type": "blob"},
                {"path": "apps/web/src/Button.test.tsx", "type": "blob"},
                {"path": "service/src/test/java/AppTest.kt", "type": "blob"},
                {"path": "packages/api/package.json", "type": "blob"},
                {"path": "infra/Dockerfile.prod", "type": "blob"},
            ],
        }

        empty_list = MagicMock(status_code=200, headers={})
        empty_list.json.return_value = []
        prs_resp = MagicMock(status_code=200)
        prs_resp.json.return_value = {"items": []}

        def get_side_effect(url, *args, **kwargs):
            if "/users/nesteddev/repos" in url:
                return repos_resp
            if "/users/nesteddev/events" in url:
                return empty_list
            if "/search/issues" in url:
                return prs_resp
            if "/users/nesteddev" in url:
                return user_resp
            if "/git/trees/main" in url:
                return tree_resp
            if "/commits" in url:
                return empty_list
            return MagicMock(status_code=404)

        mock_client.get.side_effect = get_side_effect
        res = await analyze_github_profile("nesteddev")

        repo = res.metrics.top_repos[0]
        self.assertTrue(repo.has_tests)
        self.assertFalse(repo.has_ci_workflow)
        self.assertTrue(repo.has_dockerfile)
        self.assertEqual(repo.signals["test_infrastructure"].status, "detected")
        self.assertEqual(repo.signals["test_files"].status, "detected")
        self.assertIn("packages/api/tests/test_routes.py", repo.signals["test_files"].evidence)
        self.assertIn("apps/web/src/Button.test.tsx", repo.signals["test_files"].evidence)
        self.assertIn("service/src/test/java/AppTest.kt", repo.signals["test_files"].evidence)
        self.assertEqual(repo.signals["ci_workflow"].status, "not_detected")
        self.assertEqual(repo.signals["container_config"].evidence, ["infra/Dockerfile.prod"])
        self.assertEqual(repo.signals["dependency_manifest"].status, "detected")
        self.assertEqual(repo.signals["dependency_health"].status, "not_checked")
        self.assertIsNone(repo.dependency_health_score)

    @patch("services.github_analyzer.invoke_groq_llm")
    @patch("httpx.AsyncClient")
    async def test_ci_workflow_detected_and_missing_tree_marked_unknown(self, mock_client_cls, mock_groq):
        mock_groq.return_value = {"choices": [{"message": {"content": "Summary."}}]}
        mock_client = AsyncMock()
        mock_client_cls.return_value.__aenter__.return_value = mock_client

        user_resp = MagicMock(status_code=200)
        user_resp.json.return_value = {"login": "cidev", "public_repos": 2}

        repos_resp = MagicMock(status_code=200)
        repos_resp.json.return_value = [
            {
                "name": "ci-repo",
                "fork": False,
                "default_branch": "main",
                "stargazers_count": 20,
                "forks_count": 1,
                "size": 1200,
                "language": "Python",
                "created_at": "2024-01-01T00:00:00Z",
                "pushed_at": "2024-08-01T00:00:00Z",
                "description": "CI repo",
            },
            {
                "name": "inaccessible-repo",
                "fork": False,
                "default_branch": "main",
                "stargazers_count": 5,
                "forks_count": 0,
                "size": 500,
                "language": "Go",
                "created_at": "2024-01-01T00:00:00Z",
                "pushed_at": "2024-08-01T00:00:00Z",
                "description": "Missing tree repo",
            },
        ]

        ci_tree_resp = MagicMock(status_code=200)
        ci_tree_resp.json.return_value = {
            "truncated": False,
            "tree": [
                {"path": ".github/workflows/ci.yml", "type": "blob"},
                {"path": "package.json", "type": "blob"},
            ],
        }

        empty_list = MagicMock(status_code=200, headers={})
        empty_list.json.return_value = []
        prs_resp = MagicMock(status_code=200)
        prs_resp.json.return_value = {"items": []}

        def get_side_effect(url, *args, **kwargs):
            if "/users/cidev/repos" in url:
                return repos_resp
            if "/users/cidev/events" in url:
                return empty_list
            if "/search/issues" in url:
                return prs_resp
            if "/users/cidev" in url:
                return user_resp
            if "/ci-repo/git/trees/main" in url:
                return ci_tree_resp
            if "/inaccessible-repo/git/trees/main" in url or "/inaccessible-repo/contents" in url:
                return MagicMock(status_code=404)
            if "/commits" in url:
                return empty_list
            return MagicMock(status_code=404)

        mock_client.get.side_effect = get_side_effect
        res = await analyze_github_profile("cidev")

        by_name = {r.name: r for r in res.metrics.top_repos}
        self.assertTrue(by_name["ci-repo"].has_ci_workflow)
        self.assertEqual(by_name["ci-repo"].signals["ci_workflow"].evidence, [".github/workflows/ci.yml"])
        self.assertEqual(by_name["inaccessible-repo"].signals["test_infrastructure"].status, "unknown")
        self.assertEqual(by_name["inaccessible-repo"].signals["ci_workflow"].status, "unknown")
        self.assertIsNotNone(by_name["inaccessible-repo"].signals["ci_workflow"].reason)


if __name__ == "__main__":
    unittest.main()
