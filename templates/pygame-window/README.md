# Pygame Window

The smallest pygame program that works: it opens a 640×480 window and keeps it open until you close it. Copy it to start a new game.

## Run

```bash
pip install -r requirements.txt
```

```bash
python pygame_window.py
```

## What to add next

The loop only handles the quit event. Most games then add:

1. A `clock = pygame.time.Clock()` and `clock.tick(60)` in the loop to cap the frame rate.
2. `screen.fill(...)`, then your drawing, then `pygame.display.flip()` every frame.
3. Keyboard input with `pygame.key.get_pressed()`.

See `games/codes-and-curses/main.py` for a version that already does steps 1 and 2.
