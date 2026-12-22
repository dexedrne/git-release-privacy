import codecs
import gzip
import io
import os
from pathlib import Path
import tempfile
import subprocess as sp
import unittest
import zipfile

TOOL = Path(__file__).resolve().with_name("git-release-privacy")


class Privacy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root/"repo"
        self.repo.mkdir()
        self.rules = self.root/"rules"
        self.rules.write_text("hidden-otter\n")
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init","-q")

    def git(self,*args):
        sp.run(["git","-c","user.name=Example","-c","user.email=user@example.org",*args],
               cwd=self.repo,check=True,env=self.env)

    def check(self,code,*args,cwd=None):
        got = sp.run([TOOL,"--terms",self.rules,*args],capture_output=True,text=True,
                     cwd=cwd or self.repo,env=self.env,timeout=8)
        self.assertNotIn("hidden-otter",(got.stdout+got.stderr).lower())
        self.assertEqual(got.returncode,code,got.stdout+got.stderr)
        return got.stdout

    def test_history_and_index(self):
        f = self.repo/"Hidden-Otter"
        f.write_text("HiDDen-OTTeR")
        self.git("add",".")
        self.assertIn("index-",self.check(1,"index"))
        self.git("commit","-qm","hidden-otter")
        f.unlink()
        (self.repo/"ok").write_text("ok")
        self.git("add","-A")
        self.git("commit","-qm","clean")
        self.check(0,"index")
        out = self.check(1,"history","--all")
        for category in ("blob-","commit-","tree-"):
            self.assertIn(category,out)

    def test_removed_gitlink_in_history(self):
        note = self.repo / "160000 note"
        note.write_text("clean")
        self.git("add", ".")
        self.git("commit", "-qm", "clean")
        self.check(0, "history")
        head = sp.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, env=self.env).strip().decode()
        self.git("update-index", "--add", "--cacheinfo", f"160000,{head},Hidden-Otter")
        self.git("commit", "-qm", "link")
        note.write_text("still clean")
        self.git("add", note.name)
        self.git("commit", "-qm", "edit")
        self.git("update-index", "--force-remove", "Hidden-Otter")
        self.git("commit", "-qm", "unlink")
        self.check(0, "index")
        for args in (["history"], ["history", "--all"]):
            report = self.check(2, *args)
            self.assertEqual(report.count(f"incomplete gitlink-{head[:12]}\n"), 1)
            self.assertIn("match tree-", report)
            self.assertIn(" 1 incomplete", report)

    def test_index_from_subdirectory(self):
        sub = self.repo / "docs"
        sub.mkdir()
        (sub / "manual").write_text("clean")
        (self.repo / "other").write_text("Hidden-Otter")
        self.git("add", ".")
        self.assertIn("blob-", self.check(1, "index", cwd=sub))
        self.rules.write_text("docs/manual")
        self.assertIn("index-", self.check(1, "index", cwd=sub))

    def test_unicode_equivalence(self):
        for rule, value in [("Café", "CAFE\u0301"), ("cafe\u0301", "CAFÉ")]:
            self.rules.write_text(rule)
            (self.repo / "note").write_text(value)
            self.assertNotIn(value, self.check(1, "artifact", "note"))
            (self.repo / value).touch()
            self.assertIn("/path", self.check(1, "artifact", value))

    def test_utf16_contents(self):
        for bom, codec in [(codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be")]:
            with self.subTest(codec=codec):
                def write(text):
                    data = bom + text.encode(codec)
                    (self.repo / "note").write_bytes(data)
                    return data

                self.rules.write_text("hidden-otter\n")
                write("clean")
                self.check(0, "artifact", "note")
                data = write("a HiDDen-OTTeR\n")
                self.check(1, "artifact", "note")
                self.git("add", "note")
                self.assertIn("match blob-", self.check(1, "index"))
                self.git("commit", "-qm", codec)
                self.assertIn("match blob-", self.check(1, "history"))
                with zipfile.ZipFile(self.root / "sample.zip", "w", compression=zipfile.ZIP_DEFLATED) as z:
                    z.writestr("note", data)
                    z.writestr("broken", data + b"\0")
                report = self.check(2, "artifact", self.root / "sample.zip")
                self.assertIn("/member-1 rule", report)
                self.assertNotIn("/member-1\n", report)
                self.assertIn("/member-2\n", report)
                for rule, value in [("Café", "CAFE\u0301"), ("cafe\u0301", "CAFÉ")]:
                    self.rules.write_text(rule)
                    write(value)
                    self.assertNotIn(value, self.check(1, "artifact", "note"))

    def test_malformed_utf16(self):
        for bom, codec in [(codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be")]:
            lone = "\ud800".encode(codec, "surrogatepass")
            for tail in (b"\0", lone):
                with self.subTest(codec=codec, tail=tail):
                    (self.repo / "note").write_bytes(bom + "clean".encode(codec) + tail)
                    self.assertIn(" 0 matches · 1 incomplete", self.check(2, "artifact", "note"))
                    (self.repo / "note").write_bytes(bom + "Hidden-Otter".encode(codec) + tail)
                    self.assertIn(" 1 matches · 1 incomplete", self.check(2, "artifact", "note"))
            # A mark must not hide a term stored as plain bytes.
            (self.repo / "note").write_bytes(bom + b"Hidden-Otter")
            self.assertIn(" 1 matches · 0 incomplete", self.check(1, "artifact", "note"))

    def test_utf32_is_not_read_as_utf16(self):
        self.rules.write_text("é")
        for bom, codec in [(codecs.BOM_UTF32_LE, "utf-32-le"), (codecs.BOM_UTF32_BE, "utf-32-be")]:
            with self.subTest(codec=codec):
                (self.repo / "note").write_bytes(bom + "É".encode(codec))
                self.assertIn(" 0 matches · 1 incomplete", self.check(2, "artifact", "note"))

    def test_unsupported_compression(self):
        payload = gzip.compress(b"hidden-otter", mtime=0)
        (self.repo / "bundle.gz").write_bytes(payload)
        self.check(2, "artifact", "bundle.gz")
        with zipfile.ZipFile(self.repo / "bundle.zip", "w") as z:
            z.writestr("item.gz", payload)
            z.writestr("note", "Hidden-Otter")
        report = self.check(2, "artifact", "bundle.zip")
        self.assertIn("match ", report)
        self.assertIn("incomplete ", report)

    def test_zip(self):
        inner = io.BytesIO()
        with zipfile.ZipFile(inner,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("demo.txt","Hidden-Otter")
        with zipfile.ZipFile(self.repo/"sample.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("nested.zip",inner.getvalue())
        self.assertIn("member-1/member-1",self.check(1,"artifact","sample.zip"))

    def test_incomplete(self):
        (self.repo/"link").symlink_to(self.rules)
        self.check(2,"artifact","link")
        self.check(2,"artifact","absent")
        self.rules.write_text(" ")
        self.check(2,"artifact","link")

    def test_clean(self):
        (self.repo/"note").write_bytes(b"demo")
        self.check(0,"artifact","note")
