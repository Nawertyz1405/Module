from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response, HTMLResponse
from PIL import Image, ImageOps
from io import BytesIO

app = FastAPI(title="Naw PhotoBooth")
Image.MAX_IMAGE_PIXELS = 16000000

@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/", response_class=HTMLResponse)
def home():
    return """<h1>Naw PhotoBooth</h1><p>Choose four images to create a photo grid.</p><form action="/api/photobooth" method="post" enctype="multipart/form-data"><input type="file" name="photos" accept="image/*" multiple required><button>Create</button></form>"""

@app.post("/api/photobooth")
async def booth(photos: list[UploadFile] = File(...)):
    if len(photos) != 4:
        raise HTTPException(400, "Exactly four images required")
    canvas = Image.new("RGB", (1040,1040), "white")
    for i, photo in enumerate(photos):
        data = await photo.read(8000001)
        if len(data)>8000000:
            raise HTTPException(413, "Image too large")
        try:
            with Image.open(BytesIO(data)) as im:
                if im.width*im.height>16000000:
                    raise ValueError("Image too large")
                tile=ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"),(490,490))
                canvas.paste(tile,(20+(i%2)*510,20+(i//2)*510))
        except Exception:
            raise HTTPException(400,"Invalid image")
        finally:
            await photo.close()
    out=BytesIO()
    canvas.save(out,format="JPEG",quality=90)
    return Response(out.getvalue(),media_type="image/jpeg",headers={"Cache-Control":"no-store"})
