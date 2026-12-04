"""Burn Korean subtitles / overlays into STR v3 movies (in-place, same sector budget)."""
import sys, os, io, struct, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strinfo as S, mdec as MD, mdecimg as MI
from cdecc import fix_sector_mode2form1
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SEC = 2352; DATA = 24; VHDR = 32; PAY = 2016


CH = [0]


def frame_sectors(f, lba, nsec):
    cur = []; info = None; buf = bytearray()
    f.seek(lba * SEC)
    for i in range(nsec):
        s = f.read(SEC)
        if len(s) < SEC: break
        if not (s[DATA:DATA + 3] == b'`' and s[17] == CH[0]): continue
        h = S.vhdr(s)
        if h['cur'] == 0:
            if info is not None and cur: yield cur, info, bytes(buf)
            cur = []; info = h; buf = bytearray()
        if info is None: continue
        cur.append(i); buf += s[DATA + VHDR:DATA + VHDR + PAY]
    if info is not None and cur: yield cur, info, bytes(buf)


def build_bs(blocks, qscale, nmb):
    return MD.encode_blocks(blocks, qscale, 2)


def font(name, size):
    return ImageFont.truetype(os.path.join(ROOT, name), size)


def text_mask(W, H, items):
    """items: list of (text, x_center, y_center, size, fontname). Returns fill, outline masks."""
    fill = Image.new('L', (W, H), 0); out = Image.new('L', (W, H), 0)
    df = ImageDraw.Draw(fill); do = ImageDraw.Draw(out)
    for t, cx, cy, sz, fn in items:
        f = font(fn, sz)
        if 'Galmuri' in fn:
            df.fontmode = '1'; do.fontmode = '1'
        else:
            df.fontmode = 'L'; do.fontmode = 'L'
        df.text((cx, cy), t, font=f, fill=255, anchor='mm')
        do.text((cx, cy), t, font=f, fill=255, anchor='mm', stroke_width=max(1, sz // 9), stroke_fill=255)
    return np.asarray(fill, float) / 255, np.asarray(out, float) / 255


def process(binp, lba, nsec, w, h, events, log=print, ch=0):
    CH[0] = ch
    """events: list of dict(f0,f1, items=[...], box=(x0,y0,x1,y1) or None, boxcolor)"""
    mbw, mbh = (w + 15) // 16, (h + 15) // 16; nmb = mbw * mbh
    fh = open(binp, 'r+b')
    frames = list(frame_sectors(fh, lba, nsec))
    cache = {}
    done = 0; over = 0
    for fi, (secs, info, buf) in enumerate(frames):
        evs = [e for e in events if e['f0'] <= fi < e['f1']]
        if not evs: continue
        hd, bl = MD.decode_frame(buf, nmb * 6)
        q = hd['qscale']
        img = MI.decode_image(bl, mbw * 16, mbh * 16, q).astype(np.float64)
        touched = np.zeros((mbh, mbw), bool)
        for e in evs:
            if e.get('box'):
                x0, y0, x1, y1 = e['box']
                al = e.get('boxalpha', 1.0)
                img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - al) + np.array(e.get('boxcolor', (0, 0, 0)), float) * al
                touched[y0 // 16:(y1 - 1) // 16 + 1, x0 // 16:(x1 - 1) // 16 + 1] = True
            key = id(e)
            if key not in cache:
                cache[key] = text_mask(mbw * 16, mbh * 16, e['items'])
            fill, outl = cache[key]
            img = img * (1 - outl[..., None]) + np.array(e.get('outline', (0, 0, 0)), float) * outl[..., None]
            img = img * (1 - fill[..., None]) + np.array(e.get('color', (255, 255, 255)), float) * fill[..., None]
            ys, xs = np.where(outl > 0)
            if len(ys):
                touched[ys.min() // 16:ys.max() // 16 + 1, xs.min() // 16:xs.max() // 16 + 1] = True
        comp = np.clip(img, 0, 255).astype(np.uint8)
        tmbs = [(my, mx) for my in range(mbh) for mx in range(mbw) if touched[my, mx]]
        budget = len(secs) * PAY
        nb = None
        for (tc, td, kl) in ((64, 0, (999,)), (64, 1, (999,)), (32, 1, (999,)), (20, 1, (999, 40)), (14, 2, (999, 40, 30)),
                             (10, 2, (999, 40, 30, 24, 20)), (8, 3, (999, 30, 20, 16, 13, 10)), (6, 3, (16, 10, 8, 6, 4, 2, 0))):
            base = list(bl); tset = set()
            for my, mx in tmbs:
                i = (mx * mbh + my) * 6; tset.update(range(i, i + 6))
                base[i:i + 6] = MI.encode_macroblock(comp[my * 16:my * 16 + 16, mx * 16:mx * 16 + 16], q, td, tc)
            for kmax in kl:
                nbl = [b if (j in tset or len(b['ac']) <= kmax) else dict(dc=b['dc'], ac=b['ac'][:kmax]) for j, b in enumerate(base)]
                bs = build_bs(nbl, q, nmb)
                if len(bs) <= budget: nb = bs; break
            if nb is not None: break
        if nb is None:
            over += 1; continue
        for k, si in enumerate(secs):
            fh.seek((lba + si) * SEC); s = bytearray(fh.read(SEC))
            chunk = nb[k * PAY:(k + 1) * PAY]; chunk = chunk + bytes(PAY - len(chunk))
            s[DATA + VHDR:DATA + VHDR + PAY] = chunk
            struct.pack_into('<I', s, DATA + 12, len(nb))
            s[DATA + 0x14:DATA + 0x1C] = nb[:8]
            fix_sector_mode2form1(s)
            fh.seek((lba + si) * SEC); fh.write(s)
        done += 1
    fh.close()
    return done, over


def frame_dump(binp, lba, nsec, w, h, fi_list, out, ch=0):
    CH[0] = ch
    mbw, mbh = (w + 15) // 16, (h + 15) // 16
    f = open(binp, 'rb'); ims = []
    for fi, (secs, info, buf) in enumerate(frame_sectors(f, lba, nsec)):
        if fi in fi_list:
            hd, bl = MD.decode_frame(buf, mbw * mbh * 6)
            ims.append(Image.fromarray(np.clip(MI.decode_image(bl, mbw * 16, mbh * 16, hd['qscale']), 0, 255).astype(np.uint8)))
    W = sum(i.size[0] for i in ims); c = Image.new('RGB', (W, ims[0].size[1])); x = 0
    for i in ims: c.paste(i, (x, 0)); x += i.size[0]
    c.save(out)
