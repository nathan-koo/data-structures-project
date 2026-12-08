# Data Structures Final Project | Fall 2026 | Koo

Correlated pro football prop parlays with pricing from a dependency graph. 

Instead of treating sportsbook parlays as independent legs, SmartParlay models dependencies: a QB's passing yards, his receivers' yards, and the team total are not independent. SmartParlay creates a dependency DAG based on how often one prop hits above when another does, and ranks each two- to four-leg parlay of overs by expected value against the book's independent price.

| file | what |
|---|---|
| bootstrap.py | three course structures the app runs on, each extended based on a homework: HashTable (HW06, zyBook 7.4-7.6), MinHeap + top_k (HW09, 10.1-10.6), Graph with Kahn's topological_sort (HW10A/10B, 11.3-11.17); run against dict, heapq and graphlib |
| smartparlay.py | the app: 7 functions build on top of those three classes |
| test_smartparlay.py | 13 tests, which I got help on with here |

<img width="2226" height="1200" alt="image" src="https://github.com/user-attachments/assets/8f08f5e3-4c11-4190-9f91-8112ee693169" />

## Run it

make demo        # synthetic KC @ BUF fixture, 22 props, 40 games of box scores
make real        # NYJ @ KC Week 9 2026, real box scores, placeholder player lines
make test        # 13 tests
make bootstrap   # timings

### make demo

<img width="1408" height="532" alt="image" src="https://github.com/user-attachments/assets/2e3932bc-1f6e-413f-899e-76ad99e12fe0" />

22 props, 19 edges, 9,086 parlays scored. The top parlay stacks the QB's passing yards and completions, his tight
end's receptions and his running back's receiving yards: book says 8% while the model says 31%, EV +285%.

### make real

<img width="1286" height="354" alt="image" src="https://github.com/user-attachments/assets/9660e271-ff11-479f-84fa-eef3af01a6fe" />

### make test

<img width="1414" height="314" alt="image" src="https://github.com/user-attachments/assets/10f42776-aae7-43a2-a117-968970e467e9" />

### make bootstrap

<img width="1250" height="1300" alt="image" src="https://github.com/user-attachments/assets/ebbc1fa4-88ce-47f9-bc06-12e1dd26e97f" />

## The model

Math: counting, fractions, one minus, one plus, one product and one /.

1. Each prop's probability is the book's. P(over) = risk / (risk + win)
2. For two props of the same team, count how often the second went over minus how often it went over overall. and if that lift is significant.

A parlay is walked in topological order; each leg is the book's number plus the lift from its strongest
   earlier parent

Ex: a TE's receptions went over in 42% of games, but in 79% of games where the QB's passing yards
also did. Lift +0.36, so 0.545 becomes 0.906 in a parlay with passing yards.

## Where each structure does its job

| structure | class | in the app | why |
|---|---|---|---|
| hash table | HashTable: linear probing, locate/insert / lookup / resize | indexes every prop by id | O(1) average lookup |
| graph | Graph: adjacency lists, children[u] and parents[v] = {u: weight} | one vertex per prop, one edge per lift | the dependency structure is the model |
| topological sort | Graph.topological_sort: Kahn's, in-degrees and a queue | parlays are walked in this order, parents before children | O(V + E), detects a cycle |
| heap | MinHeap with peek and replace_min | top_k keeps the K best of 9,086 parlays | O(N log K) vs O(N log N) for a sort |

## Data

* Some is pulled from live data, but most is PS1 or added to create synthetic.

<img width="2134" height="1058" alt="image" src="https://github.com/user-attachments/assets/813ae58a-aa49-4055-969c-6c60c99ab158" />

## Bootstrap: homework extensions timed against the library

make test checks each class against the library on seeded random inputs; make bootstrap times them on the app's workload.

| block | compared with | measured |
|---|---|---|
| A HashTable (HW06) | dict | 100k lookups, n = 10k / 100k: dict 6 / 11 ms; mine 59 / 65 at load 0.5, 111 / 118 at load 0.9. Mean probes 1.50 / 2.17 / 5.23 at load 0.5 / 0.7 / 0.9, textbook 1.50 / 2.17 / 5.50 |
| B MinHeap + top_k (HW09) | heapq.nlargest, sorted() | K = 10, N = 100k / 1M: mine 22 / 217 ms, heapq 5 / 49, sorted() 59 / 1039; K = 1000: 42 / 304 |
| C Graph.topological_sort (HW10A/10B) | graphlib | V = 10k / 100k: mine 6 / 94 ms at E = V, 26 / 425 at E = 10V; graphlib 31 / 602 and 76 / 1585 |

## Tests

The odds formula; load; lift by hand, including missed games; the chain == the product when legs are independent, a child gains exactly its strongest parent's lift. main prints. Each class against dict, heapq, graphlib; probe wrap-around, full table, resize, heap invariant. For further color: 13 unit tests; 8 check the model against simple arithmetic: the odds formula. 5 check the three classes vs. library as an oracle on seeded random inputs: think HashTable vs dict, MinHeap vs heapq, and topological_sort vs graphlib.

/ Got rid of the old text I made for the add.py

