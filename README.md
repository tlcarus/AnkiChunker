
This is an Anki addon that dynamically adjusts new card counts based on the distance between the current top new card and the next marked card in the deck. The addon only applies to decks containing a tilde (~) in their name.

How it works:
   - Checks if a decks name contains the configurable trigger string (default: "~")
   - Calculates new card count as the difference between top new card's `ord` and next marked card's `ord`
   - Unsuspends everything from the top card to the next marked card once a day, keeps every other card in the deck suspended

Why use it?
When I was using the KOFI method anki decks for verb conjugation practice the cards were meant to be learned in chunks, all the conjugations for each verb, but these chunks were different sizes for irregular verbs, so setting a fixed daily count for new cards didn't really work, manually setting the newcard count every day was cumbersome, and setting the newcard count to max just messed up my total count. This addon automatically dishes out all the cards up to the next marked one every day. So for example if you create a deck from a series of notes on different chapters that should each go together, you could mark (ctrl/cmd+k) the first card of each chapter in the browser and do a chapter a day.