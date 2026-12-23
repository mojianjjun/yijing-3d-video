# 排错

## edge-tts 报 `NoAudioReceived: No audio was received`

偶发限流，`scripts/tts.py` 已内置 5 次重试。仍失败：等 10 秒重跑；换音色（如 `zh-CN-YunyeNeural`）；确认网络能访问 Microsoft TTS 端点。已生成的 mp3 会被复用，重跑只补缺的。

## 渲染报 WebGL / three 相关错误，或 3D 画面全空

- 加 `--gl=angle` 或 `--gl=swangle` 重试：`npx remotion render ... --gl=angle`
- 确认 `three` 与 `@react-three/fiber`、`@remotion/three` 版本匹配模板 `package.json`（fiber 9 + three 0.18x + remotion 4.0.x + React 19）
- 首次渲染会下载 Chrome Headless Shell（约 130 MB），需要网络

## 渲染闪烁 / 3D 动画不连贯

检查是否有组件用了 `useFrame` 或自增的 ref——必须改为 `useCurrentFrame()`。`<ThreeCanvas>` 内的 `<Sequence>` 必须带 `layout="none"`。

## 金色发灰发橄榄

`gl` 里漏了 `toneMapping: THREE.NoToneMapping`；或 `onCreated` 没把 clear color 设为透明。

## 文字显示为方框 / 字体不对

机器缺楷体或 Noto Serif SC。`ls C:\Windows\Fonts | grep -i kai` 检查；装 Noto Serif SC 或改 `src/theme.ts` 的 `FONT_TITLE`。

## 音频 404 / 渲染报 "Could not find audio"

`public/audio/<id>/NN.mp3` 不存在：先跑 `python scripts/tts.py content/<id>.json`，再渲染；`--props` 要指向 `src/data/episodes/<id>.json`（含 voiceFile），不是 `content/`。

## 渲染慢

30 秒竖屏 1080×1920 在普通机器约 3 分钟。可加 `--concurrency=8`（CPU 够的话）；或先用 `npx remotion still` 抽帧检查，不要反复整片渲染。

## `--props` 报类型/字段错误

props 必须是 `src/data/episodes/` 下由 tts.py 生成的文件；手写 `content/` 文件没有 `frames`，直接传入会得到错误时长。

## npm 安装 esbuild 警告 "install scripts not yet covered by allowScripts"

npm 新版的安装脚本策略提示，不影响使用；若 esbuild 不可用，执行 `npm install-scripts approve esbuild` 后 `npm rebuild esbuild`。

## Remotion 许可

个人及 ≤3 人团队免费；公司使用需购买 Remotion Company License。
