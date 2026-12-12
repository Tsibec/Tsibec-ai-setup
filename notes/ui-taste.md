# UI work: plan details and motion libraries

The general rules are in CLAUDE.md; these are the details.

## Plans and mockups

- Start with a frontend design skill; polish and review with a design-review skill.
- A plan names the colors (hex), fonts, layout and principles.
- Check the plan against `skills/gpt/ui-checklist.md` and turn the items that apply into concrete steps ("show a skeleton screen while loading"). Bring these up proactively; nobody remembers the terms.
- Draw mockups for the real situation: the keyboard covering the bottom half of a phone, the real number of controls.
- The main screen keeps only the core actions; settings go behind a gear or a second panel.

Why: loading a design skill but skipping the plan and the self-review produces something that looks like a default template.

## Motion: effect → library

Pick one or two for the plan, not a pile. Check the library's current docs before using it and pin an exact version. Content-heavy sites get little motion, so they stay fast and the content keeps the attention.

| Effect | Library |
|---|---|
| Timelines, sequenced animation | [GSAP](https://github.com/greensock/GSAP) |
| Lightweight element animation | [anime.js](https://github.com/juliangarnier/anime) |
| Springs and layout transitions in React | [Motion](https://github.com/motiondivision/motion) |
| Chaining CSS keyframes | [Scene.js](https://github.com/daybrush/scenejs) |
| Playing designer-made After Effects animations | [Lottie](https://github.com/airbnb/lottie-web) |
| Hand-drawn, sketchy graphics | [Rough.js](https://github.com/rough-stuff/rough) |
| Round, flat 3D illustrations | [Zdog](https://github.com/metafizzy/zdog) |
| Creative canvas, generative art | [p5.js](https://github.com/processing/p5.js) |
| 2D game graphics, lots of sprites | [PixiJS](https://github.com/pixijs/pixijs) |
| 3D scenes | [Three.js](https://github.com/mrdoob/three.js) |
| Three.js in React | [React Three Fiber](https://github.com/pmndrs/react-three-fiber) |
| 3D particle effects | [three.quarks](https://github.com/Alchemist0823/three.quarks) |
| Smoke or ink following the cursor | [WebGL Fluid](https://github.com/PavelDoGreat/WebGL-Fluid-Simulation) |
| Film-like post effects (bloom, depth of field) | [react-postprocessing](https://github.com/pmndrs/react-postprocessing) |
| Tweak panels while developing | [Tweakpane](https://github.com/cocopon/tweakpane) |
