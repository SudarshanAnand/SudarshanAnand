"""Generate 3D animated GIF motion graphics for SudarshanAnand GitHub profile.

Uses pure Python + NumPy + OpenCV (anti-aliased 3D projection, specular lighting,
chromatic orbital rings, and harmonic wave fields) with a self-contained GIF89a
LZW encoder so zero external image/video binaries are required.
"""

from __future__ import annotations

import math
import os
import struct
from pathlib import Path
import cv2
import numpy as np


OUT_DIR = Path(__file__).resolve().parent.parent / "assets"


def lzw_encode(indices: bytes, min_code_size: int = 8) -> bytes:
    """Encode a flat byte array of palette indices using fast integer-key GIF89a LZW."""
    clear_code = 1 << min_code_size
    eoi_code = clear_code + 1
    next_code = eoi_code + 1
    code_size = min_code_size + 1
    max_code = (1 << code_size) - 1

    table: dict[int, int] = {}
    bit_buf = 0
    bit_count = 0
    out = bytearray()

    def write_code(code: int) -> None:
        nonlocal bit_buf, bit_count
        bit_buf |= code << bit_count
        bit_count += code_size
        while bit_count >= 8:
            out.append(bit_buf & 0xFF)
            bit_buf >>= 8
            bit_count -= 8

    write_code(clear_code)
    if not indices:
        write_code(eoi_code)
        if bit_count > 0:
            out.append(bit_buf & 0xFF)
        return bytes(out)

    w = indices[0]
    for k in indices[1:]:
        key = (w << 8) | k
        nxt = table.get(key)
        if nxt is not None:
            w = nxt
        else:
            write_code(w)
            if next_code < 4096:
                table[key] = next_code
                next_code += 1
                if next_code - 1 > max_code and code_size < 12:
                    code_size += 1
                    max_code = (1 << code_size) - 1
            else:
                write_code(clear_code)
                table.clear()
                next_code = eoi_code + 1
                code_size = min_code_size + 1
                max_code = (1 << code_size) - 1
            w = k
    write_code(w)
    write_code(eoi_code)
    if bit_count > 0:
        out.append(bit_buf & 0xFF)
    return bytes(out)


def write_gif(path: Path, frames_rgb: list[np.ndarray], delay_cs: int = 5) -> None:
    """Write an RGB frame sequence (H, W, 3) uint8 to an optimized looping GIF89a."""
    height, width, _ = frames_rgb[0].shape

    sample = np.concatenate([f[::3, ::3].reshape(-1, 3) for f in frames_rgb[::2]], axis=0)
    if len(sample) > 15000:
        idx = np.linspace(0, len(sample) - 1, 15000, dtype=np.int32)
        sample = sample[idx]
    sample_f = sample.astype(np.float32)

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.5)
    _, _, centers = cv2.kmeans(sample_f, 255, None, criteria, 1, cv2.KMEANS_PP_CENTERS)
    palette = np.zeros((256, 3), dtype=np.uint8)
    palette[0] = np.array([9, 9, 11], dtype=np.uint8)
    palette[1:] = np.clip(np.round(centers), 0, 255).astype(np.uint8)

    # Precompute 32x32x32 RGB -> palette index LUT (32,768 entries) for instant frame mapping
    pal_f = palette.astype(np.float32)
    grid_vals = (np.arange(32, dtype=np.float32) * 8.0 + 4.0)
    rr, gg, bb = np.meshgrid(grid_vals, grid_vals, grid_vals, indexing="ij")
    lut_pts = np.stack([rr, gg, bb], axis=-1).reshape(-1, 3)
    diff = lut_pts[:, None, :] - pal_f[None, :, :]
    lut = np.argmin(np.sum(diff * diff, axis=2), axis=1).astype(np.uint8).reshape(32, 32, 32)

    buf = bytearray()
    buf.extend(b"GIF89a")
    buf.extend(struct.pack("<HHBBB", width, height, 0xF7, 0, 0))
    buf.extend(palette.tobytes())
    buf.extend(b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")

    for frame in frames_rgb:
        q = frame >> 3
        indices = lut[q[:, :, 0], q[:, :, 1], q[:, :, 2]].ravel()

        buf.extend(struct.pack("<BBBBHBB", 0x21, 0xF9, 4, 0x04, delay_cs, 0, 0))
        buf.extend(struct.pack("<BHHHHB", 0x2C, 0, 0, width, height, 0))
        buf.append(8)
        compressed = lzw_encode(indices.tobytes(), 8)
        for i in range(0, len(compressed), 255):
            block = compressed[i : i + 255]
            buf.append(len(block))
            buf.extend(block)
        buf.append(0)

    buf.append(0x3B)
    path.write_bytes(bytes(buf))


def rot_xyz(rx: float, ry: float, rz: float) -> np.ndarray:
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


def project(pts: np.ndarray, width: int, height: int, fov: float = 420.0, dist: float = 4.2) -> tuple[np.ndarray, np.ndarray]:
    z = pts[:, 2] + dist
    scale = fov / np.maximum(z, 0.5)
    x2 = pts[:, 0] * scale + width * 0.5
    y2 = -pts[:, 1] * scale + height * 0.5
    return np.stack([x2, y2], axis=1), z


def generate_neural_prism_gif() -> Path:
    """Render a 3D rotating chromatic neural prism + orbital rings (480x300)."""
    W, H = 440, 276
    n_frames = 36

    # Outer octahedron vertices & faces
    oct_v = np.array([
        [0, 1.32, 0],
        [1.15, 0, 0],
        [0, 0, 1.15],
        [-1.15, 0, 0],
        [0, 0, -1.15],
        [0, -1.32, 0],
    ], dtype=np.float64)

    oct_faces = [
        (0, 1, 2, (99, 102, 241)),   # Indigo
        (0, 2, 3, (139, 92, 246)),   # Violet
        (0, 3, 4, (14, 165, 233)),   # Sky
        (0, 4, 1, (16, 185, 129)),   # Emerald
        (5, 2, 1, (168, 85, 247)),   # Purple
        (5, 3, 2, (56, 189, 248)),   # Cyan
        (5, 4, 3, (79, 70, 229)),    # Deep Indigo
        (5, 1, 4, (52, 211, 153)),   # Mint
    ]

    # Inner wireframe hypercube/icosa core vertices
    s = 0.52
    cube_v = np.array([
        [-s, -s, -s], [s, -s, -s], [s, s, -s], [-s, s, -s],
        [-s, -s, s], [s, -s, s], [s, s, s], [-s, s, s],
    ], dtype=np.float64)
    cube_edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]

    # Pre-render static dark obsidian grid + radial vignette background
    bg = np.full((H, W, 3), (9, 9, 11), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W * 0.5) / (W * 0.5)
    dy = (yy - H * 0.5) / (H * 0.5)
    r2 = dx * dx + dy * dy
    bg[:, :, 0] += np.exp(-r2 * 2.2) * 28.0
    bg[:, :, 1] += np.exp(-r2 * 2.6) * 24.0
    bg[:, :, 2] += np.exp(-r2 * 1.9) * 58.0

    for gx in range(0, W, 32):
        bg[:, gx, :] += 5.0
    for gy in range(0, H, 32):
        bg[gy, :, :] += 5.0
    bg_u8 = np.clip(bg, 0, 255).astype(np.uint8)

    # Orbiting spectrum nodes
    orbit_colors = [
        (99, 102, 241),
        (168, 85, 247),
        (14, 165, 233),
        (16, 185, 129),
        (245, 158, 11),
    ]

    light_dir = np.array([0.45, 0.72, 0.53])
    light_dir /= np.linalg.norm(light_dir)

    frames: list[np.ndarray] = []
    for f in range(n_frames):
        t = (f / n_frames) * 2.0 * math.pi
        canvas = bg_u8.copy()

        # Draw orbital rings in 3D
        for ring_idx, (tilt_x, tilt_z, rad, col) in enumerate([
            (1.12, 0.25, 1.72, (99, 102, 241)),
            (-1.05, -0.35, 1.92, (14, 165, 233)),
        ]):
            ring_pts = []
            for k in range(72):
                a = (k / 72.0) * 2.0 * math.pi
                ring_pts.append([rad * math.cos(a), 0.0, rad * math.sin(a)])
            ring_arr = np.array(ring_pts) @ rot_xyz(tilt_x, t * (1 if ring_idx == 0 else -1), tilt_z).T
            r2d, rz = project(ring_arr, W, H, fov=360.0, dist=4.6)
            for k in range(72):
                k2 = (k + 1) % 72
                depth_alpha = 0.28 if (rz[k] + rz[k2]) * 0.5 > 4.6 else 0.72
                c = tuple(int(v * depth_alpha) for v in col[::-1])  # BGR for cv2
                p1 = (int(round(r2d[k, 0])), int(round(r2d[k, 1])))
                p2 = (int(round(r2d[k2, 0])), int(round(r2d[k2, 1])))
                cv2.line(canvas, p1, p2, c, 1, cv2.LINE_AA)

        # Rotate outer prism & inner cube
        R_outer = rot_xyz(0.32 * math.sin(t), t, 0.18 * math.cos(t))
        R_inner = rot_xyz(-t * 0.5, -t * 2.0, 0.4)
        v_rot = oct_v @ R_outer.T
        v2d, vz = project(v_rot, W, H, fov=360.0, dist=4.6)

        c_rot = cube_v @ R_inner.T
        c2d, _ = project(c_rot, W, H, fov=360.0, dist=4.6)

        # Render translucent back-to-front faces with specular shading
        face_list = []
        for i0, i1, i2, base_rgb in oct_faces:
            p0, p1, p2 = v_rot[i0], v_rot[i1], v_rot[i2]
            normal = np.cross(p1 - p0, p2 - p0)
            norm_len = np.linalg.norm(normal)
            if norm_len < 1e-6:
                continue
            normal /= norm_len
            if normal[2] < 0:
                normal = -normal
            z_avg = (vz[i0] + vz[i1] + vz[i2]) / 3.0
            diff = max(0.22, float(np.dot(normal, light_dir)))
            spec = pow(max(0.0, float(normal[2])), 10) * 0.55
            face_list.append((z_avg, i0, i1, i2, base_rgb, diff, spec))

        face_list.sort(key=lambda item: item[0], reverse=True)

        # Draw inner glowing cube edges first inside translucent prism
        overlay_inner = canvas.copy()
        for a, b in cube_edges:
            p1 = (int(round(c2d[a, 0])), int(round(c2d[a, 1])))
            p2 = (int(round(c2d[b, 0])), int(round(c2d[b, 1])))
            cv2.line(overlay_inner, p1, p2, (245, 212, 165), 2, cv2.LINE_AA)
        canvas = cv2.addWeighted(overlay_inner, 0.65, canvas, 0.35, 0)

        for _, i0, i1, i2, base_rgb, diff, spec in face_list:
            poly = np.array([
                [int(round(v2d[i0, 0])), int(round(v2d[i0, 1]))],
                [int(round(v2d[i1, 0])), int(round(v2d[i1, 1]))],
                [int(round(v2d[i2, 0])), int(round(v2d[i2, 1]))],
            ], dtype=np.int32)
            shaded = np.clip(np.array(base_rgb) * diff + 255.0 * spec, 0, 255).astype(np.uint8)
            bgr = (int(shaded[2]), int(shaded[1]), int(shaded[0]))
            layer = canvas.copy()
            cv2.fillConvexPoly(layer, poly, bgr, cv2.LINE_AA)
            canvas = cv2.addWeighted(layer, 0.38, canvas, 0.62, 0)
            edge_bgr = (min(255, bgr[0] + 65), min(255, bgr[1] + 65), min(255, bgr[2] + 65))
            cv2.polylines(canvas, [poly], True, edge_bgr, 1, cv2.LINE_AA)

        # Draw orbiting chromatic spheres in front
        for idx, col in enumerate(orbit_colors):
            ang = t + (idx / len(orbit_colors)) * 2.0 * math.pi
            pt = np.array([[1.76 * math.cos(ang), 0.38 * math.sin(ang * 2.0), 1.76 * math.sin(ang)]])
            p2d, pz = project(pt, W, H, fov=360.0, dist=4.6)
            cx_i, cy_i = int(round(p2d[0, 0])), int(round(p2d[0, 1]))
            rad_px = 6 if pz[0] < 4.6 else 4
            bgr = (col[2], col[1], col[0])
            cv2.circle(canvas, (cx_i, cy_i), rad_px + 3, tuple(v // 3 for v in bgr), -1, cv2.LINE_AA)
            cv2.circle(canvas, (cx_i, cy_i), rad_px, bgr, -1, cv2.LINE_AA)
            cv2.circle(canvas, (cx_i - 1, cy_i - 1), max(1, rad_px // 3), (255, 255, 255), -1, cv2.LINE_AA)

        # Subtle HUD labels inside frame (using crisp OpenCV monospace)
        cv2.rectangle(canvas, (14, 14), (218, 40), (20, 20, 26), -1)
        cv2.rectangle(canvas, (14, 14), (218, 40), (55, 55, 68), 1)
        cv2.circle(canvas, (28, 27), 4, (129, 185, 16), -1, cv2.LINE_AA)
        cv2.putText(canvas, "3D OKLCH NEURAL PRISM", (40, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (228, 228, 231), 1, cv2.LINE_AA)

        cv2.putText(canvas, "EDGE AI  |  3D  |  APCA-W3", (16, H - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (161, 161, 170), 1, cv2.LINE_AA)
        cv2.rectangle(canvas, (1, 1), (W - 2, H - 2), (39, 39, 42), 1)

        # Convert BGR -> RGB
        frames.append(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))

    out_path = OUT_DIR / "neural-prism-3d.gif"
    write_gif(out_path, frames, delay_cs=5)
    return out_path


def generate_harmonic_wave_gif() -> Path:
    """Render a wide 3D perspective chromatic wave-field banner (840x130)."""
    W, H = 840, 130
    n_frames = 36
    cols = 42
    rows = 12

    palette_stops = [
        (99, 102, 241),   # Indigo
        (139, 92, 246),   # Violet
        (14, 165, 233),   # Sky
        (16, 185, 129),   # Emerald
        (245, 158, 11),   # Amber
    ]

    frames: list[np.ndarray] = []
    for f in range(n_frames):
        phase = (f / n_frames) * 2.0 * math.pi
        canvas = np.full((H, W, 3), (9, 9, 11), dtype=np.uint8)

        # Draw back-to-front perspective wave ribbons
        for r in range(rows - 1, -1, -1):
            depth = r / (rows - 1)  # 0=front, 1=back
            pts = []
            for c in range(cols):
                u = c / (cols - 1)
                x = 28 + u * (W - 56)
                wave = (
                    math.sin(u * 4.5 * math.pi + phase + r * 0.45) * 14.0
                    + math.cos(u * 2.2 * math.pi - phase + r * 0.3) * 7.0
                )
                y = 34 + depth * 64 + wave * (1.0 - depth * 0.45)
                pts.append((int(round(x)), int(round(y)), u))

            for c in range(cols - 1):
                x1, y1, u1 = pts[c]
                x2, y2, _ = pts[c + 1]
                # Interpolate chromatic palette along u
                seg = u1 * (len(palette_stops) - 1)
                i0 = min(len(palette_stops) - 2, int(seg))
                frac = seg - i0
                c0, c1 = palette_stops[i0], palette_stops[i0 + 1]
                rgb = [c0[k] * (1 - frac) + c1[k] * frac for k in range(3)]
                fade = 0.25 + 0.75 * (1.0 - depth)
                bgr = (int(rgb[2] * fade), int(rgb[1] * fade), int(rgb[0] * fade))
                cv2.line(canvas, (x1, y1), (x2, y2), bgr, 2 if r < 4 else 1, cv2.LINE_AA)
                if r % 2 == 0 and c % 3 == 0:
                    cv2.circle(canvas, (x1, y1), 2, (235, 235, 245) if r < 3 else bgr, -1, cv2.LINE_AA)

        cv2.rectangle(canvas, (1, 1), (W - 2, H - 2), (39, 39, 42), 1)
        frames.append(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))

    out_path = OUT_DIR / "harmonic-wave-3d.gif"
    write_gif(out_path, frames, delay_cs=5)
    return out_path


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = generate_neural_prism_gif()
    p2 = generate_harmonic_wave_gif()
    print(f"Generated: {p1} ({p1.stat().st_size} bytes)")
    print(f"Generated: {p2} ({p2.stat().st_size} bytes)")
