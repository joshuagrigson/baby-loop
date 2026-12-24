# Planet Bop
3D dancing-planets format (replaces the flat fruit look for dance videos).
1. `blender/planets.py` models and animates the cast; bump `blender/RENDER` and push to re-render all loops on GitHub Actions (free, public repo) to branch `renders/planets-v1`.
2. `python3 planetbop/audio.py out/audio.wav` writes the original soundtrack. `groove.py` holds every note.
3. `python3 planetbop/video.py --frames FRAMES --out out/v` renders the scenes in `SHOW` (1080p60). Concatenate and mux.
4. `python3 planetbop/extras.py FRAMES OUT` makes the thumbnail and the vertical Short.
Motion rules measured from the genre leader (24 Dec 2026): ~95 BPM, sway once per 4 beats (±7% of width), bob once per 2 beats, 360-degree turns with the face hidden then revealed, parts that lag behind, ~85% black, a new line-up every 15-20 s, a dark breath every 1-2 min.
