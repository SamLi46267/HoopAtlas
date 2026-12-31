import type { PlaybookAction, PlaybookData, PlaybookKeyframe } from '../types';

type Point = { x: number; y: number };
type Step = {
  move?: Point;
  actor?: string;
  pass?: string;
  shot?: boolean;
  recover?: string;
  support?: Record<string, Point>;
};
type Route = {
  en: string;
  zh: string;
  steps: Step[];
  setup?: number;
};

const move = (x: number, y: number, support?: Step['support']): Step => ({ move: { x, y }, support });
const pass = (receiver: string): Step => ({ pass: receiver });
const shoot: Step = { shot: true };
const route = (en: string, zh: string, ...steps: Step[]): Route => ({ en, zh, steps });
const from = (setup: number, plan: Route): Route => ({ ...plan, setup });

const reads: Record<number, Record<string, Route>> = {
  1: {
    A: route('Floater over X5', '迎着 X5 抛投', shoot),
    B: route('Snake dribble', '蛇形运球', move(20, 15), move(24, 14)),
    C: route('Pocket pass → O5', '击地传给顺下的 O5', pass('O5')),
    D: route('Kick-out → O2', '分球给侧翼 O2', pass('O2')),
  },
  2: {
    B: route('Short roll → O5', '短顺下传给 O5', pass('O5')),
    C: route('Retreat and swing → O2', '后撤转移给 O2', move(24, 36), pass('O2')),
    D: route('Skip pass → O3', '大范围转移给 O3', pass('O3')),
  },
  3: {
    A: route('Baseline drive', '底线突破', move(42, 6), move(28, 6)),
    B: route('Step-back three', '后撤步三分', move(48, 11), shoot),
    C: route('Pick and pop → O5', '掩护外弹传给 O5', pass('O5')),
    D: route('Baseline skip → O4', '底线横传给 O4', move(40, 7), pass('O4')),
  },
  4: {
    A: route('Wing pass → O2', '分球给侧翼 O2', pass('O2')),
    B: route('Euro-step finish', '欧洲步终结', move(79, 21), move(84, 27), shoot),
    C: route('Trailer → O4', '回传给跟进的 O4', pass('O4')),
    D: from(0.4, route('Pull-up three', '急停三分', move(62, 25), shoot)),
  },
  5: {
    A: route('Attack, then drop → O2', '吸引防守后分给 O2', move(82, 21), pass('O2')),
    C: from(0.85, route('Early lob → O2', '提前吊给 O2', { pass: 'O2', support: { O2: { x: 85, y: 29 } } })),
    D: route('Elbow pull-up', '肘区急停跳投', move(75, 18), shoot),
  },
  6: {
    A: route('Protect the rim', '保护篮筐', move(86, 25)),
    B: route('Stunt at O1', '假扑 O1', move(77, 25), move(82, 25)),
    C: route('Close out O2', '扑防 O2', move(81, 14)),
    D: route('Jump the O1 → O3 lane', '抢断 O1 给 O3 的传球', move(78, 35)),
  },
  7: {
    B: route('Kick-out → O2', '分球给 O2', pass('O2')),
    C: route('Baseline cutter → O3', '传给底线空切的 O3', pass('O3')),
    D: route('Turnaround fadeaway', '转身后仰跳投', move(15, 13), shoot),
  },
  8: {
    A: from(0.5, route('Curl and catch → O2', '卷切接球 O2', move(29, 13), pass('O2'), shoot)),
    B: from(0.5, route('Flare for three → O2', '外弹接球三分 O2', move(44, 24), pass('O2'), shoot)),
    C: from(0.5, route('Slip and seal', '反跑卡位', move(35, 11, { X4: { x: 32, y: 12 }, X2: { x: 37, y: 17 } }))),
    D: route('Attack the closeout', '攻击扑防', move(32, 12)),
  },
  9: {
    A: route('Contest O1', '干扰 O1', move(24, 7)),
    B: route('Stunt, recover to O4', '假扑后回防 O4', move(23, 10), move(8, 7)),
    C: route('Set for a charge', '站定造进攻犯规', move(23, 10)),
    D: from(0.4, route('Stay with O4', '紧贴 O4', move(8, 7, { O1: { x: 26, y: 10 } }))),
  },
  10: {
    A: route('Hit ahead → O1', '长传快下的 O1', pass('O1')),
    B: route('Push the middle', '中路推进', move(48, 21), move(55, 25)),
    C: from(0.4, route('Guard outlet → O3', '交给主控 O3', pass('O3'))),
    D: route('Outlet → O3, then trail', '出球给 O3 后拖车跟进', pass('O3'), move(61, 25, { O3: { x: 69, y: 17 } })),
  },
  11: {
    A: from(0.5, route('High post → O4', '高位传给 O4', pass('O4'))),
    B: from(0.5, route('Deep three', '超远三分', move(29, 33), shoot)),
    C: from(0.5, route('Split the seam', '突破联防结合部', move(26, 21))),
    D: route('Short-corner dive → O5', '短角空切 O5', { actor: 'O5', move: { x: 29, y: 6 } }, pass('O5')),
  },
  12: {
    A: from(0.4, route('Screen and isolate', '掩护换防后单打', move(22, 26, { O3: { x: 23, y: 23 } }), move(17, 20, { X3: { x: 17, y: 16 } }))),
    C: route('Step-back jumper', '后撤步跳投', move(22, 21), shoot),
    D: route('Drive and kick → O4', '突分底角 O4', move(21, 11, { X4: { x: 17, y: 10 } }), pass('O4')),
  },
  13: {
    A: route('Pop and catch → O2', '外弹接球 O2', move(25, 31), pass('O2'), shoot),
    B: from(0.4, route('Slip to the rim → O2', '顺下接球 O2', move(29, 7), pass('O2'), shoot)),
    C: route('Catch, drive and kick → O4', '接球突破后分给 O4', pass('O2'), move(33, 15), pass('O4')),
    D: from(0.4, route('Hold the screen, then crash', '掩护后冲抢篮板', move(25, 13.5), move(29, 9))),
  },
  14: {
    A: route('Pull-up three', '急停三分', move(33, 29), shoot),
    B: route('Reject and drive', '反跑突入禁区', move(39, 17), move(29, 11)),
    C: route('Draw help, feed O5', '吸引协防后传给 O5', move(38, 17, { X5: { x: 36, y: 15 } }), pass('O5')),
    D: route('Fake, swing weak side → O1', '假突后转移给弱侧 O1', move(32, 22), pass('O1')),
  },
  15: {
    A: route('Backdoor pass → O1', '反跑传给 O1', pass('O1')),
    B: route('Face up at the elbow', '肘区面筐跳投', shoot),
    C: route('Pitch and re-screen → O2', '手递手后再掩护 O2', move(37, 17, { O2: { x: 40, y: 16 } }), pass('O2'), move(37, 14)),
    D: route('Back down X5', '背打 X5', move(30, 10, { X5: { x: 27, y: 9 } })),
  },
  16: {
    A: route('Middle catch, hit ahead → O3', '中路接球后长传 O3', pass('O3')),
    B: route('Dribble through pressure', '运球破紧逼', move(53, 20), move(68, 21)),
    C: from(0.5, route('Sideline sprint → O2', '沿边线快下接球 O2', move(75, 6), pass('O2'))),
    D: from(0.5, route('Screen and trail', '掩护后拖后保护', move(20, 15), move(26, 15, { O1: { x: 34, y: 8 } }))),
  },
  17: {
    A: from(0.45, route('Fight over the screen', '挤过掩护', move(20, 26), move(21, 22, { O1: { x: 24, y: 20 } }))),
    B: route('Switch onto O5', '换防 O5', move(22, 11, { X5: { x: 24, y: 15 } })),
    C: from(0.45, route('Blitz O1 with X5', '与 X5 夹击 O1', move(25, 27, { X5: { x: 20, y: 24 } }))),
    D: route('Funnel and recover', '引导突破后回防', move(21, 18), move(23, 15, { O1: { x: 26, y: 13 } })),
  },
  18: {
    A: route('Drop to the rim', '沉退护框', move(25, 6)),
    B: from(0.45, route('Switch onto O1', '换防 O1', move(22, 23, { X1: { x: 25, y: 18 }, O5: { x: 26, y: 15 } }))),
    C: from(0.45, route('Hedge and recover', '延误后回位', move(22, 30), move(25, 8, { O5: { x: 28, y: 10 } }))),
    D: route('Deny the O1 → O5 lob', '封堵 O1 给 O5 的空接', move(22, 12), move(24.5, 12.5)),
  },
  19: {
    A: from(0.75, route('High-hand closeout', '高举手扑防', move(7, 7))),
    B: from(0.75, route('Fly at O4', '飞扑 O4', move(5, 9))),
    C: from(0.75, route('Controlled closeout', '留步扑防', move(8.5, 7))),
    D: from(0, route('Intercept the skip', '抢断横传', { ...move(13, 12), recover: 'X4' })),
  },
  20: {
    A: route('Early rim pressure', '快攻冲击篮筐', move(78, 21), move(86, 23)),
    B: route('Sprint to the corner for three', '快下到底角投三分', move(77, 2), shoot),
    C: route('Hit ahead → O5', '长传给快下的 O5', pass('O5')),
    D: from(0.8, route('Set the offense', '落位组织进攻', move(60, 25))),
  },
  21: {
    A: route('Corner catch → O4', '底角接球 O4', pass('O4'), shoot),
    B: route('Lift to the wing', '上提到侧翼', move(44, 17)),
    C: route('Baseline cut', '沿底线空切', move(30, 5.5)),
    D: route('Crash the glass', '冲抢篮板', move(29, 9)),
  },
  22: {
    A: route('Seal X1 and finish', '卡住 X1 后终结', move(30, 8, { X1: { x: 27, y: 9 } }), shoot),
    B: route('Shoot over X1', '迎着 X1 干拔', move(34, 13), shoot),
    C: route('Draw two, find O3', '吸引包夹后传给 O3', move(31, 9, { X3: { x: 34, y: 11 } }), pass('O3')),
    D: route('Blow by X1', '突破 X1', move(31, 7), move(27, 6)),
  },
  23: {
    A: from(0.8, route('Step-back three', '后撤步三分', move(28, 31), shoot)),
    C: route('Draw help, lob → O5', '吸引协防后空接 O5', move(22, 13, { O5: { x: 29, y: 6 } }), pass('O5')),
    D: route('Midrange pull-up', '中距离急停跳投', move(29, 17), shoot),
  },
  24: {
    A: from(0.5, route('Dive on the loose ball', '倒地拼抢', { ...move(47, 24, { X1: { x: 51, y: 23 } }), recover: 'O1' })),
    B: from(0.5, route('Scoop, hit ahead → O2', '捞球后长传 O2', { ...move(47, 24, { X1: { x: 51, y: 23 } }), recover: 'O1' }, pass('O2'))),
    C: route('Secure and settle', '护球降速', move(44, 22)),
    D: from(0.5, route('O3 recovers, O1 leaks out', 'O3 控球，O1 快下', { actor: 'O3', move: { x: 47, y: 24 }, recover: 'O3', support: { X1: { x: 51, y: 21 } } }, move(64, 24))),
  },
};

export function interpPos(kfs: PlaybookKeyframe[], t: number): { x: number; y: number } {
  if (kfs.length === 0) return { x: 0, y: 0 };
  if (t <= kfs[0].t) return { x: kfs[0].x, y: kfs[0].y };
  for (let i = 0; i < kfs.length - 1; i++) {
    const a = kfs[i];
    const b = kfs[i + 1];
    if (t >= a.t && t <= b.t) {
      const span = Math.max(0.0001, b.t - a.t);
      const local = (t - a.t) / span;
      const ease = local * local * (3 - 2 * local);
      return { x: a.x + (b.x - a.x) * ease, y: a.y + (b.y - a.y) * ease };
    }
  }
  const last = kfs[kfs.length - 1];
  return { x: last.x, y: last.y };
}

export type Lane = PlaybookAction & { receiver?: string; defense?: boolean; shot?: boolean };

export function prepareRoutes(questionId: number, playbook: PlaybookData) {
  const user = playbook.players.find(player => player.isUser)!;
  const rim = playbook.court === 'half' ? { x: 25, y: 5.25 } : { x: 88.75, y: 25 };
  const branches = Object.entries(playbook.optionBranches ?? {}).map(([key, original]) => {
    const plan = reads[questionId]?.[key];
    const setup = plan?.setup ?? 1;
    const steps: Step[] = plan?.steps ?? [{ move: original.playerMoves[user.id] }];
    const start = steps.length > 1 ? 0.54 : 0.64;
    const positions: Record<string, Point> = {};
    const tracks: Record<string, PlaybookKeyframe[]> = {};
    for (const player of playbook.players) {
      const point = interpPos(player.keyframes, setup);
      positions[player.id] = point;
      tracks[player.id] = [{ ...point, t: start }];
    }
    let holder = playbook.ball.findLast(frame => frame.t <= setup)!.holder;
    const ball = [{ ...interpPos(playbook.ball, setup), t: start }];
    const lanes: Lane[] = [];
    const flights: { start: number; end: number; height: number }[] = [];
    for (const [index, step] of steps.entries()) {
      const time = start + (0.95 - start) * (index + 1) / steps.length;
      const actor = step.actor ?? user.id;
      const last = ball.at(-1)!;
      if (step.move) {
        const origin = positions[actor];
        const defense = actor.startsWith('X');
        if (origin.x !== step.move.x || origin.y !== step.move.y) {
          lanes.push({ type: holder === actor ? 'drive' : 'cut', defense, optionKey: key,
            x1: origin.x, y1: origin.y, x2: step.move.x, y2: step.move.y });
        }
        positions[actor] = step.move;
      }
      Object.assign(positions, step.support);
      holder = step.pass ?? step.recover ?? holder;
      const target = step.shot ? rim : positions[holder] ?? last;
      if (step.pass || step.shot) {
        lanes.push({ type: 'pass', receiver: step.pass, shot: step.shot, optionKey: key,
          x1: last.x, y1: last.y, x2: target.x, y2: target.y });
        flights.push({ start: last.t, end: time, height: step.shot ? 28 : 13 });
      }
      for (const [id, track] of Object.entries(tracks)) track.push({ ...positions[id], t: time });
      ball.push({ ...target, t: time });
    }
    return [key, {
      start, setup, tracks, ball, flights, lanes,
      callout_en: plan?.en ?? original.callout_en,
      callout_zh: plan?.zh ?? original.callout_zh,
    }] as const;
  });
  return Object.fromEntries(branches);
}
