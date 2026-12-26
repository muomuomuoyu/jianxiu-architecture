# 《剑修》天剑宗建筑 · R03

[完整云端提示词](CODEX_PROMPT.md) · [逐栋交接](交接.md) · [尺寸与近景](新版本开发/主要建筑重构_R03/核验.md) · [V14 参照](新版本开发/天剑殿与藏经阁_写实精修_V14/复审说明.md) · [素材署名](NOTICE.md)

当前 12 栋处于视觉复审阶段。两座塔、两座牌坊与八栋院斋堂阁均有整栋及近景。每一组左边为 R02，右边为 R03。天剑殿双匾和藏经阁 V14 为写实细节参照。

[书斋与堂殿](新版本开发/主要建筑重构_R03/对照/01_书斋与堂殿.png) · [庭院与楼阁](新版本开发/主要建筑重构_R03/对照/02_庭院与楼阁.png) · [双塔与牌坊](新版本开发/主要建筑重构_R03/对照/03_双塔与牌坊.png)

![双塔与牌坊同机位对照](新版本开发/主要建筑重构_R03/对照/03_双塔与牌坊.png)

## 云端接手

在 Codex 选择本仓库的 main 分支。首次在有网络的环境设置阶段，从仓库根执行以下命令，使用 Python 3.9 或以上和标准库。完整恢复建议留出 6 GiB 空间，另为工作副本和渲染预留空间。

```sh
python3 -B fetch_assets.py --profile full
python3 -B verify.py --full
```

任务中粘贴 [CODEX_PROMPT.md](CODEX_PROMPT.md) 的正文。下载器自动从 [r03 发布附件](https://github.com/muomuomuoyu/jianxiu-architecture/releases/tag/r03) 还原 26 个场景及两版各两份构件库。它检查分片和成品的 SHA-256，支持复用缓存与断点重试，拒绝覆盖不同内容的现存文件。不要手动拼接附件。公开交接副本清除了 Blender 界面里记录的个人目录，场景数据未改，相关摘要已更新。

| 目的 | 在仓库根执行 |
| --- | --- |
| 只看图、校验已到位文件 | `python3 -B verify.py` |
| 下载当前 12 栋及依赖 | `python3 -B fetch_assets.py --profile r03` |
| 仅下载两座塔及依赖 | `python3 -B fetch_assets.py --codes 015 016` |
| 只取天剑殿与藏经阁 | `python3 -B fetch_assets.py --profile v14` |
| 预览完整清单及占用 | `python3 -B fetch_assets.py --profile full --plan` |
| 按需在 Blender 中只读打开一栋 | `blender -b --factory-startup --disable-autoexec --python-exit-code 12 -P probe.py -- R03 015` |

Git 中保留脚本、复审网页、原图、镜位、制作记录和校验清单。模型下载后才能使用网页和文档中的本地模型链接。可直接打开新版本开发/主要建筑重构_R03/复审.html。建模基准为 Blender 5.2.5 LTS，环境需另行提供。历史驱动包含 Windows 专用设置，使用前阅读 [交接说明](交接.md)。仅在用户确认新一轮制作时用 prepare.py 建副本。Git 默认忽略 .blend 和临时文件，交付改动时请说明模型保存位置与复现办法。

公开访问不代表可以商用。104 镇守石狮禁止商用，其他素材适用各自条款。
