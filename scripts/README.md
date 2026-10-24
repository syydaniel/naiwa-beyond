# scripts：最终流程实际用到的脚本

这里是《奶蛙·彼岸》最终流程实际用到的全部脚本和小配置文件，共 388 个，按文档章节分文件夹。

## 目录规则

- 每个章节文件夹里保留原工程的相对路径。原工程的 `src/bay/look_v3.py` 在这里是 `06_light_render/src/bay/look_v3.py`。文档里写的都是原工程路径，前面加上章节文件夹就能找到。
- 角色建模与绑定脚本原本在另一个文件夹（模型工程），放在 `02_character/naiwa_model/` 下，保持它自己的 `src/rig_v2/`、`src/model/` 结构。
- `03_act1_act2/recovered/` 里是成片帧渲染时用的临时批处理和检查脚本；`03_act1_act2/src/arrival_9f.py` 是 9f 镜头成片帧所用的版本。
- 一个文件只放一份，放在讲它最多的那一章；其他章节引用它时写原工程路径。
- 文件名里的数字（例如 `compose_v13.py`、`make_sources_v5.py`）是工程内部的编号。脚本之间按这些名字互相调用，所以保留原名。

## 和原工程相比改了什么

代码本身没有改动，只做了下面两类处理：

1. **路径**：个人目录改写成 `~`（例如 `~/Movies/NAIWA_BEYOND`）。几个环境路径改成中性的名字：音频脚本用的 Python 环境写作 `~/venvs/audio`（装有 numpy、scipy、soundfile、pyloudnorm），配音用的环境写作 `~/venvs/tts`，角色建模的工作目录写作 `~/naiwa_model_work`，片尾抓帧用的 playwright 写作包名 `playwright-core`；两个工作文件夹名也换成了中性的名字（`work/handover_v3`、`previews/m1`）。Python 不会自动展开 `~`，使用前请改成你自己的绝对路径，或配合 `os.path.expanduser`。
2. **注释**：原脚本的注释里夹着制作日志（日期、对话、返工记录），已经整理成只说明“代码做什么、为什么这样设”。第三幕镜头规格 `05_act3_shots/src/bay/shots_v2.py` 里给分镜页看的画面说明文字（`look`、`move`）同样去掉了日期和对话记录，这些文字只印在分镜页上，不影响渲染。整理前后逐个文件做过比对：Python 文件去掉注释和文档字符串后的语法树完全相同，Shell、JavaScript 和 JSON 文件除注释和说明字段外完全相同。

## 能不能直接运行

大多数脚本依赖原工程的 `.blend` 文件、渲染帧、素材库和本地模型，这些都不在仓库里，所以不能直接运行。它们的用处是看清每一步怎么做、用了什么参数，再按需要改到你自己的工程里。各章文档里写了每个脚本的运行方式、参数和检查方法。

## 文件索引


### 00_tools/（[00 制作环境与工具链](../docs/00_制作环境与工具链.md)）

| 文件 | 用途 |
|---|---|
| [`src/tools/bmcp.py`](00_tools/src/tools/bmcp.py) | BlenderMCP 套接字桥：把脚本发送到运行中的 Blender 执行 |

### 01_story/（[01 故事与分镜](../docs/01_故事与分镜.md)）

| 文件 | 用途 |
|---|---|
| [`audio/v8/cut.json`](01_story/audio/v8/cut.json) | cut.py 生成的时间轴（帧）：每段的时间线起点、源入点和帧数 |
| [`audio/v8/cut.py`](01_story/audio/v8/cut.py) | 全片时间轴的唯一来源：拼出片头、两幕、第三幕镜头和黑场，提供 H / DUR / IN / at() 等给配乐、声音、字幕和达芬奇，并写出 cut.json |
| [`audio/v8/inserts.json`](01_story/audio/v8/inserts.json) | 片头与各段黑场的长度（秒） |
| [`audio/v8/recut_v3.json`](01_story/audio/v8/recut_v3.json) | 第三幕剪辑表：每个保留镜头的 [入点秒, 时长秒]、不进成片的镜头、整段渲染的镜头、6 帧渲染手柄、两句配音的位置 |
| [`src/bay/anim_qc.py`](01_story/src/bay/anim_qc.py) | 预演闪帧检查：找出亮度突跳的单帧并安排补渲，输出每个镜头的 4 帧小样 |
| [`src/bay/anim_runner.sh`](01_story/src/bay/anim_runner.sh) | 动态预演队列：每个镜头一个 Blender 进程，可续渲、失败重试，默认 PCT 40、8 采样、每 6 帧渲 1 帧 |
| [`src/bay/b30_storyboard.py`](01_story/src/bay/b30_storyboard.py) | 第三幕分镜静帧：在 Blender 山谷场景里为每个镜头渲染起幅和落幅（PCT 30、24 采样） |
| [`src/bay/full_cut.py`](01_story/src/bay/full_cut.py) | 全片粗剪拼接：第三幕预演帧运动插值到 24 fps、非山谷镜头用文字卡、镜头标签与配音字幕 |
| [`src/bay/highlights.py`](01_story/src/bay/highlights.py) | 动态预演总览图：每个镜头一张代表帧 |
| [`src/bay/night_pipeline.sh`](01_story/src/bay/night_pipeline.sh) | 预演流水线：等预演队列完成，补渲，生成粗剪声音，拼全片粗剪 |
| [`src/bay/sb_sheet2.py`](01_story/src/bay/sb_sheet2.py) | 把分镜静帧排成分镜页（每页 8 个镜头：起幅、落幅、说明，按 A 到 G 七段） |

### 02_character/（[02 角色建模与绑定](../docs/02_角色建模与绑定.md)）

| 文件 | 用途 |
|---|---|
| [`naiwa_model/src/model/b_final.py`](02_character/naiwa_model/src/model/b_final.py) | 外形验收图的多角度正交渲染与面部特写（可选） |
| [`naiwa_model/src/model/b_render.py`](02_character/naiwa_model/src/model/b_render.py) | 外形验收图用的摄影棚（灯光、地面、正交相机）与渲染函数（可选） |
| [`naiwa_model/src/model/compose.py`](02_character/naiwa_model/src/model/compose.py) | 把多角度渲染拼成角色转面设定图（可选） |
| [`naiwa_model/src/model/silcheck.py`](02_character/naiwa_model/src/model/silcheck.py) | 检查：SDF 模型正、侧轮廓与设定图轮廓的叠图和 IoU |
| [`naiwa_model/src/rig_v2/add_csmooth.py`](02_character/naiwa_model/src/rig_v2/add_csmooth.py) | 肩肘区域的 JointSmooth 关节平滑修改器与顶点组 |
| [`naiwa_model/src/rig_v2/b_build.py`](02_character/naiwa_model/src/rig_v2/b_build.py) | SDF 转 VDB 转网格、QuadriFlow 四边面重拓扑、颜色属性、基础材质、眼球、嘴与形态键、眼睑 |
| [`naiwa_model/src/rig_v2/b_build_B_wrap.py`](02_character/naiwa_model/src/rig_v2/b_build_B_wrap.py) | 在 Blender 里执行 b_build.py 的包装脚本（保护同名对象，集合命名为 Naiwa） |
| [`naiwa_model/src/rig_v2/b_rig.py`](02_character/naiwa_model/src/rig_v2/b_rig.py) | 建骨架、IK 控制器、眼骨与视线目标、眼睑眨眼驱动器、骨骼集合和父子关系 |
| [`naiwa_model/src/rig_v2/bmcp.py`](02_character/naiwa_model/src/rig_v2/bmcp.py) | BlenderMCP socket 小客户端：把脚本发给正在运行的 Blender 执行 |
| [`naiwa_model/src/rig_v2/compose_rig.py`](02_character/naiwa_model/src/rig_v2/compose_rig.py) | 把测试渲染和测试结果拼成绑定测试图 |
| [`naiwa_model/src/rig_v2/design_pose.py`](02_character/naiwa_model/src/rig_v2/design_pose.py) | 把手臂 IK 控制器下转 35 度，使 IK 默认姿势等于设计稿姿势 |
| [`naiwa_model/src/rig_v2/export_mesh.py`](02_character/naiwa_model/src/rig_v2/export_mesh.py) | 把 Naiwa_Body 的顶点、边、三角形、属性、权重和骨骼端点导出为 mesh_export.npz |
| [`naiwa_model/src/rig_v2/fix_rig.py`](02_character/naiwa_model/src/rig_v2/fix_rig.py) | 固定骨长的四肢 IK、肩部半旋转辅助骨、Rubber_Stretch 驱动器、写入权重、双四元数蒙皮、皮肤基础数值 |
| [`naiwa_model/src/rig_v2/make_rig.py`](02_character/naiwa_model/src/rig_v2/make_rig.py) | 由造型参数算出骨骼头尾位置，输出 rig.json 和 rig_geo.json |
| [`naiwa_model/src/rig_v2/naiwa_sdf.py`](02_character/naiwa_model/src/rig_v2/naiwa_sdf.py) | 奶蛙的有符号距离场造型（剖面表、超椭圆截面、眼、手臂、手、腿、脚），输出 sdf.npy、部件场和 sdf_meta.json |
| [`naiwa_model/src/rig_v2/relax.py`](02_character/naiwa_model/src/rig_v2/relax.py) | 解开 QuadriFlow 留下的翻折面：拉普拉斯与切向平滑加 SDF 投影，外形不变 |
| [`naiwa_model/src/rig_v2/render_poses.py`](02_character/naiwa_model/src/rig_v2/render_poses.py) | 后台渲染绑定测试姿势的正、侧、3/4 视图（可叠线框） |
| [`naiwa_model/src/rig_v2/repole.py`](02_character/naiwa_model/src/rig_v2/repole.py) | 重新对齐 hand_ik/leg_ik 并按角度误差复核 IK 极向角，打印静止漂移 |
| [`naiwa_model/src/rig_v2/rig_all.sh`](02_character/naiwa_model/src/rig_v2/rig_all.sh) | 绑定总流程：b_rig、export_mesh、weights、fix_rig、repole、design_pose |
| [`naiwa_model/src/rig_v2/selfx.py`](02_character/naiwa_model/src/rig_v2/selfx.py) | 检查：统计网格自穿插三角形对数 |
| [`naiwa_model/src/rig_v2/selfx_dump.py`](02_character/naiwa_model/src/rig_v2/selfx_dump.py) | 把自穿插三角形的顶点写入 selfx_verts.npy，供 relax.py 一起松弛 |
| [`naiwa_model/src/rig_v2/test_rig.py`](02_character/naiwa_model/src/rig_v2/test_rig.py) | 绑定姿势测试：骨长、拉伸、褶皱、截面、对称、自穿插，输出 rig_tests.json |
| [`naiwa_model/src/rig_v2/weights.py`](02_character/naiwa_model/src/rig_v2/weights.py) | 程序化蒙皮权重（肩部调和场、肩部辅助骨分配、手指胶囊、最多 4 个影响骨） |
| [`src/actor.py`](02_character/src/actor.py) | 第一、二幕的 Actor 表演工具：视线、扫视、头部跟随、眨眼、瞳孔、口型、手与手指 |
| [`src/b_grandpa.py`](02_character/src/b_grandpa.py) | 派生爷爷：第二份角色副本、老年肤色、沉眼睑与驼背、胡须、浮木拐杖 |
| [`src/b_import_naiwa.py`](02_character/src/b_import_naiwa.py) | 把 naiwa.blend 的角色追加进影片工程，集合 NAIWA，骨架放大 6 倍 |
| [`src/bay/arm_clear.py`](02_character/src/bay/arm_clear.py) | 摆完姿势后把手臂推出躯干（BVH 穿透检测，移动 IK 目标与肘极） |
| [`src/bay/pose_gallery.py`](02_character/src/bay/pose_gallery.py) | 检查：渲染每个程序化姿势的正、侧视图，看穿模 |
| [`src/bay/poses.py`](02_character/src/bay/poses.py) | 第三幕程序化姿势库：站、喝水、坐、注视、伸手、企鹅步行走与奔跑 |
| [`src/bay/rig_fix.py`](02_character/src/bay/rig_fix.py) | 第三幕渲染时的肩部辅助骨权重修正与加强的关节平滑 |
| [`src/bay/weight_viz.py`](02_character/src/bay/weight_viz.py) | 检查：用顶点颜色渲染肩部权重分布 |
| [`src/eye_reflect.py`](02_character/src/eye_reflect.py) | 在爷爷的眼睛材质里按真实反射方向取样发射画面，形成眼中倒影 |
| [`src/eye_reflect_render.py`](02_character/src/eye_reflect_render.py) | 从爷爷角膜位置渲染发射画面的 HDR 序列，供眼睛反射使用 |
| [`src/eyelight.py`](02_character/src/eyelight.py) | 每个场景一盏跟随当前相机、只照眼睛的眼神光 |
| [`src/lookdev_v2.py`](02_character/src/lookdev_v2.py) | 皮肤细节节点组 NW_SkinDetail、视差虹膜眼睛着色器、平行视线与眼球转动限制、EYES 集合 |
| [`src/tools/body_check.py`](02_character/src/tools/body_check.py) | 检查：渲染两个角色侧腹和 3/4 前方的身体视图 |
| [`src/tools/clipcheck.py`](02_character/src/tools/clipcheck.py) | 检查：角色互穿、手进躯干、道具进身体的深度 |
| [`src/tools/clipcheck2.py`](02_character/src/tools/clipcheck2.py) | 检查：手臂与手臂、道具与手之间的三角形重叠 |
| [`src/tools/clipcheck_cp.py`](02_character/src/tools/clipcheck_cp.py) | 驾驶舱镜头的穿插检查 |
| [`src/tools/gazecheck.py`](02_character/src/tools/gazecheck.py) | 检查：关键帧上每只眼的视线误差和眼睑值 |
| [`src/tools/insp_eyes.py`](02_character/src/tools/insp_eyes.py) | 检查：列出角色对象、父级、材质和眼睛、皮肤材质的数值 |

### 03_act1_act2/（[03 第一幕与第二幕](../docs/03_第一幕与第二幕.md)）

| 文件 | 用途 |
|---|---|
| [`frames/v4/A2/broll_s7.json`](03_act1_act2/frames/v4/A2/broll_s7.json) | 第 7 场空镜渲染列表 |
| [`frames/v4/A2/crash_s9.json`](03_act1_act2/frames/v4/A2/crash_s9.json) | 撞击与裂球镜头渲染列表 |
| [`frames/v4/A2/passage_s9.json`](03_act1_act2/frames/v4/A2/passage_s9.json) | 穿越段舱内镜头渲染列表 |
| [`frames/v4/A2/silence_s10.json`](03_act1_act2/frames/v4/A2/silence_s10.json) | 第 10 场镜头渲染列表 |
| [`frames/v4/A2/tunnel2/shots.json`](03_act1_act2/frames/v4/A2/tunnel2/shots.json) | 隧道四台相机的渲染列表 |
| [`frames/v5/A1_edit/edit.json`](03_act1_act2/frames/v5/A1_edit/edit.json) | 第一幕剪辑修改：S04 只用 701-746 帧，第 16 号镜头换成出发镜头（文件内含本机绝对路径） |
| [`frames/v5/A1_edit/shots.json`](03_act1_act2/frames/v5/A1_edit/shots.json) | 第一幕 Dust 场景的镜头表（每个镜头的场景帧范围与摄影机） |
| [`recovered/checks/dep_measure2.py`](03_act1_act2/recovered/checks/dep_measure2.py) | 出发镜头渲染前的穿插检查：身体与玻璃球网格逐帧求交，必须输出 bad frames 0 |
| [`recovered/checks/hand_pen2.py`](03_act1_act2/recovered/checks/hand_pen2.py) | 出发镜头的手指与躯干穿插检查 |
| [`recovered/render_wrappers/cp_all.sh`](03_act1_act2/recovered/render_wrappers/cp_all.sh) | 驾驶舱 7a、7b、7e 的渲染批处理 |
| [`recovered/render_wrappers/cp_re.sh`](03_act1_act2/recovered/render_wrappers/cp_re.sh) | 驾驶舱空镜 7x3、7x4 的渲染批处理 |
| [`recovered/render_wrappers/p10b.sh`](03_act1_act2/recovered/render_wrappers/p10b.sh) | 10b 黑洞背景板的光线追踪 |
| [`recovered/render_wrappers/patch_chain.sh`](03_act1_act2/recovered/render_wrappers/patch_chain.sh) | 逐帧窗口的并行生成与 EXR 转换 |
| [`recovered/render_wrappers/r10.sh`](03_act1_act2/recovered/render_wrappers/r10.sh) | 第 10 场 10c、10d、10e 的渲染 |
| [`recovered/render_wrappers/r10b.sh`](03_act1_act2/recovered/render_wrappers/r10b.sh) | 10b 船层渲染（48 采样） |
| [`recovered/render_wrappers/r6leave.sh`](03_act1_act2/recovered/render_wrappers/r6leave.sh) | 6a 离开家园的渲染 |
| [`recovered/render_wrappers/r8a_v3.sh`](03_act1_act2/recovered/render_wrappers/r8a_v3.sh) | 8a 船层渲染 |
| [`recovered/render_wrappers/r9cde.sh`](03_act1_act2/recovered/render_wrappers/r9cde.sh) | 穿越段舱内六台相机的渲染 |
| [`recovered/render_wrappers/r9f.sh`](03_act1_act2/recovered/render_wrappers/r9f.sh) | 9f 急停的渲染 |
| [`recovered/render_wrappers/r9gh.sh`](03_act1_act2/recovered/render_wrappers/r9gh.sh) | 9g、9h 撞击与裂球的渲染 |
| [`recovered/render_wrappers/ra1.sh`](03_act1_act2/recovered/render_wrappers/ra1.sh) | 第一幕镜头 18、21 的渲染批处理（32 采样，两个进程分帧） |
| [`recovered/render_wrappers/redo_noplanet.sh`](03_act1_act2/recovered/render_wrappers/redo_noplanet.sh) | 驾驶舱 7c、7x1、7x5 与 8a 背景板的渲染批处理 |
| [`recovered/render_wrappers/rtun2.sh`](03_act1_act2/recovered/render_wrappers/rtun2.sh) | 隧道四台相机的渲染 |
| [`recovered/render_wrappers/sky_chain.sh`](03_act1_act2/recovered/render_wrappers/sky_chain.sh) | 驾驶舱虫洞天空、远侧序列与逐帧窗口的生成顺序 |
| [`src/a12/a2_whiteout.py`](03_act1_act2/src/a12/a2_whiteout.py) | A2 最后 12 帧渐白 |
| [`src/a12/act1_v9_frames.py`](03_act1_act2/src/a12/act1_v9_frames.py) | 为第一幕每个镜头选定最终渲染帧目录（符号链接到 frames/v5/A1_edit），并写出 edit.json |
| [`src/a12/assemble_act2_v5.py`](03_act1_act2/src/a12/assemble_act2_v5.py) | 第二幕剪辑表（EDL，第 21-38 行）与第二幕粗剪；make_sources.py 从这里读取第二幕的帧序列 |
| [`src/a12/fix_act2_7d.py`](03_act1_act2/src/a12/fix_act2_7d.py) | 二维修复 7d 每第三帧的相机跳变 |
| [`src/a12/fix_act2_7d_blink.py`](03_act1_act2/src/a12/fix_act2_7d_blink.py) | 二维补出 7d 眨眼的中间帧 |
| [`src/a12/fix_p1_devil_pops.py`](03_act1_act2/src/a12/fix_p1_devil_pops.py) | 二维修正 P1 尘卷风的单帧亮度跳变 |
| [`src/a12/insert_traj.py`](03_act1_act2/src/a12/insert_traj.py) | 二维生成导航屏插入画面 |
| [`src/a12/render_a1.py`](03_act1_act2/src/a12/render_a1.py) | 在工作副本上先执行 PRE 脚本再调用 render_shots_act1.py |
| [`src/a12/render_act1_storm.sh`](03_act1_act2/src/a12/render_act1_storm.sh) | 第一幕主体镜头与出发镜头的渲染批处理（带风暴墙流动） |
| [`src/a12/render_depart.py`](03_act1_act2/src/a12/render_depart.py) | 渲染出发镜头 |
| [`src/a12/render_pro.py`](03_act1_act2/src/a12/render_pro.py) | 在工作副本上先执行 PRE 脚本再调用 render_prologue.py |
| [`src/a12/render_prologue_v2.sh`](03_act1_act2/src/a12/render_prologue_v2.sh) | 开场三镜的渲染批处理 |
| [`src/a12/render_shot.py`](03_act1_act2/src/a12/render_shot.py) | 第一、二幕单个镜头的渲染（场景、相机、帧范围、贴图替换） |
| [`src/a12/s_depart.py`](03_act1_act2/src/a12/s_depart.py) | PRE：出发镜头的步行、回望、双手捧球、玻璃球固定与相机摆位 |
| [`src/a12/s_lastpuddle.py`](03_act1_act2/src/a12/s_lastpuddle.py) | PRE：镜头 4 改为风沙掩埋最后的水洼 |
| [`src/a12/s_lastseed.py`](03_act1_act2/src/a12/s_lastseed.py) | PRE：莲蓬里最后一颗真实莲子、它的滑出与下落、镜头 8 与 12 的机位与补光 |
| [`src/a12/s_pro_detail.py`](03_act1_act2/src/a12/s_pro_detail.py) | PRE：开场云影、尘幕、尘卷风、门帘风、贴地吹沙、P1 体积范围 |
| [`src/a12/s_pro_sand2.py`](03_act1_act2/src/a12/s_pro_sand2.py) | PRE：开场沙尘第二遍（褐色尘卷风、尘幕对比、吹沙条纹） |
| [`src/a12/s_storm_flow.py`](03_act1_act2/src/a12/s_storm_flow.py) | PRE：用流动贴图让静止的风暴墙背景板翻滚流动 |
| [`src/a12/tex_pod_empty.py`](03_act1_act2/src/a12/tex_pod_empty.py) | 把莲蓬贴图里画着的莲子修补成空孔 |
| [`src/act1_declip.py`](03_act1_act2/src/act1_declip.py) | 莲秆与道具的 BVH 相交检测并自动滑开 |
| [`src/approach_8a.py`](03_act1_act2/src/approach_8a.py) | 8a 逼近虫洞：飞船、相机拉远、相机数据导出、背景板合成 |
| [`src/arrival_9f.py`](03_act1_act2/src/arrival_9f.py) | 9f 急停镜头的场景脚本（成片帧所用的版本） |
| [`src/b_cockpit.py`](03_act1_act2/src/b_cockpit.py) | 建驾驶舱场景 Cockpit 与合成 |
| [`src/b_common.py`](03_act1_act2/src/b_common.py) | 影片场景共用的小工具（材质与节点辅助函数），b_grandpa.py 依赖它 |
| [`src/b_dust.py`](03_act1_act2/src/b_dust.py) | 第一幕场景 Dust：太阳、龟裂地面、背景板卡片、枯莲、浮尘、最后的水洼、合成 |
| [`src/b_globe.py`](03_act1_act2/src/b_globe.py) | 9 cm 玻璃球：玻璃、水、莲子、嫩芽、内部光源 |
| [`src/b_home.py`](03_act1_act2/src/b_home.py) | 建世界 W_Home（驾驶舱世界从它复制） |
| [`src/b_launch.py`](03_act1_act2/src/b_launch.py) | 发射场：助推器、发动机、发射塔、火焰与烟 |
| [`src/b_tunnel.py`](03_act1_act2/src/b_tunnel.py) | 建隧道场景 Tunnel |
| [`src/bh_10b.py`](03_act1_act2/src/bh_10b.py) | 10b 卡冈图雅远景的飞船层与合成 |
| [`src/bh_seq.py`](03_act1_act2/src/bh_seq.py) | 并行生成黑洞或虫洞背景板序列（10b 使用） |
| [`src/bh_trace.py`](03_act1_act2/src/bh_trace.py) | 史瓦西黑洞零测地线追踪渲染器 |
| [`src/booster_bands.py`](03_act1_act2/src/booster_bands.py) | 助推器黑色环带画进材质，消除深度冲突闪烁 |
| [`src/broll_act1.py`](03_act1_act2/src/broll_act1.py) | 开场布景：干涸荷塘、小船、栈桥、夯土圆屋、布条、风铃 |
| [`src/broll_materials.py`](03_act1_act2/src/broll_materials.py) | 开场布景的 Poly Haven 扫描材质与几何风化 |
| [`src/broll_net_sim.py`](03_act1_act2/src/broll_net_sim.py) | 渔网布料模拟并冻结成网格 |
| [`src/broll_v2.py`](03_act1_act2/src/broll_v2.py) | 开场布景第二版：Poly Haven 扫描道具与 GPT 贴图材质 |
| [`src/cams_act1.py`](03_act1_act2/src/cams_act1.py) | 第一幕 22 个机位、背景板卡片、眼神光与剪辑标记 |
| [`src/cams_act2_s7.py`](03_act1_act2/src/cams_act2_s7.py) | 第 7 场五个主机位 |
| [`src/cams_act2_s7_broll.py`](03_act1_act2/src/cams_act2_s7_broll.py) | 第 7 场空镜机位 |
| [`src/chime_fix.py`](03_act1_act2/src/chime_fix.py) | 风铃的真实悬挂与摆动 |
| [`src/clipstart_fix.py`](03_act1_act2/src/clipstart_fix.py) | 按对焦距离设置每个机位的近裁剪 |
| [`src/cockpit_space.py`](03_act1_act2/src/cockpit_space.py) | 舷窗外的宇宙：虫洞天空、整体转向、虫洞光、反射探针、拖影 |
| [`src/cockpit_tunnel.py`](03_act1_act2/src/cockpit_tunnel.py) | 舱内穿越：光流世界、记忆条带、扫光、仪表震动、机位 |
| [`src/cockpit_v2.py`](03_act1_act2/src/cockpit_v2.py) | 驾驶舱第二版：控制台、舱壁、舷窗、屏幕、座椅、照片、黄铜卡扣、灯光 |
| [`src/dry_leaves_fix.py`](03_act1_act2/src/dry_leaves_fix.py) | 枯荷叶改为焦褐纸质叶并部分翻成杯形 |
| [`src/du_mud_scan.py`](03_act1_act2/src/du_mud_scan.py) | 第一幕地面换成 Poly Haven 龟裂泥扫描材质 |
| [`src/emblem_fix.py`](03_act1_act2/src/emblem_fix.py) | 船身莲花徽记收缩包裹到船体表面 |
| [`src/engine_glow.py`](03_act1_act2/src/engine_glow.py) | 所有飞船实例共用的引擎发光时间线 |
| [`src/eye_wormhole.py`](03_act1_act2/src/eye_wormhole.py) | 7d 角膜里的虫洞倒影 |
| [`src/far_seq.py`](03_act1_act2/src/far_seq.py) | 逐帧生成虫洞远侧的流动黑洞天空 |
| [`src/fix_ik_leak.py`](03_act1_act2/src/fix_ik_leak.py) | 修复后面幕次的关键帧外推到第一幕的动画泄漏 |
| [`src/fix_puddle.py`](03_act1_act2/src/fix_puddle.py) | 最后的水洼改为正在干涸的泥水洼材质 |
| [`src/flakes_real.py`](03_act1_act2/src/flakes_real.py) | 前景泥片使用与池底相同的扫描材质 |
| [`src/flakes_v2.py`](03_act1_act2/src/flakes_v2.py) | 前景卷曲泥片重建：不规则边缘、单侧翘起、不同厚度 |
| [`src/fx_act1.py`](03_act1_act2/src/fx_act1.py) | 发射特效：只照爷爷的闪光、胡须抖动、跳动的小石子、枯秆震动、冲击阵风 |
| [`src/globe_clear.py`](03_act1_act2/src/globe_clear.py) | 第二幕特写里把玻璃和水改成清透的透明加菲涅尔反射 |
| [`src/gn_dust.py`](03_act1_act2/src/gn_dust.py) | 只由场景时间驱动的几何节点尘粒与贴地沙痕，以及角色皮肤的灰尘值 |
| [`src/ground_flicker_fix.py`](03_act1_act2/src/ground_flicker_fix.py) | 地面凹凸随距离衰减、像素滤镜 2.0，消除掠射角闪烁 |
| [`src/groundfar_rebuild.py`](03_act1_act2/src/groundfar_rebuild.py) | 远地面改为渐变网格并在近地面下挖空，避免两层地面互相穿插 |
| [`src/handover_v2.py`](03_act1_act2/src/handover_v2.py) | 交接段第二版：逐指握持、旋前翻腕、首次运行存下原始关键帧 |
| [`src/handover_v2_orig.json`](03_act1_act2/src/handover_v2_orig.json) | handover_v2.py 存下的原始关键帧，重跑时用于还原 |
| [`src/handover_v3.py`](03_act1_act2/src/handover_v3.py) | 交接段第三版：可达的手腕位置、连续的肘部弧线、玻璃与手指的实测贴合 |
| [`src/handover_v3_clearance.py`](03_act1_act2/src/handover_v3_clearance.py) | 爷爷的手经过奶蛙指尖上方时抬起 1.5 cm |
| [`src/handover_v3_elbows.py`](03_act1_act2/src/handover_v3_elbows.py) | 交接段肘部极向优化 |
| [`src/handover_v3_poddrop.py`](03_act1_act2/src/handover_v3_poddrop.py) | 空莲蓬按实际地形重算下落与弹跳 |
| [`src/haze_act1.py`](03_act1_act2/src/haze_act1.py) | 合成只保留 Bloom，不使用雾通道 |
| [`src/home_planet.py`](03_act1_act2/src/home_planet.py) | 家园星球：地表、沙尘暴、夜面灯光、大气 |
| [`src/hut_fix.py`](03_act1_act2/src/hut_fix.py) | 圆屋门口：水平阵风、门扇避让、布帘与棚布布料、风铃与吊灯阻尼摆 |
| [`src/launch_lotus.py`](03_act1_act2/src/launch_lotus.py) | 把 LOTUS 号挂到助推器侧面 |
| [`src/launch_sim.py`](03_act1_act2/src/launch_sim.py) | 发射烟云的 Mantaflow 模拟设置（分辨率 128，带噪波） |
| [`src/leaves_seat.py`](03_act1_act2/src/leaves_seat.py) | 把枯荷叶压到地面上 |
| [`src/leaving_6a.py`](03_act1_act2/src/leaving_6a.py) | 6a 离开家园：场景、相机、飞船飞离 |
| [`src/lighting_act1.py`](03_act1_act2/src/lighting_act1.py) | 第一幕灯光：低角度太阳、环境强度、泥地粗糙度变化与云母闪点 |
| [`src/npy2exr.py`](03_act1_act2/src/npy2exr.py) | numpy 数组转 EXR |
| [`src/npy2exr_batch.py`](03_act1_act2/src/npy2exr_batch.py) | 批量把 numpy 数组转成 EXR 序列 |
| [`src/ph_models_fetch.py`](03_act1_act2/src/ph_models_fetch.py) | 用 curl 下载 Poly Haven 模型 |
| [`src/ph_real_materials.py`](03_act1_act2/src/ph_real_materials.py) | 村舍的 Poly Haven 扫描材质 |
| [`src/pier_v2.py`](03_act1_act2/src/pier_v2.py) | 栈桥分段组装、下沉与断裂 |
| [`src/plate22_clean.py`](03_act1_act2/src/plate22_clean.py) | 从 GPT 天空图里抹掉火箭，得到只有尾迹的背景板 |
| [`src/plates_8a.py`](03_act1_act2/src/plates_8a.py) | 按 8a 的相机逐帧追踪虫洞背景板 |
| [`src/pods_fix.py`](03_act1_act2/src/pods_fix.py) | 新的干莲蓬网格并安放到各自莲秆末端 |
| [`src/pond_mud_scan.py`](03_act1_act2/src/pond_mud_scan.py) | 池底换成龟裂泥扫描并做真实位移 |
| [`src/pond_real.py`](03_act1_act2/src/pond_real.py) | 真实栈桥扫描与鱼鳞搭接小船 |
| [`src/prologue_basin.py`](03_act1_act2/src/prologue_basin.py) | 开场 1.6 km 干涸湖床、塘田格局、枯莲林、村落与管线 |
| [`src/prologue_cams.py`](03_act1_act2/src/prologue_cams.py) | 开场三个机位、背景板与 P1 空气透视 |
| [`src/prologue_cloth.py`](03_act1_act2/src/prologue_cloth.py) | P3 门口布条的布料模拟 |
| [`src/prologue_scene.py`](03_act1_act2/src/prologue_scene.py) | 建开场场景 Prologue 并共享第一幕环境 |
| [`src/prologue_village.inc.py`](03_act1_act2/src/prologue_village.inc.py) | 开场西岸村落（由 prologue_basin.py 执行） |
| [`src/prologue_world.py`](03_act1_act2/src/prologue_world.py) | 开场自己的世界：P1 天光更亮 |
| [`src/render_extra.py`](03_act1_act2/src/render_extra.py) | 按 JSON 列表渲染当前场景的多台相机 |
| [`src/render_hooks.py`](03_act1_act2/src/render_hooks.py) | 渲染时每帧设置 Dust 场景的 EEVEE 体积范围 |
| [`src/render_parallel_cockpit.sh`](03_act1_act2/src/render_parallel_cockpit.sh) | 多进程渲染驾驶舱镜头 |
| [`src/render_prologue.py`](03_act1_act2/src/render_prologue.py) | 逐镜头渲染开场，只显示本镜背景板 |
| [`src/render_shots_act1.py`](03_act1_act2/src/render_shots_act1.py) | 按时间线标记逐镜头渲染第一幕，并控制每个镜头的可见性 |
| [`src/render_shots_cockpit.py`](03_act1_act2/src/render_shots_cockpit.py) | 按标记或 JSON 列表渲染驾驶舱镜头 |
| [`src/s05b_sky.py`](03_act1_act2/src/s05b_sky.py) | 天空镜头：反解长焦相机让三维火箭对上画里的尾迹，背景卡片与尾迹带 |
| [`src/ship_v3.py`](03_act1_act2/src/ship_v3.py) | 飞船 LOTUS 第三版（集合 SHIP2） |
| [`src/shots_act1.py`](03_act1_act2/src/shots_act1.py) | 第一幕基础表演、道具、升空关键帧、早期机位与焦点 |
| [`src/shots_act2_s10.py`](03_act1_act2/src/shots_act2_s10.py) | 第 10 场：寂静、金色盘光、伸手 |
| [`src/shots_act2_s7.py`](03_act1_act2/src/shots_act2_s7.py) | 第 7 场表演：看照片、抬头看虫洞、眨眼、把球放进卡扣 |
| [`src/shots_act2_s9gh.py`](03_act1_act2/src/shots_act2_s9gh.py) | 急停后玻璃球撞窗开裂、水珠漂浮、接住裂球 |
| [`src/sky_milkyway.py`](03_act1_act2/src/sky_milkyway.py) | 把 ESO 银河全景的弥散光带叠加到两张星图上 |
| [`src/stalks_seat.py`](03_act1_act2/src/stalks_seat.py) | 把每根莲秆根部插进地面 4 cm |
| [`src/stalks_v2.py`](03_act1_act2/src/stalks_v2.py) | 枯莲秆重新造型：折断、点头、直立三类 |
| [`src/stem_material.py`](03_act1_act2/src/stem_material.py) | 枯莲秆材质（灰褐干草管）并加粗 1.3 倍 |
| [`src/tex_derive.py`](03_act1_act2/src/tex_derive.py) | 从 GPT 颜色图推导高度、法线、粗糙度贴图 |
| [`src/tex_stars.py`](03_act1_act2/src/tex_stars.py) | 生成静态 HDR 星图（16384x8192） |
| [`src/tex_ui.py`](03_act1_act2/src/tex_ui.py) | 驾驶舱屏幕贴图 |
| [`src/tools/handover_check.py`](03_act1_act2/src/tools/handover_check.py) | 交接段逐帧碰撞审计 |
| [`src/tools/handover_geometry.py`](03_act1_act2/src/tools/handover_geometry.py) | 交接段用的求值网格、骨骼分组与 BVH 工具函数 |
| [`src/tunnel_impacts.py`](03_act1_act2/src/tunnel_impacts.py) | 撞击火星（几何节点解析计算）与闪光 |
| [`src/tunnel_v2.py`](03_act1_act2/src/tunnel_v2.py) | 虫洞隧道：星云管壁、内层薄纱、雾、尘埃、船体相机 |
| [`src/wh_patch_seq.py`](03_act1_act2/src/wh_patch_seq.py) | 逐帧重新追踪驾驶舱天空里喉部周围的窗口 |
| [`src/wh_sky_group.py`](03_act1_act2/src/wh_sky_group.py) | 着色器节点组：静态虫洞天空加逐帧窗口 |
| [`src/wh_trace.py`](03_act1_act2/src/wh_trace.py) | Ellis 虫洞零测地线追踪渲染器 |

### 04_act3_world/（[04 第三幕：世界搭建](../docs/04_第三幕_世界搭建.md)）

| 文件 | 用途 |
|---|---|
| [`assets/dem/saksun_2m.json`](04_act3_world/assets/dem/saksun_2m.json) | 2 m 高程窗口的来源 URL、中心经纬度、投影坐标与形状（dem_prep / b13 读取） |
| [`assets/dem/saksun_ctx_32m.json`](04_act3_world/assets/dem/saksun_ctx_32m.json) | 32 m 周边高程窗口的来源 URL 与地理信息（b13 读取） |
| [`assets/planet_tex/SOURCE.txt`](04_act3_world/assets/planet_tex/SOURCE.txt) | 巨行星贴图来源与 CC BY 4.0 署名要求 |
| [`src/bay/alien_flora.py`](04_act3_world/src/bay/alien_flora.py) | 外星植物源模型：螺旋植物、发光管状植物、飘浮种子 |
| [`src/bay/b00_new.py`](04_act3_world/src/bay/b00_new.py) | 新建 blend/a3_bay.blend：场景 BAY、Cycles Metal、1920x804、24 fps、AgX 与基本集合 |
| [`src/bay/b02_sky.py`](04_act3_world/src/bay/b02_sky.py) | 物理天空、三盏太阳灯、巨行星与光环实体及其灯光链接 |
| [`src/bay/b02b_giant.py`](04_act3_world/src/bay/b02b_giant.py) | 巨行星材质换成自定义贴图，光环、尘埃环、两颗卫星 |
| [`src/bay/b03_assets.py`](04_act3_world/src/bay/b03_assets.py) | 把角色（及地球仪、飞船）追加进第三幕文件 a3_bay.blend，清空动作与姿态 |
| [`src/bay/b05_place.py`](04_act3_world/src/bay/b05_place.py) | 为每个船集合建父级空物体 BAY_RIG_<集合> |
| [`src/bay/b11_dem_terrain.py`](04_act3_world/src/bay/b11_dem_terrain.py) | 从 valley_fields.npz 生成 2 m 主地形 BAY_Terrain、8 m 远景 BAY_TFar（无缝重叠）和水面 BAY_WSea |
| [`src/bay/b11b_attrs.py`](04_act3_world/src/bay/b11b_attrs.py) | 不重建网格，刷新地形顶点属性（例如 talus） |
| [`src/bay/b12_terrain_mat.py`](04_act3_world/src/bay/b12_terrain_mat.py) | 地形材质：七层 Poly Haven 扫描按坡度、曲率、湿度、倒石堆、高度混合，外星调色板与夜间生物光 |
| [`src/bay/b13_context.py`](04_act3_world/src/bay/b13_context.py) | 生成 32 m、32 km 的周边地形 BAY_TContext，海面扩到 80 km |
| [`src/bay/b14_atmos.py`](04_act3_world/src/bay/b14_atmos.py) | 70 km 的空气透视体积 BAY_Atmos |
| [`src/bay/b14b_mist.py`](04_act3_world/src/bay/b14b_mist.py) | 山谷辐射雾体积 BAY_Mist（强度由场景属性 bay_mist 控制，随风漂移） |
| [`src/bay/b15_clouds.py`](04_act3_world/src/bay/b15_clouds.py) | Cloudscapes V2 VDB 积云、层云、积雨云的布置、Mie 散射材质与随风漂移 |
| [`src/bay/b15b_sky_layers.py`](04_act3_world/src/bay/b15b_sky_layers.py) | 远处积云圈、高积云层、卷云层（冰云材质），高空风更快 |
| [`src/bay/b16_flora.py`](04_act3_world/src/bay/b16_flora.py) | botaniq 资产追加与 28 个植被散布层 |
| [`src/bay/b17_water.py`](04_act3_world/src/bay/b17_water.py) | 潟湖 / 海面水材质与湖床深度着色 |
| [`src/bay/b18_alien.py`](04_act3_world/src/bay/b18_alien.py) | 外星调色（相对 botaniq 原色）、螺旋与管状植物散布、飘浮种子粒子场 |
| [`src/bay/b20_staging.py`](04_act3_world/src/bay/b20_staging.py) | 故事地理 staging.json、clear 属性、三阶段荷塘湖床与水面 |
| [`src/bay/b21_lotus_pond.py`](04_act3_world/src/bay/b21_lotus_pond.py) | 按故事日生成荷塘种群集合（d005 到 y3） |
| [`src/bay/b25_ship_vis_cleanup.py`](04_act3_world/src/bay/b25_ship_vis_cleanup.py) | 删除船与角色上被关键帧化的可见性曲线和驱动 |
| [`src/bay/b26_streams.py`](04_act3_world/src/bay/b26_streams.py) | 河与溪的水带网格与流动水材质、跌水雾（瀑布切地形后需再运行一次） |
| [`src/bay/b27_stream_mask.py`](04_act3_world/src/bay/b27_stream_mask.py) | 在地形上写 stream 属性：植被避开流水、河床画成湿砾石 |
| [`src/bay/b28_waterfall.py`](04_act3_world/src/bay/b28_waterfall.py) | 提供瀑布岩石与水帘材质（BAY_FallRockMat、BAY_FallWaterMat），其对象被 v2 替换 |
| [`src/bay/b28_waterfall_v2.py`](04_act3_world/src/bay/b28_waterfall_v2.py) | 最终瀑布：22 m 自由落体、30 m 峡谷切地形、岩壁、四片水帘、水潭、泡沫、水雾、白水粒子 |
| [`src/bay/b29_interact.py`](04_act3_world/src/bay/b29_interact.py) | 角色与降落艇的交互空物体（植被弯曲用） |
| [`src/bay/b31_downwash.py`](04_act3_world/src/bay/b31_downwash.py) | 降落艇下洗粒子与水滴实例 BAY_DW_Drop（成片中只用到水滴实例：瀑布白水） |
| [`src/bay/b33_night_sky.py`](04_act3_world/src/bay/b33_night_sky.py) | 世界着色器里的星空（四层 Voronoi，随机色温，只在夜里） |
| [`src/bay/b34_motes.py`](04_act3_world/src/bay/b34_motes.py) | 跟随镜头相机的空气微尘粒子 BAY_Motes |
| [`src/bay/b36_winddust.py`](04_act3_world/src/bay/b36_winddust.py) | 贴地风沙粒子 BAY_WindDust |
| [`src/bay/b90_testviews.py`](04_act3_world/src/bay/b90_testviews.py) | 检查工具：按名字渲染固定测试视角（不保存文件） |
| [`src/bay/b91_masks.py`](04_act3_world/src/bay/b91_masks.py) | 检查工具：把地形材质遮罩显示成纯色（不保存文件） |
| [`src/bay/dem_fetch.py`](04_act3_world/src/bay/dem_fetch.py) | 按窗口分块下载 ArcticDEM v4.1 远程 GeoTIFF（curl Range 请求 + tifffile，只取覆盖窗口的瓦片） |
| [`src/bay/dem_fields.py`](04_act3_world/src/bay/dem_fields.py) | 派生场：河口原点、刻河道、多尺度曲率、湿度、倒石堆，切出 2 m 主区和 8 m 远景，输出 valley_fields.npz |
| [`src/bay/dem_prep.py`](04_act3_world/src/bay/dem_prep.py) | 高程清理：潟湖水面基准、去房屋、水体掩膜与合成水深、填洼与 D8 流量，输出 saksun_prep.npz 和检查图 |
| [`src/bay/emblem_mask.py`](04_act3_world/src/bay/emblem_mask.py) | 绘制莲号船徽 v2 遮罩贴图（emblem_v2.py 建节点时加载） |
| [`src/bay/emblem_mask3.py`](04_act3_world/src/bay/emblem_mask3.py) | 绘制成片用的莲号船徽 v3 遮罩贴图（勺形花瓣，与片中荷花一致） |
| [`src/bay/emblem_v2.py`](04_act3_world/src/bay/emblem_v2.py) | 把船徽作为漆插进船壳 Cycles 材质（侧向物体坐标投影、掉漆、只做凹凸） |
| [`src/bay/flora_lib.py`](04_act3_world/src/bay/flora_lib.py) | 几何节点散布工具：密度场、剔除、实例化、交互弯曲、每实例色相 / 明度抖动 |
| [`src/bay/horizon.py`](04_act3_world/src/bay/horizon.py) | 规划工具：沿真实地形计算候选机位的地平线仰角和低太阳掠过 / 落山时刻 |
| [`src/bay/lotus.py`](04_act3_world/src/bay/lotus.py) | 按真实莲花形态建模的叶、卷叶、叶柄、花、莲蓬、花丝源模型与材质 |
| [`src/bay/ph_fetch.py`](04_act3_world/src/bay/ph_fetch.py) | 从 Poly Haven API 下载 CC0 贴图并按 md5 校验（断点续传） |
| [`src/bay/planet_tex.py`](04_act3_world/src/bay/planet_tex.py) | 用 Solar System Scope 木星贴图的真实云湍流重排重染出自己的巨行星贴图和光环条 |
| [`src/bay/stream_paths.py`](04_act3_world/src/bay/stream_paths.py) | 沿 D8 网络追踪主河与荷塘旁的溪流，每 1 m 采样河床与宽度，输出 streams.json |
| [`src/bay/tod.py`](04_act3_world/src/bay/tod.py) | 时间与天体：太阳轨迹与色温、曝光补偿、巨行星天平动与自转、卫星公转、荷塘阶段与荷花故事日开关（b02 / b02b / b40 共用） |
| [`work/bay/botaniq_orig_hsv.json`](04_act3_world/work/bay/botaniq_orig_hsv.json) | botaniq 材质原始色相 / 饱和 / 明度（b18 的外星调色以它为基准） |
| [`work/bay/staging.json`](04_act3_world/work/bay/staging.json) | 故事地理：荷塘、两艘降落艇、营地、溪流拐点的位置与荷塘阶段（b21、b40、stage_lib 读取） |
| [`work/bay/streams.json`](04_act3_world/work/bay/streams.json) | 追踪出的河与溪（坐标、河床高、流量、坡度、宽度；b26、b27、b28 读取） |
| [`work/bay/terrain_extent.json`](04_act3_world/work/bay/terrain_extent.json) | 主地形与远景地形的范围（b13、b14b 读取） |
| [`work/bay/valley.json`](04_act3_world/work/bay/valley.json) | 河口原点行列、格距、水面椭球高（b13 读取） |

### 05_act3_shots/（[05 第三幕：镜头与表演](../docs/05_第三幕_镜头与表演.md)）

| 文件 | 用途 |
|---|---|
| [`src/a12/render_a2_reentry.py`](05_act3_shots/src/a12/render_a2_reentry.py) | A2：在主工程工作副本的驾驶舱场景里渲染再入大气的三段（等离子世界、闪烁窗光、晃动的水、抖动） |
| [`src/a12/render_f4_face.py`](05_act3_shots/src/a12/render_f4_face.py) | F4 第二部分：在工作副本的 Dust 场景里渲染爷爷收到花的特写（屏幕冷光、笑、抬头） |
| [`src/bay/a3_audio.py`](05_act3_shots/src/bay/a3_audio.py) | 第三幕粗剪声音，含按“镜头 + 镜头内秒数”放置的配音表（与成片一致） |
| [`src/bay/b35_contact_check.py`](05_act3_shots/src/bay/b35_contact_check.py) | 检查：第三幕每个镜头的脚与地面、手与身体、两人距离 |
| [`src/bay/b40_animatic.py`](05_act3_shots/src/bay/b40_animatic.py) | 第三幕动态预演（预览参数）与正式渲染共用的镜头渲染脚本，读 shots_v2.py |
| [`src/bay/b41_space_a1.py`](05_act3_shots/src/bay/b41_space_a1.py) | A1：轨道上巨行星与海洋卫星，莲号转向点火远去（独立场景，CPU 渲染） |
| [`src/bay/b41a_ship_lib.py`](05_act3_shots/src/bay/b41a_ship_lib.py) | 把山谷文件里的闭合莲号导出为 work/space/lotus_ship.blend（只读山谷文件） |
| [`src/bay/b43_seed_c2v2.py`](05_act3_shots/src/bay/b43_seed_c2v2.py) | C2：水下仰拍，带芽的发光种子沉入泥中（独立场景，CPU 渲染） |
| [`src/bay/clear_fix.py`](05_act3_shots/src/bay/clear_fix.py) | 运行时：按镜头在指定方位扇形内删除树木实例，让巨行星露出来 |
| [`src/bay/downwash_fix.py`](05_act3_shots/src/bay/downwash_fix.py) | 运行时：降落艇掠过水面时的下洗水雾体积（A4） |
| [`src/bay/fall_fix.py`](05_act3_shots/src/bay/fall_fix.py) | 运行时：瀑布水雾流动、下游雾变薄、只在陡处保留泡沫 |
| [`src/bay/hatchframe_fix.py`](05_act3_shots/src/bay/hatchframe_fix.py) | 运行时：开门降落艇的舱门框，以及停放降落艇 / 镜头通道 / 站立角色范围内不长高草 |
| [`src/bay/inserts.py`](05_act3_shots/src/bay/inserts.py) | F1 记录器界面与 F4 接收器界面的 2D 合成（F4 第二部分接 render_f4_face 的特写） |
| [`src/bay/lotus_exact.py`](05_act3_shots/src/bay/lotus_exact.py) | 运行时：首花的精确开花形态键（花瓣不穿插、不折痕） |
| [`src/bay/lotus_stalk_fix.py`](05_act3_shots/src/bay/lotus_stalk_fix.py) | 运行时：把花梗移到花 / 花苞 / 莲蓬正下方并对齐轴线 |
| [`src/bay/lotus_sway.py`](05_act3_shots/src/bay/lotus_sway.py) | 运行时：荷叶、花、莲蓬绕各自花梗根部随风摆动，浮叶起伏 |
| [`src/bay/nebula_fix.py`](05_act3_shots/src/bay/nebula_fix.py) | 运行时：星点放大、三片程序星云、世界着色器极光光幕 BAY_AuroraSky、夜空变暗 |
| [`src/bay/night_fix.py`](05_act3_shots/src/bay/night_fix.py) | 运行时：行星反照夜光、生物光加倍、夜间孢子、极光强度控制 |
| [`src/bay/poollip_fix.py`](05_act3_shots/src/bay/poollip_fix.py) | 运行时：瀑布水潭和荷塘的水岸几何（避免水面悬浮在地面上） |
| [`src/bay/rain_fix.py`](05_act3_shots/src/bay/rain_fix.py) | 运行时：跟随镜头下落的雨丝 BAY_RainLite |
| [`src/bay/scroll_leaf.py`](05_act3_shots/src/bay/scroll_leaf.py) | 运行时：D1 的荷花嫩叶卷（纺锤形卷叶、螺旋叶缘、露珠、叶柄） |
| [`src/bay/ship_fix.py`](05_act3_shots/src/bay/ship_fix.py) | 运行时：船徽只画在船壳侧面、换成 v3 标志并缩放定位，关闭气闸外溢灯 |
| [`src/bay/shots_edit.py`](05_act3_shots/src/bay/shots_edit.py) | 在渲染队列运行时安全修改 shots_v2.py：先在临时副本上替换并执行检查，再备份、原子替换 |
| [`src/bay/shots_v2.py`](05_act3_shots/src/bay/shots_v2.py) | 第三幕镜头规格表（48 个镜头规格，成片用 33 个）：画面、故事日与时刻、机位、焦距、人物、飞船、荷塘阶段 |
| [`src/bay/space_lib.py`](05_act3_shots/src/bay/space_lib.py) | 太空镜头共用构件：场景设置、星空、巨行星与光环、海洋卫星、太阳与行星反照光、追加莲号 |
| [`src/bay/stage_lib.py`](05_act3_shots/src/bay/stage_lib.py) | 摆放与取景库：地面高度、船停放 / 飞行、舱门坐标系、角色摆放与姿势、取景函数、对焦，并加载全部运行时补丁 |
| [`src/bay/v6_cpu_shots.sh`](05_act3_shots/src/bay/v6_cpu_shots.sh) | A1 的 CPU 渲染命令（100 %、32 spp、4 线程）与 A2 帧拷贝（文件中 F3、C2 两行不属于成片） |

### 06_light_render/（[06 灯光、渲染与质检](../docs/06_灯光渲染与质检.md)）

| 文件 | 用途 |
|---|---|
| [`src/bay/look_v3.py`](06_light_render/src/bay/look_v3.py) | 第三幕逐镜灯光：七种光照模式、按机位摆太阳与阴影搜索、地形透光（阴影链接）、角色轮廓光与补光、夜景环境光与月光、只加光的粒子材质、测光探针与曝光锁定、延时曝光曲线 |
| [`src/bay/render_profile.py`](06_light_render/src/bay/render_profile.py) | Cycles 基础渲染设置（Metal GPU、自适应采样、OIDN 降噪、光线树、反弹次数、光泽过滤），b40 启动时执行 |
| [`src/qc/act3_qc.py`](06_light_render/src/qc/act3_qc.py) | 第三幕渲染质检：硬/软暗点计数、时间抖动、换种子对比、开关粒子对比 |
| [`src/tools/flicker_check.py`](06_light_render/src/tools/flicker_check.py) | 运动补偿的闪烁度量（OpenCV） |
| [`src/tools/prerender_check.py`](06_light_render/src/tools/prerender_check.py) | 渲染前检查：身体最低点与地面、动画泄漏、悬空道具 |
| [`work/bay/look3/cal2_pick.txt`](06_light_render/work/bay/look3/cal2_pick.txt) | 延时标定的采样帧列表 |
| [`work/bay/look3/final_test.sh`](06_light_render/work/bay/look3/final_test.sh) | 队列前的全质量单帧测试（64 spp，种子 0 / 7，开关粒子，act3_qc） |
| [`work/bay/look3/lapse_cal2.py`](06_light_render/work/bay/look3/lapse_cal2.py) | 由标定帧计算 lapse_curve.json（目标亮度插值 + 3 点平滑） |
| [`work/bay/look3/lapse_cal2.sh`](06_light_render/work/bay/look3/lapse_cal2.sh) | 延时镜头曝光标定渲染（25 %、8 spp，每帧另存 -2 至 +6 EV） |
| [`work/bay/look3/lapse_curve.json`](06_light_render/work/bay/look3/lapse_curve.json) | 延时镜头 C3、E1、G1 的逐时曝光偏移曲线（故事小时 -> EV） |
| [`work/bay/look3/ld1_pick.txt`](06_light_render/work/bay/look3/ld1_pick.txt) | 每镜 lookdev 代表帧（测光帧）列表 |
| [`work/bay/look3/run_ld.sh`](06_light_render/work/bay/look3/run_ld.sh) | lookdev 渲染（50 %、16 spp、代表帧、粒子开，测光写 expo.json） |
| [`work/bay/look3/run_ld_singles.sh`](06_light_render/work/bay/look3/run_ld_singles.sh) | 每个镜头单独一个进程的 lookdev |
| [`work/bay/look3/run_ld_var.sh`](06_light_render/work/bay/look3/run_ld_var.sh) | 单镜灯光变体 lookdev（LOOK3_PATCH 合并参数，独立曝光文件） |
| [`work/bay/look3/sheet_cmp.py`](06_light_render/work/bay/look3/sheet_cmp.py) | lookdev 对比表（时间线源片与 lookdev 帧并排） |
| [`work/bay/r64/expo_final.json`](06_light_render/work/bay/r64/expo_final.json) | 25 个静态镜头锁定的曝光 EV（含测光帧、测光探针、模式、太阳方向） |
| [`work/bay/r64/queue_v3.sh`](06_light_render/work/bay/r64/queue_v3.sh) | 第三幕最终渲染队列：逐行读 queue_v3.txt，100 %、64 spp、曝光锁定，三次重试，逐镜可选 QC |
| [`work/bay/r64/queue_v3.txt`](06_light_render/work/bay/r64/queue_v3.txt) | 队列文件原件：镜头、帧范围、SPEC_PATCH、RUN 行（同一镜头出现多次时以最后一次为准） |

### 07_voice/（[07 配音](../docs/07_配音.md)）

| 文件 | 用途 |
|---|---|
| [`vo/choice.json`](07_voice/vo/choice.json) | 每句台词选用的配音 take、时长与语音识别核对结果（文件内含本机绝对路径） |
| [`vo/design.py`](07_voice/vo/design.py) | 用 Qwen3-TTS VoiceDesign 按文字描述设计奶蛙、爷爷、莲三个声音 |
| [`vo/envelopes.json`](07_voice/vo/envelopes.json) | Actor.lipsync 读取的每句台词逐帧响度包络（24 fps） |
| [`vo/lines.py`](07_voice/vo/lines.py) | 全片台词表：14 句台词的编号、说话人与中文原文（成片用其中 12 句，L02、L03 各出现两次） |
| [`vo/tts.py`](07_voice/vo/tts.py) | 用设计好的声音逐句克隆配音，每句多条 take，用 Whisper 识别读音后自动挑选，写入 choice.json |
| [`vo/voices/grandpa.txt`](07_voice/vo/voices/grandpa.txt) | 爷爷参考录音的文字（克隆时作 ref_text） |
| [`vo/voices/lian.txt`](07_voice/vo/voices/lian.txt) | 莲参考录音的文字（克隆时作 ref_text） |
| [`vo/voices/naiwa.txt`](07_voice/vo/voices/naiwa.txt) | 奶蛙参考录音的文字（克隆时作 ref_text） |

### 08_music/（[08 配乐与片尾曲](../docs/08_配乐与片尾曲.md)）

| 文件 | 用途 |
|---|---|
| [`music/ace_run.py`](08_music/music/ace_run.py) | 按 JSON 任务调用 ACE-Step 1.5 生成音乐，并保存每条的完整参数（含 audio code） |
| [`music/v8/clash.py`](08_music/music/v8/clash.py) | 检查：配乐中同时响 0.45 s 以上的小二度、大七度、小九度 |
| [`music/v8/compose_v13.py`](08_music/music/v8/compose_v13.py) | 用 Python 写全片配乐（主题、和声、配器、钉在剪辑点上的速度图、底层五度）→ 每声部 MIDI + notes.json + score.json |
| [`music/v8/lay_song.py`](08_music/music/v8/lay_song.py) | 把一条歌曲音频放进配乐 vocal 分组（s25 的 MX_vocal）；成片中这段在 8077 帧之后被 make_s26.py 清空替换 |
| [`music/v8/lyric/align_lyrics.py`](08_music/music/v8/lyric/align_lyrics.py) | mlx-whisper 逐字时间，把每句歌词对到歌曲时间上 |
| [`music/v8/lyric/jobs12.json`](08_music/music/v8/lyric/jobs12.json) | ACE-Step 生成任务：turbo DiT + 5Hz LM 1.7B，种子 3101/3202/3303/3404，成片用 3303（take 432df34a） |
| [`music/v8/lyric/jobs21_orig_turbo20.json`](08_music/music/v8/lyric/jobs21_orig_turbo20.json) | 用 432df34a 的 audio code 重新解码（无 LM，种子 3303，turbo 实际 8 步）→ a212c421，片尾曲后续处理的输入 |
| [`music/v8/lyric/lyrics_v12.txt`](08_music/music/v8/lyric/lyrics_v12.txt) | 片尾曲《留灯》歌词（与生成时所用完全相同） |
| [`music/v8/lyric/takes12/432df34a-699c-7105-1466-c21abec101e3.params.json`](08_music/music/v8/lyric/takes12/432df34a-699c-7105-1466-c21abec101e3.params.json) | take 432df34a 的完整生成参数和 750 个 audio code |
| [`music/v8/mix_score.py`](08_music/music/v8/mix_score.py) | 配乐的乐队座位、Apple 音乐厅脉冲响应混响、指挥式电平 ride、七个分组分轨 |
| [`music/v8/mix_score_bin.py`](08_music/music/v8/mix_score_bin.py) | 配乐的耳机 3D 版（HRTF 座位与旋转）；成片导出未用，run_s25.sh 会运行 |
| [`music/v8/render_score.py`](08_music/music/v8/render_score.py) | 把每个声部渲染成 48 kHz 干声：钢琴用 FluidSynth + Salamander SF2，其余用 Sonatina 采样 |
| [`music/v8/run_s25.sh`](08_music/music/v8/run_s25.sh) | 一键流程：写谱、渲染、厅混音、两项检查、耳机版、声音设计 3D 层、全片混音 s25 |
| [`music/v8/song2/tools/separate.py`](08_music/music/v8/song2/tools/separate.py) | audio-separator 的 Roformer 模型：分出伴奏 revive2_other 与去混响干声 revive2_dereverb_noreverb |
| [`music/v8/song3/arrange.py`](08_music/music/v8/song3/arrange.py) | 由拍点和歌词时间算出片尾曲曲式 arr/plan.json（它同时渲染的新伴奏成片未用） |
| [`music/v8/song3/arrange3.py`](08_music/music/v8/song3/arrange3.py) | 按原伴奏的和声写对位弦乐（铺底、低音、大提琴回应、高音旋律、竖琴、拨弦、定音鼓、钢片琴）并用 SSO 渲染 |
| [`music/v8/song3/clash_check.py`](08_music/music/v8/song3/clash_check.py) | 检查：唱到的每一帧在伴奏里有没有相差半音的音 |
| [`music/v8/song3/harm_check.py`](08_music/music/v8/song3/harm_check.py) | 检查：新伴奏与原伴奏每半小节的色度一致程度 |
| [`music/v8/song3/master_mix.py`](08_music/music/v8/song3/master_mix.py) | 片尾曲混音公用函数（读写、响度、滤波、pedalboard、Apple 脉冲响应发送）；其他脚本只执行它前半部分的函数定义 |
| [`music/v8/song3/master_mix3.py`](08_music/music/v8/song3/master_mix3.py) | 片尾曲混音：修复后人声 + 原伴奏 + 对位弦乐，-14 LUFS（BED=orig_counter VOCAL=smule） |
| [`music/v8/song3/master_mix4.py`](08_music/music/v8/song3/master_mix4.py) | 片尾曲 8D 耳机版（成片未用）；voices_song.py 与 story_layer.py 以它的输出长度为参照，照原样运行需要先跑它 |
| [`music/v8/song3/smule_run.py`](08_music/music/v8/song3/smule_run.py) | Smule Renaissance Small 人声修复（CPU，30 s 分块，1 s 交叉淡化） |
| [`music/v8/song3/story_layer.py`](08_music/music/v8/song3/story_layer.py) | 歌曲下的故事音层（风、雨滴、种子落水、发光和弦、火柴、蟋蟀与蛙）→ mix6，即成片所用片尾曲 |
| [`music/v8/song3/voices_song.py`](08_music/music/v8/song3/voices_song.py) | 在歌手换气处加入 5 句片中台词（回忆处理，比音乐低 8 dB）→ mix5 |
| [`music/v8/sso.py`](08_music/music/v8/sso.py) | 工程自写的 SFZ 采样播放器（Sonatina Symphonic Orchestra），配乐和片尾曲对位弦乐共用 |
| [`src/qc/music_seams.py`](08_music/src/qc/music_seams.py) | 检查：每个剪辑点前后 0.6 s 音乐的响度、和声、明亮度跳变 |

### 09_sound_mix/（[09 音效与空间声混音](../docs/09_音效与空间声混音.md)）

| 文件 | 用途 |
|---|---|
| [`audio/v8/clap_tool.py`](09_sound_mix/audio/v8/clap_tool.py) | LAION CLAP（larger_clap_general）封装：音频与文字向量、按描述打分 |
| [`audio/v8/design_v10.py`](09_sound_mix/audio/v8/design_v10.py) | 附录（成片母版未使用）：耳机 3D 层，给对象加仰角、3D 方位与旋转路径 |
| [`audio/v8/design_v11.py`](09_sound_mix/audio/v8/design_v11.py) | 附录（成片母版未使用）：耳机 3D 层的雷声、雨滴、阵风与对白定位 |
| [`audio/v8/design_v9.py`](09_sound_mix/audio/v8/design_v9.py) | 成片立体声音效设计：房间表、三幕全部声音事件、转折点、对白处理，输出 pre_v9t 的 DX/FX/AMB 预混与 cues.json |
| [`audio/v8/eng.py`](09_sound_mix/audio/v8/eng.py) | 声音对象引擎：立体声恒功率声像、移动声源与多普勒、Apple 冲激响应房间（B 格式解码）、5.1 与耳机 3D 渲染（附录）、响度与声像测量 |
| [`audio/v8/intelligibility.py`](09_sound_mix/audio/v8/intelligibility.py) | 检查工具：台词可懂度（Whisper 转写与台词比对，语音频带余量） |
| [`audio/v8/levels.py`](09_sound_mix/audio/v8/levels.py) | 检查工具：按段落列出各预混分轨（可加配乐）的 RMS、峰值与左右相关 |
| [`audio/v8/lib_index.py`](09_sound_mix/audio/v8/lib_index.py) | 音效库 CLAP 向量索引：建立、追加与文字检索 |
| [`audio/v8/make_s26.py`](09_sound_mix/audio/v8/make_s26.py) | 第 8077 帧收尾并接入片尾曲、片尾音效与笑声，写出成片使用的 out/s26 十条立体声分轨与母版 |
| [`audio/v8/mix_v8.py`](09_sound_mix/audio/v8/mix_v8.py) | 终混：对白闪避、电平骑行、-1 dBFS 前瞻限幅、整片 -16 LUFS，写出 out/s25 的分轨、乐器组与母版 |
| [`audio/v8/pre_v9t/cues.json`](09_sound_mix/audio/v8/pre_v9t/cues.json) | 声音设计输出的提示点列表，其中 DX 一栏是 14 次说话的开口时间，字幕按它定时 |
| [`audio/v8/q1.py`](09_sound_mix/audio/v8/q1.py) | 按需求清单批量做文字检索，列出每条需求的前 7 个候选素材 |
| [`audio/v8/q_amb.txt`](09_sound_mix/audio/v8/q_amb.txt) | 环境声检索需求清单（22 条英文描述与时长过滤） |
| [`audio/v8/q_fx.txt`](09_sound_mix/audio/v8/q_fx.txt) | 音效检索需求清单（48 条英文描述与时长过滤） |
| [`audio/v8/snd.py`](09_sound_mix/audio/v8/snd.py) | 音效库按文件名读取与缓存、多次录音分段、起音检测、变速、电平工具、压缩器、前瞻限幅器 |
| [`audio/v8/spat/spat.swift`](09_sound_mix/audio/v8/spat/spat.swift) | 附录（成片母版未使用）：Apple HRTF（AVAudioEnvironmentNode HRTFHQ）离线双耳渲染器源码 |
| [`audio/v8/tagbeds.py`](09_sound_mix/audio/v8/tagbeds.py) | 环境声床成分检查：三个时间窗与 19 个声音标签比对，剔除混有鸟、车、人声等的录音 |

### 10_resolve/（[10 达芬奇：剪辑、降噪、字幕与导出](../docs/10_达芬奇剪辑与导出.md)）

| 文件 | 用途 |
|---|---|
| [`resolve/deflicker_v2/deflicker_E2.comp`](10_resolve/resolve/deflicker_v2/deflicker_E2.comp) | 成片时间线上 E2 实际导入的去闪烁 Fusion 合成，示例（需去掉绝对路径和缓存路径） |
| [`resolve/nr_v1/nr_G10.comp`](10_resolve/resolve/nr_v1/nr_G10.comp) | 成片时间线上 G10 实际导入的降噪链 Fusion 合成，示例（需去掉绝对路径和缓存路径） |
| [`resolve/preview_lifts.json`](10_resolve/resolve/preview_lifts.json) | build_timeline.py 加载时必须读取的提亮表（第一、二幕没有条目，成片不产生 CDL） |
| [`resolve/src_v1/manifest.json`](10_resolve/resolve/src_v1/manifest.json) | 达芬奇源文件清单：每个源文件的帧数、渲染范围和手柄长度（文件内含本机绝对路径） |
| [`resolve/titles_v3t/bilingual.srt`](10_resolve/resolve/titles_v3t/bilingual.srt) | 成片 14 句台词的中英双语字幕 |
| [`resolve/titles_v3t/en.srt`](10_resolve/resolve/titles_v3t/en.srt) | 成片 14 句台词的英文字幕 |
| [`resolve/titles_v3t/manifest.json`](10_resolve/resolve/titles_v3t/manifest.json) | 最终字幕轨的片段清单：每段的种类、文字、英文、时间线起点帧和帧数（文件内含本机绝对路径） |
| [`resolve/titles_v3t/zh.srt`](10_resolve/resolve/titles_v3t/zh.srt) | 成片 14 句台词的中文字幕 |
| [`src/resolve/audio_s25.py`](10_resolve/src/resolve/audio_s25.py) | 把 s26 分轨放到达芬奇时间线 1 到 10 轨与第 15 轨（与第 10 章共用） |
| [`src/resolve/build_timeline.py`](10_resolve/src/resolve/build_timeline.py) | 达芬奇时间线的基础函数（片段摆放、30 帧手柄、镜头抖动段落），被 v2 / v3 / v4 调用 |
| [`src/resolve/build_timeline_v2.py`](10_resolve/src/resolve/build_timeline_v2.py) | 按 cut.json 摆放片段、黑场、片头，以及加叠化 / 淡入 / 淡出的 step_transitions() |
| [`src/resolve/build_timeline_v3.py`](10_resolve/src/resolve/build_timeline_v3.py) | 第三幕按 cut.json 摆放、转场表（DISSOLVES / FADE_IN / FADE_OUT）、源文件替换 swap_act3() 和检查 v3_check() |
| [`src/resolve/build_timeline_v4.py`](10_resolve/src/resolve/build_timeline_v4.py) | 最终时间线 NAIWA_BEYOND_finecut_v4 的构建入口，src_for() 规定源文件版本（v6 优先，其次 v5） |
| [`src/resolve/dctl/naiwa_look_act1.dctl`](10_resolve/src/resolve/dctl/naiwa_look_act1.dctl) | 第一幕色组 ACT1 dry world 的 Post-Clip look DCTL（成片在用） |
| [`src/resolve/dctl/naiwa_look_space.dctl`](10_resolve/src/resolve/dctl/naiwa_look_space.dctl) | 第二幕色组 SPACE and cockpit 的 Post-Clip look DCTL（成片在用） |
| [`src/resolve/deflicker_v2.py`](10_resolve/src/resolve/deflicker_v2.py) | ResolveFX Deflicker 的 Fusion 合成（导出 .comp 再导入设为当前合成） |
| [`src/resolve/make_dust.py`](10_resolve/src/resolve/make_dust.py) | 开场尘埃层 dust_plate_v1.mov（确定性 numpy 渲染，3840x1608，432 帧，ProRes 422 HQ） |
| [`src/resolve/make_sources.py`](10_resolve/src/resolve/make_sources.py) | 按剪辑表把第一幕、第二幕（和镜头）编码成带首尾 30 帧冻结手柄的 ProRes 4444 源文件，并检查帧数 |
| [`src/resolve/make_sources_v5.py`](10_resolve/src/resolve/make_sources_v5.py) | 把第三幕 64 采样渲染帧编码成源文件：保持源帧编号，渲染范围外的帧用最近的渲染帧填充 |
| [`src/resolve/make_titles.py`](10_resolve/src/resolve/make_titles.py) | 字幕排版函数、字体、颜色与英文译文表（被 make_titles_v2.py 沿用） |
| [`src/resolve/make_titles_v2.py`](10_resolve/src/resolve/make_titles_v2.py) | 生成双语字幕、日数字幕、日数卡、片名等透明片段，时间取自 cut.py 和声音提示点 |
| [`src/resolve/make_titles_v3.py`](10_resolve/src/resolve/make_titles_v3.py) | 最终字幕的入口：选用 pre_v9t 的提示点，写到 resolve/titles_v3t，并把日数字幕限制在本镜头内 |
| [`src/resolve/nr_v1.py`](10_resolve/src/resolve/nr_v1.py) | 10 个树叶 / 云镜头的时域降噪链 Deflicker1 → NR1 → Sharp1 → Deflicker2 |
| [`src/resolve/opening_fusion.py`](10_resolve/src/resolve/opening_fusion.py) | 片头：在达芬奇 Fusion 里搭建署名、题记和尘光（文件内含作者署名） |

### 11_credits/（[11 片尾字幕与片尾动画](../docs/11_片尾字幕与片尾动画.md)）

| 文件 | 用途 |
|---|---|
| [`codex/jobs/bts1.json`](11_credits/codex/jobs/bts1.json) | Codex 图像任务：化妆、午睡、绿幕、落水 NG、特技替身、杀青 6 张 |
| [`codex/jobs/bts2.json`](11_credits/codex/jobs/bts2.json) | Codex 图像任务：海报拍摄、录音棚、摄影棚全景、奶蛙当导演、柠檬替身、道具工坊 6 张 |
| [`codex/jobs/bts3.json`](11_credits/codex/jobs/bts3.json) | Codex 图像任务：核心梗捧腹大笑 4 张（含彩蛋照片 bts13_laugh_ng） |
| [`codex/jobs/bts4.json`](11_credits/codex/jobs/bts4.json) | Codex 图像任务：按影片顺序对应真实制作细节的幕后照 15 张 |
| [`codex/jobs/bts5.json`](11_credits/codex/jobs/bts5.json) | Codex 图像任务：bts13 的 3 个定格下一帧笑姿 |
| [`codex/jobs/bts6.json`](11_credits/codex/jobs/bts6.json) | Codex 图像任务：色彩丰富的片场场景 16 张 |
| [`codex/jobs/bts7.json`](11_credits/codex/jobs/bts7.json) | Codex 图像任务：用奶蛙重现网络梗图 12 张（无文字） |
| [`codex/jobs/cast1.json`](11_credits/codex/jobs/cast1.json) | Codex 图像任务：演员表定妆照 7 张（奶蛙、爷爷、莲号、柠檬、橡胶玩具、荠菜、空导演椅） |
| [`codex/jobs/mosaic1.json`](11_credits/codex/jobs/mosaic1.json) | Codex 图像任务：拼图目标图（深暖棕背景上的奶蛙捧腹大笑全身像） |
| [`codex/jobs/mosaic2.json`](11_credits/codex/jobs/mosaic2.json) | Codex 图像任务：拼图目标图的 3 个定格下一帧笑姿 |
| [`codex/run_batch.py`](11_credits/codex/run_batch.py) | 批量调用 Codex CLI 内置图像工具，按任务 JSON 生成幕后照片 |
| [`music/v8/lyric/align7/432df34a.json`](11_credits/music/v8/lyric/align7/432df34a.json) | 每句歌词的起止时间（arrange.py 的曲式、片尾字幕的歌词时间） |
| [`src/credits_live/capture2.mjs`](11_credits/src/credits_live/capture2.mjs) | Playwright 驱动无头 Chrome 打开场景页，逐帧调用 renderFrame 写出 PNG |
| [`src/credits_live/credits_full.py`](11_credits/src/credits_live/credits_full.py) | 整段片尾拼接（场景、黑场、彩蛋、拼图），画居中歌词与致谢，输出 4106 帧 PNG |
| [`src/credits_live/full_audio.py`](11_credits/src/credits_live/full_audio.py) | 片尾声音：片尾曲、与相机同步的快门、放映机、笑声、众人笑，输出歌/音效/笑声三条分轨 |
| [`src/credits_live/full_cfg.json`](11_credits/src/credits_live/full_cfg.json) | 片尾主体配置：演员表与幕后照片及手写备注、两条胶片、字卡文字、各段时间与胶片速度 |
| [`src/credits_live/mosaic.py`](11_credits/src/credits_live/mosaic.py) | 照片拼图：建素材库（幕后照片 + 影片帧）、Lab 2x2 特征、目标图对齐加宽、5 格内不重复求解 |
| [`src/credits_live/mosaic_anim.py`](11_credits/src/credits_live/mosaic_anim.py) | 拼图动画：从笑场照片对数拉远、远处染目标色、随笑声起音从嘴边波浪翻牌换姿势 |
| [`src/credits_live/strip_blur.py`](11_credits/src/credits_live/strip_blur.py) | 胶片段 72 fps 子帧按 1:2:1 加权合成 24 fps 帧（短快门运动模糊） |
| [`src/credits_live/tag_cfg.json`](11_credits/src/credits_live/tag_cfg.json) | 彩蛋配置：笑场照片、4 个定格笑姿、换姿时刻与笑声逐帧响度包络 |
| [`src/credits_live/web/bts3.html`](11_credits/src/credits_live/web/bts3.html) | 片尾 three.js 场景：晾绳拍立得、吊牌、打字索引卡、背光胶片、彩蛋照片，renderFrame(i) 按帧出图 |
| [`src/resolve/credits_wall.py`](11_credits/src/resolve/credits_wall.py) | 只用其中的 LYR 中英歌词表（credits_full.py 读取源码求值） |
