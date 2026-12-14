# Unverified claims

Guesses and claims not yet proven in the user's tenant. Never treat these as rules. When Studio confirms one, move it to `findings.md` with the date.

## From the tutorial video

Source: https://www.youtube.com/watch?v=u1r6xc6mLZg (2026-12-08).

- A `.msapp` never carries data sources. Add them by hand in Studio after import.
- Studio refuses an App node in a paste, so sample data rides inside each screen.
- Every fix goes into the Live YAML. If a `.msapp` is used, rebuild it after each change.
- Pinned control versions that the tenant lacks fail a paste. (Related finding: real apps do write versions.)

## From this project

- Docs-only properties not yet pasted: text input `Type`, `Default`, `Required`, `DisplayMode`.
- `GroupContainer@1.5.0` works in new screens, but it was not copied from a fresh Studio screen. Ask the user to add a container and copy it to confirm the current version.
