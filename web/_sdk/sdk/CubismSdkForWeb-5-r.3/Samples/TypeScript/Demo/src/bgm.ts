/**
 * 背景音乐：优先播放 /bgm/bgm.mp3 或 /bgm/bgm.ogg；
 * 没有文件时退化为一段极轻的 WebAudio 环境音（不需要任何素材）。
 */

let element: HTMLAudioElement | null = null;
let ctx: AudioContext | null = null;
let master: GainNode | null = null;
let nodes: OscillatorNode[] = [];
let playing = false;
let mode: 'file' | 'pad' | '' = '';

async function tryFile(): Promise<boolean> {
  for (const ext of ['mp3', 'ogg']) {
    const url = `/bgm/bgm.${ext}`;
    try {
      const head = await fetch(url, { method: 'HEAD' });
      if (!head.ok) continue;
      element = new Audio(url);
      element.loop = true;
      element.volume = 0.25;
      await element.play();
      mode = 'file';
      return true;
    } catch {
      /* 试下一个 */
    }
  }
  return false;
}

function startPad(): void {
  const Ctor: typeof AudioContext | undefined =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) return;

  ctx = ctx ?? new Ctor();
  void ctx.resume();

  master = ctx.createGain();
  master.gain.value = 0.05;
  master.connect(ctx.destination);

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.value = 900;
  filter.connect(master);

  // A2 + E3 + A3，轻微失谐，听感接近环境垫音
  for (const freq of [110, 164.81, 220.5]) {
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = freq;
    const gain = ctx.createGain();
    gain.gain.value = 0.33;
    osc.connect(gain);
    gain.connect(filter);
    osc.start();
    nodes.push(osc);
  }

  const lfo = ctx.createOscillator();
  lfo.frequency.value = 0.06;
  const lfoGain = ctx.createGain();
  lfoGain.gain.value = 0.02;
  lfo.connect(lfoGain);
  lfoGain.connect(master.gain);
  lfo.start();
  nodes.push(lfo);

  mode = 'pad';
}

export async function toggleBgm(): Promise<'file' | 'pad' | 'off'> {
  if (playing) {
    stopBgm();
    return 'off';
  }

  if (await tryFile()) {
    playing = true;
    return 'file';
  }

  startPad();
  playing = true;
  return mode === 'pad' ? 'pad' : 'off';
}

export function stopBgm(): void {
  if (element) {
    element.pause();
    element.currentTime = 0;
    element = null;
  }
  for (const node of nodes) {
    try {
      node.stop();
    } catch {
      /* 已停止 */
    }
  }
  nodes = [];
  master?.disconnect();
  master = null;
  playing = false;
  mode = '';
}

export function isBgmPlaying(): boolean {
  return playing;
}
