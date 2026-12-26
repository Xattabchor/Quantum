# Software rain visible through exterior portals

This is a Software-renderer patch for the repository's `master` source tree; it does not replace the branch's M3G renderer or its LCDUI fallback. Apply `patches/quantum-master-software-rain-apertures.patch` to a clean `master` checkout.

## Behavior

- While the player is under a roof, maintain and update at most 16 rain particles. Clear the excess rain pool when entering the roof; normal outside weather resumes after leaving. Window-visible streaks are 1.5× longer than the normal depth-scaled streak, with a 5-pixel minimum for visibility.
- Draw only rain (no snow, ripple, or full-screen overlay). Use explicit visible outside portals where the map has them; Level41's world is a single mesh with no portal definitions, so there the software renderer snapshots background pixels before world geometry and draws rain only where the rendered scene leaves those pixels unchanged.
- Clip to the projected portal bounds and test each rain streak against the projected portal polygon, so slanted edges do not expose rain over wall pixels. For portals too close to project, use the parent viewport bounds already reported by the renderer instead of suppressing all rain.
- Outside the roof, keep the original weather rendering path unchanged.

## Verification

A CLDC build from the Software `master` sources succeeded against the Level41 resource archive: 115 classes, 1,461 code methods, 814 CLDC StackMap attributes, class version 47.0. The generated artifact is `downloads/Quantum_Software_Rain_Apertures.jar` (JAD alongside it). This is a rain-validation build; the existing reverse-lightning Software package remains separate and was not overwritten.

The build completed, but no Nokia E65/emulator runtime test or hardware FPS measurement has been made. The 16-particle cap is a design limit, not a measured performance result.
