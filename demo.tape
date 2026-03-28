# SnowPulse Demo — rendered with VHS (https://github.com/charmbracelet/vhs)
# Run: vhs demo.tape

Output demo.gif

Set Shell "bash"
Set FontSize 14
Set FontFamily "JetBrains Mono"
Set Width 860
Set Height 480
Set Theme "Dracula"
Set Padding 20
Set TypingSpeed 60ms
Set PlaybackSpeed 0.8

# ── 1. Show themes ─────────────────────────────────────────────────────────────
Type "python snowpulse_status.py --show-themes"
Sleep 400ms
Enter
Sleep 2s

# ── 2. Show config ─────────────────────────────────────────────────────────────
Type "python snowpulse_status.py --config"
Sleep 400ms
Enter
Sleep 2s

# ── 3. Switch to ocean theme ───────────────────────────────────────────────────
Type "python snowpulse_status.py --theme ocean"
Sleep 400ms
Enter
Sleep 1.5s

# ── 4. Show the one-line status bar output (the star feature) ──────────────────
Type "python snowpulse_status.py"
Sleep 400ms
Enter
Sleep 2s

# ── 5. Switch to neon theme, show status again ────────────────────────────────
Type "python snowpulse_status.py --theme neon"
Sleep 400ms
Enter
Sleep 800ms
Type "python snowpulse_status.py"
Sleep 400ms
Enter
Sleep 2s

# ── 6. Show all colors ─────────────────────────────────────────────────────────
Type "python snowpulse_status.py --show-colors"
Sleep 400ms
Enter
Sleep 3s

# hold on final frame
Sleep 2s
