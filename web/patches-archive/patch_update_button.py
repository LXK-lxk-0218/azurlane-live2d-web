"""网页加「一键更新素材」按钮 + 进度弹窗。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
HTML = rf"{DEMO}\index.html"
SKINS = rf"{DEMO}\src\skins.ts"
ok = True


def sub(path, old, new, label):
    global ok
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if new in text:
        print(f"  {label}: 已存在")
        return
    if old not in text:
        print(f"  {label}: !! 锚点缺失")
        ok = False
        return
    text = text.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {label}: 完成")


# ---------- index.html ----------
sub(
    HTML,
    '      <button id="gyro-btn" class="icon-btn" style="width:auto;padding:0 8px;font-size:10px;">陀螺仪</button>',
    '      <button id="gyro-btn" class="icon-btn" style="width:auto;padding:0 8px;font-size:10px;">陀螺仪</button>\n'
    '      <button id="update-btn" class="icon-btn" style="width:auto;padding:0 8px;font-size:10px;">更新素材</button>',
    "更新按钮",
)

sub(
    HTML,
    '  <div id="error-toast"></div>',
    '  <div id="update-modal">\n'
    '    <div class="head"><span id="update-title">更新模型与语音</span>'
    '<button id="update-close" class="icon-btn">×</button></div>\n'
    '    <div id="update-bar"><i></i></div>\n'
    '    <pre id="update-log"></pre>\n'
    '  </div>\n'
    '  <div id="error-toast"></div>',
    "更新弹窗",
)

sub(
    HTML,
    "    #error-toast {",
    """    #update-modal {
      position: fixed;
      left: 50%;
      top: 50%;
      transform: translate(-50%, -50%);
      width: min(720px, 86vw);
      max-height: 70vh;
      display: none;
      flex-direction: column;
      gap: 10px;
      padding: 16px;
      border-radius: 14px;
      background: rgba(16, 19, 26, 0.96);
      border: 1px solid var(--line);
      backdrop-filter: blur(10px);
      z-index: 40;
    }
    #update-modal.on { display: flex; }
    #update-modal .head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 13px;
      font-weight: 600;
    }
    #update-bar {
      height: 4px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.08);
      overflow: hidden;
    }
    #update-bar > i {
      display: block;
      height: 100%;
      width: 0;
      background: var(--accent);
      transition: width 0.3s;
    }
    #update-log {
      margin: 0;
      flex: 1;
      overflow-y: auto;
      font-size: 11px;
      line-height: 1.6;
      color: var(--muted);
      white-space: pre-wrap;
    }

    #error-toast {""",
    "弹窗样式",
)

# ---------- skins.ts ----------
sub(
    SKINS,
    "function selectSkin(index: number): void {",
    """/** 重新拉 manifest（更新后调用），并保持当前皮肤选中 */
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
        logEl.textContent = status.log.join('\\n');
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
      window.setTimeout(() => void tick(), 1200);
    } catch {
      window.setTimeout(() => void tick(), 2000);
    }
  };
  window.setTimeout(() => void tick(), 800);
}

function selectSkin(index: number): void {""",
    "更新逻辑",
)

sub(
    SKINS,
    "  const gyroBtn = byId('gyro-btn');",
    """  const updateBtn = byId('update-btn');
  updateBtn?.addEventListener('click', () => void runUpdate());
  byId('update-close')?.addEventListener('click', () => {
    byId('update-modal')?.classList.remove('on');
  });

  const gyroBtn = byId('gyro-btn');""",
    "按钮接线",
)

sys.exit(0 if ok else 1)
