"""Genera el diagrama del mástil (SVG) y la tablatura corta de un acorde."""
from xml.sax.saxutils import escape

STRING_NAMES = ["E", "A", "D", "G", "B", "e"]
INK = "#222222"
PAPER = "#ffffff"
GREY = "#888888"


def chord_tab(frets):
    """[-1,3,2,0,1,0] -> 'x32010' (con guiones si algún traste pasa de 9)."""
    sep = "-" if any(f > 9 for f in frets) else ""
    return sep.join("x" if f < 0 else str(f) for f in frets)


def base_fret(frets, num_frets=5):
    """Traste inicial que muestra el diagrama (1 si el acorde cabe en 5 trastes)."""
    played = [f for f in frets if f > 0]
    if played and max(played) > num_frets:
        return min(played)
    return 1


def render_svg(name, frets, fingers=None, num_frets=5):
    fingers = list(fingers) if fingers else [0] * 6
    base = base_fret(frets, num_frets)

    left, top, gx, gy = 34, 62, 24, 28
    grid_w, grid_h = gx * 5, gy * num_frets
    width = left * 2 + grid_w
    height = top + grid_h + 30

    def sx(i):
        return left + i * gx

    def row_y(row):  # centro de la casilla `row` (1 = primera visible)
        return top + (row - 0.5) * gy

    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="Acorde {escape(name)}">',
        f'<rect width="{width}" height="{height}" rx="10" fill="{PAPER}"/>',
        f'<text x="{width / 2}" y="28" text-anchor="middle" font-family="sans-serif" '
        f'font-size="20" font-weight="bold" fill="{INK}">{escape(name)}</text>',
    ]

    # Cejilla (barré): mismo dedo en 2+ cuerdas sobre el mismo traste
    for finger in {f for f in fingers if f > 0}:
        idx = [i for i in range(6) if fingers[i] == finger and frets[i] > 0]
        if len(idx) >= 2 and len({frets[i] for i in idx}) == 1:
            row = frets[idx[0]] - base + 1
            if 1 <= row <= num_frets:
                x1, x2 = sx(min(idx)), sx(max(idx))
                p.append(
                    f'<rect x="{x1 - 9}" y="{row_y(row) - 9}" width="{x2 - x1 + 18}" '
                    f'height="18" rx="9" fill="{INK}"/>'
                )

    # Cejuela (nudo) o número de traste inicial
    if base == 1:
        p.append(f'<rect x="{left}" y="{top - 3}" width="{grid_w}" height="5" fill="{INK}"/>')
    else:
        p.append(
            f'<text x="{left + grid_w + 6}" y="{row_y(1) + 4}" font-family="sans-serif" '
            f'font-size="12" fill="{INK}">{base}fr</text>'
        )

    # Trastes y cuerdas
    for r in range(num_frets + 1):
        y = top + r * gy
        p.append(f'<line x1="{left}" y1="{y}" x2="{left + grid_w}" y2="{y}" stroke="{INK}" stroke-width="1.2"/>')
    for i in range(6):
        p.append(f'<line x1="{sx(i)}" y1="{top}" x2="{sx(i)}" y2="{top + grid_h}" stroke="{INK}" stroke-width="1.2"/>')
        p.append(
            f'<text x="{sx(i)}" y="{top + grid_h + 20}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="11" fill="{GREY}">{STRING_NAMES[i]}</text>'
        )

    # Marcas: muda (x), al aire (o) o dedo
    for i, fret in enumerate(frets):
        x = sx(i)
        if fret < 0:
            p.append(f'<line x1="{x - 5}" y1="{top - 19}" x2="{x + 5}" y2="{top - 9}" stroke="{INK}" stroke-width="1.8"/>')
            p.append(f'<line x1="{x + 5}" y1="{top - 19}" x2="{x - 5}" y2="{top - 9}" stroke="{INK}" stroke-width="1.8"/>')
        elif fret == 0:
            p.append(f'<circle cx="{x}" cy="{top - 14}" r="5" fill="none" stroke="{INK}" stroke-width="1.8"/>')
        else:
            row = fret - base + 1
            if 1 <= row <= num_frets:
                cy = row_y(row)
                p.append(f'<circle cx="{x}" cy="{cy}" r="9" fill="{INK}"/>')
                if fingers[i] > 0:
                    p.append(
                        f'<text x="{x}" y="{cy + 4}" text-anchor="middle" font-family="sans-serif" '
                        f'font-size="11" font-weight="bold" fill="{PAPER}">{fingers[i]}</text>'
                    )

    p.append("</svg>")
    return "".join(p)
