# Is FACEIT just a coin flip?
Testing common CS2 gamer beliefs on my own FACEIT match history.

**Izbasarov Isadin** · DSA course project

## Idea
Players repeat the same "rules": don't play tilted, don't play at night,
a full stack wins more. I want to check them on my own matches.

## Research questions
- H1. Do I lose more after a losing streak (tilt)?
- H2. Do I play worse at night?
- H3. Does performance drop in long sessions?
- H4. Does playing with friends / a full stack win more?
- H5. Which maps am I actually good on?

## Plan
1. Collect match history via the official FACEIT Data API
2. Build a clean dataset with engineered features
3. Test the hypotheses and build a simple win-prediction model
