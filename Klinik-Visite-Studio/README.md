# Klinik / Pathos — Visite Studio replay

Eight read-only snapshots produced by the actual Pathos workshop projection function using the SHA-256-pinned Medical 02 and Staging 01 databases. The original Konstellation layout and workshop rendering functions are reused, with live requests, authentication controls and observation editing removed. This is a replay, not the live workshop. No patient or episode data, credentials, external dependencies or database access are needed to serve it.

Run `Start-Visite.cmd` and leave the window open. The server only binds 127.0.0.1:8017 and serves the explicitly listed scene and asset files. It cannot be used to access the real workshop at 8016. Import `Klinik-Pathos-Visite-Pack.zip` using Visite Studio's native ZIP importer. Preview the scenes, set the project to ready, then produce the video. The project is initially draft because actual Windows capture and audio/MP4 production remain untested. Stop the server with Ctrl+C.

French Canadian narration (Sylvie), 1920x1080, slow camera, optional separate subtitles. English application labels. The scene audit records actual counts and the pinned release hash. Source reference details are candidate material; review redistribution rights before publishing a video. No clinical use.

Validation: native pack import and repeat import; eight offline Chromium DOM/render checks; all projections retain the entire selected universe and have no probability or formal exclusion. Browser HTTP navigation is blocked by the test environment, so local HTTP-to-video integration is not qualified.
