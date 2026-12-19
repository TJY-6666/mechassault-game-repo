# What makes a giant machine feel heavy?

These notes examine the original Xbox release of *MechAssault* through its manual, strategy guide, launch coverage and contemporary reviews. They focus on decisions a player can feel in a match. They do not establish exact animation timings, damage formulas or the contents of every release. RIFTGUARD is an independent game with original Blender models, environments, missions and music.

## Steering and momentum

The [Xbox controller diagram](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=1) separates movement from torso rotation and offers both cycling and direct equipment selection. [GameSpot’s November 2002 review](https://www.gamespot.com/reviews/mechassault-review/1900-2897126/) praised the familiar controls but found some machines surprisingly nimble for their apparent size. That tension matters. Aiming should feel immediate even when changing direction takes time.

RIFTGUARD applies mouse or stick movement directly to the camera. The legs accelerate toward the requested velocity, the torso leans into a strafe, and airborne direction changes take longer. A short dash gives the player a deliberate burst of speed. Holding focus helps the camera follow a moving opponent.

## Choosing a machine

[Prima’s strategy guide, chapter 2](https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf) groups the original machines into light, medium, heavy and assault classes. Its examples trade mobility for durability and show how jump capability changes the routes available across a level. Some individual class labels differ from the [Xbox manual’s profiles](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=6), so the categories work best as a guide to play styles.

RIFTGUARD has four machines across three weight classes. Kite is the fastest and has the longest jet endurance. Anvil has the strongest hull and the shortest jet endurance. The two medium machines split the role. Rook can absorb a burst of damage behind its shield while Vesper can suspend heat generation. The [Blender workshop](art/README.md) shows how the silhouettes distinguish them from behind.

## Heat, equipment and salvage

In *MechAssault*, energy, ballistic and missile groups share a heat constraint with jump jets. Basic fire remains available after cooling. Salvage restores armor or grants stronger, limited upgrades. Depending on the machine, special abilities include concealment, targeting disruption and decoys. The [manual’s equipment and salvage section](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=9) and [GameSpot’s review](https://www.gamespot.com/reviews/mechassault-review/1900-2897126/) describe the resulting pauses in combat.

RIFTGUARD draws three slots per chassis from six fictional systems. A beam arrives instantly, a plasma orb crosses the arena visibly, and an electric arc can jump to another nearby opponent. These cues make it possible to recognize an attack before checking the interface. Salvage upgrades favor the selected slot, and repair pickups also clear heat.

## A city that changes during play

[WorthPlaying’s January 2003 review](https://worthplaying.com/article/2003/1/17/reviews/7813-xbox-review-mechassault/) describes a collapsing building revealing an opponent as smoke clears. [GameSpot](https://www.gamespot.com/reviews/mechassault-review/1900-2897126/) also noted progressive damage effects, bass-heavy blasts and music that intensified near enemy mechs. Together these cues tell the player what changed, where it happened and how urgent it is.

RIFTGUARD buildings block movement and sight until destroyed. The structure tilts and sinks, debris bounces, and opponents recalculate routes through the opening. Debris is visual and cannot block the new path. Damaged chassis vent smoke and shed sparks. The [synthesized score and effects](src/sound.js) layer percussion, footfalls, landing impacts and warning tones.

## Missions, multiplayer and later releases

The [original campaign](https://www.gamespot.com/reviews/mechassault-review/1900-2897126/) paired raids and defense with briefings and radar guidance. Competitive play included team scoring and elimination. The [manual’s multiplayer section](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=16) describes Grinder as a local survival mode for one or two players. [Microsoft’s launch announcement](https://news.microsoft.com/source/2002/11/12/mechassault-offers-xbox-players-the-ultimate-action-experience/) confirmed split screen and up to eight players through System Link or Xbox Live.

Capture the Flag arrived in a [May 2003 download](https://www.gamespot.com/articles/mechassault-content-ready-for-download/1100-6028629/). On-foot pilots, machine hijacking and an online territorial campaign belong to the [2004 sequel](https://www.gamespot.com/reviews/mechassault-2-lone-wolf-review/1900-6115553/).

RIFTGUARD concentrates on offline play. Its [six operations](src/data.js) span three sectors and include station capture, beacon defense and a boss whose expanding shock waves reward well-timed jumps. Endless waves, local co-op and a first-to-three split-screen duel round out the modes. Online matchmaking and vehicle switching are outside this build.

## Reading the two displays

The [Xbox manual’s HUD diagram](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=4) distinguishes armor, heat, jet fuel, weapon level, ammunition and separate readiness indicators. [Prima’s guide](https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf) shows the sensor at lower left and a cluster of status indicators at lower right.

| What changes on screen | MechAssault on Xbox | RIFTGUARD |
| --- | --- | --- |
| Aiming outline | The [missile lock description](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=8) describes crosshairs turning red after a delay. | Orange brackets mark a target as soon as it is selected. Holding focus turns the camera toward it and adds TRACKING. Red at the center indicates overheating. |
| Remaining health | A green gauge tracks the pilot’s armor. | The lower-left blue segments and numbers show your armor. They turn red below 27%. Enemy health appears beneath target names. |
| Heat and jet fuel | Heat changes from yellow to red. Fuel has its own indicator. | Heat fills the bottom-center gauge and the arc under the reticle. The white JETS bar drains during thrust and refills on the ground. |
| Firing delay | An indicator fills as the selected group becomes ready. | The stripe under a weapon shrinks as the remaining delay counts down. Heat can still block firing even with the stripe gone. |
| Upgrades | The [salvage section](https://db.hfsplay.fr/files/2020/06/19/MechAssault_-_Microsoft_Game_Studios_zucDkes.pdf#page=9) distinguishes unlimited basic shots from limited upgraded ammunition. | The orange row shows the selected group. LV shows its current level. Upgrades last through the run and have no ammunition counter. |

The original manual lists no meter named “magna” or “mana.” A bar that moves after every shot could indicate firing delay or heat. The former tracks a single weapon, while heat follows the machine through a weapon switch. The [solo screenshot](qa/release-jets.jpg) and [split-screen screenshot](qa/release-coop.jpg) show the RIFTGUARD layout. See [target selection and cooling](src/battle.js) and [gauge drawing](src/hud.js) for the behavior in this build.

