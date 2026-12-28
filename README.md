# AI Image PPT Workflow

一个可复用的 AI 生成图片版 PPT 工作流 Skill：**参考目标 PPT 的构图、排版、配色、字体与美工风格，结合提纲和本地素材，逐页生成整页图片，再逐页质检返工并组装成 PPTX。**

适合答辩、周报、竞赛路演、课程汇报和项目展示。核心路线是：

> 先出提纲 → 备齐素材 → 找参考风格 → AI 逐页生图 → 逐页返工修改 → 组装交付

## 为什么值得使用

- 不只是“一句提示词做 PPT”，而是可检查、可返工、可追踪版本的完整流程。
- 将参考图风格与页面内容分离，既保留视觉参考，又避免把原 PPT 的文字和标志抄进来。
- 用页面清单管理标题、数据、素材、参考图、讲稿和最终图片。
- 内置联系表与组装脚本，减少重复劳动。
- 不绑定特定专业，替换提纲和素材即可复用。

## 成品形态与边界

本工作流生成的是**整页图片版 PPT**。每一页在 PowerPoint 中是一张高清图片，优点是版式稳定、视觉自由度高；缺点是正文、图表和形状不能直接作为独立对象编辑。

如果需要原生可编辑文本框和图表，请使用原生 PPTX 生成工作流，而不是本 Skill。

## 仓库结构

```text
ai-image-ppt-workflow/
├── SKILL.md                         # AI执行入口与完整工作流
├── references/
│   ├── prompt-playbook.md           # 提示词、返工与沟通模板
│   └── quality-checklist.md         # 三轮质检与交付清单
├── assets/
│   ├── project_brief.example.md     # 需求收集模板
│   └── page_manifest.example.json   # 逐页清单模板
└── scripts/
    ├── make_contact_sheet.py        # 参考图/素材联系表
    └── assemble_deck.py             # 图片 → PPTX + HTML + 总览图
```

## 安装 Skill

### 方式一：直接下载

点击 GitHub 页面 **Code → Download ZIP**，解压后得到完整 Skill。

### 方式二：克隆仓库

```bash
git clone https://github.com/nihaochua/ai-image-ppt-workflow.git
```

### 安装到 WorkBuddy 用户级 Skills

把整个 `ai-image-ppt-workflow` 文件夹复制到：

- Windows：`%USERPROFILE%\.workbuddy\skills\ai-image-ppt-workflow`
- macOS / Linux：`~/.workbuddy/skills/ai-image-ppt-workflow`

重新开启会话后，可直接说：

> 使用 ai-image-ppt-workflow，根据我的提纲、素材和参考PPT，逐页生成图片版PPT。

## 快速开始

### 1. 准备目录

```text
my-ppt-project/
├── 02_图片素材/       # 个人实拍、截图、图表、示意图
└── 03_参考PPT/        # 参考PPT截图或导出的页面图片
```

### 2. 给 AI 的统一指令

```text
使用 ai-image-ppt-workflow 制作一套图片版PPT。

场景：[开题答辩 / 周报 / 竞赛路演 / 课程汇报]
受众：[老师 / 评委 / 课题组 / 同学]
页数：[例如18页]
汇报时长：[例如5分钟]
章节：[例如背景、方法、结果、总结]
核心内容：[粘贴主题、已有文档路径或内容摘要]
图片素材目录：[填写绝对路径]
参考PPT截图目录：[填写绝对路径]
复刻强度：[整体风格借鉴 / 逐页高保真复刻]
输出目录：[填写绝对路径]

先检查信息缺口并生成逐页提纲；确认提纲后，分析参考图风格并为每页匹配版式。
然后调用生图模型逐页生成整页图片，保留候选版本，逐页审核文字、数字和版式。
对问题页调用生图模型整页重绘或定点返工，最后交付逐页PNG、PPTX、HTML预览和总览图。
不要编造数据，不要保留参考图的原始文字、logo、二维码或水印。
```

### 3. 逐页返工

尽量给出可执行的页码和区域意见：

```text
P01：删除左上角赛事标志；中央真实照片改成蓝色科技风示意图，与背景融合。
P06：导航只能保留五个标签；表格数字以提纲为准，整页重新生成。
P11：参考图的左侧图表、右侧表格、底部三卡片布局保持不变，只替换内容。
P17：保留系统截图的完整比例，不要裁切或让生图模型改写截图内文字。
```

## 脚本使用

依赖 Python 3.10+。

```bash
python -m pip install Pillow python-pptx
```

生成参考图联系表：

```bash
python scripts/make_contact_sheet.py \
  --input "/absolute/path/03_参考PPT" \
  --output "/absolute/path/reference_contact_sheet.jpg" \
  --cols 3 --width 480
```

把最终页面组装为 PPTX、HTML 和总览图：

```bash
python scripts/assemble_deck.py \
  --input "/absolute/path/final_pages" \
  --output "/absolute/path/delivery" \
  --manifest "/absolute/path/page_manifest.json" \
  --name "my_presentation"
```

最终图片建议使用 `P01.png`、`P02.png`……命名，保持相同画幅。脚本默认输出 1920×1080 PNG、16:9 PPTX、自包含 HTML 和总览 JPG；页面清单中的 `notes` 会写入演讲者备注。

## 推荐实践

1. **先做2至3页样张**确认风格，再批量生成。
2. **每批3至4页**就检查一次，避免共性错误扩散。
3. **数字单独核对**，不要只看整体美观。
4. **参考图按版式分工**，数据页、封面、目录、架构页使用不同参考页。
5. **保留所有返工版本**，用页面清单记录最终版本，避免误交付旧图。
6. **真实截图必要时本地嵌入**，防止生图模型篡改界面文字。
7. **公开分享前脱敏**，删除姓名、患者信息、账号、未公开数据和内部路径。

## 免责声明

请确保有权使用上传的文档、图片和参考材料。参考风格不等于复制受保护内容；不要移除或冒用他人署名，不要在公开展示中泄露敏感信息。AI 生成的文字、数据和事实必须人工复核。

## License

MIT License，详见 [LICENSE](LICENSE)。
