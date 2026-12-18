# Monsteria 3D Studio for Android

This is a native Android WebView shell for the existing hosted Monsteria Studio frontend. It keeps the existing Render frontend and Blender backend as the source of truth; it is not an offline Blender implementation. Roblox model export is built into the Monsteria app itself and does not require a separate Roblox Bridge plugin.

## Build a debug APK

The repository workflow `.github/workflows/build-monsteria-android.yml` builds the debug APK on GitHub Actions and uploads it as the `monsteria-android-debug-apk` artifact.

Application ID: `com.monsteria.studio.debug` for the debug build.
Minimum Android: 8.0 (API 26).
The app requires an internet connection to use the hosted studio and backend. The Export panel can generate a native .rbxm model from completed builds; Roblox Studio is still required to materialize the included EditableMesh importer module.
