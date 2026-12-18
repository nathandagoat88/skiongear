"""Original SVG artwork for the site (no third-party images, no licensing needed)."""

# 64x64 line icons, drawn with currentColor
_I = {
    "jacket": '<path d="M24 8l-12 6-6 20 8 3 2-8v29h28V29l2 8 8-3-6-20-12-6"/><path d="M24 8c2 4 14 4 16 0"/><path d="M32 12v45"/><path d="M22 40h6M36 40h6"/>',
    "pants": '<path d="M16 8h32l4 50H38L32 26l-6 32H12z"/><path d="M16 16h32"/><path d="M14 50h12M38 50h12"/>',
    "glove": '<path d="M18 58V30c0-3-6-8-4-11s7 1 8 4V12a3 3 0 016 0v12V9a3 3 0 016 0v15V11a3 3 0 016 0v14-8a3 3 0 016 0v23c0 9-4 18-10 18z"/><path d="M18 50h28"/>',
    "goggles": '<path d="M8 26c0-5 4-8 10-8h28c6 0 10 3 10 8v8c0 6-4 10-10 10h-6l-5-5h-6l-5 5h-6C12 44 8 40 8 34z"/><path d="M4 30h4M56 30h4"/><path d="M16 26l6-4M38 26l6-4"/>',
    "helmet": '<path d="M8 40c0-16 11-28 26-28 13 0 22 10 22 24v6H30l-4 8H12c-2-3-4-6-4-10z"/><path d="M30 42h26"/><path d="M24 14c4 6 6 14 6 28"/><circle cx="18" cy="34" r="2"/>',
    "layers": '<path d="M22 8l-14 8 4 12 6-3v31h28V25l6 3 4-12-14-8"/><path d="M22 8c0 6 20 6 20 0"/><path d="M18 34h28M18 42h28M18 50h28"/>',
    "ruler": '<rect x="6" y="22" width="52" height="20" rx="3" transform="rotate(-20 32 32)"/><path d="M15 33l-2-6M22 31l-3-9M29 28l-2-6M36 26l-3-9M43 23l-2-6M50 21l-3-9"/>',
    "checklist": '<rect x="12" y="8" width="40" height="50" rx="4"/><path d="M24 8v-2h16v2"/><path d="M20 24l3 3 6-6M20 36l3 3 6-6M20 48l3 3 6-6"/><path d="M34 25h10M34 37h10M34 49h10"/>',
    "mountain": '<path d="M4 54l18-30 10 14 8-12 20 28z"/><path d="M16 34l6-10 6 8-4 2-3-3z"/><path d="M36 32l4-6 6 8-4 1z"/>',
    "coins": '<ellipse cx="26" cy="18" rx="16" ry="6"/><path d="M10 18v10c0 3 7 6 16 6s16-3 16-6V18"/><path d="M10 28v10c0 3 7 6 16 6"/><ellipse cx="40" cy="42" rx="16" ry="6"/><path d="M24 42v8c0 3 7 6 16 6s16-3 16-6v-8"/>',
    "skis": '<path d="M14 6l26 50M24 6l26 50"/><path d="M12 8c0-3 4-3 4 0M22 8c0-3 4-3 4 0"/><path d="M20 26l8-4M24 34l8-4"/><path d="M46 8l-8 48"/><circle cx="45" cy="16" r="3"/>',
    "snowflake": '<path d="M32 6v52M9.5 19l45 26M9.5 45l45-26"/><path d="M26 10l6 6 6-6M26 54l6-6 6 6M10 27l8-2-2-8M54 37l-8 2 2 8M10 37l8 2-2 8M54 27l-8-2 2-8"/>',
    "socks": '<path d="M20 6h18v28l10 10c4 4 4 10 0 13s-9 2-12-1L22 42c-2-2-2-4-2-7z"/><path d="M20 14h18"/>',
    "balaclava": '<path d="M32 6c12 0 20 9 20 22v30H12V28c0-13 8-22 20-22z"/><ellipse cx="32" cy="28" rx="11" ry="8"/><path d="M12 44h40M12 51h40"/>',
    "instagram": '<rect x="8" y="8" width="48" height="48" rx="14"/><circle cx="32" cy="32" r="11"/><circle cx="46" cy="18" r="2.5"/>',
    "box": '<path d="M8 20l24-12 24 12v26L32 58 8 46z"/><path d="M8 20l24 12 24-12M32 32v26"/><path d="M20 14l24 12"/>',
}


def icon(name, size=48, cls="icon"):
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 64 64" fill="none" '
            f'stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true">{_I[name]}</svg>')


# Colour themes for banners: (sky top, sky bottom, far range, near range)
THEMES = {
    "dawn": ("#ffd9c2", "#f6a6a1", "#b48aa8", "#6d5a8a"),
    "day": ("#7cc4f0", "#d8f0ff", "#8fb3d1", "#3f6f99"),
    "dusk": ("#2b3a67", "#e08b72", "#5a4f7c", "#2a2f4f"),
    "night": ("#0b1630", "#2d4a7a", "#294270", "#14254a"),
    "mint": ("#9ee6d6", "#eafff8", "#7fb8b0", "#2f6f73"),
    "gold": ("#ffcf6e", "#fff1cf", "#d59a5d", "#8a5a3c"),
}


def scene(theme="day", height=260, skier=True, trees=True, snow=True, sun=True, uid="s"):
    """Wide mountain landscape SVG used as a banner background."""
    top, bottom, far, near = THEMES[theme]
    dark = theme in ("night", "dusk")
    sunc = "#fff7d6" if dark else "#fff3b0"
    parts = [
        f'<svg class="scene" viewBox="0 0 1200 {height}" preserveAspectRatio="xMidYMax slice" aria-hidden="true">',
        f'<defs><linearGradient id="sky{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>'
        f'<linearGradient id="snowg{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/>'
        f'<stop offset="1" stop-color="#e3eef7"/></linearGradient></defs>',
        f'<rect width="1200" height="{height}" fill="url(#sky{uid})"/>',
    ]
    if sun:
        parts.append(f'<circle cx="930" cy="{height*0.32:.0f}" r="{height*0.13:.0f}" fill="{sunc}" opacity=".9"/>')
    if dark:
        for x, y in [(120, 30), (260, 60), (420, 25), (610, 50), (760, 20), (1080, 45), (980, 80), (330, 95)]:
            parts.append(f'<circle cx="{x}" cy="{y * height / 260:.0f}" r="1.6" fill="#fff" opacity=".8"/>')
    h = height
    # far range
    parts.append(
        f'<path d="M0 {h*.62:.0f} L140 {h*.34:.0f} L230 {h*.5:.0f} L360 {h*.22:.0f} L470 {h*.46:.0f} '
        f'L590 {h*.3:.0f} L700 {h*.5:.0f} L840 {h*.18:.0f} L960 {h*.44:.0f} L1080 {h*.3:.0f} L1200 {h*.48:.0f} '
        f'L1200 {h} L0 {h}z" fill="{far}" opacity=".75"/>')
    # snow caps on far range
    parts.append(
        f'<path d="M360 {h*.22:.0f} L330 {h*.3:.0f} L352 {h*.28:.0f} L368 {h*.32:.0f} L392 {h*.28:.0f}z '
        f'M840 {h*.18:.0f} L806 {h*.27:.0f} L830 {h*.25:.0f} L848 {h*.29:.0f} L874 {h*.26:.0f}z '
        f'M140 {h*.34:.0f} L116 {h*.41:.0f} L136 {h*.39:.0f} L150 {h*.42:.0f} L166 {h*.39:.0f}z" fill="#fff" opacity=".9"/>')
    # near range
    parts.append(
        f'<path d="M0 {h*.78:.0f} L180 {h*.48:.0f} L300 {h*.66:.0f} L470 {h*.4:.0f} L640 {h*.7:.0f} '
        f'L780 {h*.52:.0f} L920 {h*.72:.0f} L1060 {h*.5:.0f} L1200 {h*.7:.0f} L1200 {h} L0 {h}z" fill="{near}"/>')
    parts.append(
        f'<path d="M470 {h*.4:.0f} L425 {h*.5:.0f} L452 {h*.48:.0f} L470 {h*.53:.0f} L492 {h*.48:.0f} L518 {h*.5:.0f}z '
        f'M1060 {h*.5:.0f} L1022 {h*.58:.0f} L1046 {h*.56:.0f} L1062 {h*.6:.0f} L1084 {h*.56:.0f}z '
        f'M180 {h*.48:.0f} L150 {h*.56:.0f} L172 {h*.54:.0f} L186 {h*.57:.0f} L206 {h*.55:.0f}z" fill="#fff"/>')
    # snowy foreground slope
    parts.append(
        f'<path d="M0 {h*.86:.0f} C300 {h*.74:.0f} 600 {h*.92:.0f} 900 {h*.8:.0f} C1020 {h*.76:.0f} 1120 {h*.8:.0f} 1200 {h*.78:.0f} '
        f'L1200 {h} L0 {h}z" fill="url(#snowg{uid})"/>')
    if trees:
        for x, s in [(60, 1.0), (95, .8), (1110, 1.1), (1150, .85), (1080, .7), (640, .6), (670, .75)]:
            base = h * .9 if x < 200 or x > 1000 else h * .86
            tw, th = 18 * s, 46 * s
            parts.append(
                f'<path d="M{x} {base - th:.0f} L{x - tw:.0f} {base:.0f} L{x + tw:.0f} {base:.0f}z" fill="#24453f" opacity=".9"/>'
                f'<path d="M{x} {base - th:.0f} L{x - tw*.45:.0f} {base - th*.5:.0f} L{x + tw*.45:.0f} {base - th*.5:.0f}z" fill="#fff" opacity=".85"/>')
    if skier:
        # little skier carving down the slope with a trail
        sx, sy = 760, h * .83
        parts.append(
            f'<path d="M560 {h*.95:.0f} C620 {h*.86:.0f} 680 {h*.92:.0f} {sx-10} {sy+8:.0f}" stroke="#c8dbeb" stroke-width="3" fill="none" stroke-dasharray="2 6"/>'
            f'<g transform="translate({sx} {sy:.0f}) rotate(-12)">'
            f'<path d="M-22 10 L22 4" stroke="#0f2233" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M-4 8 L0 -8 L8 -16" stroke="#e8563a" stroke-width="7" stroke-linecap="round" fill="none"/>'
            f'<path d="M0 -8 L-10 -2 M8 -16 L18 -10" stroke="#e8563a" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M-4 8 L6 2" stroke="#1663a6" stroke-width="6" stroke-linecap="round"/>'
            f'<circle cx="11" cy="-23" r="5.5" fill="#0f2233"/>'
            f'<path d="M-10 -2 L-20 12 M18 -10 L24 6" stroke="#0f2233" stroke-width="1.6"/>'
            f'</g>')
    parts.append("</svg>")
    return "".join(parts)


SNOW_LAYER = '<div class="snowfall" aria-hidden="true">' + "".join(
    f'<i style="left:{(i * 37) % 100}%;animation-delay:-{(i * 1.7) % 9:.1f}s;animation-duration:{7 + (i % 5)}s;'
    f'width:{3 + i % 4}px;height:{3 + i % 4}px;opacity:{.5 + (i % 5) / 10:.1f}"></i>'
    for i in range(40)) + "</div>"
