"""Plot the matched model periods without smoothing, interpolation, or resampling."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import ticker
from matplotlib.lines import Line2D


COLORS = {"resource": "#006a9c", "rebate": "#b74717"}
STYLE = {"resource": "-", "rebate": (0, (4, 2))}
LABELS = {"resource": "Resource use", "rebate": "Full rebate"}
HOURLY = "Log percentage points"
CAPITAL = "pp of steady rural capital"
FIGURES = [
    ("labor_supply", [
        ("fee_rate_pct", "Urban work fee", "%"),
        ("rural_hours", "Rural residents' rural hours", HOURLY),
        ("urban_hours", "Rural residents' urban hours", HOURLY),
        ("total_hours", "Total hours of rural residents", HOURLY),
    ]),
    ("labor_composition", [
        ("rural_share", "Rural share of hours", HOURLY),
        ("hour_efficiency", "Hours-weighted rural efficiency", HOURLY),
        ("effective_labor", "Effective labor at rural workplaces", HOURLY),
        ("wage_log_pp", "Gross wage at rural workplaces", HOURLY),
    ]),
    ("portfolio", [
        ("R_net", "Rural claims held by rural residents", CAPITAL),
        ("U_net", "Rural claims held by urban residents", CAPITAL),
        ("total_scale", "Scale contribution, both groups", CAPITAL),
        ("total_allocation", "Allocation contribution, both groups", CAPITAL),
    ]),
    ("production", [
        ("capital_pct", "Rural operating capital", "%"),
        ("investment_gap", "Rural investment gap", "Model units per resident"),
        ("capital_log_pp", "Capital contribution", HOURLY),
        ("labor_log_pp", "Labor contribution", HOURLY),
        ("output_pct", "Output at rural workplaces", "%"),
    ]),
]


def style():
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams.update({"font.size": 9.2, "axes.titlesize": 10.1, "axes.labelsize": 8.6,
                         "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
                         "axes.unicode_minus": False, "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#474f58",
                         "text.color": "#18222e", "axes.labelcolor": "#243647"})


def draw_panel(ax, columns, metric, through):
    key,title,unit = metric
    if key=="fee_rate_pct":
        rows = columns["resource"][:through]
        ax.plot([r["period"] for r in rows],[r[key] for r in rows],
                color="#39414a",linewidth=1.5)
        ax.axhline(20, color="#7f8793", linewidth=.8, linestyle=":")
        ax.text(.98,.11,"Common to both rules", transform=ax.transAxes, ha="right", fontsize=8)
    else:
        ax.axhline(0, color="#727b86",linewidth=.75)
        for role, records in columns.items():
            rows = records[:through]
            ax.plot([r["period"] for r in rows],[r[key] for r in rows],color=COLORS[role],
                    linestyle=STYLE[role],linewidth=1.45,solid_capstyle="round")
        if key=="capital_pct" and through==20:
            points=(7,20)
        elif key=="investment_gap" and through==20:
            points=(8,)
        else:
            points=()
        for t in points:
            row=columns["rebate"][t-1]
            ax.scatter(t,row[key],s=15,color=COLORS["rebate"],zorder=5)
    ax.set_xlim(.5,through+.5)
    ax.set_xticks([1,5,10,15,20] if through==20 else [1,20,40,60,80])
    ax.set_title(title,loc="left",pad=4)
    ax.set_ylabel(unit)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=4))
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:.4g}"))
    ax.grid(axis="y",linewidth=.45,color="#dde3e8")
    ax.set_axisbelow(True)


def draw_zoom(ax, rows, field, ticks, labels, title, unit):
    data = rows[:ticks[-1]]
    ax.axhline(0, color="#727b86", linewidth=.75)
    ax.plot([r["period"] for r in data], [r[field] for r in data],
            color=COLORS["rebate"], linestyle=STYLE["rebate"], linewidth=1.45)
    for t, label in labels.items():
        y = data[t-1][field]
        ax.scatter(t, y, color=COLORS["rebate"], s=14, zorder=4)
        locations = {7: (.54, .85, "left"), 8: (.40, .59, "left"), 20: (.98, .39, "right")}
        x, height, align = locations[t]
        ax.annotate(label, xy=(t, y), xytext=(x, height), textcoords="axes fraction",
                    ha=align, fontsize=7.5, color=COLORS["rebate"],
                    arrowprops={"arrowstyle":"-", "color":COLORS["rebate"], "linewidth":.55,
                                "shrinkA":3, "shrinkB":3})
    ax.set_xlim(.5, ticks[-1]+.5)
    ax.set_xticks(ticks)
    ax.set_title(title, loc="left", pad=4)
    ax.set_ylabel(unit)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=3))
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:.4g}"))
    ax.grid(axis="y", linewidth=.45, color="#dde3e8")
    ax.set_axisbelow(True)


def render(series, folder):
    style()
    folder.mkdir(exist_ok=True)
    columns = {role:[r for r in series if r["closure"]==role] for role in COLORS}
    handles = [Line2D([0],[0],color=COLORS[k],linestyle=STYLE[k],linewidth=1.65,label=LABELS[k])
               for k in COLORS]
    for through in (20,80):
        for i,(slug, metrics) in enumerate(FIGURES,1):
            is_production = len(metrics)==5
            fig=plt.figure(figsize=(7.55,7.18 if is_production else 3.9))
            grid=fig.add_gridspec(4 if is_production else 2,2)
            for j,metric in enumerate(metrics):
                position=grid[2,:] if is_production and j==4 else grid[j//2,j%2]
                ax=fig.add_subplot(position)
                draw_panel(ax,columns,metric,through)
            if is_production:
                ticks = [1,5,10,15,20] if through == 20 else [1,6,12,18,24]
                draw_zoom(fig.add_subplot(grid[3,0]), columns["rebate"], "capital_pct", ticks,
                          {7: "Peak, period 7", 20: "First negative, 20"}, "Rebate capital (magnified)", "%")
                draw_zoom(fig.add_subplot(grid[3,1]), columns["rebate"], "investment_gap", ticks,
                          {8: "First negative, 8"}, "Rebate investment (magnified)", "Model units per resident")
            fig.subplots_adjust(left=.14,right=.985,bottom=.085 if is_production else .105,
                                top=.91 if is_production else .86,hspace=.65,wspace=.40)
            fig.legend(handles=handles,loc="upper center",ncol=2,frameon=False,
                       bbox_to_anchor=(.5,.988),handlelength=3.0)
            fig.supxlabel("Model period",y=.015,fontsize=9.1)
            stem=folder/((f"figure_{i}_" if through==20 else f"figure_H{i}_")+slug)
            for ext in ("pdf","png"):
                fig.savefig(stem.with_suffix("."+ext),facecolor="white",dpi=330)
            plt.close(fig)
