#!/usr/bin/env python3

import graphlib
import heapq
import random
import time
from collections import deque

# HW06 Linear-probing
# For all, I also use what I know from SS course

class HashTable:
    def __init__(self, capacity=16, max_load=0.7):
        self.keys = [None] * capacity
        self.values = [None] * capacity
        self.count = 0
        self.max_load = max_load
    
    def locate(self, key):
        capacity = len(self.keys)
        j = hash(key) % capacity
        for _ in range(capacity):
            if self.keys[j] is None or self.keys[j] == key:
                return j
            j = (j + 1) % capacity
        return -1

    def insert(self, key, value):
        j = self.locate(key)
        if j < 0:
            raise RuntimeError("table is full")
        if self.keys[j] is None:
            self.keys[j] = key
            self.count += 1
        self.values[j] = value
        if self.count / len(self.keys) > self.max_load:
            self.resize(2 * len(self.keys))

    def lookup(self, key):
        j = self.locate(key)
        if j < 0 or self.keys[j] is None:
            raise KeyError(key)
        return self.values[j]

    def resize(self, capacity):
        old_keys, old_values = self.keys, self.values
        self.keys, self.values, self.count = [None] * capacity, [None] * capacity, 0
        for key, value in zip(old_keys, old_values):
            if key is not None:
                self.insert(key, value)

    def load_factor(self):
        return self.count / len(self.keys)


    def __len__(self):
        return self.count

# HW09 min-heap inspired

class MinHeap:
    def __init__(self):
        self.heap_array = []

    def __len__(self):
        return len(self.heap_array)

    def percolate_up(self, i):
        a = self.heap_array
        while i > 0 and a[i] < a[(i - 1) // 2]:
            a[i], a[(i - 1) // 2] = a[(i - 1) // 2], a[i]
            i = (i - 1) // 2

    def percolate_down(self, i):
        a, n = self.heap_array, len(self.heap_array)
        while True:
            child = 2 * i + 1
            if child + 1 < n and a[child + 1] < a[child]:
                child += 1
            if child >= n or a[i] <= a[child]:
                return
            a[i], a[child] = a[child], a[i]
            i = child

    def insert(self, value):
        self.heap_array.append(value)
        self.percolate_up(len(self.heap_array) - 1)

    def remove(self):
        root, last = self.heap_array[0], self.heap_array.pop()
        if self.heap_array:
            self.heap_array[0] = last
            self.percolate_down(0)
        return root

    def peek(self):
        return self.heap_array[0]

    def replace_min(self, value):
        self.heap_array[0] = value
        self.percolate_down(0)

def top_k(items, k):
    heap = MinHeap()
    for item in items:
        if len(heap) < k:
            heap.insert(item)
        elif item > heap.peek():
            heap.replace_min(item)
    result = []
    while len(heap) > 0:
        result.append(heap.remove())
    result.reverse()
    return result


# HW10A + 10B inspired the below

class Graph:

    def __init__(self):
        self.children = {}
        self.parents = {}

    def add_vertex(self, v):
        self.children[v] = []
        self.parents[v] = {}

    def add_edge(self, u, v, weight):
        self.children[u].append(v)
        self.parents[v][u] = weight

    def topological_sort(self):
        indegree = {}
        for v in self.children:
            indegree[v] = len(self.parents[v])
        queue = deque(v for v in self.children if indegree[v] == 0)
        order = []
        while queue:
            u = queue.popleft()
            order.append(u)
            for v in self.children[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    queue.append(v)
        if len(order) != len(self.children):
            raise ValueError("cycle")
        return order

## Timings

def ms(fn, *args):
    best = None
    for _ in range(3):
        start = time.perf_counter()
        fn(*args)
        t = (time.perf_counter() - start) * 1000
        if best is None or t < best:
            best = t
    return best

def probes(table, key):
    capacity = len(table.keys)
    j, steps = hash(key) % capacity, 1
    while table.keys[j] is not None and table.keys[j] != key:
        j, steps = (j + 1) % capacity, steps + 1
    return steps

def lookup_all(get, keys):
    for key in keys:
        get(key)

def random_dag(rng, v, e):
    graph = Graph()
    for i in range(v):
        graph.add_vertex(i)
    count = 0
    while count < e:
        a, b = sorted(rng.sample(range(v), 2))
        if a not in graph.parents[b]:
            graph.add_edge(a, b, 1.0)
            count += 1
    return graph

def main():
    rng = random.Random(0)
    print("A. hash table: ms per 100k lookups       n = 10k n = 100k")
    for name, load in (("dict", None), ("HashTable at load 0.5", 0.5), ("HashTable at load 0.9", 0.9)):
        times = []
        for n in (10_000, 100_000):
            keys = [f"prop{rng.randrange(10 ** 9)}" for _ in range(n)]
            lookups = rng.choices(keys, k=100_000)
            if load is None:
                table = {}
                for key in keys:
                    table[key] = 1
                times.append(ms(lookup_all, table.__getitem__, lookups))
            else:
                table = HashTable(int(n / load) + 1, max_load=1.0)
                for key in keys:
                    table.insert(key, 1)
                times.append(ms(lookup_all, table.lookup, lookups))
        print(f"    {name:<44}{times[0]:>12.1f}{times[1]:>12.1f}")
        table, keys = HashTable(1 << 16, max_load=1.0), []
        for load in (0.5, 0.7, 0.9):
            while table.load_factor() < load:
                keys.append(f"prop{rng.randrange(10 ** 9)}")
                table.insert(keys[-1], 1)
            mean = sum(probes(table, key) for key in keys) / len(keys)
            print(f"    mean probers per successful search at load {load}: {mean:.2f}   (textboook (1 + 1/(1-a))/2 = {(1 + 1 / (1 - load)) / 2:.2f})")

        print("\nB. top K of N scored parlays: ms       N = 100,000 N = 1,000,000")
        items = {}
        for n in (100_000, 1_000_000):
            items[n] = [(rng.random(), i) for i in range(n)]
        assert top_k(items[100_000], 10) == heapq.nlargest(10, items[100_000])
        for name, fn, k in (("MinHeap top_k, K = 10", top_k, 10), ("heapq.nlargest, K = 10", lambda it, k: heapq.nlargest(k, it), 10), ("sorted()[:K], K = 10", lambda it, k: sorted(it, reverse=True)[:k], 10), ("MinHeap top_k, K = 1000", top_k, 1000)):
            print(f"    {name:<44}{ms(fn, items[100_000], k):>12.1f}{ms(fn, items[1_000_000], k):>12.1f}")

        print("\nC. topological sort: ms        V = 10,000  V = 100,000")
        for e in (1, 10):
            dags = [random_dag(rng, v, e * v) for v in (10_000, 100_000)]
            mine = [ms(Graph.topological_sort, g) for g in dags]
            lib = [ms(lambda g: list(graphlib.TopologicalSorter(g.parents).static_order()), g) for g in dags]
            print(f" {'Graph.topological_sort (mine), E = ' + str(e) + 'V':<44}{mine[0]:>12.1f}{mine[1]:>12.1f}")

            print(f" {'graphlib, E = ' + str(e) + 'V':<44}{lib[0]:>12.1f}{lib[1]:>12.1f}")

if __name__ == "__main__":
    main()
