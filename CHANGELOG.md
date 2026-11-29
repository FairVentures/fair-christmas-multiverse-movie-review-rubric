# Changelog

Every version of THE Official Watch-A-Long Rubric. Newest first.

The rubric uses [Semantic Versioning](https://semver.org/) from v6.0.0 on (the rules are in
[CONTRIBUTING.md](CONTRIBUTING.md)). Versions before that were numbered by vibes, so they're listed here
with their closest SemVer number. Their dates come from file timestamps and the 2025 score log.

## [6.1.0] - 2026-11-29 · The Back-of-the-Scorecard Amendments

Three ideas scribbled on the back of an *A Cinderella Christmas Ball* scorecard, now canon.

### Added
- **A 10th violation:** The “small town” folks are written to look stupid. (Chaos is still capped at +5.)
- **Filter Check** in the Vibes Check (pick any): Gold Filter, Face Softening, Unfiltered. For movies that look
  like they were shot through a glass of champagne.
- **Who Were We Laughing At?** in the Vibes Check: The Jokes, The Movie, Both, Nobody. Comedy still scores the
  laughs. This says whether the movie meant them.
- **Printables, built from the rubric:** the Couch Card (one sheet per couch per movie, both sides, room for 6 Judges)
  and the Cheat Sheet (every category's guide on one page). Linked from the Ballot Box. Phones down, pencils up.
  The check now fails any version that ships without them.

### Retired
- The Google Doc rubric, at v5.2. This repo, the Ballot Box and the printables replace it.

### Why it's a MINOR
- The filters and the laughs went into the Vibes Check, so no score moves and 6.0.0 ballots compare directly with
  6.1.0 ones. (Nearly every one of these movies has a gold filter. As a violation it would be a free +1.)
- Splitting Comedy into two categories would have changed the max, which is a MAJOR for the Multiverse Council.

### Unchanged
- The same 13 categories, 135-point max and verdict tiers (108 / 86 / 65).

## [6.0.0] - 2026-11-29 · The Communal Edition

The Multiverse goes communal: any number of Judges, any number of crews, each on their own couch.

### Changed (breaking)
- **Ballots are built around a Viewing:** one crew, one couch, one movie, one night. A couch can hold any number
  of Judges, and every Judge scores every category. The two fixed "John | Christina" slots are gone.
- **Chaos is counted once per couch**, and the bonus goes on every Judge's score from that couch.
- **The rubric now lives in [`rubric/rubric.yaml`](rubric/rubric.yaml).** The readable rubric, the ballot and the
  printouts are all built from it.

### Added
- **Tonight's Violation:** a write-in slot on every ballot. It counts +1 toward chaos (still capped at +5). Once
  3 different Judges have written in the same one, it joins the official list.
- [CONTRIBUTING.md](CONTRIBUTING.md): the two doors, SemVer rules, and how the Multiverse Council votes.
- [HALL_OF_ELVES.md](HALL_OF_ELVES.md): who proposed what.
- A "Propose an Amendment" issue form, a pull request template, and a check that runs on every change.

### Unchanged
- The same 13 categories, 9 violations, 135-point max and verdict tiers (108 / 86 / 65) as v5.2.

## [5.2.0] - 2026-11-28

### Fixed
- The totals now match the 13 categories: 130 base, 135 final.
- The verdict tiers scaled up to match (108 / 86 / 65), and 80 no longer belongs to two tiers.
- The Believability score line is regular text, not a heading.

### Added
- The chaos rule says it out loud: one count per movie, added to both scores.

## [5.1.0] - 2025-12-14

### Changed
- Rebranded as **THE Official Watch-A-Long Rubric**. *One Movie. Two Opinions. No Survivors.*
- Renamed the verdict tiers: Certified Cozy Classic™, Wait…That Was Actually Good?, Background While Wrapping,
  and Coal, But Festive Coal.

### Added
- **Believability / Logic Tolerance**, the 13th category. (The totals forgot to update. See 5.2.0.)
- Most Unhinged Moment, Hot Takes, and the Vibes Check.

## [4.0.0] - 2025-12-14

### Added
- The chaos list grew to 9: too many bakeries, "I forgot what really matters," and the child who delivers wisdom
  like a 900-year-old monk. *(This version's document wasn't kept.)*

## [3.0.0] - 2025-12-14

### Added
- The "Fair Holiday Movie Scorecard": 12 categories, a 6-item chaos checklist worth up to +5, and verdict tiers at
  110 / 90 / 70.

## [2.0.0] - 2025-12-13

- Scored *A Christmas Prince*. No chaos bonus yet. *(This version's document wasn't kept.)*

## [1.0.0] - 2025-12

- Lost to the ChatGPT mists.
