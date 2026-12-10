"""Local-only HTTP benchmark. Run from repo root with Python dependencies and httpx."""
import argparse
import asyncio
from collections import Counter
from io import BytesIO
import json
import math
import multiprocessing
import os
from pathlib import Path
import resource
import socket
import statistics
import sys
import tempfile
import time

import httpx
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PRESETS = ["frame_classic_pb", "nws_pb2_film", "nws_pb3_film", "photobooth_4cut"]
AUTH = {"Authorization": "Bearer benchmark-local-only"}
sys.path.insert(0, str(ROOT))


def color(index, slot):
    return ((index * 19 + slot * 71) % 256, (index // 256 + slot * 57) % 256, index % 256)


def serve(port, directory):
    os.environ.update(APP_ACCESS_TOKEN="benchmark-local-only", DATA_DIR=directory, IMAGE_STORE="file",
                      PUBLIC_BASE_URL=f"http://127.0.0.1:{port}", LOCAL_RATE_LIMIT_PER_MINUTE="1000",
                      OPENCV_FOR_THREADS_NUM="1", MAX_CONCURRENT="2")
    import app
    import uvicorn

    def fixture(url, **kwargs):
        index, slot = map(int, url.split("/")[-2:])
        buf = BytesIO()
        Image.new("RGB", (480, 640), color(index, slot)).save(buf, "PNG")
        return buf.getvalue(), "image/png"

    app.net.validate_input_url = lambda url, *args, **kwargs: url
    app.net.download_image = fixture
    uvicorn.run(app.app, host="127.0.0.1", port=port, access_log=False, log_level="error")


async def measure(ports, count, rpm, mixed):
    manifest = json.loads((ROOT / "assets/filters/render-presets.json").read_text())["presets"]
    limits = httpx.Limits(max_connections=250, max_keepalive_connections=100)
    async with httpx.AsyncClient(trust_env=False, timeout=55, limits=limits) as client:
        for port in ports:
            for attempt in range(100):
                try:
                    (await client.get(f"http://127.0.0.1:{port}/health")).raise_for_status()
                    break
                except httpx.ConnectError:
                    await asyncio.sleep(0.1)
            else:
                raise RuntimeError("Test server did not start")
        start = time.monotonic()

        async def request(index):
            scheduled = start + (60 * index / rpm if rpm else 0)
            await asyncio.sleep(max(0, scheduled - time.monotonic()))
            preset = PRESETS[index % len(PRESETS)] if mixed else PRESETS[0]
            slots = manifest[preset]["slots"]
            urls = [f"https://fixture.invalid/{index}/{slot}" for slot in range(len(slots))]
            try:
                port = ports[index % len(ports)]
                post = await client.post(f"http://127.0.0.1:{port}/v1/images/compose", headers=AUTH, json={"imageUrls": urls, "presetId": preset})
                if post.status_code != 200:
                    status = f"{post.status_code}/{post.json()['error']['code']}"
                else:
                    result_url = httpx.URL(post.json()["outputUrl"])
                    next_port = ports[(index + 1) % len(ports)]
                    result = await client.get(result_url.copy_with(port=next_port))
                    result.raise_for_status()
                    with Image.open(BytesIO(result.content)) as image:
                        rgb = image.convert("RGB")
                        for slot, (x, y, w, h) in enumerate(slots):
                            if rgb.getpixel((x+w//2, y+h//2)) != color(index, slot):
                                raise ValueError("wrong photo or slot")
                    status = "200"
            except (httpx.HTTPError, ValueError, OSError) as exc:
                status = type(exc).__name__
            elapsed = time.monotonic() - scheduled
            return ("late" if status == "200" and elapsed > 55 else status), elapsed, time.monotonic() - start

        rows = await asyncio.gather(*(request(i) for i in range(count)))
        latencies = sorted(t for _, t, _ in rows)
        print(json.dumps({"total":count,"rpm":rpm,"mixed":mixed,"status":dict(Counter(k for k,_,_ in rows)),
                          "success_by_minute":dict(Counter(int(end // 60) + 1 for k, _, end in rows if k == "200")),
                          "mean":statistics.mean(latencies),"p50":latencies[math.ceil(count*.5)-1],
                          "p95":latencies[math.ceil(count*.95)-1],"p99":latencies[math.ceil(count*.99)-1],
                          "wall":time.monotonic()-start}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--requests", type=int, default=100)
    cli.add_argument("--rpm", type=int, default=0, help="0 sends a simultaneous burst")
    cli.add_argument("--mixed", action="store_true")
    cli.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    args = cli.parse_args()
    if not 1 <= args.requests <= 10000 or not 0 <= args.rpm <= 1000:
        cli.error("requests must be 1..10000 and rpm 0..1000")
    with tempfile.TemporaryDirectory() as directory:
        workers = []
        ports = []
        try:
            for _ in range(args.workers):
                with socket.socket() as probe:
                    probe.bind(("127.0.0.1", 0))
                    port = probe.getsockname()[1]
                worker = multiprocessing.Process(target=serve, args=(port, directory))
                worker.start()
                workers.append(worker)
                ports.append(port)
            asyncio.run(measure(ports, args.requests, args.rpm, args.mixed))
        finally:
            for worker in workers:
                worker.terminate()
                worker.join()
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        print(json.dumps({"worker_cpu_seconds":usage.ru_utime+usage.ru_stime,"worker_maxrss_linux_kib":usage.ru_maxrss}))
