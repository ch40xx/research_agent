# Critic Details: what was new and what broke

## New
- Split-and-mark: the model marks narrow Details, a fixed code rule derives the Verdict, and a digit-token coverage check guards the split.
- A ship gate with the bar set before any run: up to 3 dev runs to tune, then one holdout run that is never re-run, and a written plan for both pass and miss.

## What broke
- Holdout miss on false rejects (6/29, bar 3). Every one was the 9B Critic misreading: text the Evidence states marked not stated, or a Detail invented from the Evidence.
- The version leak survived prompt fixes: the Critic puts the version inside a Detail it marks stated, so the coverage check is satisfied by the copy, not by a check.
- Dev runs at n=14 are noise: at temperature 0 a prompt edit still moves unrelated rows both ways, and the one false reject a prompt example "fixed" was the row the example came from.
- Reading the holdout misses turns it into a design input; the next gate needs fresh labelled rows.
