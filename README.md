# 奶蛙·彼岸

<!-- series:head 由 syydaniel/skills 生成，请到那边改 -->
<picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/syydaniel/syydaniel/main/assets/banner/naiwa-beyond-dark.svg"><img src="https://raw.githubusercontent.com/syydaniel/syydaniel/main/assets/banner/naiwa-beyond-light.svg" width="100%" alt="奶蛙·彼岸：8 分 27 秒的 3D 动画短片"></picture>
<!-- /series:head -->

一部 8 分 27 秒的 3D 动画短片。奶蛙是一只黄色的小青蛙，它住的地方池塘都快干了，爷爷把最后一颗莲子交给它，送它坐飞船去找新的池塘。

[![《奶蛙·彼岸》片名镜头](images/stills/332_act3_title.jpg)](https://www.bilibili.com/video/BV15cn664EJQ/)

[在 B 站可以看](https://www.bilibili.com/video/BV15cn664EJQ/)。故事和分镜是我写的，每一版也都是我自己看，哪里不对再改。建模、动画、渲染、剪辑、配音和配乐，都是我让 Claude Code 在我自己的 Mac 上做的，它写脚本，再去操作 Blender 和达芬奇。

制作过程记在下面的文档里，软件、参数和检查的办法都有，写得很细。只想看个热闹的话，打开[制作图解](https://syydaniel.github.io/naiwa-beyond/)，里面有整部片子的时间线，点哪个镜头就能看到哪个镜头的画面、台词和参数。

图片我只让 AI 画过贴图、天空和参考图，还有片尾那几张开玩笑的「幕后照片」，片尾注明了是生成的。正片里会动的画面都是 Blender 渲染的，片尾动画用的是 three.js。

## 成片规格

| 项目 | 规格 |
|---|---|
| 时长 | 8 分 27 秒，正片 5 分 36 秒，片尾 2 分 51 秒 |
| 画面 | 1920×804，2.39:1，每秒 24 帧 |
| 母版 | ProRes 422 HQ，声音 48 kHz / 24 bit，-16 LUFS |
| 渲染 | 第一、二幕用 Blender EEVEE，第三幕用 Cycles |
| 机器 | 一台 MacBook Pro，M3 Max，128 GB 内存 |
| 软件 | Blender 5.2.2、DaVinci Resolve Studio 21.1、FFmpeg、Python，本地模型见 [ASSETS.md](ASSETS.md) |

## 整体流程

先写剧本，定好每个镜头几秒。然后画面和声音分开做：画面在 Blender 里搭场景、做动作、渲染，声音这边做配音、配乐和音效。最后都放进达芬奇，按同一张时间表对齐。

```mermaid
flowchart TD
    A["故事、剧本与分镜<br/>shots_v2.py"] --> T["剪辑时间表 cut.json<br/>每个镜头从几秒到几秒"]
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

所有剪辑点只写在一个文件里（`audio/v8/cut.py` 生成的 `cut.json`）。配乐、音效、配音位置、字幕和达芬奇时间线都读它，改一次剪辑，各部分会跟着变。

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

直接跑起来的不多。Blender 工程有 140 GB，渲染帧、音视频、模型和付费素材也都没有放上来，这里只有脚本和文档。拿来看每一步怎么做的，再把用得上的那段搬到自己的工程里，会比较合适。

这几块比较容易单独拿走：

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
