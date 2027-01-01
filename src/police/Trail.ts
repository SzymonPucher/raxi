/** Metres between two marks, and how many of them are kept */
const STEP = 5;
const KEPT = 70;

/** Where the taxi has driven while the police could see it. Whatever it fitted through, they fit through as well. */
export class Trail {
  private points: Array<{ x: number; z: number }> = [];

  get length(): number {
    return this.points.length;
  }

  mark(x: number, z: number): void {
    const last = this.points[this.points.length - 1];
    const step = last ? Math.hypot(x - last.x, z - last.z) : Infinity;
    if (step < STEP) return;
    // It has jumped somewhere else
    if (step > STEP * 6) this.points = [];
    this.points.push({ x, z });
    if (this.points.length > KEPT) this.points.shift();
  }

  clear(): void {
    this.points = [];
  }

  at(i: number): { x: number; z: number } {
    return this.points[Math.max(0, Math.min(this.points.length - 1, i))];
  }

  /** The mark closest to a place, or -1 if the whole trail is further away than that. */
  nearest(x: number, z: number, within: number): number {
    let best = -1;
    let bestSq = within * within;
    this.points.forEach((p, i) => {
      const sq = (p.x - x) ** 2 + (p.z - z) ** 2;
      if (sq > bestSq) return;
      bestSq = sq;
      best = i;
    });
    return best;
  }

  /** The furthest mark along the trail from there on that passes the test, which the nearer ones pass more easily. */
  furthest(from: number, test: (p: { x: number; z: number }) => boolean): number {
    let good = from;
    let bad = this.points.length;
    while (bad - good > 1) {
      const middle = (good + bad) >> 1;
      if (test(this.points[middle])) good = middle;
      else bad = middle;
    }
    return good;
  }
}
