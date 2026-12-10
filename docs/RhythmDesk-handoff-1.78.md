# Rhythm Desk 鼓谱工作台 1.78 开发接续记录

2026 年 12 月 10 日。1.78 在 1.77 上修改。

内容：「同步换行」从两条轨道扩展为任意多条相邻轨道组成的「同步换行组」。例如 Kenkeni、Sangba、Dununba 与各自的 Bell 六条轨道一组：各轨的行逐段交替排列（各轨第 1 行、各轨第 2 行……），换行位置始终一致，每行标注轨道名，一段的各行由一道连续的竖线连在一起；导出的 JPG／PDF 谱面相同。Windows 11、Android、iPhone 网页版和 iOS 应用都有这个功能（共用代码）。

1.77 的接续记录附在本文末尾，其后是 1.76、1.75、1.74、1.73、1.72、1.71 和 1.70 的记录。逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》：1.78 在第二十一节。

## 本轮提示词（原文）

第 18 段（产出 1.78）：

> 可以支持三条以上轨道一起同步换行吗

需求：1.77 的同步换行只能两条轨道成对锁定；希望三条或更多轨道也能一起同步换行，各轨的行同样交替排列、换行位置一致，导出谱面相同。

## 怎样使用

- **组成一组**：点轨道标题的「⋯」，选「与上方『轨道名』同步换行」或「与下方『轨道名』同步换行」。
  - 先锁定两条轨道（同 1.77），再在组内最上或最下一轨的菜单中继续与相邻轨道同步换行，组就多一条轨道；也可以在组外那条轨道的菜单中选。
  - 相邻轨道已在另一组时，两组合为一组。1.77 在这种情况下此项不可用，1.78 起可用。
  - 锁定时，所用菜单的那条轨道有换行，就把它（和它原来的组）的换行交给其他轨道；没有换行，就采用另一侧的。
  - 组内各轨的标题都在上面，下面一段一段排列：各轨第 1 行、各轨第 2 行……每行左边写着轨道名，一段的各行左边由一道连续的竖线连起来。
- **换行**：在组内任一轨的小节竖线上选「在此换行（同步的 N 条轨道，只改显示）」或「取消换行（同步的 N 条轨道）」，整组一起改；提示列出所有跟着改的轨道名。两轨一组时菜单与提示同 1.77。
  - 在其中一轨插入或删除小节，组内其他轨道的换行也跟着移到同样的位置。
  - 各轨长度不同时，较长一轨在其他轨道结束之后的换行只属于自己，多出的行排在最后。
- **退出、取消与清除**（三轨以上的组）：
  - 「退出同步换行（仅本轨）」：只让本轨退出；它上方、下方的轨道各自仍成组，只剩一条的解除。
  - 「取消全部 N 条轨道的同步换行」：整组解除。
  - 「清除同步的 N 条轨道的换行」：清除组内各轨的换行，组保留。
  - 两轨一组时仍是「清除两轨换行」「取消与『轨道名』同步换行」。退出或取消后各轨保留当时的换行。
- **顺序**：整组上下移动（与 Bell／Drum 配对同样成组）。「复制本轨道」的副本放在整组下方，副本不同步。删除组内一轨后，其余仍相邻的轨道继续同步，只剩一轨时解除。
- **导出谱面**：JPG／PDF 与屏幕相同，逐段交替排列，每段一条竖线。
- **只改显示**：播放、循环和音频导出不受影响。组成、合并、退出、取消和换行都可以撤销、重做。
- **文件**：同步换行组随鼓谱保存。1.77 保存的两轨同步可直接打开（成为两轨一组）；1.77 打开 1.78 的文件时同步换行消失，换行保留。

## 文件格式与实现

- **格式**：组内每条轨道记录同一个组标签 `lineGroup`，代替 1.77 的 `lineLink`。

  ```json
  {"id": "t7", "type": "bell", "name": "Sangba Bell", …, "lineBreaks": [2, 5], "lineGroup": "g1"}
  {"id": "t8", "type": "sangba", "name": "Sangba", …, "lineBreaks": [2, 5], "lineGroup": "g1"}
  {"id": "t10", "type": "bell", "name": "Dununba Bell", "bellFor": "t9", …, "lineBreaks": [2, 5], "lineGroup": "g1"}
  {"id": "t9", "type": "dundunba", "name": "Dununba", …, "lineBreaks": [2, 5], "lineGroup": "g1"}
  ```

  - 一组是标签相同并且紧挨着的两条或更多轨道。文件格式的版本号不变，`lineGroup` 可有可无，只接受 1–40 个字母、数字或连字符。
  - 读文件时：1.77 的 `lineLink`（互相指向的相邻两轨）转换为一组，相邻的两对各自成组、不会合并，然后删除 `lineLink`；只剩一条轨道的标签被删掉；后面重复使用的同一标签换成新标签；组内换行不同时从上到下统一。
- **保持一致**（`syncLineGroups`、`alignLineBreaks`）：每次修改后检查每个组。每个小节之前是否换行，取自按顺序排在最前并且有这个小节的那一轨。这次修改只改了组内一轨的换行时，它排在最前；否则从上到下。两轨一组时与 1.77 的规则相同。
- **代码**：
  - `model.js`：`lineGroupOf()`、`lineGroups()`、`newLineGroupLabel()`、`restoreLineGroups()`、`readLineLinks()`、`alignLineBreaks()`、`syncLineGroups()`、`linkTrackLines()`（合并两侧的组）、`leaveLineGroup()`、`unlinkLineGroup()`，取代 1.77 的 `lineLinkPartner()`、`restoreLineLinks()`、`copyLineBreaks()`、`sameLineBreaks()`、`syncLineLinks()`、`unlinkTrackLines()`。`trackBlocks()` 把同一组的各块合成一块；`duplicateTrack()` 的副本不带组标签；`readProject()` 读取 `lineGroup` 和 1.77 的 `lineLink`。
  - `app.js`：
    - `change()` 每次修改后调用 `syncLineGroups`。
    - `renderScore()`：组内第 m 轨的标题 `order` 为 m，第 i 行为 N + i×N + m（N 为组内轨道数）；每段的第一行加 `row-first`、最后一行加 `row-last`（按各轨的行数判断）。
    - `lineLinkLayoutFits()` 检查盒子里的轨道正好是这一组。
    - 轨道菜单和小节竖线菜单的新项；`linkLines()`、`unlinkLines()`、新增 `leaveLines()`；`toggleTrackBreakAt()` 的提示；`trackNameList()` 写出「A」、「B」与「C」（英文 “A”, “B” and “C”）。
  - `style.css`：不是段首的行去掉上边距和上边框；竖线 `span.line-brace` 在每行内从上到下，段首从 38 px 起、段尾在离底边 6 px 处结束，所以一段的竖线连成一条。
  - `score-export.js`：没有改。导出按屏幕上的元素位置取轨道名和竖线，三轨以上的组自然逐段排列。
  - `i18n.js`：中英文各 10 条新文字（`bar.breakGroup`、`bar.unbreakGroup`、`bar.breakOnGroup`、`bar.breakOffGroup`、`track.clearGroupBreaks`、`track.leaveLines`、`track.unlinkGroup`、`track.groupLinked`、`track.groupUnlinked`、`track.groupLeft`）。
- **说明书**（中英文；安卓、iOS 专用条目没有改）：
  - 「轨道标题「⋯」」：同步换行的轨道作为一组移动，副本放在同步换行组下方。
  - 「小节边界竖线」：同组的其他轨道随之相同。
  - 「同步换行（两轨交替排列）」改名为「同步换行（多轨交替排列）」并重写（英文条目标题不变）。
  - 「导出谱面」：同步换行的轨道同样交替排列。
- **关于页**：「本版更新」改为 1.78 的内容，并保留 1.77 的摘要。

## 涉及的源码

- **补丁** `tools/patch178.py`（34 处，全部是共用代码）：Win11 源码与安卓页面同样写入，`app.js` 的修改也写入 `android/source/app.js`。涉及 `model.js`、`app.js`、`style.css`、`i18n.js`、`help/guide.html`、`help/guide.en.html`。
- **iOS**：`ios/index.html` 用 `build_ios_page.py` 重新生成；`ios/app/project.yml` 的版本改为 1.78（178）。`ios/source`、Swift 源码、`Info.plist`、编译流程没有改。
- **版本号**：各版本字符串、Readme、iPhone 离线包文件改为 1.78；发布日期仍为 2026-12-10。
- **工具**：`tools/android_manifest.py` 增加 1.77 清单的逐字节核对；清单内容只改版本号。
- **测试**：
  - 新增 `editor178.e2e.cjs`。
  - `interaction177`、`offline177` 改名为 `…178`，只改了其中的版本号；`playback177`、`tempo177` 改名为 `…178`，内容未变。
  - `editor177.e2e.cjs` 随 1.78 修改：同步关系改从组读取，文件检查改为 `lineGroup`；已同步的轨道也可以与组外的相邻轨道同步换行，相应菜单项的检查改为「列出且可用」。两轨的换行规则没有变，其余检查不变。
  - `editor176.e2e.cjs` 去掉关于页的检查：1.78 的关于页写的是 1.78 和 1.77，不再提到音色库；音色库的说明书条目仍由同一测试检查。
- **未改**：安卓外壳、`android/source/bridge.js`、`android/source/guide-entries.json`、`ios/source`、`score-export.js`、`tools/build_android_page.py`、`tools/build_ios_page.py`、`tools/repack_apk.py`。
- 安卓页面的两条生成路径逐字节相同：用 `patch178.py` 直接修改 1.77 APK 页面；用 `build_android_page.py` 从 1.78 源码重建。

## 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| iOS（测试版） | `RhythmDesk-iOS-1.78.ipa`，包标识 `org.rhythmdesk.app`，版本 1.78（178），iOS 15.4 起，iPhone 与 iPad，未签名 |
| Android | `RhythmDesk-Android-1.78.apk`，包名 `org.rhythmdesk.app`，versionCode 178，versionName 1.78 |
| Windows 11 | `RhythmDesk-Win11-1.78.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.78.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.78.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.78.zip`，从站点的「离线使用」进入，联网看到 1.78 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

**仓库位置**：`.ipa` 在 `ios/`，APK 在 `android/`，其余四个文件在 `releases/`（`SHA256SUMS.txt` 列出全部六个文件）。

**升级**：安卓直接覆盖安装 1.77（同一签名）；iOS 用同一侧载工具、同一 Apple ID 覆盖安装。覆盖安装会保留谱库和编号预设。

### iOS 包的生成

- GitHub Actions 运行 48462245944（提交 `f6e2016`）：macOS 15，Xcode 16.4，iOS 18.5 SDK，Release 配置，不签名。编译没有 Swift 警告。
- `.ipa` 中 `Payload/RhythmDesk.app` 共 7 个文件：可执行文件 `RhythmDesk`（arm64）、`index.html`、`Assets.car`、两个图标 PNG、`Info.plist`、`PkgInfo`。
- 下载后核对：`Info.plist` 为 1.78（178）、`org.rhythmdesk.app`、最低 iOS 15.4；App 里的 `index.html` 与 `ios/index.html` 逐字节相同；没有签名。

### 安卓包的生成与签名

- **生成**：以 1.77 APK 为基础，只替换 `assets/index.html` 和 `AndroidManifest.xml`（只改版本号），共 21 个条目。其余 19 个条目（包括 `classes.dex`、`classes2.dex`）与 1.77 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-iOS-1.78.ipa | `f42e1ae36f3b9f2d010d7758daacb6e6fd983002a3fa617780c45c24cb497f46` |
| RhythmDesk-Android-1.78.apk | `2b91cac63b4fd852c2dc083bf2e7910706cc91d6df1c814924244143194d1462` |
| RhythmDesk-Win11-1.78.zip | `78e32ff686f47ff619dc97197618b9e47d13dd6670bcdcda2d20f8ab22c5d34c` |
| RhythmDesk-iPhone-Web-1.78.zip | `768ec2b39f8b70ea07062091b24eedee3450b0e67ca8d741b69f4f602a1c62e6` |
| RhythmDesk-iPhone-Offline-1.78.html | `8e820bfb087019cdfe2b3f57fae8eb0462f8ae87b6de24ba9bc779bfac72e2df` |
| RhythmDesk-iPhone-Offline-PWA-1.78.zip | `a7ba8aaaf46b32436d66f6282db570c51b5e31d97a4e6a50f27464dba533c03e` |

## 复测记录

`editor178.e2e.cjs` 在 Chromium 中以 `https://rhythmdesk.invalid/` 载入页面，用演示谱（10 条轨道，每条 8 个小节）操作；菜单、小节竖线和播放都用真实的点击。

| 实际操作或检查（Win11 页面、APK 页面、iOS 页面、iPhone 离线单文件） | 结果 |
| --- | --- |
| 锁定 Dununba Bell 与 Dununba（第 3、6 小节前换行），再在 Sangba（没有换行）的菜单中选「与下方「Dununba Bell」同步换行」 | 三轨一组，Sangba 采用组的换行；提示「「Sangba」、「Dununba Bell」与「Dununba」已同步换行…」 |
| 三轨一组的显示（按元素位置检查） | 同一个盒子，三个标题按轨道顺序在上；行按 S、DB、D、S、DB、D、S、DB、D 排列，每段首小节相同（1、3、6）；段首、段尾标记正确；同一段各行紧挨着，竖线连成一条，段与段之间有间隔 |
| 撤销、重做 | 各一步：撤销后回到两轨一组、Sangba 没有换行；重做后恢复 |
| 三轨一组的菜单 | 「清除同步的 3 条轨道的换行」「退出同步换行（仅本轨）」「取消全部 3 条轨道的同步换行」；没有单轨或两轨的项；最上一轨只列出组外上方的邻轨，中间和最下一轨没有同步项 |
| 在组内最上一轨 Sangba（有换行）的菜单中与上方 Sangba Bell 同步 | 四轨一组，Sangba Bell 采用 Sangba 的换行；提示列出四个轨道名 |
| 在中间一轨的竖线上换行、在另一轨上取消换行 | 四轨一起改；竖线菜单写「同步的 4 条轨道」，提示列出四个轨道名 |
| 只在中间一轨插入一个小节；它在第 9 小节前换行；只在另一中间轨删除一个小节 | 其他轨道的换行跟着移动；第 9 小节前的换行只属于最长的一轨（单轨提示）；删除小节的一轨领头，最长一轨保留自己的换行；多出的一行排在最后，首小节为 1、5、6、9 |
| Kenkeni Bell 与 Kenkeni 锁定并换行后，在 Kenkeni 的菜单中与下方 Sangba Bell 同步 | 两组合为六轨一组，Kenkeni 的换行带给其他各轨，最长一轨保留第 9 小节前的换行；六个标题在上，逐段排列；撤销、重做各一步 |
| 六轨一组中让 Sangba Bell「退出同步换行（仅本轨）」 | 拆成 Kenkeni Bell＋Kenkeni 和 Sangba＋Dununba Bell＋Dununba 两组，标签各不相同；各轨保留换行；Sangba Bell 的菜单列出上下两个同步项 |
| 两轨一组的菜单 | 仍是「取消与「Kenkeni」同步换行」「清除两轨换行」，没有「退出」 |
| 让最下一轨退出；让中间一轨退出（各撤销） | 最下一轨退出时组缩小；中间一轨退出时上下各只剩一轨，都解除 |
| 「取消全部 3 条轨道的同步换行」；「清除同步的 3 条轨道的换行」（各撤销） | 整组解除，各轨保留换行；清除后组保留，再打开菜单时此项不可用 |
| 上移、下移 | 整组（连同 Sangba Bell 与 Sangba 的配对）一起移动，组保持 |
| 「复制本轨道」 | 副本放在整组下方，不同步，保留换行 |
| 删除中间一轨 Dununba Bell | Sangba 与 Dununba 仍为一组；撤销后恢复三轨一组 |
| 重新载入页面后打开同一鼓谱 | 组和换行都在 |
| 鼓谱文件：保存后读回；1.77 格式（三对 `lineLink`，其中两对相邻）；异常标签（只用在单独一条轨道上、在后面重复使用、格式不对、不是字符串） | 组原样读回，文件中只有 `lineGroup`；1.77 的三对成为三个两轨组，相邻的两对没有合并，上轨的换行优先；异常标签被删掉或换成新标签 |
| 导出谱面的几何（JPG 与 PDF 用的同一份数据） | 三轨组的轨道名按 S B D S B D S 排列；每行一段竖线，连起来的段数等于各组的段数 |
| 英文界面 | 菜单和提示为英文（Clear Line Breaks (3 Synced Tracks)、Leave Synced Line Breaks (This Track)、Line Break Here (3 Synced Tracks, Display Only)、“Sangba”, “Dununba Bell” and “Dununba” … 等） |
| 播放 | 播放位置的蓝框出现在同步换行组的行中 |
| 说明书、关于页 | 新的条目内容和 1.78 摘要都在（中英文） |
| 网络请求、页面错误 | 没有（Win11 页面只读取同目录的 `sounds/recorded-samples.js`） |
| 屏幕截图：电脑、手机宽度和导出的 JPG | 六轨一组逐段交替排列，轨道名与竖线清楚；导出与屏幕一致 |
| `editor160`–`editor177` 全部回归（Win11 页面、APK 页面、iOS 页面；`editor172`–`editor177` 另在 iPhone 离线单文件上） | 全部通过（`editor176` 去掉关于页检查后；`editor177` 按 1.78 更新） |
| `interaction178`、`playback178`、`tempo178`（三个页面）、`offline178`（iPhone 离线包目录） | 全部通过 |
| `patch178.py` 修改的 APK 页面与 `build_android_page.py` 重建的页面；仓库中的 Win11、iOS 页面和 iPhone 三件重建 | 逐字节相同 |
| `android_manifest.py` 重新编码 1.77 清单 | 与 1.77 原文件逐字节相同；1.78 只有 versionCode、versionName 不同 |
| 与 1.77 APK 逐条目对比；签名校验（apksig、`verify_v2.py`） | 只有清单和页面改变；签名有效，证书与之前各版相同 |
| GitHub macOS 机器编译 iOS 应用；下载 `.ipa` 检查 | 编译成功，没有 Swift 警告；1.78（178）、arm64；App 内页面与 `ios/index.html` 相同 |

**未实测**：没有在安卓手机、iPhone、iPad 或 Windows 11 Edge 上操作。

**已知限制**：

- 导出长谱时按固定高度（720 px）分页，没有按段对齐，一段的几行可能被分在两页；组越大，一段越高，越容易被切开。
- 较长一轨在其他轨道结束之后的竖线菜单，仍写作「与『轨道名』同步」或「同步的 N 条轨道」。

**请在设备上验收**：

1. 把 Kenkeni、Sangba、Dununba 与各自的 Bell 组成一组，在不同轨道的小节竖线上各换几次行，确认逐段交替排列、每段的竖线连成一条。
2. 在手机竖屏上确认轨道名（只有 80 px 宽）和竖线看得清，长按与双击菜单照常。
3. 试一试「退出同步换行（仅本轨）」和「取消全部 N 条轨道的同步换行」。
4. 导出 JPG 和 PDF 谱面，确认排列与屏幕一致；长谱留意分页的位置。
5. 用 1.78 打开 1.77 保存的两轨同步鼓谱，确认仍同步。

## 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的对应文件。
3. 把 `tools/android_manifest.py` 覆盖到备份。
4. 把 `ios/index.html`、`ios/app/project.yml` 覆盖到备份。
5. 把六个 1.78 成品放入 `releases`。
6. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 tools/build_ios_page.py RhythmDesk-Win11 ios/source ios/index.html             # iOS 页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/android_manifest.py 1.78 AndroidManifest.xml                             # 清单
python3 tools/repack_apk.py RhythmDesk-Android-1.77.apk android/index.html unsigned.apk 1.78 \
     --manifest AndroidManifest.xml
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.78.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.78.apk

# iOS 应用：推送 ios/app 或 ios/index.html 后 GitHub Actions 自动编译（产物 RhythmDesk-iOS-1.78）；在 Mac 上：
xcodegen generate --spec ios/app/project.yml
xcodebuild -project ios/app/RhythmDesk.xcodeproj -target RhythmDesk -configuration Release -sdk iphoneos \
     SYMROOT="$PWD/build" CODE_SIGNING_ALLOWED=NO build
```

测试命令见 README 的 Tests 一节。

---

## 附：1.77 接续记录

2026 年 12 月 10 日。1.77 在 1.76 上修改。

内容：新增「同步换行」。相邻的两条轨道（例如 Dununba 与它的 Bell）可以锁定在一起换行：两轨的行上下交替排列，换行位置始终一致，每行标注轨道名；导出的 JPG／PDF 谱面同样成对排列，便于对照两件乐器的配合。Windows 11、Android、iPhone 网页版和 iOS 应用都有这个功能（共用代码）。

1.76、1.75、1.74、1.73、1.72、1.71 和 1.70 的接续记录附在其后。逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》：1.77 在第二十节。

### 本轮提示词（原文）

第 17 段（产出 1.77）：

> 我现在还要再添加一个功能，这个功能是，呃，在换行的时候可以做一个设置，就是可以让两个不同的轨道锁定同时换行、同步换行的这么一个功能。这个功能描述是这样的啊，就是首先它，比如说墩墩墩墩这个乐器，它有一个铃 bell，这个 bell 和这个墩墩，他们在换行的时候可以选择锁定他们两个。两个乐器，两个轨道，让它两个轨道在换行的时候变成两行两行两行的换，啊，来保证他们的这个画面能在同一个同一个轨道的这个距距离最近，然后能分得清楚他们之间的合作的合拍的这个效果是什么样，可以看得很清楚。这个是在这个古谱导出的时候非常有用，所以呢，在这个编辑的时候呢，要有要能做这样的编辑，让它能在古谱这个导出的时候形成这样的展示的这个效果。

拆成三项需求：

1. 换行时可以设置把两条不同的轨道锁定、同步换行，例如 Dununba（「墩墩」）和它的铃 Bell。
2. 锁定后两轨「两行两行」地换行：两轨的行交替排列，同一段的两行挨在一起，看得清两件乐器怎样配合、合拍。
3. 这在导出鼓谱时最有用（提示词中的「古谱」是语音识别的「鼓谱」）：编辑时就能这样设置，导出的谱面呈现同样的效果。

### 怎样使用

- **锁定**：点轨道标题的「⋯」，选「与上方『轨道名』同步换行」或「与下方『轨道名』同步换行」。
  - 只列出存在的相邻轨道。相邻轨道已和别的轨道锁定时，这一项不可用；一条轨道一次只和一条轨道锁定。
  - 锁定时，所用菜单的那条轨道有换行，就把换行交给另一轨；没有换行，就采用另一轨的。
  - 锁定后两轨的标题在上，下面的行交替排列：上轨第 1 行、下轨第 1 行、上轨第 2 行、下轨第 2 行……每一对行左边有一道竖线，每行左边写着轨道名（太长时以「…」结尾，鼠标悬停显示全名）。
- **换行**：在任一轨的小节竖线上选「在此换行（与『轨道名』同步，只改显示）」或「取消换行（与『轨道名』同步）」，两轨一起改。
  - 在其中一轨插入或删除小节，另一轨的换行也跟着移到同样的位置。
  - 两轨长度不同时，较长一轨在较短一轨最后一个小节之后的换行只属于自己。
- **清除与取消**：锁定的轨道「⋯」中有「清除两轨换行」和「取消与『轨道名』同步换行」。取消后两轨各自保留现在的换行。
- **顺序**：锁定的两轨上移／下移时一起移动（与 Bell／Drum 配对的轨道同样成组）。「复制本轨道」的副本放在这两轨下方，副本不锁定。删除其中一轨，另一轨自动解除锁定。
- **导出谱面**：「导出谱面」生成的 JPG／PDF 与屏幕相同，成对的行、竖线和轨道名都在。
- **只改显示**：播放、循环和音频导出不受影响。锁定、取消和换行都可以撤销、重做。
- **文件**：锁定随鼓谱保存（谱库、下载和分享的文件都带着）。1.76 及更早的版本打开这样的文件时，两轨各自显示；用旧版本保存后锁定消失，换行保留。

### 文件格式与实现

- **格式**：两条轨道各自记录对方的 id。

  ```json
  {"id": "t10", "type": "bell", "name": "Dununba Bell", "bellFor": "t9", …, "lineBreaks": [2, 5], "lineLink": "t9"}
  {"id": "t9", "type": "dundunba", "name": "Dununba", …, "lineBreaks": [2, 5], "lineLink": "t10"}
  ```

  - `lineBreaks` 是原有的换行字段（换行前的小节序号，从 0 起；例子中是第 3、6 小节前）。文件格式的版本号不变，`lineLink` 可有可无。
  - 读文件时 `lineLink` 只接受 1–40 个字母、数字或连字符。只有一边指向、对方不存在或两轨不相邻的锁定会被删掉。有效的一对换行不同时，下轨采用上轨的换行。
- **保持一致**（`syncLineLinks`）：每次修改后检查锁定的两轨。
  - 两轨在共同的小节范围内换行不同时：如果这次只改了下轨的换行，上轨跟下轨；其他情况下轨跟上轨。
  - 复制换行时，目标轨在对方最后一个小节之后的换行保留。
- **代码**：
  - `model.js`：`lineLinkPartner()`、`restoreLineLinks()`、`copyLineBreaks()`、`sameLineBreaks()`、`syncLineLinks()`、`linkTrackLines()`、`unlinkTrackLines()`。`trackBlocks()` 把锁定的两轨合为一组；`duplicateTrack()` 的副本不带锁定；`readProject()` 读取 `lineLink`。
  - `app.js`：
    - `change()` 每次修改后调用 `syncLineLinks`，改动了另一轨时整个谱面重画。
    - `renderScore()` 把锁定的两轨放进 `div.staff-link`，每行加竖线 `span.line-brace` 和轨道名 `span.line-tag`。
    - `lineLinkLayoutFits()` 决定只重画一轨还是整个谱面。
    - 轨道菜单和小节竖线菜单的新项；`linkLines()`、`unlinkLines()`；`toggleTrackBreakAt()` 的提示。
  - `style.css`：`.staff-link` 纵向排列；两轨的 `section.staff` 设为 `display: contents`，行用 CSS `order` 交替。每行左边留 136 px（手机 98 px）放竖线和轨道名（16 px，手机 14 px）。
  - `score-export.js`：行的位置取自所在的 `.staff-link`。导出竖线和轨道名；`scoreFitText()` 按屏幕上的宽度截断轨道名。
  - `i18n.js`：中英文各 10 条新文字（`bar.breakLinked`、`bar.unbreakLinked`、`bar.breakOnLinked`、`bar.breakOffLinked`、`track.clearLinkedBreaks`、`track.linkUp`、`track.linkDown`、`track.unlinkLines`、`track.linesLinked`、`track.linesUnlinked`）。
- **说明书**（中英文相同；安卓、iOS 专用条目没有改）：
  - 「轨道标题「⋯」」一条加入成组移动。
  - 「小节边界竖线」后新增「同步换行（两轨交替排列）」。
  - 「导出谱面」一条加入成对排列和轨道名。
- **关于页**：「本版更新」改为 1.77 的内容，并保留 1.76 的摘要。

### 涉及的源码

- **补丁** `tools/patch177.py`（35 处，全部是共用代码）：Win11 源码与安卓页面同样写入，`app.js` 的修改也写入 `android/source/app.js`。涉及 `model.js`、`app.js`、`style.css`、`score-export.js`、`i18n.js`、`help/guide.html`、`help/guide.en.html`。
- **iOS**：`ios/index.html` 用 `build_ios_page.py` 重新生成；`ios/app/project.yml` 的版本改为 1.77（177）。`ios/source`、Swift 源码、`Info.plist`、编译流程没有改。
- **版本号**：各版本字符串、Readme、iPhone 离线包文件改为 1.77；发布日期仍为 2026-12-10。
- **工具**：`tools/android_manifest.py` 增加 1.76 清单的逐字节核对；清单内容只改版本号。
- **测试**：
  - 新增 `editor177.e2e.cjs`。
  - `interaction176`、`offline176` 改名为 `…177`，只改了其中的版本号；`playback176`、`tempo176` 改名为 `…177`，内容未变。
  - `editor176.e2e.cjs` 的关于页检查放宽为「提到音色库」：1.77 起音色库写在「上一版」中，不再是「本版」的开头。
- **未改**：安卓外壳、`android/source/bridge.js`、`android/source/guide-entries.json`、`ios/source`、`tools/build_android_page.py`、`tools/build_ios_page.py`、`tools/repack_apk.py`。
- 安卓页面的两条生成路径逐字节相同：用 `patch177.py` 直接修改 1.76 APK 页面；用 `build_android_page.py` 从 1.77 源码重建。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| iOS（测试版） | `RhythmDesk-iOS-1.77.ipa`，包标识 `org.rhythmdesk.app`，版本 1.77（177），iOS 15.4 起，iPhone 与 iPad，未签名 |
| Android | `RhythmDesk-Android-1.77.apk`，包名 `org.rhythmdesk.app`，versionCode 177，versionName 1.77 |
| Windows 11 | `RhythmDesk-Win11-1.77.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.77.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.77.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.77.zip`，从站点的「离线使用」进入，联网看到 1.77 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

**仓库位置**：`.ipa` 在 `ios/`，APK 在 `android/`，其余四个文件在 `releases/`（`SHA256SUMS.txt` 列出全部六个文件）。

**升级**：安卓直接覆盖安装 1.76（同一签名）；iOS 用同一侧载工具、同一 Apple ID 覆盖安装。覆盖安装会保留谱库和编号预设。

#### iOS 包的生成

- GitHub Actions 运行 48456733071（提交 `2d446e5`）：macOS 15，Xcode 16.4，iOS 18.5 SDK，Release 配置，不签名。编译没有 Swift 警告。
- `.ipa` 中 `Payload/RhythmDesk.app` 共 7 个文件：可执行文件 `RhythmDesk`（arm64）、`index.html`、`Assets.car`、两个图标 PNG、`Info.plist`、`PkgInfo`。
- 下载后核对：`Info.plist` 为 1.77（177）、`org.rhythmdesk.app`、最低 iOS 15.4；App 里的 `index.html` 与 `ios/index.html` 逐字节相同；没有签名。

#### 安卓包的生成与签名

- **生成**：以 1.76 APK 为基础，只替换 `assets/index.html` 和 `AndroidManifest.xml`（只改版本号），共 21 个条目。其余 19 个条目（包括 `classes.dex`、`classes2.dex`）与 1.76 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-iOS-1.77.ipa | `6427bcbc534fea57388261ae1cf42b245a42c119cddf65678131a4634877a92c` |
| RhythmDesk-Android-1.77.apk | `903c63f8e71a5fd270dad3ac371fa077050c0151f6633d4385216b466b08ff74` |
| RhythmDesk-Win11-1.77.zip | `a3130e26e6dd3aa5370083aae8fcc5e41369f6541d558396f422af6febcb2868` |
| RhythmDesk-iPhone-Web-1.77.zip | `9556bb1bf12ea2d4044b7301c8cb0afbc51b240e74368997fc01fcaacb200bcc` |
| RhythmDesk-iPhone-Offline-1.77.html | `3f0a8871fee07b7af1178daaf4f4c38fa8ff2427f864ba52b6de88a8dfea4fae` |
| RhythmDesk-iPhone-Offline-PWA-1.77.zip | `3076d8ebe609c487ee39a98d050fd80203e345012bc022912707290c7f374ca7` |

### 复测记录

`editor177.e2e.cjs` 在 Chromium 中以 `https://rhythmdesk.invalid/` 载入页面，用演示谱（10 条轨道，每条 8 个小节）操作；菜单、小节竖线和播放都用真实的点击。

| 实际操作或检查（Win11 页面、APK 页面、iOS 页面、iPhone 离线单文件） | 结果 |
| --- | --- |
| 轨道「⋯」菜单 | 首轨只有「与下方…」，末轨只有「与上方…」，中间的轨道两项都有；未锁定时是「清除本音轨换行」 |
| 锁定 Dununba Bell（没有换行）与 Dununba（第 3、6 小节前换行） | Bell 采用 Dununba 的换行；提示「「Dununba Bell」与「Dununba」已同步换行…」 |
| 锁定后的显示（按元素位置检查） | 两轨在同一个盒子里，标题在上；行按 上 1、下 1、上 2、下 2、上 3、下 3 排列，每对的首小节相同（1、3、6）；同一对的两行紧挨着，对与对之间有间隔；每行有轨道名和竖线 |
| 撤销、重做 | 各一步：撤销后不再锁定、Bell 没有换行；重做后恢复 |
| 锁定后的菜单 | 「清除两轨换行」「取消与「Dununba」同步换行」，不再列出其他锁定项；已锁定的邻轨不能再被锁定 |
| 在上轨第 5 小节前换行；在下轨取消第 3 小节前的换行 | 两轨一起改；竖线菜单和提示写出两个轨道名 |
| 只在下轨插入一个小节 | 两轨的换行一起后移 |
| 较长一轨在第 9 小节前换行（另一轨只有 8 小节） | 只属于这一轨，提示为单轨的写法 |
| 只在上轨删除一个小节 | 下轨跟着移动，保留自己第 9 小节前的换行；行的首小节为 1、1、5、5、6、6、9 |
| 全谱加小节；在一轨上点「＋」 | 两轨换行一起移动；「＋」之后两轨仍在同一个盒子里，顺序不变 |
| 「清除两轨换行」，再撤销 | 两轨都清空、仍然锁定；撤销后恢复 |
| 锁定 Shekere 与 Djembe 1、Djembe 2 与 Kenkeni Bell（跨越原来的分组） | 有换行的菜单轨把换行交给另一轨，没有换行的采用另一轨的；共 3 个同步盒 |
| 上移／下移锁定的轨道 | 两轨（及相连的 Bell／Drum 配对）作为一组移动，锁定保持 |
| 「复制本轨道」 | 副本「Shekere 副本」放在这一对下方，不锁定，保留换行 |
| 删除 Djembe 1 | Shekere 自动解除锁定 |
| 重新载入页面后打开同一鼓谱 | 锁定和换行都在 |
| 鼓谱文件：保存后读回；去掉锁定的文件；手工改坏的文件（只有一边指向且不相邻、互相指向但不相邻、一对的换行不同、id 格式不对） | 锁定原样读回；没有锁定的文件照常打开；失效的锁定被删掉；有效的一对中下轨采用上轨的换行，并保留自己多出的换行；格式不对的 id 被忽略 |
| 导出谱面的几何（JPG 与 PDF 用的同一份数据） | 每行一道竖线；轨道名按 B D B D B D D 交替；「Dununba Bell with long name」截断为以「…」结尾；锁定轨道的标题与其他轨道左对齐，紧靠第一条小节线 |
| 取消同步换行 | 两轨各自保留换行；提示「…已取消同步换行，两轨各自保留现在的换行。」；竖线菜单回到「在此换行（仅本音轨，只改显示）」 |
| 英文界面 | 菜单和提示为英文（Sync Line Breaks with “…” Above、Clear Line Breaks (Both Linked Tracks)、Line Break Here (With “…”, Display Only) 等） |
| 播放 | 播放位置的蓝框出现在锁定的行中 |
| 说明书、关于页 | 新增条目和 1.77 摘要都在 |
| 网络请求、页面错误 | 没有（Win11 页面只读取同目录的 `sounds/recorded-samples.js`） |
| 屏幕截图：电脑、手机宽度和导出的 JPG | 两轨的行交替排列，轨道名与竖线清楚；导出与屏幕一致 |
| `editor160`–`editor176` 全部回归（Win11 页面、APK 页面、iOS 页面；`editor172`–`editor176` 另在 iPhone 离线单文件上） | 全部通过（`editor176` 的关于页检查放宽后） |
| `interaction177`、`playback177`、`tempo177`（三个页面）、`offline177`（iPhone 离线包目录） | 全部通过 |
| `patch177.py` 修改的 APK 页面与 `build_android_page.py` 重建的页面；仓库中的 Win11、iOS 页面和 iPhone 三件重建 | 逐字节相同 |
| `android_manifest.py` 重新编码 1.76 清单 | 与 1.76 原文件逐字节相同；1.77 只有 versionCode、versionName 不同 |
| 与 1.76 APK 逐条目对比；签名校验（apksig、`verify_v2.py`） | 只有清单和页面改变；签名有效，证书与之前各版相同 |
| GitHub macOS 机器编译 iOS 应用；下载 `.ipa` 检查 | 编译成功，没有 Swift 警告；1.77（177）、arm64；App 内页面与 `ios/index.html` 相同 |

**未实测**：没有在安卓手机、iPhone、iPad 或 Windows 11 Edge 上操作。

**已知限制**：

- 只能两条相邻轨道成对锁定，不能三条或更多轨道一起交替。
- 导出长谱时按固定高度（720 px）分页，没有按行对齐，一对行可能被分在两页。
- 较长一轨在较短一轨最后一个小节之后的竖线菜单，仍写作「与『轨道名』同步」。

**请在设备上验收**：

1. 把 Dununba 与 Bell 锁定，在两轨的小节竖线上各换几次行，确认两轨的行交替排列。
2. 在手机竖屏上确认轨道名（只有 80 px 宽）和竖线看得清，长按与双击菜单照常。
3. 导出 JPG 和 PDF 谱面，确认成对排列与屏幕一致；长谱留意分页的位置。
4. 把文件发到另一台设备，用 RhythmDesk 打开，锁定仍在。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的对应文件。
3. 把 `tools/android_manifest.py` 覆盖到备份。
4. 把 `ios/index.html`、`ios/app/project.yml` 覆盖到备份。
5. 把六个 1.77 成品放入 `releases`。
6. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 tools/build_ios_page.py RhythmDesk-Win11 ios/source ios/index.html             # iOS 页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/android_manifest.py 1.77 AndroidManifest.xml                             # 清单
python3 tools/repack_apk.py RhythmDesk-Android-1.76.apk android/index.html unsigned.apk 1.77 \
     --manifest AndroidManifest.xml
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.77.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.77.apk

# iOS 应用：推送 ios/app 或 ios/index.html 后 GitHub Actions 自动编译（产物 RhythmDesk-iOS-1.77）；在 Mac 上：
xcodegen generate --spec ios/app/project.yml
xcodebuild -project ios/app/RhythmDesk.xcodeproj -target RhythmDesk -configuration Release -sdk iphoneos \
     SYMROOT="$PWD/build" CODE_SIGNING_ALLOWED=NO build
```

测试命令见 README 的 Tests 一节。

---

## 附：1.76 接续记录

2026 年 12 月 10 日。1.76 在 1.75 上修改。

内容：新增「音色库」导出与导入。本机全部编号预设录音可以存成一个文件（`.sounds.json`）；删除软件、换设备或换浏览器后导入这个文件，预设就全部回来，不用重新录音。Windows 11、Android、iPhone 网页版和 iOS 应用都有这个功能（共用代码）。

1.75、1.74、1.73、1.72、1.71 和 1.70 的接续记录附在其后。逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》：1.76 在第十九节。

### 本轮提示词（原文）

第 16 段（产出 1.76）：

> 呃，我需要现在增加一个功能，这个功能是要把这个别人，呃，在这个预设，就是自己往里上传存储的这个音源的音色的这个库，可以进行呃下载、保存和这个上传。这样的话，呃，如果有人想呃删除软件，还可以保存这个音色库的这些资料，可以在下一次的时候直接对这个音色库直接进行。呃呃，填充就不用说每次重新录了。

拆成两项需求：

1. 用户自己上传保存的编号预设录音（音色库）可以下载、保存成文件，也可以上传（导入）。
2. 删除软件后仍能留住这些录音，下次直接把文件导入、填充音色库，不用每次重新录。

### 怎样使用

编号预设是在轨道菜单「上传或管理预设…」里，按乐器、槽位 1–10 上传的 WAV 录音。它们只存在当前设备的浏览环境里，删除软件、清除浏览数据或换设备后就没有了。

- **导出**：在「上传或管理预设…」面板下方点「导出音色库」，或在首页「⋯」选「导出音色库…」。
  - 全部有录音的槽位存成一个文件，例如 `RhythmDesk-音色库-2026-12-10.sounds.json`（英文界面 `RhythmDesk-sound-library-2026-12-10.sounds.json`）。
  - 保存方式与「下载」相同：Windows 选一个文件夹（重名时可覆盖、保留两个或取消），iPhone 和 iOS 应用打开分享面板（选「存储到文件」），安卓打开系统保存窗口。
  - 还没有任何编号预设录音时，只提示「还没有编号预设录音可以导出。」。
- **导入**：在同一面板点「导入音色库」，或首页「⋯」→「导入音色库…」，选择这个文件。
  - 本机空槽位直接导入。
  - 本机已有、录音完全相同的槽位跳过。全部相同时提示无需导入。
  - 本机已有不同录音的槽位会先询问：「覆盖」用文件中的录音替换整个槽位，「保留已有」只导入到空槽位，「取消」什么也不改。
  - 导入后提示导入了几个预设（以及保留了几个）。谱面上的预设名称立即更新。
- **其他打开方式**：用「导入鼓谱…」打开音色库文件，或在安卓、iOS 应用中对 `.sounds.json`「用其他应用打开」→ RhythmDesk，也会导入音色库，不会变成鼓谱。
- **不在音色库中**：「本轨专用」采样，它本来就随鼓谱文件保存。
- **出错时**：不是音色库的文件、内容损坏的文件只提示「这不是有效的音色库文件。」，不改动本机预设；来自更新版本的文件提示先更新软件。

### 文件格式与实现

- **格式**：JSON。

  ```json
  {"format": "rhythm-desk-sounds", "version": 1, "exported": "2026-12-10T…Z",
   "presets": [{"instrument": "djembe", "slot": 1, "strokes": {"B": {"name": "…", "rate": 44100, "pcm": "…"}}}]}
  ```

  - 采样字段与鼓谱文件中的轨道采样相同：16 位单声道 PCM 的 base64，44.1 或 48 kHz，0.05–1.50 秒。
  - 条目按乐器、槽位排列。
- **大小**：一个 1.5 秒、48 kHz 的鼓音约 19 万个字符。可录的鼓音共 17 个（Djembe 6、Shekere 1、Kenkeni 3、Sangba 3、Dununba 3、Bell 1），10 个槽位全部录满约 31 MiB，仍在安卓和 iOS「用其他应用打开」的 32 MiB 上限内。
- **代码**：
  - `model.js`：`SOUND_FORMAT`、`SOUND_VERSION`、`readSoundLibrary()`。检查格式名、版本、乐器名、槽位 1–10、不重复；采样用鼓谱文件的同一检查 `readSamples()`。任何一条不合格就整份拒绝。
  - `presets.js`：`recordedPresetSlots()` 列出有录音的槽位；`writePresetSlots()` 在一个 IndexedDB 事务中写入整个槽位，中途失败不会留下一半。
  - `app.js`：`exportSoundLibrary()`（用 `saveScoreExport`，与「下载」相同）、`importSoundLibrary()`、询问弹窗 `soundImportChoice()`；首页「⋯」两个菜单项；`openScoreText()` 识别音色库文件。
  - `index.html`：面板下方的说明和两个按钮、文件选择框 `soundFile`、询问弹窗 `soundImportPanel`；`style.css`：`.sound-library`；`i18n.js`：中英文各 19 条文字（`sound.*`）。
- **说明书**：首页「⋯」一条、「混音与自定义采样」新增「音色库（导出／导入）」、「备份与跨设备」一条；安卓和 iOS 的「保存鼓谱／下载备份／分享」条目加一句「音色库文件（.sounds.json）会导入音色库」。
- **关于页**：「本版更新」改为 1.76 的内容，并保留 1.75 的摘要。

### 涉及的源码

- **补丁** `tools/patch176.py`（22 处，Win11 源码与安卓页面同样写入，其中 2 处是安卓说明书条目）：`model.js`、`presets.js`、`app.js`、`index.html`、`style.css`、`i18n.js`、`help/guide.html`、`help/guide.en.html`、`android/source/guide-entries.json`。
- **iOS**：`ios/source/guide-entries.json` 同样加一句（直接修改，iOS 页面不打补丁）；`ios/index.html` 用 `build_ios_page.py` 重新生成；`ios/app/project.yml` 的版本改为 1.76（176）。Swift 源码、`Info.plist`、编译流程没有改。
- **版本号**：各版本字符串、Readme、iPhone 离线包文件改为 1.76，发布日期改为 2026-12-10。
- **工具**：`tools/android_manifest.py` 增加 1.75 清单的逐字节核对（OLD_VERSION 1.75）；清单内容只改版本号。
- **测试**：新增 `editor176.e2e.cjs`；`interaction175`、`playback175`、`tempo175`、`offline175` 改为 `…176`，只改了其中的版本号。
- **未改**：安卓外壳（`Inbox`、`App`、`Share`、`SharedFiles`、`classes2.dex`）、`android/source/bridge.js`、`ios/source/bridge.js`、`tools/build_android_page.py`、`tools/build_ios_page.py`。
- 安卓页面仍有两条生成路径，两者逐字节相同：用 `patch176.py` 直接修改 1.75 APK 页面；用 `build_android_page.py` 从 1.76 源码重建。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| iOS（测试版） | `RhythmDesk-iOS-1.76.ipa`，包标识 `org.rhythmdesk.app`，版本 1.76（176），iOS 15.4 起，iPhone 与 iPad，未签名 |
| Android | `RhythmDesk-Android-1.76.apk`，包名 `org.rhythmdesk.app`，versionCode 176，versionName 1.76 |
| Windows 11 | `RhythmDesk-Win11-1.76.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.76.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.76.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.76.zip`，从站点的「离线使用」进入，联网看到 1.76 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

**仓库位置**：`.ipa` 在 `ios/`，APK 在 `android/`，其余四个文件在 `releases/`（`SHA256SUMS.txt` 列出全部六个文件）。

**升级**：安卓直接覆盖安装 1.75（同一签名）；iOS 用同一侧载工具、同一 Apple ID 覆盖安装。覆盖安装会保留谱库和编号预设。**删除软件前先导出音色库和鼓谱。**

#### iOS 包的生成

- GitHub Actions 运行 48443765777（提交 `c8872ac`）：macOS 15，Xcode 16.4，iOS 18.5 SDK，Release 配置，不签名。编译没有 Swift 警告。
- `.ipa` 中 `Payload/RhythmDesk.app` 共 7 个文件：可执行文件 `RhythmDesk`（arm64）、`index.html`、`Assets.car`、两个图标 PNG、`Info.plist`、`PkgInfo`。
- 下载后核对：`Info.plist` 为 1.76（176）、`org.rhythmdesk.app`、最低 iOS 15.4；App 里的 `index.html` 与 `ios/index.html` 逐字节相同；没有签名。

#### 安卓包的生成与签名

- **生成**：以 1.75 APK 为基础，只替换 `assets/index.html` 和 `AndroidManifest.xml`（只改版本号），共 21 个条目。其余 19 个条目（包括 `classes.dex`、`classes2.dex`）与 1.75 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-iOS-1.76.ipa | `095dd232d58a83594810bb70185e82d846d64818d884235fbec4100afad76ce4` |
| RhythmDesk-Android-1.76.apk | `957d7dd0863b01aa2325d5559c5aa5d3eccd9620dd6b0fbe1b3d0fab6d2f6079` |
| RhythmDesk-Win11-1.76.zip | `625bf9f9d9e8baaa379217cebb30a8c1c6bbc832d30d6f8b146bf527eebebbaa` |
| RhythmDesk-iPhone-Web-1.76.zip | `bd46bb30eb267ef078e5a3ec0d90b84dfa43931aa5987197132f873f102adf73` |
| RhythmDesk-iPhone-Offline-1.76.html | `b371eadddf7a09ca5407d3cae3e0467631c78d842c06e202824679ca2f2370f0` |
| RhythmDesk-iPhone-Offline-PWA-1.76.zip | `3eb0572422d984f144821c6960bbd052150ea6138af01241f6fb5742fea693a6` |

### 复测记录

`editor176.e2e.cjs` 在 Chromium 中以 `https://rhythmdesk.invalid/` 载入页面，每个页面按自己平台的方式保存：Win11 页面和 iPhone 离线单文件用模拟的文件夹（走真实的选文件夹、写文件代码）；安卓页面回答外壳的保存提示（`rhythmdesk-save`、`rhythmdesk-chunk`、`rhythmdesk-end`）；iOS 页面模拟 App 的消息通道。

| 实际操作或检查（Win11 页面、APK 页面、iOS 页面、iPhone 离线单文件） | 结果 |
| --- | --- |
| 没有录音时首页「⋯」→「导出音色库…」 | 提示「还没有编号预设录音可以导出。」，不保存文件；两个菜单项都可用 |
| 录入 3 个槽位（Djembe 1 三个鼓音、Djembe 3、Bell 2）后点面板「导出音色库」 | 文件名 `RhythmDesk-音色库-当天日期.sounds.json`；内容按乐器、槽位顺序列出 3 个槽位，录音与录入的完全相同；提示文件名和「3 个预设」 |
| 删除预设数据库（相当于删除软件）并重新载入，再点「导入音色库」选这个文件 | 3 个槽位全部恢复、与原来完全相同；提示「已导入 3 个预设。」；再次重新载入后仍在 |
| 再导入同一文件 | 提示 3 个预设与本机相同、无需导入；不改动 |
| Djembe 1 换成别的录音、Bell 2 清空，再导入 → 弹窗 | 弹窗说明「文件中有 3 个预设，其中 1 个槽位在本机已有不同的录音…」；选「保留已有」：只导入 Bell 2，Djembe 1 保持新录音 |
| Djembe 1 另加一个鼓音后导入 → 「覆盖」 | Djembe 1 整个槽位换回文件中的录音，多出的鼓音恢复内置 |
| 导入 → 「取消」 | 什么也不改，不提示 |
| 20 种错误文件（不是 JSON、鼓谱文件、最外层是数组、版本 2、版本 0、缺列表、空列表、槽位 11／0／1.5、未知乐器、`__proto__`、`toString`、重复槽位、空鼓音、不存在的鼓音、错误采样率、两种损坏的 pcm、空条目） | 分别提示无效、需更新软件或没有录音；本机预设不变；不弹询问窗 |
| 用「导入鼓谱…」打开音色库文件 | 导入音色库；谱库中的鼓谱数量不变 |
| 安卓：音色库文件放进外壳的接收队列（`rhythmdesk-inbox`） | 导入音色库，不加入谱库 |
| iOS：`rhythmDeskOpenFiles` 收到音色库文件 | 导入音色库，不加入谱库 |
| 英文界面 | 按钮 Export Library／Import Library；文件名 `RhythmDesk-sound-library-当天日期.sounds.json`；提示为英文 |
| 预设存储不可用 | 两个按钮和两个菜单项都不可用 |
| 说明书、关于页 | 新增条目和 1.76 摘要都在；安卓、iOS 页面的接收条目有新的一句 |
| 网络请求、页面错误 | 没有（Win11 页面只读取同目录的 `sounds/recorded-samples.js`） |
| `editor160`–`editor175` 全部回归（Win11 页面、APK 页面、iOS 页面；`editor172`–`editor175` 另在 iPhone 离线单文件上） | 全部通过 |
| `interaction176`、`playback176`、`tempo176`（三个页面）、`offline176`（iPhone 离线包目录） | 全部通过 |
| `patch176.py` 修改的 APK 页面与 `build_android_page.py` 重建的页面；仓库中的 iOS 页面重建 | 逐字节相同 |
| `android_manifest.py` 重新编码 1.75 清单 | 与 1.75 原文件逐字节相同；1.76 只有 versionCode、versionName 不同 |
| 与 1.75 APK 逐条目对比；签名校验（apksig、`verify_v2.py`） | 只有清单和页面改变；签名有效，证书与之前各版相同 |
| GitHub macOS 机器编译 iOS 应用；下载 `.ipa` 检查 | 编译成功，没有 Swift 警告；1.76（176）、arm64；App 内页面与 `ios/index.html` 相同 |

**未实测**：没有在安卓手机、iPhone、iPad 或 Windows 11 Edge 上操作。真机上才能确认的：系统保存窗口和分享面板中的文件名、「用其他应用打开」`.sounds.json`、删除并重装后的导入、录满很多槽位时的耗时。

**已知限制**：一次收到多个音色库文件（安卓一次分享多个、iOS 一次打开多个）时只处理第一个；若第一个需要询问，询问窗会被第二个文件关闭，相当于取消。一次收一个文件没有这个问题。

**请在设备上验收**：

1. 录两三个编号预设，点「导出音色库」，确认保存的文件名和位置。
2. 删除软件（或清除网站数据）后重新安装，点「导入音色库」选这个文件，确认录音和谱面上的预设名称都回来了。
3. 在另一台设备上导入同一个文件。
4. 安卓在微信或文件管理中、iOS 在「文件」中对 `.sounds.json`「用其他应用打开」→ RhythmDesk。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js`、`android/source/guide-entries.json` 覆盖到备份的对应文件。
3. 把 `tools/android_manifest.py` 覆盖到备份。
4. 把 `ios/source/guide-entries.json`、`ios/index.html`、`ios/app/project.yml` 覆盖到备份。
5. 把六个 1.76 成品放入 `releases`。
6. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 tools/build_ios_page.py RhythmDesk-Win11 ios/source ios/index.html             # iOS 页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/android_manifest.py 1.76 AndroidManifest.xml                             # 清单
python3 tools/repack_apk.py RhythmDesk-Android-1.75.apk android/index.html unsigned.apk 1.76 \
     --manifest AndroidManifest.xml
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.76.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.76.apk

# iOS 应用：推送 ios/app 或 ios/index.html 后 GitHub Actions 自动编译（产物 RhythmDesk-iOS-1.76）；在 Mac 上：
xcodegen generate --spec ios/app/project.yml
xcodebuild -project ios/app/RhythmDesk.xcodeproj -target RhythmDesk -configuration Release -sdk iphoneos \
     SYMROOT="$PWD/build" CODE_SIGNING_ALLOWED=NO build
```

测试命令见 README 的 Tests 一节。

---

## 附：1.75 接续记录

2026 年 12 月 9 日。1.75 在 1.74 上修改。

内容：新增 iOS 应用（iPhone 与 iPad，测试版）。它是未签名的 `.ipa`，用自己的 Apple ID 侧载安装。Windows 11、Android 和 iPhone 网页版只改了版本号和关于页。

1.75 之前还有一轮只要下载链接的对话，没有修改程序，见「下载链接」一节。

1.74、1.73、1.72、1.71 和 1.70 的接续记录附在其后。逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》：1.75 在第十八节，下载链接在第十七节。

### 本轮提示词（原文）

第 14 段（两条消息，没有修改程序）：

> 我需要新的软件版本链接

> 我直接打不开，你给我一个可以点击后直接下载的吧，主要是要安卓apk版

第 15 段（两条消息，产出 1.75）：

> 我想再制作一版这款软件iOS 系统运行的APP版本你可以完成吗？

> 如果程序编译你可以做的话先把程序编译成.ipa版本，我可以侧载测试

### 怎样安装（侧载）

1. 在电脑上安装侧载工具，例如 Sideloadly（Windows、Mac）或 AltStore。
2. 用数据线连接 iPhone，把 `RhythmDesk-iOS-1.75.ipa` 交给侧载工具，登录自己的 Apple ID，开始安装。工具会用这个 Apple ID 给 App 签名。
3. 在 iPhone 上信任开发者：设置 → 通用 → VPN 与设备管理 → 选择自己的 Apple ID → 信任。
4. iOS 16 起还要打开开发者模式：设置 → 隐私与安全性 → 开发者模式，重启后确认。
5. 需要 iOS 15.4 或更新的系统。

- 用免费 Apple ID 签名的 App 7 天后会打不开，需要重新签名（AltStore 可以自动续签）；免费 Apple ID 同时最多只能有 3 个侧载 App。
- 重新签名时，请用同一个工具、同一个 Apple ID 覆盖安装，这样谱库会保留。换工具或 Apple ID 可能装成另一个 App，谱库不共用。
- 删除 App 会删除它的谱库，删除前先导出鼓谱。

### 怎样使用

编辑和播放与 iPhone 网页版完全相同（同一份页面代码）。App 与网页版不同的地方是文件：

- **保存**：写入 App 自己的本地谱库。
- **下载**、导出图片／PDF／ZIP／伴奏音频、导出跟随诊断、**分享鼓谱…**：打开 iOS 分享面板。选「存储到文件」并选好位置即可保存；也可以发到微信、QQ、邮件、隔空投送等。关闭面板就不导出。
- **收到鼓谱**：在微信、QQ、「文件」等应用里对 `.rhythm.json` 文件点「用其他应用打开」或「分享」，选择 RhythmDesk。鼓谱作为新鼓谱加入谱库并打开；一次多个文件时全部加入，打开最后一个；不是鼓谱的文件只提示，不加入。
- **声音**：静音开关打开时也有声音，可以和其他 App 的声音同时播放。切到后台后播放停止。
- **谱库**：与 Safari 网页版、主屏幕网页版的谱库互不相通。要迁移，请导出 `.rhythm.json` 再导入。
- App 内的说明书（「离线使用」「导出跟随诊断」「保存鼓谱／下载备份／分享」三条，中英文）已改为 iOS 应用的写法。

### iOS 应用的组成

- **外壳**：Swift（UIKit）应用 `ios/app`，界面只有一个 WKWebView，载入 App 内的 `index.html`（即 `ios/index.html`）。
  - 页面地址设为 `https://rhythmdesk.invalid/`，与安卓 App 相同；谱库（localStorage、IndexedDB）属于这个地址，保存在 App 自己的数据中。
  - 音频会话为 `playback`，与其他声音混合。
  - 页面的 `alert()`、`confirm()` 改用系统对话框，按钮按系统语言显示中文或英文。
  - 网页链接和 `target="_blank"` 的链接在 Safari 中打开；编辑器自己不会离开页面。
  - 网页进程被系统结束时自动重新载入页面。
- **页面**：`tools/build_ios_page.py` 拼装。
  - 与 Win11、iPhone 网页版共用 `source/ui` 的全部文件，`app.js` 也是同一份，所以页面不需要单独打补丁。
  - 换入 6 条 iOS 说明书条目（`ios/source/guide-entries.json`）；去掉两个 apple-touch-icon 链接（图标由 App 提供）。
  - 内嵌音色数据和 `ios/source/bridge.js`。页面不请求网络。
- **桥接**（`ios/source/bridge.js`）：只在 App 里（有 `webkit.messageHandlers.rhythmDesk` 时）接管；同一页面在 Safari 中打开时不改变任何行为。
  - `navigator.share`／`navigator.canShare`：只接受文件，文件交给 App 打开 iOS 分享面板。App 回复「已分享」「已关闭」或「失败」，页面按网页版的方式处理。iPhone 网页版本来就用 `navigator.share` 下载、导出和分享，所以这些功能在 App 里不用改代码就走 iOS 分享面板。
  - `<a download href="blob:…">`（音频导出等）：同样交给分享面板。
  - `rhythmDeskOpenFiles()`：App 收到其他应用打开的文件后调用，逐个用 `openScoreText()` 打开（与「导入」相同）。
- **收文件**：Info.plist 登记了文档类型 `public.json`（Alternate：出现在「用其他应用打开」中，但不抢默认打开方式）。
  - App 当场读出文件：大于 32 MB 不读，去掉 BOM。
  - 读完删除 iOS 复制到 `Documents/Inbox` 的副本，页面载入后交给页面。
- **分享的临时文件**：写在 `tmp/shared/随机编号/`，文件名去掉不允许的字符，过长时保留 `.rhythm.json` 截短；App 下次启动时删除。
- **编译**：`ios/app/project.yml`（XcodeGen）生成 Xcode 工程。
  - `.github/workflows/ios.yml` 在 GitHub 的 macOS 机器上不签名编译，产出 `.ipa`。
  - 推送 `ios/app` 或 `ios/index.html` 时自动运行。
  - 流程中还会核对 App 里的页面与 `ios/index.html` 完全相同。

### 涉及的源码

- **新增**：
  - `ios/app/Sources/AppDelegate.swift`、`SceneDelegate.swift`、`EditorViewController.swift`、`SharedFiles.swift`；
  - `ios/app/Info.plist`、`ios/app/project.yml`、`ios/app/Assets.xcassets`（图标：白底、安卓图标的非洲鼓，1024 像素）；
  - `ios/source/bridge.js`、`ios/source/guide-entries.json`、`ios/index.html`（生成的页面）；
  - `tools/build_ios_page.py`、`.github/workflows/ios.yml`；
  - `RhythmDesk-Win11/source/tests/editor175.e2e.cjs`：页面一侧的测试（模拟 App 的消息通道）；
  - `tools/patch175.py`。
- **`source/ui/i18n.js`**：关于页「本版更新」（中英文）改为 1.75 的内容。这是本轮全部的补丁修改（2 处），Win11 源码与安卓页面同样写入。
- **版本号**：各版本字符串、Readme、iPhone 离线包文件改为 1.75；发布日期与 1.74 相同（2026-12-09）。
- **工具**：`tools/android_manifest.py` 增加 1.74 清单的逐字节核对（OLD_VERSION 1.74）；清单内容只改版本号。
- **测试改名**：`interaction174`、`playback174`、`tempo174`、`offline174` 改为 `…175`，只改了其中的版本号。
- **未改**：安卓外壳（`Inbox`、`App`、`Share`、`SharedFiles`、`classes2.dex`）、`android/source/bridge.js`、`guide-entries.json`、`tools/build_android_page.py`。
- 安卓页面仍有两条生成路径，两者逐字节相同：用 `patch175.py` 直接修改 1.74 APK 页面；用 `build_android_page.py` 从 1.75 源码重建。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| iOS（测试版） | `RhythmDesk-iOS-1.75.ipa`，包标识 `org.rhythmdesk.app`，版本 1.75（175），iOS 15.4 起，iPhone 与 iPad，未签名 |
| Android | `RhythmDesk-Android-1.75.apk`，包名 `org.rhythmdesk.app`，versionCode 175，versionName 1.75 |
| Windows 11 | `RhythmDesk-Win11-1.75.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.75.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.75.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.75.zip`，从站点的「离线使用」进入，联网看到 1.75 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

**仓库位置**：`.ipa` 在 `ios/`，APK 在 `android/`，其余四个文件在 `releases/`（`SHA256SUMS.txt` 列出全部六个文件）。

#### iOS 包的生成

- GitHub Actions 运行 48403998568（提交 `371706f`）：macOS 15，Xcode 16.4，iOS 18.5 SDK，Release 配置，不签名。编译没有 Swift 警告。
- `.ipa` 中 `Payload/RhythmDesk.app` 共 7 个文件：可执行文件 `RhythmDesk`（arm64）、`index.html`、`Assets.car`、两个图标 PNG、`Info.plist`、`PkgInfo`。
- 下载后核对：
  - `.ipa` 的 SHA-256 与编译日志一致；
  - `Info.plist` 为 1.75（175）、`org.rhythmdesk.app`、最低 iOS 15.4；
  - App 里的 `index.html` 与 `ios/index.html` 逐字节相同。
- 没有签名：安装时由侧载工具用安装者的 Apple ID 签名。正式发布（TestFlight、App Store）需要 Apple 开发者账号。

#### 安卓包的生成与签名

- **生成**：以 1.74 APK 为基础，只替换 `assets/index.html` 和 `AndroidManifest.xml`（只改版本号），共 21 个条目。其余 19 个条目（包括 `classes.dex`、`classes2.dex`）与 1.74 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-iOS-1.75.ipa | `2faaed4d822f907d17849473a663f4193a844767962392d917651683c141c082` |
| RhythmDesk-Android-1.75.apk | `f9018c8345893701ab1d75bfcf412cfbc89549e1862ee37e1efd16e5c7a84419` |
| RhythmDesk-Win11-1.75.zip | `b475635bbb01026dba3cefb563084fc7e17dbe45ca4357f15c2b190a533bd816` |
| RhythmDesk-iPhone-Web-1.75.zip | `1daa276b9f3e69894f63dd9b7862bf5ed6fb028869a536f7eced3611a7e70262` |
| RhythmDesk-iPhone-Offline-1.75.html | `6c356b6121e0e5b3455993bf4b6c3a58883e76f7159612a65ebf4116cf021034` |
| RhythmDesk-iPhone-Offline-PWA-1.75.zip | `d8ab23ddbe8184f7a8e4873b758ea5c7b56bf6096b552888bde1b82035d687dc` |

### 复测记录

| 实际操作或检查 | 结果 |
| --- | --- |
| GitHub macOS 机器上编译 iOS 应用（Xcode 16.4，iOS 18.5 SDK） | 编译成功，没有 Swift 警告；委托方法写法检查（「nearly matches」）通过 |
| 下载 `.ipa` 后检查结构、`Info.plist`、可执行文件架构 | 1.75（175）、`org.rhythmdesk.app`、iOS 15.4 起、arm64；App 内页面与 `ios/index.html` 相同 |
| Chromium 中在 `https://rhythmdesk.invalid/` 载入 iOS 页面，模拟 App 的消息通道，从「⋯」菜单和谱库卡片「分享鼓谱…」 | App 收到一个文件：文件名正确，内容（base64）与网页版分享的文本相同 |
| 「下载」 | App 收到与网页版下载相同的 `.rhythm.json` 文本；提示「已发起下载」 |
| 关闭分享面板（App 回复 cancelled） | 不再提示、不另存 |
| 分享失败（App 回复 failed） | 与网页版相同：改为保存并提示「请将鼓谱文件发给对方…」；保存也失败时提示「无法生成或保存鼓谱，请重试。」；下载失败同样提示 |
| 音频导出（`<a download>` 的 blob 链接） | 交给 App，文件名和内容正确；关闭面板不提示；失败时提示「导出失败，请缩短时长后重试。」；普通链接不受影响 |
| `navigator.canShare`、`navigator.share` | 只接受文件 |
| `rhythmDeskOpenFiles` 一次传入 4 个文件（2 个鼓谱、1 个非鼓谱、1 个读不到） | 2 个鼓谱加入谱库，最后一个保持打开；另两个没有加入；打开的弹窗被关闭 |
| iOS 页面的说明书 | 6 条换成 iOS 应用的写法 |
| iOS 页面运行中的网络请求、页面错误 | 没有 |
| Win11 页面、APK 页面、iPhone 离线单文件 | 没有 iOS 桥接（`rhythmDeskIOS`、`rhythmDeskOpenFiles` 不存在） |
| `editor160` 至 `editor174` 全部回归（Win11 页面、APK 页面、iOS 页面；`editor172`–`editor174` 另在 iPhone 离线单文件上） | 全部通过 |
| `interaction175`、`playback175`、`tempo175`（三个页面）、`offline175` | 全部通过 |
| `patch175.py` 修改的 APK 页面与 `build_android_page.py` 重建的页面 | 逐字节相同 |
| `android_manifest.py` 重新编码 1.74 清单；1.75 清单解码 | 与 1.74 原文件逐字节相同；1.75 只有 versionCode、versionName 不同 |
| 与 1.74 APK 逐条目对比；签名校验（apksig、`verify_v2.py`） | 只有清单和页面改变；签名有效，证书与之前各版相同 |

**未实测**：

- 没有在 iPhone、iPad 或 iOS 模拟器上运行。本环境是 Linux，iOS 应用只在 GitHub 的 macOS 机器上编译；页面一侧的桥接在 Chromium 里用模拟的 App 检查。
- 真机上才能确认的：
  - 静音开关打开时的声音；
  - 分享面板和「存储到文件」；
  - 微信、QQ 的「用其他应用打开」；
  - 谱库在 App 重启后是否保留，以及 WKWebView 的数据会不会在存储紧张时被系统清理；
  - 刘海和底部横条处的显示、iPad 分屏。
- 安卓和 Windows 11 版这一轮只改了版本号和关于页，同样没有在真机上测试。

**请在 iPhone 上验收**：

1. 侧载安装后打开 App，新建一个鼓谱，编辑、播放；打开静音开关再播放一次。
2. 点「保存」，从后台划掉 App 再打开，确认鼓谱还在。
3. 点「下载」，在分享面板中选「存储到文件」，到「文件」App 里确认文件名和内容。
4. 导出一次图片、PDF 和音频，再用「分享鼓谱…」发到微信。
5. 在微信里点收到的 `.rhythm.json` →「用其他应用打开」→ RhythmDesk。App 开着和关着各试一次，再试一次多个文件。
6. 横屏、竖屏各看一次；用 iPad 时再试分屏。

**出问题时**：

- 侧载工具报错或 App 闪退：先确认 iOS 版本（15.4 起）和开发者模式；可在 Mac 上用 Xcode 的「设备与模拟器」窗口查看 App 的崩溃记录。
- 点下载／分享没有反应：页面没有收到 App 的消息通道。在 Mac 的 Safari「开发」菜单中可以直接调试 App 里的页面（iOS 16.4 起），检查 `webkit.messageHandlers.rhythmDesk`。
- 「用其他应用打开」列表里没有 RhythmDesk：发送的应用可能改了文件扩展名。可在 `Info.plist` 的 `CFBundleDocumentTypes` 中加入它使用的类型。
- 重开 App 后谱库空了：检查是否装成了另一个 App（包标识变了），或换了 Apple ID 签名。

### 下载链接（第 14 段提示词，没有修改程序）

- 第一条消息要新版的链接：在仓库中新增 `releases/` 文件夹，放入 1.74 的 Windows 11 压缩包、三个 iPhone 文件和 `SHA256SUMS.txt`（提交 `0462cd7`），给出 GitHub 文件链接。
- 第二条消息说打不开，要点击就能下载的链接，主要是安卓 APK：改给 jsDelivr 链接，固定到提交 `0462cd79a2a87bd6abb33d7e40407297616ca92f`，并给出 fastly、gcore、cdn、testingcf 四个节点。例如：
  `https://fastly.jsdelivr.net/gh/mosaiclee/contributed-by-me@0462cd79a2a87bd6abb33d7e40407297616ca92f/android/RhythmDesk-Android-1.74.apk`
- 链接固定到提交，以后仓库更新不会改变它指向的文件。1.75 的链接固定到 1.75 的提交。
- jsDelivr 对单个文件有大小上限（约 20 MB），目前最大的文件（iPhone 在线版压缩包约 18.7 MB）在上限内。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的 `Android/app.js`。
3. 把 `tools/android_manifest.py` 覆盖到备份。
4. 把整个 `ios/` 文件夹、`tools/build_ios_page.py` 和 `.github/workflows/ios.yml` 放进备份。
5. 把六个 1.75 成品放入 `releases`。
6. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 tools/build_ios_page.py RhythmDesk-Win11 ios/source ios/index.html             # iOS 页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/android_manifest.py 1.75 AndroidManifest.xml                             # 清单
python3 tools/repack_apk.py RhythmDesk-Android-1.74.apk android/index.html unsigned.apk 1.75 \
     --manifest AndroidManifest.xml
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.75.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.75.apk

# iOS 应用：推送 ios/app 或 ios/index.html 后 GitHub Actions 自动编译（产物 RhythmDesk-iOS-1.75）；在 Mac 上：
xcodegen generate --spec ios/app/project.yml
xcodebuild -project ios/app/RhythmDesk.xcodeproj -target RhythmDesk -configuration Release -sdk iphoneos \
     SYMROOT="$PWD/build" CODE_SIGNING_ALLOWED=NO build
```

测试命令见 README 的 Tests 一节。

---

## 附：1.74 接续记录

2026 年 12 月 9 日。1.74 在 1.73 上修改。

内容：Android 版的「分享鼓谱…」直接打开系统分享面板，可以把鼓谱发到微信、QQ、邮件、网盘等应用。Win11 和 iPhone 版功能不变。

逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》第十六节。

### 怎样使用

1. 在谱库里长按鼓谱卡片，或在编辑器顶栏点「⋯」。
2. 点「分享鼓谱…」。
3. 系统分享面板打开，选择微信、QQ、邮件、网盘等应用，按那个应用的步骤发送。
4. 对方收到 `.rhythm.json` 文件后，点文件 →「用其他应用打开」→ RhythmDesk，鼓谱就加入对方的谱库（1.73 的功能）。

- 分享的文件与以前「分享」保存的文件相同：会尝试携带编号预设录音，超出采样预算时先请你确认。
- 分享面板里不会出现 RhythmDesk 自己。
- 分享面板打不开时，会像以前一样打开系统保存窗口，并提示「请将鼓谱文件发给对方，并在 RhythmDesk 中导入。」

### 为什么以前不能直接分享

- 页面用的网页分享接口（`navigator.share`）在安卓的 WebView 里不存在。
- 原来的外壳 `classes.dex` 只给页面提供了保存窗口（`prompt('rhythmdesk-save', …)`），没有分享。
- 所以 1.73 及以前，安卓 App 的「分享鼓谱…」只能保存文件，再让用户自己发送。

### 安卓外壳的改动

原来的 `classes.dex`（`Main` 和 `Chrome`）仍然没有修改、没有反汇编，与 1.73 逐字节相同。`classes2.dex` 新加三个类，源码在 `android/shell/src/org/rhythmdesk/app/`：

- **`App`**（`Application` 子类，清单 `<application android:name=".App">`）：
  - `Main` 建好界面后，在它的界面里找到 WebView，加上 JavaScript 接口 `rhythmDeskShare`。
  - 加入的时机：Android 10 起在 `onActivityPostCreated`，Android 8、9 在 `onActivityStarted`。两者都在页面真正载入之前，所以页面一启动就能看到接口。
- **`Share`**（接口 `rhythmDeskShare` 的实现）：`share(文件名, 文本, 标题)`：
  - 把鼓谱写进 App 的缓存（`cache/shared/随机编号/文件名`）；
  - 打开系统分享面板：`ACTION_SEND`，类型 `application/json`，附上文件，并临时允许接收的应用读取它；
  - 面板标题由页面按当前语言传入（「分享鼓谱」／「Share score」）；排除 RhythmDesk 自己的接收界面；
  - 面板开始打开时返回 `true`；写不进文件、面板打不开或主线程 5 秒内没处理时返回 `false`，页面就改为保存。
- **`SharedFiles`**（`ContentProvider`，authority `org.rhythmdesk.app.shared`）：
  - 不对外公开（`exported=false`），只读；其他应用只能凭分享时的临时授权读取那一个文件。
  - 只接受「36 位编号/安全文件名」形式的路径，其他一律找不到。
  - 提供文件名和大小（`DISPLAY_NAME`、`SIZE`），类型为 `application/json`。
  - 文件名去掉不允许的字符，超过 200 字节时保留 `.rhythm.json` 后缀截短；超过一天的旧分享在下一次分享时删除。

**清单**：`tools/android_manifest.py` 新增 `application` 的 `android:name=".App"` 和 `provider`。它仍能逐字节重建 1.72 和 1.73 的清单作核对。

### 涉及的源码

- **新增**：
  - `android/shell/src/org/rhythmdesk/app/App.java`、`Share.java`、`SharedFiles.java`；
  - `android/shell/test/org/rhythmdesk/app/SharedFilesTest.java`：在电脑的 Java 上检查文件名和路径的规则；
  - `RhythmDesk-Win11/source/tests/editor174.e2e.cjs`：页面一侧的测试；
  - `tools/patch174.py`。
- **`source/ui/app.js`**（各平台共用）的 `shareScore()`：
  - 有 `rhythmDeskShare` 时先用它分享；
  - 返回 `false`、出错或没有这个接口（旧外壳）时，按原来的方式保存文件。
- **`source/ui/i18n.js`**：新增 `share.chooser`（分享面板标题，中英文），并更新关于页「本版更新」。
- **安卓说明书**：`android/source/guide-entries.json` 中「保存鼓谱／下载备份／分享」一条（中英文）改写了分享的说明。
- **工具**：`tools/android_manifest.py`（新增 App 和 provider）、`tools/build_inbox.py`（说明文字；仍把 `android/shell/src` 编译成 `classes2.dex`）。
- **未改**：`Inbox.java`、`android/source/bridge.js`。
- 安卓页面仍有两条生成路径，两者逐字节相同：
  - 用 `patch174.py` 直接修改 1.73 APK 页面；
  - 用 `build_android_page.py` 从 1.74 源码重建。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| Android | `RhythmDesk-Android-1.74.apk`，包名 `org.rhythmdesk.app`，versionCode 174，versionName 1.74 |
| Windows 11 | `RhythmDesk-Win11-1.74.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.74.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.74.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.74.zip`，从站点的「离线使用」进入，联网看到 1.74 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

#### 安卓包的生成与签名

- **生成**：以 1.73 APK 为基础，替换 `assets/index.html`、`AndroidManifest.xml` 和 `classes2.dex`（18044 字节，含 Inbox、App、Share、SharedFiles），共 21 个条目。其余 18 个条目（包括 `classes.dex`）与 1.73 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-Android-1.74.apk | `960c1bcf953ba4cbb09d356dab8603c6a4a544de03b062d543f39cc00d3afcea` |
| RhythmDesk-Win11-1.74.zip | `e55ebd03b5beb0c248f6a98fb5f016ea89c9acf254c57d60247ff4a842410366` |
| RhythmDesk-iPhone-Web-1.74.zip | `ce928a263afb9bc7e09474b3d7c977a6af5bb3c5f374c46a6ce199472cd56399` |
| RhythmDesk-iPhone-Offline-1.74.html | `adae2294e7c5236555185e361e873ae5cbe043144ecb7a4e9bd01b29f41a8e2f` |
| RhythmDesk-iPhone-Offline-PWA-1.74.zip | `8b60fd559f10ed6476f5f93cdb0906e311e52e295b62d37cc4792ea69cf7e842` |

### 复测记录

| 实际操作或检查 | 结果 |
| --- | --- |
| `build_inbox.py` 编译两次 | 结果相同；javac 开 `-Xlint:all -Werror` 无警告 |
| `SharedFilesTest.java`：文件名清理与截短（含中文、表情符号）、路径解析（拒绝 `..`、多余路径段、错误编号、不存在的文件）、过期清理 | 41 项全部通过 |
| `android_manifest.py` 重新编码 1.72 和 1.73 的清单 | 都与原文件逐字节相同 |
| 解码 1.74 清单 | `application` 带 `android:name=".App"`；`provider` 的属性按资源 ID 排序；`.Main`、`.Inbox` 不变 |
| 与 1.73 APK 逐条目对比 | 只有清单、页面和 `classes2.dex` 改变；`classes.dex` 不变 |
| 签名校验（apksig、`verify_v2.py`） | 有效，证书与之前各版相同 |
| Chromium 中在 `https://rhythmdesk.invalid/` 载入 APK 页面，模拟 `rhythmDeskShare`，从「⋯」菜单分享 | 接口收到文件名「分享 测试 ✓.rhythm.json」、能读回为同一鼓谱的文本、标题「分享鼓谱」；没有弹出保存窗口 |
| 从谱库卡片菜单分享 | 同上 |
| 接口返回 `false`、接口抛错 | 改为保存；保存的文本与要分享的文本相同；提示「请将鼓谱文件发给对方…」 |
| 切换到英文后分享 | 标题为「Share score」 |
| 没有接口（相当于 1.73 外壳） | 与 1.73 相同：保存文件 |
| Win11 页面、iPhone 离线单文件分享 | 与 1.73 相同：保存文件 |
| 同一测试在 1.73 安卓页面上运行 | 失败（接口没有被调用），说明测试能发现原问题 |
| `editor174.e2e.cjs`、`editor173`、`editor172` 和 1.60–1.71 全部回归，以及 `interaction174`、`playback174`、`tempo174`、`offline174` | 全部通过 |

**未实测**：

- 没有在安卓手机或模拟器上安装测试。本环境不能运行安卓系统，外壳部分只做了上面的编译、清单和电脑上的检查。
- 页面能否拿到 `rhythmDeskShare`，取决于接口在页面载入前加上。这是按 WebView 的工作方式推断的，没有在真机上验证。拿不到时，「分享鼓谱…」会像 1.73 一样保存文件，不会出错。
- 新清单同样没有用 aapt2 等官方工具检查（理由见 1.73 记录）。

**请在真机上验收**：

1. 覆盖安装 1.73，确认桌面图标照常打开、谱库还在。
2. 在谱库卡片菜单和编辑器「⋯」菜单分别点「分享鼓谱…」，应出现系统分享面板，其中没有 RhythmDesk 自己。
3. 分别发到微信、QQ、邮件，确认对方收到的文件名和内容。
4. 在对方手机上用 RhythmDesk 打开收到的文件。

**出问题时**：

- 点了只出现保存窗口：页面没有拿到 `rhythmDeskShare`，需要改为更早加入接口，或加入后重新载入页面。
- 对方收到的文件打不开：检查接收的应用是否把文件名或内容改了。
- 安装失败：系统不接受新清单，需要在装有 Android SDK 的电脑上用 aapt2 检查。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的 `Android/app.js`；`guide-entries.json` 本轮也改了，备份里有对应文件时一并覆盖。
3. 把 `android/shell`（`src` 与 `test`）以及 `tools/android_manifest.py`、`tools/build_inbox.py` 放进备份。重建 APK 时按下面的命令加入 `classes2.dex` 和新清单。
4. 把五个 1.74 成品放入 `releases`。
5. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/build_inbox.py android/shell/src android.jar r8.jar classes2.dex        # 外壳新增的类（Android SDK 34 的 android.jar，r8 8.13.25）
python3 tools/android_manifest.py 1.74 AndroidManifest.xml                             # 清单
python3 tools/repack_apk.py RhythmDesk-Android-1.73.apk android/index.html unsigned.apk 1.74 \
     --manifest AndroidManifest.xml --add classes2.dex=classes2.dex
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.74.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.74.apk
```

测试命令见 README 的 Tests 一节。

---

## 附：1.73 接续记录

2026 年 12 月 9 日。1.73 在 1.72 上修改。

内容：安卓版可以从其他应用直接打开鼓谱。在微信、QQ、文件管理等应用里，对鼓谱文件点「用其他应用打开」或「分享」，选择 RhythmDesk，鼓谱就作为新鼓谱加入本地谱库并打开。Win11 和 iPhone 版功能不变，它们的「导入」改用与安卓接收相同的函数。

逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》第十五节。

### 怎样使用

1. 在微信、QQ、文件管理、网盘等应用里找到鼓谱文件（`.rhythm.json`）。
2. 点「用其他应用打开」（有的应用叫「打开方式」），或点「分享」。
3. 在系统列出的应用中选择 RhythmDesk。
4. RhythmDesk 打开；如果已经开着，就回到前台。鼓谱作为新鼓谱加入本地谱库并打开，状态栏显示「已打开《鼓谱名》。」

- 一次分享多个文件时，全部加入谱库，最后一个保持打开。
- 文件不是鼓谱时只显示提示，不会加入谱库。
- 不需要给 RhythmDesk 存储权限。发送文件的应用只临时允许 RhythmDesk 读取这一个文件，这就是系统的「打开权限」。

**RhythmDesk 出现在哪些列表里**：

| 操作 | 文件类型（MIME） |
| --- | --- |
| 用其他应用打开（VIEW） | `application/json`、`text/json`、`application/octet-stream`、`text/plain` |
| 分享一个或多个文件（SEND、SEND_MULTIPLE） | `application/json`、`text/json`、`application/octet-stream` |

分享不包括 `text/plain`，否则任何应用分享一段文字时都会出现 RhythmDesk。各应用给 `.rhythm.json` 标的类型不同；如果某个应用的列表里没有 RhythmDesk，要先查它用的类型，再加进清单。

### 安卓外壳的改动

原来的 `classes.dex`（`Main` 和 `Chrome` 两个类）没有源码。本轮没有修改，也没有反汇编，它与 1.72 逐字节相同。新加的部分如下。

- **接收界面 `org.rhythmdesk.app.Inbox`**：
  - 源码在 `android/shell/src/org/rhythmdesk/app/Inbox.java`。
  - 用 `tools/build_inbox.py` 编译成 `classes2.dex`：javac 生成 Java 8 字节码，D8 转成 dex，最低 API 26。
  - Android 8.0 起系统原生加载多个 dex，不需要额外的库。
- **清单**：`tools/android_manifest.py` 生成二进制 `AndroidManifest.xml`。
  - 它先逐字节重建 1.72 的清单作为核对，再加入 `.Inbox`。
  - `.Inbox` 的设置：透明无标题，允许其他应用调用（`exported`），不进最近任务（`excludeFromRecents`、`noHistory`）。
  - 三个 intent-filter：VIEW、SEND、SEND_MULTIPLE，都带 DEFAULT 类别。
  - 桌面图标的入口 `.Main` 不变。
- **打包**：`tools/repack_apk.py` 新增两个参数。
  - `--manifest`：换入完整的清单。
  - `--add`：加入 `classes2.dex`，放在 `classes.dex` 之后。

#### 文件怎样交给编辑器

编辑器的 WebView 在不能修改的 `Main` 里，所以 Inbox 不能直接调用它。不过，同一个 App 进程里的两个 WebView，以同一个地址 `https://rhythmdesk.invalid/` 载入页面时，共用网页存储。传递分四步：

1. Inbox 读取其他应用交来的文件（一个、多个或只有一段文字），每个文件读成 Base64，单个上限 32 MB。
2. Inbox 在同一地址用一个不显示的 WebView 载入很小的写入页面。写入页面把文件存进 IndexedDB 数据库 `rhythmdesk-inbox`，再在同名的 BroadcastChannel 上通知。
3. Inbox 像点桌面图标一样启动编辑器（编辑器已在运行时回到前台），然后关闭自己。如果 15 秒内没写完，也会打开编辑器。
4. 编辑器页面在加载完成、回到前台、收到通知时，取出并删除等待的文件，逐个交给与「导入」相同的函数 `openScoreText()`。

### 涉及的源码

- **`android/shell/src/org/rhythmdesk/app/Inbox.java`**（新增）：接收界面和写入页面。
- **`android/source/bridge.js`**（安卓专用的页面代码）：
  - 取出文件并打开，打开前关闭已打开的弹窗；
  - 同时触发的几次检查合并执行，每个文件只打开一次。
- **`source/ui/app.js`**（各平台共用）：「导入」的处理拆出 `openScoreText(text)`，导入和接收共用。
- **`source/ui/i18n.js`**：新增提示 `msg.receiveFailed`（中英文），并更新关于页「本版更新」。
- **安卓说明书**：`android/source/guide-entries.json` 中「保存鼓谱／下载备份／分享」一条（中英文）补充了接收方法。
- **工具**：
  - `tools/patch173.py`：页面补丁，同时修改 `android/source`；
  - `tools/android_manifest.py`、`tools/build_inbox.py`：新增；
  - `tools/repack_apk.py`：新增上面两个参数。
- 安卓页面仍有两条生成路径，两者逐字节相同：
  - 用 `patch173.py` 直接修改 1.72 APK 页面；
  - 用 `build_android_page.py` 从 1.73 源码重建。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| Android | `RhythmDesk-Android-1.73.apk`，包名 `org.rhythmdesk.app`，versionCode 173，versionName 1.73 |
| Windows 11 | `RhythmDesk-Win11-1.73.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.73.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.73.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.73.zip`，从站点的「离线使用」进入，联网看到 1.73 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

#### 安卓包的生成与签名

- **生成**：以 1.72 APK 为基础，替换 `assets/index.html` 和 `AndroidManifest.xml`，新增 `classes2.dex`（8704 字节），共 21 个条目。其余 18 个条目（包括 `classes.dex`）与 1.72 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-Android-1.73.apk | `14ac8acdf1844907ecfaf3ea65a4f428fb94ea95550b4e78878da33f4736d3e1` |
| RhythmDesk-Win11-1.73.zip | `f0d58a8fd053f973d4dd44f623f3ea3d352fc26b7345bd52a3843c5fda5bf0a5` |
| RhythmDesk-iPhone-Web-1.73.zip | `6b5001be51cb85b093e6adf850dc3bd1e343c0638be44403a14b77a70c61d960` |
| RhythmDesk-iPhone-Offline-1.73.html | `37838e13e28a4b16d8b77e34ed39e4446a97064b461264fd1952009bf0d636da` |
| RhythmDesk-iPhone-Offline-PWA-1.73.zip | `ff78d5309dbc6d4fc14861444b326c5f3a4f87f53a2f0b89ca169458080c7d2c` |

### 复测记录

| 实际操作或检查 | 结果 |
| --- | --- |
| 用 `android_manifest.py` 重新编码 1.72 清单 | 与 1.72 APK 中的清单逐字节相同 |
| 解码新清单 | 包名、`.Main` 不变，版本为 173／1.73；`.Inbox` 的属性按资源 ID 排序，三个 intent-filter 与设计一致 |
| `build_inbox.py` 编译两次 | 结果相同；javac 开 `-Xlint:all -Werror` 无警告；dex 含 `Inbox`、`Inbox$1`、`Inbox$Bridge` 三个类 |
| 与 1.72 APK 逐条目对比 | 只有清单和页面改变，新增 `classes2.dex`；`classes.dex` 不变 |
| 签名校验（apksig、`verify_v2.py`） | 有效，证书与之前各版相同 |
| Chromium 中在 `https://rhythmdesk.invalid/` 载入写入页面（取自 Inbox.java）和 APK 页面；编辑器开着时投递一个中文标题的鼓谱 | 立即加入谱库并打开，提示「已打开《分享的鼓谱 ✓》。」；重新载入后仍在谱库 |
| 编辑器关着时投递两个文件，再打开编辑器 | 两个都加入谱库，打开最后一个 |
| 先打开速度弹窗，再投递，然后让页面回到前台 | 弹窗关闭，鼓谱打开 |
| 投递读不到内容、不是 JSON、不是鼓谱的文件 | 分别提示，谱库数量不变 |
| 两次同时投递 | 每个文件只打开一次 |
| Win11 页面、APK 页面、iPhone 离线单文件上导入好文件和坏文件 | 与 1.72 相同 |
| `editor173.e2e.cjs`、`editor172` 和 1.60–1.71 全部回归，以及 `interaction173`、`playback173`、`tempo173`、`offline173` | 全部通过 |

**未实测**：

- 没有在安卓手机或模拟器上安装测试。本环境不能运行安卓系统，接收界面和清单只做了上面的离线检查。
- 没有用 aapt2 等官方工具检查新清单：下载并运行 aapt2 的步骤被本环境的安全检查拦截，没有执行。
- `Main` 载入编辑器的地址 `https://rhythmdesk.invalid/` 是从 `classes.dex` 的字符串里读到的。用 baksmali 反汇编 `classes.dex` 核对调用方式的步骤同样被拦截，没有执行。

**请在真机上验收**：

1. 覆盖安装 1.72，确认桌面图标照常打开、谱库还在。
2. 在微信、QQ、文件管理里对 `.rhythm.json` 文件分别「用其他应用打开」和「分享」，编辑器开着和关着各试一次。
3. 一次分享多个文件。
4. 分享一个不是鼓谱的 JSON 文件，应只显示提示。

**出问题时**：

- 列表里没有 RhythmDesk：查看那个应用给文件标的 MIME 类型。
- 选择后编辑器打开了，但没有出现鼓谱：检查两个 WebView 是否共用存储。
- 安装失败：说明系统不接受新清单，需要在装有 Android SDK 的电脑上用 aapt2 检查。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的 `Android/app.js`。`bridge.js` 和 `guide-entries.json` 本轮也改了，备份里有对应文件时一并覆盖。
3. 把 `android/shell/src` 以及 `tools/android_manifest.py`、`tools/build_inbox.py`、`tools/repack_apk.py` 放进备份。备份的 `rebuild.py` 不知道 `classes2.dex` 和新清单，重建 APK 时按下面的命令加入。
4. 把五个 1.73 成品放入 `releases`。
5. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/build_inbox.py android/shell/src android.jar r8.jar classes2.dex        # 接收界面（Android SDK 34 的 android.jar，r8 8.13.25）
python3 tools/android_manifest.py 1.73 AndroidManifest.xml                             # 清单
python3 tools/repack_apk.py RhythmDesk-Android-1.72.apk android/index.html unsigned.apk 1.73 \
     --manifest AndroidManifest.xml --add classes2.dex=classes2.dex
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.73.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.73.apk
```

测试命令见 README 的 Tests 一节。

---

## 附：1.72 接续记录

2026 年 12 月 4 日。1.72 在 1.71 上修改，Win11、安卓和 iPhone 三个版本改动相同。

内容：在手机或平板上点速度弹窗的 BPM 数字输入时，弹窗移到屏幕上方，不再被输入键盘遮住。

逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》第十四节。

### 问题和原因

在安卓版的小节速度弹窗里点 BPM 数字输入时，输入键盘从屏幕下方弹出，盖住了弹窗的下半部分（精调行和「取消／完成」）。

**原因**：安卓外壳的 AndroidManifest.xml 没有设置 `windowSoftInputMode`，界面是标题栏加一个 WebView。键盘弹出时：

- 窗口不缩小，WebView 的页面大小不变；
- 页面的可见区域（`visualViewport`）也不变，页面拿不到键盘高度；
- 弹窗仍在屏幕中间，约 281 px 高，下半部分落在键盘下面。

外壳的 `classes.dex` 在这里无法重新编译，所以改在页面里处理。弹窗代码在三个平台共用的 `tempo-editor.js` 中，iPhone 和 Win11 触屏设备也一起受益。

### 现在的行为

**适用范围**：整谱、轨道、小节、横线组四种速度弹窗。

**什么时候上移**：

- 用手指（或触控笔）点 BPM 输入框时上移。
- 手机、平板等触屏设备上，输入框获得焦点时也上移。
- 鼠标点击不移动，电脑上的行为与 1.71 相同。
- 移动在这次点按结束后才进行，点按仍然落在输入框上，键盘照常弹出。

**移到哪里**：屏幕顶部（距上边 8 px），水平居中。

**能放下多高**：

| 情况 | 弹窗可用高度 |
| --- | --- |
| 浏览器报告了键盘（iPhone Safari、安卓 Chrome：可见区域变小） | 可见区域高度减去上下各 8 px |
| 没有报告（安卓 App） | 按常见键盘估计：竖屏键盘占页面 45%，横屏占 60%，弹窗用键盘上方剩下的高度 |

- **竖屏手机**：弹窗完整显示在键盘上方。
- **横屏手机**：弹窗变短，可上下滑动，并自动滚到 BPM 一行（−、输入框、+）完整可见的位置。输入后按键盘上的回车即可保存。
- **转屏、键盘高度变化**：自动重新计算。

**什么时候回去**：弹窗关闭前一直留在上方，收起键盘也不移回。这是有意的：用户点「完成」时，输入框失去焦点、键盘收起，如果弹窗此时移回中间，手指下的按钮可能变成别的按钮，造成误点。

### 涉及的源码

- **`source/ui/tempo-editor.js`**（各平台共用）：
  - 新增 `keepAboveKeyboard(panel, input, keep)` 和四个常量：`KEYBOARD_GAP`（8 px）、`KEYBOARD_SHARE`（竖屏 0.45／横屏 0.6）、`KEYBOARD_REPORTED`（0.85）、`KEYBOARD_MIN_ROOM`（96 px）。
  - `openTempoEditor()` 最后调用 `keepAboveKeyboard(panel, input, controls)`。
  - 监听 `visualViewport` 的 resize／scroll 和窗口 resize，弹窗关闭时全部移除。
- **说明书**（中英文）「整谱与局部速度」一条，以及关于页「本版更新」。
- **安卓 `app.js`**：只改了诊断文件里的两处版本号。
- 安卓页面仍有两条生成路径：用 `tools/patch172.py` 直接修改 1.71 APK 页面，以及用 `tools/build_android_page.py` 从 1.72 源码重建。两者逐字节相同。

**以后如果能改安卓外壳**：可在清单的 activity 上加 `android:windowSoftInputMode="adjustResize"`。只改二进制清单，不用重新编译 DEX，但要在真机上确认 WebView 随之变矮。之后页面会变矮，`keepAboveKeyboard()` 自动按「已报告」处理，页面代码不用改。

**其他输入弹窗**：循环次数、重命名、新建鼓谱、曲目介绍、导出时长这些弹窗本轮没有改。如果它们也被键盘挡住，可以同样调用 `keepAboveKeyboard(弹窗, 输入框)`。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| Android | `RhythmDesk-Android-1.72.apk`，包名 `org.rhythmdesk.app`，versionCode 172，versionName 1.72 |
| Windows 11 | `RhythmDesk-Win11-1.72.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.72.zip`，需上传到原托管站点（地址见 1.70 记录） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.72.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.72.zip`，从站点的「离线使用」进入，联网看到 1.72 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。

#### 安卓包的生成与签名

- **生成**：以 1.71 APK 为基础，只替换 `assets/index.html`，并把二进制清单中的 versionCode／versionName 改为 172／1.72。其余 18 个条目与 1.71 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与之前各版相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-Android-1.72.apk | `45fc819e24525748f5a947a32a31f9569c5c6dc80ef5501b633a662e1e5de769` |
| RhythmDesk-Win11-1.72.zip | `7fcda649dcb3cb06165b71be6dce9563127e949ab81103e48d4f64403f955b36` |
| RhythmDesk-iPhone-Web-1.72.zip | `a71081cf299250b9e6638da23ee1b9f91178193c3c18ca8bae5b153db3247554` |
| RhythmDesk-iPhone-Offline-1.72.html | `b06fd4b54c0dda115cf13ef0856e4624819af65a1d1eabae71d3a02dbb619e79` |
| RhythmDesk-iPhone-Offline-PWA-1.72.zip | `01e5ce4fc51f73a9663ec3164e3beb1010b187d16bbcbcb5c44627251aca81c9` |

### 复测记录

| 实际操作或检查 | 结果 |
| --- | --- |
| Chromium 模拟手机竖屏（412×860，触摸）：打开小节速度弹窗 | 弹窗在 290–570 px，下半部分落在估计的键盘区域（473 px 以下）里，与问题一致 |
| 同上，点 BPM 输入框 | 输入框获得焦点；弹窗移到 8–289 px，水平居中，高度不变，在键盘上方 |
| 页面变矮到 430 px 和 200 px（模拟报告了键盘） | 弹窗留在顶部；200 px 时缩短为 184 px，BPM 一行仍完整可见 |
| 页面恢复原高（键盘收起），再点一次输入框，输入 180.125 后点「完成」 | 弹窗不移回；保存为 180.125÷120 的比例 |
| 关闭后再打开整谱速度弹窗 | 新弹窗在原来的位置；点输入框后同样上移 |
| 横屏（860×360）、以及竖屏上移后转为横屏 | 弹窗缩短到 128 px，BPM 一行完整可见；输入 96 后按回车保存 |
| 页面放大一倍（可见区域变为 430 px） | 弹窗放进可见区域，可用高度 414 px |
| 电脑（1280×800，鼠标）点输入框 | 弹窗不移动；回车保存 |
| 同一测试在 1.71 页面上运行 | 失败（弹窗仍在 289 px 处），说明测试能发现原问题 |
| Win11 页面、APK 内页面、iPhone 离线单文件上跑 `editor172.e2e.cjs`，以及 1.60–1.71 全部回归 | 全部通过 |
| 安卓页面与浏览器页面的播放跟随轨迹和循环规则（`playback172.cjs`） | 一致 |
| iPhone 离线包 service worker：安装、坏缓存拒绝、升级、离线启动、1.72 校验（`offline172.cjs`） | 通过 |

**未实测**：这次没有在安卓手机、iPhone Safari 和 Windows 本机上实测。安卓 App 里键盘高度是估计值，建议在真机上竖屏、横屏各试一次。如果大字号键盘或平板悬浮键盘仍有遮挡，可以调大 `KEYBOARD_SHARE`。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的 `Android/app.js`。
3. 把五个 1.72 成品放入 `releases`。
4. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/repack_apk.py RhythmDesk-Android-1.71.apk android/index.html unsigned.apk 1.72
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.72.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.72.apk
```

测试命令见 README 的 Tests 一节。

---

## 附：1.71 接续记录

2026 年 12 月 4 日。1.71 在用户提供的 1.70 Win11 包和 1.70 安卓 APK 上修改，两个平台改动相同。

内容：速度比例只在手动调整时锁定；新增「小数点后三位」精调；新增 8/8、12/8 拍号；拍号按钮缩小后排成一行。

1.70 的原始接续记录附在本文末尾（下一个附录）。逐段的修改前／修改后代码见《RhythmDesk-交接文档-1.59至1.78.txt》第十三节。

### 这一版怎样调速

#### 律动（Swing）面板

整谱仍为 20–360 BPM，各控件作用如下：

- **主滑轨**：按整数 BPM 移动，小数部分保留。例如 120.457 拖到 200 时为 200.457。
- **「小数点后三位」一行**：
  - −0.001／+0.001 按钮每次改变 0.001 BPM。按住 0.4 秒后，每 60 毫秒连续调整一次。
  - 中间的滑轨直接选择 .000–.999，整数部分不变。
  - 一次按住或一次拖动只算一个撤销步骤。
- **BPM 数字**：点它仍可输入最多三位小数。
- **两侧 −／＋**：仍然每次改变 1 BPM。

#### 局部速度弹窗

轨道、小节和横线组的速度弹窗也有同样的「小数点后三位」一行。这一行只改输入框，点「完成」才保存。

#### 比例锁定规则

**锁定**：手动调整某个小节（或轨道、横线组）的速度并点「完成」时，立即锁定它与当时整谱速度的比例。

**同步**：之后无论调整整谱，还是调整其他小节，它都按这个比例同步变化，直到再次手动调整它。

**例子**：

1. 整谱 120 时，把小节设为 180.125，锁定比例 1.5010416…。
2. 整谱升到 360 时，该小节为 540.375 BPM。
3. 整谱调回 120 时，该小节仍为 180.125 BPM。

**为什么不会累积误差**：比例按原始数值保存，不经四舍五入。只有显示时才取三位小数，所以反复调整不会累积误差。

**不改数值直接点「完成」**：不算手动调整，不写入任何东西，也不产生撤销步骤。

- 1.70 中，这样做会把继承来的比例写成这个小节自己的比例。之后轨道调速时，它就不再跟随。
- 1.71 去掉了这个行为。

### 新拍号

顶栏新增两个拍号：

- **8/8**：每组 8 个等长格，与 7/8 同类。
- **12/8**：每小节 4 组、每组 3 格，与 6/8、9/8 同类。

12/8 的组也可以使用 Swing。律动面板的选项改为「6/8、9/8 和 12/8 也使用 Swing 时值」。

12 个拍号按钮始终排在一行。屏幕较窄时，数字和斜线等比缩小：

| 屏幕宽度 | 数字字号 |
| --- | --- |
| 390 px 宽手机 | 约 10.9 px（与 1.70 相同） |
| 320 px 宽手机 | 约 8.5 px |
| 平板和横屏 | 不缩小 |

### 计时、精度和文件格式

#### 涉及的源码

- **`source/ui/tempo-editor.js`**（各平台共用）：
  - `apply()` 在数值未改时直接关闭。
  - 新增 `fineTempoControls()` 和 `fineStepButton()`。
  - 律动面板主滑轨改为整数步进。
  - 安卓版有自己的 `app.js`，为了不改动它，这里用 `MutationObserver` 跟随 `syncTempo()` 写出的 BPM 文字，同步主滑轨（取整数部分）和精调行。
- **`source/ui/model.js`**：
  - 加入 8/8、12/8 两个拍号。
  - 整谱、小节、横线组或定时组中只要用到这两个拍号，鼓谱就保存为**谱文件格式 12**。
  - 1.70 及更早版本打开格式 12 的文件时会提示版本不支持。
  - 其余规则不变：整谱使用非整数 BPM 时为格式 11，有局部比例时为格式 10。
- **`source/ui/style.css`**：每个拍号按钮是一个尺寸容器（`container-type: inline-size`），字号和斜线长度用 `cqi` 单位随按钮宽度缩小。
  - 需要 Chrome／Edge／安卓 WebView 105 以上或 Safari 16 以上。
  - 更旧的内核会忽略这些规则，按钮仍在一行，数字保持原字号。
- **安卓 `app.js`**：只改了诊断文件里的两处版本号。

#### 安卓页面的拆分源码

APK 内的 `assets/index.html` 由以下部分组成：

- Win11 的 `build_ui.render()`；
- 安卓 `app.js`；
- 6 条安卓说明书条目；
- 内嵌的 `sounds/recorded-samples.js`；
- 系统保存窗口桥接脚本。

这些部分现在拆分保存在代码仓库的 `android/source/`，可以用 `tools/build_android_page.py` 重新拼装。两项核对：

- 它能从 1.70 源码逐字节重建 1.70 APK 中的页面。
- 1.71 页面有两条生成路径：用补丁直接修改 APK 页面，以及从 1.71 源码重建。两者逐字节相同。

### 交付与签名

| 平台 | 交付文件 |
| --- | --- |
| Android | `RhythmDesk-Android-1.71.apk`，包名 `org.rhythmdesk.app`，versionCode 171，versionName 1.71 |
| Windows 11 | `RhythmDesk-Win11-1.71.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | `RhythmDesk-iPhone-Web-1.71.zip`，需上传到原托管站点（见下文） |
| iPhone／电脑离线单文件 | `RhythmDesk-iPhone-Offline-1.71.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `RhythmDesk-iPhone-Offline-PWA-1.71.zip`，从站点的「离线使用」进入，联网看到 1.71 离线校验完成后即可离线重开 |

**托管站点**：这次没有部署。在线版需要上传到原站点，地址见 1.70 记录。

#### 安卓包的生成与签名

- **生成**：以 1.70 APK 为基础，只替换 `assets/index.html`，并把二进制清单中的 versionCode／versionName 改为 171／1.71。其余 18 个条目与 1.70 APK 逐字节相同。
- **签名**：使用原安卓签名私钥，APK Signature Scheme v2。
- **证书**：CN=RhythmDesk Android Releases，SHA-256 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`，与 1.70 相同，可直接覆盖安装。
- **校验**：apksig 2.3.0 和独立脚本 `tools/verify_v2.py` 都确认签名有效、内容摘要一致、对齐正确。

#### SHA-256

| 文件 | SHA-256 |
| --- | --- |
| RhythmDesk-Android-1.71.apk | `70f8e061f06a43213d8cd2189392c4356355df8bb1727c42ceb812d5aa186d82` |
| RhythmDesk-Win11-1.71.zip | `2011edc2cf3265efea023376a7253e9ac97e964844dba9b6c9b2cf1e83a31919` |
| RhythmDesk-iPhone-Web-1.71.zip | `3f6f35647cfd29435260fde58fffaf0fcc66b39de6d158a8ccd4dc082e57fe21` |
| RhythmDesk-iPhone-Offline-1.71.html | `8f8a7daee99fe7cd55fc5a1fda604960cabbb1446e82e69700fc28e4ee7409d5` |
| RhythmDesk-iPhone-Offline-PWA-1.71.zip | `a53e0140dc448a7bd51aff2fd9b96dea0e3a7f29dbbe50c50743496351219011` |

### 复测记录

| 实际操作或检查 | 结果 |
| --- | --- |
| 整谱 97.3 时把小节设为 123.457，再做 5000 次随机整谱变化；每次另调一个小节并存取文件；最后调回 97.3 | 锁定比例逐位不变，显示回到 123.457（`tempo171.cjs`） |
| Chromium 真实页面：整谱 120、小节 180.125，再用各种控件调整整谱：−／＋、精调按钮（单点、按住 1 秒、键盘 Enter）、小数滑轨、整数主滑轨，再撤销 | 小节比例始终为 180.125÷120。按住 1 秒连续 11 步，记为一个撤销步骤。调回 120 时显示 180.125 |
| 在继承速度的小节和已锁定的小节上，打开弹窗、不改数值点「完成」 | 不写入，不产生撤销步骤。之后轨道调到 90 时，继承小节跟随，锁定小节保持 |
| 弹窗精调 +0.001 两次、−0.001 一次，拖小数滑轨到 .875，再输入 361.5 后点「完成」 | 输入框依次为 360.251、360.875，精调行跟随输入；保存后锁定新比例 361.5÷240 |
| 点 8/8、12/8、6/8 按钮 | 分别得到 [8,8]、[3,3,3,3]、[3,3]，文件格式依次为 12、12、3，读回一致 |
| 在小节拍号、横线组拍号和定时组中使用 8/8、12/8 | 都保存为格式 12，读回一致 |
| 拍号按钮在 300–1920 px 宽、竖屏和横屏共 14 种尺寸下显示 | 全部一行，全部在屏幕内，数字不出按钮 |
| Win11 页面、APK 内页面、iPhone 离线单文件上跑上述页面测试，以及 1.60–1.68 全部回归 | 全部通过 |
| 安卓页面与浏览器页面的播放跟随轨迹和循环规则（`playback171.cjs`） | 一致 |
| iPhone 离线包 service worker：安装、坏缓存拒绝、升级、离线启动、1.71 校验（`offline171.cjs`） | 通过 |

**未实测**：这次没有在安卓手机、iPhone Safari 和 Windows 本机上实测。精调按钮按住连续调整的手感，以及 320 px 宽手机上拍号按钮的可读性，建议在真机上看一下。

### 从备份接续

用户的全平台备份（`rebuild.py`、`verify.py`、`backup.py`、`releases`、`verification` 等）不在这次收到的文件里，本轮没有改动它们。

**同步到备份**：

1. 把 `RhythmDesk-Win11/source`（含 `ui`、`tests`、`iphone-offline`、`build_web.py`）覆盖到备份中的对应位置。
2. 把安卓 `android/source/app.js` 覆盖到备份的 `Android/app.js`。
3. 把五个 1.71 成品放入 `releases`。
4. 运行 `python -B verify.py --rebuild` 和 `python -B backup.py`。

**在代码仓库中重建**：

```sh
python3 RhythmDesk-Win11/source/build_ui.py                                          # Win11 页面
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html # 安卓页面
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads   # iPhone 三件
python3 tools/repack_apk.py RhythmDesk-Android-1.70.apk android/index.html unsigned.apk 1.71
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.71.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.71.apk
```

测试命令见 README 的 Tests 一节。

---

## 附：1.70 接续记录（原文）

### Rhythm Desk 鼓谱工作台 1.70 开发接续记录

2026 年 12 月 4 日。接手开发请从本包的 1.70 源码开始。1.69 的签名与交付清单、横屏布局、符头检验和部署记录保存在 `history/1.69`，更早的原始开发资料在 `history`。

#### 这一版怎样调速

整谱保持 20–360 BPM。在底部「律动（Swing）」面板点 BPM 数字，可直接输入最多三位小数。两侧的 −／＋ 每次改变 1 BPM，并保留已有小数。轨道菜单、小节线菜单，以及横线组拍号旁的速度数字，都能单独设置对应的速度。没有单独设置的组继承轨道速度，没有单独设置的轨道继承整谱速度。

小节会记住相对于整谱的比例。例如整谱 120、小节 180.125，整谱升到 360 时小节为 540.375，降回 120 时恢复到 180.125。慢速小节同样保持比例，在整谱靠近 20 时可以低于 20。同一小节中各组已有不同速度时，打开「本小节速度」会看到「多种速度」。直接点「完成」保留各组原值，输入新值后点「完成」会统一该小节的各组。

#### 计时、精度和文件格式

- `source/ui/model.js` 统一处理继承、速度比例、三位小数显示和文件校验。单独编辑局部速度时，保存「输入 BPM ÷ 当前整谱 BPM」的原始数值。局部输入范围沿用既有谱文件能表示的比例（1/18 至 18 倍），随整谱值换算。播放中没有绝对 360 BPM 的局部截断。
- `source/ui/audio.js` 与音频导出共用按局部比例换算的音符时值。整谱即时调速仅在已排程的声音之后切换公共时钟，也把相同时钟传给播放光标。调整单个小节、横线组或轨道仍沿用原有的结构编辑流程。
- `source/ui/tempo-editor.js` 是安卓和其余平台共用的精确输入界面。确认已显示的数值会保留存储的完整比例。仅在输出标签和输入框上取三位小数。
- 多平台读取既有鼓谱。整谱使用非整数 BPM 时保存为谱文件格式 11，应使用 1.70 或更新版本打开。整谱使用整数的文件沿用原有按功能选择版本的规则。原有第 10 版谱中的局部比例可以直接使用。
- `source/ui/app.js` 与 `Android/app.js` 分别保留浏览器和原生 WebView 的文件操作及跟随处理，打包时共同装入速度模块。

#### 交付与签名

| 平台 | 交付文件或地址 |
| --- | --- |
| Android | `releases/RhythmDesk-Android-1.70.apk`，包名 `org.rhythmdesk.app`，versionCode 170 |
| Windows 11 | `releases/RhythmDesk-Win11-1.70.zip`，保留目录结构解压，从 RhythmDesk.exe 启动 |
| iPhone／电脑在线版 | （私密站点，地址见私密备份中的 1.70 交接记录） ，托管包为 `releases/RhythmDesk-iPhone-Web-1.70.zip` |
| iPhone／电脑离线单文件 | `releases/RhythmDesk-iPhone-Offline-1.70.html`，已内嵌编辑器和音色 |
| iPhone 主屏幕离线版 | `releases/RhythmDesk-iPhone-Offline-PWA-1.70.zip`，从原私密站点的「离线使用」进入，联网看到 1.70 离线校验完成后即可离线重开 |

原安卓签名私钥材料在 `private/RhythmDesk-Android-signing.pem`，单独证书在 `private/RhythmDesk-Android-certificate.pem`。证书 SHA-256 为 `7ecbf586d6ad73d42da06c773c586fe1384e4ab346d9cc6cadce347769a4b74f`。新包已验证原 APK v2 签名身份，1.69 与 1.70 的原生 DEX 相同。签名私钥仅在私密开发备份中交接。站点维持仅所有者可访问，发布信息见 `verification/site-release.json`。22 个站点运行文件与下载的在线包逐字节一致。

#### 复测记录

| 实际操作或检查 | 结果 |
| --- | --- |
| Chromium 新建 4/4 测试谱，整谱 120，小节 180.125，再把整谱升到 360 | 两组均显示 540.375，再开小节弹窗仍读到 540.375 |
| 整谱设为 120.001，刷新后从文件夹重开草稿，再调回 120 | 重开时两组均显示 180.127，调回后均为 180.125 |
| 两个横线组分别设为 180.125、60.125，打开小节菜单直接点「完成」 | 提示「多种速度」，两个局部值均保留 |
| 整谱降至 20，撤销，再升至 360 | 降速时分别为 30.021、10.021，撤销恢复为 180.125、60.125，加速后为 540.375、180.375 |
| 输入整谱 360.001 或 120.0001 | 浏览器分别识别为超出范围和超过三位精度 |
| 安卓、Windows、离线单文件里的播放与导出排程 | 同一组在 540.375 BPM 时相邻四等分音符间隔为 30 ÷ 540.375 秒。实际构建脚本中的编排器、光标时钟和音频导出函数通过自动化检查。测试记录发音时刻，未使用手机声卡 |
| 跟随及发布回归 | 自动复测两个循环的衔接、暂停与退出、曲末停留、缩放、离线缓存与校验、签名和二进制重建 |

本次做了真实浏览器操作和安装包内容验证。安卓手机安装、iPhone Safari 实机回放和 Windows 本机启动未在此次测试中执行。

#### 从备份接续

在解压出来的 RhythmDesk 目录运行。此次复建使用 Python 3.12.16 和 Node.js 24.22.3。`requirements.txt` 固定了 Python 构建依赖，资源与 Windows 启动器在 `assets`，启动器工程在 `Windows-launcher-source-from-1.44`，安卓宿主与签名流程在 `Android`。

```sh
python -m pip install -r requirements.txt
python -B rebuild.py --out rebuilt
python -B verify.py --rebuild
```

`rebuild.py` 从本地资源生成五个交付物。`verify.py --rebuild` 在新的临时目录再次构建，逐字节比对当前 `releases` 中的五个文件，再运行回归测试。已记录的测试输出和文件 SHA-256 见 `verification/verify-1.70.txt`。

后续发版时，把相应版本的成品放入 `releases`，同步交接记录后执行 `python -B backup.py`。它会打包源码、原签名、资源、成品和验证记录，并从最终 ZIP 解压后重建。全部文件通过 SHA-256 校验、五个成品逐字节一致后，才把归档保存为对应版本的全平台开发备份。
