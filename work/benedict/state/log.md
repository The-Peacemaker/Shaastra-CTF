# Event log

Append timestamped entries during the event. One line per meaningful action:
what was tried, the exact command, and the result. This feeds the final writeups.

Format: `HH:MM IST — <challenge> — <action> — <result>`

- 19:52 IST — setup — repo initialised on main, private remote linked, hooks enabled (pre-commit size guard, pre-push public-repo guard), toolkit added and self-tested (45/45), pushed to private repo.
- 20:20 IST — prep — browser MCP verified http://34.14.161.157/ (rCTF, 'Shaastra CTF Prelims Round 2', HTTP 200, session logged in; tab closed after check); env_check.py — 37/62 binaries, 10/16 python packages.
- 21:16 IST — misc/Torsion — instrumented interpreter, extracted 4-pass mod-251 transform, inverted passes to recover flag, verified Correct! locally — Shaastra{s3lf_r3wr1t1ng_0pc0d3s} (platform already 9/16 by then)
- 21:16 IST — web/Laggy Tetris — submitted earlier (see solver/live.py log) Shaastra{n3v3r_g0nn4_g1v3_y0u_4n_I_p13c3}
- 21:34 IST — osint/Scan Mania — carved ext4 partition (debugfs rdump), HEIC photos: window.png metadata 5x-base64 -> Shaastra{Th!s_1s + flag photo handwritten _the_fl@g} — submitted Shaastra{Th!s_1s_the_fl@g}
- 21:34 IST — web/Aetherion Dynamics — /graphql introspection (debug surface left on), updateMetadata debug_mode=true -> promoteToManager -> companySecret — Shaastra{Wh1ch_D3v_L3ft_D3bug_M0d3_F1r3_H1m}
- 21:34 IST — web/404 — JSON injection in ticket note (duplicate visibility key) -> staff vault token -> /api/vault/me own_flag — Shaastra{th353_4r3_n0t_th3_p4g3s_y0u_4r3_l00k1ng_f0r} (already submitted by teammate)
- 21:34 IST — osint/Every Clue Counts — Target slogan + REC# store 1375 -> 900 Nicollet Mall — Shaastra{900_NICOLLET_MALL} — TEAM 16/16
