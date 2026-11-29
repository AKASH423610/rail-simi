/* WAP-7 detail pass: additive geometry over the existing procedural locomotive.
   No external assets or gameplay changes. */
(function () {
  'use strict';
  function addWap7Details(o, v) {
    if (!o || !o.group || !o.shell || v.id !== 'wap7' || o.userDataWap7DetailPass) return o;
    o.userDataWap7DetailPass = true;
    const T = window.THREE;
    const steel = new T.MeshStandardMaterial({ color: 0x737a7e, metalness: 0.72, roughness: 0.34 });
    const dark = new T.MeshStandardMaterial({ color: 0x171b1e, metalness: 0.38, roughness: 0.62 });
    const red = new T.MeshStandardMaterial({ color: 0x86191b, metalness: 0.28, roughness: 0.42 });
    const rubber = new T.MeshStandardMaterial({ color: 0x090b0d, roughness: 0.9 });
    const addBox = (parent, x,y,z, sx,sy,sz, mat) => {
      const mesh = new T.Mesh(new T.BoxGeometry(sx,sy,sz), mat);
      mesh.position.set(x,y,z); mesh.castShadow = true; mesh.receiveShadow = true; parent.add(mesh); return mesh;
    };
    const addBar = (parent, a, b, radius, mat) => {
      const va = new T.Vector3(...a), vb = new T.Vector3(...b), d = new T.Vector3().subVectors(vb,va);
      const mesh = new T.Mesh(new T.CylinderGeometry(radius,radius,d.length(),8),mat);
      mesh.position.copy(va).add(vb).multiplyScalar(.5);
      mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize());
      mesh.castShadow = true; parent.add(mesh); return mesh;
    };
    // Side equipment cabinets, louvre slats, door seams and handholds.
    for (const side of [-1,1]) {
      const x = side * 1.585;
      for (const z of [-5.9,-3.7,3.7,5.9]) {
        addBox(o.shell,x,2.42,z,.055,.88,1.12,dark);
        addBox(o.shell,x+side*.035,2.88,z,.025,.035,1.16,steel);
        addBox(o.shell,x+side*.035,1.96,z,.025,.035,1.16,steel);
        for(let j=0;j<8;j++) addBox(o.shell,x+side*.045,2.12+j*.085,z,.025,.025,.96,steel);
        addBox(o.shell,x+side*.055,2.42,z-.54,.035,.88,.035,steel);
        addBox(o.shell,x+side*.055,2.42,z+.54,.035,.88,.035,steel);
      }
      // Cab-side grab rails and recessed access handles.
      for (const z of [-8.0,8.0]) {
        addBar(o.shell,[x+side*.04,1.75,z],[x+side*.04,3.0,z],.025,steel);
        for(const y of [1.82,2.88]) addBox(o.shell,x+side*.06,y,z,.09,.045,.16,dark);
      }
      // Lower running-board edge and regularly spaced access steps.
      addBox(o.shell,side*1.53,1.28,0,.14,.12,15.6,dark);
      for(let z=-8.3;z<=8.31;z+=2.05) {
        addBox(o.shell,side*1.64,.92,z,.34,.09,.48,steel);
        addBox(o.shell,side*1.64,.78,z,.34,.045,.48,rubber);
      }
      // Door outline and vertical grab handles on both sides.
      for(const z of [-7.15,7.15]) {
        addBox(o.shell,x+side*.035,2.52,z,.035,1.18,.72,red);
        addBar(o.shell,[x+side*.07,2.15,z-.23],[x+side*.07,2.82,z-.23],.018,steel);
        addBox(o.shell,x+side*.075,2.47,z+.28,.025,.06,.05,steel);
      }
      // Side mirrors near both cab ends.
      for(const z of [-8.9,8.9]) {
        addBar(o.shell,[side*1.18,3.48,z],[side*1.68,3.55,z],.025,steel);
        addBox(o.shell,side*1.7,3.58,z,.08,.23,.32,dark);
      }
    }
    // Roof insulators and bus-bar support details between pantographs.
    for(const z of [-6.6,-4.9,4.9,6.6]) {
      for(const x of [-.62,.62]) {
        const ins = new T.Mesh(new T.CylinderGeometry(.075,.11,.22,10),steel);
        ins.position.set(x,4.32,z); ins.castShadow=true; o.shell.add(ins);
      }
    }
    // Additional front-face grille/number plate surround and lower pilot ribs.
    for(const direction of [-1,1]) {
      const z = direction*9.82;
      addBox(o.shell,0,1.55,z,1.25,.38,.08,dark);
      for(let i=0;i<9;i++) addBox(o.shell,-.52+i*.13,1.55,z+direction*.05,.025,.28,.025,steel);
      addBox(o.shell,0,2.08,z,1.18,.045,.045,steel);
      for(const x of [-.95,-.62,.62,.95]) addBox(o.shell,x,.72,z, .045,.42,.08,steel);
    }
    o.group.userData = o.group.userData || {};
    o.group.userData.wap7DetailPass = true;
    return o;
  }
  function install() {
    const RS = window.RS;
    if (!RS || !RS.models || typeof RS.models.build !== 'function' || RS.models.build.__wap7Details) return false;
    const original = RS.models.build;
    const wrapped = function(v, train, index, count) {
      const built = original.apply(this, arguments);
      return v && v.type === 'loco' && v.id === 'wap7' ? addWap7Details(built,v) : built;
    };
    wrapped.__wap7Details = true;
    RS.models.build = wrapped;
    return true;
  }
  if (!install()) {
    let attempts = 0;
    const timer = setInterval(function(){ if(install() || ++attempts > 80) clearInterval(timer); },50);
  }
  window.BharatRailWAP7Details = { version:'1.0.0', install };
})();