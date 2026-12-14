# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)
![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/funtoons/loaf-robot-20261214-v1/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/funtoons/loaf-robot-20261214-v1/reward.svg)

Entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7):
a tiny flour-dusted kitchen robot hoists its first lopsided sourdough overhead
like a trophy — one glowing eye wide, the other squinting with pride — while
the loaf's sagging end droops off the board, one drip from disaster.

`main.py` is a deterministic, offline, stdlib-only flat-vector renderer
(struct + zlib PNG encoder, no Pillow). It draws at 2x, box-downscales, and
writes a 1024x1024 PNG to `/output/entry.png`. Two runs are byte-identical.

Run: `python3 main.py`
