// 用官方 Core（Node 环境模拟浏览器）直接解析 moc3，检查是否结构性损坏。
const fs = require('fs');
const path = require('path');

const CORE = 'D:\\Live2D\\web\\_sdk\\sdk\\CubismSdkForWeb-5-r.3\\Core\\live2dcubismcore.js';

globalThis.window = globalThis;
globalThis.self = globalThis;
globalThis.document = { createElement: () => ({}) };
globalThis.navigator = { userAgent: 'node' };

const code = fs.readFileSync(CORE, 'utf8');
// 用间接 eval 在全局作用域执行，让 Live2DCubismCore 挂到 globalThis
const runner = new Function('window', 'self', 'document', 'navigator', code + '\n;return (typeof Live2DCubismCore !== "undefined") ? Live2DCubismCore : globalThis.Live2DCubismCore;');
let core;
try {
  core = runner(globalThis, globalThis, globalThis.document, globalThis.navigator);
} catch (e) {
  console.log('core 执行失败:', e.message);
  process.exit(1);
}
if (!core) {
  console.log('拿不到 Live2DCubismCore');
  process.exit(1);
}
console.log('Core 版本:', core.Version && core.Version.csmGetVersion && core.Version.csmGetVersion());

const targets = process.argv.slice(2);
for (const name of targets) {
  const file = `D:\\Live2D\\AzurLaneLive2D\\Live2D\\${name}\\${name}.moc3`;
  const buf = fs.readFileSync(file);
  try {
    const moc = core.Moc.fromArrayBuffer(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
    const c = moc._model;
    console.log(`${name}: moc 解析成功  drawables=${moc._model.drawables.count} parts=${moc._model.parts.count} params=${moc._model.parameters.count} canvas=${moc._model.canvasinfo && moc._model.canvasinfo.CanvasWidth}x${moc._model.canvasinfo && moc._model.canvasinfo.CanvasHeight}`);
  } catch (e) {
    console.log(`${name}: moc 解析失败 -> ${e.message}`);
  }
}
