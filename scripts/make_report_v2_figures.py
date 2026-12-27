"""
Generate publication-quality academic figures for report_ttcs2_full.tex
using ONLY authentic project data:
  - results/sim_core/simulation.vcd
  - results/sim_axi/simulation.vcd
  - report/figures/board_example.png, board_selftest.png, board_sum64.png
  - results/utilization.rpt, utilization_hierarchical.rpt, timing.rpt
Outputs saved in report/figures_v2/. No signal values or UART text are altered.
"""
from pathlib import Path
import sys
import bisect

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts/pydeps"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np
from PIL import Image, ImageOps

outdir = root / "report/figures_v2"
outdir.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def read_vcd(path: Path):
    scope = []
    names = {}
    changes = {}
    t = 0.0
    started = False
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            p = line.split()
            if line.startswith("$scope"):
                scope.append(p[2])
            elif line.startswith("$upscope"):
                scope.pop()
            elif line.startswith("$var"):
                full = ".".join(scope + [p[4]])
                names[full] = (p[3], int(p[2]))
                changes.setdefault(p[3], [])
            elif line.startswith("$enddefinitions"):
                started = True
            elif started:
                if line[0] == "#":
                    t = int(line[1:]) / 1000.0  # 1 ps -> ns
                elif line[0] in "bB":
                    v, code = p[0][1:], p[1]
                    if code in changes:
                        val = int(v, 2) if not any(c in v.lower() for c in "xz") else None
                        changes[code].append((t, val))
                elif line[0] in "01xz":
                    code = line[1:]
                    if code in changes:
                        val = int(line[0]) if line[0] in "01" else None
                        changes[code].append((t, val))
    return {name: (width, changes[code]) for name, (code, width) in names.items()}


def val_at(trace, t):
    idx = bisect.bisect_right([a for a, _ in trace], t) - 1
    return trace[idx][1] if idx >= 0 else None


def fmt_bus(v, width, mode="auto", narrow=False):
    if v is None:
        return "X"
    if mode == "dec":
        return str(v)
    if mode == "hex":
        if v == 0:
            return "0"
        if v == 0xFFFFFFFFFFFFFFFE:
            return "2^64-2" if narrow else "0xFFF..FFE"
        if v == 0xFFFFFFFF:
            return "FF..FF" if narrow else "0xFFFFFFFF"
        if width >= 32 and v <= 0xFFFF:
            return f"0x{v:X}"
        return f"0x{v:X}"
    if mode == "strb":
        return f"{v:04b}"
    if mode == "resp":
        return {0: "OKAY (00)", 2: "SLVERR (10)"}.get(v, f"{v:02b}")
    if mode == "addr":
        return f"0x{v:03X}"
    return str(v) if v < 100000 else f"0x{v:X}"


def plot_waveform(data, specs, start, end, outpath, relative_axis=False, markers=None, highlights=None, fig_w=10.5):
    """
    specs: list of (vcd_name, display_label, fmt_mode)
    markers: list of (time_ns, label_text, color, ha, dx)
    highlights: list of (t0, t1, label_text, color)
    """
    n = len(specs)
    fig_h = max(3.6, 0.56 * n + 1.35)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    span = end - start
    if highlights:
        for t0, t1, hlabel, hcolor in highlights:
            ax.axvspan(t0, t1, color=hcolor, alpha=0.11, zorder=0)
            if hlabel:
                ax.text((t0 + t1) / 2, n + 0.14, hlabel, ha="center", va="bottom",
                        fontsize=8.6, fontweight="bold", color=hcolor, zorder=7,
                        bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFF5F5" if hcolor == "#B91C1C" else "#EFF6FF", edgecolor=hcolor, lw=0.7))

    for i, (sig, label, mode) in enumerate(specs):
        y = n - 1 - i
        width, events = data[sig]
        cut = [(start, val_at(events, start))] + [(t, v) for t, v in events if start < t < end] + [(end, val_at(events, end))]
        ax.text(start - 0.015 * span, y + 0.34, label, ha="right", va="center",
                fontfamily="monospace", fontsize=9.1, fontweight="bold", color="#0F172A")
        if width == 1:
            xs = [t for t, _ in cut]
            ys = [y + 0.08 + 0.56 * (v if v is not None else 0) for _, v in cut]
            low = label.lower()
            if "clk" in low:
                color = "#1E40AF"
            elif any(k in low for k in ("ovf", "overflow", "clear", "commit")):
                color = "#B91C1C"
            else:
                color = "#0F766E"
            ax.step(xs, ys, where="post", color=color, lw=1.5, zorder=3)
            ax.fill_between(xs, y + 0.08, ys, step="post", color=color, alpha=0.07, zorder=2)
        else:
            for (a, v), (b, _) in zip(cut, cut[1:]):
                if b <= a:
                    continue
                is_err = (mode == "resp" and v == 2)
                edge = "#B91C1C" if is_err else "#1D4ED8"
                fill = "#FEE2E2" if is_err else "#EFF6FF"
                ax.add_patch(Rectangle((a, y + 0.08), b - a, 0.56, facecolor=fill, edgecolor=edge, lw=0.95, zorder=2))
                frac = (b - a) / span
                txt = fmt_bus(v, width, mode, narrow=(frac < 0.12))
                if frac >= 0.04:
                    fs = 8.4 if (len(txt) <= 8 or frac >= 0.14) else (7.3 if frac >= 0.08 else 6.6)
                    ax.text((a + b) / 2, y + 0.36, txt, ha="center", va="center",
                            fontfamily="monospace", fontsize=fs,
                            fontweight="bold" if is_err else "normal",
                            color="#991B1B" if is_err else "#0F172A", zorder=4)
        ax.axhline(y - 0.08, color="#E2E8F0", lw=0.6, zorder=1)

    if markers:
        for item in markers:
            if len(item) == 3:
                tm, mlabel, mcolor = item
                ha, dx = "center", 0.0
            else:
                tm, mlabel, mcolor, ha, dx = item
            ax.plot([tm, tm], [-0.20, n - 0.02], color=mcolor, ls="--", lw=1.1, zorder=5)
            ax.text(tm + dx, n + 0.14, mlabel, ha=ha, va="bottom",
                    fontsize=8.3, fontweight="bold", color=mcolor, zorder=7,
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor=mcolor, lw=0.75))

    ax.set_xlim(start, end)
    ax.set_ylim(-0.22, n + 0.72)
    if relative_axis:
        base_str = f"{int(round(start)):,}".replace(",", ".")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"+{int(round(x - start))}"))
        ax.set_xlabel(f"Thời gian tương đối Δt (ns), gốc t₀ = {base_str} ns", fontsize=9.5, fontweight="bold", color="#0F172A")
    else:
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(round(x)):,}".replace(",", ".")))
        ax.set_xlabel("Thời gian mô phỏng (ns)", fontsize=9.5, fontweight="bold", color="#0F172A")

    ax.set_yticks([])
    ax.tick_params(axis="x", labelsize=8.8, colors="#334155")
    ax.spines["top"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color="#CBD5E1", linestyle=":", linewidth=0.6, alpha=0.8)

    fig.subplots_adjust(left=0.19, right=0.985, top=0.93, bottom=0.14)
    fig.savefig(outpath, dpi=240)
    plt.close(fig)


# ==============================================================================
# 1. AUTHENTIC XSIM VCD WAVEFORMS
# ==============================================================================
core = read_vcd(root / "results/sim_core/simulation.vcd")

# W1: Core reset, first sample, and sequence 10, 20, 5, 8, 30
plot_waveform(
    core,
    [
        ("tb_core.clk", "clk (50 MHz)", "auto"),
        ("tb_core.resetn", "resetn", "auto"),
        ("tb_core.clear", "clear", "auto"),
        ("tb_core.sample_valid", "sample_valid", "auto"),
        ("tb_core.sample_data", "sample_data", "dec"),
        ("tb_core.mn", "min_value", "dec"),
        ("tb_core.mx", "max_value", "dec"),
        ("tb_core.s", "sum_value", "dec"),
        ("tb_core.n", "count_value", "dec"),
        ("tb_core.valid", "valid", "auto"),
    ],
    start=45, end=295,
    outpath=outdir / "wave_core_sequence.png",
    markers=[
        (60, "Nhả reset", "#334155", "center", 0),
        (110, "Mẫu đầu: 10", "#0F766E", "center", 0),
        (190, "Cập nhật MIN=5", "#1D4ED8", "center", 0),
        (270, "Cập nhật MAX=30", "#7C2D12", "center", 0),
    ],
)

# W2: Core clear priority + full-width seeded wrap (64/32-bit)
plot_waveform(
    core,
    [
        ("tb_core.clk", "clk (50 MHz)", "auto"),
        ("tb_core.clear", "clear", "auto"),
        ("tb_core.sample_valid", "sample_valid", "auto"),
        ("tb_core.sample_data", "sample_data", "hex"),
        ("tb_core.mn", "min_value", "hex"),
        ("tb_core.mx", "max_value", "hex"),
        ("tb_core.s", "sum_value[63:0]", "hex"),
        ("tb_core.n", "count_value", "hex"),
        ("tb_core.valid", "valid", "auto"),
        ("tb_core.so", "sum_overflow", "auto"),
        ("tb_core.co", "count_overflow", "auto"),
    ],
    start=56600, end=56720,
    outpath=outdir / "wave_core_full_wrap.png",
    relative_axis=True,
    markers=[
        (56630, "CLEAR ưu tiên", "#B91C1C", "center", 0),
        (56650, "Mẫu đầu 0xFFFF_FFFF", "#0F766E", "center", 0),
        (56670, "Tràn 64/32 bit", "#B91C1C", "center", 0),
        (56690, "Sau tràn: mẫu 5", "#1D4ED8", "center", 0),
    ],
)

# W3: Reduced-width core (8/12/4-bit) overflow exact transitions (sco at j=16, sso at j=17)
plot_waveform(
    core,
    [
        ("tb_core.clk", "clk (50 MHz)", "auto"),
        ("tb_core.small_valid", "small_valid", "auto"),
        ("tb_core.small_data", "small_data[7:0]", "hex"),
        ("tb_core.j", "sample_idx (j)", "dec"),
        ("tb_core.ss", "small_sum[11:0]", "hex"),
        ("tb_core.sn", "small_cnt[3:0]", "dec"),
        ("tb_core.sv", "small_valid_out", "auto"),
        ("tb_core.sco", "small_cnt_ovf", "auto"),
        ("tb_core.sso", "small_sum_ovf", "auto"),
    ],
    start=56930, end=57130,
    outpath=outdir / "wave_core_small_ovf.png",
    relative_axis=True,
    markers=[
        (57010, "j=16: COUNT tràn (15→0)", "#B91C1C", "right", -2.5),
        (57030, "j=17: SUM tràn (>0xFFF)", "#9A3412", "left", 2.5),
    ],
)

# AXI VCD
axi = read_vcd(root / "results/sim_axi/simulation.vcd")

# W4a: AXI AW-before-W + single commit + B backpressure (around 2570 ns)
plot_waveform(
    axi,
    [
        ("tb_axi.clk", "s_axi_aclk", "auto"),
        ("tb_axi.awvalid", "s_axi_awvalid", "auto"),
        ("tb_axi.awready", "s_axi_awready", "auto"),
        ("tb_axi.dut.aw_pending", "aw_pending", "auto"),
        ("tb_axi.wvalid", "s_axi_wvalid", "auto"),
        ("tb_axi.wready", "s_axi_wready", "auto"),
        ("tb_axi.dut.commit_write", "commit_write", "auto"),
        ("tb_axi.bvalid", "s_axi_bvalid", "auto"),
        ("tb_axi.bready", "s_axi_bready", "auto"),
        ("tb_axi.bresp", "s_axi_bresp", "resp"),
        ("tb_axi.dut.live_count", "live_count", "dec"),
    ],
    start=2460, end=2740,
    outpath=outdir / "wave_axi_skew_bp.png",
    relative_axis=True,
    markers=[
        (2510, "Chốt AW trước", "#0F766E", "right", -3),
        (2570, "Chốt W & commit (1 chu kỳ)", "#B91C1C", "center", 0),
    ],
    highlights=[
        (2590, 2690, "Stall B (COUNT giữ nguyên = 2)", "#1D4ED8"),
    ],
)

# W4b: AXI W-before-AW + single commit + B backpressure (around 7230 ns)
plot_waveform(
    axi,
    [
        ("tb_axi.clk", "s_axi_aclk", "auto"),
        ("tb_axi.wvalid", "s_axi_wvalid", "auto"),
        ("tb_axi.wready", "s_axi_wready", "auto"),
        ("tb_axi.dut.w_pending", "w_pending", "auto"),
        ("tb_axi.awvalid", "s_axi_awvalid", "auto"),
        ("tb_axi.awready", "s_axi_awready", "auto"),
        ("tb_axi.dut.commit_write", "commit_write", "auto"),
        ("tb_axi.bvalid", "s_axi_bvalid", "auto"),
        ("tb_axi.bready", "s_axi_bready", "auto"),
        ("tb_axi.dut.live_count", "live_count", "dec"),
    ],
    start=7120, end=7390,
    outpath=outdir / "wave_axi_w_before_aw.png",
    relative_axis=True,
    markers=[
        (7230, "Chốt AW sau & commit", "#B91C1C", "center", 0),
    ],
    highlights=[
        (7250, 7350, "Giữ BVALID khi BREADY=0", "#1D4ED8"),
    ],
)

# W5: AXI Snapshot anti-tearing carry test (1094380 .. 1095200 ns)
plot_waveform(
    axi,
    [
        ("tb_axi.clk", "s_axi_aclk", "auto"),
        ("tb_axi.dut.commit_write", "commit_write", "auto"),
        ("tb_axi.dut.awaddr", "awaddr", "addr"),
        ("tb_axi.dut.wdata", "wdata", "hex"),
        ("tb_axi.dut.live_sum", "live_sum[63:0]", "hex"),
        ("tb_axi.dut.snap_sum", "snap_sum[63:0]", "hex"),
        ("tb_axi.araddr", "s_axi_araddr", "addr"),
        ("tb_axi.rvalid", "s_axi_rvalid", "auto"),
        ("tb_axi.rdata", "s_axi_rdata", "hex"),
        ("tb_axi.dut.live_count", "live_count", "dec"),
    ],
    start=1094380, end=1095200,
    outpath=outdir / "wave_axi_snapshot_carry.png",
    relative_axis=True,
    markers=[
        (1094510, "Chụp (SUM=0xFFFFFFFF)", "#0F766E", "center", 0),
        (1094790, "Mẫu 1 → live=0x1_00000000 (snap giữ nguyên)", "#B91C1C", "center", 0),
        (1095110, "Chụp mới", "#1D4ED8", "center", 0),
    ],
)

# W6: AXI Invalid address / read-only write -> SLVERR (1092700 .. 1093120 ns)
plot_waveform(
    axi,
    [
        ("tb_axi.clk", "s_axi_aclk", "auto"),
        ("tb_axi.awaddr", "s_axi_awaddr", "addr"),
        ("tb_axi.dut.commit_write", "commit_write", "auto"),
        ("tb_axi.bvalid", "s_axi_bvalid", "auto"),
        ("tb_axi.bresp", "s_axi_bresp", "resp"),
        ("tb_axi.araddr", "s_axi_araddr", "addr"),
        ("tb_axi.rvalid", "s_axi_rvalid", "auto"),
        ("tb_axi.rresp", "s_axi_rresp", "resp"),
        ("tb_axi.rdata", "s_axi_rdata", "hex"),
    ],
    start=1092700, end=1093120,
    outpath=outdir / "wave_axi_slverr.png",
    relative_axis=True,
    markers=[
        (1092770, "Ghi địa chỉ lỗi (0x10, 0x09, 0x108)", "#B91C1C", "center", 0),
        (1092990, "Đọc địa chỉ lỗi (0x08, 0x11, 0x110)", "#9A3412", "center", 0),
    ],
)

# W7: AXI Sustained VALID=1 back-to-back handshakes (1097200 .. 1097580 ns)
plot_waveform(
    axi,
    [
        ("tb_axi.clk", "s_axi_aclk", "auto"),
        ("tb_axi.awvalid", "s_axi_awvalid", "auto"),
        ("tb_axi.awready", "s_axi_awready", "auto"),
        ("tb_axi.wvalid", "s_axi_wvalid", "auto"),
        ("tb_axi.wready", "s_axi_wready", "auto"),
        ("tb_axi.bvalid", "s_axi_bvalid", "auto"),
        ("tb_axi.bready", "s_axi_bready", "auto"),
        ("tb_axi.ac", "aw_cnt (ac)", "dec"),
        ("tb_axi.bc", "b_cnt (bc)", "dec"),
        ("tb_axi.dut.live_count", "live_count", "dec"),
    ],
    start=1097200, end=1097580,
    outpath=outdir / "wave_axi_sustained.png",
    relative_axis=True,
    highlights=[
        (1097220, 1097560, "Giữ AWVALID=WVALID=BREADY=1 liên tục (mỗi mẫu tăng đúng 1 lần)", "#1D4ED8"),
    ],
)

# ==============================================================================
# 2. CLEANLY CROPPED AUTHENTIC UART SCREENSHOTS (ZERO PIXEL MODIFICATION)
# ==============================================================================
for fname in ["board_example.png", "board_selftest.png", "board_sum64.png"]:
    src = root / "report/figures" / fname
    im = Image.open(src).convert("RGB")
    w, h = im.size
    arr = np.array(im)
    # Strictly inside the dark terminal interior (avoiding top title bar, bottom status bar, and scrollbars)
    y0, y1 = 55, h - 75
    x0, x1 = 22, w - 55
    interior = arr[y0:y1, x0:x1]
    # Terminal text is bright green/white on dark background (~rgb 18,22,28)
    mask = interior.max(axis=2) > 95
    ys = np.where(mask.any(axis=1))[0]
    xs = np.where(mask.any(axis=0))[0]
    crop_y = int(y0 + ys[-1] + 24)
    crop_x = int(x0 + xs[-1] + 36)
    # Crop from top-left keeping authentic titlebar + all text lines, removing unused dark void
    cropped = im.crop((0, 0, crop_x, crop_y))
    framed = ImageOps.expand(cropped, border=2, fill="#334155")
    framed.save(outdir / fname.replace(".png", "_crop.png"))
    print(f"Tight crop {fname}: ({w},{h}) -> ({crop_x},{crop_y})")

# ==============================================================================
# 3. AUTHENTIC VIVADO TIMING ANALYSIS CHART (fixed legend placement)
# ==============================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), gridspec_kw={"width_ratios": [1.18, 1.0]})
fig.patch.set_facecolor("white")

domains = [
    "clk_out1 (50 MHz)\nReq = 20,00 ns",
    "MDM DRCK (30 MHz)\nReq = 16,67 ns*",
    "MDM UPDATE (30 MHz)\nReq = 16,67 ns*",
]
data_delay = [8.599, 2.888, 5.240]
wns_vals = [11.233, 13.553, 10.876]
y_d = np.arange(len(domains))
ax1.barh(y_d, data_delay, height=0.48, color="#2563EB", edgecolor="#1E293B", lw=0.6, label="Trễ đường dữ liệu (Data Path Delay)")
ax1.barh(y_d, wns_vals, left=data_delay, height=0.48, color="#059669", edgecolor="#1E293B", lw=0.6, label="Biên dự trữ Setup (WNS)")
ax1.set_yticks(y_d)
ax1.set_yticklabels(domains, fontsize=8.4)
ax1.invert_yaxis()
ax1.set_xlim(0, 22.5)
ax1.set_ylim(2.7, -0.65)
ax1.set_xlabel("Thời gian (ns)   (*nửa chu kỳ 30 MHz)", fontsize=8.8, fontweight="bold")
ax1.set_title("(a) Trễ đường găng và biên dự trữ Setup (WNS)", fontsize=9.6, fontweight="bold", color="#0F172A", pad=30)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.11), ncol=2, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.6)
ax1.grid(axis="x", linestyle=":", color="#CBD5E1")
ax1.spines[["top", "right"]].set_visible(False)
for i, (dd, wn) in enumerate(zip(data_delay, wns_vals)):
    ax1.text(dd / 2, i, f"{dd:.2f} ns", ha="center", va="center", fontsize=8.0, color="white", fontweight="bold")
    ax1.text(dd + wn / 2, i, f"+{wn:.3f} ns", ha="center", va="center", fontsize=8.0, color="white", fontweight="bold")

whs_vals = [0.025, 0.081, 0.263]
whs_labels = ["clk_out1 (50 MHz)\n5.493 endpoints", "MDM DRCK (30 MHz)\n222 endpoints", "MDM UPDATE (30 MHz)\n46 endpoints"]
x_h = np.arange(len(whs_labels))
bh = ax2.bar(x_h, whs_vals, width=0.48, color=["#0F766E", "#14B8A6", "#2DD4BF"], edgecolor="#1E293B", lw=0.6)
ax2.axhline(0.0, color="#B91C1C", lw=1.0, ls="--", label="Ngưỡng vi phạm (0 ns)")
ax2.set_xticks(x_h)
ax2.set_xticklabels(whs_labels, fontsize=8.0)
ax2.set_ylim(0, 0.33)
ax2.set_ylabel("Worst Hold Slack — WHS (ns)", fontsize=9.0, fontweight="bold")
ax2.set_title("(b) Biên dự trữ Hold (WHS) theo miền xung nhịp", fontsize=9.6, fontweight="bold", color="#0F172A", pad=22)
ax2.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.0)
ax2.grid(axis="y", linestyle=":", color="#CBD5E1")
ax2.spines[["top", "right"]].set_visible(False)
for bar, val in zip(bh, whs_vals):
    ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.008, f"+{val:.3f} ns", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#0F172A")

fig.tight_layout(pad=1.2)
fig.savefig(outdir / "chart_timing.png", dpi=240)
plt.close(fig)

print("All refined report/figures_v2 assets generated successfully.")
