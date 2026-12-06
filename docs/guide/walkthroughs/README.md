# Video walkthroughs

Scripts for short videos, with a screenshot per scene. Regenerate after UI changes:

```
cd e2e && npx playwright test walkthrough.spec.js
python scripts/walkthrough_scripts.py
```

- [Book a rental online](book-online.md): 5 scenes, about 40 s
- [Find what is free for a date](find-availability.md): 2 scenes, about 18 s
- [Look up a booking and see what is due](look-up-booking.md): 3 scenes, about 24 s
