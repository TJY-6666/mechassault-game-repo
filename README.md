# RIFTGUARD

A short, original third-person mech game for Windows. All six campaign missions are available from the start. The game also has endless survival, two-player co-op and first-to-three local duels.

## Kit Fox workshop

The wasteland Kit Fox walk cycle is a separate animation study. The playable build still uses Rook, Kite, Anvil and Vesper.

- [12-second walk review with sound](art/KitFox/Walk/KitFox-Walk.mp4) · [Blender rig](art/KitFox/Walk/KitFox-Walk.blend) · [Animated GLB](art/KitFox/Walk/KitFox-Walk.glb)
- [中文项目交接与新对话提示词](HANDOFF.md) · [Rebuild the walk](tools/kf-walk/README.md)

To generate the local 3D viewers, run `npm ci` followed by `npm run viewers`. Open `art/KitFox/Walk/Inspect.html` for slow motion, free orbit and frame stepping.

## Start playing

Extract the ZIP if you received an archive. Open **RIFTGUARD.html** in Edge or Chrome on your computer. The HTML contains all game code, 3D models, fonts and sounds. It runs offline and requires WebGL 2. If you built the optional Windows launcher, double-click **RIFTGUARD.exe** to open the game in an Edge app window.

Start with **Rook** and press **Deploy** to enter Dust Line. Hold right click to track the nearest visible threat in front of you and left click to fire. Release the trigger to cool down. Switch to weapon 3 for long sightlines and use the shield when exposed.

Select **Operations** to change mission or mode. Choose **Local co-op** and a second mech for two pilots on one screen. The first connected standard gamepad controls pilot 2 in split-screen or pilot 1 when solo. Shared keyboard controls also work, subject to the keyboard's simultaneous-key limit. In co-op, move within nine meters of a disabled partner to reduce their reboot time from 30 seconds to about three. A simultaneous team wipe ends the mission.

## Controls

| Action | Pilot 1 | Pilot 2 | Standard gamepad |
| --- | --- | --- | --- |
| Move | WASD | Arrows | Left stick |
| Look | Mouse | I J K L | Right stick |
| Fire | Left click | U | RT |
| Track a target | Hold right click | O | LT |
| Switch | 1, 2, 3, wheel, Q | Y | Y or bumpers |
| Jump jets | Hold Space | N | A |
| Dash or ram | Left Shift | Right Shift | B |
| Special | E | H | X |
| Pause | P or Esc | P | Start |

Use **F** for fullscreen and **M** to toggle sound. If mouse capture is unavailable, hold the middle button and drag to aim. Solo keyboard controls also include the arrow keys for aiming, R for firing and C for tracking.

## Combat

| Frame | Role | Special system |
| --- | --- | --- |
| Rook | Balanced mid-range mech | Aegis shield cuts damage by 90% for four seconds |
| Kite | Fast scout with the longest jump time | Phase cloak hides you from tracking until you fire or five seconds pass |
| Anvil | Slow, heavily armored siege platform | Hull forge repairs up to 25% armor while halving incoming damage |
| Vesper | Long-range precision mech | Cold surge clears heat and suspends heat gain for five seconds |

Each frame has three weapon slots. Check **Field guide → Combat systems** for the selected frame's abilities. Weapon groups have separate firing delays and share a heat meter. Thrust pauses normal cooling and adds 13 percentage points of heat per second. Release the jets and stop firing to cool down. Overheating locks fire and jet thrust until heat drops below 33%.

Pick up gold chevrons to upgrade the selected weapon up to level three. A green cross repairs armor and clears heat. Weapon upgrades last for the current run. Low buildings can be jumped, and destructible structures open new routes when they collapse. Look for the rotor drones above street level and the sentry towers guarding the grid.

| Operation | Task |
| --- | --- |
| Dust Line | Clear the two patrols in Ochre Basin. |
| Dead Air | Break all three red uplinks to cut off reinforcements. |
| White Signal | Stay inside each blue ring for six seconds. |
| Last Ferry | Protect the central beacon for three waves. |
| Black Circuit | Defeat both wardens. Their escorts are optional. |
| Daybreak | Destroy both power towers, then jump over Crown's expanding shock waves. |

The settings menu has difficulty, render quality, look sensitivity, camera shake and audio controls. Difficulty applies to the next deployment. Choose **Fast** for reduced rendering cost. Settings, selected loadout, campaign clears and best survival wave are stored locally where browser storage is available. File location, browser profile and browser privacy settings can affect local saves. There are no network servers, online multiplayer or cloud saves.

## Workshop

- [Reference research and design decisions](RESEARCH.md)
- [Blender models and regeneration](art/README.md)
- [Gameplay and interface](src/)
- [Launcher source](launcher/Launcher.cs)

The four mechs, Mote rotor drone and Sentry were modeled in Blender 4.5.3. The runtime uses Three.js, WebGL 2, a canvas HUD and Web Audio. Its procedural arenas, combat, objectives, effects and score are original. RIFTGUARD is independent of MechAssault and has no imported game assets.

### Build and verify

Use Node.js 24 and npm. The distributed HTML is already built. Installing dependencies is only needed to edit or retest the project.

```powershell
npm ci
npm run build
node art/validate.mjs
node --test qa/nav.test.mjs
node qa/simulation.mjs
node qa/world.mjs
npm test
```

The QA scripts use local Chrome or Edge through playwright-core. The optional Windows launcher can be rebuilt with `launcher/build.ps1`. The bundle embeds license notices for Three.js, Barlow and Barlow Condensed. The portable Blender application and npm dependencies are omitted from the ZIP.

### Verification

The release passed the offline Edge smoke test with no console errors or network requests. The Windows launcher opened the hangar. There are 37 automated combat scenarios covering solo missions, survival, duels, co-op recovery, hull and beacon losses, heat, special abilities, salvage and demolition. The navigation tests and WebGL scene checks cover all three sectors. The gamepad mapping has been simulated. No physical controller was tested.

