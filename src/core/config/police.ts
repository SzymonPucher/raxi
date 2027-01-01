/** Everything about the police that is worth tuning. Distances in metres, speeds in m/s, times in seconds. */
export const POLICE = {
  // What gets the taxi into trouble
  /** Times the limit at which a patrol car turns on its siren */
  speedingMult: 1.5,
  /** "Next to them": how close a patrol car has to be to notice someone speeding */
  speedingRadius: 30,
  /** It takes them a moment */
  speedingNotice: 0.4,
  /** From how far a patrol car sees a crash */
  witnessRadius: 70,
  /** The speed limit near a patrol car is shown from this far */
  warnRadius: 95,
  /** Patrol cars show on the minimap from this far */
  patrolBlipRadius: 130,

  // Fine, in dollars
  fineMin: 20,
  fineMax: 500,
  fineSpeeding: 20,
  /** At three times the limit and above */
  fineSpeedingMax: 50,
  fineHitCar: 25,
  fineHitPolice: 45,
  fineHitPerson: 75,
  fineVandalism: 4,
  fineFleeingPerSecond: 0.8,
  /** Every further crime of a kind costs this share of the one before, but not less than `fineRepeatLeast` */
  fineRepeat: 0.85,
  fineRepeatLeast: 0.4,

  // Chase and search
  /** Out of sight for this long, and they begin to search */
  loseSight: 1.2,
  /** Seen for this long, and the chase is on again */
  spot: 0.35,
  /** How long they search */
  searchSeconds: 9,
  /** The shift clock runs during a chase: whoever gets away gets this share of it back, within these limits */
  escapeTimeShare: 0.25,
  escapeTimeLeast: 3,
  escapeTimeMost: 12,
  /** After an escape or a fine nobody looks for the taxi for this long */
  calmAfterEscape: 10,
  calmAfterFine: 14,

  // Eyes
  /** All around a police car */
  seeAround: 24,
  /** Ahead of it: how far, and the cosine of half the angle */
  seeAhead: 62,
  seeAheadCos: 0.5,
  /** During a chase everybody in uniform looks round: whoever sees the taxi from this close joins in */
  joinRadius: 42,
  /** Shown on the minimap while they search: they see less far without knowing where to look */
  coneLength: 44,

  // Stopping the taxi for good
  bustSpeed: 2.5,
  bustRadius: 8.5,
  /** One officer needs this long, two are quicker, three even more so */
  bustSeconds: [4, 3, 2.3],
  /** How much faster the meter runs down again than it fills */
  bustEscape: 2,
  /** How long the ticket is shown */
  ticketSeconds: 4,

  // More of them
  /** During a chase another patrol car turns up in the streets near by every so many seconds, out of sight */
  patrolEvery: 9,
  patrolNear: 90,
  patrolFar: 180,
  /** Until there are so many around, on the chase or not */
  mostAround: 5,
  /** How many go for the taxi at the same time, while the others wait for their turn */
  attackers: 2,
  /** Further away than this they give up, and if the taxi leaves them behind even sooner */
  loseUnit: 230,
  fallBehind: 130,
  /** Seconds until they begin to put up road blocks, and between two of them */
  roadblockAfter: 25,
  roadblockEvery: 20,

  // How they drive
  topSpeed: 37,
  /** How much faster than the taxi they want to be when they ram it */
  ramSpeed: 5,
  /** Seconds a car leaves the taxi alone after it has touched it */
  ramPause: 3,
  /** Share of grip and power they use: the taxi takes corners faster, but they catch up afterwards */
  skill: 0.54,
  searchSpeed: 15,
  accel: 11,
  brake: 17,
  /** Sideways grip of the tyres, m/s² */
  grip: 17,
  /** What a police car takes before it is a wreck: m/s of jolts beyond the first few */
  toughness: 11,
  toughnessFrom: 3,
} as const;
