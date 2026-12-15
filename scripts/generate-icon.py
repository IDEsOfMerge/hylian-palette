#!/usr/bin/env python3
"""
Programmatically renders the original Hylian Palette extension icon (`icon.png`,
256x256 RGBA, 4x supersampled from 1024x1024) as a 3D-beveled, split faceted
hexagonal geometric crystal prism:
  - Upper half (Hyrule / Light): luminous burnished gold crown & table with
    emerald-teal chromatic flank facets.
  - Lower half (Lorule / Dark): deep faceted obsidian-violet pavilion & table
    with luminous amethyst flank facets and lavender-steel rim highlights so
    the silhouette stays crisp on both Light and Dark IDE sidebars.

100% algorithmic geometry (NumPy + Pillow) — zero game logos, artwork, or
trademarked silhouettes.
Run with: python3 scripts/generate-icon.py
"""

import math
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "icon.png")

SIZE = 1024
FINAL_SIZE = 256


def point_in_convex_poly(xs, ys, poly):
    """Exact half-plane test for a convex polygon (CW or CCW)."""
    n = len(poly)
    # Determine polygon orientation via signed area
    area2 = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    sign = 1.0 if area2 >= 0 else -1.0

    inside = np.ones(xs.shape, dtype=bool)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = (x1 - x0) * (ys - y0) - (y1 - y0) * (xs - x0)
        inside &= (cross * sign) >= -1e-4
    return inside


def point_to_segment_dist(xs, ys, a, b):
    ax, ay = a
    bx, by = b
    vx, vy = bx - ax, by - ay
    seg_len2 = vx * vx + vy * vy
    if seg_len2 < 1e-8:
        return np.hypot(xs - ax, ys - ay)
    t = np.clip(((xs - ax) * vx + (ys - ay) * vy) / seg_len2, 0.0, 1.0)
    px = ax + t * vx
    py = ay + t * vy
    return np.hypot(xs - px, ys - py)


def draw_facet(canvas, xs, ys, poly, c_light, c_dark, noise_field,
               grad_dir=(-0.55, -0.83), grain=0.045, spec_boost=0.0,
               ridge_col=None, ridge_width=6.0, ridge_alpha=0.35):
    """
    Renders a single convex crystal facet with directional metallic/crystalline
    shading, optional diagonal specular sheen, micro-grain, and crisp edge ridges.
    """
    inside = point_in_convex_poly(xs, ys, poly)
    if not np.any(inside):
        return

    ys_idx, xs_idx = np.where(inside)
    y_min, y_max = ys_idx.min(), ys_idx.max() + 1
    x_min, x_max = xs_idx.min(), xs_idx.max() + 1

    sub_x = xs[y_min:y_max, x_min:x_max]
    sub_y = ys[y_min:y_max, x_min:x_max]
    sub_in = inside[y_min:y_max, x_min:x_max]
    sub_noise = noise_field[y_min:y_max, x_min:x_max]

    # Normalize directional projection across the facet vertices
    gx, gy = grad_dir
    gnorm = math.hypot(gx, gy) or 1.0
    gx, gy = gx / gnorm, gy / gnorm
    v_projs = [vx * gx + vy * gy for vx, vy in poly]
    p_min, p_max = min(v_projs), max(v_projs)
    p_span = max(p_max - p_min, 1.0)

    t = np.clip((sub_x * gx + sub_y * gy - p_min) / p_span, 0.0, 1.0)
    # Smooth S-curve for jewel-like depth
    t_smooth = t * t * (3.0 - 2.0 * t)
    t_mix = 0.65 * t + 0.35 * t_smooth

    col_hi = np.array(c_light, dtype=np.float32)
    col_lo = np.array(c_dark, dtype=np.float32)
    rgb = col_lo * (1.0 - t_mix[..., None]) + col_hi * t_mix[..., None]

    # Subtle diagonal specular gleam band
    if spec_boost > 0.0:
        band = np.exp(-((t - 0.72) / 0.14) ** 2) * spec_boost
        rgb = rgb + band[..., None] * (1.0 - rgb * 0.45)

    # Tactile metallic/crystal micro-grain
    rgb = rgb + (sub_noise[..., None] - 0.5) * grain

    # Crisp edge facet bevel ridge along polygon boundary
    if ridge_col is not None:
        n = len(poly)
        min_d = np.full(sub_x.shape, 1e9, dtype=np.float32)
        for i in range(n):
            d = point_to_segment_dist(sub_x, sub_y, poly[i], poly[(i + 1) % n])
            min_d = np.minimum(min_d, d)
        edge_f = np.exp(-((min_d / ridge_width) ** 2)) * ridge_alpha
        rc = np.array(ridge_col, dtype=np.float32)
        rgb = rgb * (1.0 - edge_f[..., None]) + rc * edge_f[..., None]

    rgb = np.clip(rgb, 0.0, 1.0)
    target = canvas[y_min:y_max, x_min:x_max]
    target[sub_in, :3] = rgb[sub_in]
    target[sub_in, 3] = 1.0


def stroke_segment(canvas, xs, ys, a, b, color, width=5.0, alpha=0.85, clip_mask=None):
    """Anti-aliased glowing/crisp facet ridge line between two points."""
    x_min = max(0, int(min(a[0], b[0]) - width * 3))
    x_max = min(SIZE, int(max(a[0], b[0]) + width * 3) + 1)
    y_min = max(0, int(min(a[1], b[1]) - width * 3))
    y_max = min(SIZE, int(max(a[1], b[1]) + width * 3) + 1)
    if x_min >= x_max or y_min >= y_max:
        return

    sub_x = xs[y_min:y_max, x_min:x_max]
    sub_y = ys[y_min:y_max, x_min:x_max]
    d = point_to_segment_dist(sub_x, sub_y, a, b)
    w = np.clip(1.0 - (d / width) ** 1.7, 0.0, 1.0) * alpha
    if clip_mask is not None:
        w = np.where(clip_mask[y_min:y_max, x_min:x_max], w, 0.0)

    target = canvas[y_min:y_max, x_min:x_max]
    col = np.array(color, dtype=np.float32)
    # Composite onto already-opaque crystal pixels
    eff_a = w * target[..., 3]
    target[..., :3] = np.clip(
        target[..., :3] * (1.0 - eff_a[..., None]) + col * eff_a[..., None],
        0.0,
        1.0,
    )


def build_icon():
    cx = SIZE / 2.0
    cy = SIZE / 2.0

    # Elongated hexagonal crystal prism split across horizontal equator.
    # Total height = 936px (44px margin), width = 584px (sleek jewel presence).
    half_h = 468.0
    half_w = 292.0
    sh_y = 212.0       # vertical distance from equator to outer shoulders
    seam_gap = 12.0    # crisp horizon gap between Hyrule & Lorule halves

    # Inner crown/pavilion table proportions
    tbl_h = 268.0
    tbl_w = 156.0
    tbl_sh_y = 122.0

    y_top_eq = cy - seam_gap * 0.5
    y_bot_eq = cy + seam_gap * 0.5

    # Upper crystal vertices (Hyrule — sunlit gold & emerald)
    T   = (cx, cy - half_h)
    UL  = (cx - half_w, cy - sh_y)
    ML  = (cx - half_w, y_top_eq)
    MR  = (cx + half_w, y_top_eq)
    UR  = (cx + half_w, cy - sh_y)

    tT  = (cx, cy - tbl_h)
    tUL = (cx - tbl_w, cy - tbl_sh_y)
    tML = (cx - tbl_w, y_top_eq)
    tMC = (cx, y_top_eq)
    tMR = (cx + tbl_w, y_top_eq)
    tUR = (cx + tbl_w, cy - tbl_sh_y)

    # Lower crystal vertices (Lorule — twilight obsidian & royal violet)
    B    = (cx, cy + half_h)
    LL   = (cx - half_w, cy + sh_y)
    MLb  = (cx - half_w, y_bot_eq)
    MRb  = (cx + half_w, y_bot_eq)
    LR   = (cx + half_w, cy + sh_y)

    tB   = (cx, cy + tbl_h)
    tLL  = (cx - tbl_w, cy + tbl_sh_y)
    tMLb = (cx - tbl_w, y_bot_eq)
    tMCb = (cx, y_bot_eq)
    tMRb = (cx + tbl_w, y_bot_eq)
    tLR  = (cx + tbl_w, cy + tbl_sh_y)

    # Subtle deterministic metallic/crystal micro-grain
    rng = np.random.default_rng(1986)
    coarse = rng.random((SIZE // 4, SIZE // 4), dtype=np.float32)
    fine = rng.random((SIZE, SIZE), dtype=np.float32)
    coarse_up = np.array(
        Image.fromarray((coarse * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    noise = coarse_up * 0.65 + fine * 0.35

    ys, xs = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    canvas = np.zeros((SIZE, SIZE, 4), dtype=np.float32)

    # --- Upper Half: Hyrule (Sunlit Gold + Emerald Chromatic Flanks) ---
    # 1. Top-left crown bevel (radiant sunlit gold)
    draw_facet(
        canvas, xs, ys, [T, UL, tUL, tT],
        c_light=(1.00, 0.92, 0.56), c_dark=(0.94, 0.72, 0.14),
        noise_field=noise, grad_dir=(-0.45, -0.89), grain=0.04, spec_boost=0.14,
        ridge_col=(1.00, 0.96, 0.76), ridge_width=6.5, ridge_alpha=0.25,
    )
    # 2. Top-right crown bevel (warm burnished gold)
    draw_facet(
        canvas, xs, ys, [T, tT, tUR, UR],
        c_light=(0.92, 0.69, 0.13), c_dark=(0.64, 0.39, 0.04),
        noise_field=noise, grad_dir=(-0.60, -0.80), grain=0.045, spec_boost=0.08,
        ridge_col=(0.42, 0.24, 0.03), ridge_width=6.0, ridge_alpha=0.22,
    )
    # 3. Left emerald chromatic flank bevel (Kokiri / Hyrule Field emerald glint)
    draw_facet(
        canvas, xs, ys, [UL, ML, tML, tUL],
        c_light=(0.34, 0.88, 0.62), c_dark=(0.06, 0.56, 0.38),
        noise_field=noise, grad_dir=(-0.30, -0.95), grain=0.04, spec_boost=0.18,
        ridge_col=(0.74, 0.98, 0.85), ridge_width=6.5, ridge_alpha=0.28,
    )
    # 4. Right emerald chromatic flank bevel (deep forest emerald shadow)
    draw_facet(
        canvas, xs, ys, [UR, tUR, tMR, MR],
        c_light=(0.10, 0.60, 0.43), c_dark=(0.03, 0.31, 0.22),
        noise_field=noise, grad_dir=(-0.45, -0.89), grain=0.045, spec_boost=0.07,
        ridge_col=(0.02, 0.20, 0.15), ridge_width=6.0, ridge_alpha=0.25,
    )
    # 5. Inner crown table — left lit gold plane
    draw_facet(
        canvas, xs, ys, [tT, tUL, tML, tMC],
        c_light=(1.00, 0.87, 0.40), c_dark=(0.86, 0.61, 0.09),
        noise_field=noise, grad_dir=(-0.65, -0.76), grain=0.04, spec_boost=0.18,
        ridge_col=(1.00, 0.95, 0.72), ridge_width=5.5, ridge_alpha=0.20,
    )
    # 6. Inner crown table — right shaded burnished gold plane
    draw_facet(
        canvas, xs, ys, [tT, tMC, tMR, tUR],
        c_light=(0.84, 0.58, 0.09), c_dark=(0.56, 0.33, 0.03),
        noise_field=noise, grad_dir=(-0.55, -0.83), grain=0.045, spec_boost=0.08,
        ridge_col=(0.42, 0.24, 0.03), ridge_width=5.5, ridge_alpha=0.18,
    )

    # --- Lower Half: Lorule (Obsidian Core + Amethyst Violet Flanks) ---
    # 7. Left amethyst-violet chromatic flank bevel
    draw_facet(
        canvas, xs, ys, [MLb, LL, tLL, tMLb],
        c_light=(0.68, 0.58, 0.98), c_dark=(0.36, 0.25, 0.72),
        noise_field=noise, grad_dir=(-0.40, -0.92), grain=0.045, spec_boost=0.22,
        ridge_col=(0.84, 0.78, 1.00), ridge_width=7.0, ridge_alpha=0.30,
    )
    # 8. Right deep twilight-violet flank bevel
    draw_facet(
        canvas, xs, ys, [MRb, tMRb, tLR, LR],
        c_light=(0.34, 0.24, 0.64), c_dark=(0.15, 0.10, 0.34),
        noise_field=noise, grad_dir=(-0.40, -0.92), grain=0.05, spec_boost=0.08,
        ridge_col=(0.10, 0.07, 0.22), ridge_width=6.0, ridge_alpha=0.28,
    )
    # 9. Bottom-left pavilion bevel (lavender-slate sheen)
    draw_facet(
        canvas, xs, ys, [LL, B, tB, tLL],
        c_light=(0.50, 0.42, 0.78), c_dark=(0.22, 0.17, 0.42),
        noise_field=noise, grad_dir=(-0.65, -0.76), grain=0.05, spec_boost=0.14,
        ridge_col=(0.74, 0.68, 0.94), ridge_width=7.0, ridge_alpha=0.26,
    )
    # 10. Bottom-right pavilion bevel (deep Lorule basalt)
    draw_facet(
        canvas, xs, ys, [LR, tLR, tB, B],
        c_light=(0.22, 0.17, 0.36), c_dark=(0.08, 0.06, 0.16),
        noise_field=noise, grad_dir=(-0.60, -0.80), grain=0.05, spec_boost=0.05,
        ridge_col=(0.05, 0.04, 0.10), ridge_width=6.0, ridge_alpha=0.25,
    )
    # 11. Inner pavilion table — left lit obsidian-violet plane
    draw_facet(
        canvas, xs, ys, [tMCb, tMLb, tLL, tB],
        c_light=(0.30, 0.24, 0.48), c_dark=(0.15, 0.11, 0.28),
        noise_field=noise, grad_dir=(-0.65, -0.76), grain=0.05, spec_boost=0.16,
        ridge_col=(0.64, 0.56, 0.88), ridge_width=5.5, ridge_alpha=0.22,
    )
    # 12. Inner pavilion table — right deep obsidian plane
    draw_facet(
        canvas, xs, ys, [tMCb, tB, tLR, tMRb],
        c_light=(0.18, 0.14, 0.30), c_dark=(0.08, 0.06, 0.16),
        noise_field=noise, grad_dir=(-0.55, -0.83), grain=0.05, spec_boost=0.06,
        ridge_col=(0.42, 0.36, 0.62), ridge_width=5.5, ridge_alpha=0.16,
    )

    # Crisp specular ridge lines along inner facet edges & outer rim
    top_mask = point_in_convex_poly(xs, ys, [T, UL, ML, MR, UR])
    bot_mask = point_in_convex_poly(xs, ys, [MLb, LL, B, LR, MRb])

    # Upper specular inner ridges
    for a, b, col, w, al in [
        (T, tT, (1.00, 0.98, 0.84), 5.0, 0.80),
        (UL, tUL, (0.94, 0.98, 0.86), 4.5, 0.65),
        (UR, tUR, (0.76, 0.58, 0.22), 4.0, 0.45),
        (tT, tUL, (1.00, 0.98, 0.82), 5.0, 0.75),
        (tT, tUR, (1.00, 0.90, 0.58), 4.2, 0.55),
        (tUL, tML, (0.86, 1.00, 0.88), 4.5, 0.65),
        (tUR, tMR, (0.36, 0.72, 0.54), 4.0, 0.45),
        (tT, tMC, (1.00, 0.94, 0.66), 4.2, 0.55),
        # Outer rim crisp definition
        (T, UL, (1.00, 0.98, 0.84), 6.0, 0.80),
        (UL, ML, (0.64, 1.00, 0.82), 6.0, 0.72),
        (T, UR, (0.56, 0.34, 0.04), 5.5, 0.65),
        (UR, MR, (0.05, 0.30, 0.22), 5.5, 0.65),
        (ML, MR, (1.00, 0.93, 0.68), 5.5, 0.72),
    ]:
        stroke_segment(canvas, xs, ys, a, b, col, width=w, alpha=al, clip_mask=top_mask)

    # Lower specular inner ridges & lavender-steel outer rim (crisp on dark sidebars!)
    for a, b, col, w, al in [
        (B, tB, (0.76, 0.70, 0.96), 4.5, 0.65),
        (LL, tLL, (0.80, 0.74, 1.00), 4.5, 0.60),
        (LR, tLR, (0.48, 0.40, 0.72), 4.0, 0.45),
        (tB, tLL, (0.74, 0.66, 0.96), 4.5, 0.60),
        (tB, tLR, (0.48, 0.40, 0.72), 4.0, 0.45),
        (tLL, tMLb, (0.82, 0.76, 1.00), 4.5, 0.60),
        (tLR, tMRb, (0.46, 0.38, 0.70), 4.0, 0.45),
        (tMCb, tB, (0.64, 0.56, 0.88), 4.0, 0.48),
        # Outer rim crisp definition (lavender-steel sheen keeps Lorule crisp on dark UI)
        (MLb, LL, (0.86, 0.80, 1.00), 6.5, 0.80),
        (LL, B, (0.72, 0.66, 0.94), 6.0, 0.70),
        (MRb, LR, (0.54, 0.46, 0.80), 5.5, 0.65),
        (LR, B, (0.44, 0.38, 0.68), 5.5, 0.60),
        (MLb, MRb, (0.78, 0.72, 0.98), 5.5, 0.72),
    ]:
        stroke_segment(canvas, xs, ys, a, b, col, width=w, alpha=al, clip_mask=bot_mask)

    fg_img = Image.fromarray((np.clip(canvas, 0.0, 1.0) * 255).astype(np.uint8), mode="RGBA")

    # Subtle ambient contact shadow for clean separation on bright light surfaces
    alpha = fg_img.split()[3]
    shadow_alpha = alpha.filter(ImageFilter.GaussianBlur(radius=14))
    shadow_arr = np.array(shadow_alpha, dtype=np.float32) * 0.28
    shadow_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    shadow_rgba[..., 0] = 12
    shadow_rgba[..., 1] = 10
    shadow_rgba[..., 2] = 22
    shadow_rgba[..., 3] = np.clip(shadow_arr, 0, 255).astype(np.uint8)
    shadow_img = Image.fromarray(shadow_rgba, mode="RGBA")

    composed = Image.alpha_composite(shadow_img, fg_img)
    final = composed.resize((FINAL_SIZE, FINAL_SIZE), Image.Resampling.LANCZOS)
    final.save(OUT_PATH, optimize=True)
    print(f"Generated {OUT_PATH} ({FINAL_SIZE}x{FINAL_SIZE}, {os.path.getsize(OUT_PATH)} bytes)")


if __name__ == "__main__":
    build_icon()
