/* Bharat Rail Simulator — optional AAA graphics layer.
   This file enhances the existing Three.js renderer without replacing simulation,
   controls, routes, vehicle construction, cameras, or audio. */
(function () {
  'use strict';

  function install() {
    const game = window.railsim;
    const qualitySelect = document.getElementById('oQuality');
    if (!game || !qualitySelect) return false;

    if (!Array.from(qualitySelect.options).some(o => o.value === 'ultra')) {
      const option = document.createElement('option');
      option.value = 'ultra';
      option.textContent = 'Ultra — 4K capable (powerful GPU)';
      qualitySelect.appendChild(option);
    }

    const settingsLabel = qualitySelect.closest('label');
    if (settingsLabel && !document.getElementById('graphicsQualityHint')) {
      const hint = document.createElement('small');
      hint.id = 'graphicsQualityHint';
      hint.textContent = 'Ultra increases render resolution, texture filtering and train shadows. Restart the run after changing quality.';
      hint.style.cssText = 'display:block;color:#93a6ae;line-height:1.45;margin-top:5px';
      settingsLabel.appendChild(hint);
    }

    function enhance() {
      const g = window.railsim;
      const renderer = g && g.renderer;
      const scene = g && g.scene;
      if (!renderer || !scene || !window.THREE) return false;

      const T = window.THREE;
      const ultra = g.settings && g.settings.quality === 'ultra';
      renderer.outputColorSpace = T.SRGBColorSpace || renderer.outputColorSpace;
      renderer.toneMapping = T.ACESFilmicToneMapping;
      renderer.toneMappingExposure = ultra ? 1.06 : 1.0;
      renderer.shadowMap.enabled = g.settings.quality !== 'low';
      if (T.PCFSoftShadowMap !== undefined) renderer.shadowMap.type = T.PCFSoftShadowMap;

      const maxAnisotropy = renderer.capabilities && renderer.capabilities.getMaxAnisotropy
        ? renderer.capabilities.getMaxAnisotropy() : 1;
      const anisotropy = Math.min(maxAnisotropy, ultra ? 16 : 8);
      const textureSlots = ['map', 'normalMap', 'roughnessMap', 'metalnessMap',
        'aoMap', 'emissiveMap', 'alphaMap', 'bumpMap'];

      scene.traverse(object => {
        if (object.isMesh && object.material) {
          const materials = Array.isArray(object.material) ? object.material : [object.material];
          materials.forEach(material => {
            textureSlots.forEach(slot => {
              const texture = material[slot];
              if (texture && texture.isTexture) texture.anisotropy = anisotropy;
            });
          });
        }
        if (object.isLight && object.castShadow && object.shadow && object.shadow.mapSize) {
          const mapSize = ultra && object.isDirectionalLight ? 4096 : ultra ? 2048 : 1024;
          object.shadow.mapSize.set(mapSize, mapSize);
          object.shadow.camera && (object.shadow.camera.needsUpdate = true);
        }
      });

      // Train meshes receive detailed contact shadows; world/track systems remain unchanged.
      if (Array.isArray(g.models)) {
        g.models.forEach(model => {
          if (!model || !model.group) return;
          model.group.traverse(object => {
            if (!object.isMesh) return;
            object.castShadow = true;
            object.receiveShadow = true;
          });
        });
      }

      // Retain the game's adaptive-resolution scale while allowing a higher Ultra ceiling.
      function boostPixelRatio() {
        if (!renderer || !renderer.domElement) return;
        const dpr = window.devicePixelRatio || 1;
        const oldCap = Math.min(dpr, ultra ? 2.5 : 2);
        const current = renderer.getPixelRatio ? renderer.getPixelRatio() : oldCap;
        const adaptiveScale = oldCap > 0 ? Math.min(1, current / oldCap) : 1;
        const cap = g.settings && g.settings.quality === 'ultra' ? 2.5 : 2;
        renderer.setPixelRatio(Math.min(dpr, cap) * adaptiveScale);
        renderer.setSize(window.innerWidth, document.documentElement.clientHeight || window.innerHeight, false);
      }
      boostPixelRatio();
      if (!window.__bharatRailGraphicsResize) {
        window.addEventListener('resize', () => {
          const current = window.railsim;
          if (current && current.renderer && current.scene) {
            const r = current.renderer;
            const dpr = window.devicePixelRatio || 1;
            const q = current.settings.quality;
            const cap = q === 'ultra' ? 2.5 : q === 'low' ? 1.25 : q === 'medium' ? 1.75 : 2;
            const previousCap = Math.min(dpr, cap);
            const adaptiveScale = previousCap > 0 ? Math.min(1, r.getPixelRatio() / previousCap) : 1;
            r.setPixelRatio(previousCap * adaptiveScale);
            r.setSize(window.innerWidth, document.documentElement.clientHeight || window.innerHeight, false);
          }
        }, { passive: true });
        window.__bharatRailGraphicsResize = true;
      }
      return true;
    }

    if (!game.__aaaStartWrapped) {
      const originalStart = game.start;
      game.start = function () {
        const result = originalStart.apply(this, arguments);
        let attempts = 0;
        const waitForScene = () => {
          if (enhance() || attempts++ > 30) return;
          window.setTimeout(waitForScene, 100);
        };
        window.setTimeout(waitForScene, 100);
        return result;
      };
      game.__aaaStartWrapped = true;
    }

    window.BharatRailGraphics = {
      apply: enhance,
      getQuality: () => game.settings.quality,
      version: '1.0.0'
    };
    return true;
  }

  if (!install()) {
    let tries = 0;
    const timer = window.setInterval(() => {
      if (install() || ++tries > 80) window.clearInterval(timer);
    }, 100);
  }
})();
