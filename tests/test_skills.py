import os
import subprocess as sp
import tempfile
from unittest.mock import patch
import unittest
from pathlib import Path

from installer import skills
from installer.skills import connect


class OptionalSkills(unittest.TestCase):
    def test_empty_and_repeated_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, target = root / "skills", root / "client"
            source.mkdir()
            self.assertEqual(connect(source, target), 0)
            self.assertFalse(target.exists())
            folder = source / "example"
            folder.mkdir()
            (folder / "SKILL.md").touch()
            for _ in range(2):
                self.assertEqual(connect(source, target), 1)
                self.assertEqual((target / "example").resolve(), folder)

    def test_existing_skill_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("skills", "client"):
                folder = root / name / "example"
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(name)
            with self.assertRaises(ValueError):
                connect(root / "skills", root / "client")
            self.assertEqual((root / "client/example/SKILL.md").read_text(), "client")

    def test_front_catalog_is_explicit_and_unique(self):
        front = Path(__file__).resolve().parents[1] / "skills/front"
        names = {"impeccable", "interface-design", "ui-ux-pro-max", "taste-skill",
                 "frontend-design", "vercel-agent-skills"}
        self.assertEqual((front / "ux/ui-ux-pro-max").resolve(), front / "ui/ui-ux-pro-max")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            for _ in range(2):
                self.assertEqual(connect(front, target), len(names))
            self.assertEqual({link.name for link in target.iterdir()}, names)
            for link in target.iterdir():
                self.assertIn(f"name: {link.name}\n", (link / "SKILL.md").read_text())
                self.assertIn("allow_implicit_invocation: false",
                              (link / "agents/openai.yaml").read_text())
                resource = "catalog" if link.name == "vercel-agent-skills" else "source.md"
                self.assertTrue((link / resource).is_symlink())


class Catalog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, HOME=tmp.name, XDG_DATA_HOME=tmp.name + "/data")

    def cli(self, *args, success=True):
        result = sp.run([skills.ROOT / "skills.sh", *args], env=self.env,
                        capture_output=True, text=True, cwd=self.root)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout

    def test_pins_and_unique_categories(self):
        items = skills.catalog()
        locked = skills.pins()
        # Multiple entries may share a gitlink, but never the same module path.
        self.assertEqual(len(items), len({(i["repo"], i["modules"]) for i in items.values()}))
        for key, item in items.items():
            if item["repo"] != ".":
                self.assertIn(item["repo"], locked)
            if item["modules"]:
                self.assertEqual(skills.metadata(skills.entry(key, item) / "SKILL.md")[0], key)
        for category in ("front", "front/ui", "front/ux"):
            self.assertEqual(self.cli("list", category).count("ui-ux-pro-max"), 1)
        self.assertIn("supabase-agent-skills", self.cli("list", "PostgreSQL"))
        self.assertIn("matt-pocock", self.cli("list", "архитектурное ревью"))
        self.cli("enable", "usage-rules", success=False)
        self.cli("update", success=False)

    def test_cli_sync_disable_uninstall(self):
        if not all(skills.revision(skills.ROOT / i["repo"]) for i in skills.catalog().values()
                   if i["modules"]):
            self.skipTest("Initialize upstreams for integration tests")
        target = self.root / ".codex/skills"
        personal = target / "personal"
        personal.mkdir(parents=True)
        for _ in range(2):
            self.cli("sync", "codex")
        self.cli("sync", "opencode")
        self.cli("disable", "diagnose-ci-gate")
        self.assertTrue((target / "github-actions-efficiency").is_symlink())
        self.assertFalse((target / "diagnose-ci-gate").is_symlink())
        self.cli("disable", "impeccable")
        self.cli("sync")
        self.assertFalse((target / "impeccable").exists())
        self.assertTrue((self.root / "data/harnexus/opencode/skills/impeccable").exists())
        self.cli("check")
        self.cli("enable", "impeccable")
        self.assertTrue((target / "impeccable").is_symlink())
        self.cli("uninstall")
        self.assertEqual(list(target.iterdir()), [personal])

    def test_single_original_and_module(self):
        for key, module in [("interface-design", None), ("matt-pocock", "codebase-design")]:
            item = skills.catalog()[key]
            if not skills.revision(skills.ROOT / item["repo"]):
                self.skipTest("Initialize upstreams for integration tests")
            docs = skills.modules(item)
            doc = docs[module or next(iter(docs))][0]
            args = [module] if module else []
            self.assertEqual(self.cli("read", key, *args), f"{doc}\n{doc.read_text()}")
            if module:
                self.cli("read", key, success=False)
                self.cli("read", key, "../other", success=False)

    def test_curated_collections(self):
        items = skills.catalog()
        for key, module in [
            ("timescale-pg-aiguide", "postgres-database-migration"),
            ("chrome-devtools", "debug-optimize-lcp"),
            ("docker-skills", "docker-build-strategies"),
            ("docker-skills", "docker-compose-patterns"),
        ]:
            item = items[key]
            if not skills.revision(skills.ROOT / item["repo"]):
                self.skipTest("Initialize upstreams for integration tests")
            doc = skills.ROOT / item["repo"] / "skills" / module / "SKILL.md"
            self.assertEqual(self.cli("read", key, module), f"{doc}\n{doc.read_text()}")
        docker = items["docker-skills"]
        self.assertEqual(set(skills.modules(docker)),
                         {"docker-build-strategies", "docker-compose-patterns"})
        self.cli("read", "docker-skills", "docker-agent-deploy", success=False)
        with self.assertRaises(ValueError):
            skills.modules(dict(docker, include=["docker-build-strategies", "missing"]))

    def test_cicd_entries_and_local_skill(self):
        items = skills.catalog()
        keys = {"diagnose-ci-gate", "github-actions-efficiency", "gh-fix-ci", "production-release"}
        for query in ("cicd", "CI/CD"):
            self.assertEqual({line.split()[0] for line in self.cli("list", query).splitlines()}, keys)
        for key in keys:
            item = items[key]
            if item["repo"] != ".":
                self.assertEqual((skills.entry(key, item) / "source.md").resolve(),
                                 skills.ROOT / item["repo"] / item["modules"] / "SKILL.md")
            if skills.revision(skills.ROOT / item["repo"]):
                doc = skills.ROOT / item["repo"] / item["modules"] / "SKILL.md"
                self.assertEqual(self.cli("read", key), f"{doc}\n{doc.read_text()}")
        self.cli("enable", "production-release")
        self.cli("check", "production-release")
        self.cli("disable", "production-release")
        self.assertFalse((self.root / ".codex/skills/production-release").is_symlink())
        self.assertIn("Harnexus", self.cli("update", "production-release"))

    def test_shared_source_updated_once(self):
        catalog = skills.catalog()
        items = {k: catalog[k] for k in ("diagnose-ci-gate", "github-actions-efficiency",
                                         "production-release")}
        pinned = {"vendor/github-cicd": "abc"}
        with patch.object(skills, "revision", return_value="abc"), patch.object(skills, "git") as git:
            git.side_effect = ["", "", "abc"]
            skills.download(items, pinned, update=True)
            self.assertEqual([c.args[0] for c in git.call_args_list], ["status", "fetch", "rev-parse"])
            self.assertTrue(all(c.kwargs["cwd"] == skills.ROOT / "vendor/github-cicd"
                                for c in git.call_args_list))

    def test_fetch_update_and_preserve_local_changes(self):
        upstream = self.root / "upstream"
        upstream.mkdir()
        def commit(text):
            (upstream / "SKILL.md").write_text(text)
            skills.git("add", "SKILL.md", cwd=upstream)
            skills.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                       "commit", "-qm", text, cwd=upstream)
            return skills.git("rev-parse", "HEAD", cwd=upstream)

        skills.git("init", "-q", cwd=upstream)
        first = commit("one")
        repo = self.root / "parent"
        repo.mkdir()
        path = "vendor/example"
        items = {"example": {"repo": path}}
        locked = {path: first}
        with patch.object(skills, "ROOT", repo), patch.dict(os.environ, GIT_ALLOW_PROTOCOL="file"):
            skills.git("init", "-q")
            skills.git("config", "-f", ".gitmodules", "submodule.example.path", path)
            skills.git("config", "-f", ".gitmodules", "submodule.example.url", upstream.as_uri())
            skills.git("add", ".gitmodules")
            skills.git("update-index", "--add", "--cacheinfo", f"160000,{first},{path}")
            skills.download(items, locked)
            self.assertEqual(skills.revision(repo / path), first)
            exclude = Path(skills.git("rev-parse", "--absolute-git-dir", cwd=repo / path)) / "info/exclude"
            with exclude.open("a") as out:
                out.write("\n__pycache__/\n")
            cache = repo / path / "__pycache__/module.pyc"
            cache.parent.mkdir()
            cache.write_bytes(b"cache")
            skills.download(items, locked)
            with self.assertRaises(ValueError):
                skills.download(items, locked, update=True)
            self.assertEqual(cache.read_bytes(), b"cache")
            cache.unlink()
            second = commit("two")
            doc = repo / path / "SKILL.md"
            doc.write_text("local")
            with self.assertRaises(ValueError):
                skills.download(items, locked, update=True)
            self.assertEqual(doc.read_text(), "local")
            doc.write_text("one")
            skills.download(items, locked, update=True)
            self.assertEqual(skills.revision(repo / path), second)
            self.assertEqual(skills.pins()[path], first)
            with self.assertRaises(ValueError):
                skills.download(items, locked)

    def test_module_cannot_escape_repository_or_repeat_name(self):
        item = {"repo": str(self.root / "source"), "modules": "skills/*"}
        base = self.root / "source/skills"
        first, second = base / "a/SKILL.md", base / "b/SKILL.md"
        for doc in (first, second):
            doc.parent.mkdir(parents=True)
            doc.write_text("---\nname: duplicate\ndescription: example\n---\n")
        with self.assertRaisesRegex(ValueError, "Повтор"):
            skills.modules(item)
        second.unlink()
        second.symlink_to(self.root / "outside")
        with self.assertRaisesRegex(ValueError, "путь"):
            skills.modules(item)

    def test_opencode_asks_only_for_external_entries(self):
        import json
        overlay = self.root / "opencode/opencode.json"
        overlay.parent.mkdir()
        guide = overlay.parent / "AGENTS.md"
        guide.write_text("Personal instructions")
        env = dict(self.env, OPENCODE_CONFIG=str(overlay), HARNEXUS_HOME=str(self.root))
        for _ in range(2):
            sp.run(["python3", "-m", "installer.opencode"], env=env,
                   cwd=skills.ROOT, check=True)
        self.assertTrue(guide.read_text().startswith("Personal instructions"))
        self.assertEqual(guide.read_text().count("Use rtk git status"), 1)
        rules = json.loads(overlay.read_text())["permissions"]
        self.assertEqual({r["resource"] for r in rules},
                         {k for k, v in skills.catalog().items() if v["modules"]})
        self.assertTrue(all(r["action"] == "skill" and r["effect"] == "ask" for r in rules))
