#!/usr/bin/env python3

import json
import sys
from itertools import combinations

from bootstrap import Graph, HashTable, top_k

LIFT_MIN, MIN_GAMES = 0.15, 8

def implied(odds):
    if odds < 0:
        risk, win = -odds, 100
    else:
        risk, win = 100, odds
    return risk / (risk + win)

class Prop:

    def __init__(self, q):
        self.id, self.label, self.team, self.stat, self.line = q["id"], q["label"], q["team"], q["stat_key"], q["line"]
        self.p = implied(q["over_odds"])

def load(fixture):
    with open(fixture) as f:
        doc = json.load(f)
    with open(fixture[:-5] + ".stats.json") as f:
        stats = json.load(f)["series"]
    ids, props = [], HashTable()
    for q in doc["props"]:
        ids.append(q["id"])
        props.insert(q["id"], Prop(q))
    return doc["event"], ids, props, stats

def lift(u, v, stats):
    games = games_u_over = v_over = v_over_when_u_over = 0
    for a, b in zip(stats.get(u.stat, []), stats.get(v.stat, [])):
        if a is None or b is None:
            continue
        games += 1
        v_over += b > v.line
        if a > u.line:
            games_u_over += 1
            v_over_when_u_over += b > v.line
    if games_u_over < MIN_GAMES:
        return 0.0
    return v_over_when_u_over / games_u_over - v_over / games

def build_graph(ids, props, stats):
    graph = Graph()
    for v in ids:
        graph.add_vertex(v)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            u, v = props.lookup(ids[i]), props.lookup(ids[j])
            if u.team == v.team:
                w = lift(u, v, stats)
                if w >= LIFT_MIN:
                    graph.add_edge(u.id, v.id, w)
    return graph

def chain(legs, props, graph):
    rows = []
    for i in range(len(legs)):
        v, parent, best = legs[i], None, 0.0
        for u in legs[:i]:
            if u in graph.parents[v] and graph.parents[v][u] > best:
                parent, best = u, graph.parents[v][u]
        rows.append((v, parent, min(1.0, props.lookup(v).p + best)))
    return rows

def score(legs, props, graph):
    joint = book = 1.0
    for v, parent, p in chain(legs, props, graph):
        joint *= p
        book *= props.lookup(v).p
    return joint / book - 1, joint, book

def rank(props, graph, top=10, max_legs=4):
    order = graph.topological_sort()
    candidates = []
    for k in range(2, max_legs + 1):
        candidates += combinations(order, k)
    scored = [(score(legs, props, graph), legs) for legs in candidates]
    return top_k(scored, top), len(candidates)

def main(fixture, top=10, max_legs=4):
    event, ids, props, stats = load(fixture)
    graph = build_graph(ids, props, stats)
    best, count = rank(props, graph, top, max_legs)

    def label(v):
        return f"{props.lookup(v).label} o{props.lookup(v).line:g}"

    edges = sum(len(graph.children[v]) for v in ids)
    print(f"{event}\n{len(ids)} props, {edges} edges (same team, lift >= {LIFT_MIN:.0%}). "
        f"{count:,} parlays of 2 to {max_legs} overs scored, top {top} kept\n")
    print(f"{'#':>2} {'P book':>7} {'P model':>8} {'EV':7}  legs")
    for i, ((ev, joint, book), legs) in enumerate(best, 1):
        print(f"{i:>2} {book:>7.3f} {joint:>8.3f} {ev:>+7.0%}   {' + '.join(label(v) for v in ids if v in legs)}")
    (ev, joint, book), legs = best[0]
    print("\n#1 leg by leg (P book = the legs priced as independent):")
    for v, parent, p in chain(legs, props, graph):
        line = f"   {label(v):<34}  {props.lookup(v).p:.3f}"
        if parent:
            line += f" -> {p:.3f} given {label(parent)} (lift {graph.parents[v][parent]:+.2f})"
        print(line)
    print(f"    P model {joint:.4f} / P book {book:.4f} - 1 = EV {ev:+.0%}")

if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:4]))

