/**

 * Azure Gravure Web —— 抽屉式界面（仿 bd2web 布局）

 *

 *  · 左边缘悬停呼出抽屉，抽屉里依次是：搜索 / 皮肤列表 / 动作按钮 / 语音列表

 *  · 双击画面切换全屏

 *  · 语音可试听，选中后点动作按钮完成「动作 → 语音」绑定（右键解绑）

 *  · 命中区点击由 lapplive2dmanager 派发 azuregravure:voice 事件，这里按绑定播放

 */



import * as LAppDefine from './lappdefine';

import { LAppDelegate } from './lappdelegate';

import type { LAppModel } from './lappmodel';

import { toggleBgm } from './bgm';

import * as shipL2D from './ship_l2d';



interface SkinEntry {

  asset: string;

  ship: string;

  skin: string;

  shipZh?: string;

  skinZh?: string;

  skinId?: string;

  model: string;

  voicesByAction?: string;

  trackCount?: number;

  voiceFiles?: string[];

}



interface SkinManifest {

  count: number;

  skins: SkinEntry[];

}



type Bindings = Record<string, Record<string, string>>;



const BINDING_KEY = 'azuregravure.voiceBindings.v1';



let entries: SkinEntry[] = [];

let currentAsset = '';

let currentEntry: SkinEntry | undefined;

let selectedVoice = '';

let bindings: Bindings = loadBindings();

let zhNames = window.localStorage.getItem('azuregravure.zhNames') !== 'off';

let motionFadeSeconds = window.localStorage.getItem('azuregravure.motionFade') === 'off' ? 0 : 0.4;

let zonesOverlayEnabled = new URLSearchParams(location.search).get('debugZones') === '1';

const audio = new Audio();



let bubbleEl: HTMLElement | null = null;

let bubbleTimer = 0;

let textLang: 'zh' | 'ja' | 'off' = 'zh';

let voiceTexts: Record<string, Record<string, { ja?: string; zh?: string }>> = {};



let drawerEl: HTMLElement | null = null;

let handleEl: HTMLElement | null = null;

let listEl: HTMLElement | null = null;

let motionEl: HTMLElement | null = null;

let voiceEl: HTMLElement | null = null;

let hintEl: HTMLElement | null = null;

let titleEl: HTMLElement | null = null;

let motionCountEl: HTMLElement | null = null;

let toastEl: HTMLElement | null = null;

let closeTimer = 0;



function loadBindings(): Bindings {

  try {

    const raw = window.localStorage.getItem(BINDING_KEY);

    return raw ? (JSON.parse(raw) as Bindings) : {};

  } catch {

    return {};

  }

}



function saveBindings(): void {

  try {

    window.localStorage.setItem(BINDING_KEY, JSON.stringify(bindings));

  } catch {

    /* 隐私模式忽略 */

  }

}



function byId(id: string): HTMLElement | null {

  return document.getElementById(id);

}



/** 当前皮肤是否接入了官方触发表（静态校验通过的资产或 ?shipL2D=1） */
function zonesSupported(): boolean {
  return shipL2D.isAssetEnabled(currentAsset);
}



/** 同步抽屉里的「触发区」按钮文字与高亮 */

function syncZonesButton(): void {

  const button = byId('zones-btn');

  if (!button) return;

  const supported = zonesSupported();

  const on = zonesOverlayEnabled && supported;

  button.classList.toggle('on', on);

  button.textContent = on ? '触发区 ✓' : '触发区';

  button.title = supported

    ? '显示/隐藏官方互动命中区与触发方式'

    : '当前皮肤未接入官方触发表';

}



function voiceUrl(asset: string, file: string): string {

  return `/VoicesByAction/${asset}/${file}`;

}



function hasVoice(entry: SkinEntry | undefined, file: string): boolean {

  return !!entry?.voiceFiles && entry.voiceFiles.indexOf(file) >= 0;

}



/** 立刻停掉正在播的语音，并释放当前的音频缓冲 */

function hideBubble(): void {

  window.clearTimeout(bubbleTimer);

  bubbleEl?.classList.remove('visible');

}



/** 播放语音时把对应台词浮在画面底部 */

function showBubble(asset: string, file: string): void {

  if (!bubbleEl || textLang === 'off') return;

  const stem = file.replace(/\.(ogg|wav|mp3)$/i, '');

  const entry = voiceTexts[asset]?.[stem];

  const content =

    (textLang === 'zh' ? entry?.zh : entry?.ja) ?? entry?.zh ?? entry?.ja ?? '';

  if (!content) {

    hideBubble();

    return;

  }



  bubbleEl.textContent = content;

  bubbleEl.classList.add('visible');

  window.clearTimeout(bubbleTimer);

  bubbleTimer = window.setTimeout(hideBubble, Math.min(9000, 2600 + content.length * 110));

}



function stopVoice(): void {

  hideBubble();

  audio.pause();

  audio.currentTime = 0;

  audio.removeAttribute('src');

  audio.load();

}



function playVoice(asset: string, file: string): void {

  stopVoice();

  audio.src = voiceUrl(asset, file);

  audio.play().catch(() => {

    /* 自动播放策略 / 文件缺失都静默 */

  });

  showBubble(asset, file);

}



function boundFor(asset: string, group: string): string {

  return bindings[asset]?.[group] ?? '';

}



function setBinding(asset: string, group: string, file: string): void {

  bindings[asset] = bindings[asset] ?? {};

  if (file) {

    bindings[asset][group] = file;

  } else {

    delete bindings[asset][group];

  }

  saveBindings();

}



function currentModel(): LAppModel | undefined {

  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();

  return manager?.getCurrentModel() as LAppModel | undefined;

}



function toast(message: string, kind: 'error' | 'hint' = 'error'): void {

  if (!toastEl) return;

  toastEl.textContent = message;

  toastEl.classList.toggle('hint', kind === 'hint');

  toastEl.style.display = 'block';

  window.setTimeout(() => {

    if (toastEl) toastEl.style.display = 'none';

  }, 4000);

}



/* ---------------- 抽屉 ---------------- */



function openDrawer(): void {

  if (closeTimer) {

    window.clearTimeout(closeTimer);

    closeTimer = 0;

  }

  drawerEl?.classList.add('open');

  handleEl?.classList.remove('visible');

}



function closeDrawer(): void {

  drawerEl?.classList.remove('open');

  scheduleIdleTalk();

  handleEl?.classList.add('visible');

  window.setTimeout(() => {

    toast('鼠标移到屏幕左边缘呼出菜单 · 双击画面全屏', 'hint');

  }, 1200);

}



function scheduleClose(): void {

  if (closeTimer) window.clearTimeout(closeTimer);

  closeTimer = window.setTimeout(() => {

    if (!drawerEl?.matches(':hover')) closeDrawer();

  }, 350);

}



/* ---------------- 渲染 ---------------- */



function flashTransition(): void {

  const layer = document.getElementById('transition');

  if (!layer) return;

  layer.classList.add('covering');

  requestAnimationFrame(() => {

    requestAnimationFrame(() => layer.classList.remove('covering'));

  });

}



/** 长按 / 滑动触发的反应 */

function playReaction(group: string): void {

  const model = currentModel();

  if (!model) return;

  // ougen_8：长按/横滑也遵循「主行为播完再执行」的队列

  if (shipL2D.requestAction(model, group)) {

    scheduleIdleTalk();

    return;

  }

  model.startRandomMotion(group, 3 /* PriorityForce */);



  const bound = boundFor(currentAsset, group);

  const fallback = `${group}.ogg`;

  const file =

    bound && currentEntry && hasVoice(currentEntry, bound)

      ? bound

      : currentEntry && hasVoice(currentEntry, fallback)

        ? fallback

        : '';

  if (file) playVoice(currentAsset, file);

  scheduleIdleTalk();

}



let partFeedbackEnabled = true;

let dragParams: Array<{ id: string; min: number; max: number }> = [];

let dragRest = new Map<string, number>();

let dragCurrent = new Map<string, number>();



function preparePartParameters(model: LAppModel | undefined): void {

  dragParams = [];

  dragRest.clear();

  dragCurrent.clear();

  if (!model) return;

  const found = model.discoverPartParameters();

  dragParams = found;

  found.forEach((p) => {

    const rest = Math.min(p.max, Math.max(p.min, 0));

    dragRest.set(p.id, rest);

    dragCurrent.set(p.id, rest);

  });

}



function applyPartFeedback(dx: number, dy: number): void {

  if (!partFeedbackEnabled || dragParams.length === 0) return;

  const model = currentModel();

  if (!model) return;



  const nx = Math.max(-1, Math.min(1, dx / (window.innerWidth * 0.3)));

  const ny = Math.max(-1, Math.min(1, dy / (window.innerHeight * 0.3)));



  dragParams.forEach((p, i) => {

    const rest = dragRest.get(p.id) ?? 0;

    const span = p.max - p.min || 1;

    const drive = i % 2 === 0 ? nx : ny;

    const value = rest + span * 0.4 * drive;

    const clamped = Math.max(p.min, Math.min(p.max, value));

    dragCurrent.set(p.id, clamped);

    model.setParameterOverride(p.id, clamped);

  });

}



function releasePartFeedback(): void {

  const model = currentModel();

  if (!model || dragParams.length === 0) return;



  const start = performance.now();

  const from = new Map(dragCurrent);

  const settle = (): void => {

    const t = Math.min(1, (performance.now() - start) / 260);

    dragParams.forEach((p) => {

      const rest = dragRest.get(p.id) ?? 0;

      const begin = from.get(p.id) ?? rest;

      const value = begin + (rest - begin) * t;

      model.setParameterOverride(p.id, t >= 1 ? null : value);

    });

    if (t < 1) requestAnimationFrame(settle);

    else model.clearParameterOverrides();

  };

  requestAnimationFrame(settle);

}



function bindGestures(): void {

  let downX = 0;

  let downY = 0;

  let downAt = 0;

  let dragging = false;

  let handledByLongPress = false;

  let longPressTimer = 0;

  let circleActive = false;

  let officialActive = false;

  let paramDragActive = false;



  const cancelLongPress = (): void => {

    if (longPressTimer) {

      window.clearTimeout(longPressTimer);

      longPressTimer = 0;

    }

  };



  window.addEventListener('pointerdown', (event) => {

    if (!(event.target instanceof HTMLCanvasElement)) return;

    downX = event.clientX;

    downY = event.clientY;

    downAt = performance.now();

    dragging = true;

    pointerIsDown = true;

    handledByLongPress = false;

    cancelLongPress();

    officialActive = false;

    paramDragActive = false;

    if (shipL2D.beginOfficialPress(event.clientX, event.clientY)) {

      officialActive = true;

      return;

    }



    // 官方 ship_l2d 圈划命中区：按下即接管，避免长按/滑动误触

    const model = currentModel();

    const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();

    circleActive = shipL2D.beginCircle(model, view, event.clientX, event.clientY);

    if (circleActive) {

      return;

    }

    paramDragActive = shipL2D.beginParamDrag(model, view, event.clientX, event.clientY);

    if (paramDragActive) {

      return;

    }




    // 按住 600ms 不动，就直接触发特殊反应（不用等松手）

    longPressTimer = window.setTimeout(() => {

      longPressTimer = 0;

      if (!dragging) return;

      handledByLongPress = true;

      playReaction('touch_special');

    }, 600);

  });



  window.addEventListener('pointermove', (event) => {

    if (!dragging) return;

    if (officialActive) {

      shipL2D.moveOfficialPress(event.clientX, event.clientY);

      return;

    }

    if (circleActive) {

      shipL2D.updateCircle(event.clientX, event.clientY);

      return;

    }

    if (paramDragActive) {

      shipL2D.updateParamDrag(currentModel(), event.clientX, event.clientY);

      return;

    }


    const dx = event.clientX - downX;

    const dy = event.clientY - downY;

    if (Math.hypot(dx, dy) > 12) cancelLongPress();

    applyPartFeedback(dx, dy);

  });



  const finish = (): void => {

    cancelLongPress();

    dragging = false;

    pointerIsDown = false;

    releasePartFeedback();

  };



  window.addEventListener('pointerup', (event) => {

    if (!downAt) return;

    const dt = performance.now() - downAt;

    const dx = event.clientX - downX;

    const dy = event.clientY - downY;

    const dist = Math.hypot(dx, dy);

    downAt = 0;

    if (officialActive) {

      officialActive = false;

      shipL2D.endOfficialPress(event.clientX, event.clientY);

      finish();

      return;

    }

    if (circleActive) {

      circleActive = false;

      shipL2D.endCircle();

      finish();

      return;

    }

    if (paramDragActive) {

      paramDragActive = false;

      shipL2D.endParamDrag();

      finish();

      return;

    }


    finish();



    if (handledByLongPress) return;



    // 快速横滑 → 主动台词动作

    if (dt < 800 && dist > 80 && Math.abs(dx) > Math.abs(dy) * 1.5) {

      playReaction(dx > 0 ? 'main_1' : 'main_2');

    }

  });



  window.addEventListener('pointercancel', () => {

    downAt = 0;

    if (officialActive) {

      officialActive = false;

      shipL2D.cancelOfficialPress();

    }

    if (circleActive) {

      circleActive = false;

      shipL2D.endCircle();

    }

    if (paramDragActive) {

      paramDragActive = false;

      shipL2D.cancelParamDrag();

    }


    finish();

  });

}



/** 等模型真正加载完成再播 login，避免声音先响、模型后出现 */

function playLoginWhenReady(asset: string, attempt = 0): void {

  const model = currentModel();

  if (model && model.isReady && model.isReady()) {

    if (currentAsset === asset && hasVoice(currentEntry, 'login.ogg')) {

      playVoice(asset, 'login.ogg');

    }

    return;

  }

  if (attempt < 50) {

    window.setTimeout(() => playLoginWhenReady(asset, attempt + 1), 120);

  }

}



/** 显示用的名字：优先中文（若开关打开且有译文） */

function displayShip(entry: SkinEntry): string {

  return zhNames && entry.shipZh ? entry.shipZh : entry.ship || entry.asset;

}



function displaySkin(entry: SkinEntry): string {

  return zhNames ? entry.skinZh || entry.skin || '' : entry.skin || '';

}



function displayLabel(entry: SkinEntry): string {

  const skin = displaySkin(entry);

  return skin ? `${displayShip(entry)} · ${skin}` : displayShip(entry);

}



/** 重新拉 manifest（更新后调用），并保持当前皮肤选中 */

async function reloadManifest(): Promise<void> {

  try {

    const response = await fetch('/skins.manifest.json', { cache: 'no-store' });

    const manifest = (await response.json()) as SkinManifest;

    entries = manifest.skins ?? [];

  } catch (error) {

    console.error('[skins] 重新读取 manifest 失败', error);

    return;

  }

  LAppDefine.ModelDir.length = 0;

  entries.forEach((entry) => LAppDefine.ModelDir.push(entry.asset));



  const keep = entries.findIndex((e) => e.asset === currentAsset);

  const searchValue = (byId('search') as HTMLInputElement | null)?.value ?? '';

  renderList(searchValue);

  if (keep >= 0) {

    if (titleEl && currentEntry) titleEl.textContent = displayLabel(entries[keep]);

  }

}



/** 一键更新：POST /api/update，然后轮询进度 */

async function runUpdate(): Promise<void> {

  const modal = byId('update-modal');

  const logEl = byId('update-log');

  const bar = byId('update-bar')?.firstElementChild as HTMLElement | null;

  const title = byId('update-title');



  let response: Response;

  try {

    response = await fetch('/api/update', { method: 'POST' });

  } catch {

    toast('当前服务没有更新接口，请用 启动网页版.bat 启动', 'hint');

    return;

  }

  if (!response.ok) {

    toast('更新接口不可用（需要 serve.py 启动的服务）', 'hint');

    return;

  }



  const started = (await response.json()) as { started: boolean; steps?: number };

  if (!started.started) {

    toast('已经在更新中了', 'hint');

    return;

  }



  modal?.classList.add('on');

  if (title) title.textContent = `更新模型与语音（${started.steps ?? '?'} 步）`;

  if (logEl) logEl.textContent = '';



  const tick = async (): Promise<void> => {

    try {

      const status = (await (await fetch('/api/update/status', { cache: 'no-store' })).json()) as {

        running: boolean;

        step: number;

        total: number;

        label: string;

        log: string[];

        done: boolean;

        ok: boolean;

      };

      if (logEl) {

        logEl.textContent = status.log.join('\n');

        logEl.scrollTop = logEl.scrollHeight;

      }

      if (bar && status.total > 0) {

        bar.style.width = `${Math.round(((status.step + 1) / status.total) * 100)}%`;

      }

      if (title) title.textContent = status.running ? `更新中：${status.label}` : '更新完成';



      if (!status.running && status.done) {

        if (status.ok) {

          // 更新后固定用中文名

          zhNames = true;

          window.localStorage.setItem('azuregravure.zhNames', 'on');

          const zhToggle = byId('zh-names') as HTMLInputElement | null;

          if (zhToggle) zhToggle.checked = true;

          await reloadManifest();

          toast('素材已更新，名称已切换为中文', 'hint');

        } else {

          toast('更新失败，详见弹窗日志', 'hint');

        }

        return;

      }

      window.setTimeout(() => {

        void tick();

      }, 1200);

    } catch {

      window.setTimeout(() => {

        void tick();

      }, 2000);

    }

  };

  window.setTimeout(() => {

    void tick();

  }, 800);

}



function selectSkin(index: number): void {

  const entry = entries[index];

  if (!entry) return;



  // 切皮肤的第一件事：立刻掐掉上一个角色的语音

  stopVoice();

  flashTransition();

  markAction();

  motionBusyUntil = 0;

  scheduleIdleTalk();



  currentAsset = entry.asset;

  currentEntry = entry;

  selectedVoice = '';

  syncZonesButton();



  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();

  if (manager) manager.changeScene(index);

  void shipL2D.activate(entry.asset, entry.skinId, {

    debugZones: zonesOverlayEnabled,

  });



  listEl?.querySelectorAll('li').forEach((li, i) => {

    li.classList.toggle('active', i === index);

  });

  if (titleEl) titleEl.textContent = displayLabel(entry);



  if (hasVoice(entry, 'login.ogg')) playLoginWhenReady(entry.asset);



  renderMotions();

  renderVoices();

  scheduleIdleTalk();

}



function searchHaystack(entry: SkinEntry): string {

  // 资源名、skin_id、中英文角色名与皮肤名都参与匹配

  return [

    entry.asset,

    entry.skinId ?? '',

    entry.ship ?? '',

    entry.shipZh ?? '',

    entry.skin ?? '',

    entry.skinZh ?? '',

  ]

    .join(' ')

    .toLowerCase();

}



function renderList(query: string): void {

  if (!listEl) return;

  // 空格分隔的多个关键词要求全部命中（AND）；单字也能匹配

  const terms = query

    .trim()

    .toLowerCase()

    .split(/[\s\u3000]+/)

    .filter((term) => term.length > 0);

  listEl.innerHTML = '';

  entries.forEach((entry, index) => {

    const haystack = searchHaystack(entry);

    if (terms.length > 0 && !terms.every((term) => haystack.indexOf(term) >= 0)) return;



    const li = document.createElement('li');

    li.textContent = entry.ship ? displayLabel(entry) : entry.asset;

    li.title = entry.asset;

    li.addEventListener('click', () => selectSkin(index));

    if (entry.asset === currentAsset) li.classList.add('active');

    listEl.appendChild(li);

  });

}



const SYNTH_EXPRESSIONS: Record<string, Array<{ Id: string; Value: number; Blend: string }>> = {

  默认: [

    { Id: 'ParamMouthForm', Value: 0, Blend: 'Overwrite' },

    { Id: 'ParamCheek', Value: 0, Blend: 'Overwrite' },

    { Id: 'ParamBrowLY', Value: 0, Blend: 'Overwrite' },

    { Id: 'ParamMouthOpenY', Value: 0, Blend: 'Overwrite' },

  ],

  笑颜: [

    { Id: 'ParamMouthForm', Value: 1, Blend: 'Add' },

    { Id: 'ParamCheek', Value: 0.8, Blend: 'Add' },

    { Id: 'ParamBrowLY', Value: 0.4, Blend: 'Add' },

  ],

  惊讶: [

    { Id: 'ParamMouthOpenY', Value: 1, Blend: 'Add' },

    { Id: 'ParamBrowLY', Value: 0.9, Blend: 'Add' },

    { Id: 'ParamEyeLOpen', Value: 1, Blend: 'Add' },

    { Id: 'ParamEyeROpen', Value: 1, Blend: 'Add' },

  ],

  害羞: [

    { Id: 'ParamCheek', Value: 1, Blend: 'Add' },

    { Id: 'ParamMouthForm', Value: 0.5, Blend: 'Add' },

    { Id: 'ParamBrowLY', Value: 0.3, Blend: 'Add' },

  ],

};



let expressionsReadyFor = '';



function ensureExpressions(model: LAppModel | undefined): void {

  if (!model || expressionsReadyFor === currentAsset) return;

  expressionsReadyFor = currentAsset;

  Object.keys(SYNTH_EXPRESSIONS).forEach((name) => {

    model.registerExpression(

      name,

      JSON.stringify({ FadeInTime: 0.4, FadeOutTime: 0.4, Parameters: SYNTH_EXPRESSIONS[name] })

    );

  });

}



/**

 * 动作按钮的展示顺序：越靠前越常用。

 * 同一基础名带数字后缀的（idle / idle2 / idle10）按数字升序排。

 */

const MOTION_GROUP_ORDER = [

  'login',

  'idle',

  'home',

  'main',

  'touch_head',

  'touch_body',

  'touch_special',

  'touch_idle',

  'touch_drag',

  'mission',

  'mission_complete',

  'mail',

  'complete',

  'wedding',

  'effect',

];



function motionGroupRank(group: string): [number, number] {

  const match = /^(.*?)(\d+)$/.exec(group);

  const base = match ? match[1] : group;

  const suffix = match ? Number(match[2]) : 0;



  let rank = MOTION_GROUP_ORDER.indexOf(base);

  if (rank < 0) {

    rank = MOTION_GROUP_ORDER.findIndex((item) => base.startsWith(item));

  }

  if (rank < 0) rank = MOTION_GROUP_ORDER.length;

  return [rank, suffix];

}



function compareMotionGroups(a: string, b: string): number {

  const [rankA, suffixA] = motionGroupRank(a);

  const [rankB, suffixB] = motionGroupRank(b);

  if (rankA !== rankB) return rankA - rankB;

  if (suffixA !== suffixB) return suffixA - suffixB;

  return a.localeCompare(b);

}



function renderMotions(attempt = 0): void {

  if (!motionEl) return;



  const model = currentModel();

  const groups = (model?.getMotionGroups?.() ?? []).slice().sort(compareMotionGroups);

  if (groups.length === 0) {

    if (attempt < 25) window.setTimeout(() => renderMotions(attempt + 1), 200);

    return;

  }

  if (motionCountEl) motionCountEl.textContent = String(groups.length);

    ensureExpressions(model);

    preparePartParameters(model);



  // 把「动作淡化」的当前设置应用到新模型

  model?.setMotionFade(motionFadeSeconds);



  const asset = currentAsset;

  motionEl.innerHTML = '';

  groups.forEach((group) => {

    const bound = boundFor(asset, group);

    const button = document.createElement('button');

    button.type = 'button';

    button.textContent = bound ? `${group} ▸ ${bound.replace(/\.(ogg|wav|mp3)$/i, '')}` : group;

    button.title = bound

      ? `播放 ${group}，同时播放 ${bound}（选中同一条语音再点一次可解绑）`

      : `播放 ${group}${selectedVoice ? '，并把选中的语音绑定到它' : ''}`;

    button.classList.toggle('bound', !!bound);



    button.addEventListener('click', () => {

      markAction();

      markMotionBusy(15000);

      model?.startRandomMotion(group, 3 /* PriorityForce */, () => {

        motionBusyUntil = 0;

      });



      // 选中的语音和当前绑定相同 → 视为解绑

      if (selectedVoice && selectedVoice === bound) {

        setBinding(asset, group, '');

        selectedVoice = '';

        renderMotions();

        renderVoices();

        return;

      }



      const fallback = `${group}.ogg`;

      const target =

        selectedVoice ||

        bound ||

        (currentEntry && hasVoice(currentEntry, fallback) ? fallback : '');

      if (selectedVoice) {

        setBinding(asset, group, selectedVoice);

        selectedVoice = '';

        renderMotions();

        renderVoices();

      }

      if (target) playVoice(asset, target);

      scheduleIdleTalk();

    });





    motionEl.appendChild(button);

  });



  if (handleEl) handleEl.classList.add('visible');

}



function renderVoices(): void {

  if (!voiceEl || !hintEl) return;



  const entry = currentEntry;

  const files = entry?.voiceFiles ?? [];

  voiceEl.innerHTML = '';



  if (!entry || files.length === 0) {

    hintEl.textContent = '无语音';

    return;

  }



  files.forEach((file) => {

    const chip = document.createElement('button');

    chip.type = 'button';

    chip.textContent = file.replace(/\.(ogg|wav|mp3)$/i, '');

    chip.title = `播放 ${file}；选中后再点动作按钮可绑定`;

    chip.classList.toggle('selected', selectedVoice === file);

    chip.addEventListener('click', () => {

      selectedVoice = selectedVoice === file ? '' : file;

      if (selectedVoice) playVoice(entry.asset, file);

      renderVoices();

      renderMotions();

    });

    voiceEl.appendChild(chip);

  });



  hintEl.textContent = selectedVoice

    ? `已选 ${selectedVoice}`

    : `${files.length} 条`;

}



function onVoiceEvent(event: Event): void {

  const detail = (event as CustomEvent<{ group: string }>).detail;

  const group = detail?.group;

  if (!group || !currentEntry) return;



  const bound = boundFor(currentAsset, group);

  const fallback = `${group}.ogg`;

  const file =

    bound && hasVoice(currentEntry, bound)

      ? bound

      : hasVoice(currentEntry, fallback)

        ? fallback

        : '';

  if (file) playVoice(currentAsset, file);

}



/* ---------------- 视线跟随 & 待机台词 ---------------- */



let idleTimer = 0;

let idleVoiceEnabled = true;



/** 待机语音：至少静默这么久没操作才允许说话 */

const IDLE_QUIET_MS = 45000;

/** 最后一次用户操作的时间戳 */

let lastActionAt = performance.now();

/** 用户触发的动作预计结束时间（期间不插待机语音） */

let motionBusyUntil = 0;



function markAction(): void {

  lastActionAt = performance.now();

}



function markMotionBusy(ms: number): void {

  motionBusyUntil = Math.max(motionBusyUntil, performance.now() + ms);

}

let lastPointer = 0;



/** 鼠标位置换算成 [-1,1] 的视线偏移，直接复用 Demo 的拖拽参数 */

let gyroEnabled = false;

let followOnlyOnDrag = false;

let pointerIsDown = false;



function applyLook(nx: number, ny: number): void {

  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();

  manager?.onDrag(

    Math.max(-1, Math.min(1, nx)),

    Math.max(-1, Math.min(1, ny))

  );

}



function lookAt(clientX: number, clientY: number): void {

  if (gyroEnabled) return; // 陀螺仪接管时忽略鼠标

  if (followOnlyOnDrag && !pointerIsDown) return; // 仅拖拽模式

  applyLook(

    (clientX / window.innerWidth) * 2 - 1,

    -((clientY / window.innerHeight) * 2 - 1)

  );

}



/** 手机倾斜：gamma 左右、beta 前后（以 45° 握持为基准） */

function onDeviceOrientation(event: DeviceOrientationEvent): void {

  if (!gyroEnabled) return;

  const gamma = event.gamma ?? 0;

  const beta = (event.beta ?? 45) - 45;

  applyLook(gamma / 30, beta / 30);

}



async function toggleGyro(button: HTMLElement): Promise<void> {

  if (gyroEnabled) {

    gyroEnabled = false;

    window.removeEventListener('deviceorientation', onDeviceOrientation);

    resetLook();

    button.textContent = '陀螺仪';

    button.style.color = '';

    return;

  }



  type PermissionApi = { requestPermission?: () => Promise<'granted' | 'denied'> };

  const api = DeviceOrientationEvent as unknown as PermissionApi;

  if (typeof api.requestPermission === 'function') {

    try {

      const state = await api.requestPermission();

      if (state !== 'granted') {

        toast('陀螺仪权限被拒绝', 'hint');

        return;

      }

    } catch {

      toast('该浏览器不允许请求陀螺仪权限', 'hint');

      return;

    }

  }



  if (!('DeviceOrientationEvent' in window)) {

    toast('设备不支持陀螺仪', 'hint');

    return;

  }



  gyroEnabled = true;

  window.addEventListener('deviceorientation', onDeviceOrientation);

  button.textContent = '陀螺仪 ●';

  button.style.color = 'var(--accent)';

  toast('已开启陀螺仪跟随：倾斜设备看角色反应', 'hint');

}



function resetLook(): void {

  LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager()?.onDrag(0, 0);

}



function pickIdleVoice(): string {

  const files = currentEntry?.voiceFiles ?? [];

  const pool = files.filter((f) => !/^(main_|login|touch_)/.test(f));

  if (pool.length === 0) return '';

  return pool[Math.floor(Math.random() * pool.length)];

}



/**

 * 待机说话：只有「长时间没有操作」且「没有动作在播」时才开口，

 * 否则推迟 5 秒再看，避免动作播放期间突然插一句。

 */

function idleTalk(): void {

  const now = performance.now();

  const quiet = now - lastActionAt >= IDLE_QUIET_MS;

  const motionBusy = now < motionBusyUntil;



  if (!idleVoiceEnabled || !currentEntry || !audio.paused || !quiet || motionBusy) {

    scheduleIdleTalk(5000);

    return;

  }



  const file = pickIdleVoice();

  if (file) playVoice(currentAsset, file);

  scheduleIdleTalk();

}



function scheduleIdleTalk(delay?: number): void {

  window.clearTimeout(idleTimer);

  const wait = delay ?? 22000 + Math.random() * 18000;

  idleTimer = window.setTimeout(idleTalk, wait);

}



/* ---------------- 启动 ---------------- */



/**

 * 挑选启动要显示的皮肤：

 * 优先 ?model= 指定的或默认的 bisimai_2；若该资源文件不存在（用户只放了部分素材），

 * 依次往后试，最多 30 套，避免一进来就是黑屏。

 */

async function resolveStartIndex(all: SkinEntry[], preferred: string): Promise<number> {

  const first = all.findIndex((entry) => entry.asset === preferred);

  if (first < 0) return 0;



  const exists = async (entry: SkinEntry): Promise<boolean> => {

    try {

      const target = `${LAppDefine.ResourcesPath}${entry.asset}/${entry.asset}.model3.json`;

      const response = await fetch(target, { method: 'HEAD', cache: 'no-store' });

      return response.ok;

    } catch {

      return false;

    }

  };



  if (await exists(all[first])) return first;



  for (let i = 1; i < Math.min(all.length, 30); i++) {

    const idx = (first + i) % all.length;

    if (await exists(all[idx])) {

      console.warn(`[skins] ${preferred} 不可用，回退到 ${all[idx].asset}`);

      return idx;

    }

  }

  return first;

}



export async function initSkinPicker(): Promise<void> {



  drawerEl = byId('drawer');

  handleEl = byId('handle');

  listEl = byId('list');

  motionEl = byId('motion-bar');

  voiceEl = byId('voice-bar');

  hintEl = byId('voice-hint');

  titleEl = byId('title');

  motionCountEl = byId('motion-count');

  toastEl = byId('error-toast');

  bubbleEl = byId('bubble');



  shipL2D.bindContext(

    () => currentModel(),

    () => LAppDelegate.getInstance().getMainSubdelegate()?.getView()

  );

  shipL2D.exposeDebugApi();

  window.addEventListener('azuregravure:shipL2D', (event) => {

    const detail = (event as CustomEvent<{ message?: string }>).detail;

    if (detail?.message) toast(detail.message, 'hint');

  });



  const zhToggle = byId('zh-names') as HTMLInputElement | null;

  if (zhToggle) {

    zhToggle.checked = zhNames;

    zhToggle.addEventListener('change', () => {

      zhNames = zhToggle.checked;

      window.localStorage.setItem('azuregravure.zhNames', zhNames ? 'on' : 'off');

      const searchValue = (byId('search') as HTMLInputElement | null)?.value ?? '';

      renderList(searchValue);

      if (currentEntry && titleEl) titleEl.textContent = displayLabel(currentEntry);

    });

  }



  const textSelect = byId('text-lang') as HTMLSelectElement | null;

  textSelect?.addEventListener('change', () => {

    textLang = textSelect.value as 'zh' | 'ja' | 'off';

    if (textLang === 'off') hideBubble();

  });



  const edge = byId('edge-hotzone');

  const search = byId('search') as HTMLInputElement | null;

  const randomBtn = byId('random-btn');

  const followDragToggle = byId('follow-drag') as HTMLInputElement | null;

  followDragToggle?.addEventListener('change', () => {

    followOnlyOnDrag = !!followDragToggle.checked;

    if (!followOnlyOnDrag) resetLook();

  });



  const fadeToggle = byId('motion-fade') as HTMLInputElement | null;

  if (fadeToggle) {

    fadeToggle.checked = motionFadeSeconds > 0;

    fadeToggle.addEventListener('change', () => {

      motionFadeSeconds = fadeToggle.checked ? 0.4 : 0;

      window.localStorage.setItem('azuregravure.motionFade', fadeToggle.checked ? 'on' : 'off');

      currentModel()?.setMotionFade(motionFadeSeconds);

    });

  }



  const partToggle = byId('part-feedback') as HTMLInputElement | null;

  partToggle?.addEventListener('change', () => {

    partFeedbackEnabled = !!partToggle.checked;

    if (!partFeedbackEnabled) {

      currentModel()?.clearParameterOverrides();

      dragParams.forEach((item) => dragCurrent.set(item.id, dragRest.get(item.id) ?? 0));

    }

  });



  const updateBtn = byId('update-btn');

  updateBtn?.addEventListener('click', () => void runUpdate());

  byId('update-close')?.addEventListener('click', () => {

    byId('update-modal')?.classList.remove('on');

  });



  const gyroBtn = byId('gyro-btn');

  gyroBtn?.addEventListener('click', () => void toggleGyro(gyroBtn));



  const zonesBtn = byId('zones-btn');

  zonesBtn?.addEventListener('click', () => {

    if (!zonesSupported()) {

      toast('当前皮肤未接入官方触发表', 'hint');

      syncZonesButton();

      return;

    }

    zonesOverlayEnabled = !zonesOverlayEnabled;

    shipL2D.setDebug(zonesOverlayEnabled);

    syncZonesButton();

    if (zonesOverlayEnabled) {

      toast('已显示触发区：蓝=点击动作 · 橙=按住绕圈 · 紫=点击参数', 'hint');

    }

  });

  syncZonesButton();



  const exprSelect = byId('expr-select') as HTMLSelectElement | null;

  exprSelect?.addEventListener('change', () => {

    const model = currentModel();

    const name = exprSelect.value || '默认';

    model?.setExpression(name);

  });

  const bgmBtn = byId('bgm-btn');

  bgmBtn?.addEventListener('click', () => {

    void toggleBgm().then((mode) => {

      if (!bgmBtn) return;

      bgmBtn.textContent = mode === 'off' ? 'BGM' : mode === 'file' ? 'BGM ♪' : 'BGM ~';

      bgmBtn.style.color = mode === 'off' ? '' : 'var(--accent)';

    });

  });

  const closeBtn = byId('close-drawer');



  edge?.addEventListener('mouseenter', openDrawer);

  drawerEl?.addEventListener('mouseenter', openDrawer);

  drawerEl?.addEventListener('mouseleave', scheduleClose);

  handleEl?.addEventListener('click', openDrawer);

  closeBtn?.addEventListener('click', closeDrawer);

  search?.addEventListener('input', () => renderList(search.value));

  randomBtn?.addEventListener('click', () => {

    if (entries.length) selectSkin(Math.floor(Math.random() * entries.length));

  });



  // 滚轮缩放：以指针位置为中心不方便做，这里按视图中心缩放

  window.addEventListener(

    'wheel',

    (event) => {

      if (!(event.target instanceof HTMLCanvasElement)) return;

      event.preventDefault();

      const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();

      if (!view) return;

      const factor = event.deltaY < 0 ? 1.12 : 1 / 1.12;

      view.setZoom(view.getZoom() * factor);

    },

    { passive: false }

  );



  // 双击复位缩放（全屏改到 F 键）

  window.addEventListener('dblclick', (event) => {

    // Ctrl+双击 = 缩放复位；普通双击 = 全屏切换

    if (event.ctrlKey) {

      const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();

      view?.resetZoom();

      toast('缩放已复位', 'hint');

      return;

    }

    if (document.fullscreenElement) {

      void document.exitFullscreen();

    } else {

      void document.documentElement.requestFullscreen().catch(() => {

        toast('浏览器不允许进入全屏', 'hint');

      });

    }

  });



  window.addEventListener('keydown', (event) => {

    if (event.key === 'f' || event.key === 'F') {

      if (document.fullscreenElement) {

        void document.exitFullscreen();

      } else {

        void document.documentElement.requestFullscreen().catch(() => {

          /* 浏览器不允许时忽略 */

        });

      }

    }

  });



  // 视线跟随鼠标（33ms 节流）

  window.addEventListener(

    'pointermove',

    (event) => {

      // 指针在抽屉/列表等 UI 上时不做视线跟随

      if (!(event.target instanceof HTMLCanvasElement)) return;

      const now = performance.now();

      if (now - lastPointer < 33) return;

      lastPointer = now;

      lookAt(event.clientX, event.clientY);

    },

    { passive: true }

  );

  window.addEventListener('pointerleave', resetLook);



  // 任何输入都视为「有操作」，待机语音要重新计时

  window.addEventListener('pointerdown', markAction, { passive: true });

  window.addEventListener('wheel', markAction, { passive: true });

  window.addEventListener('keydown', markAction);



  const idleToggle = byId('idle-voice') as HTMLInputElement | null;

  idleToggle?.addEventListener('change', () => {

    idleVoiceEnabled = !!idleToggle.checked;

    if (idleVoiceEnabled) scheduleIdleTalk();

    else window.clearTimeout(idleTimer);

  });



  window.addEventListener('azuregravure:voice', () => {

    markAction();

    markMotionBusy(12000);

  });

  window.addEventListener('azuregravure:voice', onVoiceEvent);

  bindGestures();





  try {

    const response = await fetch('/skins.manifest.json', { cache: 'no-store' });

    const manifest = (await response.json()) as SkinManifest;

    entries = manifest.skins ?? [];

  } catch (error) {

    console.error('[skins] 读取 skins.manifest.json 失败', error);

    toast('无法读取 skins.manifest.json，请确认服务根目录是 D:\\Live2D');

    return;

  }



  try {

    const textResponse = await fetch('/voice-texts.json', { cache: 'no-store' });

    voiceTexts = (await textResponse.json()) as typeof voiceTexts;

  } catch {

    voiceTexts = {};

  }



  LAppDefine.ModelDir.length = 0;

  entries.forEach((entry) => LAppDefine.ModelDir.push(entry.asset));



  renderList('');



  const url = new URL(location.href);

  const wanted = url.searchParams.get('model');

  const preferred = wanted ?? 'bisimai_2';

  const start = await resolveStartIndex(entries, preferred);

  selectSkin(start);



  handleEl?.classList.add('visible');

  window.setTimeout(() => {

    toast('鼠标移到屏幕左边缘呼出菜单 · 双击画面全屏', 'hint');

  }, 1200);

}

