import * as THREE from 'three';
import { BALANCE } from '../core/config/balance';
import { MapDefinition } from '../world/mapData';

type LightPhase = 'ns_green' | 'ns_yellow' | 'ew_green' | 'ew_yellow';

interface IntersectionLight {
  nodeId: string;
  x: number;
  y: number;
  z: number;
  offset: number;
  /** Bulb instance indices facing N-S / E-W traffic. */
  nsBulbs: number[];
  ewBulbs: number[];
  /** Last colours written (avoids re-uploading unchanged instance colours every step). */
  nsHex: number;
  ewHex: number;
}

const POLE_CORNERS: ReadonlyArray<readonly [number, number]> = [
  [9.5, 9.5],
  [-9.5, -9.5],
];

/**
 * 4-phase intersection traffic lights (§7.1, §9.5).
 *
 * Rendered with 3 InstancedMeshes for the whole map (poles, heads, bulbs) instead of
 * 6 meshes per pole; bulb phase colours are written as per-instance colours.
 */
export class TrafficLights {
  public readonly group = new THREE.Group();
  private readonly lights = new Map<string, IntersectionLight>();
  private elapsed = 0;
  private readonly bulbs: THREE.InstancedMesh | null = null;
  private readonly tmpColor = new THREE.Color();

  private readonly greenDur = BALANCE.trafficLightGreenDuration;
  private readonly yellowDur = BALANCE.trafficLightYellowDuration;
  private readonly cycleDur = (BALANCE.trafficLightGreenDuration + BALANCE.trafficLightYellowDuration) * 2;

  constructor(map: MapDefinition) {
    const poleGeo = new THREE.CylinderGeometry(0.12, 0.16, 6.0, 6);
    poleGeo.translate(0, 3.0, 0);
    const poleMat = new THREE.MeshLambertMaterial({ color: 0x263238 });
    const boxGeo = new THREE.BoxGeometry(0.65, 1.3, 0.65);
    boxGeo.translate(0, 5.8, 0);
    const bulbGeo = new THREE.SphereGeometry(0.28, 6, 6);
    const bulbMat = new THREE.MeshBasicMaterial({ color: 0xffffff });

    const signalNodes = [...map.graph.nodes.values()].filter((n) => n.hasTrafficLight);
    const poleCount = signalNodes.length * POLE_CORNERS.length;
    if (poleCount === 0) return;

    const poles = new THREE.InstancedMesh(poleGeo, poleMat, poleCount);
    const heads = new THREE.InstancedMesh(boxGeo, poleMat, poleCount);
    const bulbs = new THREE.InstancedMesh(bulbGeo, bulbMat, poleCount * 4);
    const m = new THREE.Matrix4();

    let idx = 0;
    let pole = 0;
    let bulb = 0;
    for (const node of signalNodes) {
      const offset = (idx * 5.3) % this.cycleDur;
      idx++;
      const nsBulbs: number[] = [];
      const ewBulbs: number[] = [];

      // Place two diagonal corner poles per signalized intersection
      for (const [ox, oz] of POLE_CORNERS) {
        const px = node.x + ox;
        const pz = node.z + oz;
        m.makeTranslation(px, node.y, pz);
        poles.setMatrixAt(pole, m);
        heads.setMatrixAt(pole, m);
        pole++;

        // N-S facing lamps (+Z / -Z), then E-W facing lamps (+X / -X)
        for (const [bx, bz, list] of [
          [0, 0.36, nsBulbs],
          [0, -0.36, nsBulbs],
          [0.36, 0, ewBulbs],
          [-0.36, 0, ewBulbs],
        ] as const) {
          m.makeTranslation(px + bx, node.y + 5.8, pz + bz);
          bulbs.setMatrixAt(bulb, m);
          list.push(bulb);
          bulb++;
        }
      }

      this.lights.set(node.id, {
        nodeId: node.id,
        x: node.x,
        y: node.y,
        z: node.z,
        offset,
        nsBulbs,
        ewBulbs,
        nsHex: -1,
        ewHex: -1,
      });
    }

    for (const inst of [poles, heads, bulbs]) {
      inst.instanceMatrix.needsUpdate = true;
      inst.computeBoundingSphere();
      this.group.add(inst);
    }
    this.bulbs = bulbs;
    this.updateVisuals();
  }

  reset(): void {
    this.elapsed = 0;
    this.updateVisuals();
  }

  getPhase(nodeId: string): LightPhase {
    const light = this.lights.get(nodeId);
    if (!light) return 'ns_green';
    const t = (this.elapsed + light.offset) % this.cycleDur;
    if (t < this.greenDur) return 'ns_green';
    if (t < this.greenDur + this.yellowDur) return 'ns_yellow';
    if (t < this.greenDur * 2 + this.yellowDur) return 'ew_green';
    return 'ew_yellow';
  }

  /** Returns true if traffic traveling along (dirX, dirZ) has a RED light at `nodeId`. */
  isRedForDirection(nodeId: string, dirX: number, dirZ: number): boolean {
    if (!this.lights.has(nodeId)) return false;
    const phase = this.getPhase(nodeId);
    const movingNS = Math.abs(dirZ) >= Math.abs(dirX);
    if (movingNS) {
      return phase === 'ew_green' || phase === 'ew_yellow';
    }
    return phase === 'ns_green' || phase === 'ns_yellow';
  }

  update(dt: number): void {
    this.elapsed += dt;
    this.updateVisuals();
  }

  private updateVisuals(): void {
    const bulbs = this.bulbs;
    if (!bulbs) return;
    let dirty = false;
    for (const light of this.lights.values()) {
      const phase = this.getPhase(light.nodeId);
      const nsHex =
        phase === 'ns_green' ? 0x00e676 : phase === 'ns_yellow' ? 0xffea00 : 0xff1744;
      const ewHex =
        phase === 'ew_green' ? 0x00e676 : phase === 'ew_yellow' ? 0xffea00 : 0xff1744;
      if (nsHex !== light.nsHex) {
        light.nsHex = nsHex;
        this.tmpColor.setHex(nsHex);
        for (const i of light.nsBulbs) bulbs.setColorAt(i, this.tmpColor);
        dirty = true;
      }
      if (ewHex !== light.ewHex) {
        light.ewHex = ewHex;
        this.tmpColor.setHex(ewHex);
        for (const i of light.ewBulbs) bulbs.setColorAt(i, this.tmpColor);
        dirty = true;
      }
    }
    if (dirty && bulbs.instanceColor) bulbs.instanceColor.needsUpdate = true;
  }
}
