"""陀螺仪跟随：deviceorientation -> onDrag(nx, ny)。"""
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


# 1) 抽屉底部加陀螺仪按钮
sub(
    HTML,
    '      <button id="bgm-btn" class="icon-btn" style="width:auto;padding:0 8px;font-size:10px;">BGM</button>',
    '      <button id="bgm-btn" class="icon-btn" style="width:auto;padding:0 8px;font-size:10px;">BGM</button>\n'
    '      <button id="gyro-btn" class="icon-btn" style="width:auto;padding:0 8px;font-size:10px;">陀螺仪</button>',
    "陀螺仪按钮",
)

# 2) 视线函数拆出 applyLook，给陀螺仪复用
sub(
    SKINS,
    """function lookAt(clientX: number, clientY: number): void {
  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();
  if (!manager) return;
  const nx = Math.max(-1, Math.min(1, (clientX / window.innerWidth) * 2 - 1));
  const ny = Math.max(-1, Math.min(1, -((clientY / window.innerHeight) * 2 - 1)));
  manager.onDrag(nx, ny);
}""",
    """let gyroEnabled = false;

function applyLook(nx: number, ny: number): void {
  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();
  manager?.onDrag(
    Math.max(-1, Math.min(1, nx)),
    Math.max(-1, Math.min(1, ny))
  );
}

function lookAt(clientX: number, clientY: number): void {
  if (gyroEnabled) return; // 陀螺仪接管时忽略鼠标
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
}""",
    "陀螺仪逻辑",
)

# 3) 绑定按钮
sub(
    SKINS,
    "  const exprSelect = byId('expr-select') as HTMLSelectElement | null;",
    """  const gyroBtn = byId('gyro-btn');
  gyroBtn?.addEventListener('click', () => void toggleGyro(gyroBtn));

  const exprSelect = byId('expr-select') as HTMLSelectElement | null;""",
    "按钮绑定",
)

sys.exit(0 if ok else 1)
