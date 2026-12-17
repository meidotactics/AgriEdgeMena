"""Inline SVG icons (no icon-font / CDN dependency)."""
_svg = lambda body, size=24, extra="": (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
                                         f'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                                         f'stroke-linejoin="round" {extra}>{body}</svg>')


def eco(size=24):
    return _svg('<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/>'
                '<path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>', size)


def camera(size=44):
    return _svg('<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"/>'
                '<circle cx="12" cy="13" r="3.5"/><path d="M19 3v3M17.5 4.5h3"/>', size)


def check(size=16):
    return _svg('<path d="M20 6 9 17l-5-5"/>', size, 'stroke-width="3"')
