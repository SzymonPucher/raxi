import { msg, t } from '../../i18n';
import { BALANCE as B } from '../../core/config/balance';
import { POLICE } from '../../core/config/police';
import { PASSENGER_TYPES } from '../../gameplay/Passenger';
import { keyboardScene, padScene, touchScene } from './controlScenes';
import { garageScene, powerScene } from './garageScenes';
import { policeScene } from './policeScene';
import { clockScene, fareScene, passengerScene, styleScene } from './rideScenes';
import { Scene } from './Scene';

export interface Variant {
  id: string;
  /** In English, translated where it is shown */
  label: string;
  icon: string;
  scene: Scene;
  points?: () => string[];
}

export interface Topic {
  id: string;
  icon: string;
  title: string;
  /** What to remember, in the current language */
  points: () => string[];
  /** One picture, or several to switch between */
  variants: readonly Variant[];
  /** Whether the pictures take turns until someone picks one */
  takeTurns?: boolean;
}

const only = (scene: Scene): Variant[] => [{ id: 'only', label: '', icon: '', scene }];
const percent = (share: number): number => Math.round(share * 100);
const reset = { hold: B.resetHoldTime, cost: B.resetTimePenalty };

export const TOPICS: readonly Topic[] = [
  {
    id: 'controls',
    icon: '🎮',
    title: msg('Controls'),
    points: () => [],
    variants: [
      {
        id: 'keyboard',
        label: msg('Keyboard'),
        icon: '⌨️',
        scene: keyboardScene,
        points: () => [
          t(
            '<kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> or the arrow keys drive, <kbd>Space</kbd> drifts.'
          ),
          t(
            '<kbd>Q</kbd> <kbd>E</kbd> <kbd>F</kbd> fire your powers, <kbd>Shift</kbd> fires the nitro.'
          ),
          t(
            '<kbd>B</kbd> starts a garage break. <kbd>Z</kbd> <kbd>X</kbd> are the blinkers, <kbd>H</kbd> is the horn, <kbd>C</kbd> looks back.'
          ),
          t(
            '<kbd>T</kbd> turns the taxi around when it hardly moves. Stuck? Hold <kbd>R</kbd> for {hold} s, it costs {cost} s.',
            reset
          ),
        ],
      },
      {
        id: 'touch',
        label: msg('Touch'),
        icon: '📱',
        scene: touchScene,
        points: () => [
          t('Your left thumb steers with the slider.'),
          t(
            'Your right thumb can stay on the screen: slide from <strong>GAS</strong> to <strong>BRAKE</strong>, up to <strong>DRIFT</strong>, or over a power to fire it.'
          ),
          t('Once you stand still, the brake reverses.'),
          t(
            '🛒 starts a garage break. The blinkers are under ⋯. Stuck? Open ⋯ and hold the reset for {hold} s, it costs {cost} s.',
            reset
          ),
        ],
      },
      {
        id: 'pad',
        label: msg('Xbox pad'),
        icon: '🎮',
        scene: padScene,
        points: () => [
          t(
            '<kbd>RT</kbd> is gas, <kbd>LT</kbd> brakes, the left stick steers and <kbd>A</kbd> drifts.'
          ),
          t(
            '<kbd>X</kbd> <kbd>Y</kbd> <kbd>RB</kbd> fire your powers, <kbd>B</kbd> fires the nitro.'
          ),
          t(
            'D-pad: <kbd>↑</kbd> garage break, <kbd>←</kbd> <kbd>→</kbd> blinkers, <kbd>↓</kbd> turns the taxi around.'
          ),
          t(
            'Press the left stick for the horn, the right one to look back. Stuck? Hold <kbd>View</kbd> for {hold} s, it costs {cost} s.',
            reset
          ),
        ],
      },
    ],
  },
  {
    id: 'fares',
    icon: '🚖',
    title: msg('Fares'),
    points: () => [
      t(
        'Stop in a ring to pick someone up. The color tells how far they go: <strong class="green">green</strong> is short, <strong class="yellow">yellow</strong> medium, <strong class="red">red</strong> long.'
      ),
      t(
        'Follow the green arrow to the green light and stop there. Longer rides give more cash and more time.'
      ),
      t(
        'Pick up the next passenger within {seconds} s and the delivery combo grows, up to ×{max} cash.',
        { seconds: B.deliveryComboWindow, max: B.deliveryComboMax }
      ),
      t('Take far too long and the passenger gets out. That costs ${cash}.', {
        cash: B.abandonCashPenalty,
      }),
    ],
    variants: only(fareScene),
  },
  {
    id: 'clock',
    icon: '⏱️',
    title: msg('The clock'),
    points: () => [
      t(
        'A shift starts with <strong>{seconds} s</strong>, and the clock waits for your first pickup.',
        { seconds: B.shiftStartTime }
      ),
      t('Pickups and deliveries add time. When it reaches 0:00, the shift is over.'),
      t(
        'Every {rides} deliveries the shift gets harder: less extra time and more traffic, later also rain, rush hours and road works.',
        { rides: B.deliveriesPerTier }
      ),
      t('Arrive with more than <strong>3:00</strong> and the rest is paid out: ${cash} a second.', {
        cash: B.payOutPerSecond,
      }),
    ],
    variants: only(clockScene),
  },
  {
    id: 'style',
    icon: '🔥',
    title: msg('Style'),
    points: () => [
      t(
        'Drifts, near misses, jumps, spins and fast bends earn style. So does driving above {speed} km/h.',
        { speed: B.styleSpeedMinKmh }
      ),
      t('Do the next trick within {seconds} s and the combo climbs, up to ×{max}.', {
        seconds: B.styleComboWindow,
        max: B.styleComboMax,
      }),
      t('A crash breaks the combo and hurts your safety rating.'),
      t('Passengers who love style pay for it. Grandma does not.'),
    ],
    variants: only(styleScene),
  },
  {
    id: 'passengers',
    icon: '👵',
    title: msg('Passengers'),
    takeTurns: true,
    points: () => [
      t(
        'Everyone weighs <strong>speed</strong>, <strong>style</strong> and <strong>safety</strong> differently. Together they make your grade, from D to S.'
      ),
      t(
        'An <strong>S</strong> needs {s}%, an <strong>A</strong> {a}%. Good grades give more time, and an S also pays ×{tips} tips.',
        { s: percent(B.grades.S), a: percent(B.grades.A), tips: B.gradeSTipMultiplier }
      ),
      t(
        'Red lights cost nothing. Crashes do, and with <strong>Grandma</strong> they count two and a half times.'
      ),
      t('Running someone over takes {safety}% of your safety and {damage}% of the taxi.', {
        safety: percent(B.safetyPedestrianHit),
        damage: B.damagePedestrianHit,
      }),
    ],
    variants: Object.values(PASSENGER_TYPES).map(({ id, name, emoji }) => ({
      id,
      label: name,
      icon: emoji,
      scene: passengerScene(id),
    })),
  },
  {
    id: 'powers',
    icon: '⚡',
    title: msg('Powers'),
    points: () => [
      t(
        'After rides {rides} and then after every third one you pick a card. Skipping gives +{seconds} s.',
        { rides: B.draftEarlyRides.join(', '), seconds: B.draftSkipTimeBonus }
      ),
      t(
        'The colored words show which cards belong together. A taxi built around one color beats a random one.'
      ),
      t('Some cards make a <strong>pair</strong>. The ones you find go into your notebook.'),
      t(
        "Abilities are fired by you and then reload. A 😈 Devil's Deal helps a lot, but it comes with a <strong>curse</strong>."
      ),
    ],
    variants: only(powerScene),
  },
  {
    id: 'garage',
    icon: '🔧',
    title: msg('Garage'),
    points: () => [
      t('Crashes damage the taxi. Under <strong>{percent}%</strong> it gets slower and slower.', {
        percent: B.carPerfThreshold,
      }),
      t(
        'With an empty cab and more than {seconds} s left you can take a break. The clock stops until you go back to work, and your powers still do their job.',
        { seconds: B.minTimeForBreak }
      ),
      t(
        'The cyan line leads to a garage. There your cash buys powers and repairs, and lifts curses.'
      ),
      t('Cash you spend still counts for your score, so do spend it.'),
    ],
    variants: only(garageScene),
  },
  {
    id: 'police',
    icon: '🚓',
    title: msg('Police'),
    points: () => [
      t(
        'A chase starts when you go over <strong>{mult}×</strong> the speed limit next to a patrol car, hit one, or hit somebody else in its view.',
        { mult: POLICE.speedingMult }
      ),
      t(
        'Every patrol car that sees you then joins in, and whatever else you do on the way makes the <strong>fine</strong> higher.'
      ),
      t(
        'Get out of their sight and stay there while the star flashes. The garages are closed until then, but a break stops the clock.'
      ),
      t(
        'Stand still next to them and they have you. That costs ${min} to ${max}, and if you cannot pay, the shift is over.',
        { min: POLICE.fineMin, max: POLICE.fineMax }
      ),
    ],
    variants: only(policeScene),
  },
];
