/**
 * 官方 ship_l2d 互动表接入（第一版：ougen_8 / skinId 403037）
 *
 * 数据来源：/tools/ship_l2d_cn.json
 *  - 每行 = 一个命中 drawable（4 顶点四边形）或一个参数监听规则
 *  - mode 1 + action_trigger.action：点中命中区后播放指定动作
 *  - mode 1 + parameter + circle：在命中区里圈划，切换参数（丝袜/衣物/鞋/表情等）
 *  - mode 1 + action_trigger.circle：圈划触发，参数范围见 range
 *  - listener_data.change：参数到达阈值时触发动作（但tHeart / KissShow）
 *
 * 注意：命中片大量是 opacity=0 的透明四边形，不能按普通 drawable 过滤。
 */

import { CubismMatrix44 } from '@framework/math/cubismmatrix44';

import type { LAppModel } from './lappmodel';
import type { LAppView } from './lappview';
import { Gestures } from './azur_gestures';
import type { Contribution, GestureRule, Point } from './azur_gestures';

export interface ShipL2DRule {
  key: string;
  drawable: string;
  mode: number;
  parameter: string;
  action: string;
  /** action_trigger.action 为数组时的全部候选动作（官方语义：命中时随机选一个）。 */
  actionOptions: string[];
  circle: boolean;
  range: [number, number];
  ignore: string[];
  idle: number | null;
  conditionIdleOn: number[] | null;
  listener: Array<{ actions: string[]; value: number; type: number }>;
  raw: any;
}

export interface ScreenQuad {
  key: string;
  drawable: string;
  kind: 'action' | 'circle' | 'drag';
  action: string;
  parameter: string;
  points: Array<{ x: number; y: number }>;
  center: { x: number; y: number };
  /** 当前模型姿态下四边形是否落在可视画布内（很多官方命中片被 moc3 停在画外） */
  onScreen: boolean;
  /** 调试：实时网格（未经粘性缓存替换）的屏幕顶点/是否在画布内 */
  livePoints?: Array<{ x: number; y: number }>;
  liveOnScreen?: boolean;
  /** 调试：本条四边形是否来自 Drag15/16 的最后可见位置缓存（而非实时网格） */
  usingCache?: boolean;
}

export interface InteractionLog {
  time: number;
  type: string;
  text: string;
}

// 官方触发表静态校验：ship_skin_id 能匹配、且 drawable/parameter/action 引用在本地模型中全都存在。
// 未列入的皮肤（数据部分缺失 / action_list、按住型触发尚未适配）仍可通过 ?shipL2D=1 强制尝试。
const ENABLED_ASSETS = new Set([
  'adaerbote_3', 'aersasi_2', 'aersasi_3', 'aijier_3', 'aijier_3_hx', 'ailunsamuna_3',
  'ankeleiqi_2', 'ankeleiqi_2_hx', 'ankeleiqi_3', 'anninvwang_2', 'baifeng_2', 'bailong_3',
  'banerwei_3', 'beianpudunII_2', 'bisimai_4', 'chuyue_2', 'dafeng_3', 'dafeng_6',
  'dafeng_7', 'daofeng_5', 'daofeng_5_hx', 'dewenjun_2', 'dulianglai_2', 'feiteliedadi_4',
  'feiteliekaer_3', 'fulici_2', 'geliqiya_2', 'guandao_2', 'hailunna_4', 'jianwu_2',
  'jinjiang_2', 'jinluhao_2', 'junzhu_5', 'kebensi_2', 'kelaimengsuo_2', 'kelifulan_8',
  'kuersike_2', 'lafeiII_3', 'lafeier_2', 'liekexingdunII_2', 'longwu_2', 'luoma_2',
  'lupuleixite_2', 'masaina_2', 'meiyinci_3', 'mojiaduoer_2', 'mojiaduoer_3', 'naximofu_2',
  'nengdai_3', 'ougen_6', 'ougen_6_hx', 'ougen_8', 'qianwei_2', 'qisheng_2',
  'qiye_9', 'shengluyisi_5', 'sitelasibao_2', 'sitelasibao_2_hx', 'siwanshi_3', 'suweiaitongmeng_2',
  'suweiaitongmeng_3', 'tiancheng_3', 'tiancheng_cv_2', 'wuerlixi_3', 'wuqi_3',
  // action_trigger.action 为数组、静态校验通过的模型（命中时随机选一个动作）
  'chaijun_5', 'xingdengbao_2',
  // 其余 action 数组/action_list 模型：交给官方 Gestures 状态机处理
  'wuzang_3', 'xinzexi_3',
  'wuqi_3_hx', 'xiafei_4', 'xingdengbao_3', 'xinnong_3', 'xinnong_5', 'xinnong_6',
  'xinzexi_5', 'yibei_3', 'yilishabai_6', 'yuanchou_3', 'yuekechengII_3', 'yunxian_2',
  'yunxian_3', 'z13_2', 'zengkehaijunshangjiang_2', 'zhangwu_2', 'zhaohe_3', 'zhenzhuhao_2',
]);
export function isAssetEnabled(asset: string): boolean {
  return ENABLED_ASSETS.has(asset) || new URLSearchParams(location.search).get('shipL2D') === '1';
}
const CONFIG_URL = '/tools/ship_l2d_cn.json';

let allConfig: Record<string, any> | null = null;
let configPromise: Promise<Record<string, any>> | null = null;

let rules: ShipL2DRule[] = [];
let active = false;
let debug = false;
let activeAsset = '';
let activeSkinId = '';
let activationToken = 0;

let modelProvider: (() => LAppModel | undefined) | null = null;
let viewProvider: (() => LAppView | undefined) | null = null;

let suppressTapUntil = 0;
let lastListenerValues = new Map<string, number>();

/** 非 ougen_8：官方 ship_l2d Gestures 状态机（按官方语义处理重复规则/条件/按住/参数等） */
let officialGestures: Gestures | null = null;
let officialRows: any[] = [];
let officialGestureRaf = 0;
let officialGestureLastTs = 0;
let officialGestureBoundModel: LAppModel | null = null;
let officialPressActive = false;

const logs: InteractionLog[] = [];

let overlay: HTMLCanvasElement | null = null;
let legend: HTMLElement | null = null;
let rafId = 0;
let lastHit: ShipL2DRule | null = null;
/** 被动作曲线覆盖的监听写入：等动作播完再落值，避免图案在开头就整块出现 */
const pendingListeners = new Map<string, number>();

interface CircleTracker {
  rule: ShipL2DRule;
  points: Array<{ x: number; y: number }>;
  startedAt: number;
}
let circle: CircleTracker | null = null;

/** ougen_8 旧交互：offset_x/offset_y 型拖动参数（TouchDrag20 → MoveCamera） */
interface ParamDragTracker {
  rule: ShipL2DRule;
  startGame: Point;
  startValue: number;
}
let paramDrag: ParamDragTracker | null = null;


/* ---------------- 主行为 / 次级行为队列 ----------------
 * 初级行为（动作）播放期间，后续点击、圈划、参数监听都只入队；
 * 等初级行为真正播完（onFinished）后再启动下一条，绝不中途 stopAllMotions。
 */
interface QueueItem {
  kind: 'action' | 'param';
  group?: string;
  rule?: ShipL2DRule;
  label: string;
}
const MAX_QUEUE = 12;
let queue: QueueItem[] = [];
let busy: {
  token: number;
  group: string;
  serial: number;
  startedAt: number;
  pollTimer: number;
  safetyTimer: number;
  cycleTimer: number;
} | null = null;
let busyToken = 0;
let flushingQueue = false;
/** 初级动作播完一轮后仍保持循环显示的组名（不自动回 idle，等待次级触发） */
let heldGroup = '';
const durationCache = new Map<string, number>();
let stateIdleTimer = 0;
/** 当前所处的那一级状态 idle（例如 idle7）；无 idle 映射的动作结束后要回到它 */
let previousStateIdleGroup = 'idle';
/** 当前播放的 motion 状态名与归一化时间基线（供官方 type10 使用） */
let motionStateName = 'idle';
let motionStateStartedAt = 0;
let motionStateDuration = 0;
/**
 * 圈划热区（Drag15/Drag16）的 drawable 在 Stock1/Stock2 切换后会被移到画外。
 * 不能缓存死屏幕坐标：那样模型摇摆、滚轮缩放、窗口/全屏尺寸变化后橙色框会留在原地。
 * 这里记录「最后一次完整可见时的四边形」+ 同一时刻若干活体锚点 drawable 的屏幕外接框；
 * 隐藏期间每帧用锚点当前的位移/缩放把缓存四边形重新映射到屏幕，保证橙色框与命中区跟着模型走。
 */
interface StickyAnchorFrame { cx: number; cy: number; w: number; h: number; }
interface StickyQuadCache {
  points: Array<{ x: number; y: number }>;
  anchors: Record<string, StickyAnchorFrame>;
}
const lastCircleQuads = new Map<string, StickyQuadCache>();

/**
 * 每个玩法状态里，与 Drag15/16 同动的活体锚点（按优先级）。
 * - idle：Drag15 与 Drag16 彼此刚性同动；两者都隐藏时用 ArtMesh239（腰臀处一直显示的窄带网格，实测与二者零偏差同动）。
 * - idle9：Drag15/16 轨迹不同，分别用同属身体变形的 ArtMesh827/839、ArtMesh829 作锚点
 *   （这些网格即使透明度被服饰参数切为 0，顶点仍由同一套形变驱动、不会被停到画外）。
 */
const STICKY_ANCHOR_CHAIN: Record<string, Record<string, string[]>> = {
  idle: {
    TouchDrag15: ['TouchDrag16', 'ArtMesh239'],
    TouchDrag16: ['TouchDrag15', 'ArtMesh239'],
  },
  idle9: {
    TouchDrag15: ['ArtMesh827', 'ArtMesh839'],
    TouchDrag16: ['ArtMesh829'],
  },
};
/** 首轮进入状态 idle 时，先把手型参数切到 idle 目标，避免身体交叉淡化时手部晚出现 */
const HAND_SYNC_PARAMS = ['Param31', 'Param163'];
let handSyncTimer = 0;
let handSyncModel: LAppModel | null = null;

function clearHandSync(): void {
  if (handSyncTimer) {
    window.clearTimeout(handSyncTimer);
    handSyncTimer = 0;
  }
  const model = handSyncModel;
  handSyncModel = null;
  if (model) {
    for (const name of HAND_SYNC_PARAMS) model.setParameterOverride(name, null);
  }
}

function log(type: string, text: string): void {
  const entry = { time: Date.now(), type, text };
  logs.push(entry);
  if (logs.length > 300) logs.shift();
  if (debug) {
    // 控制台日志是自动测试的主要证据
    console.log(`[shipL2D] ${type}: ${text}`);
  }
}

function notify(message: string, detail?: Record<string, any>): void {
  window.dispatchEvent(
    new CustomEvent('azuregravure:shipL2D', {
      detail: { message, ...(detail ?? {}) },
    })
  );
}

function currentCanvas(): HTMLCanvasElement | null {
  return document.querySelector('body > canvas') as HTMLCanvasElement | null;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function buildProjection(model: LAppModel, view: LAppView): CubismMatrix44 | null {
  if (!model.getModel()) return null;
  // 命中检测的空间是「模型矩阵变换后的视图坐标」：
  // isHit = modelMatrix^-1(point) 与 raw vertex 比较。
  // 因此这里只乘 modelMatrix，再经 viewToScreenPoint 变到屏幕。
  const modelMatrix = new CubismMatrix44();
  modelMatrix.setMatrix(model.getModelMatrix().getArray());
  return modelMatrix;
}

function projectPoint(
  projection: CubismMatrix44,
  view: LAppView,
  x: number,
  y: number
): { x: number; y: number } {
  const m = projection.getArray();
  const vx = m[0] * x + m[4] * y + m[12];
  const vy = m[1] * x + m[5] * y + m[13];
  return view.viewToScreenPoint(vx, vy);
}

/** 规则对应的屏幕四边形；用于调试叠加层与自动测试 */
/** Drag15/16 的圈划网格会被 Stock1/Stock2 参数移到画外；只有这两个热区沿用最后可见位置。 */
/** Cubism 四边形顶点顺序可能是 TR/TL/BR/BL（交叉），射线法前先按角度排成凸环 */
function orderRing(points: Array<{ x: number; y: number }>): Array<{ x: number; y: number }> {
  if (points.length < 4) return points;
  const cx = points.reduce((a, p2) => a + p2.x, 0) / points.length;
  const cy = points.reduce((a, p2) => a + p2.y, 0) / points.length;
  return points.slice().sort((a, b) => Math.atan2(a.y - cy, a.x - cx) - Math.atan2(b.y - cy, b.x - cx));
}

function pointInPolygon(points: Array<{ x: number; y: number }>, x: number, y: number): boolean {
  const ring = orderRing(points);
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i].x, yi = ring[i].y, xj = ring[j].x, yj = ring[j].y;
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function isStickyCircleRule(rule: ShipL2DRule): boolean {
  return rule.drawable === 'TouchDrag15' || rule.drawable === 'TouchDrag16';
}

/** 取一个活体锚点 drawable 当前的屏幕外接框；被参数停到画外/顶点异常时返回 null */
function getAnchorFrame(
  model: LAppModel,
  view: LAppView,
  projection: CubismMatrix44,
  drawable: string
): StickyAnchorFrame | null {
  const local = model.getDrawableQuadByName(drawable);
  if (local.length < 3) return null;
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const p of local) {
    // 被移出画面的网格 raw 顶点会停在 ±数百/±数万；正常参与形变的顶点都在模型坐标原点附近
    if (!Number.isFinite(p.x) || !Number.isFinite(p.y)) return null;
    if (Math.abs(p.x) > 100 || Math.abs(p.y) > 100) return null;
    const s = projectPoint(projection, view, p.x, p.y);
    if (!Number.isFinite(s.x) || !Number.isFinite(s.y)) return null;
    if (s.x < minX) minX = s.x;
    if (s.x > maxX) maxX = s.x;
    if (s.y < minY) minY = s.y;
    if (s.y > maxY) maxY = s.y;
  }
  const w = maxX - minX;
  const h = maxY - minY;
  if (!(w > 0.2) || !(h > 0.2)) return null;
  return { cx: (minX + maxX) / 2, cy: (minY + maxY) / 2, w, h };
}

/** 某一玩法状态下、某条粘性规则可用的锚点参考框（缓存更新时与目标四边形同一时刻采集） */
function collectStickyAnchors(
  model: LAppModel,
  view: LAppView,
  projection: CubismMatrix44,
  drawable: string
): Record<string, StickyAnchorFrame> {
  const out: Record<string, StickyAnchorFrame> = {};
  const chain = STICKY_ANCHOR_CHAIN[previousStateIdleGroup]?.[drawable] ?? [];
  for (const id of chain) {
    const frame = getAnchorFrame(model, view, projection, id);
    if (frame) out[id] = frame;
  }
  return out;
}

/**
 * 目标网格被服饰参数藏起来时，把缓存的四边形用锚点从「缓存时刻」映射到「当前时刻」：
 * 平移随模型摇摆、缩放随滚轮/窗口尺寸变化。没有可用锚点时返回 null（宁可不画，也不画错位置）。
 */
function resolveStickyPoints(
  model: LAppModel,
  view: LAppView,
  projection: CubismMatrix44,
  rule: ShipL2DRule
): Array<{ x: number; y: number }> | null {
  const cached = lastCircleQuads.get(`${previousStateIdleGroup}:${rule.key}`);
  if (!cached || cached.points.length < 3 || !rule.drawable) return null;
  const chain = STICKY_ANCHOR_CHAIN[previousStateIdleGroup]?.[rule.drawable] ?? [];
  for (const id of chain) {
    const ref = cached.anchors[id];
    if (!ref) continue;
    const cur = getAnchorFrame(model, view, projection, id);
    if (!cur) continue;
    const sx = cur.w / ref.w;
    const sy = cur.h / ref.h;
    if (!Number.isFinite(sx) || !Number.isFinite(sy) || sx < 0.02 || sx > 50 || sy < 0.02 || sy > 50) continue;
    return cached.points.map((p) => ({
      x: cur.cx + (p.x - ref.cx) * sx,
      y: cur.cy + (p.y - ref.cy) * sy,
    }));
  }
  return null;
}

export function getScreenQuads(): ScreenQuad[] {
  const model = modelProvider?.();
  const view = viewProvider?.();
  if (!model || !view || !model.isReady()) return [];
  const projection = buildProjection(model, view);
  if (!projection) return [];
  const out: ScreenQuad[] = [];
  for (const rule of rules) {
    if (!rule.drawable) continue;
    const local = model.getDrawableQuadByName(rule.drawable);
    if (local.length < 3) continue;
    const livePoints = local.map((p) => projectPoint(projection, view, p.x, p.y));
    const canvas = currentCanvas();
    const vw = canvas ? canvas.width / (window.devicePixelRatio || 1) : window.innerWidth;
    const vh = canvas ? canvas.height / (window.devicePixelRatio || 1) : window.innerHeight;
    const inView = (p: { x: number; y: number }) =>
      p.x >= -2 && p.x <= vw + 2 && p.y >= -2 && p.y <= vh + 2;
    let points = livePoints;
    const liveOnScreen = livePoints.some(inView);
    let onScreen = liveOnScreen;
    let usingCache = false;
    if (isStickyCircleRule(rule)) {
      // 只在完整可见时更新缓存：避免隐藏过程中把飞向画外的中间坐标记下来。
      // 按当前状态 idle 分组缓存：Drag15/16 只在本来就有它们的状态里可用，
      // 不能把默认 idle 的旧位置带到 idle7 等其他状态。
      const cacheKey = `${previousStateIdleGroup}:${rule.key}`;
      // 只要实时网格仍参与形变（raw 顶点在模型坐标原点附近）就刷新缓存——
      // 不要求所有顶点都在视口内：放大后热区可能只露出一部分，甚至暂时被裁到画外，
      // 它仍是"正确位置"，隐藏后要能靠锚点映射回当前缩放/窗口。
      // 被服饰参数停到远处的网格 raw 顶点在 ±数百/±数万，不会被误记。
      const liveGeometry = !busy && local.every(
        (p) => Number.isFinite(p.x) && Number.isFinite(p.y) && Math.abs(p.x) <= 100 && Math.abs(p.y) <= 100
      );
      if (liveGeometry) {
        // 缓存目标四边形的同时，记录同一时刻各锚点的屏幕外接框
        lastCircleQuads.set(cacheKey, {
          points: livePoints.map((p) => ({ x: p.x, y: p.y })),
          anchors: collectStickyAnchors(model, view, projection, rule.drawable),
        });
      }
      if (!onScreen && !busy) {
        // 被服饰参数隐藏：用锚点把缓存四边形映射到当前姿态/当前缩放/当前窗口尺寸
        const ghost = resolveStickyPoints(model, view, projection, rule);
        if (ghost && ghost.length >= 3) {
          points = ghost;
          onScreen = ghost.some(inView);
          usingCache = true;
        }
      }
    }
    const center = points.reduce(
      (acc, p) => ({ x: acc.x + p.x / points.length, y: acc.y + p.y / points.length }),
      { x: 0, y: 0 }
    );
    out.push({
      key: rule.key,
      drawable: rule.drawable,
      kind: rule.circle ? 'circle' : rule.action ? 'action' : 'drag',
      action: rule.action,
      parameter: rule.parameter,
      points,
      center,
      onScreen,
      livePoints,
      liveOnScreen,
      usingCache,
    });
  }
  return out;
}

export function hitTestAtView(model: LAppModel, x: number, y: number): ShipL2DRule | null {
  if (!active) return null;
  let bestOrder = -1;
  let topDrawable = '';
  let candidates: ShipL2DRule[] = [];
  for (const rule of rules) {
    if (!rule.drawable) continue;
    if (!model.hitTestById(rule.drawable, x, y)) continue;
    const order = model.getDrawableRenderOrderByName(rule.drawable);
    if (order > bestOrder) {
      bestOrder = order;
      topDrawable = rule.drawable;
      candidates = [rule];
    } else if (order === bestOrder && rule.drawable === topDrawable) {
      // 官方表里同一个 drawable 可能承载多条不同 action/param 的规则。
      // 旧逻辑固定取最后一条，导致其它行永远无法触发；按官方语义在命中时随机选一条。
      candidates.push(rule);
    }
  }
  if (candidates.length === 0) return null;
  return candidates[Math.floor(Math.random() * candidates.length)];
}

export function hitTestAtClient(
  model: LAppModel,
  view: LAppView,
  clientX: number,
  clientY: number
): ShipL2DRule | null {
  const p = view.screenToViewPoint(clientX, clientY);
  const direct = hitTestAtView(model, p.x, p.y);
  if (direct) return direct;
  // 圈划热区的网格被服饰参数隐藏（移到画外）后，按「缓存的最后可见四边形 + 锚点映射到当前」兜底命中。
  let best: ShipL2DRule | null = null;
  let bestOrder = -1;
  const projection = busy ? null : buildProjection(model, view);
  for (const rule of rules) {
    if (busy || !projection) break;
    if (!isStickyCircleRule(rule) || !rule.drawable) continue;
    const ghost = resolveStickyPoints(model, view, projection, rule);
    if (!ghost || ghost.length < 3) continue;
    // 射线法判断点是否在多边形内（先按角度排成凸环，顶点顺序可能是交叉的）。
    if (!pointInPolygon(ghost, clientX, clientY)) continue;
    const order = model.getDrawableRenderOrderByName(rule.drawable);
    if (order >= bestOrder) {
      bestOrder = order;
      best = rule;
    }
  }
  return best;
}

function clearBusyTimers(b: NonNullable<typeof busy>): void {
  if (b.pollTimer) window.clearInterval(b.pollTimer);
  if (b.safetyTimer) window.clearTimeout(b.safetyTimer);
  if (b.cycleTimer) window.clearTimeout(b.cycleTimer);
  b.pollTimer = 0;
  b.safetyTimer = 0;
  b.cycleTimer = 0;
}

function dropQueue(reason: string): void {
  if (queue.length === 0) return;
  log('queue-dropped', `${queue.length} items (${reason})`);
  queue = [];
}

/** 当前是否有初级动作在播放 */
export function isBusy(): boolean {
  return !!busy;
}

/**
 * 初级行为正常播完（onFinished）或被外部动作打断时释放锁。
 * 注意：外部动作（抽屉动作按钮等）打断初级时丢弃队列，不抢回优先级。
 */
function finishPrimary(token: number, reason: string): void {
  if (!busy || busy.token !== token) return;
  const b = busy;
  clearBusyTimers(b);
  busy = null;
  // 动作曲线播完后再写入监听目标值（图案保持在最终状态）
  if (pendingListeners.size > 0) {
    const model = modelProvider?.();
    if (model) {
      pendingListeners.forEach((value, name) => applyParameter(model, name, value, false));
    }
    pendingListeners.clear();
  }
  heldGroup = b.group;
  // 不自动回 idle：停在动作的最终姿态，持续显示新状态对应的命中区
  modelProvider?.()?.setHoldPose(true);
  modelProvider?.()?.setSuppressTransitionBlack(false);
  log('primary-finished', `${b.group}${reason === 'finished' ? '' : ` (${reason})`}`);
  window.setTimeout(() => flushQueue(), 0);
}

/** 初级动作对应的官方状态 idle 组：action_trigger_active.idle（0=idle，2..13=idle2..idle13） */
function stateIdleGroup(actionGroup: string): string {
  // 非 ougen_8 由官方 Gestures 的 active.idle 决定当前状态 idle。
  if (activeAsset !== 'ougen_8') return previousStateIdleGroup;
  const rule = rules.find((r) => r.actionOptions.indexOf(actionGroup) >= 0 && r.idle != null);
  // 没有 action_trigger_active.idle 的动作（touch_idle11/12/24、touch_drag1-3）
  // 属于上一级状态里的附加行为：结束后应回到触发它的那一级状态 idle，而不是退出到默认 idle。
  if (!rule || rule.idle == null) return previousStateIdleGroup;
  return rule.idle === 0 ? 'idle' : `idle${rule.idle}`;
}

/**
 * 初级动作第一轮结束后切到该状态对应的官方 idle：
 * - 该 idle 的首尾姿态差别由交叉淡化过渡；
 * - 完整播放一轮到 Duration 后，再以“不复位参数 + 接近整个周期的交叉淡化”重新开始，
 *   避免直接 loop 回绕到 moc3 默认（不可见）姿态导致黑屏。
 */
function startStateIdle(group: string, token: number, restart: boolean = false): void {
  if (busy || busyToken !== token || heldGroup !== group) return;
  const current = modelProvider?.();
  if (!current || !current.isReady()) return;
  const idleGroup = stateIdleGroup(group);
  const idleChanged = previousStateIdleGroup !== idleGroup;
  previousStateIdleGroup = idleGroup;
  if (idleChanged && activeAsset === 'ougen_8') {
    resetMoveCameraOnIdle(current);
    applyListeners(current, 3, Number(idleGroup.replace('idle', '')) || 0);
  }
  void current.fetchMotionDuration(idleGroup).then((rawDuration) => {
    if (busy || busyToken !== token || heldGroup !== group) return;
    const duration = rawDuration > 0 ? rawDuration : 8;
    // 首轮进入状态 idle 保持默认的平滑交叉淡化；
    // 手型参数在下面单独同步到 idle 目标，避免手部比身体晚出现。
    // 只有循环重播才用接近整个周期的长淡化，避免 idle 回绕跳变。
    const fade = restart ? Math.min(7.0, duration * 0.875) : undefined;
    current.setSuppressTransitionBlack(false);
    const started = current.startMotionByName(idleGroup, 3, undefined, false, fade, !restart);
    if (!started) return;
    motionStateName = idleGroup;
    motionStateStartedAt = performance.now();
    motionStateDuration = duration;
    if (!restart && activeAsset === 'ougen_8') {
      // 手型由 Param31/Param163 控制：如果跟着 0.4s 的交叉淡化走，
      // 手会先隐去再出现（身体已到位、手还晚半拍）。
      // 只把这两个参数在首帧切到 idle 的起始值，其余参数仍走正常淡入。
      clearHandSync();
      let applied = false;
      for (const name of HAND_SYNC_PARAMS) {
        const value = current.getMotionParameterStartValue(idleGroup, name);
        if (value != null) {
          current.setParameterOverride(name, value);
          applied = true;
        }
      }
      if (applied) {
        handSyncModel = current;
        const fadeMs = (fade != null ? fade : current.getMotionFade()) * 1000;
        handSyncTimer = window.setTimeout(() => {
          handSyncTimer = 0;
          const model = handSyncModel;
          handSyncModel = null;
          if (model) {
            for (const name of HAND_SYNC_PARAMS) model.setParameterOverride(name, null);
          }
        }, Math.max(0, fadeMs) + 80);
      }
    }
    current.setHoldPose(true);
    if (stateIdleTimer) window.clearTimeout(stateIdleTimer);
    stateIdleTimer = window.setTimeout(() => {
      stateIdleTimer = 0;
      startStateIdle(group, token, true);
    }, Math.max(500, duration * 1000 + 50));
    log('state-idle', `${group} -> ${idleGroup} (${restart ? 'restart' : 'start'}, fade=${fade == null ? 'default' : `${fade.toFixed(2)}s`}, dur=${duration}s)`);
  });
}

function startActionNow(
  model: LAppModel,
  group: string,
  fromQueue: boolean
): boolean {
  if (!group || busy) return false;
  clearHandSync();
  if (stateIdleTimer) {
    window.clearTimeout(stateIdleTimer);
    stateIdleTimer = 0;
  }
  const token = ++busyToken;
  const b = {
    token,
    group,
    serial: model.getMotionSerial(),
    startedAt: performance.now(),
    pollTimer: 0,
    safetyTimer: 0,
    cycleTimer: 0,
  };
  busy = b;
  heldGroup = '';
  // 初级行为播完后停在最终姿态（不自动回 idle），留足时间给次级触发
  const ok = model.startMotionByName(
    group,
    3,
    () => {
      finishPrimary(token, 'finished');
      // 所有初级动作：第一轮结束后切到该状态对应的官方 idle（身体待机 + 正确命中区位置）
      if (!busy && busyToken === token && heldGroup === group) {
        window.setTimeout(() => {
          startStateIdle(group, token);
        }, 0);
      }
    },
    false
  );
  if (!ok) {
    if (busy && busy.token === token) busy = null;
    log('action-missing', group);
    return false;
  }
  if (activeAsset === 'ougen_8') model.setSuppressTransitionBlack(true);
  b.serial = model.getMotionSerial();
  // 按 motion3 的 Meta.Duration 兜底释放主行为锁（正常情况下 onFinished 会先到）
  const cachedDuration = durationCache.get(group);
  motionStateName = group;
  motionStateStartedAt = performance.now();
  motionStateDuration = cachedDuration ?? 0;
  const scheduleCycleRelease = (durationSec: number): void => {
    if (!busy || busy.token !== token) return;
    const ms =
      durationSec > 0
        ? Math.max(100, durationSec * 1000 - (performance.now() - b.startedAt))
        : 5000;
    b.cycleTimer = window.setTimeout(
      () => finishPrimary(token, 'cycle-complete'),
      ms
    );
  };
  if (cachedDuration !== undefined) {
    scheduleCycleRelease(cachedDuration);
  } else {
    model
      .fetchMotionDuration(group)
      .then((durationSec) => {
        if (durationSec > 0) durationCache.set(group, durationSec);
        if (busy && busy.token === token) motionStateDuration = durationSec;
        scheduleCycleRelease(durationSec);
      })
      .catch(() => scheduleCycleRelease(0));
  }
  // 兜底：如果 onFinished 因异常没来，也不能永久锁死
  b.safetyTimer = window.setTimeout(
    () => finishPrimary(token, 'safety-timeout'),
    45000
  );
  // 轮询：如果外部动作（抽屉按钮/其它优先级动作）启动了，释放锁并丢弃队列
  b.pollTimer = window.setInterval(() => {
    if (!busy || busy.token !== token) {
      if (b.pollTimer) window.clearInterval(b.pollTimer);
      return;
    }
    if (model.getMotionSerial() !== b.serial) {
      clearBusyTimers(b);
      busy = null;
      log('primary-interrupted', `${b.group} by external motion`);
      heldGroup = '';
      model.setSuppressTransitionBlack(false);
      dropQueue('external motion');
    }
  }, 120);
  log(fromQueue ? 'action-queued-start' : 'action', group);
  if (activeAsset === 'ougen_8') applyListeners(model, 1, group);
  window.dispatchEvent(
    new CustomEvent('azuregravure:voice', { detail: { group } })
  );
  notify('', { type: 'action', group });
  return true;
}

function enqueueAction(group: string): void {
  // 禁止动作排队：播放中再次触发动作直接忽略。
  log('action-ignored', `${group} (busy: ${busy?.group ?? '-'})`);
}

function enqueueParam(rule: ShipL2DRule): void {
  // 动作播放中不排队参数切换，直接忽略。
  log('param-ignored', `${rule.parameter} (busy: ${busy?.group ?? '-'})`);
}

/** 取出队列：一次只启动一个动作；参数开关不占播放时间，可连续执行 */
export function flushQueue(): void {
  if (flushingQueue || busy || queue.length === 0) return;
  const model = modelProvider?.();
  if (!model) return;
  flushingQueue = true;
  try {
    while (!busy && queue.length > 0) {
      const item = queue.shift()!;
      log('dequeue', item.label);
      if (item.kind === 'action' && item.group) {
        startActionNow(model, item.group, true);
      } else if (item.kind === 'param' && item.rule) {
        const value = toggleParameter(model, item.rule);
        notify(
          `排队执行：${item.rule.parameter} → ${value}`,
          { type: 'param', parameter: item.rule.parameter, value }
        );
        log('queued-param-done', `${item.rule.parameter} = ${value}`);
      }
    }
  } finally {
    flushingQueue = false;
  }
}

/**
 * 内部统一入口：空闲则立即播放；初级动作播放中则排队，等它播完再启动。
 * （不会调用 stopAllMotions 打断初级行为）
 */
function playAction(model: LAppModel, group: string): void {
  if (!group) return;
  if (busy) {
    enqueueAction(group);
    return;
  }
  startActionNow(model, group, false);
}

/**
 * 给 lapplive2dmanager / skins 的其它动作入口用：
 * ougen_8 的 ship_l2d 激活时走同一套「主行为完成后再执行」队列；
 * 返回 false 表示当前皮肤没有启用 ship_l2d，调用方保持原逻辑。
 */
export function requestAction(
  model: LAppModel | undefined,
  group: string
): boolean {
  if (!active || !model || !group) return false;
  // 进入官方玩法类行为后，通用触摸兜底（空白点击/长按触发的 torch_*、touch_*）一律吞掉：
  // 返回 true 但不播动作，调用方也就不会退回 model.startRandomMotion。
  // 初始界面（默认 idle、还未触发任何玩法行为）不屏蔽，保持原来的通用触摸反应。
  if (isGenericTouchGroup(group) && isInGameplayBehavior()) {
    log('generic-suppressed', `${group} (official gameplay active)`);
    return true;
  }
  playAction(model, group);
  return true;
}

/**
 * 通用触摸兜底动作（不是官方互动表里的行为）。
 * 官方表里的 action 只有 touch_idle* / touch_drag* / idle，不包含这些名字。
 * 同时覆盖 torch_*（需求里点名的三个）与旧版通用触摸 touch_*。
 */
const GENERIC_TOUCH_GROUPS = new Set([
  'torch_hand',
  'torch_body',
  'torch_special',
  'touch_hand',
  'touch_head',
  'touch_body',
  'touch_special',
]);
export function isGenericTouchGroup(group: string): boolean {
  return GENERIC_TOUCH_GROUPS.has(group) || /^(torch|touch)_(hand|head|body|special)(_ex)?$/.test(group);
}

/**
 * 是否已经离开「初始界面」，进入了官方玩法类行为：
 * - ougen_8：官方初级动作播放中（busy），或当前已处于 idle2..idle13 等玩法状态（previousStateIdleGroup ≠ idle），
 *   或 motionStateName 仍是动作名（刚播完、尚未切回状态 idle 的过渡帧）。
 *   刚进页面/回到默认 idle 时 motionStateName === 'idle' 且 previousStateIdleGroup === 'idle' → 初始界面。
 * - 其他已接入官方 Gestures 的模型：状态机 idleIndex ≠ 0 或官方规则启动的动作正在播放。
 * 初始界面上通用触摸兜底（torch_* / touch_*）保持原来的可用状态，不屏蔽。
 */
export function isInGameplayBehavior(): boolean {
  if (!active) return false;
  if (activeAsset === 'ougen_8') {
    return !!busy || previousStateIdleGroup !== 'idle' || (!!motionStateName && motionStateName !== 'idle');
  }
  return !!officialGestures && officialGestures.inGameplay();
}

function resetQueue(reason: string): void {
  if (busy) {
    clearBusyTimers(busy);
    busy = null;
  }
  queue = [];
  circle = null;
  pendingListeners.clear();
  paramDrag = null;
  motionStateName = 'idle';
  motionStateStartedAt = 0;
  motionStateDuration = 0;
  heldGroup = '';
  previousStateIdleGroup = 'idle';
  lastCircleQuads.clear();
  modelProvider?.()?.setSuppressTransitionBlack(false);
  log('queue-reset', reason);
}

/** MoveCamera 的 revert_idle_index=1：idle 状态变化时回到 start_value */
function resetMoveCameraOnIdle(model: LAppModel): void {
  const rule = rules.find((item) => item.parameter === 'MoveCamera');
  if (!rule) return;
  const revert = rule.raw && rule.raw.revert_idle_index;
  if (revert !== '1' && revert !== 1 && revert !== true) return;
  const start = Number(rule.raw && rule.raw.start_value) || 0;
  // 官方语义：MoveCamera 只是模型参数，由 moc3 内部驱动镜头运动；
  // 不能再平移整个视图矩阵，否则会与模型自身的镜头位移叠加、把画面推出画布。
  applyParameter(model, 'MoveCamera', start);
  log('camera-reset', `idle changed -> ${start}`);
}

function applyParameter(model: LAppModel, name: string, value: number, notifyListeners = true): number {
  // 参数变化可能把某些圈划热区移出画面；先刷新「最后可见位置」缓存，隐藏后仍可按原位置命中。
  getScreenQuads();
  const min = model.getParameterMinimumByName(name);
  const max = model.getParameterMaximumByName(name);
  const next = clamp(value, min, max);
  model.setParameterOverride(name, next);
  log('param', `${name} = ${next}`);
  notify('', { type: 'parameter', name, value: next });
  void notifyListeners;
  return next;
}

function toggleParameter(model: LAppModel, rule: ShipL2DRule): number {
  const name = rule.parameter;
  const [rmin, rmax] = rule.range;
  const current = model.getParameterValueByName(name);
  let next: number;
  if (rmax - rmin <= 1.0001 && rmin === 0) {
    next = current > 0.5 ? 0 : 1;
  } else if (rmin === -1 && rmax === 1) {
    next = current > 0.5 ? -1 : current < -0.5 ? 0 : 1;
  } else {
    next = current >= rmax - 0.001 ? rmin : rmax;
  }
  return applyParameter(model, name, next);
}

/**
 * 官方 listener_data：事件（1=动作开始 2=部位点击 3=切换 idle）→ 修改参数。
 * change 条目形如 [op, [事件名...], 数值]：op 1 累加、op 2 直接赋值。
 */
function applyListeners(model: LAppModel, type: number, name: string | number): void {
  for (const rule of rules) {
    const data = rule.raw && rule.raw.listener_data;
    if (!data || data.type !== type || !Array.isArray(data.change)) continue;
    const parameter = rule.parameter;
    if (!parameter) continue;
    for (const item of data.change) {
      if (!Array.isArray(item) || item.length < 3) continue;
      const op = Number(item[0]);
      const names = item[1];
      const value = Number(item[2]);
      if (!Array.isArray(names) || !isFinite(value)) continue;
      let hit = false;
      for (const candidate of names) {
        if (typeof name === 'number' ? Number(candidate) === name : String(candidate) === name) hit = true;
      }
      if (!hit) continue;
      // 动作曲线本身会逐帧把这个参数推到目标值；此时再用 override 直接写终值，
      // 会让图案在动作一开始就完整出现（Idle11/12 的星纹、吻痕就是这样）。
      // 官方是参数随时间变化，所以这种情况交给动作曲线负责。
      if (type === 1 && model.motionAnimatesParameter(parameter)) {
        // 动作曲线负责渐变，结束后再落到目标值，图案才会“随动画出现”并保持
        const current = model.getParameterValueByName(parameter);
        pendingListeners.set(parameter, op === 1 ? current + value : value);
        log('listener-defer', `${type}:${name} -> ${parameter} (动作结束后落值)`);
        continue;
      }
      const current = model.getParameterValueByName(parameter);
      const next = op === 1 ? current + value : value;
      applyParameter(model, parameter, next, false);
      log('listener', `${type}:${name} -> ${parameter}=${next}`);
    }
  }
}

/**
 * 处理一次点击；命中官方规则时返回 true，调用方不再走三热区兜底。
 * 注意：圈划开关的点击只提示，不切换，必须真的圈划。
 */
/** 隐藏热区（Drag15/16 被参数移到画外）：按锚点映射后的当前四边形命中；返回命中的规则 */
function stickyRuleAtView(model: LAppModel, view: LAppView, viewX: number, viewY: number): ShipL2DRule | null {
  if (busy) return null;
  const projection = buildProjection(model, view);
  if (!projection) return null;
  const client = view.viewToScreenPoint(viewX, viewY);
  let best: ShipL2DRule | null = null;
  let bestOrder = -1;
  for (const rule of rules) {
    if (!isStickyCircleRule(rule) || !rule.drawable) continue;
    const ghost = resolveStickyPoints(model, view, projection, rule);
    if (!ghost || ghost.length < 3) continue;
    if (!pointInPolygon(ghost, client.x, client.y)) continue;
    const order = model.getDrawableRenderOrderByName(rule.drawable);
    if (order >= bestOrder) { bestOrder = order; best = rule; }
  }
  return best;
}

export function handleTap(model: LAppModel | undefined, x: number, y: number): boolean {
  if (!active || !model) return false;
  // 非 ougen_8 统一由官方 Gestures 在 pointerdown/move/up 中处理；
  // LAppView.onTap 仍会回调这里，直接消费掉，避免与旧逻辑双触发。
  if (activeAsset !== 'ougen_8') return true;
  // 按住拖动参数（Drag20 → MoveCamera）期间，canvas 的 mouseup 会先于 window 的 pointerup
  // 走到这里；此时拖动还没结束，不能把它当成一次点击去切换参数/播动作。
  if (paramDrag) {
    log('tap-suppressed', 'param drag');
    return true;
  }
  if (performance.now() < suppressTapUntil) {
    suppressTapUntil = 0;
    log('tap-suppressed', 'circle gesture');
    return true;
  }
  let rule = hitTestAtView(model, x, y);
  if (!rule) {
    // 隐藏热区：命中“最后可见位置”时按该规则处理，既不落回通用 touch_body，
    // 也让 Drag15/16 在被另一套服饰参数移出画面后仍可点击切换（交互上不再互斥）。
    const view = viewProvider?.();
    const hidden = view ? stickyRuleAtView(model, view, x, y) : null;
    // 玩法状态（idle2..13 / 动作播放中）：点在没有命中任何规则的位置时什么都不做，
    // 不能再落回通用的 torch_* / touch_* 触摸兜底动作。
    // 初始界面：返回 false，交回通用的三热区/部位兜底，保持初始界面的触摸反应。
    if (!hidden) {
      log('tap-empty', isInGameplayBehavior() ? 'no official rule at point' : 'initial screen -> generic fallback');
      return isInGameplayBehavior();
    }
    rule = hidden;
    lastHit = rule;
    log('hit-hidden', `${rule.drawable} -> ${rule.parameter}`);
    if (rule.circle) {
      // 橙色圈划热区（含被服饰参数隐藏的 Drag15/16）：单击只提示，不切换。
      // 必须按住绕一圈：pointerdown 由 beginCircle 接管，绕圈后松手由 endCircle 切换。
      log('circle-hint', `${rule.drawable} 单击不切换，需按住绕圈`);
      return true;
    }
    if (rule.parameter) {
      if (busy) {
        enqueueParam(rule);
        return true;
      }
      const value = toggleParameter(model, rule);
      notify(`切换 ${rule.parameter} → ${value}`, { type: 'param', drawable: rule.drawable, parameter: rule.parameter, value });
      return true;
    }
    return true;
  }
  lastHit = rule;
  log(
    'hit',
    `${rule.drawable} ${rule.circle ? `(circle ${rule.parameter})` : rule.action ? `-> ${rule.action}` : `(param ${rule.parameter})`}`
  );
  if (rule.circle) {
    // 橙色框 = 按住绕圈：单击只给提示，绝不切换参数。
    // 真正切换走 beginCircle（按下）→ updateCircle（绕圈轨迹）→ endCircle（松手按累计角度判定）。
    log('circle-hint', `${rule.drawable} 单击不切换，需按住绕圈`);
    return true;
  }
  if (rule.action) {
    // action 可能是数组：官方语义是命中时随机选一个候选动作。
    const action = rule.actionOptions.length
      ? rule.actionOptions[Math.floor(Math.random() * rule.actionOptions.length)]
      : rule.action;
    if (activeAsset === 'ougen_8') applyListeners(model, 2, rule.drawable);
    playAction(model, action);
    return true;
  }
  if (rule.parameter) {
    if (busy) {
      enqueueParam(rule);
    } else {
      toggleParameter(model, rule);
    }
    return true;
  }
  return true;
}

/** 指针按下时调用；命中圈划规则则开始跟踪 */
export function beginCircle(
  model: LAppModel | undefined,
  view: LAppView | undefined,
  clientX: number,
  clientY: number
): boolean {
  if (!active || !model || !view) return false;
  // 橙色圈划热区：指针按下即由 beginCircle 接管，绕圈后松手才切换参数。
  // （非 ougen_8 已接入官方 Gestures 的模型由 beginOfficialPress 先行接管，不会走到这里。）
  const rule = hitTestAtClient(model, view, clientX, clientY);
  if (!rule || !rule.circle || !rule.drawable) return false;
  const quads = getScreenQuads();
  const q = quads.find((item) => item.key === rule.key);
  if (!q) return false;
  circle = {
    rule,
    points: [{ x: clientX, y: clientY }],
    startedAt: performance.now(),
  };
  suppressTapUntil = performance.now() + 1400;
  lastHit = rule;
  log('circle-start', `${rule.drawable} center=${Math.round(q.center.x)},${Math.round(q.center.y)}`);
  return true;
}

/** 指针移动时调用，记录轨迹（松手时按轨迹自身中心累计角度） */
export function updateCircle(clientX: number, clientY: number): void {
  if (!circle) return;
  const now = performance.now();
  if (now - circle.startedAt > 5000) {
    log('circle-timeout', circle.rule.drawable);
    circle = null;
    return;
  }
  circle.points.push({ x: clientX, y: clientY });
}

/** 指针抬起时调用；返回 true 表示这次手势已由圈划接管 */
export function endCircle(): boolean {
  if (!circle) return false;
  const rule = circle.rule;
  const pts = circle.points;
  const now = performance.now();
  let total = 0;
  let coversAllQuadrants = false;
  if (pts.length >= 8) {
    // 用轨迹自身的质心累计角度：不依赖模型四边形的实时位置，呼吸/待机不会干扰。
    // 必须排除 pointerdown 的起点：用户常在命中区中心起手，起点≈质心会让起始角度乱跳，
    // 导致整圈只累计到 3~4 rad 而被误判为没圈够。
    const moved = pts.slice(1);
    const cx = moved.reduce((s, p) => s + p.x, 0) / moved.length;
    const cy = moved.reduce((s, p) => s + p.y, 0) / moved.length;
    let last = Math.atan2(moved[0].y - cy, moved[0].x - cx);
    for (let i = 1; i < moved.length; i++) {
      const angle = Math.atan2(moved[i].y - cy, moved[i].x - cx);
      let delta = angle - last;
      while (delta > Math.PI) delta -= Math.PI * 2;
      while (delta < -Math.PI) delta += Math.PI * 2;
      total += delta;
      last = angle;
    }
    let posX = false, negX = false, posY = false, negY = false;
    for (const p of moved) {
      const dx = p.x - cx;
      const dy = p.y - cy;
      if (dx > 3) posX = true;
      if (dx < -3) negX = true;
      if (dy > 3) posY = true;
      if (dy < -3) negY = true;
    }
    coversAllQuadrants = posX && negX && posY && negY;
  }
  circle = null;
  // 必须真正绕了接近一整圈才切换：约 315° 以上，且轨迹覆盖质心四个象限。
  // 旧逻辑的兜底（覆盖四象限 + 半圈）会把"只画半圈"误判成圈划成功——
  // 半圆弧相对自身质心也能扫过约 245°，所以不能再用半圈阈值。
  // 完整的 360° 绕圈累计约 2π，留 45° 余量吸收采样间隔/手抖；直线、半圈、原地点按都不满足。
  if (coversAllQuadrants && Math.abs(total) >= Math.PI * 1.75) {
    const model = modelProvider?.();
    if (model) {
      if (busy) {
        enqueueParam(rule);
      } else {
        const value = toggleParameter(model, rule);
        notify(
          `圈划成功：${rule.parameter} → ${value}`,
          { type: 'param', parameter: rule.parameter, value }
        );
        log('circle-done', `${rule.parameter} = ${value} total=${total.toFixed(2)} quadrants=${coversAllQuadrants}`);
      }
    }
  } else {
    log('circle-cancel', `${rule.drawable} total=${total.toFixed(2)} points=${pts.length} quadrants=${coversAllQuadrants}`);
  }
  suppressTapUntil = now + 800;
  return true;
}

/** ougen_8：按下带 offset_x/offset_y 的参数规则（TouchDrag20 → MoveCamera）开始拖动 */
export function beginParamDrag(
  model: LAppModel | undefined,
  view: LAppView | undefined,
  clientX: number,
  clientY: number
): boolean {
  if (!active || activeAsset !== 'ougen_8' || !model || !view || busy) return false;
  const rule = hitTestAtClient(model, view, clientX, clientY);
  if (!rule || rule.circle || !rule.drawable || !rule.parameter) return false;
  const raw = rule.raw || {};
  const offsetX = Number(raw.offset_x) || 0;
  const offsetY = Number(raw.offset_y) || 0;
  if (!offsetX && !offsetY) return false;
  paramDrag = {
    rule,
    startGame: toGamePoint(clientX, clientY),
    startValue: model.getParameterValueByName(rule.parameter),
  };
  suppressTapUntil = performance.now() + 3000;
  lastHit = rule;
  log('drag-start', `${rule.drawable} ${rule.parameter}=${paramDrag.startValue}`);
  return true;
}

export function updateParamDrag(model: LAppModel | undefined, clientX: number, clientY: number): void {
  if (!paramDrag || !model) return;
  const rule = paramDrag.rule;
  const raw = rule.raw || {};
  const offsetX = Number(raw.offset_x) || 0;
  const offsetY = Number(raw.offset_y) || 0;
  const game = toGamePoint(clientX, clientY);
  let value = paramDrag.startValue;
  if (offsetX) value += (game.x - paramDrag.startGame.x) / offsetX;
  else if (offsetY) value += (game.y - paramDrag.startGame.y) / offsetY;
  if (raw.range_abs === 1) value = Math.abs(value);
  value = clamp(value, rule.range[0], rule.range[1]);
  if (Math.abs(value - model.getParameterValueByName(rule.parameter)) < 0.0005) return;
  // MoveCamera 只写模型参数（官方表：parameter + offset_x + range），不直接改视图矩阵。
  applyParameter(model, rule.parameter, value);
}

export function endParamDrag(): boolean {
  if (!paramDrag) return false;
  const rule = paramDrag.rule;
  const value = modelProvider?.()?.getParameterValueByName(rule.parameter) ?? 0;
  paramDrag = null;
  suppressTapUntil = performance.now() + 400;
  log('drag-end', `${rule.parameter}=${value}`);
  return true;
}

export function cancelParamDrag(): void {
  if (!paramDrag) return;
  const rule = paramDrag.rule;
  paramDrag = null;
  suppressTapUntil = performance.now() + 400;
  log('drag-cancel', `${rule.parameter}`);
}

/** 自动测试用：立即结束当前初级动作并清空队列，便于逐条验证规则 */
export function abortAction(): void {
  if (busy) {
    clearBusyTimers(busy);
    busy = null;
  }
  queue = [];
  heldGroup = '';
  circle = null;
  suppressTapUntil = 0;
  modelProvider?.()?.stopMotions();
  officialGestures?.cancel();
}

function createOverlay(): void {
  if (overlay) return;
  overlay = document.createElement('canvas');
  overlay.id = 'ship-l2d-debug';
  Object.assign(overlay.style, {
    position: 'fixed',
    inset: '0',
    width: '100%',
    height: '100%',
    pointerEvents: 'none',
    zIndex: '5',
  } as CSSStyleDeclaration);
  document.body.appendChild(overlay);

  legend = document.createElement('div');
  legend.id = 'ship-l2d-debug-legend';
  Object.assign(legend.style, {
    position: 'fixed',
    left: '12px',
    top: '12px',
    zIndex: '6',
    pointerEvents: 'none',
    padding: '8px 10px',
    borderRadius: '8px',
    background: 'rgba(10,14,20,.82)',
    border: '1px solid rgba(106,166,255,.35)',
    color: '#dbe7ff',
    font: '12px/1.45 ui-monospace, Consolas, monospace',
    whiteSpace: 'pre',
  } as CSSStyleDeclaration);
  document.body.appendChild(legend);

  const loop = (): void => {
    if (!debug) return;
    drawOverlay();
    rafId = requestAnimationFrame(loop);
  };
  rafId = requestAnimationFrame(loop);
}

function removeOverlay(): void {
  if (rafId) cancelAnimationFrame(rafId);
  rafId = 0;
  overlay?.remove();
  legend?.remove();
  overlay = null;
  legend = null;
}

function drawOverlay(): void {
  if (!overlay) return;
  const dpr = window.devicePixelRatio || 1;
  const width = window.innerWidth;
  const height = window.innerHeight;
  if (overlay.width !== Math.floor(width * dpr) || overlay.height !== Math.floor(height * dpr)) {
    overlay.width = Math.floor(width * dpr);
    overlay.height = Math.floor(height * dpr);
  }
  const ctx = overlay.getContext('2d');
  if (!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const quads = getScreenQuads();
  for (const quad of quads) {
    if (!quad.onScreen) continue;
    const activeHit = lastHit && lastHit.drawable === quad.drawable;
    const color =
      quad.kind === 'circle' ? '255,184,77' : quad.kind === 'drag' ? '199,125,255' : '77,163,255';
    ctx.beginPath();
    quad.points.forEach((p, i) => {
      if (i === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    });
    ctx.closePath();
    ctx.fillStyle = `rgba(${color},${activeHit ? 0.34 : 0.10})`;
    ctx.strokeStyle = `rgba(${color},${activeHit ? 1 : 0.72})`;
    ctx.lineWidth = activeHit ? 2 : 1;
    ctx.fill();
    ctx.stroke();

    const label = quad.drawable.replace(/^Touch/, '');
    // 触发方式 + 目标：点击动作 / 圈划参数 / 点击参数
    const methodText =
      quad.kind === 'circle'
        ? `圈划→${quad.parameter}`
        : quad.action
          ? `点击→${quad.action}`
          : `点击→${quad.parameter}`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 3;
    ctx.strokeStyle = 'rgba(5,8,12,.9)';
    ctx.font = '11px ui-monospace, Consolas, monospace';
    const maxLabelWidth = Math.max(40, ...quad.points.map((p) => p.x)) - Math.min(...quad.points.map((p) => p.x));
    const labelY = quad.center.y - 6;
    ctx.strokeText(label, quad.center.x, labelY);
    ctx.fillStyle = `rgba(${color},.98)`;
    ctx.fillText(label, quad.center.x, labelY);
    ctx.font = '9px ui-monospace, Consolas, monospace';
    const methodWidth = ctx.measureText(methodText).width;
    if (methodWidth <= maxLabelWidth + 28) {
      ctx.strokeText(methodText, quad.center.x, quad.center.y + 7);
      ctx.fillStyle = `rgba(${color},.90)`;
      ctx.fillText(methodText, quad.center.x, quad.center.y + 7);
    }
  }

  if (legend) {
    const actionCount = rules.filter((r) => r.drawable && r.action && !r.circle).length;
    const circleCount = rules.filter((r) => r.drawable && r.circle).length;
    const dragCount = rules.filter((r) => r.drawable && !r.action && !r.circle).length;
    const liveCount = quads.filter((q) => q.onScreen).length;
    const playState = busy
      ? ` · 播放中 ${busy.group}${queue.length ? ` · 排队 ${queue.length}` : ''}`
      : heldGroup
        ? ` · 保持 ${heldGroup}（可继续触发）${queue.length ? ` · 排队 ${queue.length}` : ''}`
        : queue.length
          ? ` · 排队 ${queue.length}`
          : '';
    legend.textContent =
      `ship_l2d 调试：${activeAsset || '-'}  ${rules.length} 条规则 / ${liveCount}/${quads.length} 个在场命中区${playState}\n` +
      `蓝=点击动作 ${actionCount} · 橙=按住绕圈 ${circleCount} · 紫=点击参数 ${dragCount}\n` +
      `触发方式：点蓝框=播放动作 · 橙框内按住绕一圈松手=切换参数 · 紫框=点击切换\n` +
      `最近命中：${lastHit ? `${lastHit.drawable} ${lastHit.circle ? `(圈划 ${lastHit.parameter})` : lastHit.action ? `→ ${lastHit.action}` : lastHit.parameter}` : '—'}`;
  }
}

export function setDebug(on: boolean): void {
  debug = on;
  if (on) {
    createOverlay();
  } else {
    removeOverlay();
  }
}

export function isDebugEnabled(): boolean {
  return debug;
}

function rowToRule(row: any, index: number): ShipL2DRule {
  const trigger = row.action_trigger;
  const triggerObject = trigger && typeof trigger === 'object' ? trigger : {};
  const rawAction = triggerObject.action;
  const actionOptions = Array.isArray(rawAction)
    ? rawAction.map((x: any) => String(x)).filter(Boolean)
    : rawAction
      ? [String(rawAction)]
      : [];
  const action = actionOptions[0] ?? '';
  const circle = !!triggerObject.circle;
  const listener: Array<{ actions: string[]; value: number; type: number }> = [];
  const changes = row.listener_data && row.listener_data.change;
  if (Array.isArray(changes)) {
    for (const item of changes) {
      if (!Array.isArray(item)) continue;
      const [, actions, value] = item;
      if (Array.isArray(actions) && typeof value === 'number') {
        listener.push({
          type: Number(item[0]) || 0,
          actions: actions.map((a: any) => String(a)),
          value,
        });
      }
    }
  }
  const condition = row.react_condition;
  return {
    key: `${row.id ?? index}`,
    drawable: String(row.draw_able_name ?? ''),
    mode: Number(row.mode) || 0,
    parameter: String(row.parameter ?? ''),
    action,
    actionOptions,
    circle,
    range: Array.isArray(row.range)
      ? [Number(row.range[0]) || 0, Number(row.range[1]) || 0]
      : [0, 1],
    ignore:
      row.action_trigger_active && Array.isArray(row.action_trigger_active.ignore)
        ? row.action_trigger_active.ignore.map((x: any) => String(x))
        : [],
    idle:
      row.action_trigger_active && typeof row.action_trigger_active.idle === 'number'
        ? row.action_trigger_active.idle
        : null,
    conditionIdleOn:
      condition && Array.isArray(condition.idle_on)
        ? condition.idle_on.map((x: any) => Number(x))
        : null,
    listener,
    raw: row,
  };
}

function stopOfficialGestures(): void {
  if (officialGestureRaf) cancelAnimationFrame(officialGestureRaf);
  officialGestureRaf = 0;
  officialGestureLastTs = 0;
  officialPressActive = false;
  if (officialGestureBoundModel) {
    officialGestureBoundModel.setOfficialGestureContributions(null);
    officialGestureBoundModel = null;
  }
  officialGestures = null;
}

/** 官方 Gestures 的坐标是 1080 高游戏屏幕、y 朝上 */
function toGamePoint(clientX: number, clientY: number): Point {
  const canvas = currentCanvas();
  const rect = canvas
    ? canvas.getBoundingClientRect()
    : { left: 0, top: 0, width: window.innerWidth, height: window.innerHeight };
  const scale = 1080 / Math.max(1, rect.height);
  return {
    x: (clientX - rect.left) * scale,
    y: (rect.top - clientY) * scale,
  };
}

/** 当前点下面所有规则 drawable，按渲染顺序从前往后（与官方 drawablesAt 一致） */
function hitDrawablesAtView(model: LAppModel, x: number, y: number): string[] {
  const orders: Array<{ name: string; order: number }> = [];
  const seen: Record<string, boolean> = {};
  for (const rule of rules) {
    if (!rule.drawable || seen[rule.drawable]) continue;
    seen[rule.drawable] = true;
    if (!model.hitTestById(rule.drawable, x, y)) continue;
    orders.push({ name: rule.drawable, order: model.getDrawableRenderOrderByName(rule.drawable) });
  }
  orders.sort((a, b) => b.order - a.order);
  return orders.map((item) => item.name);
}

function officialGestureFrame(timestamp: number): void {
  const gestures = officialGestures;
  if (!gestures) return;
  const dt = officialGestureLastTs
    ? Math.min(0.1, Math.max(0, (timestamp - officialGestureLastTs) / 1000))
    : 0.016;
  officialGestureLastTs = timestamp;
  const model = modelProvider?.();
  if (model && model !== officialGestureBoundModel) {
    if (officialGestureBoundModel) officialGestureBoundModel.setOfficialGestureContributions(null);
    officialGestureBoundModel = model;
    model.setOfficialGestureContributions(() => {
      const out: Array<{ parameter: string; mode: number; value: number }> = [];
      if (gestures === officialGestures) {
        for (const contribution of gestures.contributions()) {
          out.push(contribution);
        }
      }
      return out;
    });
  }
  try {
    gestures.step(dt);
  } catch (error) {
    console.warn('[shipL2D] 官方 Gestures step 失败', error);
  }
  if (officialGestures === gestures) {
    officialGestureRaf = requestAnimationFrame(officialGestureFrame);
  }
}

function currentMotionInfo(): { name: string; normalTime: number } {
  const duration = motionStateDuration;
  return {
    name: motionStateName,
    normalTime:
      duration > 0 && motionStateStartedAt > 0
        ? Math.max(0, (performance.now() - motionStateStartedAt) / 1000 / duration)
        : 0,
  };
}

function startOfficialGestures(rows: any[]): void {
  stopOfficialGestures();
  if (activeAsset === 'ougen_8' || rows.length === 0) return;
  officialRows = rows;
  const gestures = new Gestures(rows as GestureRule[], {
    has: (action) => {
      const model = modelProvider?.();
      return !!model && model.getMotionGroups().indexOf(action) >= 0;
    },
    play: (action) => {
      const model = modelProvider?.();
      if (!model || busy) return false;
      return startActionNow(model, action, false);
    },
    stop: () => {
      if (!busy) return;
      const group = busy.group;
      clearBusyTimers(busy);
      busy = null;
      heldGroup = group;
      modelProvider?.()?.setSuppressTransitionBlack(false);
      log('official-stop', group);
      startStateIdle(group, busyToken);
    },
    playing: () => (busy ? busy.group : undefined),
    idle: (index) => {
      const group = index ? `idle${index}` : 'idle';
      previousStateIdleGroup = group;
      if (busy) return;
      // 已播过动作时沿用我们自己的状态 idle 切换/重播；从未播过动作时也立即切过去。
      if (!heldGroup) heldGroup = group;
      startStateIdle(heldGroup, busyToken);
    },
    parameter: (name) => modelProvider?.()?.getParameterValueByName(name) ?? 0,
    motionInfo: currentMotionInfo,
  });
  officialGestures = gestures;
  officialGestureLastTs = 0;
  officialGestureRaf = requestAnimationFrame(officialGestureFrame);
}

/** 指针按下：非 ougen_8 全部交给官方 Gestures；返回 true 表示调用方不要再走旧的圈划/长按逻辑 */
export function beginOfficialPress(clientX: number, clientY: number): boolean {
  if (!active || activeAsset === 'ougen_8' || !officialGestures) return false;
  const model = modelProvider?.();
  const view = viewProvider?.();
  if (!model || !view) return false;
  const p = view.screenToViewPoint(clientX, clientY);
  officialGestures.press(hitDrawablesAtView(model, p.x, p.y), toGamePoint(clientX, clientY), performance.now() / 1000);
  officialPressActive = true;
  return true;
}

export function moveOfficialPress(clientX: number, clientY: number): void {
  if (!officialPressActive || !officialGestures) return;
  officialGestures.move(toGamePoint(clientX, clientY));
}

export function endOfficialPress(clientX: number, clientY: number): boolean {
  if (!officialPressActive || !officialGestures) return false;
  officialPressActive = false;
  return officialGestures.release(toGamePoint(clientX, clientY), performance.now() / 1000);
}

export function cancelOfficialPress(): void {
  officialPressActive = false;
  officialGestures?.cancel();
}

async function loadConfig(): Promise<Record<string, any>> {
  if (allConfig) return allConfig;
  if (!configPromise) {
    configPromise = fetch(CONFIG_URL, { cache: 'no-store' }).then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    });
  }
  allConfig = await configPromise;
  return allConfig;
}

/** 切换皮肤时调用；静态校验通过的皮肤（或显式 ?shipL2D=1）会启用 */
export async function activate(
  asset: string,
  skinId: string | undefined,
  options?: { debugZones?: boolean }
): Promise<void> {
  const token = ++activationToken;
  stopOfficialGestures();
  resetQueue('switch-skin');
  const debugZones = options?.debugZones ?? false;
  if (!isAssetEnabled(asset)) {
    if (active || rules.length) {
      active = false;
      rules = [];
      lastHit = null;
      log('disable', asset);
    }
    resetQueue('disable');
    setDebug(false);
    return;
  }
  activeAsset = asset;
  activeSkinId = String(skinId ?? '');
  setDebug(debugZones);
  try {
    const cfg = await loadConfig();
    if (token !== activationToken) return;
    const rows = Object.keys(cfg)
      .map((key) => cfg[key])
      .filter(
      (row: any) => row && String(row.ship_skin_id) === activeSkinId
      );
    rules = rows.map(rowToRule);
    active = rules.length > 0;
    if (active) startOfficialGestures(rows);
    lastHit = null;
    lastListenerValues = new Map();
    log('activate', `${asset} (${activeSkinId}) ${rules.length} rules`);
    notify(
      rules.length
        ? `已接入官方互动表：${rules.length} 条规则`
        : '未找到该皮肤的官方互动表',
      { type: 'activate', rules: rules.length }
    );
    if (debugZones) setDebug(true);
  } catch (error) {
    stopOfficialGestures();
    active = false;
    rules = [];
    log('activate-failed', String(error));
    console.warn('[shipL2D] 加载官方互动表失败', error);
  }
}

export function bindContext(
  model: () => LAppModel | undefined,
  view: () => LAppView | undefined
): void {
  modelProvider = model;
  viewProvider = view;
}

/** 调试用：设置参数并触发 listener_data */
export function setParameterByName(name: string, value: number): number | null {
  const model = modelProvider?.();
  if (!model || !name) return null;
  return applyParameter(model, name, value);
}

export function getParameterByName(name: string): number | null {
  const model = modelProvider?.();
  if (!model || !name) return null;
  return model.getParameterValueByName(name);
}

/**
 * 调试/测试用：直接按规则名触发。
 * 33 个命中片被 moc3 停在画外（opacity=0，顶点也在可视区外），空间上点不到；
 * 这个入口可以验证 41 条规则的派发逻辑本身。
 */
export function triggerByDrawable(drawable: string): Record<string, any> | null {
  const model = modelProvider?.();
  if (!model) return null;
  const rule = rules.find((r) => r.drawable === drawable);
  if (!rule) {
    log('api-trigger-missing', drawable);
    return null;
  }
  lastHit = rule;
  log('api-trigger', drawable);
  if (rule.action) {
    // 调试入口直接派发，用于逐条验证 41 条规则；不排进用户交互队列
    if (busy) {
      clearBusyTimers(busy);
      busy = null;
      log('primary-cancelled', 'api-trigger');
    }
    queue = [];
    const action = rule.actionOptions.length
      ? rule.actionOptions[Math.floor(Math.random() * rule.actionOptions.length)]
      : rule.action;
    startActionNow(model, action, false);
    return { type: 'action', drawable, action };
  }
  if (rule.parameter) {
    const value = toggleParameter(model, rule);
    return { type: 'param', drawable, parameter: rule.parameter, value };
  }
  return null;
}

export function getLogs(): InteractionLog[] {
  return logs.slice();
}

export function getState(): Record<string, any> {
  const quads = getScreenQuads();
  return {
    active,
    official: !!officialGestures,
    debug,
    asset: activeAsset,
    skinId: activeSkinId,
    rules: rules.length,
    namedZones: rules.filter((r) => !!r.drawable).length,
    circleZones: rules.filter((r) => !!r.drawable && r.circle).length,
    actionZones: rules.filter((r) => !!r.drawable && !!r.action && !r.circle).length,
    parameterRules: rules.filter((r) => !!r.parameter).length,
    quads: quads.length,
    liveQuads: quads.filter((q) => q.onScreen).length,
    busy: !!busy,
    busyGroup: busy ? busy.group : '',
    busyForMs: busy ? Math.round(performance.now() - busy.startedAt) : 0,
    officialStateIdle: previousStateIdleGroup,
    motionStateName,
    heldGroup,
    holding: !!heldGroup && !busy,
    queueLength: queue.length,
    queue: queue.map((q) => q.label),
    debugCanvas: !!overlay,
    logs: logs.length,
  };
}

/** 在四边形内找一个“最上层命中就是本规则”的屏幕点，自动测试用 */
export function findClickPoint(drawable: string): { x: number; y: number } | null {
  const model = modelProvider?.();
  const view = viewProvider?.();
  if (!model || !view) return null;
  const quad = getScreenQuads().find((item) => item.drawable === drawable);
  if (!quad || !quad.onScreen) return null;
  const xs = quad.points.map((p) => p.x);
  const ys = quad.points.map((p) => p.y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const preferred = quad.center;
  const candidates: Array<{ x: number; y: number }> = [preferred];
  const steps = 12;
  for (let iy = 1; iy < steps; iy++) {
    for (let ix = 1; ix < steps; ix++) {
      candidates.push({
        x: minX + ((maxX - minX) * ix) / steps,
        y: minY + ((maxY - minY) * iy) / steps,
      });
    }
  }
  for (const p of candidates) {
    const rule = hitTestAtClient(model, view, p.x, p.y);
    if (rule && rule.drawable === drawable) {
      return p;
    }
  }
  return null;
}

/** 暴露给无头浏览器测试 */
export function exposeDebugApi(): void {
  const api = {
    state: getState,
    rules: () =>
      rules.map((r) => ({
        key: r.key,
        id: Number(r.key),
        drawable: r.drawable,
        action: r.action,
        actionOptions: r.actionOptions,
        parameter: r.parameter,
        circle: r.circle,
        range: r.range,
        mode: r.mode,
        type: Number((r.raw && r.raw.action_trigger && r.raw.action_trigger.type) ?? 0) || 0,
        target: r.raw && r.raw.action_trigger ? r.raw.action_trigger.target : undefined,
        offsetX: Number((r.raw && r.raw.offset_x) ?? 0) || 0,
        offsetY: Number((r.raw && r.raw.offset_y) ?? 0) || 0,
        listener: r.listener.length > 0,
        listenerActions: r.listener.reduce((acc: string[], item) => acc.concat(item.actions), [] as string[]),
        activeIdle: r.idle,
        activeIgnore: r.ignore,
        trigParameter: String((r.raw && r.raw.action_trigger && r.raw.action_trigger.parameter) ?? ''),
        listenerType: Number((r.raw && r.raw.listener_data && r.raw.listener_data.type) ?? 0) || 0,
        triggerIndex: Number((r.raw && r.raw.action_trigger && r.raw.action_trigger.trigger_index) ?? -1),
        triggerName: String((r.raw && r.raw.action_trigger && r.raw.action_trigger.trigger_name) ?? ''),
        parameterRange: (r.raw && r.raw.action_trigger && r.raw.action_trigger.parameter_range) || null,
        relationNames: ((r.raw && r.raw.relation_parameter && r.raw.relation_parameter.list) || []).map(
          (item: any) => String(item && item.name)
        ),
      })),
    quads: getScreenQuads,
    logs: getLogs,
    findPoint: findClickPoint,
    hitTestPoint: (x: number, y: number) => {
      const model = modelProvider?.();
      const view = viewProvider?.();
      if (!model || !view) return null;
      const rule = hitTestAtClient(model, view, x, y);
      return rule
        ? {
            drawable: rule.drawable,
            action: rule.action,
            parameter: rule.parameter,
            circle: rule.circle,
          }
        : null;
    },
    setParameter: setParameterByName,
    getParameter: getParameterByName,
    trigger: triggerByDrawable,
    // 调试：走与通用触摸兜底相同的 requestAction 入口（官方玩法激活时 torch / touch 通用触摸组应被吞掉）
    requestActionForTest: (group: string) => requestAction(modelProvider?.(), group),
    isGenericTouchGroup,
    inGameplayBehavior: isInGameplayBehavior,
    isGenericSuppressedNow: (group: string) => isGenericTouchGroup(group) && isInGameplayBehavior(),
    isBusy,
    officialGestures: () =>
      officialGestures
        ? {
            idleIndex: (officialGestures as any).idleIndex,
            enable: (officialGestures as any).enable,
            ignore: (officialGestures as any).ignore,
            started: (officialGestures as any).started,
          }
        : null,
    gesturePress: beginOfficialPress,
    gestureMove: moveOfficialPress,
    gestureRelease: endOfficialPress,
    gestureCancel: cancelOfficialPress,
    officialAllows: (action: string) => officialGestures?.allows(action) ?? true,
    officialApplyById: (id: number) => officialGestures?.debugApply(id) ?? false,
    officialResetXiaqi: () => officialGestures?.debugResetXiaqi(),
    officialResetValues: () => officialGestures?.debugResetValues(),
    officialValues: () => officialGestures?.debugValues(),
    officialRebuild: () => {
      if (officialRows.length) startOfficialGestures(officialRows);
    },
    dragSimStart: (drawable: string) => {
      officialGestures?.press([drawable], { x: 0, y: 0 }, performance.now() / 1000);
    },
    dragSimMove: (x: number, y: number) => officialGestures?.move({ x, y }),
    dragSimEnd: () => officialGestures?.release({ x: 0, y: 0 }, performance.now() / 1000),
    tapSim: (drawable: string) => {
      if (!officialGestures) return;
      const now = performance.now() / 1000;
      officialGestures.press([drawable], { x: 0, y: 0 }, now);
      officialGestures.release({ x: 0, y: 0 }, now);
    },
    officialMotionSet: (name: string, normalTime: number, idle: number) =>
      officialGestures?.debugMotionSet(name, normalTime, idle),
    officialListener: (type: number, name: string) => officialGestures?.debugListener(type, name),
    stickyDebug: (x: number, y: number) => {
      const out: any[] = [];
      for (const rule of rules) {
        if (!isStickyCircleRule(rule) || !rule.drawable) continue;
        const cached = lastCircleQuads.get(`${previousStateIdleGroup}:${rule.key}`);
        const q = getScreenQuads().find((item) => item.key === rule.key);
        out.push({ drawable: rule.drawable, group: previousStateIdleGroup, has: !!cached, n: cached ? cached.points.length : 0, pts: cached ? cached.points : null, anchors: cached ? cached.anchors : null, usingCache: !!(q && q.usingCache), current: q ? q.points : null });
      }
      const model = modelProvider?.();
      const view = viewProvider?.();
      const hit = model && view ? stickyRuleAtView(model, view, x, y) : null;
      return { out, hit: hit ? hit.drawable : null };
    },
    clearOverrides: () => modelProvider?.()?.clearParameterOverrides(),
    paramNames: () => modelProvider?.()?.getParameterNameList() ?? [],
    paramSnapshot: () => modelProvider?.()?.getParameterSnapshot() ?? [],
    viewInfo: () => {
      const v = viewProvider?.();
      const m = v?.getViewMatrix();
      return v && m
        ? {
            zoom: v.getZoom(),
            translateX: m.getTranslateX(),
            translateY: m.getTranslateY(),
            scaleX: m.getScaleX(),
            scaleY: m.getScaleY(),
          }
        : null;
    },
    motionGroups: () => modelProvider?.()?.getMotionGroups() ?? [],
    abort: abortAction,
    primary: () =>
      busy
        ? {
            group: busy.group,
            startedAt: busy.startedAt,
            elapsedMs: Math.round(performance.now() - busy.startedAt),
            serial: busy.serial,
          }
        : null,
    flushQueue,
    circleState: () =>
      circle
        ? {
            rule: circle.rule.drawable,
            points: circle.points.map((p) => ({ x: Math.round(p.x * 10) / 10, y: Math.round(p.y * 10) / 10 })),
          }
        : null,
    snapshotDrawables: () => modelProvider?.()?.getDrawableSnapshots() ?? [],
    debugDrawable: (name: string) => {
      const model = modelProvider?.();
      if (!model) return null;
      return {
        raw: model.getDrawableQuadByName(name),
        opacity: model.getDrawableOpacityByName(name),
        order: model.getDrawableRenderOrderByName(name),
        info: model.getDrawableDebugInfo(name),
      };
    },
  };
  (window as any).__agShipL2D = api;
  log('api', 'window.__agShipL2D ready');
}
