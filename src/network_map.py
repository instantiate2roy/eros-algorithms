import math

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.transforms import Bbox

# Marker colour and shape per location type. Only three marker colours stay
# distinguishable for colour-blind readers on a map, so related location types
# share a colour and differ by shape.
LOCATION_STYLE = {
    "HSP": {"color": "#257de0", "shape": "P"},   # hospital: blue plus
    "RST": {"color": "#f47230", "shape": "^"},   # response station: orange triangle
    "FBG": {"color": "#f47230", "shape": "s"},   # fire brigade: orange square
    "SHL": {"color": "#00b894", "shape": "D"},   # shelter: aqua diamond
    "DEP": {"color": "#00b894", "shape": "v"},   # supply depot: aqua down-triangle
    "JCT": {"color": "#9c9c9c", "shape": "o"},   # town / junction: grey dot
}
OPEN_ROAD = {"edge_color": "#b3b3b3", "width": 2, "label": "Open road"}
CLOSED_ROAD = {"edge_color": "#dc3c3d", "width": 2, "style": "--", "label": "Closed road"}
ROAD_LABEL_STYLE = {"fontsize": 7, "fontstyle": "italic", "color": "#666666"}
# roads made of many short links all over the map, where one label would say nothing useful
UNLABELLED_ROADS = {"Local town roads"}

# near the equator a degree of latitude or longitude is about this many km
KM_PER_DEGREE = 111.32


class NetworkMap:
    """Draws a road network graph at its locations' real longitude and latitude.

    The graph's nodes need "pos" (longitude, latitude) and "type" (location type
    code) attributes; its edges need a "status" attribute ("open" or "closed"),
    and a "road" name for the road labels.
    """

    def __init__(self, graph, location_type_names):
        self.graph = graph
        self.location_type_names = location_type_names
        self.pos = nx.get_node_attributes(graph, "pos")
        self.road_segments = self._road_segments()

    def plot(self, title="EROS road network", zooms=(), road_labels=True):
        """Draw the whole network on a new figure and return the figure.

        zooms: close-ups of areas too crowded to read at full scale, from the widest
            to the closest, each a (title, centre location id, radius in km) tuple.
            Each close-up gets its own panel right of the map, and a dotted box marks
            its area on the view before it. A location or road is labelled only in
            the closest view that shows its label.
        road_labels: False leaves the road names off. Road names that don't fit
            where they would go are left off too (see _hide_crowded).
        """
        if not zooms:
            fig, ax = plt.subplots(figsize=(12, 7))
            placed = self.draw(ax, road_labels=road_labels)
        else:
            fig = plt.figure(figsize=(16, 7.5), layout="constrained")
            grid = fig.add_gridspec(len(zooms), 2, width_ratios=[3, 1])
            ax = fig.add_subplot(grid[:, 0])
            boxes = [self._box_around(centre, radius_km) for _, centre, radius_km in zooms]
            placed = self.draw(ax, hide_labels_in=boxes, road_labels=road_labels)
            outer = ax
            for i, (zoom_title, _, _) in enumerate(zooms):
                panel = fig.add_subplot(grid[i, 1])
                placed += self.draw(panel, hide_labels_in=boxes[i + 1:], road_labels=road_labels)
                self._show_box(panel, outer, boxes[i])
                panel.set_title(zoom_title, fontsize=10)
                outer = panel
        ax.legend(loc="lower right")
        ax.set_title(title)
        self._hide_crowded(fig, placed)
        return fig

    def draw(self, ax, hide_labels_in=(), road_labels=True):
        """Draw the roads, the locations and their labels onto ax.

        hide_labels_in: (x0, x1, y0, y1) boxes that a closer view shows; labels
            inside them are left off this view.
        Returns the road name labels drawn, each with the segments it may sit on.
        """
        roads = self.graph.edges(data="status")
        open_roads = [(u, v) for u, v, status in roads if status == "open"]
        closed_roads = [(u, v) for u, v, status in roads if status != "open"]
        nx.draw_networkx_edges(self.graph, self.pos, edgelist=open_roads, ax=ax, **OPEN_ROAD)
        nx.draw_networkx_edges(self.graph, self.pos, edgelist=closed_roads, ax=ax, **CLOSED_ROAD)

        for lt_code, lt_name in self.location_type_names.items():
            nodes = [n for n, t in self.graph.nodes(data="type") if t == lt_code]
            style = LOCATION_STYLE[lt_code]
            nx.draw_networkx_nodes(self.graph, self.pos, nodelist=nodes, ax=ax, node_size=90,
                                   edgecolors="white", node_color=style["color"],
                                   node_shape=style["shape"], label=lt_name)

        # towns are labelled below their dot and facilities above,
        # so a town and its hospital next door don't collide
        for node, (x, y) in self.pos.items():
            if self._inside(x, y, hide_labels_in):
                continue
            below = self.graph.nodes[node]["type"] == "JCT"
            ax.annotate(node, (x, y), textcoords="offset points", fontsize=8, zorder=3,
                        xytext=(6, -11) if below else (6, 4))

        placed = []
        if road_labels:
            # each name starts on its road's longest segment; _hide_crowded may move it
            for road, segments in self.road_segments.items():
                segments = [s for s in segments if not self._inside(*self._middle(s), hide_labels_in)]
                if segments:
                    label = ax.annotate(road, (0, 0), xytext=(0, 0), textcoords="offset points",
                                        rotation_mode="anchor", ha="center", va="bottom",
                                        **ROAD_LABEL_STYLE)
                    self._put_on(label, segments[0])
                    placed.append((label, segments))
        ax.set_aspect("equal")
        return placed

    def _road_segments(self):
        """{road name: [(start, end), ...]} of each named road's segments, longest first."""
        segments = {}
        for u, v, road in self.graph.edges(data="road"):
            if road is not None and road not in UNLABELLED_ROADS:
                segments.setdefault(road, []).append((self.pos[u], self.pos[v]))
        for road_segments in segments.values():
            road_segments.sort(key=lambda s: math.dist(*s), reverse=True)
        return segments

    @staticmethod
    def _middle(segment):
        (x1, y1), (x2, y2) = segment
        return (x1 + x2) / 2, (y1 + y2) / 2

    @staticmethod
    def _put_on(label, segment, along=0.5):
        """Move label to just above segment, turned to run along it; along=0.5 is the middle."""
        (x1, y1), (x2, y2) = segment
        angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
        if angle > 90:          # keep the text the right way up
            angle -= 180
        elif angle < -90:
            angle += 180
        label.xy = (x1 + along * (x2 - x1), y1 + along * (y2 - y1))
        label.xyann = (-2 * math.sin(math.radians(angle)), 2 * math.cos(math.radians(angle)))
        label.set_rotation(angle)

    def _hide_crowded(self, fig, placed):
        """Find each road name a segment where it fits, or hide it.

        A name fits on a segment when it stays inside its view and clears every
        location, location label, the legend and the road names already placed. It is
        tried centred first, then nearer either end. Roads with the longest segments
        go first, so main roads keep their names. Slanted names are tested along the
        text itself, not the upright box around it, which is mostly empty space.
        """
        fig.draw_without_rendering()    # lays the figure out, so sizes and positions are final
        renderer = fig.canvas.get_renderer()
        road_label_set = {label for label, _ in placed}
        taken = {}
        for ax in fig.axes:
            taken[ax] = [text.get_window_extent(renderer) for text in ax.texts
                         if text not in road_label_set]
            taken[ax] += [Bbox.from_bounds(px - 6, py - 6, 12, 12)
                          for px, py in ax.transData.transform(list(self.pos.values()))]
            if ax.get_legend():
                taken[ax].append(ax.get_legend().get_window_extent(renderer))

        def length_px(ax, segment):
            return math.dist(*ax.transData.transform(segment))

        placed = sorted(placed, key=lambda p: length_px(p[0].axes, p[1][0]), reverse=True)
        for label, segments in placed:
            ax = label.axes
            width, height, _ = renderer.get_text_width_height_descent(
                label.get_text(), label.get_fontproperties(), ismath=False)
            # a name running past its segment's end crosses the location there, so the
            # overlap test below also keeps names within their segments
            spots = [(segment, along) for segment in segments for along in (0.5, 0.35, 0.65, 0.25, 0.75)]
            for segment, along in spots:
                self._put_on(label, segment, along)
                points = self._text_points(label, renderer, width)
                fits = (all(ax.bbox.contains(*p) for p in points)
                        and not any(other.padded(height / 2).contains(*p)
                                    for other in taken[ax] for p in points))
                if fits:
                    taken[ax] += [Bbox.from_bounds(px - height / 2, py - height / 2, height, height)
                                  for px, py in points]
                    break
            else:
                label.set_visible(False)

    @staticmethod
    def _text_points(label, renderer, width, count=10):
        """Points along the middle of a label, slanted or not, in display pixels."""
        box = label.get_window_extent(renderer)
        cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
        angle = math.radians(label.get_rotation())
        return [(cx + t * math.cos(angle), cy + t * math.sin(angle))
                for t in (width * (i / (count - 1) - 0.5) for i in range(count))]

    def _box_around(self, centre, radius_km):
        """(x0, x1, y0, y1) of the square reaching radius_km from the centre location."""
        x, y = self.pos[centre]
        r = radius_km / KM_PER_DEGREE
        return (x - r, x + r, y - r, y + r)

    @staticmethod
    def _inside(x, y, boxes):
        return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in boxes)

    @staticmethod
    def _show_box(panel, outer, box):
        """Limit the panel to box, and outline box with a dotted line on the outer view."""
        x0, x1, y0, y1 = box
        panel.set_xlim(x0, x1)
        panel.set_ylim(y0, y1)
        outer.indicate_inset([x0, y0, x1 - x0, y1 - y0], edgecolor="black",
                             alpha=1, linewidth=0.8, linestyle=":")
