## 项目进度

更新时间：自动化字幕功能阶段完成

已完成功能
- Whisper 转写（自动语言检测，可指定模型/设备）
- 翻译至中文（重试与指数退避，失败跳过并记录）
- SRT 生成：`en.srt`、`zh.srt`、`bi.srt`（双语同条目两行）
- 软字幕封装（`mov_text`，无重编码）
- 硬字幕烧录（MoviePy TextClip，支持字体、字号、居中、半透明黑底、边距；失败回退 ffmpeg 滤镜）
- CLI 可恢复执行（跳过已有 `*.srt`）、输出报告 `outputs/report.md`
- 单元测试：字幕格式化、翻译重试、封装命令生成；集成冒烟（可选）
- 背景音乐混音（MoviePy）：支持从视频或音频加载 BGM；按主视频时长截断或循环；BGM 增益可调（默认 -14dB）；产出 `<name>.bgm.mp4`
- 图片替代画面（Slides）：基于字幕句末对齐与目标间隔混合策略；支持 contain/cover、半透明淡入淡出、crossfade 过渡、可配置间隔与时长；新增 `--slides-fade-dur` 精细控制淡入淡出时长

最近变更
- 硬字幕：新增双语电影式布局（上中文下英文）、半透明黑底、`--margin-y`、`--line-spacing`、`--wrap-width-ratio` 样式参数
- 默认字号调整为 18，底部留边，避免裁切
- 新增 BGM：`--bgm-input`、`--bgm-mode {truncate|loop}`、`--bgm-gain`；混音在硬字幕后（如生成）或原视频上进行
- 新增 Slides：`--slides-*` 参数集；支持快速切换（短过渡 0.1~0.2s）与更短淡入淡出（`--slides-fade-dur`）

待办
- 更多字幕样式预设与位置微调参数（左右安全边距）
- 图片替代画面（Slides）：
  - 依据字幕句末对齐切换点（默认间隔 5 分钟，±60s 搜索窗口）
  - contain/cover 缩放模式与 letterbox 背景色
  - soft 闪烁效果（频率/幅度可配）
  - crossfade 过渡（默认 0.5s，可调）
  - CLI `--slides-*` 参数与管线整合，输出 `<name>.slides.mp4`
  - 新增 `slides-align-mode`：`window`（现有逻辑）| `strict`（仅在句末切换，若附近无则延后到下一个句末）


