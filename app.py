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
    return {"photobooth": True, "local_filters": ["warm", "mono", "vivid", "soft"], "gemini_configured": bool(os.getenv("GEMINI_API_KEY")), "ai_model_configured": bool(os.getenv("GEMINI_IMAGE_MODEL")), "ai_access_configured": bool(os.getenv("AI_ACCESS_TOKEN")), "ai_ready_for_testing": all(bool(os.getenv(k)) for k in ("GEMINI_API_KEY", "GEMINI_IMAGE_MODEL", "AI_ACCESS_TOKEN")), "locket_integration_verified": False}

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


import secrets
from fastapi import Header

@app.post("/api/ai/filter")
async def ai_filter(photo: UploadFile = File(...), preset: str = Form("illustration"), x_access_token: str = Header("")):
    token = os.getenv("AI_ACCESS_TOKEN", "")
    if not token or not secrets.compare_digest(token, x_access_token):
        raise HTTPException(403, "Access denied")
    key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_IMAGE_MODEL")
    if not key or not model:
        raise HTTPException(503, "Image provider not configured")
    prompts = {"illustration":"Transform into a colorful digital illustration", "watercolor":"Transform into a watercolor painting", "sketch":"Transform into a pencil sketch"}
    if preset not in prompts:
        raise HTTPException(400, "Unknown preset")
    data = await photo.read(8000001)
    await photo.close()
    if len(data)>8000000:
        raise HTTPException(413, "Image too large")
    try:
        with Image.open(BytesIO(data)) as im:
            if im.width*im.height>16000000:
                raise ValueError()
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1536,1536))
            out = BytesIO()
            im.save(out,format="JPEG",quality=90)
    except Exception:
        raise HTTPException(400,"Invalid image")
    payload = {"contents":[{"parts":[{"text":prompts[preset]},{"inlineData":{"mimeType":"image/jpeg","data":base64.b64encode(out.getvalue()).decode()}}]}],"generationConfig":{"responseModalities":["TEXT","IMAGE"]}}
    def request_image():
        import re
        if not re.fullmatch(r"[A-Za-z0-9._-]+",model):
            raise HTTPException(503,"Invalid model configuration")
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","x-goog-api-key":key},method="POST")
        try:
            with urllib.request.urlopen(req,timeout=90) as res:
                result=json.loads(res.read(24000001))
        except urllib.error.HTTPError as exc:
            raise HTTPException(429 if exc.code==429 else 502,"Image provider request failed")
        except Exception:
            raise HTTPException(502,"Image provider unavailable")
        for candidate in result.get("candidates",[]):
            for part in candidate.get("content",{}).get("parts",[]):
                inline=part.get("inlineData",part.get("inline_data",{}))
                if inline.get("data"):
                    try:
                        raw=base64.b64decode(inline["data"],validate=True)
                        with Image.open(BytesIO(raw)) as image:
                            if image.width*image.height>16000000:
                                raise ValueError()
                            output=BytesIO()
                            image.convert("RGB").save(output,format="JPEG",quality=90)
                        return output.getvalue()
                    except Exception:
                        raise HTTPException(502,"Invalid provider image")
        raise HTTPException(502,"Provider returned no image")
    result=await run_in_threadpool(request_image)
    return Response(result,media_type="image/jpeg",headers={"Cache-Control":"no-store"})
