Native ARM64 Android ports update: OutRun 2006, SotN Ultimate v1.4, DKR-R v1.0.16, and Banjo-Kazooie v0.1.7 (Retroid Pocket 5 / SD865)

Hey everyone - wanted to share updates on four native ARM64 Android static recompilation ports I've been maintaining and testing on my Retroid Pocket 5 (Snapdragon 865 / Adreno 650, Android 13). All of them ship source-only APKs (bring your own legally dumped game files/ROMs) with full physical controller support and Obtainium auto-update support:

1. **OutRun 2006: Coast 2 Coast (`v1.0.6-preview`)**
   - Native SDL2 + OpenGL ES 3.0 port (no Turnip driver required).
   - Recent fixes resolved Retry course blackouts and missing Heart Attack mode assets/banners. Runs 1080p 60 FPS with analog trigger support.
   - Repo / Releases: https://github.com/dmillerzx/outrun2-decomp

2. **Castlevania: Symphony of the Night Ultimate (`v0.13`)**
   - RecompOne + OpenGL ES 3.0 static recompilation with Ultimate v1.4 patch/room-fill integration, 16:9 widescreen, FBO presentation fixes, and VSync pacing.
   - Repo / Releases: https://github.com/dmillerzx/SymphonyRecomp-Ultimate-Android

3. **Diddy Kong Racing Recompiled (`v1.0.16-android-r1`)**
   - Synced with upstream DKR-R v1.0.16 (Track Lab, enhanced water, rollback netplay, controller binding fixes) with Adreno compute/pipeline guards for 1080p 60 FPS on Vulkan.
   - Repo / Releases: https://github.com/dmillerzx/DKR-R

4. **Banjo-Kazooie Recompiled (`android-v0.1.7`)**
   - RT64 Vulkan + 16:9 widescreen, `sensorLandscape` support, built-in AdrenoTools Turnip driver loader, dual-trigger crouch multi-bind, and automatic ROM hydration.
   - Repo / Releases: https://github.com/dmillerzx/BanjoRecomp-Android

If you use Obtainium on your handheld, you can also pull all of the app tracking configs from my RP5 toolkit manifest here:
https://github.com/dmillerzx/handheld-antigravity-toolkit/blob/main/configs/rp5_master_obtainium.json

Happy to share build notes or test feedback if anyone tries these on Odin 2, RP4P, or other Snapdragon handhelds!
