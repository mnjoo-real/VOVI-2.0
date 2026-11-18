Session simulation (CAM++, Zeroth test, 10 speakers: 3 enrolled with one full utterance, 7 unknown;
70 turns of 1.5-4 s random crops in random order; seed 1)

| enrolled / session threshold | enrolled acc | unknown -> wrong enrolled name | unknown cluster purity | clusters (true 7) |
|---|---|---|---|---|
| 0.40 / 0.40 | 0.90 | 0.61 | 0.84 | 6 |
| 0.50 / 0.45 | 0.90 | 0.12 | 0.90 | 9 |
| 0.55 / 0.45 | 0.90 | 0.00 | 1.00 | 8 |
| 0.60 / 0.50 | 0.90 | 0.00 | 1.00 | 9 |
Chosen: 0.55 / 0.45 (vovi_hud/speaker.py)
