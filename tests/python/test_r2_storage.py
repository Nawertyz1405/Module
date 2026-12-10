import io
from PIL import Image
from backend.r2_storage import R2ImageStore


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, **kwargs):
        self.objects[kwargs["Key"]] = kwargs

    def get_object(self, **kwargs):
        obj = self.objects[kwargs["Key"]]
        return {"Body": io.BytesIO(obj["Body"]), "Metadata": obj["Metadata"],
                "ContentLength": len(obj["Body"])}


def test_shared_storage_and_expiry():
    client = FakeS3()
    clock = [100]
    args = dict(ttl_seconds=60, now=lambda: clock[0], client=client)
    a = R2ImageStore("private", "https://example.invalid", **args)
    b = R2ImageStore("private", "https://example.invalid", **args)
    buf = io.BytesIO()
    Image.new("RGB", (16, 16)).save(buf, format="PNG")
    data = buf.getvalue()
    name = a.save(data, "image/png")
    assert b.read(name) == (data, "image/png")
    assert b.read("../" + name) is None
    clock[0] = 160
    assert b.read(name) is None
