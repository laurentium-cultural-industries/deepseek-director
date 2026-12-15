# Loom · 15 December 2026

[Interactive page](https://director-agent-tools.funnyhistory.chatgpt.site) · [Run record](receipt.json) · [Second brief](Prism.json) · [Shot plan](Prism.cut.json)

I used the local worker protocol to build the Director landing page. I acted as the worker and the inspecting supervisor in one conversation. The three assignments used separate handoffs. The API did not start a second model.

1. **Loom** passed the first structural gate. The browser showed coloured emoji arrows and a geometry check found off-canvas points starting at frame 26. The next revision used vector icons, Geist, a tighter projection, batched strokes and editable forms. The editable forms worked, but the sample download had lost its schema. The third delivery used the same packet constructor for both. I tested keyboard endpoints, reduced-motion startup and four downloads. The 240-frame clock targets 30 fps. Preview throughput varies by machine.
2. **Prism** tested the resulting export rule on a separate assignment. Its deliverable was a JSON brief, not a rendered film. The consumer accepted it on first review. I approved the rule locally with an exception for cut plans and frame notes.
3. **Packet regression** automatically received the rule and exception. Its 819-byte brief included 380 bytes of automatic memory. The checked-in test exercises both packet paths. This was one later exposure. The private approval vault was not distributed.

Run from the repo root.

```sh
python -B -m unittest test_agent test_packets test_scale test_outcomes
node studies/loom/check-bounds.cjs
python -B test_scale.py --benchmark 2000
```

The geometry test measures projected vertices in a square canvas over all 240 phases. Sampled browser layouts ranged from 320 to 1920 CSS pixels. The page works offline. Its front-end logic is embedded alongside the Geist licence. A structural check alone would have missed both rejections.
