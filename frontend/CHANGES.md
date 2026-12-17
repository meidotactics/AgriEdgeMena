# CHANGES — Figma ↔ code alignment pass

## Fixed (matches the .fig)
- **Disease page**: added 3-step stepper + subtitle + helper/notes (AR copy from Figma); selected-photo state now shows file name, size, "Staged" chip and the "staged locally" message.
- **Bottom dock**: three equal pill buttons (radius 9999), ← / → arrows mirrored in RTL; lone "Continue to Disease Classification" is full width.
- **N16–N19** are bypassed (and cleared) when N01 = No, per the Design System.
- **W15** is its own always-visible section (not inside the collapsed Additional Conditions).
- Summaries read "Loamy soil" (watering context card, final submission).
- **Cards**: shared-context card, Section A/B/C cards, W15 card (white, r=20, stroke, shadow-sm); stepper inside a card; option rows `#F1F5EF` r=16.
- **Typography**: page titles 26px on all screens; section titles 17px Plus Jakarta; question prompts Plus Jakarta 15px; app bar 13px; step counter 12px JetBrains Mono.
- **Colours**: body/secondary text `#414845`; chip/banner text on `#012016` / `#4B2800` / `#93000A` (all taken from Figma, added as tokens).
- Results QA switcher now shows the design's reference mock (watering need + Mg pattern); the automatic state still uses the real answers.
- Rule `RULE-W-04` now requires midday wilting (W05) as its text says.

## Bugs found while testing
- Hiding N02–N08 after choosing N01 = No lagged one rerun behind the click (flag was read before the widget updated).
- Stale widget state: re-revealed W05/W07/N02–N08/N05 reused an old value after being hidden; answers *and* widget keys are now cleared (`components.clear`).

## Not changed (needs a design decision)
- Yellowing visual guide position (Figma: above N03, N05 right after it; code: below N03, N05 after N04).
- Separate "Possible Magnesium (Mg) Pattern" card on Results; validation-error banner at page top with "SECTION 03 · VALIDATION ERROR" label.
- Visual-guide illustrations are still text (export the vectors from Figma into `assets/`).
- Figma-internal inconsistencies: EN vs AR Disease frames, Typography specimen (22/20px) vs screens (26px), W08 location in the Design System text.
