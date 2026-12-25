"""The render gate and delivery transaction must not publish mixed or unchecked files."""
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export as ex  # noqa: E402
import produce as p  # noqa: E402

APP = "1020210079188"


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.out = self.root / "patents"
        self.out.mkdir()
        self.video = self.root / f"146-{APP}_f.mp4"
        self.srt = self.video.with_suffix(".srt")
        self.video.write_bytes(b"fresh mp4")
        self.srt.write_bytes(b"fresh caption")
        self.patch = patch.object(ex, "OUT", str(self.out))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.previous = {ext: f"previous {ext}".encode() for ext in ex.PARTS}
        for ext, content in self.previous.items():
            self.public(ext).write_bytes(content)

    def public(self, ext):
        return self.out / (APP + ext)

    def thumbnail(self, command, **kwargs):
        Path(command[-1]).write_bytes(b"fresh jpg")

    def assert_old_delivery(self):
        for ext, content in self.previous.items():
            self.assertEqual(self.public(ext).read_bytes(), content)

    def test_unchecked_or_changed_file_cannot_be_exported(self):
        with self.assertRaisesRegex(ValueError, "verification receipt"):
            ex.export(self.video)
        ex.record_verified(str(self.video), captions=True, stamp="test")
        self.srt.write_bytes(b"unrelated cues")
        with self.assertRaisesRegex(ValueError, "verification receipt"):
            ex.export(self.video)
        self.assert_old_delivery()

    def test_thumbnail_error_or_missing_output_leaves_original_set(self):
        ex.record_verified(str(self.video), captions=True, stamp="test")
        for effect, error in ((subprocess.CalledProcessError(1, ["ffmpeg"]), subprocess.CalledProcessError), (None, ValueError)):
            with patch.object(ex.subprocess, "run", side_effect=effect), self.assertRaises(error):
                ex.export(self.video)
            self.assert_old_delivery()
        self.assertFalse((self.out / f".{APP}.delivery-lock").exists())

    def test_mid_commit_failure_restores_previous_set(self):
        ex.record_verified(str(self.video), captions=True, stamp="test")
        replace = os.replace

        def locked_thumbnail(src, dest):
            if Path(src).name == "new.jpg":
                raise PermissionError("test: file open in Windows player")
            return replace(src, dest)

        with patch.object(ex.subprocess, "run", side_effect=self.thumbnail), patch.object(ex.os, "replace", side_effect=locked_thumbnail):
            with self.assertRaises(PermissionError):
                ex.export(self.video)
        self.assert_old_delivery()

    def test_captionless_run_drops_old_srt_after_staging(self):
        self.srt.unlink()
        ex.record_verified(str(self.video), captions=False, stamp="test")
        with patch.object(ex.subprocess, "run", side_effect=self.thumbnail):
            ex.export(self.video)
        self.assertEqual(self.public(".mp4").read_bytes(), b"fresh mp4")
        self.assertEqual(self.public(".jpg").read_bytes(), b"fresh jpg")
        self.assertFalse(self.public(".srt").exists())
        self.assertTrue(ex.delivery_current(str(self.video), APP))
        self.public(".srt").write_bytes(b"stale cue")
        self.assertFalse(ex.delivery_current(str(self.video), APP))

    def test_unfinished_delivery_blocks_another_writer(self):
        (self.out / f".{APP}.delivery-lock").mkdir()
        with self.assertRaisesRegex(RuntimeError, "delivery or recovery"):
            ex.export(self.video)
        self.assert_old_delivery()

    def test_failed_rollback_preserves_backup_and_lock(self):
        ex.record_verified(str(self.video), captions=True, stamp="test")
        replace = os.replace

        def denied(src, dest):
            if Path(src).name in ("new.jpg", "previous-0"):
                raise PermissionError("test: rollback destination is locked")
            return replace(src, dest)

        with patch.object(ex.subprocess, "run", side_effect=self.thumbnail), patch.object(ex.os, "replace", side_effect=denied):
            with self.assertRaises(ex.RecoveryRequired):
                ex.export(self.video)
        lock = self.out / f".{APP}.delivery-lock"
        info = json.loads((lock / "transaction.json").read_text())
        self.assertEqual((lock / info["previous"][APP + ".mp4"]).read_bytes(), self.previous[".mp4"])
        self.assertTrue(lock.exists())


class RenderGateTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.content = self.root / "data" / "content"
        self.content.mkdir(parents=True)
        self.src = self.content / f"146-{APP}.json"
        self.src.write_text("{}")
        past = time.time() - 60
        os.utime(self.src, (past, past))
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.multiple(p, ROOT=str(self.root), NARRATE=False, CAPTIONS=False,
                                                TEMPLATE="F", AUTO=False, STAMP="test", KEEP=False, STT=False))
        self.stack.enter_context(patch.object(p, "log"))
        self.stack.enter_context(patch.object(p, "validate", return_value=[]))
        self.stack.enter_context(patch.object(p.storycheck, "check", return_value=[]))
        self.stack.enter_context(patch.dict(p.BUILDERS, {"F": lambda path: str(self.root)}))
        self.stack.enter_context(patch.object(p.postprocess, "run"))
        self.stack.enter_context(patch.object(p.fit916, "snapshot_with"))
        self.stack.enter_context(patch.object(p.fit916, "fit"))
        self.stack.enter_context(patch.object(p.framecheck, "check", return_value=[]))
        self.out = Path(p.target(self.src.stem))
        self.out.parent.mkdir()
        self.exporter = self.stack.enter_context(patch.object(p, "export", return_value=(str(self.out), str(self.out.with_suffix(".jpg")))))

    def test_project_check_requires_both_successful_process_and_report(self):
        for rc, report in ((1, {"ok": True, "lint": {"ok": True}}),
                           (0, {"ok": False, "errorCount": 1}),
                           (0, {"ok": True, "lint": {"ok": False}})):
            with patch.object(p, "run_tree", return_value=subprocess.CompletedProcess([], rc, json.dumps(report), "")):
                self.assertGreater(p.check_project(str(self.root))[0], 0)
        with patch.object(p, "run_tree", return_value=subprocess.CompletedProcess([], 0, '{"ok":true,"lint":{"ok":true}}', "")):
            self.assertEqual(p.check_project(str(self.root)), (0, []))

    def do_render(self, path=None):
        (Path(path) if path else self.out).write_bytes(b"synthetic render")
        return subprocess.CompletedProcess([], 0, "", "")

    def test_verify_exception_does_not_export_or_mark_current(self):
        def run(*args, **kwargs):
            if "check" in args[0]:
                return subprocess.CompletedProcess([], 0, '{"ok":true,"lint":{"ok":true}}', "")
            return self.do_render(Path(kwargs["cwd"]) / args[0][-1])

        with patch.object(p, "run_tree", side_effect=run), patch.object(p.rendercheck, "check", side_effect=OSError("checker unavailable")):
            self.assertFalse(p.one(str(self.src), True, [], {"i": 0, "n": 1, "t0": time.time()}))
        self.exporter.assert_not_called()
        self.assertTrue(Path(str(self.out) + ".bad").exists())
        with patch.object(p, "KEEP", True):
            self.assertFalse(p.current(str(self.src), str(self.out)))

    def test_keep_does_not_bypass_receipt_and_valid_cached_export_does_not_render(self):
        self.do_render()
        self.out.with_suffix(".skill").write_text("test")
        with patch.object(p, "KEEP", True):
            self.assertFalse(p.current(str(self.src), str(self.out)))
            ex.record_verified(str(self.out), captions=False, stamp="older version")
            self.assertTrue(p.current(str(self.src), str(self.out)))
            with patch.object(p, "delivery_current", return_value=False), patch.object(p, "run_tree") as renderer:
                self.assertTrue(p.one(str(self.src), True, [], {"i": 0, "n": 1, "t0": time.time()}))
                renderer.assert_not_called()
        self.exporter.assert_called_once()

    def test_batch_continues_after_failure_but_returns_nonzero(self):
        (self.content / f"147-{APP}.json").write_text("{}")
        with patch.object(sys, "argv", ["produce.py", "--no-render", "146-147"]), patch.object(p, "one", side_effect=[OSError("one failed"), True]) as one:
            self.assertEqual(p.main(), 1)
            self.assertEqual(one.call_count, 2)

    def test_first_render_of_a_template_makes_its_folder(self):  # renders_j/ appears with the first log line, and a clean build logs none
        os.rmdir(self.out.parent)
        refused = subprocess.CompletedProcess([], 1, "", "reached the renderer")
        with patch.object(p, "check_project", return_value=(0, [])), patch.object(p, "log"), patch.object(p, "run_tree", return_value=refused) as renderer:
            self.assertFalse(p.one(str(self.src), True, [], {"i": 0, "n": 1, "t0": time.time()}))
        renderer.assert_called_once()

    def test_render_failure_does_not_leave_previous_verification_valid(self):
        self.out.write_bytes(b"existing")
        ex.record_verified(str(self.out), captions=False, stamp="older")
        bad_render = subprocess.CompletedProcess([], 1, "", "test error")
        with patch.object(p, "check_project", return_value=(0, [])), patch.object(p, "run_tree", return_value=bad_render):
            self.assertFalse(p.one(str(self.src), True, [], {"i": 0, "n": 1, "t0": time.time()}))
        self.assertIsNone(ex.verification(str(self.out)))
        self.exporter.assert_not_called()

    def test_success_exit_without_fresh_mp4_cannot_republish_previous_render(self):
        self.out.write_bytes(b"existing")
        ex.record_verified(str(self.out), captions=False, stamp="older")
        empty_render = subprocess.CompletedProcess([], 0, "", "")
        with patch.object(p, "check_project", return_value=(0, [])), patch.object(p, "run_tree", return_value=empty_render):
            self.assertFalse(p.one(str(self.src), True, [], {"i": 0, "n": 1, "t0": time.time()}))
        self.assertEqual(self.out.read_bytes(), b"existing")
        self.assertIsNone(ex.verification(str(self.out)))
        self.exporter.assert_not_called()
