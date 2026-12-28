"""Composite the opening cast. Retain the PSP pack layout and original audio."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import math
from pathlib import Path
import subprocess

from PIL import Image

from . import gfx, pmf
from .recon import require

# Frames at 30000/1001. Clean hold, settled lettering, first clean frame after wipe.
CUTS = [(792, 806, 888), (1009, 1023, 1058), (1091, 1105, 1148),
        (1175, 1189, 1232), (1294, 1309, 1403), (1427, 1441, 1491),
        (1514, 1528, 1571), (1602, 1616, 1657)]
SIZE = 480 * 272 * 3


def ffmpeg(data, *opts):
    return subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", *opts, "-"],
                          input=data, stdout=subprocess.PIPE, check=True).stdout


def strip_sei(frame):
    ns = pmf.nals(frame) + [(len(frame), None)]
    return b"".join(frame[a:b] for (a, t), (b, _) in zip(ns, ns[1:]) if t != 6)


def fit(start, raw, sizes):
    # Cap each access unit separately. A flat QP wastes detail across the whole
    # shot when only a single P frame runs over its allocated PES payload.
    qp = [21] * len(sizes)
    for step in range(24):
        zones = "/".join(f"{i},{i},q={q}" for i, q in enumerate(qp))
        stream = ffmpeg(raw, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "480x272",
                        "-r", "30000/1001", "-i", "-", "-pix_fmt", "yuv420p", "-an",
                        "-c:v", "libx264", "-preset", "medium", "-profile:v", "main",
                        "-level:v", "3", "-threads", "1", "-crf", "21", "-x264-params",
                        "aud=1:bframes=0:ref=2:scenecut=0:ipratio=1:qpmax=51:zones="+zones, "-f", "h264")
        frames = [strip_sei(x) for x in pmf.access_units(stream)]
        require(len(frames) == len(sizes), start)
        over = [(i, len(x)/limit) for i, (x, limit) in enumerate(zip(frames, sizes)) if len(x)>limit]
        if not over:
            return start, frames
        for i, ratio in over:
            qp[i] = min(51, qp[i] + max(2, math.ceil(5*math.log2(ratio))))
        if step in (6, 12, 18):
            qp = [min(51,q+3) for q in qp]
    raise ValueError((start, [(start+i, len(frames[i]), sizes[i], qp[i]) for i, _ in over]))


def decode(movie):
    return ffmpeg(pmf.es(movie), "-f", "h264", "-i", "-", "-f", "rawvideo", "-pix_fmt", "rgb24")


def frame(raw, i):
    return Image.frombytes("RGB", (480,272), raw[i*SIZE:(i+1)*SIZE])


def build(movie):
    plates = [(int(x), gfx.OUT/"en/movie"/(key+".png"))
              for _, _, x, _, _, key in gfx.rows("gfx/movie.tsv")]
    digest = hashlib.sha256(movie + Path(__file__).read_bytes() + Path(pmf.__file__).read_bytes())
    for x, file in plates:
        digest.update(bytes([x])+file.read_bytes())
    cache = Path("work/qa/opening")/digest.hexdigest()
    cache.mkdir(parents=True, exist_ok=True)
    source = pmf.access_units(pmf.es(movie))
    require(len(source) == 3115, "unexpected film length")
    keys = [i for i, x in enumerate(source) if pmf.is_key(x)] + [len(source)]
    spans = [(a,b) for a,b in zip(keys,keys[1:]) if any(a<end and b>start for start,_,end in CUTS)]
    encoded = list(source)
    pending = [(a,b) for a,b in spans if not (cache/f"{a}.264").exists()]
    if pending:
        raw = bytearray(decode(movie))
        require(len(raw) == len(source)*SIZE, "bad frame count")
        for (start, settle, end), (x, path) in zip(CUTS, plates, strict=True):
            plate = Image.open(path).convert("RGBA")
            plate = plate.resize((plate.width, 60), Image.Resampling.LANCZOS)
            clean = frame(raw, start-1)
            for i in range(settle, end):
                canvas = frame(raw, i)
                canvas.paste(plate, (x,207), plate)
                raw[i*SIZE:(i+1)*SIZE] = canvas.tobytes()
            # Japanese ink fills the frame during the zoom. Dissolve between
            # its two clean endpoints over those frames.
            target = frame(raw, settle)
            for i in range(start, settle):
                t = (i-start+1)/(settle-start+1)
                raw[i*SIZE:(i+1)*SIZE] = Image.blend(clean, target, t).tobytes()
        with ThreadPoolExecutor(4) as pool:
            jobs = [pool.submit(fit,a,raw[a*SIZE:b*SIZE],list(map(len,source[a:b]))) for a,b in pending]
            from concurrent.futures import as_completed
            for job in as_completed(jobs):
                a, frames = job.result()
                (cache/f"{a}.264").write_bytes(b"".join(frames))
    for a,b in spans:
        frames = pmf.access_units((cache/f"{a}.264").read_bytes())
        require(len(frames) == b-a, a)
        encoded[a:b] = frames
    result = pmf.swap(movie, encoded)
    decoded = decode(result)
    require(len(decoded) == len(source)*SIZE, "frame loss")
    for _, i, end in CUTS:
        for j in (i, (i+end)//2, end-1, end):
            frame(decoded, j).save(cache.parent/f"f{j:04d}.png")
    print(len(spans), "opening GOPs edited, 3115 frames decoded")
    return result


if __name__ == "__main__":
    gfx.movie()
    build(Path("work/recon/opening.pmf").read_bytes())
