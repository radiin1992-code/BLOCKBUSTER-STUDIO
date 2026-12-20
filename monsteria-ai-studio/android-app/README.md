# RADIN STUDIO for Android

This is a native Android WebView shell for the hosted RADIN STUDIO frontend. It keeps the Render frontend and Blender backend as the source of truth; it is not an offline Blender implementation. Roblox model export is built into RADIN STUDIO and does not require a separate Roblox Bridge plugin.

## Build a debug APK

The repository workflow `.github/workflows/build-monsteria-android.yml` builds the debug APK on GitHub Actions and uploads it as the `radin-studio-android-debug-apk` artifact.

Application ID (debug and release): `com.radin.studio`.
Android namespace: `com.radin.studio`.
Minimum Android: 8.0 (API 26).
The app requires an internet connection to use the hosted studio and backend. The Export panel can generate a native .rbxm model from completed builds; Roblox Studio is still required to materialize the included EditableMesh importer module.
