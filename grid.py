import networkx as nx
import numpy as np

# ─── Washington Substation, Ems Barrio, Legazpi City, Albay ───
SUBSTATION_CAPACITY = 20.0       # MVA
SUBSTATION_VOLTAGE  = 13.8       # kV (69kV → 13.8kV step-down)
HOUSE_LOAD          = 0.0005     # MW (~0.5 kW, typical Filipino household)
POLE_LOAD           = 0.0001     # MW (negligible)
MAX_WIRE_LENGTH     = 180        # px — loophole fix: enforced max direct wire distance
POLE_RESISTANCE_REDUCTION = 0.6  # poles reduce wire resistance by 40%
WIRE_RESISTANCE_PER_PX    = 0.01


class PowerGrid:
    def __init__(self):
        self.graph       = nx.Graph()
        self.positions   = {}
        self.node_types  = {}   # 'substation' | 'house' | 'pole'
        self.node_status = {}   # 'powered' | 'offline' | 'overloaded'
        self.edge_status = {}   # (a,b) -> 'active' | 'offline' | 'overloaded'
        self.node_counter = 1
        self._history    = []   # for undo — list of (action, data) tuples
        self._add_substation()

    # ── Substation ────────────────────────────────────────────
    def _add_substation(self):
        nid = 'substation'
        self.graph.add_node(nid, capacity=SUBSTATION_CAPACITY,
                            voltage=SUBSTATION_VOLTAGE, load=0.0,
                            node_type='substation')
        self.positions[nid]   = (400, 300)
        self.node_types[nid]  = 'substation'
        self.node_status[nid] = 'powered'

    # ── Add node ──────────────────────────────────────────────
    def add_node(self, x, y, node_type):
        """Place a house or pole. Loophole fix: clamp to canvas bounds."""
        x = max(30, min(770, x))
        y = max(30, min(570, y))

        # Loophole fix: prevent stacking nodes too close together
        for nid, (nx_, ny_) in self.positions.items():
            if abs(nx_ - x) < 20 and abs(ny_ - y) < 20:
                return None, "Too close to an existing node. Move slightly."

        nid  = f"{node_type}_{self.node_counter}"
        self.node_counter += 1
        load = HOUSE_LOAD if node_type == 'house' else POLE_LOAD

        self.graph.add_node(nid, load=load, node_type=node_type)
        self.positions[nid]   = (x, y)
        self.node_types[nid]  = node_type
        self.node_status[nid] = 'offline'

        self._history.append(('add_node', nid))
        self._update_power_status()
        return nid, "OK"

    # ── Add wire ──────────────────────────────────────────────
    def add_wire(self, node_a, node_b):
        if node_a == node_b:
            return False, "Cannot connect a node to itself."
        if node_a not in self.graph or node_b not in self.graph:
            return False, "One or both nodes do not exist."
        if self.graph.has_edge(node_a, node_b):
            return False, "Wire already exists between these nodes."

        dist = self._distance(node_a, node_b)

        # Loophole fix: wire length limit — poles required for long runs
        # Exception: substation can reach poles directly at longer range
        is_substation_edge = 'substation' in (node_a, node_b)
        both_are_poles = (self.node_types.get(node_a) == 'pole' and
                          self.node_types.get(node_b) == 'pole')
        one_is_pole    = (self.node_types.get(node_a) == 'pole' or
                          self.node_types.get(node_b) == 'pole')

        limit = MAX_WIRE_LENGTH
        if is_substation_edge or both_are_poles:
            limit = MAX_WIRE_LENGTH * 1.8   # more lenient for substation/pole-pole
        elif one_is_pole:
            limit = MAX_WIRE_LENGTH * 1.3   # poles extend reach

        if dist > limit:
            return False, (f"Wire too long ({dist:.0f}px, max {limit:.0f}px). "
                           f"Place a pole in between to extend the line.")

        # Loophole fix: cycle warning (allowed but flagged)
        resistance = dist * WIRE_RESISTANCE_PER_PX
        if one_is_pole or both_are_poles:
            resistance *= POLE_RESISTANCE_REDUCTION

        self.graph.add_edge(node_a, node_b, resistance=resistance, length=dist)
        key = (node_a, node_b)
        self.edge_status[key] = 'active'

        self._history.append(('add_wire', (node_a, node_b)))
        self._update_power_status()
        return True, "Wire connected."

    # ── Remove node ───────────────────────────────────────────
    def remove_node(self, node_id):
        # Loophole fix: substation is permanent
        if node_id == 'substation':
            return False, "The substation cannot be removed."
        if node_id not in self.graph:
            return False, "Node not found."

        # Save edges for undo
        saved_edges = list(self.graph.edges(node_id, data=True))
        self._history.append(('remove_node', (node_id, self.positions[node_id],
                                               self.node_types[node_id], saved_edges)))

        for e in list(self.graph.edges(node_id)):
            self.edge_status.pop((e[0], e[1]), None)
            self.edge_status.pop((e[1], e[0]), None)

        self.graph.remove_node(node_id)
        self.positions.pop(node_id, None)
        self.node_types.pop(node_id, None)
        self.node_status.pop(node_id, None)
        self._update_power_status()
        return True, f"{node_id} removed."

    # ── Remove wire ───────────────────────────────────────────
    def remove_wire(self, node_a, node_b):
        if not self.graph.has_edge(node_a, node_b):
            return False, "Wire not found."
        data = self.graph.edges[node_a, node_b]
        self._history.append(('remove_wire', (node_a, node_b, data)))
        self.graph.remove_edge(node_a, node_b)
        self.edge_status.pop((node_a, node_b), None)
        self.edge_status.pop((node_b, node_a), None)
        self._update_power_status()
        return True, "Wire removed."

    # ── Undo ──────────────────────────────────────────────────
    def undo(self):
        if not self._history:
            return False, "Nothing to undo."

        action, data = self._history.pop()

        if action == 'add_node':
            nid = data
            for e in list(self.graph.edges(nid)):
                self.edge_status.pop((e[0], e[1]), None)
                self.edge_status.pop((e[1], e[0]), None)
            if nid in self.graph:
                self.graph.remove_node(nid)
            self.positions.pop(nid, None)
            self.node_types.pop(nid, None)
            self.node_status.pop(nid, None)

        elif action == 'add_wire':
            node_a, node_b = data
            if self.graph.has_edge(node_a, node_b):
                self.graph.remove_edge(node_a, node_b)
            self.edge_status.pop((node_a, node_b), None)
            self.edge_status.pop((node_b, node_a), None)

        elif action == 'remove_node':
            nid, pos, ntype, saved_edges = data
            load = HOUSE_LOAD if ntype == 'house' else POLE_LOAD
            self.graph.add_node(nid, load=load, node_type=ntype)
            self.positions[nid]   = pos
            self.node_types[nid]  = ntype
            self.node_status[nid] = 'offline'
            for e in saved_edges:
                a, b, edata = e
                if a in self.graph and b in self.graph:
                    self.graph.add_edge(a, b, **edata)
                    self.edge_status[(a, b)] = 'active'

        elif action == 'remove_wire':
            node_a, node_b, edata = data
            if node_a in self.graph and node_b in self.graph:
                self.graph.add_edge(node_a, node_b, **edata)
                self.edge_status[(node_a, node_b)] = 'active'

        self._update_power_status()
        return True, "Undo successful."

    # ── Power status ──────────────────────────────────────────
    def _update_power_status(self):
        """Loophole fix: only nodes with actual path to substation are powered."""
        for node in list(self.graph.nodes):
            if node == 'substation':
                self.node_status[node] = 'powered'
                continue
            try:
                powered = nx.has_path(self.graph, node, 'substation')
            except Exception:
                powered = False
            self.node_status[node] = 'powered' if powered else 'offline'
        self._check_overload()

    def _check_overload(self):
        """Loophole fix: hard capacity cap with overload state."""
        total_load = sum(
            self.graph.nodes[n].get('load', 0)
            for n in self.graph.nodes
            if self.node_status.get(n) == 'powered' and n != 'substation'
        )
        self.graph.nodes['substation']['load'] = total_load
        if total_load > SUBSTATION_CAPACITY:
            self.node_status['substation'] = 'overloaded'
        else:
            self.node_status['substation'] = 'powered'

    # ── Helpers ───────────────────────────────────────────────
    def _distance(self, a, b):
        x1, y1 = self.positions[a]
        x2, y2 = self.positions[b]
        return float(np.sqrt((x2-x1)**2 + (y2-y1)**2))

    def get_total_load(self):
        return self.graph.nodes['substation'].get('load', 0.0)

    def get_capacity(self):
        return SUBSTATION_CAPACITY

    def get_articulation_points(self):
        return list(nx.articulation_points(self.graph))

    def get_bridges(self):
        return list(nx.bridges(self.graph))

    def get_orphan_nodes(self):
        return [n for n, s in self.node_status.items()
                if s == 'offline' and n != 'substation']

    def has_cycles(self):
        try:
            nx.find_cycle(self.graph)
            return True
        except nx.NetworkXNoCycle:
            return False

    def get_powered_houses(self):
        return sum(1 for n, s in self.node_status.items()
                   if s == 'powered' and self.node_types.get(n) == 'house')

    def get_total_houses(self):
        return sum(1 for t in self.node_types.values() if t == 'house')

    def get_reliability_score(self):
        """Score 0–100 based on redundancy, load safety, and connectivity."""
        if self.get_total_houses() == 0:
            return 0
        powered_ratio = self.get_powered_houses() / max(self.get_total_houses(), 1)
        load_ratio    = self.get_total_load() / SUBSTATION_CAPACITY
        aps           = len(self.get_articulation_points())
        bridges       = len(self.get_bridges())
        has_cycle_bonus = 10 if self.has_cycles() else 0

        score = (powered_ratio * 50)
        score += max(0, 25 - (aps * 5))
        score += max(0, 15 - (bridges * 3))
        score += has_cycle_bonus
        score -= max(0, (load_ratio - 0.7) * 30)  # penalize high load
        return max(0, min(100, round(score)))

    def to_dict(self):
        """Serialize grid state for JS canvas rendering."""
        nodes = []
        for nid, (x, y) in self.positions.items():
            nodes.append({
                'id':     nid,
                'x':      x,
                'y':      y,
                'type':   self.node_types.get(nid, 'house'),
                'status': self.node_status.get(nid, 'offline'),
            })

        edges = []
        for a, b in self.graph.edges():
            edges.append({
                'from': a,
                'to':   b,
                'status': self.edge_status.get((a, b),
                          self.edge_status.get((b, a), 'active')),
            })

        return {'nodes': nodes, 'edges': edges}
