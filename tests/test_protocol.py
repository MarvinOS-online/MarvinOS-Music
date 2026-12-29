import unittest

from marvinos_music.protocol import BackendInfo, FieldSpec, TaskSpec


class ProtocolTests(unittest.TestCase):
    def test_fields_for_filters_by_task(self) -> None:
        info = BackendInfo(
            id="demo",
            title="Demo",
            ready=True,
            ready_detail="",
            tasks=[TaskSpec(id="text2music", label="Song"), TaskSpec(id="cover", label="Cover")],
            fields=[
                FieldSpec(id="caption", label="Caption", kind="multiline"),
                FieldSpec(id="src_audio", label="Source", kind="file", tasks=["cover"]),
            ],
        )
        self.assertEqual([item.id for item in info.fields_for("text2music")], ["caption"])
        self.assertEqual([item.id for item in info.fields_for("cover")], ["caption", "src_audio"])


if __name__ == "__main__":
    unittest.main()
