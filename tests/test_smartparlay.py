import contextlib
import graphlib
import heapq
import io
import os
import random
import sys
import unittest
from itertools import combinations

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bootstrap  # noqa: E402
import smartparlay as sp  # noqa: E402

FIXTURE, REAL = "data/kc_buf_wk11.json", "data/nyj_kc_wk9.json"


def prop(id, team, p=0.5):
    q = sp.Prop({"id": id, "label": id, "team": team, "stat_key": id, "line": 1.0, "over_odds": -110})
    q.p = p
    return q


def table(*props):
    t = sp.HashTable()
    for q in props:
        t.insert(q.id, q)
    return t


def graph(ids, edges):
    g = sp.Graph()
    for v in ids:
        g.add_vertex(v)
    for u, v, w in edges:
        g.add_edge(u, v, w)
    return g

# Got add for these, per the conversations
class TestApp(unittest.TestCase):
    def test_implied(self):
        self.assertAlmostEqual(sp.implied(100), 0.5)
        self.assertAlmostEqual(sp.implied(-110), 110 / 210)             
        self.assertAlmostEqual(sp.implied(150), 0.4)                
        self.assertAlmostEqual(sp.implied(-250), 250 / 350)

    def test_load_keeps_file_order_and_the_books_numbers(self):
        event, ids, props, stats = sp.load(FIXTURE)
        self.assertEqual((len(ids), len(props), len(stats)), (22, 22, 22))
        self.assertEqual(ids[:2], ["KC_QB_pass_yds", "KC_QB_pass_tds"])
        self.assertAlmostEqual(props.lookup("KC_QB_completions").p, sp.implied(-110))
        self.assertAlmostEqual(props.lookup("KC_QB_pass_tds").p, sp.implied(-135))
        self.assertEqual(props.lookup("game_total").team, "")           

    def test_lift_is_the_extra_share_of_overs_when_the_parent_went_over(self):
        a, b = prop("a", "KC"), prop("b", "KC")
        up, down = [0, 2] * 10, [2, 0] * 10                                     
        self.assertAlmostEqual(sp.lift(a, b, {"a": up, "b": up}), 0.5)             
        self.assertAlmostEqual(sp.lift(a, b, {"a": up, "b": down}), -0.5)       
        seven_three = [2 if (i % 2 and i < 14) or (i % 2 == 0 and i < 6) else 0 for i in range(20)]
        self.assertAlmostEqual(sp.lift(a, b, {"a": up, "b": seven_three}), 0.2)    
        self.assertEqual(sp.lift(a, b, {"a": [0, 2] * 7, "b": [0, 2] * 7}), 0.0)   
        self.assertAlmostEqual(sp.lift(a, b, {"a": up + [None, 9], "b": up + [9, None]}), 0.5)
        self.assertEqual(sp.lift(a, b, {"a": up}), 0.0)                         

    def test_graph_edges_same_team_forward_in_the_file(self):
        ids = ["kc_qb", "kc_te", "kc_rb", "buf_qb", "kc_tot"]
        props = table(prop("kc_qb", "KC"), prop("kc_te", "KC"), prop("kc_rb", "KC"), prop("buf_qb", "BUF"), prop("kc_tot", "KC"))
        up, down = [0, 2] * 10, [2, 0] * 10
        eight_two = [2 if (i % 2 and i < 16) or (i % 2 == 0 and i < 4) else 0 for i in range(20)]
        g = sp.build_graph(ids, props, {"kc_qb": up, "kc_te": up, "kc_rb": down, "buf_qb": up, "kc_tot": eight_two})
        self.assertAlmostEqual(g.parents["kc_te"]["kc_qb"], 0.5)                   
        self.assertEqual(g.parents["kc_rb"], {})                            
        self.assertEqual(g.parents["buf_qb"], {})                               
        self.assertAlmostEqual(g.parents["kc_tot"]["kc_qb"], 0.3)           
        self.assertEqual(set(g.parents["kc_tot"]), {"kc_qb", "kc_te"})
        self.assertEqual(g.children["kc_qb"], ["kc_te", "kc_tot"])
        for v in ids:
            for u in g.parents[v]:
                self.assertLess(ids.index(u), ids.index(v))    

    def test_chain_and_score_by_hand(self):
        props = table(prop("u", "KC"), prop("v", "KC", p=0.6), prop("w", "KC"), prop("x", "KC", p=0.9))
        g = graph(["u", "w", "v", "x"], [("u", "v", 0.2), ("w", "v", 0.3), ("u", "x", 0.4)])
        self.assertEqual([p for v, parent, p in sp.chain(("u", "w"), props, g)], [0.5, 0.5])   
        rows = sp.chain(("u", "v"), props, g)
        self.assertEqual(rows[1][:2], ("v", "u"))
        self.assertAlmostEqual(rows[1][2], 0.6 + 0.2)    
        self.assertEqual(sp.chain(("u", "w", "v"), props, g)[2][1], "w")  
        self.assertAlmostEqual(sp.chain(("u", "x"), props, g)[1][2], 1.0)      
        ev, joint, book = sp.score(("u", "v"), props, g)
        self.assertAlmostEqual((joint, book), (0.5 * 0.8, 0.5 * 0.6))
        self.assertAlmostEqual(ev, 0.4 / 0.3 - 1)

    def test_rank_counts_every_parlay_and_matches_a_full_sort(self):
        ids = [f"p{i}" for i in range(6)]
        props = table(*[prop(v, "KC", p=0.4 + 0.05 * i) for i, v in enumerate(ids)])
        g = graph(ids, [("p1", "p3", 0.2)])
        best, count = sp.rank(props, g, top=7, max_legs=3)
        self.assertEqual(count, 15 + 20)    
        order = g.topological_sort()
        every = sorted([(sp.score(legs, props, g), legs) for k in (2, 3) for legs in combinations(order, k)], reverse=True)
        self.assertEqual(best, every[:7])

    def test_fixtures(self):
        event, ids, props, stats = sp.load(FIXTURE)
        g = sp.build_graph(ids, props, stats)
        self.assertEqual(sum(len(g.children[v]) for v in ids), 19)
        best, count = sp.rank(props, g)
        self.assertEqual((count, len(best)), (9086, 10))
        (ev, joint, book), legs = best[0]
        self.assertEqual(legs, ("KC_QB_pass_yds", "KC_QB_completions", "KC_TE_receptions", "KC_RB_rec_yds"))
        self.assertAlmostEqual(ev, 2.849, places=3)
        self.assertAlmostEqual(joint, 0.3081, places=4)
        event, ids, props, stats = sp.load(REAL)
        g = sp.build_graph(ids, props, stats)
        best, count = sp.rank(props, g, top=3)
        self.assertEqual((len(ids), sum(len(g.children[v]) for v in ids), count), (19, 8, 5016))
        self.assertGreater(best[0][0][0], 0)

    def test_main_prints_table_and_chain(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sp.main(FIXTURE, 5, 3)
        text = out.getvalue()
        self.assertIn("1,771 parlays of 2 to 3 overs scored, top 5 kept", text)
        self.assertEqual(text.count("\n 1 "), 1)
        self.assertIn("#1 leg by leg", text)
        self.assertIn("given", text)


class TestBootstrapClasses(unittest.TestCase):
    def test_hash_table_matches_dict(self):
        rng, t, d = random.Random(1), bootstrap.HashTable(capacity=4), {}
        for _ in range(5000):
            k, v = f"k{rng.randrange(800)}", rng.random()
            t.insert(k, v)
            d[k] = v
        self.assertEqual(len(t), len(d))
        self.assertTrue(all(t.lookup(k) == v for k, v in d.items()))
        with self.assertRaises(KeyError):
            t.lookup("missing")

    def test_hash_table_probing_wrap_full_and_resize(self):
        t = bootstrap.HashTable(capacity=8, max_load=1.0)      
        t.insert(7, "a")
        t.insert(15, "b")
        self.assertEqual((t.keys[0], t.lookup(15), bootstrap.probes(t, 15)), (15, "b", 2))
        full = bootstrap.HashTable(capacity=4, max_load=1.0)
        for i in range(4):
            full.insert(i, i)
        self.assertEqual(full.locate(99), -1)      
        t = bootstrap.HashTable(capacity=8, max_load=0.7)
        for i in range(6): 
            t.insert(i, i * i)
        self.assertEqual((len(t.keys), len(t)), (16, 6))
        self.assertEqual([t.lookup(i) for i in range(6)], [i * i for i in range(6)])

    def test_heap_invariant_and_order(self):
        rng, h = random.Random(3), bootstrap.MinHeap()
        for _ in range(2000):
            op = rng.random()
            if op < 0.6 or not len(h):
                h.insert(rng.randrange(1000))
            elif op < 0.8:
                h.remove()
            else:
                h.replace_min(rng.randrange(1000))
            a = h.heap_array
            self.assertTrue(all(a[(i - 1) // 2] <= a[i] for i in range(1, len(a))))
        values = [rng.randrange(10 ** 6) for _ in range(500)]
        h = bootstrap.MinHeap()
        for v in values:
            h.insert(v)
        self.assertEqual([h.remove() for _ in range(500)], sorted(values))

    def test_top_k_matches_heapq(self):
        rng = random.Random(5)
        for n, k in ((10000, 10), (5, 10), (1000, 1000)):
            items = [(rng.random(), i) for i in range(n)]
            self.assertEqual(bootstrap.top_k(items, k), heapq.nlargest(k, items))

    def test_topological_sort_matches_graphlib_and_raises_on_a_cycle(self):
        rng = random.Random(6)
        for v, e in ((5, 4), (50, 120), (300, 900)):
            g = bootstrap.random_dag(rng, v, e)
            order = g.topological_sort()
            pos = {x: i for i, x in enumerate(order)}
            self.assertTrue(all(pos[u] < pos[w] for w in g.parents for u in g.parents[w]))
            self.assertEqual(set(order), set(graphlib.TopologicalSorter(g.parents).static_order()))
        self.assertEqual(set(graph(["alone", "x", "y"], [("x", "y", 1.0)]).topological_sort()), {"alone", "x", "y"})
        with self.assertRaises(ValueError):
            graph(["a", "b", "c"], [("c", "a", 1.0), ("a", "b", 1.0), ("b", "c", 1.0)]).topological_sort()


if __name__ == "__main__":
    unittest.main()
