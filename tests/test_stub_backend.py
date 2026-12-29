import unittest
from pathlib import Path

from marvinos_music.protocol import GenerateRequest
from marvinos_music.runner import describe_backend, generate_with


class StubBackendTests(unittest.TestCase):
    def test_stub_describe_and_generate(self) -> None:
        info = describe_backend("stub")
        self.assertTrue(info.ready)
        self.assertTrue(any(task.id == "text2music" for task in info.tasks))
        result = generate_with(
            "stub",
            GenerateRequest(task="text2music", values={"caption": "test tone", "duration": 1}),
        )
        path = Path(result.path)
        self.assertTrue(path.exists())
        self.assertGreater(path.stat().st_size, 44)
        path.unlink()


class AceStepDescribeTests(unittest.TestCase):
    def test_acestep_describes_lyrics_and_follow_up(self) -> None:
        info = describe_backend("ace-step-1.5")
        self.assertEqual(info.id, "ace-step-1.5")
        self.assertEqual(info.license, "MIT")
        task_ids = [task.id for task in info.tasks]
        self.assertEqual(task_ids, ["text2music", "cover", "repaint"])
        field_ids = [item.id for item in info.fields]
        self.assertIn("caption", field_ids)
        self.assertIn("lyrics", field_ids)
        self.assertIn("src_audio", field_ids)


if __name__ == "__main__":
    unittest.main()
