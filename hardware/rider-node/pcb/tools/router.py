"""A small two-layer track router: cheapest path on a 0.25 mm grid.

Positions are in mm from the board's top-left corner. Layer 0 is the top copper, 1 the bottom.
"""
import heapq
import math

G = 0.25
CLEAR = 0.25
EDGE = 0.6
VIA_R = 0.4
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


class Router:
    def __init__(self, w, h, pads, keepouts, discs):
        # pads: dicts with net, x, y, w, h, ring, layers (tuple). ring is extra space. keepouts: x0,y0,x1,y1. discs: x,y,r
        self.w, self.h, self.pads, self.keepouts, self.discs = w, h, pads, keepouts, discs
        self.nx, self.ny = round(w / G) + 1, round(h / G) + 1
        self.tracks, self.vias = [], []  # (net, layer, x0,y0,x1,y1,width), (net, x, y)

    def _block_rect(self, m, x0, y0, x1, y1):
        for j in range(max(0, math.ceil(y0 / G - 1e-9)), min(self.ny - 1, math.floor(y1 / G + 1e-9)) + 1):
            for i in range(max(0, math.ceil(x0 / G - 1e-9)), min(self.nx - 1, math.floor(x1 / G + 1e-9)) + 1):
                m[j * self.nx + i] = 1

    def _block_line(self, m, x0, y0, x1, y1, r):
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy
        for j in range(max(0, int((min(y0, y1) - r) / G)), min(self.ny - 1, int((max(y0, y1) + r) / G) + 1) + 1):
            for i in range(max(0, int((min(x0, x1) - r) / G)), min(self.nx - 1, int((max(x0, x1) + r) / G) + 1) + 1):
                x, y = i * G, j * G
                t = 0 if not length2 else max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / length2))
                if math.hypot(x - x0 - t * dx, y - y0 - t * dy) < r - 1e-6:
                    m[j * self.nx + i] = 1

    def _map(self, net, half, layer, via=False):
        """Grid points where copper of this half-width would come too close to something."""
        m = bytearray(self.nx * self.ny)
        e = EDGE + half
        self._block_rect(m, 0, 0, self.w, e); self._block_rect(m, 0, self.h - e, self.w, self.h)
        self._block_rect(m, 0, 0, e, self.h); self._block_rect(m, self.w - e, 0, self.w, self.h)
        for x0, y0, x1, y1 in self.keepouts:
            self._block_rect(m, x0 - half, y0 - half, x1 + half, y1 + half)
        for x, y, r in self.discs:
            self._block_line(m, x, y, x, y, r + half)
        for p in self.pads:
            if p["net"] == net and not via:
                continue
            if layer in p["layers"] or via:
                k = half + CLEAR + p["ring"] - 1e-6
                self._block_rect(m, p["x"] - p["w"] / 2 - k, p["y"] - p["h"] / 2 - k, p["x"] + p["w"] / 2 + k, p["y"] + p["h"] / 2 + k)
        for n, l, x0, y0, x1, y1, wd in self.tracks:
            if n != net and (l == layer or via):
                self._block_line(m, x0, y0, x1, y1, half + wd / 2 + CLEAR)
        for n, x, y in self.vias:
            if n != net or via:
                self._block_line(m, x, y, x, y, half + VIA_R + CLEAR)
        return m

    def _snap(self, p):
        return round(p["x"] / G), round(p["y"] / G)

    def route(self, net, width, bottom_cost=1.25):
        pads = [p for p in self.pads if p["net"] == net]
        maps = [self._map(net, width / 2, l) for l in (0, 1)]
        vmap = self._map(net, VIA_R, 0, via=True)
        done, todo = [pads[0]], pads[1:]
        tree = {}  # node -> exact position, for joining later branches
        self._add_pad(tree, pads[0])
        while todo:
            goal = {}
            for p in todo:
                i, j = self._snap(p)
                for l in p["layers"]:
                    goal[(i, j, l)] = p
            path = self._search(tree, goal, maps, vmap, bottom_cost)
            if path is None:
                raise SystemExit(f"no path for {net}: {len(todo)} pads left")
            end = goal[path[-1]]
            self._lay(net, width, path, tree, end)
            todo = [p for p in todo if p is not end]
            self._add_pad(tree, end)

    def _add_pad(self, tree, p):
        i, j = self._snap(p)
        for l in p["layers"]:
            tree[(i, j, l)] = (p["x"], p["y"])

    def _search(self, tree, goal, maps, vmap, bottom_cost, any_via=False):
        nx, ny = self.nx, self.ny
        best, back, heap = {}, {}, []
        gx = [g[0] for g in goal]; gy = [g[1] for g in goal]
        box = (min(gx), max(gx), min(gy), max(gy)) if goal else None

        def guess(i, j):
            if not box:
                return 0
            dx = max(box[0] - i, 0, i - box[1]); dy = max(box[2] - j, 0, j - box[3])
            return max(dx, dy) + 0.414 * min(dx, dy)

        for (i, j, l) in tree:
            s = (i, j, l, -1)
            best[s] = 0
            heapq.heappush(heap, (guess(i, j), 0, s))
        while heap:
            _, c, s = heapq.heappop(heap)
            if c > best.get(s, 1e9):
                continue
            i, j, l, d = s
            if (i, j, l) in goal or (any_via and not vmap[j * nx + i]):
                path = [(i, j, l)]
                while s in back:
                    s = back[s]
                    path.append(s[:3])
                path.reverse()
                return path
            step = bottom_cost if l else 1
            for k, (dx, dy) in enumerate(DIRS):
                turn = 0
                if d >= 0:
                    turn = min((k - d) % 8, (d - k) % 8)
                    if turn > 2:
                        continue
                a, b = i + dx, j + dy
                if not (0 <= a < nx and 0 <= b < ny):
                    continue
                if maps[l][b * nx + a]:
                    continue
                n = (a, b, l, k)
                cost = c + step * (1.414 if dx and dy else 1) + (0, 1.5, 6)[turn]
                if cost < best.get(n, 1e9):
                    best[n] = cost; back[n] = s
                    heapq.heappush(heap, (cost + guess(a, b), cost, n))
            if not any_via and not vmap[j * nx + i]:
                n = (i, j, 1 - l, -1)
                cost = c + 25
                if cost < best.get(n, 1e9):
                    best[n] = cost; back[n] = s
                    heapq.heappush(heap, (cost + guess(i, j), cost, n))
        return None

    def _lay(self, net, width, path, tree, end):
        pos = lambda n: (n[0] * G, n[1] * G)
        points = [(tree.get(path[0], pos(path[0])), path[0][2])]
        # keep only corners and layer changes
        for k in range(len(path)):
            a, b, c = path[k - 1] if k else None, path[k], path[k + 1] if k + 1 < len(path) else None
            if a and c and a[2] == b[2] == c[2] and (b[0] - a[0], b[1] - a[1]) == (c[0] - b[0], c[1] - b[1]):
                continue
            points.append((pos(b), b[2]))
        if end:
            points.append(((end["x"], end["y"]), path[-1][2]))
        for (p, l), (q, m) in zip(points, points[1:]):
            if l != m:
                self.vias.append((net, p[0], p[1]))
            elif math.dist(p, q) > 1e-6:
                self.tracks.append((net, l, p[0], p[1], q[0], q[1], width))
        for n in path:
            tree.setdefault(n, pos(n))
        # A tree node that is a pad snapped to the grid keeps its true centre.

    def ground(self, net="GND", width=0.4):
        """Join each surface pad on the ground net to the bottom copper with its own via."""
        maps = [self._map(net, width / 2, l) for l in (0, 1)]
        for p in [p for p in self.pads if p["net"] == net and len(p["layers"]) == 1]:
            tree = {}
            self._add_pad(tree, p)
            path = self._search(tree, {}, maps, self._map(net, VIA_R, 0, via=True), 1, any_via=True)
            if path is None:
                raise SystemExit("no ground via for a pad")
            self._lay(net, width, path, tree, None)
            self.vias.append((net, path[-1][0] * G, path[-1][1] * G))
