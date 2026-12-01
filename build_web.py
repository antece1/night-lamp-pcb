# Builds index.html (bilingual 中文 / English) and the standalone SVGs for the Night Lamp v2 PCB:
# one combined schematic with every module on the same +5 V rail and animated current flow.
# Circuit source of truth: ../gen/design.py (netlist). Currents quoted in the text come from ../sim/summary.md
# (ngspice, typical transistor models). The board has not been built yet.
# Run:  python -I build_web.py      (PNG export: see README.md)
import html, json, os

out, FL, PARTS = [], [], {}
W, H = 2800, 830
RY = 110


def esc(s):
    return html.escape(s, quote=True)


def add(s):
    out.append(s)


def pts_str(p):
    return " ".join(f"{x},{y}" for x, y in p)


def wire(p, cls="w", dash=False):
    add(f'<polyline class="{cls}{" dash" if dash else ""}" points="{pts_str(p)}"/>')


def flow(fid, p, weak=False):
    FL.append(f'<polyline class="flow{" weak" if weak else ""}" data-flow="{fid}" points="{pts_str(p)}"/>')


def dot(x, y):
    add(f'<circle class="dot" cx="{x}" cy="{y}" r="3.6"/>')


def T(x, y, zh, en=None, cls="t", anchor="start", attrs=""):
    if en is None:
        add(f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}"{attrs}>{esc(zh)}</text>')
    else:
        add(f'<text class="{cls} zh" x="{x}" y="{y}" text-anchor="{anchor}"{attrs}>{esc(zh)}</text>')
        add(f'<text class="{cls} en" x="{x}" y="{y}" text-anchor="{anchor}"{attrs}>{esc(en)}</text>')


def part_open(pid, box):
    x0, y0, x1, y1 = box
    n = PARTS[pid]["name"]
    add(f'<g class="part" data-id="{pid}" tabindex="0" role="button" aria-label="{esc(n[0] + " / " + n[1])}">')
    add(f'<rect class="hit" x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="6"/>')


def part_close():
    add('</g>')


# ---------- symbols ----------
def resistor_v(x, y1, y2, dash=False):
    h = (y2 - y1) / 6
    wire([(x, y1)] + [(x + (8 if i % 2 == 0 else -8), y1 + h * (i + 0.5)) for i in range(6)] + [(x, y2)], dash=dash)


def resistor_h(x1, x2, y):
    w = (x2 - x1) / 6
    wire([(x1, y)] + [(x1 + w * (i + 0.5), y + (-8 if i % 2 == 0 else 8)) for i in range(6)] + [(x2, y)])


def arrow(x1, y1, x2, y2):
    add(f'<line class="w" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#arr)"/>')


def pot_v(x, y1, y2):
    resistor_v(x, y1, y2)
    arrow(x - 15, y2 - 4, x + 15, y1 + 4)


def led_v(x, ya, yk, color, lid):
    m = (ya + yk) / 2
    add(f'<circle class="halo" data-led="{lid}" cx="{x}" cy="{m}" r="17" style="--c:{color}"/>')
    add(f'<polygon class="ledbody" data-led="{lid}" style="--c:{color}" points="{x-10},{m-8} {x+10},{m-8} {x},{m+8}"/>')
    add(f'<line class="w" x1="{x-10}" y1="{m+8}" x2="{x+10}" y2="{m+8}"/>')
    wire([(x, ya), (x, m - 8)]); wire([(x, m + 8), (x, yk)])
    for dy in (-6, 2):
        add(f'<line class="w thin" x1="{x+13}" y1="{m+dy}" x2="{x+24}" y2="{m+dy-8}" marker-end="url(#arrs)"/>')


def bjt(cx, cy, kind="npn", photo=False, qid=None, label=None, lpos="right"):
    add(f'<circle class="body" cx="{cx}" cy="{cy}" r="22"/>')
    add(f'<line class="w thick" x1="{cx-8}" y1="{cy-14}" x2="{cx-8}" y2="{cy+14}"/>')
    add(f'<line class="w" x1="{cx-8}" y1="{cy-7}" x2="{cx+12}" y2="{cy-20}"/>')
    add(f'<line class="w" x1="{cx-8}" y1="{cy+7}" x2="{cx+12}" y2="{cy+20}"/>')
    wire([(cx + 12, cy - 20), (cx + 12, cy - 40)]); wire([(cx + 12, cy + 20), (cx + 12, cy + 40)])
    if kind == "npn":
        add(f'<polygon class="fill" points="{cx+12},{cy+20} {cx+1},{cy+19} {cx+7},{cy+11}"/>')
        letters = (("C", -27), ("E", 37))
    else:
        add(f'<polygon class="fill" points="{cx-6},{cy-8} {cx+2},{cy-17} {cx+5},{cy-9}"/>')
        letters = (("E", -27), ("C", 37))
    if photo:
        for dy in (-12, 0):
            add(f'<line class="w thin" x1="{cx-46}" y1="{cy+dy-14}" x2="{cx-26}" y2="{cy+dy-2}" marker-end="url(#arrs)"/>')
    else:
        wire([(cx - 30, cy), (cx - 8, cy)])
        T(cx - 27, cy - 5, "B", cls="pin", anchor="end")
    for k, dy in letters:
        T(cx + 16, cy + dy, k, cls="pin")
    if lpos == "right":
        lx, ly, lb, anc = cx + 28, cy + 4, cy + 22, "start"
    else:  # above-left
        lx, ly, lb, anc = cx - 16, cy - 38, cy - 24, "end"
    if label:
        T(lx, ly, label[0], label[1], "lbl", anc)
    if qid:
        add(f'<text class="badge" data-q="{qid}" x="{lx}" y="{lb}" text-anchor="{anc}"></text>')


def q_tb(cx, cy):
    return [(cx + 12, cy - 40), (cx + 12, cy - 20), (cx - 6, cy - 7), (cx - 6, cy + 7), (cx + 12, cy + 20), (cx + 12, cy + 40)]


def q_be(cx, cy):
    return [(cx - 30, cy), (cx - 8, cy), (cx + 12, cy + 20), (cx + 12, cy + 40)]


def q_eb_pnp(cx, cy):
    """PNP (emitter on top): emitter pin -> base lead (base current leaves the base)."""
    return [(cx + 12, cy - 40), (cx + 12, cy - 20), (cx - 8, cy), (cx - 30, cy)]


def cap_polar_v(x, ytop, ybot):
    m = (ytop + ybot) / 2
    wire([(x, ytop), (x, m - 4)])
    add(f'<line class="w thick" x1="{x-11}" y1="{m-4}" x2="{x+11}" y2="{m-4}"/>')
    add(f'<path class="w thick nofill" d="M{x-11},{m+7} Q{x},{m+1} {x+11},{m+7}"/>')
    wire([(x, m + 4), (x, ybot)])
    T(x - 20, m - 6, "+", cls="plus")


def cap_v(x, ytop, ybot):
    m = (ytop + ybot) / 2
    wire([(x, ytop), (x, m - 4)])
    add(f'<line class="w thick" x1="{x-11}" y1="{m-4}" x2="{x+11}" y2="{m-4}"/>')
    add(f'<line class="w thick" x1="{x-11}" y1="{m+4}" x2="{x+11}" y2="{m+4}"/>')
    wire([(x, m + 4), (x, ybot)])


def cap_polar_h(x1, x2, y):
    m = (x1 + x2) / 2
    wire([(x1, y), (m - 4, y)])
    add(f'<line class="w thick" x1="{m-4}" y1="{y-11}" x2="{m-4}" y2="{y+11}"/>')
    add(f'<path class="w thick nofill" d="M{m+7},{y-11} Q{m+1},{y} {m+7},{y+11}"/>')
    wire([(m + 4, y), (x2, y)])
    T(m - 15, y - 12, "+", cls="plus")


def switch_v(x, y1, y2, sid):
    """SPST drawn vertically; both lever positions are drawn and the page shows one (data-sw)."""
    add(f'<circle class="pin-o" cx="{x}" cy="{y1+6}" r="3"/>')
    add(f'<circle class="pin-o" cx="{x}" cy="{y2-6}" r="3"/>')
    add(f'<line class="w lev closed" data-sw="{sid}" x1="{x}" y1="{y2-6}" x2="{x+1}" y2="{y1+9}"/>')
    add(f'<line class="w lev open" data-sw="{sid}" x1="{x}" y1="{y2-6}" x2="{x+13}" y2="{y1+9}"/>')
    wire([(x, y1), (x, y1 + 3)]); wire([(x, y2 - 3), (x, y2)])


def gnd(x, y):
    wire([(x, y), (x, y + 8)])
    for i, w in enumerate((14, 9, 4)):
        add(f'<line class="w" x1="{x-w}" y1="{y+8+i*5}" x2="{x+w}" y2="{y+8+i*5}"/>')


def vcc(x, y, label):
    add(f'<polygon class="fill" points="{x-7},{y+2} {x+7},{y+2} {x},{y-9}"/>')
    T(x, y - 14, label, cls="rail", anchor="middle")


def pinpad(x, y):
    add(f'<rect class="pad" x="{x-5}" y="{y-5}" width="10" height="10" rx="2"/>')


def zone(x0, x1, mod, tag):
    add(f'<rect class="zone" x="{x0}" y="40" width="{x1-x0}" height="720" rx="12" style="--m:var(--{mod})"/>')
    T(x0 + 12, 66, tag[0], tag[1], "ztag", attrs=f' style="--m:var(--{mod})"')


def hop_h(x1, x2, y, hops):
    """Horizontal wire from x1 to x2 that hops over vertical wires at the given x positions."""
    d = f"M{x1},{y}"
    for hx in sorted(hops):
        d += f" L{hx-6},{y} A6,6 0 0 1 {hx+6},{y}"
    d += f" L{x2},{y}"
    add(f'<path class="w nofill" d="{d}"/>')


def hop_pts(x1, x2, y, hops):
    p = [(x1, y)]
    for hx in sorted(h for h in hops if x1 < h < x2):
        p += [(hx - 6, y), (hx - 4.2, y - 4.2), (hx, y - 6), (hx + 4.2, y - 4.2), (hx + 6, y)]
    return p + [(x2, y)]


# ---------- parts (bilingual one-liners) ----------
def P(pid, name, role, note=("", "")):
    PARTS[pid] = dict(name=name, role=role, note=note)


P("j1", ("J1 USB-C 电源输入", "J1 USB-C power input"),
  ("5 V 从这里进来，走 VBUS 进入顶上那条 +5V 线。全板最大约 50 mA，任何 USB 充电器都够。", "5 V comes in here and runs from VBUS onto the +5V rail along the top. The whole board draws about 50 mA at most, so any USB charger is enough."),
  ("J1 和 J2 不要同时接电源。", "Don't power J1 and J2 at the same time."))
P("r12cc", ("R1、R2 5.1 kΩ（CC 下拉）", "R1, R2 5.1 kΩ (CC pull-downs)"),
  ("USB-C 充电器在 CC 线上看到 5.1 kΩ 下拉，才认为接的是“用电设备”并打开 5 V。这里只有微安级的电流，图上不画水流。", "A USB-C charger turns on 5 V only after it sees a 5.1 kΩ pull-down on a CC line (that marks a power sink). The current is only microamps, so no flow is drawn."))
P("j2", ("J2 备用 5 V 输入", "J2 alternate 5 V input"), ("不焊 USB-C 时从这里接 5 V。", "Feed 5 V here if the USB-C connector isn't fitted."))
P("c1", ("C1 10 µF 电解电容", "C1 10 µF electrolytic"), ("挨着 J1 储能，缓冲低频的电流变化。稳态时没有直流电流。", "Bulk storage next to J1 for slow current changes. No DC current in steady state."))
P("c2", ("C2 100 nF 瓷片电容", "C2 100 nF ceramic"), ("高频去耦：开关瞬间的尖峰电流由它就近提供。", "High-frequency decoupling: it supplies the current spikes when transistors switch."))
P("q1", ("Q1 TEPT4400 光敏三极管", "Q1 TEPT4400 phototransistor"),
  ("可见光型（峰值约 570 nm，按 lux 标定）。光越强，从 +5V 经它流进 LIGHT 节点的光电流越大，大约 2 µA/lux。", "Visible-light type (peak near 570 nm, rated in lux). The brighter the room, the more photocurrent flows from +5V through it into the LIGHT node, about 2 µA per lux."),
  ("111A 版本用的是红外型 LTR-3208E。", "The 111A version used the infrared LTR-3208E."))
P("r3rv1", ("R3 4.7 kΩ + RV1 200 kΩ 灵敏度", "R3 4.7 kΩ + RV1 200 kΩ sensitivity"),
  ("光电流经过它们流到地，在 LIGHT 节点产生电压。RV1 越大，越少的光就能把 LIGHT 抬到约 0.6 V、让 Q2 导通，也就是要更暗才开灯。", "The photocurrent flows through them to ground and sets the LIGHT voltage. A larger RV1 needs less light to lift LIGHT to about 0.6 V and turn Q2 on, so the lamp waits for a darker room."),
  ("仿真：RV1 = 50k / 100k / 200k 时，约 12 / 7 / 4 µA（约 6 / 3.5 / 2 lux）关灯。", "Simulation: with RV1 = 50k / 100k / 200k the lamp switches off at about 12 / 7 / 4 µA (about 6 / 3.5 / 2 lux)."))
P("r4", ("R4 10 kΩ", "R4 10 kΩ"), ("LIGHT 节点到 Q2 基极的电阻：光很强时限制 Q2 的基极电流。", "LIGHT to Q2's base: limits Q2's base current in strong light."))
P("q2", ("Q2 2N3904（第一级反相）", "Q2 2N3904 (first inverter)"),
  ("天亮：LIGHT 约 0.6 V → Q2 导通 → DARK 被拉到约 0.1 V。天暗：Q2 截止 → R5 把 DARK 拉高。", "Bright: LIGHT ≈ 0.6 V → Q2 on → DARK pulled to ≈ 0.1 V. Dark: Q2 off → R5 pulls DARK up."))
P("r5r6", ("R5、R6 33 kΩ", "R5, R6 33 kΩ"), ("R5 是 Q2 的集电极上拉；天暗时电流经 R5、R6 流进 Q3 的基极（约 65 µA）。", "R5 pulls up Q2's collector; in the dark its current flows on through R6 into Q3's base (about 65 µA)."))
P("q3", ("Q3 2N3904（第二级反相，输出 BRIGHT）", "Q3 2N3904 (second inverter, BRIGHT output)"),
  ("天暗时导通，把 BRIGHT 拉到约 0.1 V；天亮时截止，R7 把 BRIGHT 拉到约 5 V。BRIGHT 经 JP1 去控制白灯的上管 Q4。", "On in the dark, pulling BRIGHT to ≈ 0.1 V; off in the light, so R7 pulls BRIGHT to ≈ 5 V. BRIGHT goes through JP1 to the white lamp's high-side transistor Q4."))
P("r7", ("R7 47 kΩ", "R7 47 kΩ"), ("BRIGHT 的上拉电阻。", "Pull-up for BRIGHT."))
P("r8", ("R8 2.2 MΩ 迟滞", "R8 2.2 MΩ hysteresis"),
  ("BRIGHT 为高（天亮）时往 LIGHT 注入约 2 µA，让开灯和关灯的阈值错开，黄昏时不会忽亮忽灭。", "While BRIGHT is high (bright) it feeds about 2 µA into LIGHT, so the on and off thresholds differ and the lamp doesn't flicker at dusk."),
  ("RV1 约 1 MΩ 以上会锁死（要几乎全黑才重新亮），所以 RV1 用 200k。", "Around RV1 ≈ 1 MΩ and above it latches (it needs near-total darkness to turn back on), hence the 200k trimmer."))
P("d3r9", ("D3 红色指示灯 + R9 3.3 kΩ", "D3 red indicator + R9 3.3 kΩ"),
  ("“传感器认为天黑”时亮（BRIGHT 低）：电流从 +5V 经 D3、R9 流进 Q3，约 0.94 mA。用来调 RV1。", "Lights when the sensor reads dark (BRIGHT low): current runs from +5V through D3 and R9 into Q3, about 0.94 mA. Use it to set RV1."))
P("jp1", ("JP1 光控跳线（LIGHT）", "JP1 light jumper"),
  ("AUTO（1-2）：Q4 的基极经 R11 接 BRIGHT，天暗才导通。ON（2-3）：直接接地，Q4 一直导通（不管光）。", "AUTO (1-2): Q4's base goes through R11 to BRIGHT, so it conducts only in the dark. ON (2-3): tied to ground, so Q4 always conducts, whatever the light."))
P("r10r11", ("R10 10 kΩ + R11 2.2 kΩ", "R10 10 kΩ + R11 2.2 kΩ"),
  ("R10 让 Q4 平时截止；JP1 那一端被拉低时，Q4 的基极电流经 R11 流出（约 2 mA），Q4 饱和。", "R10 keeps Q4 off by default; when JP1's side is pulled low, Q4's base current flows out through R11 (about 2 mA) and Q4 saturates."))
P("q4", ("Q4 2N3906 PNP（白灯上管，光控门）", "Q4 2N3906 PNP (white lamp high side, light gate)"),
  ("发射极接 +5V。基极被拉低就导通，把电源接到白灯上。", "Emitter on +5V. Pull its base low and it conducts, connecting the supply to the white LEDs."))
P("r1213", ("R12、R13 100 Ω", "R12, R13 100 Ω"), ("每颗白灯各一颗限流电阻，两颗灯就不会抢电流。仿真每颗约 15.5 mA。", "One per white LED so the two don't hog each other's current. Simulated at about 15.5 mA each."))
P("d12", ("D1、D2 白灯", "D1, D2 white LEDs"),
  ("夜灯的主灯。串在 Q4（光控）和 Q5（运动控）之间：两个都导通才亮，就是“与”逻辑。", "The lamp itself. They sit between Q4 (light gate) and Q5 (motion gate): both must conduct, which is AND logic."),
  ("111A 版本是“或”：光控和 PIR 任何一个都能点灯。", "The 111A version was OR: either sensor could light it."))
P("q5", ("Q5 2N3904（白灯下管，运动门）", "Q5 2N3904 (white lamp low side, motion gate)"),
  ("基极电流来自 JP2：AUTO 时来自 HOLD（PIR 和 C3），ON 时直接来自 +5V。", "Its base current comes through JP2: from HOLD (the PIR and C3) in AUTO, or straight from +5V in ON."))
P("r17", ("R17 2.2 kΩ", "R17 2.2 kΩ"), ("Q5 的基极电阻。C3 放电时也经它流进 Q5，所以 R17 × C3 ≈ 1 s 决定渐灭的快慢。", "Q5's base resistor. C3 also discharges through it into Q5, so R17 × C3 ≈ 1 s sets how fast the lamp fades."))
P("jp2", ("JP2 运动跳线（MOTION）", "JP2 motion jumper"),
  ("AUTO（1-2）：Q5 由 HOLD 控制，有人动才亮。ON（2-3）：Q5 一直导通，只看光控。", "AUTO (1-2): HOLD drives Q5, so motion is needed. ON (2-3): Q5 always conducts and only the light gate matters."))
P("j3", ("J3 PIR 模块（HC-SR501）", "J3 PIR module (HC-SR501)"),
  ("有人移动时 OUT 输出约 3.3 V，但只能提供约 40 µA，所以不直接带灯，而是经 R15 推 Q6。上电后约 60 s 才稳定。", "OUT rises to about 3.3 V on motion but can only supply about 40 µA, so it drives Q6 through R15 instead of an LED. It needs about 60 s to settle after power-up."))
P("r14", ("R14 100 kΩ", "R14 100 kΩ"), ("OUT 的下拉电阻：PIR 没输出时把它拉到 0 V。", "Pull-down on OUT: holds it at 0 V when the PIR is idle."))
P("r15", ("R15 10 kΩ", "R15 10 kΩ"), ("PIR 输出到 Q6 基极。", "PIR output to Q6's base."))
P("q6", ("Q6 2N3904 射极跟随器", "Q6 2N3904 emitter follower"),
  ("把 PIR 的微弱输出放大成能充电容的电流：有人动时 HOLD 约 2.5 V，同时给 C3 充电、给 Q5 供基极电流。", "Turns the PIR's weak output into enough current to charge a capacitor: on motion HOLD sits near 2.5 V, charging C3 and feeding Q5's base."))
P("c3", ("C3 470 µF 保持电容", "C3 470 µF hold capacitor"),
  ("人走开后，C3 经 R17 继续给 Q5 供电，再经 R16 慢慢放完：白灯先保持约 1 s，再在约 3 s 内渐灭（仿真）。", "After the motion stops, C3 keeps feeding Q5 through R17 and drains through R16: the lamp holds for about 1 s and fades out over about 3 s (simulation)."))
P("r16", ("R16 47 kΩ", "R16 47 kΩ"), ("C3 的放电电阻，保证没人时 HOLD 最终回到 0 V。", "Bleeds C3 so HOLD always returns to 0 V when nobody is there."))
P("rv3", ("RV3 5 kΩ 亮度电位器", "RV3 5 kΩ brightness pot"), ("串在 +5V 和 RGB LED 的公共阳极之间：拧大 → 三色一起变暗。", "In series between +5V and the RGB LED's common anode: more resistance → all three colors dim."))
P("d4", ("D4 RGB LED（共阳）", "D4 RGB LED (common anode)"),
  ("一颗灯里三颗芯片（绿、蓝、红），阳极共用 LA。每颗芯片的阴极经限流电阻和 SW1 接到各自那一级的集电极。", "Three chips (green, blue, red) in one package with a shared anode, LA. Each cathode goes through its resistor and SW1 to its stage's collector."))
P("r2426", ("R24、R25 560 Ω，R26 1 kΩ", "R24, R25 560 Ω, R26 1 kΩ"), ("三色各自的限流电阻，仿真约 3–3.6 mA。红色压降低，所以电阻大一些。", "Current limit for each color, about 3–3.6 mA in simulation. Red drops less voltage, so its resistor is larger."))
P("sw1", ("SW1 四位拨码开关", "SW1 4-way DIP switch"),
  ("1–3：打开绿、蓝、红。4（CYCLE）：合上时把红色那一级的集电极接回环路，三色轮流变化；断开时环路断开，选中的颜色常亮（混色）。", "1–3 enable green, blue, red. 4 (CYCLE): closed, it connects the red stage's collector back into the ring so the colors cycle; open, the ring is broken and the selected colors stay on (mixing)."))
P("rc", ("R18–R20 2.2 kΩ 集电极上拉", "R18–R20 2.2 kΩ collector pull-ups"),
  ("给每一级一个和 LED 无关的集电极负载，所以关掉某个颜色也不影响振荡（111A 版本关颜色会让振荡停）。", "Give each stage a collector load independent of its LED, so switching a color off doesn't stop the oscillation (it did in the 111A version)."))
P("rb", ("R21、R22 10 kΩ，R23 2.2 kΩ + RV2 20 kΩ", "R21, R22 10 kΩ, R23 2.2 kΩ + RV2 20 kΩ"),
  ("每一级的基极电阻：截止的那一级靠它把基极慢慢充回约 0.65 V。每一步约 0.76 × R × C；RV2 只拉长红色那一级（速度旋钮）。", "Each stage's base resistor: it slowly recharges an off stage's base back to about 0.65 V. Each step lasts about 0.76 × R × C; RV2 lengthens only the red stage (the speed knob)."))
P("qrgb", ("Q7–Q9 2N3904（绿、蓝、红三级）", "Q7–Q9 2N3904 (green, blue, red stages)"),
  ("三级连成环：某一级导通时集电极突然下降，经电容把下一级的基极踢到负电压，下一级截止。暗的那一色按 G → B → R 轮换，任何时刻两色亮、一色暗。", "The three stages form a ring: when one turns on, its collector drops and the capacitor kicks the next base negative, turning it off. The dark color steps G → B → R; at any moment two are on and one is off."),
  ("仿真一圈 0.70–1.48 s（RV2）。", "Simulated period 0.70–1.48 s (RV2)."))
P("crgb", ("C4–C6 47 µF 耦合电容", "C4–C6 47 µF coupling capacitors"),
  ("把一级集电极的下跳传到下一级基极。C6 经 SW1-CYCLE 把红色那一级接回绿色那一级，闭合整个环。", "Carry one stage's collector drop to the next base. C6, through SW1-CYCLE, ties the red stage back to the green one and closes the ring."))
P("r27", ("R27 10 kΩ（KICK 预充）", "R27 10 kΩ (KICK pre-charge)"),
  ("CYCLE 断开时把 C6 的正极预充到 +5V；再合上 CYCLE 的瞬间，C6 一定会把环路踢起来。", "With CYCLE open it pre-charges C6's + side to +5V, so closing CYCLE always kicks the ring into oscillation."))

C_W, C_R, C_G, C_B = "#F4D35E", "#E5484D", "#2FA84F", "#2F6FD6"

# =====================================================================
# drawing
# =====================================================================
zone(30, 320, "m0", ("电源", "Power"))
zone(330, 830, "m1", ("M1 光控（天暗 → BRIGHT 低）", "M1 light sensor (dark → BRIGHT low)"))
zone(845, 1345, "mo", ("白灯：光控门 Q4 与 运动门 Q5", "White lamp: light gate Q4 AND motion gate Q5"))
zone(1360, 1705, "m6", ("M6 + M4：PIR + 保持渐灭", "M6 + M4: PIR + hold/fade"))
zone(1720, 2790, "m5", ("M5 RGB 三级环形振荡", "M5 RGB three-stage ring oscillator"))
PRE = [(140, 210), (170, 210), (170, RY)]   # USB VBUS -> rail


def S(x):  # flow source: from J1 along the rail to the tap at x
    return PRE + [(x, RY)]


# ---------------- power ----------------
wire([(170, RY), (2650, RY)])
T(182, 100, "+5V", cls="rail")
part_open("j1", (55, 180, 145, 345))
add('<rect class="box" x="60" y="190" width="80" height="150" rx="6"/>')
for nm, y in (("VBUS", 210), ("CC1", 250), ("CC2", 285), ("GND", 320)):
    T(134, y + 4, nm, cls="pin", anchor="end")
T(100, 182, "J1 USB-C", cls="lbl", anchor="middle")
part_close()
wire([(140, 210), (170, 210), (170, RY)])
part_open("j2", (55, 118, 145, 172))
add('<rect class="box" x="60" y="125" width="80" height="45" rx="6"/>')
T(66, 143, "J2", cls="lbl"); T(134, 144, "+5V", cls="pin", anchor="end"); T(134, 164, "GND", cls="pin", anchor="end")
part_close()
wire([(140, 140), (170, 140)]); dot(170, 140)
wire([(140, 160), (152, 160)]); gnd(152, 160)
part_open("r12cc", (145, 235, 245, 300))
wire([(140, 250), (150, 250)]); resistor_h(150, 195, 250); wire([(195, 250), (235, 250), (235, 370)])
wire([(140, 285), (150, 285)]); resistor_h(150, 195, 285); wire([(195, 285), (215, 285), (215, 370)])
part_close()
gnd(235, 370); gnd(215, 370)
T(172, 236, "R1 5.1k", cls="val", anchor="middle"); T(172, 307, "R2 5.1k", cls="val", anchor="middle")
wire([(140, 320), (160, 320), (160, 370)]); gnd(160, 370)
dot(255, RY); dot(295, RY)
part_open("c1", (240, 112, 272, 200)); wire([(255, RY), (255, 130)]); cap_polar_v(255, 130, 180); part_close()
gnd(255, 180)
part_open("c2", (282, 112, 312, 200)); wire([(295, RY), (295, 130)]); cap_v(295, 130, 180); part_close()
gnd(295, 180)
T(255, 228, "C1 10µF", cls="val", anchor="middle"); T(298, 246, "C2 100nF", cls="val", anchor="middle")

# ---------------- M1 light sensor ----------------
dot(392, RY)
part_open("q1", (330, 165, 500, 255))
bjt(380, 210, photo=True, qid="q1", label=("Q1 TEPT4400", "Q1 TEPT4400"))
part_close()
wire([(392, RY), (392, 170)])
wire([(392, 250), (392, 520)])
dot(392, 280); dot(392, 300)
T(400, 332, "LIGHT", cls="node")
add('<text class="nodev" data-node="LIGHT" x="400" y="349"></text>')
part_open("r3rv1", (325, 295, 380, 450))
wire([(392, 300), (360, 300), (360, 315)]); resistor_v(360, 315, 360); wire([(360, 360), (360, 385)]); pot_v(360, 385, 435)
part_close()
gnd(360, 435)
T(346, 333, "R3", cls="val", anchor="end"); T(346, 350, "4.7k", cls="val", anchor="end")
T(342, 405, "RV1", cls="val", anchor="end"); T(342, 422, "200k", cls="val", anchor="end")
part_open("r4", (405, 265, 465, 295)); resistor_h(410, 455, 280); part_close()
wire([(392, 280), (410, 280)]); wire([(455, 280), (470, 280)])
T(432, 266, "R4 10k", cls="val", anchor="middle")
part_open("q2", (465, 235, 600, 325)); bjt(500, 280, qid="q2", label=("Q2", "Q2")); part_close()
gnd(512, 320)
dot(512, RY)
part_open("r5r6", (498, 115, 590, 215))
wire([(512, RY), (512, 120)]); resistor_v(512, 120, 170); wire([(512, 170), (512, 240)])
wire([(512, 200), (530, 200)]); resistor_h(530, 575, 200); wire([(575, 200), (585, 200), (585, 245), (600, 245)])
part_close()
dot(512, 200)
T(526, 150, "R5 33k", cls="val"); T(552, 186, "R6 33k", cls="val", anchor="middle")
T(470, 197, "DARK", cls="node2", anchor="end")
part_open("q3", (595, 200, 700, 290)); bjt(630, 245, qid="q3", label=("Q3", "Q3")); part_close()
gnd(642, 285)
dot(642, RY)
part_open("r7", (628, 115, 656, 168)); wire([(642, RY), (642, 120)]); resistor_v(642, 120, 162); part_close()
wire([(642, 162), (642, 205)])
T(654, 135, "R7 47k", cls="val")
dot(720, RY)
part_open("d3r9", (650, 112, 760, 186))
wire([(720, RY), (720, 112)]); led_v(720, 112, 160, C_R, "d3"); wire([(720, 160), (720, 175), (705, 175)])
resistor_h(665, 705, 175); wire([(665, 175), (642, 175)])
part_close()
dot(642, 175)
T(744, 140, "D3", cls="val"); T(685, 160, "R9", cls="val", anchor="middle")
dot(642, 195)
wire([(642, 195), (880, 195)])
T(700, 213, "BRIGHT", cls="node")
add('<text class="nodev" data-node="BRIGHT" x="700" y="230"></text>')
dot(780, 195)
part_open("r8", (595, 505, 665, 535)); resistor_h(600, 655, 520); part_close()
wire([(780, 195), (780, 520), (655, 520)]); wire([(600, 520), (392, 520)])
T(628, 506, "R8 2.2M", cls="val", anchor="middle")
T(628, 552, "（迟滞）", "(hysteresis)", "small", "middle")

# ---------------- white lamp ----------------
part_open("jp1", (865, 172, 955, 220))
for x in (880, 910, 940):
    pinpad(x, 195)
add('<rect class="jcap" data-jp="jp1-auto" x="870" y="186" width="50" height="18" rx="4"/>')
add('<rect class="jcap" data-jp="jp1-on" x="900" y="186" width="50" height="18" rx="4"/>')
part_close()
T(910, 172, "JP1", cls="lbl", anchor="middle")
T(878, 181, "1", cls="pin", anchor="middle"); T(942, 181, "3", cls="pin", anchor="middle")
wire([(940, 195), (940, 210)]); gnd(940, 210)
wire([(910, 195), (910, 250), (925, 250)])
dot(990, RY)
part_open("r10r11", (920, 125, 1000, 265))
wire([(990, RY), (990, 140)]); resistor_v(990, 140, 200); wire([(990, 200), (990, 250)])
resistor_h(925, 970, 250); wire([(970, 250), (990, 250)])
part_close()
dot(990, 250); wire([(990, 250), (1010, 250)])
T(978, 165, "R10 10k", cls="val", anchor="end"); T(948, 236, "R11 2.2k", cls="val", anchor="middle")
dot(1052, RY)
part_open("q4", (1005, 205, 1180, 295))
bjt(1040, 250, kind="pnp", qid="q4", label=("Q4 2N3906 PNP", "Q4 2N3906 PNP"))
part_close()
wire([(1052, RY), (1052, 210)])
wire([(1052, 290), (1052, 310), (1170, 310)]); dot(1110, 310)
T(1062, 304, "LED_HS", cls="pin")
part_open("r1213", (1095, 312, 1185, 362))
wire([(1110, 310), (1110, 320)]); resistor_v(1110, 320, 360)
wire([(1170, 310), (1170, 320)]); resistor_v(1170, 320, 360)
part_close()
T(1098, 345, "R12", cls="val", anchor="end"); T(1184, 345, "R13", cls="val")
part_open("d12", (1092, 362, 1200, 432))
led_v(1110, 360, 432, C_W, "w"); led_v(1170, 360, 432, C_W, "w")
part_close()
T(1098, 400, "D1", cls="val", anchor="end"); T(1196, 400, "D2", cls="val")
wire([(1110, 432), (1110, 440), (1170, 440), (1170, 432)]); dot(1140, 440)
part_open("q5", (1095, 485, 1250, 575)); bjt(1128, 530, qid="q5", label=("Q5", "Q5")); part_close()
wire([(1140, 440), (1140, 490)]); gnd(1140, 570)
part_open("jp2", (975, 485, 1005, 575))
for y in (500, 530, 560):
    pinpad(990, y)
add('<rect class="jcap" data-jp="jp2-auto" x="981" y="520" width="18" height="50" rx="4"/>')
add('<rect class="jcap" data-jp="jp2-on" x="981" y="490" width="18" height="50" rx="4"/>')
part_close()
T(970, 534, "JP2", cls="lbl", anchor="end")
T(1006, 504, "3", cls="pin"); T(1006, 564, "1", cls="pin")
vcc(990, 480, "+5V"); wire([(990, 480), (990, 500)])
part_open("r17", (1005, 515, 1070, 545)); resistor_h(1012, 1062, 530); part_close()
wire([(990, 530), (1012, 530)]); wire([(1062, 530), (1098, 530)])
T(1037, 516, "R17 2.2k", cls="val", anchor="middle")
wire([(990, 560), (990, 620), (1580, 620), (1580, 420)])
T(1250, 612, "HOLD", cls="node")

# ---------------- M6 PIR + M4 hold ----------------
part_open("j3", (1380, 270, 1500, 410))
add('<rect class="pcb" x="1390" y="300" width="100" height="100" rx="6"/>')
add('<path class="dome" d="M1415,306 A25,25 0 0 1 1465,306 Z"/>')
T(1440, 355, "PIR", cls="lbl", anchor="middle")
for nm, y in (("VCC", 320), ("OUT", 350), ("GND", 380)):
    T(1486, y + 4, nm, cls="pin", anchor="end")
part_close()
T(1440, 290, "J3 HC-SR501", cls="lbl", anchor="middle")
add('<text class="badge" data-q="pir" x="1394" y="418"></text>')
dot(1510, RY); wire([(1490, 320), (1510, 320), (1510, RY)])
wire([(1490, 380), (1505, 380), (1505, 395)]); gnd(1505, 395)
wire([(1490, 350), (1555, 350)]); dot(1540, 350)
part_open("r14", (1526, 360, 1554, 418)); wire([(1540, 350), (1540, 365)]); resistor_v(1540, 365, 410); part_close()
gnd(1540, 410)
T(1540, 452, "R14 100k", cls="val", anchor="middle")
part_open("r15", (1552, 335, 1605, 365)); resistor_h(1555, 1600, 350); part_close()
wire([(1600, 350), (1610, 350)])
T(1578, 334, "R15 10k", cls="val", anchor="middle")
dot(1652, RY)
part_open("q6", (1560, 290, 1680, 395)); bjt(1640, 350, qid="q6", label=("Q6", "Q6"), lpos="left"); part_close()
wire([(1652, RY), (1652, 310)])
wire([(1652, 390), (1652, 420)]); dot(1652, 420)
part_open("c3", (1636, 425, 1672, 482)); cap_polar_v(1652, 420, 475); part_close()
gnd(1652, 475)
wire([(1652, 420), (1580, 420)]); dot(1600, 420)
part_open("r16", (1586, 428, 1614, 482)); wire([(1600, 420), (1600, 432)]); resistor_v(1600, 432, 475); part_close()
gnd(1600, 475)
T(1662, 520, "C3 470µF", cls="val", anchor="middle"); T(1592, 536, "R16 47k", cls="val", anchor="middle")
T(1574, 412, "HOLD", cls="node", anchor="end")
add('<text class="nodev" data-node="HOLD" x="1574" y="440" text-anchor="end"></text>')

# ---------------- M5 RGB ring ----------------
BX = [1840, 2110, 2380]
LX = [b + 160 for b in BX]
RCX = [b + 110 for b in BX]
HOPS = [1840, 1950, 2110, 2220, 2380, 2490]
dot(1760, RY)
part_open("rv3", (1740, 115, 1782, 168)); wire([(1760, RY), (1760, 125)]); pot_v(1760, 125, 162); part_close()
wire([(1760, 162), (1760, 170)])
T(1745, 140, "RV3 5k", cls="val", anchor="end"); T(1745, 157, "亮度", "bright", "small", "end")
hop_h(1760, LX[2], 170, HOPS)
T(1768, 188, "LA", cls="pin")
stage = [("G", C_G, "m4", "7", "18", "21", "24", "560"), ("B", C_B, "m2", "8", "19", "22", "25", "560"), ("R", C_R, "m5", "9", "20", "23", "26", "1k")]
for k, (col, color, tok, qn, rcn, rbn, rln, rlv) in enumerate(stage):
    bx, lx, rc = BX[k], LX[k], RCX[k]
    dot(bx, RY); dot(rc, RY)
    # base resistor(s)
    if k < 2:
        part_open("rb", (bx - 14, 225, bx + 14, 295))
        wire([(bx, RY), (bx, 230)]); resistor_v(bx, 230, 290)
        part_close()
        wire([(bx, 290), (bx, 420)])
        T(bx - 12, 255, f"R{rbn}", cls="val", anchor="end"); T(bx - 12, 272, "10k", cls="val", anchor="end")
    else:
        part_open("rb", (bx - 20, 195, bx + 20, 325))
        wire([(bx, RY), (bx, 200)]); resistor_v(bx, 200, 240); wire([(bx, 240), (bx, 265)]); pot_v(bx, 265, 320)
        part_close()
        wire([(bx, 320), (bx, 420)])
        T(bx - 18, 222, "R23 2.2k", cls="val", anchor="end"); T(bx - 18, 290, "RV2 20k", cls="val", anchor="end")
        T(bx - 18, 307, "速度", "speed", "small", "end")
    wire([(bx, 420), (bx + 20, 420)]); dot(bx, 420)
    part_open("qrgb", (bx + 15, 375, bx + 115, 465))
    bjt(bx + 50, 420, qid=f"q{qn}", label=(f"Q{qn} {col}", f"Q{qn} {col}"))
    part_close()
    wire([(bx + 62, 460), (bx + 62, 520)])
    # collector pull-up
    part_open("rc", (rc - 14, 225, rc + 14, 295))
    wire([(rc, RY), (rc, 230)]); resistor_v(rc, 230, 290)
    part_close()
    wire([(rc, 290), (rc, 360)]); dot(rc, 360)
    T(rc - 12, 255, f"R{rcn}", cls="val", anchor="end"); T(rc - 12, 272, "2.2k", cls="val", anchor="end")
    wire([(bx + 62, 380), (bx + 62, 360), (lx, 360)])
    # LED chip, resistor, switch
    if k < 2:
        dot(lx, 170)
    part_open("d4", (lx - 18, 172, lx + 34, 236)); led_v(lx, 170, 236, color, f"rgb{k}"); part_close()
    add(f'<text class="col" x="{lx+30}" y="{198}" style="fill:var(--{tok})">{col}</text>')
    part_open("r2426", (lx - 14, 240, lx + 14, 294)); wire([(lx, 236), (lx, 245)]); resistor_v(lx, 245, 290); part_close()
    T(lx + 14, 272, f"R{rln} {rlv}", cls="val")
    part_open("sw1", (lx - 10, 296, lx + 28, 346)); wire([(lx, 290), (lx, 300)]); switch_v(lx, 300, 342, col.lower()); part_close()
    T(lx + 18, 330, f"SW1-{col}", cls="val")
    wire([(lx, 342), (lx, 360)]); dot(lx, 360)
    # coupling capacitor to the next stage
    if k < 2:
        wire([(lx, 360), (lx + 40, 360), (lx + 40, 420), (lx + 48, 420)])
        part_open("crgb", (lx + 42, 400, lx + 86, 440)); cap_polar_h(lx + 48, lx + 80, 420); part_close()
        T(lx + 50, 455, f"C{4+k}", cls="val")
        wire([(lx + 80, 420), (BX[k + 1], 420)])
# ring closure: red collector -> SW1-CYCLE -> KICK -> C6 -> green base
wire([(LX[2], 360), (2600, 360)])
part_open("sw1", (2590, 356, 2628, 406)); switch_v(2600, 360, 402, "c"); part_close()
T(2618, 388, "SW1-CYCLE", cls="val")
wire([(2600, 402), (2600, 440)]); dot(2600, 440)
part_open("r27", (2636, 375, 2664, 430)); wire([(2650, RY), (2650, 380)]); resistor_v(2650, 380, 425); part_close()
wire([(2650, 425), (2650, 440), (2600, 440)])
T(2662, 405, "R27 10k", cls="val")
T(2612, 458, "KICK", cls="pin")
wire([(2600, 440), (2600, 560), (1790, 560), (1790, 420), (1798, 420)])
part_open("crgb", (1792, 400, 1836, 440)); cap_polar_h(1798, 1830, 420); part_close()
wire([(1830, 420), (1840, 420)])
T(1800, 455, "C6", cls="val")
wire([(BX[0] + 62, 520), (BX[2] + 62, 520)]); dot(BX[1] + 62, 520); dot(2037, 520); gnd(2037, 520)
T(2250, 600, "D4 是一颗共阳 RGB LED（三颗芯片共用 LA）", "D4 is one common-anode RGB LED (three chips sharing LA)", "small", "middle")

# ---------------- flows ----------------
LIGHT_TO_Q2 = [(392, 280), (410, 280), (470, 280)] + q_be(500, 280)[1:]
PT = S(392) + [(392, 170)] + q_tb(380, 210)[1:] + [(392, 250)]
flow("pt_rv", PT + [(392, 300), (360, 300), (360, 435)], weak=True)
flow("pt_q2", PT + [(392, 280)] + LIGHT_TO_Q2[1:], weak=True)
flow("r5_q2", S(512) + [(512, 240)] + q_tb(500, 280)[1:], weak=True)
flow("r5_q3", S(512) + [(512, 200), (585, 200), (585, 245), (600, 245)] + q_be(630, 245)[1:], weak=True)
Q3CE = [(642, 205)] + q_tb(630, 245)[1:]
flow("r7_q3", S(642) + Q3CE, weak=True)
flow("r8", S(642) + [(642, 195), (780, 195), (780, 520), (392, 520), (392, 280)] + LIGHT_TO_Q2[1:], weak=True)
flow("d3", S(720) + [(720, 175), (642, 175)] + Q3CE)
Q4B = S(1052) + q_eb_pnp(1040, 250)[:-1] + [(1010, 250), (990, 250), (910, 250), (910, 195)]
flow("q4b_auto", Q4B + [(880, 195), (642, 195)] + Q3CE)
flow("q4b_on", Q4B + [(940, 195), (940, 210)])
flow("r10_auto", S(990) + [(990, 250), (910, 250), (910, 195), (880, 195), (642, 195)] + Q3CE, weak=True)
flow("r10_on", S(990) + [(990, 250), (910, 250), (910, 195), (940, 195), (940, 210)], weak=True)
for X in (1110, 1170):
    flow("white", S(1052) + q_tb(1040, 250) + [(1052, 310), (X, 310), (X, 432), (X, 440), (1140, 440)] + q_tb(1128, 530))
TO_Q5 = [(990, 560), (990, 530), (1012, 530), (1098, 530)] + q_be(1128, 530)[1:]
flow("q5b_on", [(990, 470), (990, 500), (990, 530), (1012, 530), (1098, 530)] + q_be(1128, 530)[1:])
Q6E = S(1652) + q_tb(1640, 350) + [(1652, 420)]
flow("q6_hold", Q6E + [(1580, 420), (1580, 620), (990, 620)] + TO_Q5, weak=True)
flow("q6_r16", Q6E + [(1600, 420), (1600, 475)], weak=True)
flow("pir", S(1510) + [(1510, 320), (1490, 320)], weak=True)
flow("pir", [(1490, 350), (1540, 350), (1540, 410)], weak=True)
flow("pir", [(1490, 350), (1610, 350)] + q_be(1640, 350)[1:] + [(1652, 420)], weak=True)
flow("fade_q5", [(1652, 430), (1652, 420), (1580, 420), (1580, 620), (990, 620)] + TO_Q5, weak=True)
flow("fade_r16", [(1652, 430), (1652, 420), (1600, 420), (1600, 475)], weak=True)
RGB_SRC = S(1760) + [(1760, 170)]
GTAP = [(2037, 520)]
for k in range(3):
    bx, lx, rc = BX[k], LX[k], RCX[k]
    ce = [(bx + 62, 360)] + q_tb(bx + 50, 420) + [(bx + 62, 520)] + GTAP
    flow(f"led{k}", RGB_SRC + hop_pts(1760, lx, 170, HOPS)[1:] + [(lx, 360)] + ce)
    flow(f"pull{k}", S(rc) + [(rc, 360)] + ce)
    flow(f"base{k}", S(bx) + [(bx, 420)] + q_be(bx + 50, 420) + [(bx + 62, 520)] + GTAP, weak=True)
    prv = (k - 1) % 3
    pb = BX[prv]
    pce = [(pb + 62, 360)] + q_tb(pb + 50, 420) + [(pb + 62, 520)] + GTAP
    if k > 0:
        mid = [(bx, 420), (LX[prv] + 80, 420), (LX[prv] + 40, 420), (LX[prv] + 40, 360)]
    else:
        mid = [(bx, 420), (1798, 420), (1790, 420), (1790, 560), (2600, 560), (2600, 360), (LX[2], 360)]
    flow(f"rch{k}", S(bx) + mid + pce, weak=True)

# ---------------- footer ----------------
T(30, H - 46, "一条 +5V 电源线（顶上）从 USB-C 进来，所有模块都挂在上面；所有接地符号是同一个地。JP2 的第 3 脚接 +5V，用电源符号画。电流数值来自 ngspice 仿真（典型三极管模型），这块板还没有实物打样。",
  "One +5V rail (top) comes in from USB-C and every module hangs from it; every ground symbol is the same ground. JP2 pin 3 goes to +5V, drawn as a supply symbol. Currents quoted here come from ngspice simulation (typical transistor models); the board has not been built yet.", "small")
T(30, H - 24, "白灯 = 光控门 Q4 与 运动门 Q5 串联（“与”）；跳线 JP1 / JP2 可以把任意一个门改成常通。小圆弧 = 导线跨过、不相连。",
  "White lamp = light gate Q4 in series with motion gate Q5 (AND); jumpers JP1 / JP2 can force either gate on. Small arcs = a wire hopping over another without connecting.", "small")

svg_body = "\n".join(out) + "\n" + "\n".join(FL)

# =====================================================================
# page
# =====================================================================
THEME_LIGHT = """--bg:#F4F2EC; --panel:#FFFFFF; --ink:#1D1F21; --muted:#5A5F66; --rule:#D9D5CB; --wire:#26292C;
  --note:#5F646B; --hit:rgba(47,111,214,.10); --sel:rgba(47,111,214,.18); --flow:#1677E5;
  --ledoff:#FFFFFF; --pcb:#2E7D4F; --dome:#F7F7F2; --badge-on:#1C7C3C; --badge-off:#A13A3A; --alert:#C42F2F;
  --m0:#5A5F66; --m1:#A9580A; --mo:#8A6A00; --m2:#2459B8; --m4:#23803D; --m5:#C42F2F; --m6:#0B7A8A; --jcap:#2459B8;"""
THEME_DARK = """--bg:#121416; --panel:#1B1E21; --ink:#E6E8EA; --muted:#A9AFB5; --rule:#30353A; --wire:#D6DADE;
  --note:#AEB3BA; --hit:rgba(134,180,240,.10); --sel:rgba(134,180,240,.22); --ledoff:#1B1E21; --flow:#4DA6FF;
  --pcb:#2E6B49; --dome:#DADAD2; --badge-on:#5FD08A; --badge-off:#F59A9A; --alert:#FF8A8A;
  --m0:#A9AFB5; --m1:#F0A24F; --mo:#E8C547; --m2:#8AB2F5; --m4:#6AD58A; --m5:#FF8A8A; --m6:#5FD3E4; --jcap:#8AB2F5; color-scheme:dark;"""

SVG_CSS = r"""
.w{fill:none;stroke:var(--wire);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.w.thin{stroke-width:1.4} .w.thick{stroke-width:3} .nofill{fill:none}
.fill{fill:var(--wire)} .dot{fill:var(--wire)}
.pin-o{fill:var(--panel);stroke:var(--wire);stroke-width:1.6}
.pad{fill:var(--panel);stroke:var(--wire);stroke-width:1.8}
.jcap{fill:var(--jcap);fill-opacity:.22;stroke:var(--jcap);stroke-width:2;display:none}
.jcap.show{display:inline}
.lev.open{display:none} .lev.closed{display:inline}
.lev.hide{display:none} .lev.show{display:inline}
.body{fill:none;stroke:var(--wire);stroke-width:1.6}
.box{fill:var(--bg);stroke:var(--wire);stroke-width:1.6}
.zone{fill:var(--m);fill-opacity:.06;stroke:var(--m);stroke-opacity:.35;stroke-width:1.2}
.ztag{fill:var(--m);font-size:15px;font-weight:700}
.t,.lbl{fill:var(--ink);font-size:13px} .lbl{font-weight:600}
.val{fill:var(--ink);font-size:12.5px}
.pin{fill:var(--muted);font-size:11.5px}
.rail{fill:var(--ink);font-size:13px;font-weight:700}
.node{fill:var(--alert);font-size:13.5px;font-weight:700}
.node2{fill:var(--alert);font-size:12.5px;font-weight:700}
.nodev{fill:var(--muted);font-size:12px}
.small{fill:var(--muted);font-size:12.5px}
.plus{fill:var(--alert);font-size:13px;font-weight:700}
.col{font-size:14px;font-weight:700}
.pcb{fill:var(--pcb);opacity:.25;stroke:var(--pcb);stroke-width:1.5}
.dome{fill:var(--dome);stroke:var(--wire);stroke-width:1.2}
.badge{font-size:12px;font-weight:700}
.badge.on{fill:var(--badge-on)} .badge.off{fill:var(--badge-off)}
.ledbody{fill:var(--ledoff);stroke:var(--wire);stroke-width:1.6;transition:fill .25s}
.ledbody.on{fill:var(--c)}
.halo{fill:var(--c);opacity:0;transition:opacity .25s}
.halo.on{opacity:.35}
.halo.fade,.ledbody.fade{transition:opacity 3.5s linear, fill 3.5s linear}
.flow{fill:none;stroke:var(--flow);stroke-width:5.5;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:0.1 13;
  opacity:0;pointer-events:none;transition:opacity .35s}
.flow.on{opacity:.95;animation:flow .75s linear infinite}
.flow.weak{stroke-width:3.4;stroke-dasharray:0.1 25}
.flow.weak.on{opacity:.8;animation:flowweak 2.4s linear infinite}
.flow.on.fadeout{transition:opacity 3.5s linear;opacity:0}
@keyframes flow{to{stroke-dashoffset:-26.2}}
@keyframes flowweak{to{stroke-dashoffset:-25.1}}
.part{cursor:pointer;outline:none}
.part .hit{fill:transparent}
.part:hover .hit,.part:focus-visible .hit{fill:var(--hit)}
.part.sel .hit{fill:var(--sel)}
"""

PAGE_CSS = """
:root{""" + THEME_LIGHT + """}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){""" + THEME_DARK + """} }
:root[data-theme="dark"]{""" + THEME_DARK + """}
.lang-zh .en, .lang-en .zh{display:none}
.lang-en body{font-family:"Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,"Microsoft YaHei",sans-serif}
.noflow .flow{display:none}
@media (prefers-reduced-motion: reduce){ .flow.on, .flow.weak.on{animation:none} }
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei","PingFang SC","Noto Sans SC",system-ui,sans-serif;line-height:1.6}
header,.bar,.wrap,footer{max-width:1800px;margin:0 auto;padding-left:16px;padding-right:16px}
header{padding-top:20px;padding-bottom:4px}
.toprow{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:8px 16px}
h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--muted);font-size:14px;margin:0;max-width:1150px}
.bar{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;padding-top:10px;padding-bottom:10px;font-size:14px;position:sticky;top:0;background:var(--bg);z-index:4}
.grp{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.seg{display:inline-flex;border:1px solid var(--rule);border-radius:8px;overflow:hidden;background:var(--panel)}
.seg button{border:0;background:transparent;color:var(--ink);padding:6px 11px;font:inherit;cursor:pointer}
.seg button[aria-pressed="true"]{background:var(--ink);color:var(--bg)}
.legend{font-size:13px;color:var(--muted);display:flex;align-items:center;gap:6px}
.legend i{flex:none;display:inline-block;width:27px;height:6px;background:radial-gradient(circle,var(--flow) 2.6px,transparent 3px) 0 0/9px 6px repeat-x}
h2{font-size:18px;margin:14px 0 8px}
.fig{background:var(--panel);border:1px solid var(--rule);border-radius:12px;overflow:auto}
.fig svg{display:block;width:100%;min-width:2300px;height:auto}
.hint{font-size:13px;color:var(--muted);margin:6px 0 0}
aside{position:fixed;right:16px;bottom:16px;width:min(380px,calc(100vw - 32px));max-height:min(62vh,600px);overflow:auto;
  background:var(--panel);border:1px solid var(--rule);border-radius:12px;padding:12px 16px;font-size:14px;
  box-shadow:0 10px 30px rgba(0,0,0,.22);z-index:5}
aside .top{display:flex;justify-content:space-between;align-items:center;gap:8px}
aside button{border:1px solid var(--rule);background:var(--bg);color:var(--ink);border-radius:8px;padding:2px 10px;font:inherit;font-size:13px;cursor:pointer}
aside.min{width:auto;max-height:none}
aside.min .pbody{display:none}
aside h3{font-size:16px;margin:8px 0 4px}
aside dt{font-weight:700;margin-top:6px}
aside dd{margin:2px 0 0}
#state{margin:6px 0 6px;padding-bottom:8px;border-bottom:1px solid var(--rule)}
#state ul{padding-left:18px;margin:4px 0 0}
#state li{margin:2px 0}
footer{padding-top:10px;padding-bottom:140px;font-size:13px;color:var(--muted)}
footer a{color:inherit}
""" + SVG_CSS

UI = {
    "title": ("小夜灯 v2 PCB · 合成总图：所有模块接在同一条电源线上", "Night Lamp v2 PCB · Combined schematic: every module on one supply rail"),
    "intro": ("UC Berkeley Physics 111A 小夜灯（Michael An 和 Jason Lei 的期末项目）同原理的 PCB 版本：USB-C 5 V 供电，全部用分立三极管。白灯改成“天暗且有人动”才亮，加了迟滞和渐灭，RGB 环形振荡加了独立的集电极上拉。电路按 KiCad 设计文件画；电流来自 ngspice 仿真，板子还没有实物打样。点任何元件看说明；用下面的开关看电流怎么走。",
              "A PCB version of the UC Berkeley Physics 111A night lamp (Michael An and Jason Lei's final project), on the same principles: USB-C 5 V, discrete transistors only. The white lamp now needs darkness AND motion, with hysteresis and a fade-out, and the RGB ring oscillator gets its own collector pull-ups. Drawn from the KiCad design; currents come from ngspice simulation, and the board hasn't been built yet. Click any part for details; use the switches below to watch the current."),
    "light": ("环境光", "Ambient light"), "bright": ("亮", "Bright"), "dark": ("暗", "Dark"),
    "motion": ("有人移动", "Motion"), "none": ("没有", "None"), "yes": ("有", "Yes"),
    "jp1": ("JP1 光控", "JP1 light"), "jp2": ("JP2 运动", "JP2 motion"), "auto": ("AUTO", "AUTO"), "on_": ("ON", "ON"),
    "sw": ("SW1", "SW1"),
    "rgb": ("RGB 动画", "RGB animation"), "play": ("播放", "Play"), "pause": ("暂停", "Pause"),
    "flow": ("电流动画", "Current flow"), "on": ("开", "On"), "off": ("关", "Off"),
    "legend": ("蓝点 = 电流（常规电流方向：从 + 流向地）；稀疏的蓝点 = 很小的电流。",
               "Blue dots = current (conventional direction, + to ground); sparse dots = a small current."),
    "h": ("二、合成总图：所有模块接在同一条电源线上", "Combined schematic: every module on one supply rail"),
    "hint": ("图很宽，可以左右滑动。", "The drawing is wide; scroll sideways."),
    "state": ("现在的状态", "Current state"), "role": ("在这个电路里干什么", "What it does here"), "note": ("补充", "More"),
    "foot": ("源文件和 PNG 图：", "Source and PNG images: "),
}


def ui(k):
    zh, en = UI[k]
    return f'<span class="zh">{esc(zh)}</span><span class="en">{esc(en)}</span>'


def seg(key, opts):
    b = "".join(f'<button data-k="{key}" data-v="{v}" aria-pressed="{"true" if d else "false"}">{ui(lbl)}</button>' for v, lbl, d in opts)
    return f'<span class="seg">{b}</span>'


SWBTN = "".join(f'<button data-k="sw" data-v="{c}" aria-pressed="true">{lbl}</button>' for c, lbl in (("g", "G"), ("b", "B"), ("r", "R"), ("c", "CYCLE")))

JS = r"""
const PARTS = __PARTS__;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const TXT = {
  on:['导通','on'], off:['截止','off'], lit:['有光电流','lit'], nolit:['无光电流','no light'],
  pir1:['OUT 3.3 V','OUT 3.3 V'], pir0:['OUT 0 V','OUT 0 V'],
  hide:['收起','Hide'], show:['展开说明','Show details']
};
const guess = () => (navigator.language||'').toLowerCase().startsWith('zh') ? 'zh' : 'en';
let lang;
try { const s = localStorage.getItem('nlpcb-lang'); lang = (s==='zh'||s==='en') ? s : guess(); } catch(e) { lang = guess(); }
const L = a => a[lang==='zh'?0:1];
const st = {light:'dark', motion:false, jp1:'auto', jp2:'auto', sw:{g:true,b:true,r:true,c:true}, playing:true};
let step = 0, timer = null, fadeUntil = 0, fadeTimer = null, current = 'q1';
const FADE_MS = 3500, FADE_IDS = new Set(['fade_q5','fade_r16','white']);
const isFading = () => !st.motion && Date.now() < fadeUntil;
function setLED(id, on, fade){ $$(`[data-led="${id}"]`).forEach(el=>{ el.classList.toggle('fade', !!fade); el.classList.toggle('on', on); }); }
function badge(q, on, a='on', b='off'){ $$(`[data-q="${q}"]`).forEach(el=>{ el.textContent = L(TXT[on?a:b]); el.classList.toggle('on',on); el.classList.toggle('off',!on); }); }
function node(n, s){ $$(`[data-node="${n}"]`).forEach(el=> el.textContent = s); }
function derive(){
  const bright = st.light==='bright', fading = isFading();
  const q4 = st.jp1==='on' || !bright;
  const hold = st.motion || fading;
  const q5 = st.jp2==='on' || hold;
  const cyc = st.sw.c;
  const dark = cyc ? step % 3 : -1;
  const stageOn = [0,1,2].map(i => i !== dark);
  return {bright, fading, q4, hold, q5, cyc, dark, stageOn};
}
function activeNow(d){
  const a = new Set();
  if (d.bright) ['pt_rv','pt_q2','r5_q2','r8'].forEach(x=>a.add(x));
  else ['r5_q3','r7_q3','d3'].forEach(x=>a.add(x));
  if (st.jp1==='on') { a.add('q4b_on'); a.add('r10_on'); }
  else if (!d.bright) { a.add('q4b_auto'); a.add('r10_auto'); }
  if (st.jp2==='on') a.add('q5b_on');
  if (st.motion) { a.add('pir'); a.add('q6_r16'); if (st.jp2==='auto') a.add('q6_hold'); }
  if (d.q4 && (st.jp2==='on' || st.motion)) a.add('white');
  const sw = [st.sw.g, st.sw.b, st.sw.r];
  [0,1,2].forEach(i=>{
    if (d.stageOn[i]) { a.add('pull'+i); a.add('base'+i); if (sw[i]) a.add('led'+i); }
    else a.add('rch'+i);
  });
  return a;
}
function fadingNow(d){
  const f = new Set();
  if (!d.fading) return f;
  f.add('fade_r16');
  if (st.jp2==='auto') f.add('fade_q5');
  if (d.q4 && st.jp2==='auto') f.add('white');
  return f;
}
function flows(d){
  const a = activeNow(d), f = fadingNow(d);
  $$('.flow').forEach(el=>{
    const id = el.dataset.flow;
    if (f.has(id) && !a.has(id)) {
      if (!el.classList.contains('fadeout')) { el.classList.add('on'); requestAnimationFrame(()=>requestAnimationFrame(()=>el.classList.add('fadeout'))); }
      return;
    }
    el.classList.remove('fadeout');
    el.classList.toggle('on', a.has(id));
  });
}
function render(){
  const d = derive(), Z = lang==='zh';
  badge('q1', d.bright, 'lit', 'nolit'); badge('q2', d.bright); badge('q3', !d.bright);
  badge('q4', d.q4); badge('q5', d.q5); badge('q6', st.motion); badge('pir', st.motion, 'pir1', 'pir0');
  badge('q7', d.stageOn[0]); badge('q8', d.stageOn[1]); badge('q9', d.stageOn[2]);
  setLED('d3', !d.bright);
  const whiteSteady = d.q4 && (st.jp2==='on' || st.motion);
  setLED('w', whiteSteady, d.fading && d.q4 && st.jp2==='auto');
  const sw = [st.sw.g, st.sw.b, st.sw.r];
  [0,1,2].forEach(i=> setLED('rgb'+i, d.stageOn[i] && sw[i]));
  node('LIGHT', d.bright ? '≈ 0.6 V' : '≈ 0 V');
  node('BRIGHT', d.bright ? '≈ 4.9 V' : '≈ 0.1 V');
  node('HOLD', st.motion ? '≈ 2.5 V' : (d.fading ? (Z?'下降中':'falling') : '≈ 0 V'));
  $$('.jcap').forEach(el=>{ const [j, m] = el.dataset.jp.split('-'); el.classList.toggle('show', st[j]===m); });
  $$('.lev').forEach(el=>{ const c = st.sw[el.dataset.sw]; const isClosed = el.classList.contains('closed');
    el.classList.toggle('show', isClosed===c); el.classList.toggle('hide', isClosed!==c); });
  flows(d);
  const names = Z ? ['绿','蓝','红'] : ['green','blue','red'];
  const L1 = d.bright
    ? (Z ? '光控：天亮 → Q1 光电流流过 RV1 和 Q2 基极 → Q2 导通 → Q3 截止 → BRIGHT 高（R8 往 LIGHT 注入约 2 µA，形成迟滞）'
         : 'Light: bright → Q1\'s photocurrent flows through RV1 and Q2\'s base → Q2 on → Q3 off → BRIGHT high (R8 feeds about 2 µA back into LIGHT for hysteresis)')
    : (Z ? '光控：天暗 → Q2 截止 → R5、R6 的电流流进 Q3 → Q3 导通 → BRIGHT 低 → D3 指示灯亮'
         : 'Light: dark → Q2 off → current through R5 and R6 turns Q3 on → BRIGHT low → D3 indicator on');
  const L2 = st.jp1==='on'
    ? (Z ? 'JP1 = ON：Q4 的基极经 R11 直接接地 → Q4 一直导通' : 'JP1 = ON: Q4\'s base goes to ground through R11 → Q4 always on')
    : (d.bright ? (Z ? 'JP1 = AUTO：BRIGHT 高 → Q4 截止（光控门关）' : 'JP1 = AUTO: BRIGHT high → Q4 off (light gate closed)')
                : (Z ? 'JP1 = AUTO：BRIGHT 低 → Q4 的基极电流经 R11 流进 Q3 → Q4 导通（光控门开）' : 'JP1 = AUTO: BRIGHT low → Q4\'s base current flows through R11 into Q3 → Q4 on (light gate open)'));
  const L3 = st.jp2==='on'
    ? (Z ? 'JP2 = ON：+5V 经 R17 给 Q5 供基极电流 → Q5 一直导通' : 'JP2 = ON: +5V feeds Q5\'s base through R17 → Q5 always on')
    : st.motion ? (Z ? '运动：PIR 输出 3.3 V → Q6 导通 → HOLD 约 2.5 V，给 C3 充电、经 R17 推 Q5 → Q5 导通（运动门开）' : 'Motion: PIR OUT 3.3 V → Q6 on → HOLD ≈ 2.5 V charges C3 and drives Q5 through R17 → Q5 on (motion gate open)')
    : d.fading ? (Z ? '人刚走开：C3 经 R17 继续给 Q5 供电、经 R16 放电 → 白灯渐灭（时长只是示意，仿真约 3 s）' : 'Motion just ended: C3 keeps feeding Q5 through R17 and drains through R16 → the lamp fades (timing illustrative; about 3 s simulated)')
    : (Z ? '没人：HOLD 约 0 V → Q5 截止（运动门关）' : 'No motion: HOLD ≈ 0 V → Q5 off (motion gate closed)');
  const lampOn = d.q4 && d.q5;
  const L4 = lampOn ? (Z ? '白灯：Q4 和 Q5 都导通 → 电流 +5V → Q4 → R12/R13 → D1/D2 → Q5 → 地，每颗约 15.5 mA' : 'White lamp: Q4 and Q5 both on → current +5V → Q4 → R12/R13 → D1/D2 → Q5 → ground, about 15.5 mA each')
                    : (Z ? '白灯：两个门没有同时打开 → 不亮（“与”逻辑）' : 'White lamp: the two gates aren\'t both open → off (AND logic)');
  const L5 = !d.cyc
    ? (Z ? 'RGB：CYCLE 断开 → 环路断开，三级都导通，选中的颜色常亮（混色）；R27 把 C6 预充好' : 'RGB: CYCLE open → ring broken, all three stages on, the selected colors stay lit (mixing); R27 keeps C6 pre-charged')
    : (Z ? `RGB：${names[d.dark]}色那一级截止，它的基极电阻正经耦合电容充电（稀疏蓝点）；另外两级导通${st.playing?'':'（动画已暂停）'}`
         : `RGB: the ${names[d.dark]} stage is off and its base resistor is recharging it through the coupling capacitor (sparse dots); the other two are on${st.playing?'':' (animation paused)'}`);
  $('#state ul').innerHTML = [L1, L2, L3, L4, L5].map(x=>`<li>${x}</li>`).join('');
}
function setRGB(on){ st.playing = on; clearInterval(timer); if (on) timer = setInterval(()=>{ if (st.sw.c) { step++; render(); } }, 1400); }
function setLang(l){
  lang = l;
  const h = document.documentElement;
  h.lang = l==='zh' ? 'zh-CN' : 'en';
  h.classList.toggle('lang-zh', l==='zh'); h.classList.toggle('lang-en', l==='en');
  try { localStorage.setItem('nlpcb-lang', l); } catch(e) {}
  $$('[data-k="lang"]').forEach(b=>b.setAttribute('aria-pressed', String(b.dataset.v===l)));
  document.title = l==='zh' ? '小夜灯 v2 PCB 合成总图' : 'Night Lamp v2 PCB Schematic';
  render(); show(current, true);
  $('#pmin').textContent = L($('aside').classList.contains('min') ? TXT.show : TXT.hide);
}
$$('.seg button').forEach(b=>b.addEventListener('click',()=>{
  const k = b.dataset.k, v = b.dataset.v;
  if (k==='lang') return setLang(v);
  if (k==='sw') { st.sw[v] = !st.sw[v]; b.setAttribute('aria-pressed', String(st.sw[v])); return render(); }
  b.parentElement.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed', String(x===b)));
  if (k==='light') st.light = v;
  if (k==='motion') {
    const now = v==='1';
    if (st.motion && !now) { fadeUntil = Date.now() + FADE_MS; clearTimeout(fadeTimer); fadeTimer = setTimeout(render, FADE_MS + 100); }
    st.motion = now;
  }
  if (k==='jp1' || k==='jp2') st[k] = v;
  if (k==='rgb') setRGB(v==='1');
  if (k==='flow') document.documentElement.classList.toggle('noflow', v==='0');
  render();
}));
function show(id, quiet){
  const p = PARTS[id]; if (!p) return; current = id;
  $$('.part').forEach(g=>g.classList.toggle('sel', g.dataset.id===id));
  $('#pname').textContent = L(p.name);
  $('#prole').textContent = L(p.role);
  const n = L(p.note); $('#pnote').textContent = n || '—';
  if (!quiet && $('aside').classList.contains('min')) toggle();
}
function toggle(){
  const a = $('aside'), b = $('#pmin');
  a.classList.toggle('min');
  const min = a.classList.contains('min');
  b.textContent = L(min ? TXT.show : TXT.hide);
  b.setAttribute('aria-expanded', String(!min));
}
$('#pmin').addEventListener('click', toggle);
$$('.part').forEach(g=>{
  g.addEventListener('click', ()=>show(g.dataset.id));
  g.addEventListener('keydown', e=>{ if (e.key==='Enter'||e.key===' ') { e.preventDefault(); show(g.dataset.id); } });
});
if (window.innerWidth < 1500) toggle();
setRGB(true); setLang(lang);
"""

DEFS = """<defs>
<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--wire)"/></marker>
<marker id="arrs" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--wire)"/></marker>
</defs>"""

REPO = "https://github.com/antece1/night-lamp-pcb"
page = f"""<!doctype html>
<html lang="zh-CN" class="lang-zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Night Lamp v2 PCB Schematic</title>
<meta name="description" content="Interactive bilingual (Chinese/English) one-rail schematic of a discrete-transistor night lamp PCB, with animated current flow.">
<style>{PAGE_CSS}</style></head>
<body>
<header>
<div class="toprow"><h1>{ui("title")}</h1>
<span class="seg" aria-label="Language"><button data-k="lang" data-v="zh" aria-pressed="true">中文</button><button data-k="lang" data-v="en" aria-pressed="false">English</button></span></div>
<p class="sub">{ui("intro")}</p>
</header>
<div class="bar">
  <span class="grp"><span>{ui("light")}</span>{seg("light", [("bright", "bright", False), ("dark", "dark", True)])}</span>
  <span class="grp"><span>{ui("motion")}</span>{seg("motion", [("0", "none", True), ("1", "yes", False)])}</span>
  <span class="grp"><span>{ui("jp1")}</span>{seg("jp1", [("auto", "auto", True), ("on", "on_", False)])}</span>
  <span class="grp"><span>{ui("jp2")}</span>{seg("jp2", [("auto", "auto", True), ("on", "on_", False)])}</span>
  <span class="grp"><span>{ui("sw")}</span><span class="seg">{SWBTN}</span></span>
  <span class="grp"><span>{ui("rgb")}</span>{seg("rgb", [("1", "play", True), ("0", "pause", False)])}</span>
  <span class="grp"><span>{ui("flow")}</span>{seg("flow", [("1", "on", True), ("0", "off", False)])}</span>
  <span class="legend"><i></i>{ui("legend")}</span>
</div>
<div class="wrap">
<h2>{ui("h")}</h2>
<div class="fig"><svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Night Lamp v2 combined schematic">{DEFS}
{svg_body}
</svg></div>
<p class="hint">{ui("hint")}</p>
</div>
<footer>{ui("foot")}<a href="{REPO}">{REPO}</a></footer>
<aside>
<div class="top"><strong>{ui("state")}</strong><button id="pmin" aria-expanded="true">收起</button></div>
<div class="pbody">
<div id="state"><ul></ul></div>
<h3 id="pname"></h3>
<dl>
<dt>{ui("role")}</dt><dd id="prole"></dd>
<dt>{ui("note")}</dt><dd id="pnote"></dd>
</dl>
</div>
</aside>
<script>{JS.replace('__PARTS__', json.dumps(PARTS, ensure_ascii=False))}</script>
</body></html>
"""

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "index.html"), "w", encoding="utf-8") as f:
    f.write(page)
FONT = {"zh": '"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif',
        "en": '"Segoe UI","Helvetica Neue",Arial,"Microsoft YaHei",sans-serif'}
for lg, hide in (("zh", "en"), ("en", "zh")):
    title = "小夜灯 v2 PCB · 合成总图（一条 +5V 电源线）" if lg == "zh" else "Night Lamp v2 PCB · combined schematic (one +5V rail)"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>svg{{{THEME_LIGHT} font-family:{FONT[lg]}}} {SVG_CSS} .flow,.{hide}{{display:none}} .jcap[data-jp$="-auto"]{{display:inline}}</style>
{DEFS}
<rect width="{W}" height="{H}" fill="#FFFFFF"/>
<text x="{W-30}" y="26" text-anchor="end" style="fill:#5A5F66;font-size:13px">{esc(title)}</text>
{svg_body}
</svg>"""
    with open(os.path.join(here, f"schematic-{lg}.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
print("wrote index.html and 2 SVGs;", len(PARTS), "parts,", len(FL), "flow paths")
