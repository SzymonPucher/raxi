import * as THREE from 'three';
import { PowerPiece } from '../PowerModels';
import { Swing } from './Swing';

/** One piece of a part: a bone in the mesh that all parts share. It turns around the pivot set in Blender. */
export class Joint extends THREE.Bone {
  /** Where it sits when nothing moves it */
  public readonly rest = new THREE.Vector3();
  /** Taken off the vertices, so that the piece grows out of its own middle */
  public readonly centre = new THREE.Vector3();
  /** How a movement stretches it: 1 = as modelled */
  public readonly stretch = new THREE.Vector3(1, 1, 1);
  /** Its height at rest, for posts that have to be longer than modelled */
  public tall = 1;
  /** Pieces pop up and shrink away */
  public shown = true;
  private readonly pop = new Swing(3.3, 0.4, -1);

  constructor(
    public readonly piece: PowerPiece | null,
    private delay = 0
  ) {
    super();
    if (piece) this.rest.copy(piece.pivot);
    this.position.copy(this.rest);
    this.scale.setScalar(0);
  }

  /** Lets a still piece grow from its middle instead of from under the car. */
  centreOn(middle: THREE.Vector3): void {
    this.centre.copy(middle).sub(this.rest);
    this.rest.copy(middle);
    this.position.copy(middle);
  }

  /** Back to its place; the movement of this frame starts from here. */
  settle(): void {
    this.position.copy(this.rest);
    this.stretch.set(1, this.tall, 1);
  }

  grow(dt: number): void {
    this.delay -= dt;
    if (this.delay > 0) return;
    if (this.shown) this.pop.update(dt);
    else this.pop.jump(Math.max(-1, this.pop.value - dt * 8));
    this.scale.copy(this.stretch).multiplyScalar(Math.max(0, 1 + this.pop.value));
  }

  /** Gone at once, for something that has just been fired off. */
  vanish(): void {
    this.shown = false;
    this.pop.jump(-1);
  }
}

const NOTHING = new Joint(null);

/** Everything one power has on the taxi. */
export class Rig {
  /** Stands where the part stands; for parts of the bodywork this is the taxi's own frame */
  public readonly root = new THREE.Group();
  public readonly joints = new Map<string, Joint>();
  /** Pieces that go on every wheel: front left, front right, rear left, rear right */
  public readonly wheels = new Map<string, Joint[]>();
  /** Where the part is heading for when places are shared out again */
  public readonly place = new THREE.Vector3();
  /** Which of the shared springs it stands on; -1 = bolted down */
  public stand = -1;
  public stacks = 0;
  /** Numbers a movement keeps from one frame to the next */
  public readonly memory: Record<string, number> = {};

  constructor(public readonly id: string) {}

  /** A moving piece by the last part of its name in Blender. */
  at(name: string): Joint {
    return this.joints.get(name) ?? NOTHING;
  }

  onWheels(name: string): Joint[] {
    return this.wheels.get(name) ?? [];
  }

  *all(): Iterable<Joint> {
    yield* this.joints.values();
    for (const four of this.wheels.values()) yield* four;
  }

  /** Eases a remembered number towards `target` and returns it. */
  ease(name: string, target: number, rate: number, dt: number): number {
    const now = this.memory[name] ?? target;
    return (this.memory[name] = now + (target - now) * (1 - Math.exp(-rate * dt)));
  }

  /** Adds up a speed and returns the sum: a wheel's angle, a clock's time. */
  turn(name: string, speed: number, dt: number): number {
    return (this.memory[name] = (this.memory[name] ?? 0) + speed * dt);
  }

  /** Seconds since `value` last changed to something else, starting with a long time ago. */
  sinceChange(name: string, value: number, dt: number): number {
    const age = `${name}:age`;
    const changed = this.memory[name] !== undefined && this.memory[name] !== value;
    this.memory[name] = value;
    return (this.memory[age] = changed ? 0 : (this.memory[age] ?? 1000) + dt);
  }
}
