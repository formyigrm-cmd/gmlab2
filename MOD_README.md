# GM Lab — 2K League mod (Patch 1.3)

Default league = the 30 rosters in your "2K League Roster Database" Google Sheet (316 players). Run it as always: `python server.py 8765`.

## How the 2K ratings were translated (build_2k.py)
2K ratings are not GM Lab ratings. Every player is first turned into a per-game stat line, and GM Lab derives all of its ratings from that line (same path the real-data leagues use).
- **Shape of the line from the letter grades.** INS / MID / 3PT set the shot mix, 2P%, 3P% and free-throw rate. PLAY sets assists, REB + height set rebounds, PER D / INT D / ATHL set steals and blocks, IQ nudges efficiency.
- **Volume from overall.** OVR sets scoring volume and the minutes order inside each team (OVR 99 ~ 31 ppg; a non-scorer with a high overall carries less volume).
- **Displayed overall** = the sheet overall mapped to the GM Lab scale (99 stays 99, 80 -> 70, 67 -> 51).
- **League totals** scaled to NBA-like totals (114 pts, 44 reb, 26.5 ast per team). Relative strength between players and teams is kept.
- **Team strength:** each team gets a target record from its minute-weighted roster strength (sheet OVR), and `tools/fit_team_adj.py` nudges defensive ratings so simulated records follow.
- **Engine calibration:** `tools/calibrate_players.py` fits per-player multipliers so the engine reproduces each translated line.

## What is copied vs. made up
Copied exactly: names, teams, positions, heights, weights, ages, jersey numbers, archetype/badges/POT (stored on the player, not used by the engine).
Made up (the sheet does not have them): stat lines (a translation), a placeholder coach for every team, pace (99 for all), team colors/cities (real NBA ones). Nationalities are not in the sheet, so everyone shows USA; Team World in the All-Star game is filled with the next-best players.

## Roster sizes
Sheet rosters are 9-12 players (Hawks 18). Nothing was invented to pad them. In GM mode, AI teams top up from free agents; in Season mode teams play as listed, so injuries to thin teams stretch their minutes.

## Patch 1.3
- Usage-system fix: auto usage is now expressed in engine terms so stars keep their baseline scoring (tests/usage_test.py U19).
- All-Star Team World always fields a full team.
- tools_usage_cal.py regenerates data/usage_cal.json after you change data/league.json lines.

Tests in tests/ were written for the fictional-NBA mod (team codes like KC); they are not valid for this league except usage_test-style checks adapted to it.

## Measured results (simulated seasons, usage off / on)
- Scoring 115.4 / 115.3 points per team (NBA-like); player scoring within ~1.2 ppg of the translated lines on average.
- Best record LAL (sheet's strongest roster), worst POR (sheet's weakest). The thin 9-man teams (PHX, POR) are the weakest in the sim; expect them to finish near the bottom.
- Known limits: a few high-usage stars on weak teams still run hot in the sim (the usage system inflates weak-cast stars on purpose); sheet rosters are thin, so injuries hurt them more than a 13-man NBA roster would.
