import { Boost, YELLOW_CLASSIC_CONFIG, VehicleConfig } from '../core/config/vehicle';
import { StatSystem } from '../powers/StatSystem';

export interface EffectiveVehicleStats {
  topSpeed: number;
  reverseTopSpeed: number;
  engineForce: number;
  easyStartForce: number;
  reverseForce: number;
  slideForce: number;
  brakeForce: number;
  grip: number;
  handbrakeGrip: number;
  steerMult: number;
  mass: number;
  airGravityMult: number;
}

export class VehicleStats {
  public config: VehicleConfig = { ...YELLOW_CLASSIC_CONFIG };
  public perfMult = 1.0; // From CarCondition
  public rainGripMult = 1.0; // From Rain event

  constructor(private readonly stats: StatSystem) {}

  getEffective(boost: Boost | null): EffectiveVehicleStats {
    // Duct Tape takes away part of the power a damaged car loses
    const perfMult = 1 - (1 - this.perfMult) * Math.min(1, this.stats.get('car.damageSlowdown'));
    const extra = boost ? this.config.boosts[boost] : { topSpeed: 0, force: 0 };
    const topSpeed = (this.stats.get('car.topSpeed') + this.config.topSpeed * extra.topSpeed) * perfMult;
    const pull = (this.stats.get('car.accel') + extra.force) * perfMult;

    return {
      topSpeed: Math.min(this.config.speedLimit, topSpeed),
      reverseTopSpeed: this.config.reverseTopSpeed * Math.max(0.7, perfMult),
      // A heavier taxi (Bulldozer Bumper) gets the engine to go with it
      engineForce: this.config.engineForce * pull * (this.stats.get('car.mass') / this.config.mass),
      // Friction does not care how strong the engine is, so boosts do not multiply this
      easyStartForce: this.config.easyStartForce * perfMult * (this.stats.get('car.mass') / this.config.mass),
      reverseForce: this.config.reverseForce * pull,
      slideForce: this.config.slideForce * pull,
      brakeForce: this.config.brakeForce * this.stats.get('car.brake'),
      grip: Math.min(this.config.maxGrip, this.stats.get('car.grip') * this.rainGripMult),
      handbrakeGrip: Math.min(0.95, this.stats.get('car.handbrakeGrip') * this.rainGripMult),
      steerMult: this.stats.get('car.steer'),
      mass: this.stats.get('car.mass'),
      airGravityMult: this.config.airGravityMult * this.stats.get('car.airGravity'),
    };
  }
}
