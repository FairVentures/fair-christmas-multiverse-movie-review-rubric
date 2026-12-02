# Contributing to the Multiverse 🎄

Every Judge can shape the rubric. That's the whole point. There are just two doors into the same room.

## 🛋️ The Couch door (no GitHub needed)

Got an idea mid-movie? A new violation, a category that isn't pulling its weight, a joke that needs punching up?

- Use the **💡 Got an idea?** box on the Ballot Box, or
- tell the Keeper of the Canon (John).

That's it. Your idea gets written up as an issue here, and you get the credit in the [Hall of Elves](HALL_OF_ELVES.md).

## 🗳️ Ideas for the Ballot Box itself

The same box takes ideas for the *page* too: "I wish I could score on my own phone," "the Leaderboard should
show…," anything about how couch night works on the Ballot Box. Pick **🗳️ Something about this page** and say it
in plain words.

Those ideas get filed in the private Ledger, where the Ballot Box lives, not here. The Keeper decides what gets
built, and every change is tried on a test copy before it goes live. They earn a spot in the
[Hall of Elves](HALL_OF_ELVES.md) too, in the Ballot Box wing.

## 🧝 The Workshop door (for the git-inclined)

1. Open an issue with the **📜 Propose an Amendment** form, or jump straight to a pull request.
2. Edit [`rubric/rubric.yaml`](rubric/rubric.yaml). It's the only rubric file you edit by hand.
3. Bump `version` in `rubric.yaml` (see the rules below) and add an entry at the top of [CHANGELOG.md](CHANGELOG.md).
4. Rebuild the readable rubric and the printables:
   ```sh
   pip install pyyaml jsonschema playwright
   python scripts/build_rubric.py
   python scripts/build_printable.py      # needs Chrome; add --chrome PATH if Playwright can't find it
   ```
5. Credit the idea in [HALL_OF_ELVES.md](HALL_OF_ELVES.md), whichever door it came through.
6. Open the pull request. A check runs on every change and fails if `rubric.yaml` breaks the rules, or the built
   files or printables are out of date. (Can't run Chrome? Say so in the pull request and the Keeper will build the
   printables.)

## 🔢 Versioning (SemVer)

The version tells you one thing: **can scores from two versions be compared directly?**

| Bump | When | Examples |
| :-- | :-- | :-- |
| **MAJOR** (6.x.x → 7.0.0) | Old and new scores aren't directly comparable, or the ballot changes shape | Adding or removing a category, changing the 1–10 scale, changing how chaos is counted, changing the tiers |
| **MINOR** (6.0.x → 6.1.0) | Something added that doesn't change old scores | A new violation (still capped at +5), a new Vibes question, a new platform or beverage option |
| **PATCH** (6.0.0 → 6.0.1) | Words and polish | Jokes, typos, rewording a band description without changing what it means |

Every ballot records the version it was scored on, and the Leaderboard compares movies by percent of the max score,
so a MAJOR change never breaks old scores. The one rule that reaches back is the 🧾 Tinsel Tax: it counts for every
ballot with a Christmas Spirit score, whichever version it was scored on.

## 🗳️ How a change becomes canon

- **PATCH and MINOR:** the Keeper of the Canon reviews and merges.
- **MAJOR:** goes to the **Multiverse Council**, which is John & Christina. Quorum is one couch. Voting closes when
  the popcorn runs out.
- Everyone else's ideas still come in through 💡 Got an idea? (or straight to the Keeper), and every idea that makes
  it into the rubric earns a spot in the [Hall of Elves](HALL_OF_ELVES.md).
- **Write-in violations promote themselves:** once 3 different Judges have written in the same "Tonight's Violation,"
  it joins the official list in the next MINOR release.

## 🚀 Releases

1. The Keeper merges the change and tags the release (for example `v6.1.0`).
2. The Ballot Box gets the new version, and its Print links point at the new printables. (The old Google Doc retired
   at v5.2. This repo is the rubric now.)

## 🔒 What lives where

This repo is public and holds only the rubric. Scores, Judges' names and hot takes live in a separate, private Ledger.
Please don't put anyone's scores or full names here.
