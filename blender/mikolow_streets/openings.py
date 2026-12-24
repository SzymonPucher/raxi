"""Walls with real openings, for the few houses that are modelled closely.

houses.py lays pictures of windows onto a wall. Here the wall is cut open instead: every window stands back in its
reveal and has a frame, sashes, a sill and glass that mirrors the sky.

    front = Pierced(h.m, w, 'Plaster:f2f3f4')
    front.window(0.8, 0.7, 3.0, 2.1, lights=[(0.5, BLIND), (1.0, CURTAIN)])
    front.build(low, top)

All measures are metres: along the wall from its left end as seen from outside, and heights of the game's world.
"""
from houses import look
from mesh import scale

# What can be seen through a pane, as (share of its width up to which it goes, colour).
DARK = ((1.0, '222a31'),)
DEEP = ((1.0, '171d22'),)
BLIND = ((1.0, '56636d'),)
CURTAIN_RIGHT = ((0.66, '252d34'), (0.72, '8d969b'), (0.80, 'b0b5b6'), (0.86, '949ca0'), (0.93, 'b6babb'), (1.0, '989fa2'))
CURTAIN_LEFT = ((0.07, '989fa2'), (0.14, 'b6babb'), (0.20, '949ca0'), (0.28, 'b0b5b6'), (0.34, '8d969b'), (1.0, '252d34'))
NET = ((0.12, '8f979a'), (0.25, 'a0a6a7'), (0.38, '8a9396'), (0.52, 'a3a8a9'), (0.64, '8e9699'), (0.78, 'a1a7a8'), (0.90, '8b9396'), (1.0, '9da3a5'))


class Pierced:
    """One wall with holes in it."""

    def __init__(self, m, w, text, deep=0.16, frame='4a2f26', sill='2c2727', sash=None, jamb=None):
        """`text` is the look of the wall, `jamb` that of the inner sides of its openings if it differs, `deep` how far the windows
        stand back, `sill` None for windows without one."""
        self.m, self.w, self.text, self.deep, self.frame, self.sill, self.jamb = m, w, text, deep, frame, sill, jamb or text
        self.sash = sash or scale(frame, 1.16)
        self.holes, self.jobs = [], []

    def hole(self, s0, y0, s1, y1, deep=None, floor=True):
        """An opening with its reveals. `floor` False leaves out the lower one."""
        self.holes.append((s0, y0, s1, y1, self.deep if deep is None else deep, floor))

    def window(self, s0, y0, s1, y1, lights=((1.0, DARK),), **more):
        """A window. `lights` are its panes from left to right: (share of the width where one ends, what is behind it)."""
        self.hole(s0, y0, s1, y1, floor=False)
        self.jobs.append(lambda: self._window(s0, y0, s1, y1, lights, **more))

    def build(self, low, top, start=0.0, end=None, dark=0.9, skip=()):
        """The wall itself, from `low` to `top`. `skip` are further rectangles that stay open: a door that is modelled by hand."""
        m, w = self.m, self.w
        end = w.length if end is None else end
        m.paint(*look(self.text))
        open_ = [h[:4] for h in self.holes] + list(skip)
        across = sorted({start, end, *(s for h in open_ for s in (h[0], h[2]) if start < s < end)})
        up = sorted({low, top, *(y for h in open_ for y in (h[1], h[3]) if low < y < top)})

        def shade(y):          # a little darker at the foot
            return dark + (1 - dark) * min(1.0, (y - low) / 2.2)
        for s0, s1 in zip(across, across[1:]):
            for y0, y1 in zip(up, up[1:]):
                s, y = (s0 + s1) / 2, (y0 + y1) / 2
                if not any(a < s < b and c < y < d for a, c, b, d in open_):
                    w.plate(m, s0, y0, s1, y1, 0, [shade(y0), shade(y0), shade(y1), shade(y1)])
        m.paint(*look(self.jamb))
        for s0, y0, s1, y1, deep, floor in self.holes:
            self.reveal(s0, y0, s1, y1, deep, floor)
        for job in self.jobs:
            job()

    def reveal(self, s0, y0, s1, y1, deep, floor=True, front=0.0, shades=(0.97, 0.86, 0.8, 0.9)):
        """The inner sides of an opening: left, right, top and, if wanted, bottom, each with a shade of its own."""
        m, p, w = self.m, self.w.at, self.w
        m.towards([p(s0, y0, front), p(s0, y0, -deep), p(s0, y1, -deep), p(s0, y1, front)], (w.rx, 0, w.rz), None, [shades[0]] * 4)
        m.towards([p(s1, y0, front), p(s1, y0, -deep), p(s1, y1, -deep), p(s1, y1, front)], (-w.rx, 0, -w.rz), None, [shades[1]] * 4)
        m.towards([p(s0, y1, front), p(s1, y1, front), p(s1, y1, -deep), p(s0, y1, -deep)], (0, -1, 0), None, [shades[2]] * 4, (w.nx, 0, w.nz))          # the lawns would tinge it green
        if floor:
            m.towards([p(s0, y0, front), p(s1, y0, front), p(s1, y0, -deep), p(s0, y0, -deep)], (0, 1, 0), None, [shades[3]] * 4)

    # -- windows ------------------------------------------------------------------------------------

    def _window(self, s0, y0, s1, y1, lights, frame=0.06, sash=0.062, sill=True, blinds=()):
        """`blinds` hang behind some of the panes: (number of the pane, how much of it they cover, colour)."""
        m, w, deep = self.m, self.w, self.deep
        out = -deep
        if self.sill and sill:
            m.paint('Plain', self.sill)
            w.block(m, s0 - 0.06, y0 - 0.035, s1 + 0.06, y0 + 0.012, 0.0, 0.05, 'b')
            m.towards([w.at(s0, y0 + 0.012, 0.0), w.at(s1, y0 + 0.012, 0.0), w.at(s1, y0 + 0.03, out), w.at(s0, y0 + 0.03, out)], (0, 1, 0))
        ends = [0.0, *(share for share, _ in lights)]
        self.ring(s0, y0, s1, y1, frame, out, 0.02, self.frame)
        inner = s0 + frame, s1 - frame
        wide = inner[1] - inner[0]
        for k, (_, behind) in enumerate(lights):
            a, b = inner[0] + wide * ends[k] + (0.006 if k else 0), inner[0] + wide * ends[k + 1] - (0.006 if k + 1 < len(lights) else 0)
            self.ring(a, y0 + frame, b, y1 - frame, sash, out - 0.012, 0.045, self.sash)
            self.glass(a + sash, y0 + frame + sash, b - sash, y1 - frame - sash, out - 0.055, behind)
            for number, share, colour in blinds:
                if number == k:
                    self.blind(a + sash, y1 - frame - sash - (y1 - y0 - 2 * (frame + sash)) * share, b - sash, y1 - frame - sash, out - 0.052, colour)
        if len(lights) > 1:          # the dark joints between the sashes
            m.paint('Plain', scale(self.frame, 0.45))
            for share in ends[1:-1]:
                s = inner[0] + wide * share
                w.plate(m, s - 0.05, y0 + frame, s + 0.05, y1 - frame, out - 0.03)

    def ring(self, s0, y0, s1, y1, wide, out, back, colour):
        """A frame: its face `out` from the wall, and its inner sides that go `back` to the glass."""
        m, p = self.m, self.w.at
        m.paint('Plain', colour)
        a0, b0, a1, b1 = s0 + wide, y0 + wide, s1 - wide, y1 - wide
        for corners, shade in (((s0, y0, s1, y0, a1, b0, a0, b0), 1.0), ((s1, y0, s1, y1, a1, b1, a1, b0), 0.95), ((s1, y1, s0, y1, a0, b1, a1, b1), 0.85), ((s0, y1, s0, y0, a0, b0, a0, b1), 1.0)):
            m.quad(*(p(corners[i], corners[i + 1], out) for i in (0, 2, 4, 6)), None, [shade] * 4)
        with m.seen('near'):
            self.reveal(a0, b0, a1, b1, back - out, True, out, (0.9, 0.7, 0.55, 1.1))

    def glass(self, s0, y0, s1, y1, out, behind):
        """Panes that mirror the sky; what is behind them shows as strips of colour, darker towards the top."""
        m, w = self.m, self.w
        at = 0.0
        for share, colour in behind:
            m.paint('Pane', colour)
            w.plate(m, s0 + (s1 - s0) * at, y0, s0 + (s1 - s0) * share, y1, out, [1.08, 1.08, 0.86, 0.86])
            at = share

    def blind(self, s0, y0, s1, y1, out, colour, step=0.095):
        """A closed blind, seen through the glass: pale slats with a thin line under each."""
        m, w = self.m, self.w
        m.paint('Pane', colour)
        w.plate(m, s0, y0, s1, y1, out, [1.05, 1.05, 0.9, 0.9])
        with m.seen('near'):
            m.paint('Pane', scale(colour, 0.72))
            for k in range(1, round((y1 - y0) / step)):
                w.plate(m, s0, y1 - k * step - 0.008, s1, y1 - k * step + 0.008, out + 0.002)


__all__ = ['Pierced', 'DARK', 'DEEP', 'BLIND', 'CURTAIN_LEFT', 'CURTAIN_RIGHT', 'NET']
