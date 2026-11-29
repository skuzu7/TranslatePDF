import argparse
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import translate

class RenderGuards(unittest.TestCase):
    def run_render(self, root, output=None, digest="incorrect", malformed=False):
        source = root / "source.pdf"
        source.write_bytes(b"test fixture")
        blocks = root / "blocks.json"
        blocks.write_text(json.dumps({"input_hash": digest, "blocks": []}), encoding="utf-8")
        shards = root / "translations"
        shards.mkdir()
        (shards / "bad.json").write_text("{" if malformed else "{}", encoding="utf-8")
        with patch.object(translate, "FONTS_DIR", root):
            for name in ("Charis-Regular.ttf", "Charis-Italic.ttf", "Charis-Bold.ttf", "Charis-BoldItalic.ttf"):
                (root / name).touch()
            translate.cmd_render(argparse.Namespace(input=str(source),
                output=str(output or root / "out.pdf"), blocks_json=str(blocks),
                translations_json=str(shards)))

    def test_source_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(SystemExit, "must not overwrite"):
                self.run_render(root, output=root / "source.pdf")
            self.assertEqual((root / "source.pdf").read_bytes(), b"test fixture")

    def test_mismatched_hash_fails_before_render(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(SystemExit, "input hash mismatch"):
                self.run_render(root)
            self.assertFalse((root / "out.pdf").exists())

    def test_malformed_shard_fails_before_render(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(SystemExit, "malformed translation shard"):
                self.run_render(root, digest=hashlib.sha256(b"test fixture").hexdigest(), malformed=True)
            self.assertFalse((root / "out.pdf").exists())

    def test_html_escapes_markup(self):
        self.assertEqual(translate.to_html("<&>", []), "&lt;&amp;&gt;")
