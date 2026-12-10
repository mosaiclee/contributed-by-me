"""Generate the RhythmDesk developer handoff document (1.59 -> 1.60 -> … -> 1.68, 1.70 -> 1.71 -> … -> 1.77 -> 1.78).

Usage: python3 make_handoff.py V159_DIR … V168_DIR V170_DIR V171_DIR … V177_DIR V178_DIR OUT.txt  (nineteen version folders, oldest first)
  each Vxxx_DIR holds RhythmDesk-Win11/ (the Win11 package) and index.html (the Android page).
  V172_DIR … V178_DIR also hold android-source/ (android/source), AndroidManifest.xml (binary) and
  tools/repack_apk.py; V173_DIR … V178_DIR hold android-shell/src (the Java shell classes) and
  tools/android_manifest.py, tools/build_inbox.py; V174_DIR … V178_DIR hold android-shell/test.
  V175_DIR … V178_DIR also hold ios/ (index.html, source/, app/), .github/workflows/ios.yml and tools/build_ios_page.py.
  1.69 and 1.70 were made by another developer; V170_DIR is the package and APK page the user supplied.

Every before/after code block is taken from the real files: the edit lists of patch160.py and
patch161.py … patch168.py, patch171.py … patch178.py give the changed passages; their line numbers are looked up in the version before and
after the round. Changes outside the patch lists (version strings, readmes, tests, iPhone files)
are listed from a line diff.
"""
import difflib
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import patch160  # noqa: E402
import patch161  # noqa: E402
import patch162  # noqa: E402
import patch163  # noqa: E402
import patch164  # noqa: E402
import patch165  # noqa: E402
import patch166  # noqa: E402
import patch167  # noqa: E402
import patch168  # noqa: E402
import patch171  # noqa: E402
import patch172  # noqa: E402
import patch173  # noqa: E402
import patch174  # noqa: E402
import patch175  # noqa: E402
import patch176  # noqa: E402
import patch177  # noqa: E402
import patch178  # noqa: E402

V159, V160, V161, V162, V163, V164, V165, V166, V167, V168, V170, V171, V172, V173, V174, V175, V176, V177, V178, OUT = (Path(arg) for arg in sys.argv[1:21])
RULE = '-' * 78
HEAVY = '=' * 78
UI = 'RhythmDesk-Win11/source/ui/'

PROMPT_1 = ('@"RhythmDesk.zip" 该压缩包内有两个平台的软件版本，一个是win11版，一个是安卓版，其中安卓版的签名文件也已经在压缩包中，'
            '请按照要求修改基础操作功能，并同步到这两个平台的后续版本中，优化：在乐器轨道菜单里加入复制本轨道选项，复制内容为包括音符在内的'
            '所有内容，编辑乐谱时，切分按钮不需要清除音符再修改，可以在写入音符状态下直接修改，所有需要双击激活的菜单控制栏也可以同时使用长按'
            '激活，长按激活的时长是1秒，激活后的菜单要避开长按位置防止错按选项')
PROMPT_2 = ('在进行一次优化，此次优化内容如下：1. 在循环区间添加，点击方块向后继续播放时，再次循环几次的按钮功能。'
            '2. 播放时所有轨道都要显示音符播放的位置，显示方式改成一个蓝色方块阔到音符上面。'
            '3. 在编辑菜单音符按钮位置，可以选择长按该音符按钮，切换为锁定该音符点按进行谱子输入该音符模式。'
            '4.此次优化后，将所有优化内容整理汇总成一个文本文档作为交接给其他程序开发人员使用的参考，交接内容为从你初次接手该软件优化到这次'
            '优化为止的所有优化提示词汇总及每段提示词你都做了何种程序修改，要列出修改前那段位置的源程序及修改过后同样位置的程序代码对比。')

SUMMARY_1 = {
    'dup': """在轨道标题「⋯」菜单的「↓ 下移轨道」之后加入「复制本轨道」。
  · model.js 新增 duplicateTrack(doc, track, name)：structuredClone 整条轨道（音符 cells、左右手 hands、
    measures 小节／拍号／切分、tempoRatio 速度、loops 循环、lineBreaks 换行、samples 自定义音色、preset、
    音量／声像／静音／独奏），分配新的唯一 id（t1、t2…），名称加「副本」（重名时加序号「副本 2」…，28 字以内），
    插入到原轨道下方；若原轨道属于 Bell+Drum 配对组，则插入到整个配对组下方。复制出来的 Bell 设为
    bellFor = null（不与任何鼓配对），原配对保持不变。
  · app.js 新增 duplicateTrackWithContent(source)：检查 100 条轨道上限和 640 KiB 采样上限（超出则提示），
    通过 change(...) 执行（可一次撤销），光标移到副本同一位置并滚动显示，状态栏提示。
  · app.js 新增 duplicateTrackName(name)：生成「原名 副本」/「原名 副本 2」…。
  · i18n.js 新增 track.duplicate / track.copySuffix / track.duplicated / track.duplicateLimit /
    track.duplicateBudget（中英文）；说明书「轨道标题「⋯」」条目补充说明。""",
    'split': """切分（♫ 键、数字键 1–4、拍菜单「拆分为…」「切换 3/4 细分」）在已写入音符时直接修改，不再要求先清空。
  · app.js 删除 blockSubdivisionChange()（原先发现蓝框内有音符就弹出「请先清空蓝框内的音符，再更换切分小拍」），
    并去掉 changeTuplet / openSplitMenu / splitBeat 中对它的调用。
  · model.js splitTrackBeat()：被切分的那一格内，旧子格 i 映射到新子格 round(i × 新份数 / 旧份数)，
    其他格位置不变；只有两个音符落到同一格时才计为「重叠」（dropped），由调用方确认后合并。
    原先的规则是「不在新格位上的音符直接删除」。
  · 同时放宽了同类的批量细分（超出提示词字面范围、属于同一类操作）：applyBeatSizes（整谱「所有拍组改为 3/4 细分」）
    去掉「请先清空受影响小节」的拦截；openBulkSplit（小节／轨道／整谱「统一拆分」）去掉「请先清空所选范围」的拦截；
    model.js splitTrackRange() 不再抛错，改为返回 {track, merged}，重叠数交给 confirmBeatSizes 确认。
  · i18n.js 删除不再使用的 bulk.clearFirst / beat.clearBeforeSplit / beat.clearBeforeBulkSplit，
    beat.confirmSplitMerge 改为「重叠并被合并」的说法；说明书相应条目更新。拍号更换（meter）的「先清空」规则未改。""",
    'hold': """所有需要双击打开的菜单同时支持按住 1 秒打开（手指、触控笔、鼠标左键均可），菜单避开按压位置。
  · 适用控件：符杆（拍菜单）、符杆上方蓝点（左右手菜单）、小节线（小节菜单）、组拍号（拍号菜单）、组速度（速度弹窗）。
  · app.js 新增 bindMenuHold(node, open, allowed)：pointerdown 起计时 1000 ms；移动超过 10 px、第二根手指按下、
    pointerup/pointercancel、滚轮、窗口失焦都会取消；触发时记录按压点 menuHoldPoint；松手后 400 ms 内的 click 被吞掉，
    所以抬手不会点中菜单项，也不会触发原控件的单击；同时阻止这些控件的系统 contextmenu。
  · app.js 新增 clearOfMenuHold(box, bounds)：若菜单矩形（外扩 40 px）覆盖按压点，依次尝试放到按压点上方、下方、
    右侧、左侧及四个斜角；都放不下时选重叠最少的位置并标记 covered。新增 menuHoldRoom(bounds)。
  · positionPopup()（小节线／拍号／左右手菜单）：covered 时把可滚动菜单的 max-height 缩到按压点上下较大一侧的空间。
    positionBeatMenu()（拍菜单）：移动后加 clear-of-hold 类以隐藏指向箭头。openTempoEditor()（速度弹窗）：打开后若遮挡按压点则改为固定定位移开。
  · 多选模式下符杆保持原来的 0.5 秒长按选整组规则，不触发 1 秒菜单。
  · style.css：这些控件禁止文字选择和系统长按菜单；.beat-menu.clear-of-hold::after 隐藏箭头。
  · 开发中的调整：① 菜单尺寸为整数像素，摆放时多留 2 px 余量；② 手机上很长的小节线菜单上下都放不下时缩短并可滚动；
    ③ 去掉「滚动即取消长按」，因为播放跟随会滚动谱面，导致鼠标长按在 0.9 秒后被打断（只保留滚轮取消）。""",
    'common': """关于页「本版更新」文字（help.aboutUpdate）描述本轮三项改动。""",
}
PROMPT_3 = ('功能完善的很好，有3个小修改：1.循环次数可以自由填写，不用设定成固定次数。2.核对修改后的说明文件，有不同同步更新。'
            '3.播放时跟随显示的蓝色方框要竖的长方形，覆盖住竖线部分')

PROMPT_4 = ('循环设定可以在每个循环区域预设，如同一轨道出现多个循环，则可以在每个循环预设循环次数自动向后播放，'
            '所有长按激活的菜单长按激活时长改成0.5秒，另外双击激活的模式弹出菜单也要让开点击位置避免误点，同步说明书修正及延续交接内容')

PROMPT_5 = '多选模式下，单个点选音符竖线的蓝色选框要改成半透明，可以看到竖线及音符的谱面状态'

PROMPT_6 = '所有长按激活菜单激活时间改为长按0.2秒激活'

PROMPT_7 = '所有长按激活菜单激活时间改为长按0.1秒激活，同时音符锁定也改成0.1秒激活'

PROMPT_8 = ('所有长按激活菜单激活时间改为长按0.3秒激活，同时音符锁定也改成0.3秒激活，双击激活改为间隔0.5秒内可激活，缩短休止按钮，'
            '添加一个点按输入按钮，功能是先点击点按输入按钮后再点击音符按钮激活点按输入功能，再次点击被激活点按输入的音符或者该点按输入激活按钮则取消激活')

PROMPT_9 = '休止按钮图形缩的太短了，加长休止按钮长度，点按输入按钮图形缩短一半，将点按输入文字改为一个适当的符号表达此功能含义'

SUMMARY_9 = {
    'size': """「休止」键加长，「点按输入」键缩短一半。
  · style.css：键盘第三行 grid-template-columns 由 1.67 的「1fr 1fr minmax(56px, 1.9fr) minmax(56px, 1.9fr) 1fr 1fr」改为
    「1fr 1fr minmax(84px, 2.85fr) minmax(40px, .95fr) 1fr 1fr」：「点按输入」为 1.67 的一半（0.95fr，约一个箭头键宽），
    原来休止键的总宽度 3.8fr 中其余 2.85fr 归「休止」。
  · 实测（手机 390 px 宽）：休止键 85 → 128 px，点按输入键 85 → 43 px（箭头键 45 px）；桌面 1280 px：休止 141 → 212 px，
    点按输入 141 → 71 px。""",
    'icon': """「点按输入」键的文字改为手指点按图标（食指加两道点按波纹），表示“点按谱面输入”。
  · index.html 的图标库新增 <symbol id="i-tap-entry">（24×24 线条图标，与其他图标同一风格）。
  · app.js tapEntryKey()：键不再显示文字，改为 <svg><use href="#i-tap-entry"/></svg>；名称「点按输入」保留在提示文字（title）和
    无障碍标签（aria-label）中。style.css 新增 .key.tap-entry svg（28 px，蓝色线条；激活时随键变为白色）。
  · i18n.js 删除不再使用的 keys.tapEntry（中英文）；说明书中写明该键是「休止键右侧的手指点按图标」。
  · 设计时先在键的实际大小下比较了三个候选图标（单道波纹、双道波纹、波纹加点），双道波纹在白底、等待、激活三种状态下都最清楚。
  · 测试：新增 editor168.e2e.cjs，在同一页面分别套用 1.67 与 1.68 的列宽实测两键宽度比例，确认图标确实画出（按截图统计蓝色像素）、
    键上无文字、提示与无障碍标签含名称、功能照常；editor167.e2e.cjs 的布局断言改为「休止约为点按输入的三倍宽」。""",
    'common': """关于页「本版更新」文字按 1.68 改写；Readme.txt 与 source/Readme-Win11.txt 首行改为 1.68 并新增「1.68 更新」；
  仓库 README.md 增加 1.68 段落；本交接文档延续加入第 9 段提示词与修改对照，并更新版本记录、构建与测试命令。""",
}

SUMMARY_8 = {
    'hold': """所有长按菜单和音符锁定改为长按 0.3 秒（1.66 为 0.1 秒）。
  · app.js：MENU_HOLD_MS、NOTE_LOCK_HOLD_MS 由 100 改为 300；首页鼓谱卡片菜单 LONG_PRESS_MS 由 100 改为 300。
    锁定状态下长按符杆打开拍菜单使用 NOTE_LOCK_HOLD_MS，同为 0.3 秒。
  · i18n.js（meter.groupButton、bar.pickEnd、keys.lockHint）与中英文说明书中的 0.1 秒改为 0.3 秒，并删去 1.66 加的「请轻点」提示。
  · 测试：editor165.e2e.cjs 改为常量 300、按住 0.5 秒应打开／锁定；editor163 中 MENU_HOLD_MS 断言改为 300。""",
    'double': """双击判定改为同一控件两次点按间隔 0.5 秒内（原 0.25 秒）。
  · app.js：quickDoubleTap() 中的 250 改为新常量 DOUBLE_TAP_MS = 500（放在 let quickTap 之后，测试 interaction167.cjs 截取的
    代码段内）。所有双击入口（符杆拍菜单、蓝点左右手菜单、小节线、组拍号、组速度）都使用它。
  · 说明书「间隔小于 0.25 秒」改为「间隔小于 0.5 秒」。
  · 测试：interaction167.cjs 的双击判定改为 0.499 秒算双击、0.501 秒不算。""",
    'entry': """缩短「休止」键，在它右侧新增「点按输入」键，作为进入点按输入（1.61 的音符锁定）的第二种方式。
  · 操作：先点「点按输入」（变为蓝框，各音符键出现浅蓝提示框，提示「请点一个音符键」），再点一个音符键（或「休止」）即锁定该音符
    进入点按输入（该音符键与「点按输入」变为蓝底），之后点按谱面符杆即在该处写入；再点被锁定的音符键或「点按输入」取消。
    点「点按输入」后不选音符、再点一次「点按输入」或按 Esc 即取消等待。长按音符键 0.3 秒直接锁定的方式保留，两种方式等效。
  · app.js：新增状态 tapEntryArmed；新增 tapEntryKey()（生成键）、toggleTapEntry()（已锁定时解锁，否则切换等待状态并提示）；
    tapNoteKey() 在等待状态下改为锁定所点音符；setNoteLock() 每次锁定或解锁都清除等待状态；paintNoteLock() 同步「点按输入」键的
    armed／active 样式及键盘的 picking 样式；键盘收起时一并清除等待状态；Esc 先取消等待。
  · style.css：键盘第三行 grid-template-columns 由「1fr 1fr minmax(110px, 3.8fr) 1fr 1fr」改为
    「1fr 1fr minmax(56px, 1.9fr) minmax(56px, 1.9fr) 1fr 1fr」，休止键宽度减半，另一半给「点按输入」；新增 .key.tap-entry 及
    armed／active 状态、#keys.picking 提示框样式。
  · i18n.js 新增 keys.tapEntry、keys.tapEntryTitle、lock.pick、lock.pickCancelled（中英文）；lock.on／lock.onRest 的解锁说明加上
    「点按输入」键。说明书「鼓音键」「辅助键」条目补充说明。
  · 测试：新增 editor167.e2e.cjs，验证双击 0.4 秒打开、0.6 秒不打开；0.15 秒不触发、0.5 秒触发；休止键与「点按输入」等宽并排、
    整行不超出屏幕；点按输入的进入、使用（写入符杆）、两种取消方式、选「休止」、取消等待与 Esc。""",
    'common': """关于页「本版更新」文字按 1.67 改写；Readme.txt 与 source/Readme-Win11.txt 首行改为 1.67 并新增「1.67 更新」；
  仓库 README.md 增加 1.67 段落；本交接文档延续加入第 8 段提示词与修改对照，并更新版本记录、构建与测试命令。""",
}

SUMMARY_7 = {
    'hold': """所有长按打开的菜单改为长按 0.1 秒即打开（1.65 为 0.2 秒）。
  · app.js：MENU_HOLD_MS 由 200 改为 100（谱面五类菜单）；首页鼓谱卡片菜单 LONG_PRESS_MS 由 200 改为 100。
  · 1.65 中「已锁定音符时长按符杆打开拍菜单保留 0.5 秒」用的是 NOTE_LOCK_HOLD_MS，随需求 2 一起变为 0.1 秒，
    因此所有菜单（包括锁定状态下的拍菜单）都是 0.1 秒。bindMenuHold() 的按控件设定时长的机制保留，便于以后单独调整。
  · 影响：按住超过 0.1 秒即算长按，单击符杆、点音符键都需要轻点；说明书中加了「请轻点」的提示。
  · 多选模式里长按选整组（0.5 秒）是选择操作而非菜单，未改。
  · i18n.js 与中英文说明书中菜单的「0.2 秒」全部改为「0.1 秒」。""",
    'lock': """长按音符键（或「休止」）锁定改为 0.1 秒（1.63–1.65 为 0.5 秒，1.61–1.62 为 1 秒）。
  · app.js：NOTE_LOCK_HOLD_MS 由 500 改为 100（同时用于音符键锁定和锁定状态下符杆的拍菜单）。
  · i18n.js keys.lockHint 与中英文说明书改为 0.1 秒，删去 1.65 写的「比菜单长，避免误锁」的说明，改为「输入音符时请轻点」。
  · 测试：editor165.e2e.cjs 按 1.66 改写（常量均为 100；轻点符杆只选中、轻点音符键写入并前进、按住 0.3 秒锁定且不写入；
    锁定时轻点符杆写入、按住 0.3 秒打开拍菜单；首页卡片按住 0.3 秒打开菜单、轻点打开鼓谱）；editor160／editor163 中
    「短按不应打开」改为 0.02 秒。""",
    'common': """关于页「本版更新」文字按 1.66 改写；Readme.txt 与 source/Readme-Win11.txt 首行改为 1.66 并新增「1.66 更新」；
  仓库 README.md 增加 1.66 段落；本交接文档延续加入第 7 段提示词与修改对照，并更新版本记录、构建与测试命令。""",
}

SUMMARY_6 = {
    'hold': """所有长按打开的菜单改为长按 0.2 秒即打开（1.63–1.64 为 0.5 秒，1.60–1.62 为 1 秒）。
  · 谱面菜单（符杆拍菜单、蓝点左右手菜单、小节线菜单、组拍号菜单、组速度弹窗）：app.js MENU_HOLD_MS 由 500 改为 200。
  · 首页鼓谱卡片的长按菜单（重命名、分享、复制、删除）也是长按菜单，原来用独立常量 LONG_PRESS_MS = 500，一并改为 200。
  · 有意保留 0.5 秒的两处（新增常量 NOTE_LOCK_HOLD_MS = 500）：
    ① 长按音符键锁定（不是菜单）：平时点音符键常会按住 0.2 秒左右，若锁定也是 0.2 秒，正常输入音符时会频繁误锁。
    ② 已锁定音符时长按符杆打开拍菜单：锁定模式靠点按符杆连续输入，0.2 秒会让稍慢的点按变成打开菜单而不写入音符。
    为此 bindMenuHold() 增加第 4 个参数 delay（毫秒数，或按 pointerdown 事件返回毫秒数的函数）；符杆传入
    「锁定且不是蓝点时 0.5 秒，否则 0.2 秒」，音符键传入 0.5 秒。
  · 多选模式里长按选整组（0.5 秒）是选择操作，不是菜单，未改。
  · i18n.js 与中英文说明书中菜单的「长按 0.5 秒」改为「长按 0.2 秒」，首页卡片说明写明 0.2 秒；音符锁定与锁定时符杆的 0.5 秒
    保留并在说明书中注明原因。
  · 测试：editor160／editor163 中「短按不应打开」改为 0.08 秒（0.25／0.3 秒现在会打开）；新增 editor165.e2e.cjs 验证菜单
    0.08 秒不开、0.3 秒打开（小节线、符杆、首页卡片），音符键 0.3 秒正常写入并前进、0.65 秒锁定，锁定时 0.3 秒点符杆写入音符
    而不开菜单、0.65 秒才打开拍菜单。""",
    'common': """关于页「本版更新」文字按 1.65 改写；Readme.txt 与 source/Readme-Win11.txt 首行改为 1.65 并新增「1.65 更新」；
  仓库 README.md 增加 1.65 段落；本交接文档延续加入第 6 段提示词与修改对照，并更新版本记录、构建与测试命令。""",
}

SUMMARY_5 = {
    'pick': """多选模式中单个点选的符杆，蓝色选框改为半透明，透过选框能看到竖线和音符。
  · 原因：符杆按钮（.slot）叠在谱面图形（SVG）的上层，1.59 起单选样式 .multi-groups .slot.slot-picked 使用不透明底色 #dcecff，
    把下面的竖线、横梁和音头整个盖住；整组选中用的是拍组 .beat 的底色（在图形下层），不受影响。
  · style.css：.slot-picked 底色改为半透明蓝 #2876e829（约 16% 不透明度），边框改为半透明 #1d5b99b3（约 70%）。
  · 同一图层的多选粘贴覆盖预览 .slot.paste-preview 也有同样问题（盖住将被覆盖的原有音符），一并改为半透明
    （底色 #2876e824，上下边线 #2469bdb3）。这一项超出提示词字面范围，属同类问题。
  · 说明书（中英文）多选与粘贴两条补充说明。
  · 验证：新增测试 editor164.e2e.cjs 截图统计符杆区域内的深色像素（竖线、横梁、音头），选中前后基本相同（117→116）；
    用 1.63 页面对照时选中后为 0，说明测试确实能发现原问题。""",
    'common': """关于页「本版更新」文字按 1.64 改写；Readme.txt 与 source/Readme-Win11.txt 首行改为 1.64 并新增「1.64 更新」；
  仓库 README.md 增加 1.64 段落；本交接文档延续加入第 5 段提示词与修改对照，并更新版本记录、构建与测试命令。""",
}

SUMMARY_4 = {
    'preset': """每个循环区间可以预设循环次数，播放到该循环时播完预设遍数便自动向后播放；同一轨道的多个循环各自设定。
  · 次数的含义：该循环一共播放几遍（含第一遍，1–999）。不设次数（留空）＝与以前一样一直循环，直到按方块。
  · 数据：track.loops 的每一项可带 times 字段（如 {from: 0, to: 1, times: 3}），随 .rhythm.json 保存。model.js 新增常量
    LOOP_TIMES_MAX = 999；readLoops() 读取并校验 times（非 1–999 的整数一律忽略，视为一直循环）。旧版本软件读取新文件时
    会忽略 times（只读 from/to），即退回一直循环，不会报错。
  · 编辑小节时保留次数：deleteBar() 的 afterRemoval、insertTrackBarAt()（在第 1 小节前插入）、deleteTrackBar() 原来重建
    循环对象时只复制 from/to，改为 {...range, from, to}，避免插入／删除小节后丢失次数（shiftTrackLoopsAfterInsert 原地修改，无需改）。
  · 播放引擎（audio.js）：start() 把 times 一并传入 PlaybackCursor；restart() 创建 gate 时，有预设次数的循环直接
    released = true、repeats = times − 1，于是播完 times 遍自动继续。整曲循环（wrap）重新开始时会再次按预设执行。
    方块上方的「↻ 再循环…」和方块按钮仍可在本次播放中改写或取消（取消继续＝一直循环），不修改预设本身。
  · 界面（app.js）：小节边界菜单在「更改此循环终点」之后新增「设置结束于此的循环次数…（当前状态）」和
    「设置起始于此的循环次数…（当前状态）」；轨道「⋯」在「移除本小节的循环」之后新增「设置本小节循环次数…（当前状态）」。
    新增 loopTimesState()、openLoopTimesDialog()（与速度弹窗同样式：数字输入 1–999、−／＋、完成／取消、
    已设次数时显示「一直循环（清除次数）」；留空确认＝清除）、setLoopTimes()（按 id 与 from/to 找回当前循环，
    通过 change(…, true) 修改，可撤销，修改时停止播放，与其他循环编辑一致）。
  · 谱面标记：boundaryAt() 在设有次数的循环结束竖线左上方显示「×N」（.loop-times，17 px 粗体蓝字，随谱面缩放），
    并在该竖线的提示文字中加上「共 N 遍」。
  · i18n.js 新增 loop.timesIncoming / loop.timesOutgoing / track.loopTimes / loop.timesState / loop.timesUnset / loop.bars /
    loop.timesTitle / loop.timesHint / loop.timesClear / loop.timesSet / loop.timesCleared（中英文）；说明书「轨道循环与整曲循环」
    和「回到开头／播放／停止方块」条目补充说明。""",
    'hold': """所有长按激活改为 0.5 秒（原 1 秒）。
  · app.js：MENU_HOLD_MS 由 1000 改为 500。它同时用于五类菜单（符杆拍菜单、蓝点左右手菜单、小节线菜单、组拍号菜单、组速度弹窗）
    和 1.61 的音符键锁定，所以锁定音符也改为长按 0.5 秒（保持所有长按手感一致）。多选模式原有的 0.5 秒长按选整组、首页卡片
    0.5 秒长按菜单本来就是 0.5 秒，未改。
  · i18n.js 与中英文说明书中所有「长按 1 秒」改为「长按 0.5 秒」（meter.groupButton、bar.pickEnd、keys.lockHint 及说明书 7 处）；
    音频导出时长「1 秒至 30 分钟」与长按无关，未改。""",
    'avoid': """双击打开的弹出菜单（以及速度弹窗）也避开点按位置，避免误点。
  · 原来只有长按会记录按压点（menuHoldPoint）。现在新增 setMenuAvoidPoint(node, x, y, id)：同时记录屏幕坐标和该点在控件上的
    相对位置（fx, fy）；新增 markMenuTap(event)：在完成双击的那次 click 中调用（键盘触发的 click 没有坐标，detail 为 0，跳过）；
    新增 menuAvoidPoint()：手指仍按着时用屏幕坐标，抬起后用控件当前位置换算，使避让点跟随谱面滚动。
  · 五处双击入口（小节线、符杆拍菜单、蓝点左右手菜单、组拍号、组速度）在打开菜单前调用 markMenuTap(event)。
  · clearOfMenuHold() 与 menuHoldRoom() 改为读取 menuAvoidPoint()。按压点在下一次按下（任何 pointerdown）时清除；
    长按松手时不再清除，而是转为跟随控件的相对位置。
  · 判断与摆放增加 2 px 容差（判断 42 px、摆放 44 px）：开发中发现鼠标事件坐标取整数，菜单被屏幕底边夹住时实际距离只有 39.25 px。
  · 速度弹窗的避让注释由「一秒长按」改为「长按或双击」。说明书相应句子改为「无论双击还是长按，弹出的菜单都会避开点按位置」。""",
    'common': """说明书同步修正：除上面各需求中列出的说明书与提示文字修改外，关于页「本版更新」文字（help.aboutUpdate）按 1.63 改写；
  Readme.txt 与 source/Readme-Win11.txt 首行版本改为 1.63 并新增「1.63 更新」；仓库 README.md 重写为 1.60–1.63 的完整说明
  （补上 1.62 时漏写的段落，并把 1.60/1.61 中已被后续版本改变的描述注明当前做法，如长按时长、再循环次数、播放方框形状）；
  本交接文档延续加入第 4 段提示词与全部修改对照，并更新版本记录、构建与测试命令。""",
}

SUMMARY_3 = {
    'count': """循环次数改为自由填写，取代 1.61 的固定 1–8 次菜单。
  · app.js：openLoopRepeatMenu（1–8 次菜单）替换为 openLoopRepeatDialog()。点「↻ 再循环…」打开与速度弹窗同样式的对话框：
    数字输入框（1–999；默认显示当前剩余次数，没有待执行的继续时为 1；打开后全选，便于直接输入），−／＋ 微调，
    「完成」或回车确认，「取消」不作改动；已设定继续时多出「取消继续，保持循环」。非整数、小于 1 或大于 999 时提示并保持弹窗。
    新增常量 LOOP_REPEAT_MAX = 999。弹窗打开期间播放继续进行。
  · changeLoopRelease()：若弹窗打开期间循环已经结束，提示「循环已经结束，未作更改」。refreshControls()：循环结束或暂停时自动关闭次数弹窗。
  · 去掉 1.61 为弹出菜单加的 transport-menu 相关代码（closePopups、谱面滚动处理、refreshControls 三处），因为不再使用弹出菜单。
  · 修复 1.61 遗留问题：方块上方按钮和停止按钮提示里的剩余次数不会逐次递减。原因是循环状态对象在调度时原地 repeats--，
    回调里用同一批对象重新计算「旧状态」，与新状态永远相同，所以不刷新。新增 playingLoopState 保存上次显示的状态串并用它比较，
    stopPlayback() 时清空；测试 playback162.cjs 的沙箱同步预置 playingLoopState。
  · i18n.js：删除 loop.repeatTimes，新增 loop.repeatTitle / loop.repeatHint / loop.repeatGone（中英文）；style.css 新增
    .loop-repeat-hint、.loop-keep；说明书两处「1–8 次」改为自由输入的说明。""",
    'docs': """核对修改后的说明文件（中英文说明书、关于页、Readme、仓库 README、本交接文档），不一致处同步更新：
  · 说明书与关于页中「再循环 1–8 次」「蓝色方框」的描述按 1.62 行为改写（见需求 1、需求 3 的修改）。
  · 选中框与播放框都是蓝色，容易混淆：说明书中指选中框的「蓝框」改称「蓝色选框」（回到开头、跟随按钮两处）。
  · 英文说明书「Score and group meters」补上中文版已有的规定：更换组拍号前需先清空该组音符（软件行为未变，原英文漏写）。
  · Readme.txt 与 source/Readme-Win11.txt 首行版本改为 1.62 并新增「1.62 更新」；本交接文档加入第 3 段提示词与全部修改对照，
    并更新版本记录、构建与测试命令。（仓库 README.md 的 1.62 段落本应同时加入，但当时的更新命令因前一步比对失败而未执行，
    1.63 时发现并补上，见第 4 段提示词的需求 4。）
  · 其余说明（复制本轨道、带音符切分、长按 1 秒菜单、音符锁定、再循环的边界规则）已逐条对照软件行为，无需改动。""",
    'box': """播放位置标记由 1.61 的 28×28 px 方框改为竖向长方框，覆盖整根符杆和音头。
  · style.css .slot.playing::after：top 19%、bottom 5%（从横梁处到音头下方，约 45 px 高），宽 22 px（切分很密时不超过格宽 + 4 px），
    3 px 蓝色边框、半透明蓝底、圆角 5 px，水平中心对齐符杆（--stem-offset）；休止处同样罩住该位置的竖线。方框随谱面缩放。
  · 说明书「播放位置」条目改为竖向长方框的描述。""",
    'common': """关于页「本版更新」文字（help.aboutUpdate）按 1.62 改写。""",
}

SUMMARY_2 = {
    'repeat': """循环区间播放时，停止方块上方出现「↻ 再循环…」按钮，可选择再循环 1–8 次后自动向后继续。
  · audio.js 新增 gateLoopsBack(gate)：循环终点在「未释放」或「已释放但仍有剩余次数 repeats > 0」时回到起点。
    PlaybackCursor 的每个 gate 增加 repeats 字段；take() 在已释放的 gate 回环时 repeats--；waitingAtBoundary、
    playheadGroupMotion().loopEnd、playheadMotion() 改用 gateLoopsBack。
  · audio.js releaseLoop(repeats = 0)：释放当前循环并设定额外次数（方块按钮仍是 0 = 播完本轮继续）；
    新增 keepLooping()：撤回待执行的「继续」，恢复一直循环。
  · app.js：引擎回调的循环状态串加入 repeats（剩余次数变化时刷新按钮）；refreshControls() 计算剩余次数，
    停止按钮提示改为「将再循环 N 次后继续播放」，并显示／隐藏、定位 #loopRepeat 按钮（文字「↻ 再循环…」或「↻ 再循环 N 次」）；
    followLimit() 改用 gateLoopsBack（跟随镜头把仍会回环的终点当作边界）。
  · app.js 新增 openLoopRepeatMenu(anchor)（菜单：再循环 1–8 次后继续、取消继续保持循环）和 changeLoopRelease(times)
    （调用引擎、重算跟随镜头、提示）；该菜单带 transport-menu 类，播放跟随滚动谱面时不会被关闭；循环结束时自动关闭。
  · index.html 在 #stop 后加入 #loopRepeat 按钮；style.css 让 .transport-inner 相对定位并定义按钮样式（剩余次数时为蓝底）。
  · 边界规则与方块按钮一致：在一轮的最后约 0.12 秒内（调度器已提交回环）做选择，从下一轮开始计数。""",
    'playing': """播放时每条轨道都用蓝色方框框住正在播放的音符（休止处框住该位置）。
  · 播放位置原本由 paintPlaySteps() 给每条轨道当前格加 .playing 类（各轨道本来就都有标记，但只是一条 2 px 细竖线）。
  · style.css：.slot.playing::after 由 2 px 竖线改为 28×28 px 方框（3 px 蓝色边框、半透明蓝底、圆角），
    垂直位置对准音符头（top: calc(72% - 14px)），切分很密时宽度不超过该格宽度 + 6 px。方框随谱面缩放。
  · 暂停时方框保留，停止后清除（沿用原逻辑）。说明书新增「播放位置」条目。""",
    'lock': """长按音符键（或「休止」）1 秒锁定该键，之后点按谱面符杆即在该位置输入该音符。
  · app.js 新增状态 noteLock = {stroke, type}（stroke 为 null 表示锁定「休止」）。
  · updateKeyboard()：鼓音键和「休止」键改用 lockableKey(...) 生成（data-stroke 标记、提示文字、bindMenuHold 1 秒长按切换锁定），
    单击改为 tapNoteKey(stroke)：点被锁定的键＝解锁，点其他键＝原来的写入并前进；键盘重建后 paintNoteLock() 恢复锁定样式；
    键盘收起（keysOpen = false）时自动解锁。
  · 新增 setNoteLock / paintNoteLock / unlockNote / toggleNoteLock / tapNoteKey / writeLockedStroke。
    writeLockedStroke()：在点中的位置写入锁定音符、光标不前进；该位置已是同一音符则清除；锁定「休止」则清除；
    点到不含该音符的乐器（如 Kenkeni 上锁定了低音）只选中并提示。
  · 符杆单击处理：锁定时单击＝选中并 writeLockedStroke()，不再用双击打开拍菜单（按住 1 秒仍可打开拍菜单）；蓝点（左右手）不受影响。
  · Esc 先解锁；长按另一个键改锁该键。style.css：.key.locked 蓝底白字带白点，锁定时谱面光标为 copy。""",
    'common': """关于页「本版更新」文字（help.aboutUpdate）描述本轮三项改动。""",
}
PROMPT_10 = ('我对软件的速度功能做了调整，关于速度功能，有一个小的改动，当小节内的速度单独调整时，已知的功能是可以保持该小节与总速度之间比例'
             '不变的情况下同步调节，但因为速度值有上限，所以当该小节速度大于总速度时，总速度调到最高时该小节速度同步提高却卡在了最高速度值，'
             '现在将它改为始终让各个小节独立速度值与总速度值比列保持同步，总速度值范围保持不变，只有该小节速度大于总速度时才触发该小节超出总'
             '速度值的速度调整功能，速度调整值可以加入小数点后3位的精细调整能力,现在希望再调整一下速度变化时总速度与各个小节速度的调控逻辑，'
             '主要是为了防止反复调节速度导致误差变大，逻辑是这样，当某个小节速度单独调节第一次时，即判定为该小节刷新了与总速度当前值间的速度'
             '比例值，此后如果再调节其他小节速度值或者总速度值，该小节与总速度值的速度比例始终以第一次调节的比例为准进行同步变动，直到再次手动'
             '调节该小节速度时，将再次重置该小节与总速度当前值的比例值并锁定，以此类推，其他小节变动速度值时也依照此规则，所以每个小节的速度与'
             '总速度值的变动比例不会因为出现除不开四舍五入的情况逐渐增大误差，同时也可以精准将速度值调节到小数点后三位，所以要增加一个专门调节'
             '小数点后三位的调节按钮和滑轨，另外请再增加8/8，12/8两个拍号，增加拍号后如果按钮太大不能排在一行就将所有按钮整体缩小至可以让所有'
             '拍号按钮排在一行为止')
PROMPT_10_FILES = '（随提示词上传：RhythmDesk-Win11-1.70.zip、RhythmDesk-handoff.md；补充消息上传 RhythmDesk-Android-1.70.apk，原文：「安卓版本在这」）'

SUMMARY_10 = {
    'lock': """手动调整小节（或轨道、横线组）的速度时，以当时的整谱速度锁定它与整谱的比例；之后调整整谱或其他小节，它都按这一比例同步，
  直到再次手动调整它才重新锁定。
  · 1.70（其他开发者）已把局部速度存为原始比例：track.tempoRatio、measure.tempoRatios[组] = 输入 BPM ÷ 当时整谱 BPM，不取整，
    只在速度弹窗点「完成」时写入；调整整谱只改 doc.bpm、不改任何比例，显示时才 roundedTempo(doc.bpm × 比例) 取三位小数。
    所以比例本来就锁定，四舍五入只发生在显示上，不会累积。
  · 1.71 修正剩下的一处：打开某个小节／横线组／轨道的速度弹窗、不改数值直接点「完成」时，1.70 会把它当前继承来的比例写成它自己的比例
    （例如继承轨道速度的小节因此被单独锁定，之后轨道调速它不再跟随），这不是用户的手动调整。
    tempo-editor.js 的 apply()：数值等于打开时显示的值（!mixed && bpm === initial）就直接关闭，不写入、不产生撤销步骤；
    只有改了数值才按 clamp(bpm ÷ doc.bpm, 1/18, 18) 锁定新比例。原来「确认显示值时保留完整比例」的分支因此删去。
  · 测试：tempo171.cjs 在 5000 次随机整谱变化（每次都重新调整另一个小节并存取文件）后，锁定小节的比例逐位不变、显示值回到输入值；
    editor171.e2e.cjs 在真实页面里经过 −/+、精调按钮、长按、两条滑轨、撤销后核对同一结论，并验证「不改数值点完成」什么都不写。""",
    'fine': """律动面板和每个速度弹窗新增「小数点后三位」一行：−0.001／+0.001 按钮（按住 0.4 秒后每 60 ms 连续调整）和 .000–.999 小数滑轨。
  · tempo-editor.js 新增 fineTempoControls({read, write, min, max, start, end}) 与 fineStepButton(...)：
    滑轨值 = 小数部分 × 1000，拖动时整数部分不变；按钮 pointerdown 起步，pointerup／pointercancel／pointerleave 停止，
    键盘 Enter／空格（click.detail = 0）每次一步；显示「小数点后三位 .457」。结果都经 roundedTempo() 取三位并限制在范围内。
  · 速度弹窗里：精调只改输入框（与 −／＋ 相同），点「完成」才保存；在输入框打字时精调行同步。
  · 律动面板里：精调直接改整谱速度；一次按住或一次拖动只记一个撤销步骤（start 时 structuredClone，end 时 record + syncVersion + persist）。
  · 律动面板主滑轨 #swingBpm 改为 step="1"：只调整整数 BPM 并保留小数（一次拖动中越过 360 再拖回，小数也保留）。
    app.js 的 syncTempo() 每次都会改写 BPM 文字；安卓版有自己的 app.js，为了不改它，tempo-editor.js 用 MutationObserver 监听 #swingBpmLabel，
    把主滑轨设为 Math.floor(doc.bpm)（range 控件自己会把 120.6 四舍五入成 121）并刷新精调行。
  · i18n 新增 tempo.fine／tempo.fineRange／tempo.fineMinus／tempo.finePlus，tempo.range 改为「速度 BPM（整数部分）」；style.css 新增 .tempo-fine 等样式。""",
    'meters': """新增 8/8（每组 8 个等长格，与 7/8 同类）和 12/8（每小节 4 组、每组 3 格，与 6/8、9/8 同类）。
  · model.js TIME_SIGNATURES 加入两项；对象的插入顺序就是所有拍号列表的顺序（顶栏、组拍号菜单、小节菜单、多选拍号）。
  · 只要在整谱、小节、横线组拍号或定时组 steps 中用到这两个拍号，鼓谱就保存为文件格式 12（LATE_METER_VERSION，syncVersion() 最先判断），
    readProject() 接受 12。旧版本打开这种文件时提示版本不支持，而不是拍号错误。
  · index.html 顶栏加两个按钮；「6/8 和 9/8 也使用 Swing 时值」改为「6/8、9/8 和 12/8 …」（12/8 的 3 格组同样可用 Swing）。""",
    'fit': """12 个拍号按钮始终排成一行。按钮本来就是一行网格（grid-auto-flow: column，每列 minmax(0, 1fr)），宽度会自动变窄，
  但数字和斜线是固定像素，窄屏时会挤出按钮。style.css 把每个按钮设为尺寸容器（container-type: inline-size），
  数字字号 = min(原字号, 46cqi)，斜线长度 = min(原长度, 75–88cqi)，两位数分子 = 0.83em：按钮够宽时与原来相同，变窄时数字和斜线等比缩小。
  测试在 300–1920 px 宽、竖屏与横屏共 14 种尺寸检查：一行、全部在屏幕内、数字不出按钮、字号不小于 7.5 px（320 px 宽手机约 8.5 px）。""",
    'common': """说明书「整谱拍号与分组拍号」「整谱与局部速度」两条（中英文）和关于页「本版更新」（help.aboutUpdate）同步本轮改动。""",
}

PROMPT_11 = '安卓版有一个小调整，在小节速度调节界面，点击速度值直接写入速度时，输入键盘弹出后盖住了速度调节界面，将输入界面自动上移不要和键盘界面重叠'

SUMMARY_11 = {
    'keyboard': """在手机或平板上点速度弹窗的 BPM 输入框时，弹窗移到屏幕上方并保持在输入键盘之上，直到弹窗关闭。
  · 原因：安卓外壳（classes.dex，本项目无法重新编译）的 AndroidManifest.xml 没有设置 windowSoftInputMode，内容是 LinearLayout 里的
    标题栏 + WebView。键盘弹出时窗口不缩小，WebView 的页面大小和可见区域都不变，页面也收不到键盘高度；居中显示的弹窗（约 281 px 高）
    下半部分（精调行、「取消／完成」）就落在键盘下面。所以只能在页面里处理，改动放在共享模块 tempo-editor.js，三个平台一起生效。
  · tempo-editor.js 新增 keepAboveKeyboard(panel, input, keep)，openTempoEditor() 最后调用 keepAboveKeyboard(panel, input, controls)，
    整谱、轨道、小节、横线组四种速度弹窗都适用：
    - 触发：输入框 pointerdown 记下是否触摸（pointerType 不是 mouse）；focus 时若是触摸或粗指针设备（matchMedia('(pointer: coarse)')），
      用 setTimeout 在这次点按的 mouseup／click 之后再移动，保证点按仍落在输入框上；输入框已有焦点时再点一次（键盘被收起后再唤出），
      由 click 触发。鼠标点击不移动，电脑上的行为不变。
    - 位置：position: fixed，顶部距可见区域上边 8 px，水平居中。
    - 高度：浏览器报告可见区域变小（iPhone Safari、安卓 Chrome 的 visualViewport，或页面本身变矮）时，弹窗放进可见区域；
      高度低于打开时整页高度的 85% 即视为已报告。没有报告（安卓 App）时按常见键盘高度估计：竖屏占页面 45%、横屏占 60%，
      弹窗 max-height 取键盘上方剩余高度减去上下各 8 px（最小 96 px）。竖屏手机弹窗完整显示；横屏时弹窗变短并可滚动，
      每次高度变化后滚动到让 BPM 一行（−、输入框、+）完整可见，输入后按键盘上的回车即保存。
    - 跟随：visualViewport 的 resize／scroll 和窗口 resize 时重新计算；窗口宽度变化（转屏）时以新的整页高度为准。
    - 弹窗关闭前一直留在上方，收起键盘也不移回原位：否则用户点「完成」时，输入框失去焦点、键盘收起、弹窗下移，手指下可能换成别的按钮。
      关闭时移除全部监听。
  · 测试：editor172.e2e.cjs（附录 I）在 Win11 页面、APK 页面和 iPhone 离线单文件上检查：鼠标点击不移动；竖屏触摸后弹窗移到顶部、
    居中、完整高度、在估计的键盘之上，点按仍使输入框获得焦点；页面变矮（报告键盘）后放进可见区域并保持 BPM 行可见；键盘收起不移回；
    再次点按仍在顶部；「完成」保存；关闭后新弹窗回到原位；整谱速度弹窗同样上移；横屏与竖转横时变短且 BPM 行可见、回车保存；
    页面放大（visualViewport 变小）时放进可见区域。同一测试在 1.71 页面上失败（弹窗仍在 289 px 处），说明它能发现原问题。""",
    'common': """说明书「整谱与局部速度」一条（中英文）补充手机上弹窗自动上移的说明，关于页「本版更新」（help.aboutUpdate）改为 1.72 的内容并保留 1.71 的摘要。""",
}

PROMPT_12 = '我想在1.72版本基础上添加其他软件分享时申请打开权限直接可以选择rhythmdesk浏览添加鼓谱的功能'

SUMMARY_12 = {
    'receive': """在其他应用（微信、QQ、文件管理、网盘等）里对鼓谱文件点「用其他应用打开」或「分享」时，系统的应用列表里出现 RhythmDesk；
  选择后鼓谱作为新鼓谱加入本地谱库并打开，一次分享多个文件时全部加入、打开最后一个。
  · 原有外壳 classes.dex（Main、Chrome 两个类）未改动、未反汇编，逐字节保持 1.72 的内容。新增一个独立的接收界面 org.rhythmdesk.app.Inbox：
    源码 android/shell/src/org/rhythmdesk/app/Inbox.java（全文见附录 K），tools/build_inbox.py 用 javac（Java 8 字节码，-Xlint:all -Werror）
    和 D8（r8 8.13.25，--release --min-api 26，以 Android 14 的 android.jar 为库）编译成 classes2.dex（8704 字节，重复编译结果相同）。
    Android 8.0（API 26，本 App 的 minSdk）起系统原生加载多个 dex，classes2.dex 与 classes.dex 一起加载，不需要 multidex 库。
  · AndroidManifest.xml 新增 activity .Inbox（tools/android_manifest.py 生成二进制清单，见下面的清单对照）：
    - VIEW（「用其他应用打开」）：mimeType 为 application/json、text/json、application/octet-stream、text/plain；
    - SEND（分享一个文件）和 SEND_MULTIPLE（一次分享多个）：application/json、text/json、application/octet-stream。
      不含 text/plain，否则任何应用分享一段文字时都会出现 RhythmDesk；
    - 三个 intent-filter 都带 category DEFAULT；exported=true（其他应用才能调用）；透明无标题主题 Theme.Translucent.NoTitleBar；
      excludeFromRecents、noHistory（接收界面不在最近任务里出现）；configChanges 与 .Main 相同。
    - .Main（桌面图标入口）不变。
  · 文件怎样交给编辑器：编辑器的 WebView 在不能修改的 classes.dex 里。同一 App 进程中的 WebView 以相同地址载入页面时共用网页存储
    （IndexedDB、localStorage），Main 以 https://rhythmdesk.invalid/ 载入编辑器页面。所以 Inbox 在同一地址用一个不显示的 WebView 载入很小的写入页面
    （Inbox.java 中的 PAGE 常量），由它把文件放进 IndexedDB，编辑器再从那里取：
    - Inbox 读取 Intent 中的文件：VIEW 的 data，SEND 的 EXTRA_STREAM，SEND_MULTIPLE 的 EXTRA_STREAM 列表，没有时再读 ClipData；
      SEND 只带文字（EXTRA_TEXT）时把文字当作鼓谱，文件名为 shared.rhythm.json。每个文件经 ContentResolver.openInputStream 读成 Base64，
      单个上限 32 MB，读不到或超过上限时内容为空；文件名取 OpenableColumns.DISPLAY_NAME，取不到时用路径最后一段。
    - 写入页面通过 JavaScript 接口 rhythmDeskInbox（count、name、type、data、done）取得文件，逐个写入数据库 rhythmdesk-inbox 的对象仓库 files
      （自增编号，记录 name、type、data、time），在 BroadcastChannel「rhythmdesk-inbox」上通知，再调用 done()。
    - Inbox 随后用与桌面图标相同的方式启动 Main（ACTION_MAIN + CATEGORY_LAUNCHER，FLAG_ACTIVITY_NEW_TASK | FLAG_ACTIVITY_RESET_TASK_IF_NEEDED）：
      编辑器已在运行时回到前台，没有运行时正常启动；然后关闭自己。15 秒内没有写完也会打开编辑器。没有文件的 Intent 直接打开编辑器。
  · 页面一侧（安卓专用 android/source/bridge.js，嵌入 APK 页面）：页面加载完成、回到前台（visibilitychange）和收到 BroadcastChannel 通知时，
    在一个读写事务中取出并删除全部等待的文件；逐个把 Base64 解码为 UTF-8 文字，先关闭已打开的弹窗，再交给 openScoreText()——与「导入」同一个函数：
    检查是 JSON，readProject() 校验并升级文件格式，作为新鼓谱加入谱库并打开。读不到内容的文件提示 msg.receiveFailed，不是 JSON 或不是鼓谱的文件
    提示「导入」原有的错误信息，都不加入谱库。同时触发的几次检查合并执行（running／again），每个文件只打开一次。
  · app.js：把「导入」文件框的 change 处理拆出 openScoreText(text)，导入和接收共用。Win11 与 iPhone 版行为不变（它们没有接收代码）。
  · i18n.js 新增 msg.receiveFailed（中英文）。
  · 权限：不需要申请存储权限。发送文件的应用在 Intent 里给 RhythmDesk 临时读取这个文件的权限（FLAG_GRANT_READ_URI_PERMISSION），
    RhythmDesk 只读这一个文件；提示词中的「申请打开权限」就是这个系统机制，用户在系统的「打开方式／分享」列表里选择 RhythmDesk 即可。
  · 测试：editor173.e2e.cjs（附录 J）在真实地址 https://rhythmdesk.invalid/ 载入编辑器页面和从 Inbox.java 取出的写入页面，用脚本模拟 Inbox 的
    JavaScript 接口：编辑器开着时收到（BroadcastChannel，中文标题）、重新载入后仍在谱库；编辑器关闭时存入，打开后两个都加入、打开最后一个；
    回到前台时检查，并关闭已打开的速度弹窗；读不到内容、非 JSON、非鼓谱的文件只提示不加入；两次同时投递各只打开一次。每个页面还检查「导入」
    （好文件与坏文件）。Win11 页面和 iPhone 离线单文件只检查导入。""",
    'common': """安卓说明书「保存鼓谱／下载备份／分享」一条（中英文，android/source/guide-entries.json）补充接收鼓谱的方法；关于页「本版更新」（help.aboutUpdate）
  改为 1.73 的内容并保留 1.72 的摘要；Readme 首行改为 1.73 并新增「1.73 更新」；说明书与离线包的发布日期改为 2026-12-09。""",
}


PROMPT_13 = '再增加一个从RhythmDesk直接分享鼓谱到其他软件的功能'

SUMMARY_13 = {
    'share': """在 Android 版的谱库卡片菜单或编辑器「⋯」菜单中点「分享鼓谱…」，直接打开系统分享面板，选择微信、QQ、邮件、网盘等应用即可把鼓谱文件
  （.rhythm.json）发出去；对方用 RhythmDesk 打开（1.73 的接收功能）即可加入谱库。
  · 原因：1.73 及以前，安卓 App 里的「分享鼓谱…」只能保存文件，再提示「请将鼓谱文件发给对方」。页面使用的网页分享接口 navigator.share 在安卓 WebView 里不存在，
    外壳 classes.dex 也只提供保存窗口的桥接（prompt('rhythmdesk-save', …) 等）。
  · 原有外壳 classes.dex（Main、Chrome）仍未改动、未反汇编。classes2.dex 新增三个类（android/shell/src，全文见附录 O、P、Q）：
    - App（Application 子类，清单 application 的 android:name=".App"）：注册 ActivityLifecycleCallbacks。Main 建好界面后（Android 10 起在 onActivityPostCreated，
      Android 8、9 在 onActivityStarted，两者都与 Main.onCreate 在主线程的同一步里、页面真正载入之前），在 Main 的界面树里找到 WebView，
      用 addJavascriptInterface 加上 JavaScript 接口 rhythmDeskShare（每个 WebView 只加一次）。页面因此一启动就能看到这个接口。
    - Share（rhythmDeskShare 的实现）：share(name, text, title) 在 WebView 的桥接线程上把鼓谱写入 App 缓存（cache/shared/随机编号/文件名，UTF-8），
      然后在主线程打开系统分享面板：Intent.createChooser(ACTION_SEND，类型 application/json，EXTRA_STREAM 和 ClipData 都是文件的 content URI，
      FLAG_GRANT_READ_URI_PERMISSION)，面板标题由页面按当前语言传入；EXTRA_EXCLUDE_COMPONENTS 排除 RhythmDesk 自己的接收界面 Inbox。
      面板开始打开时返回 true；文件写不进、面板打不开、或主线程 5 秒内没处理时返回 false（超时后不再打开）。文本上限 3200 万字符。
    - SharedFiles（ContentProvider，authority org.rhythmdesk.app.shared，exported=false，grantUriPermissions=true）：只读地提供这些文件。
      其他应用只有凭分享 Intent 给的临时授权才能读，而且只能读那一个文件；路径必须是「36 位小写编号/安全文件名」，否则一律找不到；
      query 返回 DISPLAY_NAME 与 SIZE，getType 为 application/json，不能写入。文件名去掉 \\ / : * ? " < > | 、控制字符和开头的点，
      超过 200 字节时保留 .rhythm.json 后缀截短。超过一天的旧分享在下一次分享时删除。
  · 页面（共用代码 app.js 的 shareScore()）：生成便携鼓谱文本后，如果有 rhythmDeskShare，就调用 share(文件名, 文本, t('share.chooser'))，返回 true 即结束。
    返回 false、抛出错误或接口不存在（旧外壳）时，按原来的方式保存文件并提示「请将鼓谱文件发给对方，并在 RhythmDesk 中导入。」。
    分享的文本与原来保存的文件完全相同（同样去掉编号预设链接、携带编号预设录音，超出采样预算时先确认）。Win11 与 iPhone 版没有这个接口，行为不变。
  · i18n.js 新增 share.chooser（中文「分享鼓谱」，英文「Share score」），作分享面板的标题。
  · 测试：editor174.e2e.cjs（附录 N）在 https://rhythmdesk.invalid/ 载入 APK 页面，用脚本模拟 rhythmDeskShare：从「⋯」菜单和谱库卡片菜单分享时，
    接口收到正确的文件名、便携鼓谱文本（能读回为同一鼓谱，不含 preset）和中文／英文标题，并且不弹出保存窗口；接口返回 false 或抛错时改为保存，
    保存的文本与要分享的文本相同；没有接口时与 1.73 相同。Win11 页面与 iPhone 离线单文件上仍保存文件。同一测试在 1.73 的安卓页面上失败（接口没有被调用）。
    SharedFilesTest.java（附录 R）在电脑的 Java 上检查文件名清理与截短、路径解析（拒绝 ..、多余的路径段、错误的编号）和过期清理，共 41 项。""",
    'common': """安卓说明书「保存鼓谱／下载备份／分享」一条（中英文，android/source/guide-entries.json）改写分享的说明；关于页「本版更新」（help.aboutUpdate）
  改为 1.74 的内容并保留 1.73 的摘要；Readme 首行改为 1.74 并新增「1.74 更新」。发布日期与 1.73 同为 2026-12-09，日期字符串未改。""",
}

PROMPT_14 = '我需要新的软件版本链接'
PROMPT_14_2 = '我直接打不开，你给我一个可以点击后直接下载的吧，主要是要安卓apk版'

PROMPT_15 = '我想再制作一版这款软件iOS 系统运行的APP版本你可以完成吗？'
PROMPT_15_2 = '如果程序编译你可以做的话先把程序编译成.ipa版本，我可以侧载测试'

SUMMARY_15 = {
    'common': """关于页「本版更新」（help.aboutUpdate，中英文）改为 1.75 的内容（新增 iOS 应用：下载、导出和「分享鼓谱…」打开系统分享面板，
  「用其他应用打开」RhythmDesk 把鼓谱加入谱库），并保留 1.74 的摘要；Readme 首行改为 1.75 并新增「1.75 更新」；版本号改为 1.75。
  发布日期与 1.74 同为 2026-12-09，日期字符串未改。Win11、安卓和 iPhone 网页版的功能没有改动。
  iOS 应用的页面不是用补丁修改出来的：它由 tools/build_ios_page.py 从打过补丁的共用源码重新拼装（见本节后面的「iOS 应用」）。""",
}

IOS_176 = '''
  · Swift 源码、Info.plist、编译流程没有改动；ios/app/project.yml 的 MARKETING_VERSION 改为 1.76、CURRENT_PROJECT_VERSION 改为 176（Info.plist 引用这两个值）。
    App 内的页面 ios/index.html 由 build_ios_page.py 用 1.76 共用源码和改过的 ios/source/guide-entries.json 重新生成。
  · 本轮 .ipa：GitHub Actions 第 48443765777 次运行（提交 c8872ac），编译无 Swift 警告。RhythmDesk-iOS-1.76.ipa 3302263 字节，
    SHA-256 095dd232d58a83594810bb70185e82d846d64818d884235fbec4100afad76ce4；Payload/RhythmDesk.app 中 7 个文件：可执行文件 RhythmDesk（arm64，217888 字节）、
    index.html（5280938 字节，与 ios/index.html 相同）、Assets.car、AppIcon60x60@2x.png、AppIcon76x76@2x~ipad.png、Info.plist（1.76，CFBundleVersion 176，
    包标识 org.rhythmdesk.app，iOS 15.4 起）、PkgInfo；没有签名（_CodeSignature）。用同一侧载工具、同一 Apple ID 覆盖安装 1.75 即可保留谱库和编号预设。'''.strip('\n')

PROMPT_16 = ('呃，我需要现在增加一个功能，这个功能是要把这个别人，呃，在这个预设，就是自己往里上传存储的这个音源的音色的这个库，'
             '可以进行呃下载、保存和这个上传。这样的话，呃，如果有人想呃删除软件，还可以保存这个音色库的这些资料，'
             '可以在下一次的时候直接对这个音色库直接进行。呃呃，填充就不用说每次重新录了。')

SUMMARY_16 = {
    'library': """新增「音色库」：把本机全部编号预设录音（「上传或管理预设…」面板中按乐器、槽位 1–10 保存的 WAV 录音，存于 IndexedDB rhythm-desk.presets）
  导出为一个文件，删除软件、换设备或换浏览器后再导入，不用重新录音。
  · 入口：面板下方新增「音色库」说明和「导出音色库」「导入音色库」两个按钮（index.html；style.css 的 .sound-library）；首页「⋯」菜单在「导入鼓谱…」后
    新增「导入音色库…」「导出音色库…」。预设存储不可用时（presetStorageAvailable 为 false）按钮和菜单项不可用。
  · 文件（model.js 的 SOUND_FORMAT、SOUND_VERSION）：JSON {format:'rhythm-desk-sounds', version:1, exported:导出时间, presets:[{instrument, slot,
    strokes:{鼓音:{name, rate, pcm}}}]}，采样字段与鼓谱文件中的轨道采样相同；文件名 RhythmDesk-音色库-年-月-日.sounds.json（英文界面 RhythmDesk-sound-library-…）。
  · 导出（app.js 的 exportSoundLibrary）：presets.js 新增 recordedPresetSlots()，按乐器、槽位顺序列出有录音的槽位；没有录音时提示「还没有编号预设录音可以导出。」；
    保存方式与「下载」相同（saveScoreExport：Windows 选文件夹并检查重名，iPhone／iOS 分享面板，安卓系统保存窗口），完成后提示文件名和预设数。
  · 读取检查（model.js 的 readSoundLibrary）：格式名与版本（版本更新时提示先更新软件）、乐器名（Object.hasOwn(TYPES, …)）、槽位 1–10 且不重复、
    采样用鼓谱文件的同一检查 readSamples；任何一条不合格就整份拒绝，提示「这不是有效的音色库文件。」，什么也不写入；列表为空时提示「音色库文件中没有录音。」。
  · 导入（app.js 的 importSoundLibrary）：本机空槽位直接导入；本机已有、内容相同的槽位跳过；已有不同录音的槽位先弹窗（新增 soundImportPanel）：
    「覆盖」用文件中的录音替换整个槽位（文件中没有的鼓音恢复内置），「保留已有」只导入空槽位，「取消」不写入。presets.js 新增 writePresetSlots()，
    在一个事务中写入全部槽位。写入后刷新谱面上的预设名称和打开中的面板，提示导入数（和保留数）。
  · 用「导入鼓谱…」、安卓「用其他应用打开」「分享」或 iOS「用其他应用打开」打开音色库文件时，openScoreText 按 format 识别，同样导入音色库，不会加入谱库。
  · 「本轨专用」采样随鼓谱保存，不属于音色库。新增中英文文字各 19 条（i18n.js 的 sound.*）。""",
    'common': """说明书：首页「右上角「⋯」与语言按钮」一条加入音色库；「混音与自定义采样」中「采样限制」后新增「音色库（导出／导入）」；「备份与跨设备」加入
  用音色库带走编号预设；安卓与 iOS 的「保存鼓谱／下载备份／分享」条目加入「音色库文件（.sounds.json）会导入音色库」（iOS 条目不经补丁，直接修改
  ios/source/guide-entries.json，见本节后面）。关于页「本版更新」（help.aboutUpdate，中英文）改为 1.76 的内容，并保留 1.75 的摘要；Readme 首行改为 1.76
  并新增「1.76 更新」；版本号改为 1.76，发布日期改为 2026-12-10。""",
}

PROMPT_17 = ('我现在还要再添加一个功能，这个功能是，呃，在换行的时候可以做一个设置，就是可以让两个不同的轨道锁定同时换行、同步换行的这么一个功能。'
             '这个功能描述是这样的啊，就是首先它，比如说墩墩墩墩这个乐器，它有一个铃 bell，这个 bell 和这个墩墩，他们在换行的时候可以选择锁定他们两个。'
             '两个乐器，两个轨道，让它两个轨道在换行的时候变成两行两行两行的换，啊，来保证他们的这个画面能在同一个同一个轨道的这个距距离最近，'
             '然后能分得清楚他们之间的合作的合拍的这个效果是什么样，可以看得很清楚。这个是在这个古谱导出的时候非常有用，所以呢，'
             '在这个编辑的时候呢，要有要能做这样的编辑，让它能在古谱这个导出的时候形成这样的展示的这个效果。')

SUMMARY_17 = {
    'linebreak': """新增「同步换行」：把相邻的两条轨道（例如 Dununba 与它的 Bell）锁定在一起换行。锁定后两轨的行上下交替排列（上轨第 1 行、下轨第 1 行、
  上轨第 2 行、下轨第 2 行……），换行位置始终一致，每行左侧标注轨道名，一道竖线把每一对行连在一起；导出 JPG／PDF 谱面时同样成对排列。
  只改变显示，播放、循环和音符不受影响；锁定、取消、换行都可以撤销。
  · 数据（model.js）：两条轨道互相记录对方的 id（track.lineLink）。lineLinkPartner(doc, track) 只承认紧挨着、并且互相指向的轨道；restoreLineLinks
    删除失效的锁定（对方被删除、不再相邻或不再指回）。文件格式的版本号不变：readProject 读取 lineLink（只接受 1–40 个字母、数字、连字符），
    读完全部轨道后先 restoreTrackPairs 再 syncLineLinks；1.76 及更早的版本读文件时忽略这个字段，两轨照常各自显示。
  · 保持一致（model.js 的 syncLineLinks，app.js 的 change() 在每次修改后调用）：两轨在共同的小节范围内换行不同时，若这次修改只改动了下轨的换行，
    上轨改用下轨的；其他情况下轨改用上轨的。copyLineBreaks 复制时保留目标轨在对方最后一个小节之后的换行（较长一轨多出的行）。
    因此在任一轨的小节竖线上换行或取消换行、插入或删除小节、清除换行，另一轨都跟着改。同步改动了另一轨时整个谱面重画。
  · 菜单（app.js）：轨道标题「⋯」中，未锁定时在「清除本音轨换行」后列出「与上方『轨道名』同步换行」「与下方『轨道名』同步换行」（只列出存在的邻轨，
    邻轨已与别的轨道锁定时不可用）；锁定后改为「清除两轨换行」和「取消与『轨道名』同步换行」。锁定时，所用菜单的那一轨有换行就把换行交给另一轨，
    没有就采用另一轨的（linkTrackLines）。取消后两轨各自保留现在的换行（unlinkTrackLines）。小节竖线菜单的换行项在锁定时写作
    「在此换行（与『轨道名』同步，只改显示）」「取消换行（与『轨道名』同步）」，完成后的提示同时写出两个轨道名。
  · 轨道顺序（model.js 的 trackBlocks）：锁定的两轨合为一组，上移／下移时一起移动（Bell／Drum 配对同样保持）；「复制本轨道」的副本放在这组下方，
    副本不带锁定（duplicateTrack 删除 copy.lineLink）；删除其中一轨后另一轨自动解除锁定。
  · 显示（app.js 的 renderScore，style.css）：锁定的两轨放进同一个 div.staff-link（纵向 flex），两轨的 section 设为 display: contents，
    用 CSS order 排列：两轨标题在最上面（上轨 0、下轨 1），第 i 行为 2 + 2i（上轨）或 3 + 2i（下轨）；某一轨较长时，多出的行排在最后。
    每行左侧留出 136 px（手机 98 px），放 span.line-brace（竖线）和 span.line-tag（轨道名，16 px，手机 14 px，放不下时以「…」结尾，鼠标悬停显示全名）。
    只重画一轨时，lineLinkLayoutFits 检查它是否仍在正确的盒子里，否则整个谱面重画。
  · 导出（score-export.js）：display: contents 的轨道没有自己的方框，行的位置改由所在的 .staff-link 给出；竖线导出为圆角矩形，轨道名用
    scoreFitText 按屏幕上同样的宽度截断（canvas measureText，以「…」结尾），因此导出的谱面与屏幕一致。新增中英文文字各 10 条（i18n.js 的 bar.*Linked、track.*）。""",
    'common': """说明书：「轨道标题「⋯」」一条加入同步换行的菜单项和成组移动；「小节边界竖线」后新增「同步换行（两轨交替排列）」；「导出谱面」加入两轨成对排列和轨道名
  （中英文说明书相同；安卓与 iOS 的专用说明书条目没有改动）。关于页「本版更新」（help.aboutUpdate，中英文）改为 1.77 的内容，并保留 1.76 的摘要；
  Readme 首行改为 1.77 并新增「1.77 更新」；版本号改为 1.77，发布日期仍为 2026-12-10。""",
}

IOS_177 = '''
  · Swift 源码、Info.plist、编译流程、ios/source（bridge.js、guide-entries.json）没有改动；ios/app/project.yml 的 MARKETING_VERSION 改为 1.77、
    CURRENT_PROJECT_VERSION 改为 177。App 内的页面 ios/index.html 由 build_ios_page.py 用 1.77 共用源码重新生成。
  · 本轮 .ipa：GitHub Actions 第 48456733071 次运行（提交 2d446e5），编译无 Swift 警告。RhythmDesk-iOS-1.77.ipa 3307383 字节，
    SHA-256 6427bcbc534fea57388261ae1cf42b245a42c119cddf65678131a4634877a92c；Payload/RhythmDesk.app 中 7 个文件：可执行文件 RhythmDesk（arm64，217888 字节）、
    index.html（5296657 字节，与 ios/index.html 相同）、Assets.car、AppIcon60x60@2x.png、AppIcon76x76@2x~ipad.png、Info.plist（1.77，CFBundleVersion 177，
    包标识 org.rhythmdesk.app，iOS 15.4 起）、PkgInfo；没有签名（_CodeSignature）。用同一侧载工具、同一 Apple ID 覆盖安装 1.76 即可保留谱库和编号预设。'''.strip('\n')

PROMPT_18 = '可以支持三条以上轨道一起同步换行吗'

SUMMARY_18 = {
    'groups': """「同步换行」从两条轨道扩展为任意多条相邻轨道组成的「同步换行组」，例如 Kenkeni Bell、Kenkeni、Sangba Bell、Sangba、Dununba Bell、Dununba
  六条轨道一组。组内各轨的行逐段交替排列（各轨第 1 行、各轨第 2 行……），换行位置始终一致，每行左侧标注轨道名，同一段的各行由一道连续的竖线连在一起；
  导出 JPG／PDF 谱面相同。只改变显示，播放、循环和音符不受影响；锁定、合并、退出、取消、换行都可以撤销。
  · 数据（model.js）：组内每条轨道记录同一个组标签 track.lineGroup（g1、g2……）；一组是标签相同、紧挨着的两条或更多轨道。lineGroupOf(doc, track)
    返回轨道所在的组（不足两条时为 null），lineGroups(doc) 从上到下列出全部组，newLineGroupLabel 取第一个未用的标签。restoreLineGroups 删除只剩
    一条轨道的标签，并给后面重复使用同一标签的另一段换一个新标签。1.77 的 track.lineLink（互相指向的两轨）不再写入：readProject 读取 lineLink 和
    lineGroup（都只接受 1–40 个字母、数字、连字符），读完全部轨道后先 restoreTrackPairs，再由 readLineLinks 把 1.77 文件中互相指向的相邻两轨各自
    转换成一组（相邻的两对各得一个标签，不会合并）并删除 lineLink，最后 syncLineGroups 清理标签、统一换行。文件格式的版本号不变；1.77 及更早的版本
    读 1.78 的文件时忽略 lineGroup，各轨照常各自显示。
  · 保持一致（model.js 的 alignLineBreaks、syncLineGroups，app.js 的 change() 在每次修改后调用）：每个小节之前是否换行，取自按顺序排在最前、
    并且有这个小节的那一轨，因此较长的轨道在较短轨道结束之后保留自己的换行。一次修改只改动了组内一轨的换行时，这一轨排在最前、带动其他各轨；
    否则（以及读文件时）从上到下。两轨一组时与 1.77 的规则相同。1.77 的 lineLinkPartner、restoreLineLinks、copyLineBreaks、sameLineBreaks、
    syncLineLinks、unlinkTrackLines 由这些函数取代。
  · 锁定（linkTrackLines）：轨道与相邻轨道同步换行时，双方原来所在的组合成一组（两组相邻时也直接合并）；所用菜单的那一轨有换行，就由它和它原来的组
    带动其他轨道，没有换行就由另一侧带动。组标签取合并后最上一轨或最下一轨已有的标签，都没有时取新标签。leaveLineGroup 让一轨退出（删除它的标签后
    调用 restoreLineGroups：它上方、下方的轨道各自仍成组，只剩一条的解除）；unlinkLineGroup 取消整组。各轨都保留当时的换行。
  · 菜单（app.js）：轨道标题「⋯」中，相邻轨道只要不在本组内，就列出「与上方『轨道名』同步换行」「与下方『轨道名』同步换行」（1.77 在邻轨已锁定时
    不可用；现在可用，选中后两组合并）。两轨一组时仍为「清除两轨换行」「取消与『轨道名』同步换行」；三轨以上时为「清除同步的 N 条轨道的换行」
    「退出同步换行（仅本轨）」「取消全部 N 条轨道的同步换行」。小节竖线菜单：两轨一组时同 1.77，三轨以上时为「在此换行（同步的 N 条轨道，只改显示）」
    「取消换行（同步的 N 条轨道）」。完成后的提示列出所有跟着改变的轨道（trackNameList：「A」、「B」与「C」，英文 “A”, “B” and “C”）；
    只有本轨改变（例如较长轨道多出的小节）时用普通的提示。
  · 轨道顺序（model.js 的 trackBlocks）：同一组的各块合成一块，整组上下移动（Bell／Drum 配对同样保持）；「复制本轨道」的副本放在整组下方，
    不带组标签（duplicateTrack 删除 copy.lineGroup）；删除组内一轨后，其余仍相邻的轨道继续同步，只剩一轨时解除。
  · 显示（app.js 的 renderScore，style.css）：一组的各轨放进同一个 div.staff-link，各轨的 section 设为 display: contents。CSS order：组内第 m 轨
    （从 0 起）的标题为 m，第 i 行为 N + i×N + m（N 为组内轨道数），所以全部标题在最上，下面一段一段排列；某一轨较长时，多出的行排在最后。
    按各轨的行数（lineCounts）判断，每段的第一行加 row-first、最后一行加 row-last（某段只有部分轨道有行时同样正确）；不是段首的行去掉上边距和上边框；
    竖线 span.line-brace 在每行内从上到下（top: 0; bottom: 0），段首的从 38 px 起，段尾的在离底边 6 px 处结束，因此一段各行的竖线连成一条。
    只重画一轨时，lineLinkLayoutFits 检查盒子里的轨道是否正好是这一组，否则整个谱面重画。
  · 导出（score-export.js 未改）：导出按屏幕上的元素位置取轨道名和竖线，因此三轨以上的组同样逐段交替排列，每段一条连续的竖线。
    新增中英文文字各 10 条（i18n.js 的 bar.breakGroup、bar.unbreakGroup、bar.breakOnGroup、bar.breakOffGroup、track.clearGroupBreaks、
    track.leaveLines、track.unlinkGroup、track.groupLinked、track.groupUnlinked、track.groupLeft）。""",
    'common': """说明书：「轨道标题「⋯」」一条改为同步换行的轨道作为一组移动、副本放在同步换行组下方；「小节边界竖线」改为同组的其他轨道随之相同；
  「同步换行（两轨交替排列）」改名为「同步换行（多轨交替排列）」并重写（三轨以上成组、两组合并、退出本轨与取消整组、1.77 的文件）；「导出谱面」改为
  同步换行的轨道（英文说明书相应修改，条目标题不变；安卓与 iOS 的专用说明书条目没有改动）。关于页「本版更新」（help.aboutUpdate，中英文）改为 1.78 的内容，
  并保留 1.77 的摘要；Readme 首行改为 1.78 并新增「1.78 更新」；版本号改为 1.78，发布日期仍为 2026-12-10。""",
}

IOS_178 = '''
  · Swift 源码、Info.plist、编译流程、ios/source（bridge.js、guide-entries.json）没有改动；ios/app/project.yml 的 MARKETING_VERSION 改为 1.78、
    CURRENT_PROJECT_VERSION 改为 178。App 内的页面 ios/index.html 由 build_ios_page.py 用 1.78 共用源码重新生成。
  · 本轮 .ipa：GitHub Actions 第 48462245944 次运行（提交 f6e2016），编译无 Swift 警告。RhythmDesk-iOS-1.78.ipa 3309742 字节，
    SHA-256 f42e1ae36f3b9f2d010d7758daacb6e6fd983002a3fa617780c45c24cb497f46；Payload/RhythmDesk.app 中 7 个文件：可执行文件 RhythmDesk（arm64，217888 字节）、
    index.html（5304741 字节，与 ios/index.html 相同）、Assets.car、AppIcon60x60@2x.png、AppIcon76x76@2x~ipad.png、Info.plist（1.78，CFBundleVersion 178，
    包标识 org.rhythmdesk.app，iOS 15.4 起）、PkgInfo；没有签名（_CodeSignature）。用同一侧载工具、同一 Apple ID 覆盖安装 1.77 即可保留谱库和编号预设。'''.strip('\n')


def foreign_round(before_dir, after_dir):
    """File-level summary of 1.68 -> 1.70, which another developer made outside these patch lists."""
    out = []
    root_a, root_b = before_dir / 'RhythmDesk-Win11', after_dir / 'RhythmDesk-Win11'
    names = sorted({p.relative_to(root_a).as_posix() for p in root_a.rglob('*') if p.is_file()} |
                   {p.relative_to(root_b).as_posix() for p in root_b.rglob('*') if p.is_file()})
    for name in names:
        a, b = root_a / name, root_b / name
        if a.exists() and b.exists() and a.read_bytes() == b.read_bytes():
            continue
        if not b.exists():
            out.append(f'  删除  {name}')
        elif not a.exists():
            out.append(f'  新增  {name}' + (f'（{len(lines_of(b))} 行）' if b.suffix in ('.js', '.cjs', '.py', '.txt', '.html', '.css') else ''))
        elif b.suffix in ('.js', '.cjs', '.py', '.txt', '.html', '.css'):
            matcher = difflib.SequenceMatcher(a=lines_of(a), b=lines_of(b), autojunk=False)
            removed = sum(a2 - a1 for op, a1, a2, b1, b2 in matcher.get_opcodes() if op != 'equal')
            added = sum(b2 - b1 for op, a1, a2, b1, b2 in matcher.get_opcodes() if op != 'equal')
            out.append(f'  修改  {name}（删 {removed} 行、增 {added} 行）')
        else:
            out.append(f'  修改  {name}')
    return out


def lines_of(path):
    return path.read_text(encoding='utf-8').split('\n')


def locate(text, passage):
    """Every occurrence of `passage`, widened to whole lines: [(first_line, last_line, lines_text)]."""
    found, start = [], 0
    while passage and (index := text.find(passage, start)) >= 0:
        line_start = text.rfind('\n', 0, index) + 1
        end = index + len(passage) - (1 if passage.endswith('\n') else 0)
        line_end = text.find('\n', end)
        line_end = len(text) if line_end < 0 else line_end
        first = text.count('\n', 0, line_start) + 1
        whole = text[line_start:line_end]
        found.append((first, first + whole.count('\n'), whole))
        start = index + len(passage)
    return found


def numbered(passage, first):
    rows = passage.split('\n')
    width = len(str(first + len(rows) - 1))
    return '\n'.join(f'{first + i:>{width}} | {row}' for i, row in enumerate(rows))


def where(found, before=False):
    if not found:
        return ('（这段文字由本轮前面的修改产生，修改前的原文件中没有）' if before
                else '（本轮后续修改又改动了这段，最终代码见后面的修改）')
    return '、'.join(f'第 {a} 行' if a == b else f'第 {a}–{b} 行' for a, b, _ in found)


def block(title, passage, found):
    out = [f'【{title}】{where(found, title.startswith("修改前")) if passage else ""}', RULE]
    if passage == '':
        out.append('（整段删除，此处不再有代码）')
    elif not found:
        out.append(passage)
    else:
        for index, (first, _, whole) in enumerate(found):
            if index:
                out.append('……')
            out.append(numbered(whole, first))
    out.append(RULE)
    return out


ANDROID_SOURCE = 'android-source/'  # android/source of the repository, as kept in the version folders


def source_path(module, kind):
    """(file under a version folder, path shown in the document) for an edit kind."""
    android = getattr(module, 'ANDROID_FILES', {})
    if kind in android:
        return ANDROID_SOURCE + android[kind], 'android/source/' + android[kind]
    return UI + module.FILES[kind], UI.replace('RhythmDesk-Win11/', '') + module.FILES[kind]


def edits_section(module, version_from, version_to, before_dir, after_dir, summaries):
    out = []
    kinds = {e[0] for e in module.EDITS}
    before_text = {kind: (before_dir / source_path(module, kind)[0]).read_text(encoding='utf-8') for kind in kinds}
    after_text = {kind: (after_dir / source_path(module, kind)[0]).read_text(encoding='utf-8') for kind in kinds}
    android_before = (before_dir / 'index.html').read_text(encoding='utf-8')
    android_after = (after_dir / 'index.html').read_text(encoding='utf-8')
    order = list(module.SECTIONS)
    number = 0
    for tag in order:
        items = [e for e in module.EDITS if e[3] == tag]
        android_only = sum(e[0] in getattr(module, 'ANDROID_FILES', {}) for e in items)
        out += ['', HEAVY, f'{module.SECTIONS[tag]}（{version_from} → {version_to}）', HEAVY, '', '修改说明：', '  ' + summaries[tag], '',
                f'本需求共 {len(items)} 处代码修改。每处修改同时写入 Win11 源码与安卓页面 assets/index.html（两者代码相同，行号不同）。'
                if not android_only else
                f'本需求共 {len(items)} 处代码修改。共用代码的修改同时写入 Win11 源码与安卓页面 assets/index.html（两者代码相同，行号不同）；'
                f'其中 {android_only} 处是安卓专用代码，写入 android/source/ 与安卓页面。']
        for kind, old, new, _, *rest in items:
            number += 1
            shown = source_path(module, kind)[1]
            out += ['', f'修改 {number}：{shown}'
                    + (f'（同一写法出现 {rest[0]} 处，全部替换）' if rest and rest[0] > 1 else ''),
                    f'  安卓 assets/index.html：修改前 {where(locate(android_before, old), True)}；修改后 {where(locate(android_after, new)) if new else "（删除）"}']
            out += block(f'修改前 {version_from}', old, locate(before_text[kind], old))
            out += block(f'修改后 {version_to}', new, locate(after_text[kind], new) if new else [])
    return out


def span(first, last):
    return f'第 {first} 行' if first == last else f'第 {first}–{last} 行'


def diff_blocks(label, before_lines, after_lines, version_from, version_to, after_numbering=False):
    """Before/after blocks for each changed run of lines. With after_numbering, both blocks use the
    line numbers of the new file (used where the old side already carries this round's feature edits)."""
    out = []
    matcher = difflib.SequenceMatcher(a=before_lines, b=after_lines, autojunk=False)
    for op, a1, a2, b1, b2 in matcher.get_opcodes():
        if op == 'equal':
            continue
        first = b1 + 1 if after_numbering else a1 + 1
        note = f'（{version_to} 文件行号，版本号替换不改变行数）' if after_numbering else ''
        before = '\n'.join(before_lines[a1:a2])
        after = '\n'.join(after_lines[b1:b2])
        out += ['', label,
                f'【修改前 {version_from}】' + (span(first, first + a2 - a1 - 1) + note if a2 > a1 else f'（第 {a1} 行之后，原无此内容）'), RULE,
                numbered(before, first) if a2 > a1 else '（无）', RULE,
                f'【修改后 {version_to}】' + (span(b1 + 1, b2) if b2 > b1 else '（删除）'), RULE,
                numbered(after, b1 + 1) if b2 > b1 else '（删除）', RULE]
    return out


def apply_edits(module, kind, text):
    for k, old, new, _, *rest in module.EDITS:
        if k == kind:
            text = text.replace(old, new)
    return text


def other_changes(module, version_from, version_to, before_dir, after_dir, extra_files, renamed):
    out = ['', HEAVY, f'版本号、说明文件、测试与其他文件（{version_from} → {version_to}）', HEAVY,
           '以下改动不属于上面的功能修改清单，按文件逐段列出修改前／修改后。']
    for kind, name in module.FILES.items():
        before = apply_edits(module, kind, (before_dir / UI / name).read_text(encoding='utf-8')).split('\n')
        after = lines_of(after_dir / UI / name)
        if before != after:
            out += ['', f'■ {UI.replace("RhythmDesk-Win11/", "")}{name}：版本号与日期（功能修改之外的差异）']
            out += diff_blocks(f'{name}', before, after, version_from, version_to, after_numbering=True)
    for name in extra_files:
        a, b = before_dir / name, after_dir / name
        old_name = renamed.get(name)
        if old_name:
            a = before_dir / old_name
        if not b.exists():
            continue
        before = lines_of(a) if a.exists() else []
        after = lines_of(b)
        if before == after:
            continue
        title = f'■ {name.replace("RhythmDesk-Win11/", "")}' + (f'（由 {old_name.split("/")[-1]} 改名）' if old_name else '')
        out += ['', title]
        out += diff_blocks(name.split('/')[-1], before, after, version_from, version_to)
    return out


def android_page_extra(version_from, version_to, before_dir, after_dir, module):
    """Android page differences beyond the edit list: only version strings are expected."""
    before = (before_dir / 'index.html').read_text(encoding='utf-8')
    for kind in list(module.FILES) + list(getattr(module, 'ANDROID_FILES', {})):
        before = apply_edits(module, kind, before)
    after = (after_dir / 'index.html').read_text(encoding='utf-8')
    strip = lambda text: re.sub(r'data:[a-z/+-]+;base64,[A-Za-z0-9+/=]+', 'DATA…', text).split('\n')
    out = ['', f'■ 安卓 assets/index.html：版本号与日期（功能修改之外的差异）']
    out += diff_blocks('assets/index.html', strip(before), strip(after), version_from, version_to, after_numbering=True)
    return out


def android_source_changes(module, version_from, version_to, before_dir, after_dir):
    """android/source differences beyond the edit list (version strings in the Android app.js)."""
    out = []
    files = {'app': 'app.js', **getattr(module, 'ANDROID_FILES', {})}
    for kind, name in files.items():
        before = apply_edits(module, kind, (before_dir / ANDROID_SOURCE / name).read_text(encoding='utf-8')).split('\n')
        after = lines_of(after_dir / ANDROID_SOURCE / name)
        if before != after:
            out += ['', f'■ android/source/{name}：版本号（功能修改之外的差异）']
            out += diff_blocks(name, before, after, version_from, version_to, after_numbering=True)
    return out


def manifest_xml(data):
    """Binary AndroidManifest.xml as indented XML text (enough for RhythmDesk's manifest)."""
    import struct
    pos, pool, lines, depth = 8, [], [], 0
    resources = {0x01030010: '@android:style/Theme.Translucent.NoTitleBar', 0x7f010000: '@0x7f010000（App 图标，resources.arsc 中，未改）'}
    while pos < len(data):
        kind, _, size = struct.unpack_from('<HHI', data, pos)
        if kind == 0x0001:
            _, header, _, count, _, flags, start, _ = struct.unpack_from('<HHIIIIII', data, pos)
            offsets = struct.unpack_from(f'<{count}I', data, pos + header)
            pool = []
            for offset in offsets:
                at = pos + start + offset
                if flags & 0x100:
                    at += 2 if data[at] & 0x80 else 1
                    length = data[at]
                    if length & 0x80:
                        length, at = ((length & 0x7f) << 8) | data[at + 1], at + 2
                    else:
                        at += 1
                    pool.append(data[at:at + length].decode('utf-8'))
                else:
                    length = struct.unpack_from('<H', data, at)[0]
                    pool.append(data[at + 2:at + 2 + 2 * length].decode('utf-16le'))
        elif kind == 0x0102:
            name, attr_start, attr_size, attr_count = struct.unpack_from('<iHHH', data, pos + 20)
            attrs = []
            for index in range(attr_count):
                at = pos + 16 + attr_start + index * attr_size
                namespace, attr, raw, _, _, value_type, value = struct.unpack_from('<iiiHBBI', data, at)
                prefix = 'android:' if namespace >= 0 else ''
                if value_type == 0x03:
                    shown = pool[value]
                elif value_type == 0x10:
                    shown = str(value)
                elif value_type == 0x11:
                    shown = hex(value)
                elif value_type == 0x12:
                    shown = 'true' if value else 'false'
                elif value_type == 0x01:
                    shown = resources.get(value, f'@0x{value:08x}')
                else:
                    shown = f'(type 0x{value_type:x}) {value}'
                attrs.append(f'{prefix}{pool[attr]}="{shown}"')
            lines.append('  ' * depth + f'<{pool[name]}' + ''.join(' ' + a for a in attrs) + '>')
            depth += 1
        elif kind == 0x0103:
            depth -= 1
            name = struct.unpack_from('<i', data, pos + 20)[0]
            if lines[-1].startswith('  ' * depth + f'<{pool[name]}') and lines[-1].endswith('>') and not lines[-1].endswith('/>'):
                lines[-1] = lines[-1][:-1] + ' />'
            else:
                lines.append('  ' * depth + f'</{pool[name]}>')
        pos += size
    return lines


def manifest_section(version_from, version_to, before_dir, after_dir):
    before = manifest_xml((before_dir / 'AndroidManifest.xml').read_bytes())
    after = manifest_xml((after_dir / 'AndroidManifest.xml').read_bytes())
    out = ['', '■ 安卓 AndroidManifest.xml（二进制 Android XML；下面是解码后的文字形式，属性按文件中的顺序）']
    out += diff_blocks('AndroidManifest.xml', before, after, version_from, version_to)
    out += ['', f'【{version_to} 清单全文（解码）】', RULE, numbered('\n'.join(after), 1), RULE]
    return out


def appendix_files(files):
    out = []
    for path, title in files:
        posix = Path(path).as_posix()
        shown = ('RhythmDesk-Win11/' + posix.split('/RhythmDesk-Win11/', 1)[1] if '/RhythmDesk-Win11/' in posix
                 else 'android/shell/' + posix.split('/android-shell/', 1)[1] if '/android-shell/' in posix
                 else '.github/' + posix.split('/.github/', 1)[1] if '/.github/' in posix
                 else 'ios/' + posix.split('/ios/', 1)[1] if '/ios/' in posix
                 else 'tools/' + posix.split('/tools/', 1)[1])
        out += ['', HEAVY, title, HEAVY, f'文件：{shown}', RULE, numbered(Path(path).read_text(encoding='utf-8').rstrip('\n'), 1), RULE]
    return out


def section_176():
    """Section 19: the sound library (1.75 -> 1.76)."""
    out = ['', HEAVY, '十九、第 16 段提示词的程序修改（1.75 → 1.76）', HEAVY,
           '说明：「修改前」取自 1.75 文件，「修改后」取自 1.76 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/，'
           'android/source/ 是仓库中的安卓专用页面源码。',
           f'本轮补丁清单：tools/patch176.py（{len(patch176.EDITS)} 处页面修改，其中 2 处是安卓专用说明书条目）。iOS 页面由 build_ios_page.py 重新生成，'
           'iOS 说明书条目的同一句话直接写在 ios/source/guide-entries.json 中（见本节「版本号、说明文件、测试与其他文件」）。']
    out += edits_section(patch176, '1.75', '1.76', V175, V176, SUMMARY_16)
    files = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
             'RhythmDesk-Win11/source/tests/interaction176.cjs', 'RhythmDesk-Win11/source/tests/playback176.cjs',
             'RhythmDesk-Win11/source/tests/offline176.cjs', 'RhythmDesk-Win11/source/tests/tempo176.cjs',
             'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
             'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
             'ios/source/guide-entries.json', 'ios/app/project.yml', 'tools/android_manifest.py', 'tools/build_ios_page.py']
    renamed = {f'RhythmDesk-Win11/source/tests/{n}176.cjs': f'RhythmDesk-Win11/source/tests/{n}175.cjs'
               for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch176, '1.75', '1.76', V175, V176, files, renamed)
    out += android_source_changes(patch176, '1.75', '1.76', V175, V176)
    out += android_page_extra('1.75', '1.76', V175, V176, patch176)
    out += manifest_section('1.75', '1.76', V175, V176)
    out += ['', '■ 安卓 APK 的条目', RULE,
            '修改前 1.75：21 个条目。',
            '修改后 1.76：21 个条目，顺序不变。只有 AndroidManifest.xml（versionCode 176、versionName 1.76）和 assets/index.html 内容改变；',
            '             classes.dex、classes2.dex（18044 字节，与 1.74、1.75 相同）、resources.arsc 等其余 19 个条目与 1.75 逐字节相同。签名证书不变。', RULE,
            '', '■ iOS 应用', IOS_176,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor176.e2e.cjs  —— 1.76 的 Playwright 测试（音色库），全文见附录 AD。',
            '  tools/patch176.py。',
            '  playback175.cjs、tempo175.cjs 改名为 playback176.cjs、tempo176.cjs，内容未变（因此上面没有列出）。',
            '  android/shell（Inbox、App、Share、SharedFiles）、android/source/bridge.js、ios/source/bridge.js、ios/app/Sources、Info.plist、',
            '  .github/workflows/ios.yml、tools/build_android_page.py、tools/build_ios_page.py 本轮未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 编号预设只保存在当前浏览环境的 IndexedDB 中：删除 App（安卓、iOS）、清除网站数据或换浏览器都会丢失。音色库文件是唯一的备份方式；',
            '    「本轨专用」采样本来就随鼓谱文件保存，不需要音色库。用「下载」保存的鼓谱只记录轨道用的预设编号（preset 字段），在另一台设备上要先导入音色库才有相同的声音',
            '    （没有该预设时用内置音色；「分享鼓谱…」会尝试把编号预设录音带进文件）。',
            '  · 音色库文件可能很大：一个 1.5 秒、48 kHz 的鼓音约 19 万个 base64 字符，单字符鼓音共 17 个（Djembe 6、Shekere 1、Kenkeni 3、Sangba 3、Dununba 3、Bell 1），',
            '    10 个槽位全部录满约 31 MiB，仍小于安卓 Inbox 和 iOS App 接收文件的 32 MiB 上限；面板里的「导入音色库」直接读文件，没有这个上限。',
            '  · 导出用的是和「下载」相同的 saveScoreExport，因此 Windows 会检查同名文件（覆盖、保留两个、取消），安卓的系统保存窗口自己处理重名。',
            '  · 导入整份检查后才写入；写入在一个 IndexedDB 事务中完成，中途失败不会留下一半的槽位。「覆盖」替换整个槽位，所以本机该槽位多出的鼓音会恢复内置，',
            '    这样同一槽位不会混用两次录音。',
            '  · 判断「内容相同」比较文件名、采样率和 pcm 全文；只改了文件名的录音也算不同，会询问。',
            '  · 一次收到多个音色库文件（安卓一次分享多个、iOS 一次打开多个）时，桥接在打开每个文件前关闭弹窗、而导入进行中会跳过新的导入，',
            '    因此只有第一个文件被处理；若第一个需要询问，弹窗被第二个文件关闭，相当于取消。一次只收一个音色库文件时没有这个问题。',
            '  · 导入后，谱面上的预设名称立即刷新；下次播放时，使用这些槽位的轨道即用新录音（audio.js 的解码缓存以采样对象为键，导入的录音是新对象）。']
    return out


def section_177():
    """Section 20: synchronized line breaks (1.76 -> 1.77)."""
    out = ['', HEAVY, '二十、第 17 段提示词的程序修改（1.76 → 1.77）', HEAVY,
           '说明：「修改前」取自 1.76 文件，「修改后」取自 1.77 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/，'
           'android/source/ 是仓库中的安卓专用页面源码。',
           f'本轮补丁清单：tools/patch177.py（{len(patch177.EDITS)} 处页面修改，全部是共用代码，app.js 的修改同样写入 android/source/app.js）。'
           'iOS 页面由 build_ios_page.py 重新生成；安卓与 iOS 的专用说明书条目没有改动。']
    out += edits_section(patch177, '1.76', '1.77', V176, V177, SUMMARY_17)
    files = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
             'RhythmDesk-Win11/source/tests/interaction177.cjs', 'RhythmDesk-Win11/source/tests/playback177.cjs',
             'RhythmDesk-Win11/source/tests/offline177.cjs', 'RhythmDesk-Win11/source/tests/tempo177.cjs',
             'RhythmDesk-Win11/source/tests/editor176.e2e.cjs',
             'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
             'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
             'ios/source/guide-entries.json', 'ios/app/project.yml', 'tools/android_manifest.py', 'tools/build_ios_page.py']
    renamed = {f'RhythmDesk-Win11/source/tests/{n}177.cjs': f'RhythmDesk-Win11/source/tests/{n}176.cjs'
               for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch177, '1.76', '1.77', V176, V177, files, renamed)
    out += android_source_changes(patch177, '1.76', '1.77', V176, V177)
    out += android_page_extra('1.76', '1.77', V176, V177, patch177)
    out += manifest_section('1.76', '1.77', V176, V177)
    out += ['', '■ 安卓 APK 的条目', RULE,
            '修改前 1.76：21 个条目。',
            '修改后 1.77：21 个条目，顺序不变。只有 AndroidManifest.xml（versionCode 177、versionName 1.77）和 assets/index.html 内容改变；',
            '             classes.dex、classes2.dex（18044 字节，与 1.74–1.76 相同）、resources.arsc 等其余 19 个条目与 1.76 逐字节相同。签名证书不变。', RULE,
            '', '■ iOS 应用', IOS_177,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor177.e2e.cjs  —— 1.77 的 Playwright 测试（同步换行），全文见附录 AE。',
            '  tools/patch177.py。',
            '  playback176.cjs、tempo176.cjs 改名为 playback177.cjs、tempo177.cjs，内容未变（因此上面没有列出）。',
            '  editor176.e2e.cjs 只放宽了关于页的检查：1.77 起音色库写在「上一版」中，不再是「本版」的开头（见上面的修改）。',
            '  android/shell、android/source 的 bridge.js 与 guide-entries.json、ios/source、ios/app/Sources、Info.plist、',
            '  .github/workflows/ios.yml、tools/build_android_page.py、tools/build_ios_page.py、tools/repack_apk.py 本轮未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 同步换行和换行一样只改变显示：播放顺序、循环、速度和音符都不变，播放时的蓝色方框照常跟随两轨。',
            '  · 锁定记录在两条轨道上（lineLink 指向对方），而且两轨必须紧挨着。trackBlocks 把锁定的两轨合成一组，所以上移／下移不会把它们分开；',
            '    即使文件被手工改坏（只有一边指向、对方不存在、中间隔了轨道），readProject 和每次修改后的 restoreLineLinks 都会删掉失效的锁定，不会出错。',
            '  · 旧版本：文件格式的版本号没有变，1.76 及更早的版本能打开 1.77 的文件，只是两轨各自显示；用旧版本保存后锁定消失（换行位置保留）。',
            '  · 「谁跟谁」的规则：只改了下轨换行时上轨跟下轨，其余情况（只改上轨、两轨都改、读文件）下轨跟上轨。在某一轨插入或删除小节，',
            '    该轨的换行位置随小节移动，另一轨也跟着改成同样的位置；两轨长度不同时，较长一轨在较短一轨最后一个小节之后的换行保留各自的。',
            '  · 交替排列靠 CSS：两轨的 section 设为 display: contents，行元素直接成为 .staff-link 的子项，用 order 排序。因此 section 自身没有方框，',
            '    凡是按 section 的 getBoundingClientRect 计算位置的代码都要改用 .staff-link（score-export.js 已改）；查找轨道的代码仍可用 section.staff[data-track-id]。',
            '  · 只重画一轨（例如在一轨上输入音符）时不改变另一轨；但如果这次修改让同步改动了另一轨，或锁定状态变化，change() 和 lineLinkLayoutFits 会让整个谱面重画。',
            '  · 轨道名在屏幕上用 CSS text-overflow 截断，导出时 scoreFitText 用 canvas 按同样的字体和宽度截断，结果与屏幕一致；轨道名和竖线设为 aria-hidden，',
            '    读屏软件仍按轨道标题读出轨道名。',
            '  · Playwright 测试中，打开轨道菜单前先把按钮滚动到可见处并等两帧：滚动本身会关闭已打开的弹窗（原有行为），否则菜单会在点开后立刻关闭。']
    return out


def section_178():
    """Section 21: line groups of three or more tracks (1.77 -> 1.78)."""
    out = ['', HEAVY, '二十一、第 18 段提示词的程序修改（1.77 → 1.78）', HEAVY,
           '说明：「修改前」取自 1.77 文件，「修改后」取自 1.78 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/，'
           'android/source/ 是仓库中的安卓专用页面源码。',
           f'本轮补丁清单：tools/patch178.py（{len(patch178.EDITS)} 处页面修改，全部是共用代码，app.js 的修改同样写入 android/source/app.js）。'
           'iOS 页面由 build_ios_page.py 重新生成；安卓与 iOS 的专用说明书条目没有改动；score-export.js 没有改动。']
    out += edits_section(patch178, '1.77', '1.78', V177, V178, SUMMARY_18)
    files = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
             'RhythmDesk-Win11/source/tests/interaction178.cjs', 'RhythmDesk-Win11/source/tests/playback178.cjs',
             'RhythmDesk-Win11/source/tests/offline178.cjs', 'RhythmDesk-Win11/source/tests/tempo178.cjs',
             'RhythmDesk-Win11/source/tests/editor176.e2e.cjs', 'RhythmDesk-Win11/source/tests/editor177.e2e.cjs',
             'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
             'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
             'ios/source/guide-entries.json', 'ios/app/project.yml', 'tools/android_manifest.py', 'tools/build_ios_page.py']
    renamed = {f'RhythmDesk-Win11/source/tests/{n}178.cjs': f'RhythmDesk-Win11/source/tests/{n}177.cjs'
               for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch178, '1.77', '1.78', V177, V178, files, renamed)
    out += android_source_changes(patch178, '1.77', '1.78', V177, V178)
    out += android_page_extra('1.77', '1.78', V177, V178, patch178)
    out += manifest_section('1.77', '1.78', V177, V178)
    out += ['', '■ 安卓 APK 的条目', RULE,
            '修改前 1.77：21 个条目。',
            '修改后 1.78：21 个条目，顺序不变。只有 AndroidManifest.xml（versionCode 178、versionName 1.78）和 assets/index.html 内容改变；',
            '             classes.dex、classes2.dex（18044 字节，与 1.74–1.77 相同）、resources.arsc 等其余 19 个条目与 1.77 逐字节相同。签名证书不变。', RULE,
            '', '■ iOS 应用', IOS_178,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor178.e2e.cjs  —— 1.78 的 Playwright 测试（三轨以上的同步换行组），全文见附录 AF。',
            '  tools/patch178.py。',
            '  playback177.cjs、tempo177.cjs 改名为 playback178.cjs、tempo178.cjs，内容未变（因此上面没有列出）。',
            '  editor177.e2e.cjs 随 1.78 修改（见上面的修改）：同步关系改从组读取（lineGroupOf），文件检查改为 lineGroup；1.78 起已同步的轨道',
            '  也可以与组外的相邻轨道同步换行，因此相应的菜单项检查改为「列出且可用」。',
            '  editor176.e2e.cjs 去掉了关于页的检查：1.78 的关于页写的是 1.78 和 1.77，不再提到音色库；音色库的说明书条目仍由同一测试检查。',
            '  android/shell、android/source 的 bridge.js 与 guide-entries.json、ios/source、ios/app/Sources、Info.plist、',
            '  .github/workflows/ios.yml、score-export.js、tools/build_android_page.py、tools/build_ios_page.py、tools/repack_apk.py 本轮未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 存储方式改变：1.77 在两条轨道上互相记录对方的 id（lineLink），这种方式表示不了三条以上的组，1.78 改为组标签（lineGroup）。',
            '    1.77 的文件在读入时转换（readLineLinks），保存时只写 lineGroup；用 1.77 打开 1.78 的文件，同步换行消失（换行位置保留）。',
            '  · 组只由「标签相同并且紧挨着」决定，所以移动、删除轨道后不需要单独维护：restoreLineGroups 在每次修改和读文件后清理单独一条的标签，',
            '    并给后面重复的同一标签换新标签（例如一轨从组中间退出，下面的一段得到新标签），保证 lineGroups 中每组的标签各不相同。',
            '  · 「谁带动谁」：alignLineBreaks 按给定顺序为每个小节取第一个有这个小节的轨道的换行。syncLineGroups 只在恰好一轨的换行变化时让它领头，',
            '    其余情况从上到下；linkTrackLines 让打开菜单的一侧（有换行时）领头。两轨一组时这些规则与 1.77 相同，所以 editor177 的换行检查不变。',
            '  · 段首、段尾按各轨的行数判断，不按元素位置：某段只有较长轨道有行时，这一行同时是段首和段尾（竖线上下都缩进）。',
            '  · 一组的轨道全部放在同一个 .staff-link 中，组很大时这个盒子很高；导出按屏幕位置取元素，仍按固定高度 720 px 切页。',
            '  · 测试 editor178 用演示谱的 6 条轨道（Kenkeni Bell 到 Dununba）组成的组检查合并与退出；Bell 与 Drum 的配对和同步换行组在 trackBlocks 中合成一块。']
    return out


def main():
    out = [
        'RhythmDesk（鼓谱工作台）开发交接文档',
        f'覆盖范围：1.59（接手时的版本）→ 1.60 → … → 1.68（本文档作者 9 次修改）→ 1.69、1.70（其他开发者）→ 1.71（第 10 次修改）→ 1.72（第 11 次修改）→ 1.73（第 12 次修改）→ 1.74（第 13 次修改）→ 1.75（第 15 段提示词：新增 iOS 应用；第 14 段只要下载链接，未修改程序）→ 1.76（第 16 段提示词：音色库导出与导入）→ 1.77（第 17 段提示词：两轨同步换行）→ 1.78（第 18 段提示词：三条以上轨道同步换行）',
        '编写日期：2026-11-22，2026-12-04 续写 1.71、1.72，2026-12-09 续写 1.73、1.74、1.75，2026-12-10 续写 1.76、1.77、1.78',
        '',
        HEAVY, '一、项目结构与各平台的关系', HEAVY, """
1. Windows 11 版（RhythmDesk-Win11/）
   · RhythmDesk.exe：启动器，用 Edge 打开同目录的 RhythmDesk.html（exe 本身未改动，不含版本号）。
   · RhythmDesk.html：单文件离线编辑器，由 source/build_ui.py 把 source/ui 下的
     index.html + style.css + i18n.js + model.js + presets.js + user-recordings.js + audio.js + score-export.js + note-head.js + app.js
     + tempo-editor.js（note-head.js 与 tempo-editor.js 为 1.69／1.70 新增）和 help/ 说明书（图片转 base64）拼装生成。
     修改代码只改 source/ui，再运行 python3 source/build_ui.py。
   · sounds/：音色（TimGM6mb，GPL-2.0），source/tests/：测试，source/iphone-offline/：iPhone 离线版打包脚本。
     1.70 起包内带 source/build_web.py，可生成 iPhone／电脑在线包、离线单文件和主屏幕离线包（1.71–1.78 已用它生成三个 iPhone 交付物）。

2. 安卓版（RhythmDesk-Android-x.xx.apk，包名 org.rhythmdesk.app，minSdk 26，targetSdk 34）
   · 外壳 classes.dex（WebView，Main 与 Chrome 两个类，没有源码）一直未改动；编辑器是 APK 内的 assets/index.html，它和 Win11 页面使用同一套脚本、样式和说明书，
     另含安卓专用代码（rhythmDeskAndroid 标志、系统保存窗口桥接、androidFollow* 跟随实现、内嵌音色数据、安卓版说明书文字，1.73 起还有接收鼓谱的代码）。
   · 1.73 新增 classes2.dex：接收界面 org.rhythmdesk.app.Inbox（源码 android/shell/src/org/rhythmdesk/app/Inbox.java，tools/build_inbox.py 编译），
     处理其他应用的「用其他应用打开」「分享」；二进制 AndroidManifest.xml 由 tools/android_manifest.py 生成（它能逐字节重建 1.72、1.73 的清单）。详见第十五节。
   · 1.74 在 classes2.dex 中再加 App（Application，给 Main 的 WebView 加上 JavaScript 接口 rhythmDeskShare）、Share（打开系统分享面板）和
     SharedFiles（只读提供分享文件的 ContentProvider），让「分享鼓谱…」直接分享到其他应用。详见第十六节。
   · 接手的压缩包没有安卓 index.html 的拆分源码，因此每轮修改都写成补丁清单（tools/patch160.py … tools/patch168.py、tools/patch171.py … tools/patch178.py），
     同一份清单同时作用于 Win11 源码和安卓 index.html：每处修改必须在两边都恰好匹配规定次数，否则整个补丁不写入。
     这保证两个平台的改动完全一致。生成后还比对了「Win11 页面 与 安卓页面」的差异，确认只剩原有的安卓专用部分。
   · 1.71 起安卓页面的组成已完全确定，拆分源码放在 android/source/：app.js（安卓版 app 模块）、guide-entries.json（6 条安卓说明书条目）、
     bridge.js（系统保存窗口桥接，内嵌在音色数据之后）。tools/build_android_page.py 用 Win11 包的 build_ui.render() 拼装：
     安卓 app.js 代替 source/ui/app.js，替换 6 条说明，sounds/recorded-samples.js 与 bridge.js 内嵌进页面。
     它能从 1.70 源码逐字节重建 1.70 APK 中的页面；1.71 的安卓页面既由 patch171.py 直接修改 APK 页面得到，也由 1.71 源码重建得到，两者逐字节相同；1.72（patch172.py）、1.73（patch173.py，同时修改 android/source）、1.74（patch174.py）、1.75（patch175.py）、1.76（patch176.py）、1.77（patch177.py）、1.78（patch178.py）同样逐字节相同。
   · APK 重新打包：tools/repack_apk.py 以上一版已签名 APK 为基础，只替换 assets/index.html 和二进制 AndroidManifest.xml 中的
     versionCode/versionName，其余条目内容不变，resources.arsc 保持不压缩并 4 字节对齐。1.73 起用 --manifest 换入 android_manifest.py 生成的完整清单，
     用 --add classes2.dex=文件 加入接收界面（插在 classes.dex 之后，压缩存放；APK 中已有时替换）。
   · 签名：tools/SignApk.java 调用 com.android.tools.build:apksig:2.3.0（Maven Central）以 APK Signature Scheme v2 签名
     （与接手时 1.59 包相同的方案）。私钥 PEM 由项目负责人保管，不在代码仓库中（.gitignore 忽略 *.pem）。
     证书：CN=RhythmDesk Android Releases，SHA-256 指纹
     7E:CB:F5:86:D6:AD:73:D4:2D:A0:6C:77:3C:58:6F:E1:38:4E:4A:B3:46:D9:CC:6C:AD:CE:34:77:69:A4:B7:4F
     与 1.59 原包一致，因此新版可直接覆盖安装。tools/verify_v2.py 独立校验 v2 签名、内容摘要和对齐。

3. iOS 版（1.75 起，测试版：RhythmDesk-iOS-1.78.ipa，包标识 org.rhythmdesk.app，iOS 15.4 起，iPhone 与 iPad）
   · Swift（UIKit）应用 ios/app，界面是一个 WKWebView，载入 App 内的 ios/index.html；地址与安卓相同（https://rhythmdesk.invalid/），谱库保存在 App 自己的数据中。
   · 页面由 tools/build_ios_page.py 拼装：与 Win11、iPhone 网页版相同的 source/ui（app.js 也相同），换入 6 条 iOS 说明书条目（ios/source/guide-entries.json），
     内嵌音色数据和 ios/source/bridge.js（把下载、导出、分享交给 iOS 分享面板，把其他应用打开的鼓谱交给页面）。页面不需要按补丁清单单独修改。
   · .ipa 由 .github/workflows/ios.yml 在 GitHub 的 macOS 机器上编译（XcodeGen 生成工程，Xcode 16.4，不签名），安装时由侧载工具用安装者的 Apple ID 签名。详见第十八节（1.76、1.77、1.78 的版本见第十九至二十一节）。

4. 构建命令
   python3 tools/patch178.py RhythmDesk-Win11 android/index.html android/source   （在 1.77 包、1.77 APK 页面和 1.77 android/source 上应用 1.78 修改，已应用过的不要重复执行）
   python3 RhythmDesk-Win11/source/build_ui.py
   python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html   （由源码重建安卓页面，应与上面补丁结果相同）
   python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist 网页目录 --downloads 下载目录   （iPhone 三个交付物）
   python3 tools/build_inbox.py android/shell/src android.jar r8.jar classes2.dex
        （android.jar：Android SDK Platform 34；r8.jar：Google Maven 上的 com.android.tools:r8:8.13.25；javac 需 JDK 17 或更新，本轮用 21）
   python3 tools/android_manifest.py 1.78 AndroidManifest.xml 1.77的AndroidManifest.xml 1.77   （后两个参数可省略：先逐字节重建 1.77（或 1.76–1.72）清单作核对）
   python3 tools/repack_apk.py RhythmDesk-Android-1.77.apk android/index.html unsigned.apk 1.78 --manifest AndroidManifest.xml
        （1.75–1.78 沿用 1.74 的 classes2.dex，不需要 --add；1.73、1.74 的重打包见第十五、十六节）
   java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \\
        --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java 签名.pem unsigned.apk RhythmDesk-Android-1.78.apk
   python3 tools/verify_v2.py RhythmDesk-Android-1.78.apk
   python3 tools/build_ios_page.py RhythmDesk-Win11 ios/source ios/index.html   （iOS 页面）
   iOS 应用（Mac，Xcode 16 与 XcodeGen；推送 ios/app 或 ios/index.html 后 GitHub Actions 自动执行，产物名 RhythmDesk-iOS-1.78）：
        xcodegen generate --spec ios/app/project.yml
        xcodebuild -project ios/app/RhythmDesk.xcodeproj -target RhythmDesk -configuration Release -sdk iphoneos SYMROOT="$PWD/build" CODE_SIGNING_ALLOWED=NO build
        mkdir -p out/Payload && cp -R build/Release-iphoneos/RhythmDesk.app out/Payload/ && (cd out && zip -qry RhythmDesk-iOS-1.78.ipa Payload)

5. 测试（RhythmDesk-Win11/source/tests）
   node interaction178.cjs                                  双击计时、滚轮缩放、拖动、保存流程、诊断文件版本
   node playback178.cjs 安卓index.html ../../RhythmDesk.html  安卓页面与浏览器页面播放跟随轨迹一致、循环释放规则
   node tempo178.cjs 页面...                                 局部速度比例、锁定比例（5000 次变化）、8/8 与 12/8 存为格式 12、读写校验、播放与导出时刻（1.70 新增，1.71 扩充）
   node offline178.cjs 网页目录/offline                       iPhone 离线版 service worker（build_web.py 生成的目录）
   node editor160.e2e.cjs 页面...                            （需 Playwright + Chromium）1.60 三项功能：复制轨道、带音符切分、长按菜单（1.67 起为 0.3 秒）
   node editor161.e2e.cjs 页面...                            （需 Playwright + Chromium）1.61/1.62 功能：再循环次数（自由输入）、竖向蓝色播放方框、音符锁定
   node editor163.e2e.cjs 页面...                            （需 Playwright + Chromium）1.63 功能：每个循环预设次数、0.5 秒长按、双击菜单避让
   node editor164.e2e.cjs 页面...                            （需 Playwright + Chromium）1.64：多选半透明选框（按像素检查竖线与音符可见）
   node editor165.e2e.cjs 页面...                            （需 Playwright + Chromium）长按时长（1.65 新增，1.67 起全部 0.3 秒）：菜单、首页卡片、音符锁定，以及点按仍能选中和输入
   node editor167.e2e.cjs 页面...                            （需 Playwright + Chromium）1.67：双击 0.5 秒内、0.3 秒长按、「点按输入」键的功能
   node editor168.e2e.cjs 页面...                            （需 Playwright + Chromium）1.68：休止键与点按输入键的宽度、手指点按图标
   node editor171.e2e.cjs 页面...                            （需 Playwright + Chromium）1.71：比例锁定、±0.001 按钮与长按、小数滑轨、整数主滑轨、8/8 与 12/8、拍号一行（14 种尺寸）
   node editor172.e2e.cjs 页面...                            （需 Playwright + Chromium）1.72：触摸 BPM 输入框后速度弹窗移到键盘上方（竖屏、横屏、转屏、页面变矮、放大），鼠标不移动
   node editor173.e2e.cjs --inbox Inbox.java 页面...          （需 Playwright + Chromium）1.73：安卓页面接收其他应用分享／打开的鼓谱（写入页面取自 Inbox.java，地址 https://rhythmdesk.invalid/）；各页面「导入」
   node editor174.e2e.cjs 页面...                            （需 Playwright + Chromium）1.74：安卓页面经 rhythmDeskShare 分享（模拟接口）、失败或没有接口时保存；其他页面保存
   node editor175.e2e.cjs ../../../ios/index.html 页面...      （需 Playwright + Chromium）1.75：iOS 页面的分享、下载、音频导出与接收文件（模拟 App 的消息通道）；其他页面没有 iOS 桥接
   node editor176.e2e.cjs 页面...                            （需 Playwright + Chromium）1.76：音色库导出、删除预设数据库后导入恢复、冲突（覆盖／保留已有／取消）、拒绝错误文件、
                                                             用「导入鼓谱…」及安卓、iOS 的接收路线导入；各页面按自己平台的方式保存（模拟安卓外壳与 iOS App）
   node editor177.e2e.cjs 页面...                            （需 Playwright + Chromium）1.77：同步换行的菜单、两轨交替排列（按元素位置检查）、换行保持一致、撤销重做、
                                                             成组移动、复制与删除、读写文件与失效的锁定、导出谱面的轨道名与竖线、取消锁定、英文界面、播放
   node editor178.e2e.cjs 页面...                            （需 Playwright + Chromium）1.78：三轨以上的同步换行组：从外部或组的首尾扩展、两组合并、组的菜单、
                                                             逐段交替排列与连续竖线（按元素位置检查）、中间轨道的换行与插入删除小节、退出（拆分与解除）、取消整组、
                                                             清除、成组移动、复制与删除中间一轨、读写文件（1.77 的两轨同步、异常标签）、导出谱面、英文界面、播放
   javac -d out -cp android.jar android/shell/src/org/rhythmdesk/app/*.java android/shell/test/org/rhythmdesk/app/SharedFilesTest.java
   LC_ALL=C.UTF-8 java -cp out:android.jar org.rhythmdesk.app.SharedFilesTest   1.74：分享文件的命名、路径解析与过期清理（电脑上的 Java，41 项）
   1.78 发布前上述测试在 Win11 页面、已签名 APK 中的页面和 iOS 应用页面上全部通过（offline178 用 iPhone 离线包目录；editor172–178 另在 iPhone 离线单文件上通过）；
   未在安卓真机、iPhone／iPad 和 Windows Edge 上实测。安卓外壳部分（1.73 的接收界面、1.74 的分享接口与清单）只能在安卓系统上运行，未在真机或模拟器上测试；
   iOS 应用的 Swift 部分只在 GitHub 的 macOS 机器上编译通过（无警告），没有在 iPhone、iPad 或模拟器上运行，页面一侧由 editor175、editor176 用模拟的 App 检查。

6. 版本记录
   1.59  接手版本（2026-11-17）。安卓 versionCode 159。
   1.60  2026-11-21：复制本轨道；写入音符状态下直接切分；双击菜单支持长按 1 秒并避开按压位置。versionCode 160。
   1.61  2026-11-22：循环「再循环 N 次后继续」按钮；所有轨道蓝色方框显示播放位置；长按音符键锁定点按输入。versionCode 161。
   1.62  2026-11-22：再循环次数自由输入（1–999）；播放位置改为竖向蓝色长方框覆盖符杆；说明文件核对同步；修复剩余次数不刷新。versionCode 162。
   1.63  2026-11-22：每个循环区间预设循环次数并自动继续；所有长按改为 0.5 秒；双击打开的菜单避开点按位置；说明书同步。versionCode 163。
   1.64  2026-11-22：多选模式中单个选中的符杆改为半透明蓝框（粘贴覆盖预览同样半透明）。versionCode 164。
   1.65  2026-11-22：所有长按菜单（含首页卡片菜单）改为 0.2 秒；音符锁定与锁定时符杆保留 0.5 秒。versionCode 165。
   1.66  2026-11-22：所有长按菜单与音符锁定都改为 0.1 秒。versionCode 166。
   1.67  2026-11-22：长按菜单与音符锁定改为 0.3 秒；双击间隔 0.5 秒内；休止键缩短、新增「点按输入」键。versionCode 167。
   1.68  2026-11-22：休止键加长；「点按输入」键缩短一半并改为手指点按图标。versionCode 168。
   1.69  （其他开发者）横屏缩窄谱名栏、拍号、播放控制和音符键盘；各类符头改为矢量轮廓（note-head.js）。
   1.70  2026-12-04（其他开发者）：局部速度按与整谱的原始比例保存并同步，可超过 360；BPM 可输入三位小数（tempo-editor.js）；文件格式 10／11。versionCode 170。
   1.71  2026-12-04：手动调整才锁定比例（不改数值点「完成」不再写入）；「小数点后三位」精调按钮与滑轨；8/8、12/8 拍号（文件格式 12）；拍号按钮缩小排成一行。versionCode 171。
   1.72  2026-12-04：手机／平板上点速度弹窗的 BPM 输入框时，弹窗移到屏幕上方、不被输入键盘遮住。versionCode 172。
   1.73  2026-12-09：安卓版在其他应用的「用其他应用打开」「分享」中可选择 RhythmDesk，鼓谱加入谱库并打开（新增接收界面 Inbox／classes2.dex）。versionCode 173。
   1.74  2026-12-09：安卓版「分享鼓谱…」直接打开系统分享面板，可发到微信、QQ、邮件、网盘等应用（classes2.dex 新增 App、Share、SharedFiles）。versionCode 174。
   1.75  2026-12-09：新增 iOS 应用（测试版，未签名 .ipa 侧载；下载、导出、分享走 iOS 分享面板，「用其他应用打开」把鼓谱加入谱库）。CFBundleVersion 175；
         Win11、安卓（versionCode 175）和 iPhone 网页版只改版本号与关于页。
   1.76  2026-12-10：新增「音色库」导出与导入：本机全部编号预设录音存为一个 .sounds.json 文件，删除软件、换设备或换浏览器后导入即可恢复。
         四个平台相同（共用代码）。versionCode 176，CFBundleVersion 176。
   1.77  2026-12-10：新增「同步换行」：相邻两条轨道（如 Dununba 与它的 Bell）可锁定同步换行，两轨的行上下交替排列、换行位置一致、每行标注轨道名，
         导出 JPG／PDF 谱面相同。四个平台相同（共用代码）。versionCode 177，CFBundleVersion 177。
   1.78  2026-12-10：「同步换行」支持三条或更多相邻轨道组成一组（如 Kenkeni、Sangba、Dununba 与各自的 Bell），各轨的行逐段交替排列、换行位置一致；
         可让一轨单独退出或取消整组，导出 JPG／PDF 谱面相同。四个平台相同（共用代码）。versionCode 178，CFBundleVersion 178。
""".strip('\n'),
        '', HEAVY, '二、提示词汇总', HEAVY,
        '第 1 段提示词（初次接手，产出 1.60）：', PROMPT_1, '',
        '  拆分为三项需求：',
        '  需求 1：乐器轨道菜单加入「复制本轨道」，复制包括音符在内的所有内容。',
        '  需求 2：编辑乐谱时切分按钮不需要先清除音符，在写入音符状态下直接修改。',
        '  需求 3：所有需要双击激活的菜单也可长按激活，长按 1 秒，激活后的菜单避开长按位置防止误按。',
        '  另：同步到 Win11 与安卓两个平台的后续版本（1.60），安卓用压缩包中的签名文件签名。', '',
        '第 2 段提示词（产出 1.61 和本文档）：', PROMPT_2, '',
        '  拆分为四项需求：',
        '  需求 1：循环区间中按方块向后继续播放时，增加「再循环几次」的按钮功能。',
        '  需求 2：播放时所有轨道显示音符播放位置，显示方式改为蓝色方框框住音符。',
        '  需求 3：音符键盘上长按音符键，切换为锁定该音符、点按谱面输入该音符的模式。',
        '  需求 4：整理本交接文档（本文件）。', '',
        '第 3 段提示词（产出 1.62，并更新本文档）：', PROMPT_3, '',
        '  拆分为三项需求：',
        '  需求 1：循环次数可以自由填写，不用设定成固定次数。',
        '  需求 2：核对修改后的说明文件，不一致处同步更新。',
        '  需求 3：播放时跟随显示的蓝色方框改为竖向长方形，覆盖住竖线（符杆）部分。', '',
        '第 4 段提示词（产出 1.63，并延续本文档）：', PROMPT_4, '',
        '  拆分为四项需求：',
        '  需求 1：每个循环区域可预设循环次数；同一轨道有多个循环时各自预设，播完自动向后播放。',
        '  需求 2：所有长按激活的菜单，长按时长改为 0.5 秒。',
        '  需求 3：双击激活弹出的菜单也要让开点击位置，避免误点。',
        '  需求 4：同步修正说明书，并延续交接文档。', '',
        '第 5 段提示词（产出 1.64，并延续本文档）：', PROMPT_5, '',
        '  需求 1：多选模式下，单个点选符杆时的蓝色选框改为半透明，能看到竖线和音符的谱面状态。',
        '  （按惯例同步说明书并延续本交接文档。）', '',
        '第 6 段提示词（产出 1.65，并延续本文档）：', PROMPT_6, '',
        '  需求 1：所有长按激活的菜单，激活时间改为长按 0.2 秒。',
        '  （按惯例同步说明书并延续本交接文档。）', '',
        '第 7 段提示词（产出 1.66，并延续本文档）：', PROMPT_7, '',
        '  需求 1：所有长按激活的菜单，激活时间改为长按 0.1 秒。',
        '  需求 2：音符锁定也改为长按 0.1 秒激活（1.65 中保留的 0.5 秒取消）。',
        '  （按惯例同步说明书并延续本交接文档。）', '',
        '第 8 段提示词（产出 1.67，并延续本文档）：', PROMPT_8, '',
        '  需求 1：所有长按激活的菜单和音符锁定，改为长按 0.3 秒激活。',
        '  需求 2：双击激活改为两次点按间隔 0.5 秒内即可。',
        '  需求 3：缩短「休止」键，新增「点按输入」键：先点它再点音符键进入点按输入；再点该音符或「点按输入」键取消。',
        '  （按惯例同步说明书并延续本交接文档。）', '',
        '第 9 段提示词（产出 1.68，并延续本文档）：', PROMPT_9, '',
        '  需求 1：「休止」键缩得太短，加长；「点按输入」键缩短一半。',
        '  需求 2：「点按输入」的文字改为一个能表达此功能的符号。',
        '  （按惯例同步说明书并延续本交接文档。）', '',
        '（1.69、1.70 由其他开发者完成，不属于本文档的提示词；见第十二节。）', '',
        '第 10 段提示词（产出 1.71，并延续本文档）：', PROMPT_10, PROMPT_10_FILES, '',
        '  提示词前半段（到「精细调整能力」为止）描述的是用户在 1.70 中已经完成的速度调整，作为背景；本轮要求是后半段：',
        '  需求 1：某个小节的速度第一次单独调整时，锁定它与整谱当前速度的比例；之后调整其他小节或整谱，它始终按这一比例同步，',
        '          直到再次手动调整它才重新锁定；每个小节都如此，避免四舍五入累积误差。',
        '  需求 2：可以精确调到小数点后三位，增加专门调节小数点后三位的按钮和滑轨。',
        '  需求 3：增加 8/8、12/8 两个拍号。',
        '  需求 4：拍号按钮放不下一行时整体缩小，直到全部排在一行。',
        '  （按惯例同步说明书并延续本交接文档；安卓版以补充上传的 1.70 APK 为基础同步修改。）', '',
        '第 11 段提示词（产出 1.72，并延续本文档）：', PROMPT_11, '',
        '  需求 1：小节速度弹窗中点速度值直接输入时，弹出的输入键盘不要盖住速度弹窗，弹窗自动上移到键盘上方。',
        '  （提示词针对安卓版；弹窗代码是三个平台共用的 tempo-editor.js，因此一起同步。按惯例同步说明书并延续本交接文档。）', '',
        '第 12 段提示词（产出 1.73，并延续本文档）：', PROMPT_12, '',
        '  需求 1：其他应用分享鼓谱文件或请求打开它时（系统的「打开方式」「分享」列表），可以直接选择 RhythmDesk，打开并把鼓谱加入谱库。',
        '  （提示词针对安卓版。「导入」与接收共用的函数在共用代码中，Win11 与 iPhone 版同步但行为不变。按惯例同步说明书并延续本交接文档。）', '',
        '第 13 段提示词（产出 1.74，并延续本文档）：', PROMPT_13, '',
        '  需求 1：在 RhythmDesk 里直接把鼓谱分享到其他应用（系统分享面板：微信、QQ、邮件等）。',
        '  （提示词针对安卓版：Win11 与 iPhone 版的「分享鼓谱…」已使用系统的保存或分享方式，行为不变。按惯例同步说明书并延续本交接文档。）', '',
        '第 14 段提示词（两条消息，没有修改程序，版本号不变）：', PROMPT_14, '补充消息：' + PROMPT_14_2, '',
        '  需求：给出新版软件的下载链接；GitHub 的文件页面打不开时，给能点击后直接下载的链接，主要是安卓 APK。处理见第十七节。', '',
        '第 15 段提示词（两条消息，产出 1.75，并延续本文档）：', PROMPT_15, '补充消息：' + PROMPT_15_2, '',
        '  需求 1：再做一个在 iOS 系统上运行的 RhythmDesk App。',
        '  需求 2：先把程序编译成 .ipa，由用户自己侧载测试（不经过 App Store 或 TestFlight，因此 .ipa 不签名，由侧载工具用用户的 Apple ID 签名）。',
        '  （按惯例同步版本号、说明书和关于页，并延续本交接文档；Win11、安卓和 iPhone 网页版的功能不变。）', '',
        '第 16 段提示词（产出 1.76，并延续本文档）：', PROMPT_16, '',
        '  需求 1：用户自己上传保存的编号预设录音（音色库）可以下载、保存成文件，也可以上传（导入）。',
        '  需求 2：删除软件后仍能留住这些录音，下次直接把文件导入、填充音色库，不用每次重新录。',
        '  （两项合起来就是音色库的导出与导入，见第十九节。四个平台同步；按惯例同步版本号、说明书和关于页，并延续本交接文档。）', '',
        '第 17 段提示词（语音输入，产出 1.77，并延续本文档）：', PROMPT_17, '',
        '  需求 1：换行时可以设置把两条不同的轨道锁定、同步换行，例如 Dununba（「墩墩」）和它的铃 Bell。',
        '  需求 2：锁定后两轨换行时「两行两行」地换：两轨的行交替排列，同一位置的两行离得最近，能看清两件乐器怎样配合、合拍。',
        '  需求 3：这在导出谱面（提示词中「古谱」是语音识别的「鼓谱」）时最有用：编辑时就能这样设置，导出的谱面呈现同样的效果。',
        '  （见第二十节。四个平台同步；按惯例同步版本号、说明书和关于页，并延续本交接文档。）', '',
        '第 18 段提示词（产出 1.78，并延续本文档）：', PROMPT_18, '',
        '  需求 1：1.77 的同步换行只能两条轨道成对锁定；希望三条或更多轨道也能一起同步换行（例如 Kenkeni、Sangba、Dununba 与各自的 Bell），',
        '          各轨的行同样交替排列、换行位置一致，导出谱面相同。',
        '  （见第二十一节。四个平台同步；按惯例同步版本号、说明书和关于页，并延续本交接文档。）',
        '',
        HEAVY, '三、第 1 段提示词的程序修改（1.59 → 1.60）', HEAVY,
        '说明：「修改前」取自 1.59 原文件，「修改后」取自 1.60 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
        '本轮补丁清单：tools/patch160.py（52 处修改）。',
    ]
    out += edits_section(patch160, '1.59', '1.60', V159, V160, SUMMARY_1)
    files_1 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction160.cjs', 'RhythmDesk-Win11/source/tests/playback160.cjs',
               'RhythmDesk-Win11/source/tests/offline160.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
               'RhythmDesk-Win11/source/iphone-offline/build.py']
    renamed_1 = {f'RhythmDesk-Win11/source/tests/{n}160.cjs': f'RhythmDesk-Win11/source/tests/{n}159.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch160, '1.59', '1.60', V159, V160, files_1, renamed_1)
    out += android_page_extra('1.59', '1.60', V159, V160, patch160)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.59：versionCode = 159，versionName = "1.59"',
            '修改后 1.60：versionCode = 160，versionName = "1.60"（其余属性不变：package org.rhythmdesk.app、minSdk 26、targetSdk 34）', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor160.e2e.cjs  —— 1.60 功能的 Playwright 测试，全文见附录 A。',
            '  tools/patch160.py、tools/repack_apk.py、tools/SignApk.java、tools/axml.py、tools/verify_v2.py —— 补丁、打包、签名、校验工具（在代码仓库 tools/ 中，不属于软件本体）。']

    out += ['', HEAVY, '四、第 2 段提示词的程序修改（1.60 → 1.61）', HEAVY,
            '说明：「修改前」取自 1.60 文件，「修改后」取自 1.61 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch161.py（{len(patch161.EDITS)} 处修改）。']
    out += edits_section(patch161, '1.60', '1.61', V160, V161, SUMMARY_2)
    files_2 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction161.cjs', 'RhythmDesk-Win11/source/tests/playback161.cjs',
               'RhythmDesk-Win11/source/tests/offline161.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
               'RhythmDesk-Win11/source/iphone-offline/build.py']
    renamed_2 = {f'RhythmDesk-Win11/source/tests/{n}161.cjs': f'RhythmDesk-Win11/source/tests/{n}160.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch161, '1.60', '1.61', V160, V161, files_2, renamed_2)
    out += android_page_extra('1.60', '1.61', V160, V161, patch161)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.60：versionCode = 160，versionName = "1.60"',
            '修改后 1.61：versionCode = 161，versionName = "1.61"', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor161.e2e.cjs  —— 1.61 功能的 Playwright 测试，全文见附录 B。',
            '  tools/patch161.py、tools/make_handoff.py（生成本文档）；tools/repack_apk.py 改为通用版本参数。',
            '',
            '■ 本轮开发中的注意点',
            '  · 版本号替换只替换「1.60 ·」「\'1.60\'」「-1.60.json」形式的版本字符串：代码注释「// 1.60: …」保留引入时的版本；',
            '    audio.js 的音色合成表里有一个常数 1.60（dundunba:M 参数，原始数据），不能被当成版本号替换。',
            '  · gateLoopsBack 写成函数声明并放在 PlaybackCursor 类之后，因为 playback161.cjs 按「class PlaybackCursor { … async function exportBacking(」',
            '    截取代码执行；函数声明会提升，在拼装后的页面里位置不影响使用。',
            '  · 音符锁定复用了 1.60 的 bindMenuHold（1 秒、移动取消、松手不触发单击），与菜单长按的手感一致。']

    out += ['', HEAVY, '五、第 3 段提示词的程序修改（1.61 → 1.62）', HEAVY,
            '说明：「修改前」取自 1.61 文件，「修改后」取自 1.62 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch162.py（{len(patch162.EDITS)} 处修改）。']
    out += edits_section(patch162, '1.61', '1.62', V161, V162, SUMMARY_3)
    files_3 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction162.cjs', 'RhythmDesk-Win11/source/tests/playback162.cjs',
               'RhythmDesk-Win11/source/tests/offline162.cjs', 'RhythmDesk-Win11/source/tests/editor161.e2e.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_3 = {f'RhythmDesk-Win11/source/tests/{n}162.cjs': f'RhythmDesk-Win11/source/tests/{n}161.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch162, '1.61', '1.62', V161, V162, files_3, renamed_3)
    out += android_page_extra('1.61', '1.62', V161, V162, patch162)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.61：versionCode = 161，versionName = "1.61"',
            '修改后 1.62：versionCode = 162，versionName = "1.62"', RULE,
            '', '■ 新增文件：tools/patch162.py。发布日期与 1.61 同为 2026-11-22，因此日期字符串未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 剩余次数不刷新的问题是在 1.62 截图核对时发现的（弹窗显示 11 次、按钮仍显示 12 次），已修复并加入测试：',
            '    editor161.e2e.cjs 现在检查「再循环 2 次」后按钮会变为「再循环 1 次」，停止按钮提示同步变化。',
            '  · 测试 playback162.cjs 在沙箱中逐个预置应用的全局状态，新增全局变量时需要同步加入（本轮加入 playingLoopState）。']

    out += ['', HEAVY, '六、第 4 段提示词的程序修改（1.62 → 1.63）', HEAVY,
            '说明：「修改前」取自 1.62 文件，「修改后」取自 1.63 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch163.py（{len(patch163.EDITS)} 处修改）。']
    out += edits_section(patch163, '1.62', '1.63', V162, V163, SUMMARY_4)
    files_4 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction163.cjs', 'RhythmDesk-Win11/source/tests/playback163.cjs',
               'RhythmDesk-Win11/source/tests/offline163.cjs', 'RhythmDesk-Win11/source/tests/editor160.e2e.cjs',
               'RhythmDesk-Win11/source/tests/editor161.e2e.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_4 = {f'RhythmDesk-Win11/source/tests/{n}163.cjs': f'RhythmDesk-Win11/source/tests/{n}162.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch163, '1.62', '1.63', V162, V163, files_4, renamed_4)
    out += android_page_extra('1.62', '1.63', V162, V163, patch163)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.62：versionCode = 162，versionName = "1.62"',
            '修改后 1.63：versionCode = 163，versionName = "1.63"', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor163.e2e.cjs  —— 1.63 功能的 Playwright 测试，全文见附录 C。',
            '  tools/patch163.py。发布日期与 1.62 同为 2026-11-22，因此日期字符串未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 预设次数按「共几遍（含第一遍）」计，与方块上方「↻ 再循环…」的「再循环几次（本轮之后）」不同：预设 3 遍时，进入循环后按钮显示「再循环 2 次」。',
            '  · 设置次数会停止正在进行的播放（与添加、移除、修改循环终点一致），因为它属于鼓谱修改；临时调整请用「↻ 再循环…」。',
            '  · 测试 editor160/editor161 中的长按时长改为 0.65 秒（应打开）与 0.25 秒（不应打开）；editor163 另验证 0.3 秒不打开、0.7 秒打开。',
            '  · 用 1.62 页面对照：双击小节线时菜单覆盖点按位置（距离 −89 px），1.63 为 44 px，说明 editor163 的避让检查确实有效。']

    out += ['', HEAVY, '七、第 5 段提示词的程序修改（1.63 → 1.64）', HEAVY,
            '说明：「修改前」取自 1.63 文件，「修改后」取自 1.64 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch164.py（{len(patch164.EDITS)} 处修改）。']
    out += edits_section(patch164, '1.63', '1.64', V163, V164, SUMMARY_5)
    files_5 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction164.cjs', 'RhythmDesk-Win11/source/tests/playback164.cjs',
               'RhythmDesk-Win11/source/tests/offline164.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_5 = {f'RhythmDesk-Win11/source/tests/{n}164.cjs': f'RhythmDesk-Win11/source/tests/{n}163.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch164, '1.63', '1.64', V163, V164, files_5, renamed_5)
    out += android_page_extra('1.63', '1.64', V163, V164, patch164)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.63：versionCode = 163，versionName = "1.63"',
            '修改后 1.64：versionCode = 164，versionName = "1.64"', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor164.e2e.cjs  —— 1.64 的 Playwright 测试（含一个读取截图 PNG 的小解码器），全文见附录 D。',
            '  tools/patch164.py。发布日期与 1.63 同为 2026-11-22，因此日期字符串未改。']

    out += ['', HEAVY, '八、第 6 段提示词的程序修改（1.64 → 1.65）', HEAVY,
            '说明：「修改前」取自 1.64 文件，「修改后」取自 1.65 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch165.py（{len(patch165.EDITS)} 处修改）。']
    out += edits_section(patch165, '1.64', '1.65', V164, V165, SUMMARY_6)
    files_6 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction165.cjs', 'RhythmDesk-Win11/source/tests/playback165.cjs',
               'RhythmDesk-Win11/source/tests/offline165.cjs', 'RhythmDesk-Win11/source/tests/editor160.e2e.cjs',
               'RhythmDesk-Win11/source/tests/editor163.e2e.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_6 = {f'RhythmDesk-Win11/source/tests/{n}165.cjs': f'RhythmDesk-Win11/source/tests/{n}164.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch165, '1.64', '1.65', V164, V165, files_6, renamed_6)
    out += android_page_extra('1.64', '1.65', V164, V165, patch165)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.64：versionCode = 164，versionName = "1.64"',
            '修改后 1.65：versionCode = 165，versionName = "1.65"', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor165.e2e.cjs  —— 1.65 的 Playwright 测试，全文见附录 E。',
            '  tools/patch165.py。发布日期与 1.64 同为 2026-11-22，因此日期字符串未改。']

    out += ['', HEAVY, '九、第 7 段提示词的程序修改（1.65 → 1.66）', HEAVY,
            '说明：「修改前」取自 1.65 文件，「修改后」取自 1.66 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch166.py（{len(patch166.EDITS)} 处修改）。']
    out += edits_section(patch166, '1.65', '1.66', V165, V166, SUMMARY_7)
    files_7 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction166.cjs', 'RhythmDesk-Win11/source/tests/playback166.cjs',
               'RhythmDesk-Win11/source/tests/offline166.cjs', 'RhythmDesk-Win11/source/tests/editor160.e2e.cjs',
               'RhythmDesk-Win11/source/tests/editor163.e2e.cjs', 'RhythmDesk-Win11/source/tests/editor165.e2e.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_7 = {f'RhythmDesk-Win11/source/tests/{n}166.cjs': f'RhythmDesk-Win11/source/tests/{n}165.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch166, '1.65', '1.66', V165, V166, files_7, renamed_7)
    out += android_page_extra('1.65', '1.66', V165, V166, patch166)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.65：versionCode = 165，versionName = "1.65"',
            '修改后 1.66：versionCode = 166，versionName = "1.66"', RULE,
            '', '■ 新增文件：tools/patch166.py。发布日期与 1.65 同为 2026-11-22，因此日期字符串未改。']

    out += ['', HEAVY, '十、第 8 段提示词的程序修改（1.66 → 1.67）', HEAVY,
            '说明：「修改前」取自 1.66 文件，「修改后」取自 1.67 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch167.py（{len(patch167.EDITS)} 处修改）。']
    out += edits_section(patch167, '1.66', '1.67', V166, V167, SUMMARY_8)
    files_8 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction167.cjs', 'RhythmDesk-Win11/source/tests/playback167.cjs',
               'RhythmDesk-Win11/source/tests/offline167.cjs', 'RhythmDesk-Win11/source/tests/editor160.e2e.cjs',
               'RhythmDesk-Win11/source/tests/editor163.e2e.cjs', 'RhythmDesk-Win11/source/tests/editor165.e2e.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_8 = {f'RhythmDesk-Win11/source/tests/{n}167.cjs': f'RhythmDesk-Win11/source/tests/{n}166.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch167, '1.66', '1.67', V166, V167, files_8, renamed_8)
    out += android_page_extra('1.66', '1.67', V166, V167, patch167)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.66：versionCode = 166，versionName = "1.66"',
            '修改后 1.67：versionCode = 167，versionName = "1.67"', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor167.e2e.cjs  —— 1.67 的 Playwright 测试，全文见附录 F。',
            '  tools/patch167.py。发布日期与 1.66 同为 2026-11-22，因此日期字符串未改。']

    out += ['', HEAVY, '十一、第 9 段提示词的程序修改（1.67 → 1.68）', HEAVY,
            '说明：「修改前」取自 1.67 文件，「修改后」取自 1.68 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch168.py（{len(patch168.EDITS)} 处修改）。']
    out += edits_section(patch168, '1.67', '1.68', V167, V168, SUMMARY_9)
    files_9 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt',
               'RhythmDesk-Win11/source/tests/interaction168.cjs', 'RhythmDesk-Win11/source/tests/playback168.cjs',
               'RhythmDesk-Win11/source/tests/offline168.cjs', 'RhythmDesk-Win11/source/tests/editor167.e2e.cjs',
               'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
               'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_9 = {f'RhythmDesk-Win11/source/tests/{n}168.cjs': f'RhythmDesk-Win11/source/tests/{n}167.cjs'
                 for n in ('interaction', 'playback', 'offline')}
    out += other_changes(patch168, '1.67', '1.68', V167, V168, files_9, renamed_9)
    out += android_page_extra('1.67', '1.68', V167, V168, patch168)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.67：versionCode = 167，versionName = "1.67"',
            '修改后 1.68：versionCode = 168，versionName = "1.68"', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor168.e2e.cjs  —— 1.68 的 Playwright 测试，全文见附录 G。',
            '  tools/patch168.py。发布日期与 1.67 同为 2026-11-22，因此日期字符串未改。']

    out += ['', HEAVY, '十二、1.69 与 1.70（其他开发者完成，非本文档的补丁流程）', HEAVY,
            '用户在第 10 段提示词时提供了 1.70 的 Win11 包和交接记录（RhythmDesk-handoff.md），随后提供了 1.70 APK。',
            '这两版不是本文档作者所改，下面只列出 1.68 → 1.70 的文件级差异，供定位；具体说明见用户的交接记录（docs/RhythmDesk-handoff-1.71.md 保留并续写了它）。',
            '1.71 的修改以这两个 1.70 文件为基础。', ''] + foreign_round(V168, V170) + [
            '  安卓：1.70 APK 与 1.68 APK 相比，除 assets/index.html、AndroidManifest.xml 外 classes.dex 也不同（安卓外壳在 1.69 有改动；用户记录称 1.69 与 1.70 的 DEX 相同）。',
            '  1.71 APK 以 1.70 APK 为基础，除 assets/index.html 与 AndroidManifest.xml 外与 1.70 APK 逐字节相同。']

    out += ['', HEAVY, '十三、第 10 段提示词的程序修改（1.70 → 1.71）', HEAVY,
            '说明：「修改前」取自用户提供的 1.70 文件，「修改后」取自 1.71 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch171.py（{len(patch171.EDITS)} 处修改）。']
    out += edits_section(patch171, '1.70', '1.71', V170, V171, SUMMARY_10)
    files_10 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
                'RhythmDesk-Win11/source/tests/interaction171.cjs', 'RhythmDesk-Win11/source/tests/playback171.cjs',
                'RhythmDesk-Win11/source/tests/offline171.cjs', 'RhythmDesk-Win11/source/tests/tempo171.cjs',
                'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
                'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_10 = {f'RhythmDesk-Win11/source/tests/{n}171.cjs': f'RhythmDesk-Win11/source/tests/{n}170.cjs'
                  for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch171, '1.70', '1.71', V170, V171, files_10, renamed_10)
    out += android_page_extra('1.70', '1.71', V170, V171, patch171)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.70：versionCode = 170，versionName = "1.70"',
            '修改后 1.71：versionCode = 171，versionName = "1.71"（package org.rhythmdesk.app 不变）', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor171.e2e.cjs  —— 1.71 的 Playwright 测试，全文见附录 H。',
            '  tools/patch171.py；tools/build_android_page.py 与 android/source/（app.js、guide-entries.json、bridge.js）—— 由源码构建安卓页面。',
            '  playback170.cjs 改名为 playback171.cjs，内容未变（因此上面没有列出）。发布日期与 1.70 同为 2026-12-04，因此日期字符串未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 比例锁定在 1.70 中已经成立（原始比例只在手动确认时写入）；本轮把「不改数值点完成」排除在「手动调整」之外，并用测试把规则固定下来。',
            '  · 主滑轨改为整数步进：用方向键调主滑轨每次 ±1 BPM、小数保持；小数只通过精调行、输入框或弹窗改变。',
            '  · 拍号按钮的缩放用 CSS 容器查询单位（Chrome／Edge／安卓 WebView 105 起，Safari 16 起）。更旧的内核忽略这些规则，按钮仍在一行，数字保持原字号。',
            '  · 新增的精调控件全部在共享模块 tempo-editor.js 中；安卓 app.js 只改了诊断文件里的两处版本号。']

    out += ['', HEAVY, '十四、第 11 段提示词的程序修改（1.71 → 1.72）', HEAVY,
            '说明：「修改前」取自 1.71 文件，「修改后」取自 1.72 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/。',
            f'本轮补丁清单：tools/patch172.py（{len(patch172.EDITS)} 处修改）。']
    out += edits_section(patch172, '1.71', '1.72', V171, V172, SUMMARY_11)
    files_11 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
                'RhythmDesk-Win11/source/tests/interaction172.cjs', 'RhythmDesk-Win11/source/tests/playback172.cjs',
                'RhythmDesk-Win11/source/tests/offline172.cjs', 'RhythmDesk-Win11/source/tests/tempo172.cjs',
                'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
                'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt']
    renamed_11 = {f'RhythmDesk-Win11/source/tests/{n}172.cjs': f'RhythmDesk-Win11/source/tests/{n}171.cjs'
                  for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch172, '1.71', '1.72', V171, V172, files_11, renamed_11)
    out += android_page_extra('1.71', '1.72', V171, V172, patch172)
    out += ['', '■ 安卓 AndroidManifest.xml（二进制）', RULE,
            '修改前 1.71：versionCode = 171，versionName = "1.71"',
            '修改后 1.72：versionCode = 172，versionName = "1.72"（package org.rhythmdesk.app 不变）', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor172.e2e.cjs  —— 1.72 的 Playwright 测试，全文见附录 I。',
            '  tools/patch172.py。',
            '  playback171.cjs、tempo171.cjs 改名为 playback172.cjs、tempo172.cjs，内容未变（因此上面没有列出）。发布日期仍为 2026-12-04，日期字符串未改。',
            '  android/source/app.js 只改了诊断文件里的两处版本号（与上面安卓页面的版本号差异相同）。',
            '',
            '■ 本轮开发中的注意点',
            '  · 键盘高度在安卓 App 里拿不到：外壳没有 windowSoftInputMode，WebView 不缩小，visualViewport 也不变，所以按竖屏 45%、横屏 60% 估计。',
            '    以后若改外壳，可在 AndroidManifest.xml 的 activity 上加 android:windowSoftInputMode="adjustResize"（只改二进制清单、不用重新编译 DEX，',
            '    但要在真机上确认 WebView 随之变矮）；届时页面变矮，keepAboveKeyboard() 自动按「已报告」处理，页面代码不用改。',
            '  · 只有速度弹窗做了上移。循环次数、重命名、新建鼓谱、曲目介绍、导出时长等其他带输入框的弹窗若也被键盘遮住，',
            '    可同样调用 keepAboveKeyboard(弹窗, 输入框)（它在 tempo-editor.js 中，app.js 之后加载，调用时已定义）。',
            '  · 弹窗上移后不再移回：这是有意的，避免收起键盘时按钮在手指下移动造成误点。']

    out += ['', HEAVY, '十五、第 12 段提示词的程序修改（1.72 → 1.73）', HEAVY,
            '说明：「修改前」取自 1.72 文件，「修改后」取自 1.73 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/，'
            'android/source/ 是仓库中的安卓专用页面源码。',
            f'本轮补丁清单：tools/patch173.py（{len(patch173.EDITS)} 处页面修改）。安卓外壳部分（接收界面 Inbox、清单）不是页面修改，在本节后面列出。']
    out += edits_section(patch173, '1.72', '1.73', V172, V173, SUMMARY_12)
    files_12 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
                'RhythmDesk-Win11/source/tests/interaction173.cjs', 'RhythmDesk-Win11/source/tests/playback173.cjs',
                'RhythmDesk-Win11/source/tests/offline173.cjs', 'RhythmDesk-Win11/source/tests/tempo173.cjs',
                'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
                'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
                'tools/repack_apk.py']
    renamed_12 = {f'RhythmDesk-Win11/source/tests/{n}173.cjs': f'RhythmDesk-Win11/source/tests/{n}172.cjs'
                  for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch173, '1.72', '1.73', V172, V173, files_12, renamed_12)
    out += android_source_changes(patch173, '1.72', '1.73', V172, V173)
    out += android_page_extra('1.72', '1.73', V172, V173, patch173)
    out += manifest_section('1.72', '1.73', V172, V173)
    out += ['', '■ 安卓 APK 的条目', RULE,
            '修改前 1.72：20 个条目。',
            '修改后 1.73：21 个条目。AndroidManifest.xml、assets/index.html 内容改变；新增 classes2.dex（8704 字节，压缩存放，紧接 classes.dex 之后）；',
            '             其余 18 个条目（含 classes.dex、resources.arsc、图标、音色）与 1.72 逐字节相同。签名证书不变（SHA-256 7E:CB:F5:86…A4:B7:4F）。', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  android/shell/src/org/rhythmdesk/app/Inbox.java  —— 接收界面（Java 源码），全文见附录 K。',
            '  tools/android_manifest.py  —— 生成二进制 AndroidManifest.xml（含 1.72 清单的逐字节核对），全文见附录 L。',
            '  tools/build_inbox.py  —— 把 android/shell/src 编译成 classes2.dex，全文见附录 M。',
            '  RhythmDesk-Win11/source/tests/editor173.e2e.cjs  —— 1.73 的 Playwright 测试，全文见附录 J。',
            '  tools/patch173.py。',
            '  playback172.cjs、tempo172.cjs 改名为 playback173.cjs、tempo173.cjs，内容未变（因此上面没有列出）。',
            '  android/source/bridge.js、guide-entries.json 的改动就是上面的修改清单，没有其他差异。',
            '',
            '■ 本轮开发中的注意点',
            '  · 为什么新增界面而不改 Main：classes.dex 没有源码，本轮也没有反汇编它；新增一个独立 activity 不影响原有的启动、保存、分享代码，',
            '    Main 的字节码与 1.72 完全相同。',
            '  · 两个 WebView 共用网页存储是这个方案的前提：同一 App 进程、同一地址 https://rhythmdesk.invalid/。Main 的载入地址是从 classes.dex 的字符串常量读到的',
            '    （本轮未核对它的调用方式）。真机上若选择 RhythmDesk 后编辑器打开了却没有出现鼓谱，先检查这一点。以后若能修改外壳，更直接的做法是在 Main 里',
            '    处理 Intent，再通过 JavaScript 接口把文件交给页面；页面一侧的 globalThis.rhythmDeskReceiveFiles() 与 openScoreText() 可以直接复用。',
            '  · 清单编码器先逐字节重建 1.72 的清单（证明写法与原清单一致），再加入 .Inbox；每个元素的属性按资源 ID 排序（Android 要求）。',
            '    本轮没有用 aapt2 等官方工具检查新清单，也没有在真机或模拟器上安装；APK 签名与内容由 verify_v2.py 校验通过。',
            '  · MIME 类型：各应用给 .rhythm.json 标的类型不同（application/json、application/octet-stream，部分文件管理用 text/plain）。',
            '    若某个应用的列表里没有 RhythmDesk，可在清单中加入该应用使用的类型（不建议加 */*：RhythmDesk 会出现在所有文件的打开列表里）。',
            '  · 文件名可能被发送的应用改掉（例如去掉 .rhythm.json），页面按内容判断是不是鼓谱，不看文件名和类型。',
            '  · Inbox 的 WebView 只载入 Inbox.java 内置的写入页面，不载入网络内容；JavaScript 接口只提供收到的文件，不提供其他功能。']

    out += ['', HEAVY, '十六、第 13 段提示词的程序修改（1.73 → 1.74）', HEAVY,
            '说明：「修改前」取自 1.73 文件，「修改后」取自 1.74 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/，'
            'android/source/ 是仓库中的安卓专用页面源码。',
            f'本轮补丁清单：tools/patch174.py（{len(patch174.EDITS)} 处页面修改）。安卓外壳部分（App、Share、SharedFiles 和清单）不是页面修改，在本节后面列出。']
    out += edits_section(patch174, '1.73', '1.74', V173, V174, SUMMARY_13)
    files_13 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
                'RhythmDesk-Win11/source/tests/interaction174.cjs', 'RhythmDesk-Win11/source/tests/playback174.cjs',
                'RhythmDesk-Win11/source/tests/offline174.cjs', 'RhythmDesk-Win11/source/tests/tempo174.cjs',
                'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
                'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
                'tools/android_manifest.py', 'tools/build_inbox.py']
    renamed_13 = {f'RhythmDesk-Win11/source/tests/{n}174.cjs': f'RhythmDesk-Win11/source/tests/{n}173.cjs'
                  for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch174, '1.73', '1.74', V173, V174, files_13, renamed_13)
    out += android_source_changes(patch174, '1.73', '1.74', V173, V174)
    out += android_page_extra('1.73', '1.74', V173, V174, patch174)
    out += manifest_section('1.73', '1.74', V173, V174)
    out += ['', '■ 安卓 APK 的条目', RULE,
            '修改前 1.73：21 个条目，classes2.dex 只含接收界面（Inbox 及其内部类，8704 字节）。',
            '修改后 1.74：21 个条目。AndroidManifest.xml、assets/index.html、classes2.dex 内容改变（classes2.dex 18044 字节，含 Inbox、App、Share、SharedFiles',
            '             及其内部类，重复编译结果相同）；其余 18 个条目（含 classes.dex、resources.arsc）与 1.73 逐字节相同。签名证书不变。', RULE,
            '', '■ 新增文件（修改前不存在）',
            '  android/shell/src/org/rhythmdesk/app/App.java  —— 给 Main 的 WebView 加上分享接口，全文见附录 O。',
            '  android/shell/src/org/rhythmdesk/app/Share.java  —— JavaScript 接口 rhythmDeskShare，打开系统分享面板，全文见附录 P。',
            '  android/shell/src/org/rhythmdesk/app/SharedFiles.java  —— 只读提供分享文件的 ContentProvider，全文见附录 Q。',
            '  android/shell/test/org/rhythmdesk/app/SharedFilesTest.java  —— SharedFiles 的命名与路径检查（电脑上的 Java），全文见附录 R。',
            '  RhythmDesk-Win11/source/tests/editor174.e2e.cjs  —— 1.74 的 Playwright 测试，全文见附录 N。',
            '  tools/patch174.py。',
            '  playback173.cjs、tempo173.cjs 改名为 playback174.cjs、tempo174.cjs，内容未变（因此上面没有列出）。',
            '  android/shell/src/org/rhythmdesk/app/Inbox.java、android/source/bridge.js 本轮未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 接口出现的时机：addJavascriptInterface 加入的对象在下一次载入页面时出现。App 在 Main.onCreate 刚结束时加入，此时 Main 已调用 loadDataWithBaseURL，',
            '    但页面要等主线程处理后面的消息才真正载入，所以页面能看到接口。这是按 WebView 的工作方式推断的，没有在真机上验证；',
            '    万一某些机型上页面没有接口，「分享鼓谱…」会像 1.73 一样保存文件，不会出错。',
            '  · App 只在 Main 的界面里找第一个 WebView（Main 只有一个）。以后若能重新编译外壳，可直接在 Main 中 addJavascriptInterface(new Share(this), …) 并删去 App。',
            '  · Main 的 WebView 若打开外部网页，该网页也能调用 rhythmDeskShare.share()，效果只是弹出系统分享面板，由用户决定是否发送，与浏览器的网页分享接口相当。',
            '  · 分享面板里不会出现 RhythmDesk 自己（排除了 Inbox）。微信等应用收到后显示为文件；对方点文件 →「用其他应用打开」→ RhythmDesk 即可导入。',
            '  · 清单新增 application 的 android:name 与 provider；android_manifest.py 仍能逐字节重建 1.72 和 1.73 的清单（OLD_VERSION 参数）。']

    out += ['', HEAVY, '十七、第 14 段提示词的处理：下载链接（没有修改程序）', HEAVY, '''
  · 第一条消息要新版软件的链接。处理：在代码仓库中新增 releases/ 文件夹，放入 1.74 的 RhythmDesk-Win11-1.74.zip、
    RhythmDesk-iPhone-Web-1.74.zip、RhythmDesk-iPhone-Offline-PWA-1.74.zip、RhythmDesk-iPhone-Offline-1.74.html 和 SHA256SUMS.txt
    （校验值也列出 android/ 中的 APK）；README 增加 releases/ 一条（提交 0462cd7）。给出 GitHub 的文件链接。
  · 第二条消息说链接打不开，要点击后直接下载的链接，主要是安卓 APK。处理：改给 jsDelivr 的文件链接，固定到提交
    0462cd79a2a87bd6abb33d7e40407297616ca92f，并给出四个节点（fastly、gcore、cdn、testingcf）备用，例如
      https://fastly.jsdelivr.net/gh/mosaiclee/contributed-by-me@0462cd79a2a87bd6abb33d7e40407297616ca92f/android/RhythmDesk-Android-1.74.apk
    链接固定到提交，所以以后仓库更新也不会变成别的文件。
  · 没有修改程序，也没有改版本号。1.75 起 releases/ 换成 1.75 的文件，SHA256SUMS.txt 加入 iOS .ipa 的校验值。
  · 注意：jsDelivr 对单个文件有大小上限（约 20 MB）；目前最大的 RhythmDesk-iPhone-Web-1.75.zip 约 18.7 MB，若以后超过上限，需要换用其他下载方式。'''.strip('\n')]

    out += ['', HEAVY, '十八、第 15 段提示词的程序修改（1.74 → 1.75）', HEAVY,
            '说明：「修改前」取自 1.74 文件，「修改后」取自 1.75 文件，行号为各自文件中的行号；路径相对于 RhythmDesk-Win11/，'
            'android/source/ 是仓库中的安卓专用页面源码。',
            f'本轮补丁清单：tools/patch175.py（{len(patch175.EDITS)} 处页面修改，只有关于页文字）。iOS 应用全部是新增文件，在本节后面说明，全文见附录 S–AC。']
    out += edits_section(patch175, '1.74', '1.75', V174, V175, SUMMARY_15)
    files_15 = ['RhythmDesk-Win11/Readme.txt', 'RhythmDesk-Win11/source/Readme-Win11.txt', 'RhythmDesk-Win11/source/build_web.py',
                'RhythmDesk-Win11/source/tests/interaction175.cjs', 'RhythmDesk-Win11/source/tests/playback175.cjs',
                'RhythmDesk-Win11/source/tests/offline175.cjs', 'RhythmDesk-Win11/source/tests/tempo175.cjs',
                'RhythmDesk-Win11/source/iphone-offline/sw.js', 'RhythmDesk-Win11/source/iphone-offline/install.html',
                'RhythmDesk-Win11/source/iphone-offline/local-fallback.html', 'RhythmDesk-Win11/source/iphone-offline/Readme.txt',
                'tools/android_manifest.py', 'tools/build_inbox.py', 'tools/repack_apk.py']
    renamed_15 = {f'RhythmDesk-Win11/source/tests/{n}175.cjs': f'RhythmDesk-Win11/source/tests/{n}174.cjs'
                  for n in ('interaction', 'playback', 'offline', 'tempo')}
    out += other_changes(patch175, '1.74', '1.75', V174, V175, files_15, renamed_15)
    out += android_source_changes(patch175, '1.74', '1.75', V174, V175)
    out += android_page_extra('1.74', '1.75', V174, V175, patch175)
    out += manifest_section('1.74', '1.75', V174, V175)
    out += ['', '■ 安卓 APK 的条目', RULE,
            '修改前 1.74：21 个条目。',
            '修改后 1.75：21 个条目，顺序不变。只有 AndroidManifest.xml（versionCode 175、versionName 1.75）和 assets/index.html 内容改变；',
            '             classes.dex、classes2.dex（18044 字节，与 1.74 相同）、resources.arsc 等其余 19 个条目与 1.74 逐字节相同。签名证书不变。', RULE,
            '', '■ iOS 应用（新增，ios/）', '''
  · 组成：Swift（UIKit）应用，界面只有一个 WKWebView，载入 App 内的 index.html（即 ios/index.html）。载入时用 loadHTMLString，地址设为
    https://rhythmdesk.invalid/，与安卓 App 相同；谱库（localStorage、IndexedDB）属于这个地址，保存在 App 自己的数据中，与 Safari 网页版的谱库互不相通。
  · 页面（tools/build_ios_page.py，附录 V）：调用 Win11 包 build_ui.render()，共用 source/ui 的全部文件（app.js 与 Win11、iPhone 网页版是同一份），
    把 6 条说明书条目换成 ios/source/guide-entries.json（附录 U：离线使用、导出跟随诊断、保存鼓谱／下载备份／分享，中英文各一条），
    去掉两个 apple-touch-icon 链接（图标由 App 提供），把 sounds/recorded-samples.js 和 ios/source/bridge.js 放进同一个内嵌 <script>。页面不请求网络。
  · 桥接（ios/source/bridge.js，附录 T）：设置 globalThis.rhythmDeskIOS = true；只有 App 提供消息通道 webkit.messageHandlers.rhythmDesk 时才接管：
    - navigator.canShare、navigator.share：只接受文件。每个文件读成 base64，发送 {type:'share', files:[{name, data}]}；App 回复 shared、cancelled 或 failed，
      cancelled 时抛 AbortError（页面当作用户关闭面板），failed 时抛 DataError（页面按原来的失败处理）。
      页面在 iPhone 上本来就优先用 navigator.share 下载、导出和分享，所以 app.js 的 iPhone 代码一行未改，就在 App 里打开 iOS 分享面板。
    - <a download href="blob:…"> 的 click()（音频导出等）：取出 blob 后同样交给分享面板；关闭面板不提示；失败时提示「导出失败，请缩短时长后重试。」
      （.wav、.aiff、.m4a）或「无法生成或保存鼓谱，请重试。」（其他文件）。没有 download 属性或不是 blob: 的链接照常处理。
    - globalThis.rhythmDeskOpenFiles([{name, text}])：App 收到其他应用打开的文件后调用。先关闭打开的弹窗，再逐个用 openScoreText(text) 打开（与「导入」相同，
      不是鼓谱时由它提示）；没有 text（读不到、超过 32 MB、不是 UTF-8）时提示「无法读取「文件名」：发送它的应用没有允许 RhythmDesk 打开，或文件超过 32 MB。」（i18n.js 的 msg.receiveFailed，1.73 已有）。一次多个文件时全部加入谱库，最后一个保持打开。返回文件数。
  · App 源码（ios/app/Sources，附录 W–Z）：
    - AppDelegate：音频会话设为 playback（静音开关打开时也有声音）并与其他应用的声音混合；启动时删除上次分享留下的临时文件。
    - SceneDelegate：建立窗口和编辑器；App 被「用其他应用打开」启动时带的文件（connectionOptions.urlContexts）和运行中收到的文件（openURLContexts）交给编辑器。
    - EditorViewController：
      WKWebView 贴合安全区（不进入刘海和底部横条区域），白色背景，iOS 16.4 起可用 Mac 上的 Safari 调试；
      收到分享请求时把文件写进临时目录，打开 UIActivityViewController（iPad 上在屏幕中央弹出；已有分享面板时直接回复 cancelled），面板关闭后回复结果；
      页面的 alert()、confirm() 改用系统对话框（按钮按系统首选语言显示「好／取消」或「OK／Cancel」）；
      导航只允许 about: 和 rhythmdesk.invalid，http(s)、mailto 链接和 target=_blank 的链接交给 Safari 等系统应用，主框架的 blob:、data: 导航取消（不离开编辑器）；
      网页进程被系统结束时重新载入页面；收到的文件当场读出（大于 32 MB 不读，去掉 UTF-8 BOM），并删除 iOS 复制到 Documents/Inbox 的副本，页面载入完成后交给 rhythmDeskOpenFiles。
    - SharedFiles：把要分享的文件写到 tmp/shared/随机编号/；文件名去掉 / \\ : * ? " < > | 、控制字符和开头的点，超过 200 字节时保留 .rhythm.json 后缀截短，
      一次分享中同名时加「 (2)」等。
  · Info.plist（附录 AA）：包标识 org.rhythmdesk.app，版本 1.75（CFBundleVersion 175，两者取自 project.yml 的 MARKETING_VERSION、CURRENT_PROJECT_VERSION），iOS 15.4 起，iPhone 与 iPad；iPhone 竖屏和左右横屏，iPad 四个方向；
    浅色界面；ITSAppUsesNonExemptEncryption = false；登记文档类型 public.json（角色 Viewer，LSHandlerRank Alternate），因此 .json 文件的「用其他应用打开」
    列表里有 RhythmDesk，但不会成为默认打开方式；LSSupportsOpeningDocumentsInPlace = false（iOS 复制一份交给 App）。
  · 图标：ios/app/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png（1024×1024，白底，安卓图标前景的非洲鼓），Xcode 由它生成各尺寸。
  · 工程与编译：ios/app/project.yml（XcodeGen，附录 AB）生成 Xcode 工程（不放进仓库）；.github/workflows/ios.yml（附录 AC）在推送 ios/app、ios/index.html 或它自己时，
    在 GitHub 的 macOS 机器（macos-15，Xcode 16.4，iOS 18.5 SDK）上生成工程、不签名编译 Release、显示 Info.plist、检查可执行文件为 arm64、
    核对 App 内的 index.html 与 ios/index.html 完全相同、检查 Assets.car，然后把 Payload/RhythmDesk.app 压成 .ipa 上传为产物 RhythmDesk-iOS-1.75。
    编译日志中出现「nearly matches」（委托方法的写法与 SDK 不符，系统不会调用它）时让编译失败。
  · 本轮 .ipa：GitHub Actions 第 48403998568 次运行（提交 371706f），编译无 Swift 警告。RhythmDesk-iOS-1.75.ipa 3297698 字节，
    SHA-256 2faaed4d822f907d17849473a663f4193a844767962392d917651683c141c082；Payload/RhythmDesk.app 中 7 个文件：可执行文件 RhythmDesk（arm64，217888 字节）、
    index.html（5266220 字节，与 ios/index.html 相同）、Assets.car、AppIcon60x60@2x.png、AppIcon76x76@2x~ipad.png、Info.plist、PkgInfo；没有签名（_CodeSignature）。'''.strip('\n'),
            '', '■ 新增文件（修改前不存在）',
            '  RhythmDesk-Win11/source/tests/editor175.e2e.cjs  —— 1.75 的 Playwright 测试（iOS 页面与模拟的 App），全文见附录 S。',
            '  ios/source/bridge.js、ios/source/guide-entries.json  —— iOS 页面专用部分，全文见附录 T、U。',
            '  tools/build_ios_page.py  —— 拼装 iOS 页面，全文见附录 V。',
            '  ios/app/Sources/AppDelegate.swift、SceneDelegate.swift、EditorViewController.swift、SharedFiles.swift  —— App 源码，全文见附录 W、X、Y、Z。',
            '  ios/app/Info.plist、ios/app/project.yml、.github/workflows/ios.yml  —— App 配置、XcodeGen 工程描述、编译流程，全文见附录 AA、AB、AC。',
            '  ios/app/Assets.xcassets（Contents.json 与 1024 像素图标）、ios/index.html（生成的页面）、ios/RhythmDesk-iOS-1.75.ipa（编译结果）。',
            '  tools/patch175.py。',
            '  playback174.cjs、tempo174.cjs 改名为 playback175.cjs、tempo175.cjs，内容未变（因此上面没有列出）。',
            '  android/shell（Inbox、App、Share、SharedFiles）、android/source/bridge.js、guide-entries.json、tools/build_android_page.py 本轮未改。',
            '',
            '■ 本轮开发中的注意点',
            '  · 未签名的 .ipa 不能直接装进 iPhone，要用侧载工具（Sideloadly、AltStore 等）以安装者的 Apple ID 签名后安装。免费 Apple ID 签的应用 7 天后失效，',
            '    需要重新签名（AltStore 可自动续签），同时最多 3 个侧载应用；付费开发者账号签的应用有效期 1 年。',
            '  · 重新签名时用同一工具、同一 Apple ID 覆盖安装，谱库会保留；侧载工具可能改动包标识（例如加上团队编号），换了工具或 Apple ID 可能装成另一个 App，',
            '    谱库不共用。删除 App 会删除它的谱库，删除前先导出鼓谱。',
            '  · 声音：音频会话为 playback，静音开关打开时也有声音；没有开启后台音频（Info.plist 没有 UIBackgroundModes），切到后台后播放会停止。',
            '  · 「用其他应用打开」的列表按文件扩展名判断类型：.rhythm.json 属于 public.json，所以有 RhythmDesk。发送的应用若把文件名改成别的扩展名，列表里不会出现。',
            '  · 页面是否在 App 中，由 webkit.messageHandlers.rhythmDesk 是否存在决定；同一页面在 Safari 中打开不会接管分享，与 iPhone 网页版相同。',
            '  · 谱库存放在 WKWebView 的默认数据存储中。它是否会像 Safari 网页的数据那样在长期不用或存储紧张时被清理，未在真机上验证，建议定期导出备份。',
            '  · 为什么用 GitHub Actions：本轮的开发环境是 Linux，不能运行 Xcode；GitHub 为公开仓库免费提供 macOS 机器。先用一次只显示工具版本的运行（提交 d1f81e6）',
            '    确认 macOS 机器可用，再编译 App。以后在 Mac 上也可以直接用 README 中的 xcodegen、xcodebuild 命令编译。']

    out += section_176()
    out += section_177()
    out += section_178()

    out += ['', HEAVY, '二十二、后续开发建议', HEAVY, """
  · 新一轮修改沿用同样做法：先在 Win11 源码 source/ui 上设计修改，写成 tools/patchXXX.py 清单同时作用于安卓 index.html，
    再用 tools/build_android_page.py 从源码重建安卓页面并与补丁结果逐字节比对；然后重打包、签名、校验、跑测试。
  · 安卓专用代码在 android/source/（app.js、说明书条目、保存桥接）。修改跟随、保存、下载相关代码时，两个平台写法不同，需分别处理；
    改动安卓 app.js 时同步更新 android/source/app.js。
  · 签名必须一直使用同一私钥，否则用户无法覆盖安装；versionCode 必须递增。
  · iOS 页面没有单独的补丁：修改共用源码后，用 tools/build_ios_page.py 重新生成 ios/index.html；只改 iOS 的说明书或桥接时，改 ios/source/ 再重新生成。
    推送后 GitHub Actions 自动编译 .ipa；每轮在 ios/app/project.yml 中同时改 MARKETING_VERSION 与 CURRENT_PROJECT_VERSION（Info.plist 引用这两个值，不用改）。
  · 1.77、1.78 需在真机上验收同步换行：在 Windows 11 Edge、安卓手机和 iPhone／iPad 上把 Dununba 与 Bell 锁定，再把 Sangba、Kenkeni 与各自的 Bell
    加入同一组，在组内各轨的小节竖线上各换几次行，确认各轨的行逐段交替排列、每段的竖线连成一条、轨道名清楚（手机竖屏的轨道名区域只有 80 px）、
    长按与双击菜单照常；试一试「退出同步换行（仅本轨）」和「取消全部 N 条轨道的同步换行」；导出 JPG 和 PDF 谱面，确认排列与屏幕一致，
    长谱分页时留意一段的几行是否被分在两页（导出按固定高度 720 px 切页，没有按行或按段对齐；六轨一组时一段有六行，更容易被切开）。
  · 同步换行的可能改进：导出分页可按段对齐，避免一段被分在两页；较长一轨在其他轨道结束之后的换行只属于自己，此处的竖线菜单仍写作
    「与『轨道名』同步」或「同步的 N 条轨道」，可改为普通的写法；组很大时每段很高，可考虑在一段内暂时折叠部分轨道。
  · 1.76 需在真机上验收音色库：每个平台录几个编号预设后「导出音色库」，确认得到的 .sounds.json 文件名、保存位置（Windows 所选文件夹、iPhone／iOS「存储到文件」、
    安卓系统保存窗口）；删除并重装软件（安卓卸载后重装，iOS 删除 App 后重新侧载，网页版清除网站数据）后「导入音色库」，录音应全部回来，谱面上的预设名称恢复；
    在另一台设备上导入；安卓在微信、文件管理中对 .sounds.json「用其他应用打开」→ RhythmDesk，iOS 在「文件」中同样操作。录满很多槽位时文件较大
    （全部 170 个鼓音都录满 1.5 秒、48 kHz 时约 31 MiB），可留意导出和导入所需的时间。
  · 音色库的可能改进：一次收到多个音色库文件时，只处理第一个（第二个在第一个处理中时被跳过，见第十九节注意点），可改为排队依次处理；
    也可增加只导出某一乐器、或导入时逐个槽位选择的功能。文件格式有 version 字段，以后改格式时把 SOUND_VERSION 加一，并让 readSoundLibrary 兼容旧版本。
  · 1.75 需在 iPhone／iPad 真机上验收：用 Sideloadly 或 AltStore 侧载后，打开、新建、编辑、播放（静音开关打开时是否有声音、与音乐 App 同时播放时的表现）；
    退出并从后台划掉后重开，谱库是否还在；「下载」、导出图片／PDF／ZIP／音频、「分享鼓谱…」、导出跟随诊断是否都出现分享面板，「存储到文件」得到的文件名与内容；
    在微信、QQ、「文件」中对 .rhythm.json「用其他应用打开」→ RhythmDesk（App 开着和关着各一次，一次多个文件）；横竖屏、iPad 分屏、刘海与底部横条处的显示；
    确认对话框（删除、清空等）的按钮文字。出现问题时，在 Mac 的 Safari「开发」菜单中可直接调试 App 里的页面（iOS 16.4 起）。
  · 要正式发布（TestFlight 或 App Store），需要 Apple 开发者账号、签名证书和描述文件，并把编译改为 xcodebuild archive 与 -exportArchive；还需要隐私说明、
    截图和审核。iPad 上若要支持多窗口，需重新考虑 SceneDelegate 与谱库共用。
  · 1.74 需在安卓真机上验收：覆盖安装 1.73 后，在谱库卡片菜单和编辑器「⋯」菜单点「分享鼓谱…」，应出现系统分享面板（其中没有 RhythmDesk 自己）；
    分别发到微信、QQ、邮件，确认对方收到的文件名和内容，并用对方手机上的 RhythmDesk 打开。若点了只出现保存窗口，说明页面没有拿到 rhythmDeskShare
    （见第十六节注意点），需改为更早加入接口，或加入后重新载入页面。
  · 1.73 需在安卓真机上验收：覆盖安装 1.72 后桌面图标照常打开；在微信、QQ、文件管理中对 .rhythm.json 文件「用其他应用打开」和「分享」各试一次，
    编辑器开着和关着两种情况都试；一次分享多个文件；分享不是鼓谱的文件应只提示。列表里没有 RhythmDesk 时检查该应用给文件标的 MIME 类型；
    选择后编辑器打开但没有鼓谱时，检查两个 WebView 是否共用存储（见第十五节注意点）。
  · 1.72 需在安卓真机上验收：竖屏和横屏各点一次速度弹窗的 BPM 输入框，确认弹窗在键盘上方；键盘特别高（大字号键盘、平板悬浮键盘）时，
    如仍有遮挡，可调大 tempo-editor.js 中 KEYBOARD_SHARE 的估计比例。
  · 1.71 需人工验收：精调按钮按住连续调整的手感、320 px 宽手机上拍号按钮（约 8.5 px 字号）是否清楚好按、比例锁定在实际使用中的表现。
  · 建议在安卓真机和 Windows 11 Edge 上补做人工验收：长按 0.3 秒与双击 0.5 秒的手感（连续点同一符杆是否被当成双击、滑动时是否误开菜单）、「点按输入」键（手指图标）是否易懂好按、单击／双击／长按菜单的避让位置、预设循环次数与再循环计数、锁定输入。
""".strip('\n')]
    out += appendix_files([(str(V168 / 'RhythmDesk-Win11/source/tests/editor160.e2e.cjs'), '附录 A：测试 editor160.e2e.cjs（1.60 新增，1.63／1.65／1.66／1.67 更新后的全文）'),
                           (str(V168 / 'RhythmDesk-Win11/source/tests/editor161.e2e.cjs'), '附录 B：测试 editor161.e2e.cjs（1.61 新增，1.62／1.63 更新后的全文）'),
                           (str(V168 / 'RhythmDesk-Win11/source/tests/editor163.e2e.cjs'), '附录 C：测试 editor163.e2e.cjs（1.63 新增，1.65／1.66／1.67 更新后的全文）'),
                           (str(V168 / 'RhythmDesk-Win11/source/tests/editor164.e2e.cjs'), '附录 D：测试 editor164.e2e.cjs（1.64 新增）'),
                           (str(V168 / 'RhythmDesk-Win11/source/tests/editor165.e2e.cjs'), '附录 E：测试 editor165.e2e.cjs（1.65 新增，1.66／1.67 改写后的全文）'),
                           (str(V168 / 'RhythmDesk-Win11/source/tests/editor167.e2e.cjs'), '附录 F：测试 editor167.e2e.cjs（1.67 新增，1.68 更新后的全文）'),
                           (str(V168 / 'RhythmDesk-Win11/source/tests/editor168.e2e.cjs'), '附录 G：新增测试 editor168.e2e.cjs（1.68）'),
                           (str(V171 / 'RhythmDesk-Win11/source/tests/editor171.e2e.cjs'), '附录 H：新增测试 editor171.e2e.cjs（1.71）'),
                           (str(V172 / 'RhythmDesk-Win11/source/tests/editor172.e2e.cjs'), '附录 I：新增测试 editor172.e2e.cjs（1.72）'),
                           (str(V173 / 'RhythmDesk-Win11/source/tests/editor173.e2e.cjs'), '附录 J：新增测试 editor173.e2e.cjs（1.73）'),
                           (str(V173 / 'android-shell/src/org/rhythmdesk/app/Inbox.java'), '附录 K：新增接收界面 Inbox.java（1.73）'),
                           (str(V173 / 'tools/android_manifest.py'), '附录 L：新增工具 android_manifest.py（1.73 的全文；1.74 的改动见第十六节）'),
                           (str(V173 / 'tools/build_inbox.py'), '附录 M：新增工具 build_inbox.py（1.73 的全文；1.74 的改动见第十六节）'),
                           (str(V174 / 'RhythmDesk-Win11/source/tests/editor174.e2e.cjs'), '附录 N：新增测试 editor174.e2e.cjs（1.74）'),
                           (str(V174 / 'android-shell/src/org/rhythmdesk/app/App.java'), '附录 O：新增 App.java（1.74）'),
                           (str(V174 / 'android-shell/src/org/rhythmdesk/app/Share.java'), '附录 P：新增 Share.java（1.74）'),
                           (str(V174 / 'android-shell/src/org/rhythmdesk/app/SharedFiles.java'), '附录 Q：新增 SharedFiles.java（1.74）'),
                           (str(V174 / 'android-shell/test/org/rhythmdesk/app/SharedFilesTest.java'), '附录 R：新增测试 SharedFilesTest.java（1.74）'),
                           (str(V175 / 'RhythmDesk-Win11/source/tests/editor175.e2e.cjs'), '附录 S：新增测试 editor175.e2e.cjs（1.75）'),
                           (str(V175 / 'ios/source/bridge.js'), '附录 T：新增 iOS 页面桥接 bridge.js（1.75）'),
                           (str(V175 / 'ios/source/guide-entries.json'), '附录 U：新增 iOS 说明书条目 guide-entries.json（1.75）'),
                           (str(V175 / 'tools/build_ios_page.py'), '附录 V：新增工具 build_ios_page.py（1.75）'),
                           (str(V175 / 'ios/app/Sources/AppDelegate.swift'), '附录 W：新增 AppDelegate.swift（1.75）'),
                           (str(V175 / 'ios/app/Sources/SceneDelegate.swift'), '附录 X：新增 SceneDelegate.swift（1.75）'),
                           (str(V175 / 'ios/app/Sources/EditorViewController.swift'), '附录 Y：新增 EditorViewController.swift（1.75）'),
                           (str(V175 / 'ios/app/Sources/SharedFiles.swift'), '附录 Z：新增 SharedFiles.swift（1.75）'),
                           (str(V175 / 'ios/app/Info.plist'), '附录 AA：新增 Info.plist（1.75）'),
                           (str(V175 / 'ios/app/project.yml'), '附录 AB：新增 XcodeGen 工程描述 project.yml（1.75）'),
                           (str(V175 / '.github/workflows/ios.yml'), '附录 AC：新增编译流程 .github/workflows/ios.yml（1.75）'),
                           (str(V176 / 'RhythmDesk-Win11/source/tests/editor176.e2e.cjs'), '附录 AD：新增测试 editor176.e2e.cjs（1.76）'),
                           (str(V177 / 'RhythmDesk-Win11/source/tests/editor177.e2e.cjs'), '附录 AE：新增测试 editor177.e2e.cjs（1.77）'),
                           (str(V178 / 'RhythmDesk-Win11/source/tests/editor178.e2e.cjs'), '附录 AF：新增测试 editor178.e2e.cjs（1.78）')])
    text = '\n'.join(out).replace('\n', '\r\n') + '\r\n'
    OUT.write_bytes(b'\xef\xbb\xbf' + text.encode('utf-8'))
    print(f'Wrote {OUT} ({len(out)} blocks, {text.count(chr(10))} lines)')


if __name__ == '__main__':
    main()
