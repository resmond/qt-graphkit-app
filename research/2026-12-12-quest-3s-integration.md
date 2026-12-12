# A VR headset (Quest 3S) with the graphkit hosts (2026-12-12)

Every way we could think of to use a Meta Quest 3S with qt-graphkit-app, the VS Code extension,
the FreeCAD addon and the LinuxCNC host, for viewing and for input. Scouting only; see
[README](README.md). Nothing here is adopted or tested: it comes from reading our code and the
upstream READMEs, and waits for the headset (expected several weeks from this date).
Follows the VR part of [the graph UI survey](2026-12-11-graph-ui-survey.md) and idea D2 in
[the ideas](2026-12-11-ideas-from-the-survey.md).

**When the headset arrives, start at "Order to try things" and "Check first".**

## Summary

- Best first step: a WebXR page in the headset's own browser, with all logic in graphkit-core.
  One page could serve the app, VS Code and LinuxCNC.
- FreeCAD's 3D model is the exception: an upstream VR workbench already covers it.
- The first trial decides most of the rest. If 3D does not beat the flat view for real
  questions, only FreeCAD and the machine view are worth pursuing.

## Three ways to connect

| | How it works | Good for | Catch |
|---|---|---|---|
| **1. Web page (WebXR)** | the headset draws the scene; the PC sends data | graphs, HAL, light 3D | needs a web bridge: our link is a local socket |
| **2. PC VR (OpenXR)** | a Linux PC draws and streams over WiFi with WiVRn | FreeCAD solids | needs a capable GPU; integrated graphics will probably struggle |
| **3. Flat screen** | a remote desktop window in the headset | everything, no code | a big monitor, no real 3D |

## What we already have for route 1

| Piece | Where | Use |
|---|---|---|
| World position (x, y, z) per node, with labels | graphkit-core `perspective/arrange.py` (only with an `[arrangement]`) | the 3D layout |
| Looks: colours, card text, opacity, tier; plus camera and target | `perspective/resolve.py` (`Looks`, "plain data for a renderer") | what to draw |
| Camera usable by a 3D renderer | `perspective/camera.py` | the starting viewpoint |
| Tools over JSON-RPC, with token and initiator | `rpc/protocol.py` | actions from the headset |
| Panels and forms as data | `projection/`, `describe.tree`, `describe.form` | work items and materials on VR panels |

Missing: a bridge from the local socket to HTTPS / WebSocket with its own sign-in (today only
this user can reach the socket), and a JSON export of `Looks` with positions.

## Viewing

- **qt-graphkit-app:** walk around a perspective, or shrink it to a tabletop model in passthrough;
  see relation planes from the side (type use against calls); mirror the desktop, so both
  follow one focus and one trail.
- **VS Code:** build the planned graph view (headless-core plan, H6) so its data feed also serves
  the headset; work items and materials on panels beside the graph.
- **FreeCAD:** the upstream XR workbench shows the model. Our part is the object graph beside it,
  with selection shared both ways. The workbench already projects FreeCAD's tree and task panels
  into VR (left click and double-click only), so our dock might work there too: to be tested.
- **LinuxCNC:** the HAL graph in 3D, with threads, components and signals on separate layers.
  Later live pin values, then a moving machine model or toolpath, perhaps laid over the real
  machine in passthrough. Today we read configuration files only; live values need the planned
  running-HAL reader.

## Input

- **Controllers:** point to select, grab to move or scale, stick to step through a walk or back
  along the trail.
- **Hands:** pinch to select, two hands to scale. Supported by the headset's browser; less precise.
- **Voice:** "show callers of this", through speech-to-text to the chat, with the node pointed at
  as context. Probably the most important one, because typing in VR is poor.
- **Keyboard:** a Bluetooth one for occasional text.
- **FreeCAD editing:** the XR workbench has dragging, line and cube building, and push-pull
  extrusion (its selection mode, marked experimental).
- **Head position:** nodes show more detail as you lean in.

## Other uses

- **Agent as guide:** a model steers the view while you stand in it, with the view tools it has.
- **Recording:** VR walkthroughs for presentations.
- **Approvals:** approve an agent's pending write from a panel, once approved writes exist.

## Proposed limits

- **LinuxCNC is view-only from the headset.** No jogging, cycle start or overrides: WiFi drops
  out and the view is partly blocked. The physical E-stop stays in reach.
- **Rules stay in Python** (ADR 0006): the page draws and reports what was pointed at.
- **Upstream first** (ADR 0007): contribute to the XR workbench, no FreeCAD VR of our own. No
  VR code was found in our LinuxCNC checkout; ask that community before building a machine view.
- **Small text is the likely weak point:** short names in 3D, full text on a panel up close.

## Order to try things

1. **VR afternoon.** Export one perspective with a 3D arrangement as JSON for
   `3d-force-graph-vr`, positions fixed. Ask it two or three real questions, then the same ones
   in the flat view, and write down which was better.
2. **FreeCAD XR workbench as it comes**, through WiVRn on a PC with a capable GPU; note what it
   lacks.
3. **Live web bridge** with pointing and selection, if 1 convinces.
4. **Voice**, then **live HAL**.

## Check first (not verified)

- WebXR needs a secure page. A USB cable with `adb reverse` should make the page `localhost` in
  the headset and avoid a certificate; this needs developer mode on the headset.
- That `3d-force-graph-vr` accepts fixed positions, and that the current headset browser runs it.
- WiVRn: GPU requirements; whether its runtime offers `XR_KHR_opengl_enable`, which the FreeCAD
  workbench needs. The headset and PC sides must be the same WiVRn version.
- FreeCAD XR workbench: its README names other headsets, not the Quest; needs FreeCAD 1.1rc1 or
  later, Python 3.11+, `pyopenxr` and PyOpenGL.
- All versions again: these projects move fast.

## Aside: FPV drone video on the headset

Not a graphkit use; kept here with the other notes on the headset. Nothing tested.

**Short answer:** yes, as a large virtual screen. Good for watching, filming and relaxed flying;
not a replacement for FPV goggles for racing or flying close to things.

| Drone's video | Route to the headset | Verdict |
|---|---|---|
| **Analog** | USB (UVC) video receiver into the headset, shown by Meta's HDMI Link app | easiest and cheapest; people have flown this way |
| **Digital with HDMI out** (some HDZero, Walksnail, DJI goggles and receivers) | HDMI into a USB capture card, same app | should work; check the exact unit has HDMI out |
| **OpenIPC** | the PixelPilot app and a supported USB WiFi adapter | lists Quest 2 and 3, as a flat screen |
| **DJI without HDMI out** | no direct route found | use DJI's own goggles |

- **Limits:** delay (one pilot's estimate is at least 50 ms for capture alone, others notice none;
  no proper measurement found); a flat picture, with no head tracking unless the drone has a
  gimbal linked to it; some capture devices go blank on a weak signal, where analog goggles show
  static; bright sun can upset tracking, and sun through the lenses can burn the displays; heavy,
  and the receiver takes the only USB port and drains the battery.
- **Better than goggles for:** video in a window with the surroundings visible (passthrough),
  simulators, a passenger view for a friend.
- **Check first:** that the Quest 3S behaves like the Quest 3 (the sources mostly name the 3);
  the delay, and what a weak signal looks like, on the ground; local rules on a spotter, which
  passthrough may not change.
- **Open:** which drone or video system; that decides the route.

## Sources (read 2026-12-12)

- FreeCAD XR workbench <https://github.com/kwahoo2/freecad-xr-workbench> (LGPL-3.0, last push
  2026-12-10, in FreeCAD's addon index); thread <https://forum.freecad.org/viewtopic.php?t=39526>
- WiVRn <https://github.com/WiVRn/WiVRn> (GPL-3.0, README of v26.9; lists the Quest 3S)
- 3d-force-graph-vr <https://github.com/vasturiano/3d-force-graph-vr> (MIT, last push 2026-08-22)
- Search summaries only, pages not opened: passthrough and planes in the headset's browser
  <https://developers.meta.com/horizon/documentation/web/webxr-mixed-reality/>; hands
  <https://developers.meta.com/vr/documentation/web/webxr-hands/>; a lathe display in VR with
  LinuxCNC <https://hackaday.com/2022/02/16/vr-display-shows-cnc-lathe-operations-in-real-time>
- FPV, search summaries only, pages not opened: flying in mixed reality
  <https://hackaday.com/2025/01/03/fpv-flying-in-mixed-reality-is-easier-than-youd-think>; forum
  thread <https://intofpv.com/t-using-the-quest3-as-fpv-goggles?page=2>; HDMI Link
  <https://www.meta.com/help/quest/1350679463006443/>; PixelPilot
  <https://github.com/OpenIPC/PixelPilot>
