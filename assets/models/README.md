# Bharat Rail Simulator — AAA 3D asset pipeline

The graphics upgrade adds an Ultra renderer profile while preserving the existing simulation.

## Required model assets

Place optimized, legally licensed or original GLB files in this directory. Do not use ripped assets from commercial games.

Suggested structure:

- `locomotives/wap7.glb`
- `locomotives/wap5.glb`
- `locomotives/wag9.glb`
- `locomotives/wag12.glb`
- `locomotives/wdm2.glb`
- `locomotives/wdm3a.glb`
- `coaches/lhb_ac.glb`
- `coaches/lhb_sleeper.glb`
- `coaches/icf_general.glb`
- `coaches/vande_bharat.glb`
- `environment/station_platform.glb`
- `environment/overhead_electrification.glb`
- `environment/railway_signal.glb`

## Model authoring requirements

- Use real-world dimensions and correct bogie/wheelbase proportions.
- Keep wheels, bogies, pantograph, doors, wipers, lights and couplers as separate named nodes.
- Use PBR base-color, metallic-roughness, normal and ambient-occlusion textures.
- Prefer 2K textures for most assets and 4K for hero locomotive surfaces only.
- Export glTF 2.0 GLB, apply transforms, use sensible origins and test in a browser.
- Compress geometry with Meshopt or Draco and textures with KTX2/Basis where the runtime loader supports them.
- Include LOD versions for distant scenery and rolling stock.
- Include an asset license/source record alongside each third-party asset.

## Important

No model files are bundled yet. The existing procedural models remain the fallback until matching GLB assets are supplied and integrated into the vehicle builder. This avoids replacing working trains with missing-file placeholders.
