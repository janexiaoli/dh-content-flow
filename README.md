# dh-content-flow

**把"数字人口播"做成一条可复现的流水线：选题打分 → 口播稿 lint → 分镜 HTML → 成片核验 → 数据复盘。**

不露脸、不录屏，靠"口播稿 + 图文分镜"稳定出片。一个 `SKILL.md` 给 AI 读，一个 `flow.py` 给命令行用，其余全是可改的 Markdown。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-black.svg)](https://docs.claude.com/en/docs/claude-code/skills)

---

## 为什么需要它

单条视频可以靠灵感，**系列视频只能靠流程**。做到第 5 期以后，真正拖垮你的不是创意，是这些事：

- 选题全凭感觉，爆了不知道为什么爆，哑了也不知道为什么哑
- 稿子写出来像 AI 写的，TTS 一读更假
- 每期风格都差一点，观众记不住你是谁
- 改一版就改乱，交付时说不清到底动了哪儿

这套东西把上面四件事变成四个可检查的闸门。**判断留给人，重复劳动交给脚本。**

---

## 它是什么 / 不是什么

| 是 | 不是 |
|---|---|
| 一份给 AI Agent 读的流程说明书 | 全自动出片机 |
| 一套带"过不去的检查项"的六阶段流程 | 通用视频剪辑器 |
| 一个能改的模板（路径/色值/阈值集中在一处） | 批量抓取与自动发布工具 |

---

## 六个阶段

| 阶段 | 产出 | 核心闸门 |
|---|---|---|
| 1 对标拆解 | 亮点清单 + 结构骨架 + 可借鉴角度 | 单条只读，不互动，遇风控即停 |
| 2 选题打分 | 2–3 个结构不同的角度 + 拍/改/弃 | 双标尺：外部对标 + 自身基线 |
| 3 口播稿 | 可直接进 TTS 的稿子 | lint 全 PASS 才放行 |
| 4 分镜 HTML | 逐页 HTML + 每页 PNG | 风格锁三查（色/版式/节奏） |
| 5 成片 | 成片 + 抽帧核验记录 | 只改点名段落；人像不柔化 |
| 6 数据复盘 | 台账一行 + 结论 | 48h 诊断、7 天记基线 |

---

## 快速开始

```bash
git clone https://github.com/<you>/dh-content-flow.git
cd dh-content-flow

# 1 绑定素材库（Obsidian 或任意目录都行）
python3 flow.py init --vault "/你的/素材库"

# 2 建一期
python3 flow.py new 1 "第一期选题"

# 3 填 references/00-config.md（风格锚点、色值、TTS 工具）

# 4 看进度
python3 flow.py status 1
```

日常就三条命令：

```bash
python3 flow.py status 1                  # 物料齐没齐
python3 flow.py lint script/口播稿.md      # 稿子能不能进分页
python3 flow.py check final.mp4 --at 0.5,12.4,26.0   # 时长/分辨率 + 抽帧核验
```

`check` 依赖 ffmpeg。macOS：`brew install ffmpeg`；也可以用 `FFMPEG_PATH` 指向剪辑软件自带的那份。

---

## 目录

```
dh-content-flow/
├── SKILL.md                  # Agent 入口：阶段表 + 执行原则
├── flow.py                   # 本地命令：init / new / status / lint / check
├── references/
│   ├── 00-config.md          # 首次必填：路径、硬值、工具
│   ├── 01-topic.md           # 对标拆解 + 选题打分
│   ├── 02-script.md          # 口播稿 + TTS 适配
│   ├── 03-deck.md            # 分镜 HTML 与 tokens
│   ├── 04-produce.md         # 成片七步与抽帧核验
│   ├── 05-review.md          # 台账与复盘节奏
│   ├── 06-risk-limits.md     # 风控与合规（硬约束）
│   └── 07-style-lock.md      # 风格锁与改版边界
└── scripts/
    └── lint_script.py        # 口播稿检查，纯标准库
```

## 装进 AI Agent

支持 Skills 的客户端（Claude Code / Codex 等），把整个文件夹放进 skills 目录即可：

```bash
cp -R dh-content-flow ~/.claude/skills/
```

或者直接把仓库链接丢给 Agent："读这个 skill，装到我的 skills 目录，然后告诉怎么用。"

不装 Agent 也能用，`flow.py` 独立可跑。

---

## 三个核心设计

**1. 闸门，而不是建议。**
"字幕先校对再烧录""lint 不过不进分页""发布前停手"——写成流程里过不去的检查项，而不是每次口头叮嘱。

**2. 确定性的事进脚本，判断的事留给人。**
算分、查句长、抽帧、验尺寸，全部由脚本做，模型不参与口算；选题角度、观点、哪一段要改，必须人定。

**3. 只认文件，不认描述。**
风格校验锚在真实 HTML 和真实成片上的色值与像素，不锚在"暖米色""极简风"这种形容词上。

---

## 适合谁

- 做数字人口播、知识讲解、口播带货等"人像 + 图文页"形态的创作者
- 已经有一期满意成片、想稳定复制的人
- 愿意先花一小时填配置、之后每期省两小时的人

不适合：只做单条创意、不需要系列化复用的创作者。

---

## 致谢

选题打分闭环（拍前记分 → 48h 诊断 → 7 天基线 → 满 30 期校准）、"先词后画"、"发布前停手"这三个思路，来自 [Oil](https://book.oiloil.org/blog/ai-video-workflow-4-skills) 的公开分享。

其余部分（分镜 tokens、风格锁三查、改版边界、抽帧核验、物料清单、`flow` 命令）按数字人口播场景重写。

## License

[MIT](LICENSE)
