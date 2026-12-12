# UI experience checklist

When writing a plan, pick the items that apply and turn them into concrete steps. When checking, go page by page in a phone viewport, item by item; write "n/a" where an item doesn't apply.

## Fast

- **Every action responds at once** (perceived latency): tap or start typing and the page visibly reacts. Example: typing in a search box filters the list as you type.
- **Show the outline while waiting** (skeleton screen): before content arrives, placeholder blocks show the rough layout so it's clear something is loading. Example: on a slow connection, a list page shows card outlines first.
- **Show the result first, let a failed save be retried** (optimistic UI): show what can be worked out on the spot; if saving fails, say so and let the user redo it. Example: a like shows as counted immediately, and if saving fails the page says so and lets you tap again.

## When things go wrong

- **Every state says what's going on** (complete state coverage / empty state): loading, empty and failed each have a message, with a link to the next step when there is one. Example: an empty favorites list says "Nothing saved yet" and links to browse.
- **A failure leaves a way forward** (error recovery): say which step failed and offer something to try right away. Example: if copying a command fails, tell the user to select it by hand.
- **The important things still work offline** (graceful degradation): when the network drops, what can still be done keeps working. Example: after downloading an offline pack, open and use content with the network off.
- **Block obvious mistakes** (error prevention / poka-yoke): disable submitting until conditions are met, and make it visible what's missing. Example: on a form with a required choice left empty, "Confirm" can't be tapped.
- **Easy to undo a slip** (undo over confirm): after an easily reversible action, offer an undo; before a permanent delete, say what will be lost. Example: an archived item can be unarchived from "Archived".
- **Work is saved automatically** (autosave / no lost work): submitted answers and progress save themselves and survive a refresh. Example: fill in half a form, refresh, and what you typed is still there.

## Easy to find

- **Know where a link goes before tapping** (information scent): the name and the text beside an entry let people guess correctly what's inside. Example: a card says exactly which sections it contains.
- **Common actions in view** (progressive disclosure): frequent actions are visible; rare settings open on demand. Example: a phone page keeps "Next" at the bottom and puts sound and archive options under "⋯".
- **Recognize, don't recall** (recognition over recall): put the clues needed to choose next to the options. Example: a week picker marks "This week" and shows start dates for the others.
- **Easy to hit with a thumb** (Fitts's law): frequent buttons are big enough, with enough space between neighbors for one-handed use. Example: tap previous/next week repeatedly one-handed and see whether the picker in between opens by mistake.
- **The main thing is seen first** (visual hierarchy): on arrival, the content to read or the action to take is the first thing seen. Example: on a checkout page, the total and the pay button are found at a glance.

## Stable

- **Loading doesn't push buttons away** (layout shift / CLS): reserve space for late content so a target is still there when the finger lands. Example: open a page on a slow connection and see whether cards already shown get pushed by later content.
- **Updates keep what's on screen** (stable identity): when the page refreshes itself, the item being read and text being typed stay put. Example: half-way through typing a message, switch apps and back; the same conversation and the draft are still there.
- **Works with less motion** (reduced motion): with the system's "reduce motion" setting on, decorative animation is reduced and every entry is still usable.
- **Always a way out** (escape hatch): in full screen or a popup, the exit is easy to find, and coming back lets you continue. Example: leave a step-by-step flow half-way with "×" and continue it later on the same page.

## Words

- **Buttons say what they do** (verb-first labels / one verb per action): one button, one action, clear before tapping. Example: when editing version 2, the button says "Save as v3".
- **The important part first** (front-loading): say the result the user most wants to know, then the details. Example: "Arrives tomorrow", then the time window and the carrier.

Report format for checks: item | pass / problem / n/a | page and location | suggested fix
