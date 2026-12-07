# The Blank Canvas

## Demo
Demo Video: <PASTE YOUR YOUTUBE URL HERE>

## GitHub Repository
GitHub Repo: https://github.com/Rxd5816/The-Blank-Canvas

## Description
The Blank Canvas is a story game made with Python and pygame. Lord Edmund, a diplomat, is dragged away from his wife Rosalind by soldiers when war breaks out. The borders close, his letters never reach her, and she slowly withers away waiting for him. Years later he is finally allowed home to a mansion covered in dust. He wanders into the garden where Rosalind used to paint and finds every flower has turned gray. The player's goal is to bring her colors back.

The player walks Edmund around the mansion hall with the arrow keys or WASD and presses E at a door to enter a room. Every room has a different puzzle and rewards a color:

- **Study:** decode Rosalind's last letter. A coded alphabet strip is shown on screen and the player types the real word (a Caesar cipher built with a string loop).
- **Library:** click the right book. A clue is picked at random from `clues.txt` and names the color of the book that hides the key.
- **Kitchen:** a memory game. Paint pots flash in a random order and the player repeats the pattern.
- **Gate:** a rock-paper-scissors duel against a guard (Stone, Canvas, Shears). It needs the key from the library.
- **Atelier:** mix two paints (red + yellow, red + blue) to make orange and purple. It needs red, yellow and blue first.

The most important visual is the aerial view of the garden. It is a grid of 60 flower beds drawn with pygame shapes. Every bed belongs to one of six colors, and when the player finds a color, all the beds of that color fade smoothly from gray into color. The hedge turns green, the fountain turns blue, and a small version of the garden is always visible in the top corner of the screen. When all six colors are found, the full garden is shown, the ending story plays, and the finished garden is saved as `garden.png`.

## Files
- `src/project.py` - the whole game. It has `main()` and helper functions such as `caesar_encode`, `judge_rps`, `mix_colors`, `assign_beds`, `draw_garden`, `save_inventory`, plus a `Game` class with one set of event/update/draw methods for each screen.
- `src/clues.txt` - clue sentences for the library, one per line. `{color}` is filled in at runtime.
- `src/inventory.csv` - created while playing. It saves the items the player has found so the **Continue** button on the title screen works.
- `requirements.txt` - the one library needed (`pygame`).
- `tests/test_project.py` - small pytest tests for the cipher, rock-paper-scissors, paint mixing, CSV saving and the garden layout.

## How to Run
```
pip install -r requirements.txt
python src/project.py
```

## Design Considerations
I wanted the game to be visual and not just text, so every scene is drawn with shapes and every choice is clicked or walked to. The game is organized as states (title, intro, hub, one per room, garden, ending), and each state has its own event, update and draw method so rooms are easy to add. The garden stores "progress" for each color between 0 and 1, so the colors fade in instead of popping in. The rooms are gated on purpose (key before gate, three paints before the atelier) so the player has a reason to walk back and forth.

## Future Improvements
- Add sound effects and quiet music, with a piano melody that gets fuller as more color returns.
- Replace the shape drawings with hand-painted art or sprites.
- Add more rooms and puzzles, and a flower the player can plant in each bed.
- Add a diary the player can read to learn more about Rosalind.
