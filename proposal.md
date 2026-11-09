# The Blank Canvas

## Repository
https://github.com/Rxd5816/The-Blank-Canvas

## Description
The Blank Canvas is a text adventure game in Python about a wealthy aristocrat who is sent abroad as a diplomat to get aid during a war, and comes home years later to find his wife gone and his mansion covered in dust. He wanders into the garden where she used to paint and finds it has lost all its color, and the player must find colors to bring it back, which is relevant to digital arts because an aerial image of the black-and-white garden fills with color as the game goes on.

## Features
- Story introduction
	- The game starts with printed text about the couple split apart by war, the husband stuck abroad when the borders closed, and his return to the empty mansion and the colorless garden.
- Random clues
	- Clues are saved in a text file and picked with the random module.
- Inventory of colors and tools
	- Items are saved in a CSV file and updated with functions.
- Secret code puzzle
	- The player decodes a hidden message using string loops, like a cipher.
- Guard battle
	- The player picks a move against a random choice and conditionals decide the winner.
- Room menu and game loop
	- A while loop with input() lets the player move between rooms.
- Aerial garden image
	- Pillow draws a black-and-white garden made of flower beds and fills more beds with color each time the player finds a new color.

## Challenges
- Learning how to plan the rooms so the game loop works without bugs.
- Learning how to draw and recolor a garden image with Pillow.
- Learning how to split the game into functions so the code is easy to read.

## Outcomes
Ideal Outcome:
- A complete text adventure with a story, random clues, an inventory, a cipher puzzle, a guard battle, and a garden image that fills with color as the game goes on.

Minimal Viable Outcome:
- A working game with three rooms where the player collects colors and a garden image is saved with the colors filled in.

## Milestones

- Week 1
  1. Create the GitHub repo and README.
  2. Write the story, rooms, and random clue function.

- Week 2
  1. Build the room menu and game loop.
  2. Add the inventory CSV.

- Week 3
  1. Add the cipher puzzle and guard battle.
  2. Draw the black-and-white garden and make it fill with color.

- Week 4 (Final)
  1. Test the game and fix bugs.
  2. Clean up the code and finish the README.