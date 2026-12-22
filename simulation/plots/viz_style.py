"""저장소 차트의 공통 스타일. 색은 대상에 고정한다 (순위나 조건 수에 따라 바꾸지 않는다)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon

INK, MUTED, PAPER, GRID = "#172b43", "#50657b", "#f4f7fb", "#dde5ee"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"  # 계열 1, 2, 3
GOAL, BLOCK, BLOCK_EDGE = "#bfe8c9", "#c3cfdb", "#7d8fa1"
OK, BAD, TIME = "#007c72", "#cf572d", "#6d7f92"  # 목표 정지, 윗면 누름, 시간 종료
TIME_CMAP = "plasma"  # 보라 = 시작, 노랑 = 끝

INSTALLED = {font.name for font in font_manager.fontManager.ttflist}
KOREAN = [f for f in ("Noto Sans CJK KR", "Noto Sans CJK JP", "Noto Sans KR", "Malgun Gothic", "Apple SD Gothic Neo") if f in INSTALLED]

plt.rcParams.update({
    "font.family": KOREAN[:1] + ["sans-serif"],
    "axes.unicode_minus": False, "font.size": 11,
    "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "figure.facecolor": PAPER, "savefig.facecolor": PAPER, "axes.facecolor": "white",
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True,
    "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 12,
    "lines.linewidth": 2, "lines.markersize": 7,
})


def figure(rows, cols, width, height, title, subtitle, top=.80, bottom=.13, note="", **kw):
    """제목 = 그림이 말하는 내용, 부제 = 자료와 단위, 아래 = 해석할 때의 주의."""
    fig, axes = plt.subplots(rows, cols, figsize=(width, height), **kw)
    inch = 1 / height
    fig.text(.03, 1 - .24 * inch, title, fontsize=18, weight="bold", va="top")
    fig.text(.03, 1 - .66 * inch, subtitle, fontsize=11.5, color=MUTED, va="top")
    if note:
        fig.text(.03, .14 * inch, note, fontsize=10, color=MUTED, va="bottom")
    fig.subplots_adjust(left=.07, right=.97, top=top, bottom=bottom)
    return fig, axes


def bars(ax, x, values, width, color, label=None, fmt="{:.1f}"):
    drawn = ax.bar(x, values, width, color=color, label=label)
    ax.bar_label(drawn, [fmt.format(v) for v in values], padding=3, fontsize=9.5, color=INK)
    ax.margins(y=.14)
    return drawn


def time_line(ax, xy, width=1.5, alpha=.9, zorder=3):
    segments = [(xy[i], xy[i + 1]) for i in range(len(xy) - 1)]
    line = LineCollection(segments, cmap=TIME_CMAP, norm=plt.Normalize(0, 1), linewidths=width, alpha=alpha,
                          zorder=zorder, capstyle="round")
    line.set_array([i / max(len(segments) - 1, 1) for i in range(len(segments))])
    ax.add_collection(line)
    return line


def tabletop(ax, goal, block):
    """위에서 본 탁자 (m): 연두 = 목표, 회색 = 블록 추정."""
    ax.add_patch(Polygon(goal, facecolor=GOAL, edgecolor="none", zorder=1))
    ax.add_patch(Polygon(block, facecolor=BLOCK, edgecolor=BLOCK_EDGE, lw=1.2, alpha=.85, zorder=2))
    ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])


def scale_bar(ax, length=.1, label="100 mm"):
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    x, y = x1 - .06 * (x1 - x0) - length, y0 + .06 * (y1 - y0)
    ax.plot([x, x + length], [y, y], color=INK, lw=2.5, solid_capstyle="butt", zorder=9)
    ax.text(x + length / 2, y + .015 * (y1 - y0), label, ha="center", va="bottom", fontsize=9.5, zorder=9)


def time_key(fig, box=(.72, .06, .2, .022), ends=("시작", "끝")):
    ax = fig.add_axes(box)
    ax.imshow([[i / 255 for i in range(256)]], aspect="auto", cmap=TIME_CMAP)
    ax.axis("off")
    ax.text(-.03, .5, ends[0], transform=ax.transAxes, ha="right", va="center", fontsize=10, color=MUTED)
    ax.text(1.03, .5, ends[1], transform=ax.transAxes, ha="left", va="center", fontsize=10, color=MUTED)
