# 《奶蛙·彼岸》制作全流程

**NAIWA · BEYOND: how the film was made**

![《奶蛙·彼岸》片名镜头](images/stills/332_act3_title.jpg)

《奶蛙·彼岸》是一部 8 分 27 秒的 3D 动画短片。场景、动画、渲染、剪辑、配音、配乐和片尾曲，都是我让 AI 编程助手在自己的 Mac 上调用本地软件和模型，一步一步做出来的；故事、分镜和每一处修改由我决定。

这个仓库公开整部片子从剧本到成片母版的制作方法：每一步的输入、用到的工具和脚本、具体参数、输出，以及怎么检查。

**观看成片**：[哔哩哔哩 BV15cn664EJQ](https://www.bilibili.com/video/BV15cn664EJQ/)

**可视化网页**：[《奶蛙·彼岸》制作图解](https://syydaniel.github.io/naiwa-beyond/)。可交互的全片时间线（点任意镜头看画面、时间码、台词、光照和渲染参数）、12 章制作流程图、第三幕每个镜头的渲染耗时、声音分轨与响度。下载仓库后直接用浏览器打开 `index.html` 也能看。

---

## 故事

> “莲花亮了，我们就来找你。”

池塘一个接一个干了，沙暴在地平线上越压越近。爷爷把一颗莲子放进奶蛙的掌心，送它上了飞船。它要飞过星海、穿过黑洞，去找一个有水的地方，让这颗种子开花。

可是，飞得这么远，它还回得去吗？爷爷说的“我们”，真的会来吗？

所谓彼岸，也许不是很远的地方，而是有人替你守着一盏灯。

## 成片规格

| 项目 | 规格 |
|---|---|
| 时长 | 8 分 27 秒，12183 帧：正片 5 分 36.5 秒（8077 帧），片尾 2 分 51 秒（4106 帧） |
| 画幅 | 1920×804，2.39:1 宽银幕 |
| 帧率 | 24 fps |
| 母版 | Apple ProRes 422 HQ，10 bit 4:2:2，Rec.709；声音 PCM 24 bit，48 kHz，立体声 |
| 响度 | 整片 -16 LUFS，真峰值 -1.0 dBTP |
| 渲染 | 第一、二幕：Blender EEVEE。第三幕：Blender Cycles，每像素 64 次采样（几个大特写 192 到 256 次），28 个山谷镜头共 4066 帧 |
| 硬件 | 一台 MacBook Pro：Apple M3 Max（16 核 CPU、40 核 GPU），128 GB 内存 |
| 软件 | Blender 5.2.2、DaVinci Resolve Studio 21.1、FFmpeg、Python；本地模型 Qwen3-TTS、ACE-Step 1.5、Whisper 等，见 [ASSETS.md](ASSETS.md) |

## 这部片子是怎么做的

- **我**：写故事、定分镜、看每一版画面和声音，决定每一处修改。
- **AI 编程助手 Claude Code**：在我的 Mac 上写 Python 脚本并运行。它通过 MCP 直接操作 Blender（建模、绑定、搭场景、摆镜头、渲染）和 DaVinci Resolve（搭时间线、合成、降噪、字幕、导出），用 Python 和 ffmpeg 处理声音和视频，用本地模型做配音、配乐、人声分离和检查。
- **图像模型 GPT Image**（经 ChatGPT 和 Codex CLI 使用）：生成贴图、背景天空板和参考图，只放进三维场景里使用；片尾的“幕后照片”也是它生成的，片尾注明了是 AI 生成的玩笑。

所有步骤都写成了脚本，所以每一步都能重跑、能检查。这也是这个仓库能把方法完整公开的原因。

## 整体流程

```mermaid
flowchart TD
    A["故事、剧本与分镜<br/>shots_v2.py"] --> T["剪辑时间表 cut.json<br/>全片唯一的时间来源"]
    A --> B["角色建模与绑定<br/>SDF 造型、网格、骨骼"]
    B --> C1["第一、二幕<br/>Blender EEVEE"]
    B --> W["第三幕世界<br/>ArcticDEM 真实地形"]
    W --> S3["第三幕镜头与表演<br/>b40_animatic.py"]
    S3 --> R["灯光与渲染<br/>Cycles 64 采样、曝光锁定、质检"]
    C1 --> SRC["ProRes 片源<br/>首尾各 30 帧缓冲"]
    R --> SRC
    T --> V["配音<br/>Qwen3-TTS"]
    T --> M["配乐<br/>Python 写谱、采样音源渲染"]
    T --> FX["音效设计与空间化"]
    SONG["片尾曲《留灯》<br/>ACE-Step 1.5"] --> MIX
    V --> MIX["混音<br/>-16 LUFS"]
    M --> MIX
    FX --> MIX
    SONG --> CR["片尾动画<br/>three.js 逐帧抓取"]
    SRC --> DV["达芬奇时间线<br/>字幕、去闪烁、时间降噪"]
    MIX --> DV
    CR --> DV
    DV --> OUT["母版<br/>ProRes 422 HQ，1920×804，24 fps"]
```

一个关键做法：所有剪辑点只写在一处（`audio/v8/cut.py` 生成的 `cut.json`）。配乐、音效、配音位置、字幕和达芬奇时间线都读这一个文件，所以改一次剪辑，各部分同时跟着变。

## 文档目录

按制作顺序阅读：

| 章节 | 内容 |
|---|---|
| [00 制作环境与工具链](docs/00_制作环境与工具链.md) | 硬件、软件版本、AI 怎样通过 MCP 操作 Blender 和达芬奇、全片约定与检查规则 |
| [01 故事与分镜](docs/01_故事与分镜.md) | 故事与母题、全部台词、整部片 12183 帧的镜头表与时间码、分镜与预演、剪辑表怎样驱动所有部门 |
| [02 角色建模与绑定](docs/02_角色建模与绑定.md) | 奶蛙和爷爷：SDF 造型、QuadriFlow 四边面网格、50 根骨骼的绑定与权重、皮肤与眼睛材质、表演工具 |
| [03 第一幕与第二幕](docs/03_第一幕与第二幕.md) | 干涸的故乡、交接莲子、发射、驾驶舱、虫洞、黑洞：场景搭建、表演、EEVEE 渲染、两条片源的组装 |
| [04 第三幕：世界搭建](docs/04_第三幕_世界搭建.md) | 用 ArcticDEM 真实地形搭“彼岸谷”：地形材质、天空与巨行星、云、水与瀑布、植被、荷花 |
| [05 第三幕：镜头与表演](docs/05_第三幕_镜头与表演.md) | 镜头规格表、渲染脚本 b40_animatic.py、程序化表演与口型、33 个镜头逐一说明 |
| [06 灯光、渲染与质检](docs/06_灯光渲染与质检.md) | 七种光照模式、曝光锁定、Cycles 设置与渲染队列、每个镜头的参数与耗时、质检方法 |
| [07 配音](docs/07_配音.md) | 用文字设计三个角色的声音、逐句生成、用 Whisper 听写挑选、口型数据 |
| [08 配乐与片尾曲](docs/08_配乐与片尾曲.md) | 用 Python 写谱、采样音源渲染、音乐厅混音；片尾曲《留灯》的生成、分离、修复、编曲与混音 |
| [09 音效与空间声混音](docs/09_音效与空间声混音.md) | 用 CLAP 检索音效库、声音事件设计、空间化引擎、混音到 -16 LUFS、交给达芬奇 |
| [10 达芬奇：剪辑、降噪、字幕与导出](docs/10_达芬奇剪辑与导出.md) | 片源与字幕、用脚本搭时间线、去闪烁与时间降噪、调色、导出母版与 1080p |
| [11 片尾字幕与片尾动画](docs/11_片尾字幕与片尾动画.md) | three.js 照片墙与胶片条、逐帧抓取、照片拼图、片尾文字与声音 |

第三方软件、模型、素材和数据的来源与许可见 [ASSETS.md](ASSETS.md)。

## 截图

| | |
|---|---|
| ![第一幕：交接莲子](images/stills/044_act1_handover.jpg) | ![第二幕：眼中的虫洞](images/stills/092_act2_eye.jpg) |
| 第一幕：沙暴前，爷爷把最后一颗莲子交给奶蛙 | 第二幕：眼睛里映着虫洞 |
| ![第二幕：黑洞](images/stills/134_act2_black_hole.jpg) | ![第三幕：彼岸谷](images/stills/172_act3_valley_giant.jpg) |
| 第二幕：黑洞旁的寂静 | 第三幕：彼岸谷与带环巨行星 |
| ![第三幕：瀑布](images/stills/188_act3_waterfall.jpg) | ![第三幕：首花](images/stills/241_act3_lotus_bloom.jpg) |
| 第三幕：峡谷里的瀑布 | 第三幕：第 318 天，第一朵花开 |
| ![第三幕：极光](images/stills/266_act3_aurora.jpg) | ![第三幕：重逢](images/stills/322_act3_reunion.jpg) |
| 第三幕：极光之夜 | 第三幕：第 1311 天，重逢 |

正片联系表（每 6 秒一帧）：

![正片联系表](images/contact_sheet_story.jpg)

## 仓库结构

```
naiwa-beyond/
├── README.md
├── index.html         可视化网页：制作图解（数据来自各章表格）
├── ASSETS.md          第三方软件、模型、素材、数据：链接、许可、在片中的用途
├── docs/              按制作顺序的 12 章文档
├── scripts/           最终流程实际用到的脚本，按章节分文件夹
│   ├── 00_tools/          Blender 桥接客户端
│   ├── 01_story/          剪辑时间表、分镜与预演工具
│   ├── 02_character/      角色建模、绑定、材质、表演工具与检查
│   ├── 03_act1_act2/      第一、二幕的场景、表演、渲染与组装
│   ├── 04_act3_world/     第三幕世界搭建
│   ├── 05_act3_shots/     第三幕镜头规格、渲染脚本与运行时修正
│   ├── 06_light_render/   灯光、曝光、渲染队列、质检
│   ├── 07_voice/          配音
│   ├── 08_music/          配乐与片尾曲
│   ├── 09_sound_mix/      音效设计、空间化引擎、混音
│   ├── 10_resolve/        达芬奇片源、字幕、时间线与导出
│   └── 11_credits/        片尾场景、抓帧、拼图、合成与声音
├── images/            成片截图、联系表，以及网页用的每个片段缩略图（images/shots/）
├── LICENSE            代码：MIT
└── LICENSE-docs.md    文档：CC BY 4.0；截图：保留所有权利
```

每个章节文件夹里保留原工程的相对路径。例如原工程的 `src/bay/look_v3.py` 在仓库里是 `scripts/06_light_render/src/bay/look_v3.py`。文档里提到脚本时写的都是原工程路径，前面加上章节文件夹就能找到。脚本里的个人目录已经改写成 `~`，详见 [scripts/README.md](scripts/README.md)。

## 能复现什么

仓库只有脚本和文档。Blender 工程（约 140 GB）、渲染帧、音视频文件、模型权重和付费素材都不在这里，所以大多数脚本不能直接一键重跑。它们的用处是：看清每一步具体怎么做、用了什么参数，再把需要的部分改到你自己的工程里。

比较容易单独拿去用的部分：

- 剪辑时间表 `cut.py`：一份时间表同时驱动配乐、音效、字幕和剪辑（[第 1 章](docs/01_故事与分镜.md)）。
- 用 SDF 造型、再转成四边面网格的角色建模流程（[第 2 章](docs/02_角色建模与绑定.md)）。
- 从 ArcticDEM 下载真实地形并做成 Blender 场景（[第 4 章](docs/04_第三幕_世界搭建.md)）。
- 按机位摆太阳、先测光再锁定曝光的灯光方法，以及渲染队列（[第 6 章](docs/06_灯光渲染与质检.md)）。
- 用 Python 写谱、用免费采样音源渲染管弦乐（[第 8 章](docs/08_配乐与片尾曲.md)）。
- 声音对象引擎：声像、移动声源、真实冲激响应房间、响度控制（[第 9 章](docs/09_音效与空间声混音.md)）。
- 用脚本控制 DaVinci Resolve 搭时间线、加时间降噪（[第 10 章](docs/10_达芬奇剪辑与导出.md)）。

## 许可

- 代码（`scripts/`）：[MIT](LICENSE)
- 文档（`README.md`、`ASSETS.md`、`docs/`）：[CC BY 4.0](LICENSE-docs.md)
- 截图（`images/`）：© 2026 syydaniel，保留所有权利
- 第三方素材与工具：遵循各自的许可，见 [ASSETS.md](ASSETS.md)

## 致谢

配乐音源 Sonatina Symphonic Orchestra（Mattias Westlund）与 Salamander Grand Piano（Alexander Holm）；Poly Haven 与 ambientCG 的 CC0 素材；ArcticDEM 地形数据（Polar Geospatial Center）；ESO/S. Brunier 的银河全景；Solar System Scope 的行星贴图；片尾彩蛋的“奶蛙大笑”原声来自哔哩哔哩 @沐逍芸雪 纯享版。完整的署名见 [ASSETS.md](ASSETS.md)。
