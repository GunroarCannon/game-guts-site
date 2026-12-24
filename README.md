# Game Guts, the website

An interactive version of Gunroar's game design field guide: both books, Volume One and Volume Stampede GP, as web pages.

- Every chapter is its own page, with the speech-bubble cast, the code listings and the diagrams.
- **Lesson finder** for each volume: search, sort and filter lessons by how hard they are, how much they pay off and where they apply.
- **Playground**: a dungeon generator you can roll (rooms, minimum spanning tree, extra loops, critical path) and a fixed-timestep demo.
- Tier lists you can drag around, and screenshot rows you can switch between.

The site is plain HTML, CSS and JavaScript, with no build step to serve it. It's set up for GitHub Pages from the root of `main` (there is a `.nojekyll` file).

The pages are generated from the book sources with `tools/gen.py`. The books' inspiration wall and their reference pictures from other games, films and artists are left out on purpose, because those pictures belong to other people.
