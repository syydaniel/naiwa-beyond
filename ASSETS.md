# 素材、软件、模型与数据

这里列出《奶蛙·彼岸》成片里实际用到的全部第三方软件、模型、素材库、数据和字体：官方链接、许可，以及它在片中做了什么。

**本仓库不分发其中任何一项。** 付费素材和禁止再分发的内容只给购买或下载链接；开源素材也只给链接，请到原处下载，并遵守各自的许可。

---

## 1. 软件

| 名称 | 版本 | 链接 | 许可 | 在片中的用途 |
|---|---|---|---|---|
| Blender | 5.2.2 LTS | <https://www.blender.org> | GPL | 建模、绑定、场景、动画、灯光；第一、二幕和 A2、F4 特写用 EEVEE 渲染，第三幕的山谷镜头用 Cycles（Metal GPU）渲染，A1、C2 用 Cycles（CPU）渲染；内置的 QuadriFlow 重拓扑、OpenVDB、Mantaflow 烟火模拟、几何节点、Intel Open Image Denoise 降噪都用到了 |
| DaVinci Resolve Studio | 21.1 | <https://www.blackmagicdesign.com/products/davinciresolve> | 商业软件（付费） | 剪辑、Fusion 合成、去闪烁（ResolveFX Deflicker）、时间降噪（ResolveFX Noise Reduction）、锐化、字幕、导出 ProRes 母版 |
| FFmpeg | 8.0.1 | <https://ffmpeg.org> | LGPL / GPL | PNG 序列编码成 ProRes、抽帧检查、解码音效库文件、导出 1080p 版本 |
| x264 | core 165 | <https://www.videolan.org/developers/x264.html> | GPL | 1080p 版本的 H.264 编码 |
| Python | 3.10 / 3.11 / 3.12 / 3.14 | <https://www.python.org> | PSF | 串起全部步骤的脚本 |
| Node.js | 25.6.1 | <https://nodejs.org> | MIT | 片尾逐帧抓取 |
| three.js | 0.186.1 | <https://threejs.org> | MIT | 片尾的三维场景：挂照片的晾绳、胶片条、打字字卡和相机运动 |
| playwright-core | 1.64.1 | <https://playwright.dev> | Apache-2.0 | 控制无界面 Chrome，逐帧抓取片尾网页 |
| Google Chrome（无界面模式） | 154 | <https://www.google.com/chrome/> | 免费专有软件 | 片尾网页的渲染 |
| FluidSynth | 2.6.1 | <https://www.fluidsynth.org> | LGPL-2.1 | 用钢琴音源渲染配乐的钢琴声部 |
| blender-mcp 插件 | | <https://github.com/ahujasid/blender-mcp> | MIT | 让脚本通过 `localhost:9876` 在正在运行的 Blender 里执行 |
| DaVinci Resolve MCP（ResolveMCP） | 随 Resolve Studio 21.1 | <https://www.blackmagicdesign.com/products/davinciresolve> | 商业软件的一部分 | 让脚本在 Resolve 里执行，搭建整条时间线 |
| Claude Code | 2.1.306 | <https://claude.com/claude-code> | Anthropic 服务条款 | AI 编程助手：写脚本、运行脚本、操作 Blender 和达芬奇、检查画面与声音 |
| Codex CLI | 0.162 | <https://github.com/openai/codex> | Apache-2.0（工具本身）；需要 ChatGPT 账号 | 调用 GPT Image 生成片尾的“幕后照片” |
| curl | 系统自带 | <https://curl.se> | curl 许可 | 下载地形数据瓦片和 Poly Haven 贴图 |

Python 库：NumPy、SciPy、Pillow、OpenCV（opencv-python）、tifffile、pyproj、soundfile、pyloudnorm、librosa、pedalboard（GPL-3.0）、PyTorch、Hugging Face Transformers、pretty_midi。版本见各章的“环境”小节。

## 2. AI 模型与服务

| 名称 | 链接 | 许可 | 在片中的用途 |
|---|---|---|---|
| Qwen3-TTS-12Hz-1.7B-VoiceDesign（MLX 版 `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16`） | <https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign> | Apache-2.0 | 按文字描述设计奶蛙、爷爷、莲三个角色的声音 |
| Qwen3-TTS-12Hz-1.7B-Base（MLX 版 `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16`） | <https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base> | Apache-2.0 | 用设计好的声音逐句生成全部台词 |
| mlx-audio 0.5.4、MLX 0.32.2 | <https://github.com/Blaizzy/mlx-audio>、<https://github.com/ml-explore/mlx> | MIT | 在 Apple 芯片上运行 Qwen3-TTS |
| Whisper large-v3-turbo（MLX 版，mlx-whisper 0.4.3） | <https://huggingface.co/openai/whisper-large-v3-turbo> | MIT | 听写每条配音并与台词比对，挑选 take；片尾曲歌词逐字对时 |
| ACE-Step 1.5（DiT `acestep-v15-turbo`，LM `acestep-5Hz-lm-1.7B`，文本编码器 Qwen3-Embedding-0.6B） | <https://github.com/ACE-Step/ACE-Step-1.5> | MIT | 生成片尾曲《留灯》的演唱和原始伴奏 |
| audio-separator 0.47.0 | <https://github.com/nomadkaraoke/python-audio-separator> | MIT | 运行人声分离和去混响模型 |
| BS-Roformer Vocals Revive V2（unwa）、MelBand Roformer De-Reverb（anvuew） | 通过 audio-separator 下载 | 以各模型发布页为准 | 把片尾曲分成人声和伴奏，再去掉人声里的混响 |
| Smule Renaissance Small | <https://huggingface.co/smulelabs/Smule-Renaissance-Small> | MIT | 修复 AI 生成人声的音质 |
| LAION CLAP（`laion/larger_clap_general`） | <https://huggingface.co/laion/larger_clap_general> | Apache-2.0 | 用文字检索音效库，检查环境声里混进了什么 |
| GPT Image（OpenAI，经 ChatGPT 和 Codex CLI 使用） | <https://openai.com> | OpenAI 服务条款 | 场景贴图、背景天空板、参考图（只放进三维场景里使用）；片尾的“幕后照片”（片尾注明是 AI 生成的玩笑） |

## 3. Blender 付费素材库（只给链接，不分发）

| 名称 | 链接 | 许可 | 在片中的用途 |
|---|---|---|---|
| botaniq（polygoniq，配合 engon 插件） | <https://polygoniq.com/software/botaniq/> | 商业授权，不可再分发 | 第三幕山谷的树木、灌木、蕨类、草和岩石（例如垂柳、木贼、鹤望兰、金合欢、苔藓） |
| KitBash3D Spaceships | <https://kitbash3d.com/products/spaceships-legacy> | 商业授权，不可再分发 | G2 从云层里压下来的母舰（Spaceship C） |
| Cloudscapes V2（VDB 体积云库） | <https://superhivemarket.com/products/cloudscapes> | 商业授权，不可再分发 | 第三幕的全部体积云（积云、层云、积雨云、远处的云层） |
| Space Opera Textures（Fraser FX，含 FFX 飞船做旧节点） | <https://christopherfraser.gumroad.com/l/space-opera-textures> | 商业授权，不可再分发 | 第三幕里爷爷的降落艇和母舰材质上的边缘磨损与缝隙脏迹（节点组 FFX_EdgeDirt、FFX_CrevaceDirt） |

## 4. 免费素材与数据

| 名称 | 链接 | 许可 | 在片中的用途 |
|---|---|---|---|
| Poly Haven 扫描材质 | <https://polyhaven.com/textures> | CC0 | 第一幕：龟裂泥地（mud_cracked_dry_03、dry_mud_field_001）、村屋与小船（chinese_cedar_bark、brown_planks_08、rusty_corrugated_iron、clay_block_wall、clay_plaster、hessian_230、rough_linen、distressed_painted_planks、brown_mud_dry、rough_wood、sand_01、weathered_brown_planks、wood_planks_grey）；第三幕地形七个材质层（aerial_grass_rock、mossy_rock、rocky_terrain_02、cliff_side、coast_sand_rocks_02、brown_mud_rocks_01、gravelly_sand） |
| Poly Haven 模型 | <https://polyhaven.com/models> | CC0 | 第一幕开场的断栈桥（modular_wooden_pier）和 25 件村落道具（陶罐、木桶、竹凳、渔夫帽、油灯等） |
| Poly Haven HDRI Brown Photostudio 02 | <https://polyhaven.com/a/brown_photostudio_02> | CC0 | 片尾三维场景的环境光 |
| ambientCG Paper006 | <https://ambientcg.com/view?id=Paper006> | CC0 | 片尾照片与字卡的纸张质感 |
| ArcticDEM v4.1 镶嵌高程（2 m 子瓦片 16_59_2_2，32 m 瓦片 16_59） | <https://www.pgc.umn.edu/data/arcticdem/> | 公开数据，使用时须致谢（见第 8 节） | 第三幕“彼岸谷”的真实地形：法罗群岛 Saksun 山谷 |
| ESO 银河全景 eso0932a（ESO/S. Brunier） | <https://www.eso.org/public/images/eso0932a/> | CC BY 4.0 | 第二幕星空里的银河光带与尘埃带 |
| Solar System Scope 行星贴图（8k_jupiter、8k_saturn_ring_alpha） | <https://www.solarsystemscope.com/textures/> | CC BY 4.0 | 第三幕带环巨行星：云带细节与光环亮度剖面的来源 |

## 5. 音源、音效库与混响

| 名称 | 链接 | 许可 | 在片中的用途 |
|---|---|---|---|
| Sonatina Symphonic Orchestra（Mattias Westlund，SFZ 版） | <https://github.com/peastman/sso> | CC Sampling Plus 1.0 | 配乐里钢琴以外的全部乐器；片尾曲的对位弦乐 |
| Salamander Grand Piano（Alexander Holm，FreePats 的 SF2 版） | <https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html> | CC BY 3.0 | 配乐钢琴 |
| Final Cut Pro 音效库 | <https://www.apple.com/final-cut-pro/> | 随 Final Cut Pro 授权，可用于自己的作品，不可单独再分发 | 环境声床、撞击与低频冲击、爆炸、科幻与机械声（正片用了 62 个文件）；片尾的快门、放映机、扫过声与笑声；片尾曲下面的故事音层 |
| Fairlight Sound Library（Blackmagic Design） | <https://www.blackmagicdesign.com/support/family/davinci-resolve-and-fusion> | 随 DaVinci Resolve 免费下载，可用于自己的作品，不可单独再分发 | 拟音：脚步、玻璃、金属、布料、水滴、木头与绳子的吱呀（26 个文件） |
| Apple 冲激响应（Space Designer IR，随 Logic Pro / Final Cut Pro 附加内容安装） | <https://www.apple.com/logic-pro/> | Apple 软件许可，不可单独再分发 | 每个场景的房间混响；配乐的音乐厅（06.9s Opulent Ballroom）；片尾曲人声的空间 |

## 6. 字体（macOS 系统字体，不随仓库分发）

| 字体 | 用途 |
|---|---|
| 宋体-简 Songti SC | 中文字幕、日数卡、片名、片头文字 |
| Baskerville | 英文字幕、片名英文、片尾 |
| 兰亭黑-简 Lantinghei SC | 飞船智能“莲”的中文字幕 |
| Avenir Next | 飞船智能“莲”的英文字幕 |
| 翩翩体-简 HanziPen SC | 片尾照片上的手写注释 |
| American Typewriter | 片尾的打字机字卡 |
| Menlo、冬青黑体 Hiragino Sans GB | 驾驶舱屏幕、导航屏、记录器和接收器界面上的文字 |

这些字体随 macOS 授权，见 <https://support.apple.com/en-us/103203>。

## 7. 网络梗素材

| 名称 | 链接 | 说明 |
|---|---|---|
| “奶蛙大笑”原声 | 哔哩哔哩 @沐逍芸雪 纯享版 <https://www.bilibili.com/video/BV1J4pz6qEov> | 片尾彩蛋里的笑声。只给出处，不随仓库分发 |
| “奶蛙大笑”画面的一帧截图 | 同上 | 只作为片尾 AI 照片的姿势与表情参考，不随仓库分发 |

## 8. 署名与致谢（按各许可的要求）

- **ArcticDEM**：DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685. 数据集：Porter, C., et al. (2023). *ArcticDEM – Mosaics, Version 4.1*. Harvard Dataverse. <https://doi.org/10.7910/DVN/3VDC4W>
- **Milky Way panorama**：ESO/S. Brunier，CC BY 4.0。
- **Planet textures**：Solar System Scope，CC BY 4.0。
- **Salamander Grand Piano**：Alexander Holm，CC BY 3.0。
- **Sonatina Symphonic Orchestra**：Mattias Westlund，CC Sampling Plus 1.0。
- **Poly Haven、ambientCG**：CC0，无需署名，在此致谢。

## 9. 装过但成片没有用到的

下面这些在制作过程中安装或加载过，但最终画面和声音里没有用到，复现成片不需要它们：

- aquatiq（polygoniq）：工程里加载过它的雨和水雾资产，成片的雨、瀑布水雾和水面都是脚本生成的。
- FLIP Fluids、Pro Particles（Blender 插件）：本片的水面、瀑布和粒子没有用它们的模拟。
- Sonniss GDC 2026 游戏音效包：只用在耳机 3D 版里，成片母版是立体声版，没有用到。
- Apple HRTF（AVAudioEnvironmentNode）：只用于耳机 3D 版的双耳渲染，成片母版没有用到。
- Depth-Anything-V2：片尾没有用到。
