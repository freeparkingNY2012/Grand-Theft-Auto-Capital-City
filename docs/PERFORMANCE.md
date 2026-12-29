# Performance budgets (provisional)

These are targets until the bench (task 14) measures them on the GPU machine. Change a number only with a measurement in the commit message and in docs/LOG.md.

| Tier | Frame target | Draw calls | Triangles | Pack cache |
|---|---|---|---|---|
| low | 33 ms | 2,500 | 2 M | 512 MB |
| medium | 16.7 ms | 4,000 | 4 M | 1 GB |
| high | 16.7 ms | 6,000 | 8 M | 2 GB |
| ultra | 16.7 ms | 8,000 | 12 M | 3 GB |

Main-thread work per frame: pack commit at most 2 ms; streaming decisions at most 0.2 ms. No single frame over 50 ms during normal driving.

The sandbox has no GPU. Sandbox numbers are a regression signal only.
