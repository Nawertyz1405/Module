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


import os
import base64
import json
import urllib.request
import urllib.error
from fastapi import Form
from starlette.concurrency import run_in_threadpool

@app.get("/api/capabilities")
def capabilities():
    return {"photobooth": True, "gemini_configured": bool(os.getenv("GEMINI_API_KEY")), "locket_integration_verified": False}

@app.post("/api/filter")
async def filter_image(photo: UploadFile = File(...), preset: str = Form("warm")):
    from PIL import ImageEnhance, ImageFilter
    data = await photo.read(8000001)
    await photo.close()
    if len(data) > 8000000:
        raise HTTPException(413, "Image too large")
    try:
        with Image.open(BytesIO(data)) as source:
            if source.width * source.height > 16000000:
                raise ValueError("Image too large")
            im = ImageOps.exif_transpose(source).convert("RGB")
    except Exception:
        raise HTTPException(400, "Invalid image")
    if preset == "warm":
        r,g,b = im.split()
        im = Image.merge("RGB",(r.point(lambda x:min(255,int(x*1.08))),g,b.point(lambda x:int(x*.92))))
    elif preset == "mono":
        im = ImageOps.grayscale(im).convert("RGB")
    elif preset == "vivid":
        im = ImageEnhance.Color(im).enhance(1.5)
    elif preset == "soft":
        im = im.filter(ImageFilter.SMOOTH_MORE)
    else:
        raise HTTPException(400, "Unknown preset")
    out = BytesIO()
    im.save(out,format="JPEG",quality=90)
    return Response(out.getvalue(),media_type="image/jpeg",headers={"Cache-Control":"no-store"})
