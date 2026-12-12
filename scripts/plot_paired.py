"""Render paired benchmark figures from the published task table. Requires matplotlib 3.11.2."""
import argparse
import csv
from pathlib import Path
from statistics import quantiles

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
SUITES = {"humaneval": ("HumanEval", 164), "mbpp": ("MBPP", 378)}
MODELS = {"iq3": ("IQ3_XXS", "#126085", "o", "-"),
          "nvfp4": ("NVFP4", "#9D431B", "s", "--")}
CAPS = (256, 512, 1024, 2048, 4096, 8192, 16384)
INK = "#1F2B35"
MUTED = "#475561"
GRID = "#DCE2E7"

def as_bool(value):
    if value not in ("True", "False"):
        raise ValueError(f"Expected a boolean, got {value!r}")
    return value == "True"

def read_tasks(path):
    rows = {s: [] for s in SUITES}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for record in csv.DictReader(handle):
            task = record["task_id"]
            if task in seen:
                raise ValueError(f"Duplicate task {task}")
            seen.add(task)
            parsed = {}
            for key in MODELS:
                prefix = key + "_"
                parsed[key] = {
                    "tokens": int(record[prefix + "generated_tokens"]),
                    "seconds": float(record[prefix + "elapsed_s"]),
                    "base": as_bool(record[prefix + "base_pass"]),
                    "expanded": as_bool(record[prefix + "expanded_pass"]),
                }
            rows[record["suite"]].append(parsed)
    for suite, (_, expected) in SUITES.items():
        if len(rows[suite]) != expected:
            raise ValueError(f"Expected {expected} complete task pairs for {suite}")
    return rows

def style_axis(axis):
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["bottom", "left"]].set_color(GRID)
    axis.tick_params(length=3.5, color=GRID)
    axis.set_axisbelow(True)

def heading(fig, title, subtitle):
    fig.text(.085, .945, title, fontsize=17, weight="bold", va="top")
    fig.text(.085, .865, subtitle, fontsize=10.3, color=MUTED, va="top")

def save(fig, output, filename):
    fig.savefig(output / filename, dpi=145, facecolor="white",
                metadata={"Software": "Matplotlib"})
    plt.close(fig)

def budget_figure(rows, output):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.5), sharey=True)
    fig.subplots_adjust(left=.085, right=.98, top=.675, bottom=.23, wspace=.12)
    heading(fig, "Expanded-test passes by observed output budget",
            "A task counts only when its recorded answer passed and finished within the shown token allowance.")
    for axis, (suite, (name, n)) in zip(axes, SUITES.items()):
        style_axis(axis)
        for key, (label, color, marker, line) in MODELS.items():
            counts = [sum(r[key]["expanded"] and r[key]["tokens"] <= cap for r in rows[suite]) for cap in CAPS]
            axis.plot(CAPS, [c/n for c in counts], color=color, marker=marker,
                      ls=line, lw=2.25, ms=5.0, markerfacecolor=color if key=="iq3" else "white",
                      markeredgewidth=1.4, label=label)
        axis.set_xscale("log", base=2)
        axis.set_xticks(CAPS, ["256", "512", "1k", "2k", "4k", "8k", "16k"])
        axis.set_xlim(205, 20000)
        axis.set_ylim(-.02, 1.02)
        axis.set_yticks([0,.25,.50,.75,1.0])
        axis.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        axis.grid(axis="y", color=GRID, lw=.75)
        axis.set_title(f"{name}+  ·  {n} tasks", loc="left", pad=8, size=11.2, weight="bold")
        axis.set_xlabel("Generated tokens (1k = 1,024)")
    axes[0].set_ylabel("Expanded passes / all tasks")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(.077,.812),
               ncol=2, frameon=False, handlelength=3, columnspacing=2)
    fig.text(.085,.063,"All attempts stay in each denominator. Each model actually received a 16,384-token cap. "
             "Smaller-cap behavior was not tested.",size=9,color=MUTED)
    save(fig,output,"token-budget-curves.png")

def outcome_figure(rows, output):
    fig, ax = plt.subplots(figsize=(11.5,5.45))
    fig.subplots_adjust(left=.085,right=.98,top=.785,bottom=.17)
    heading(fig, "Correctness on the same tasks",
            "Counts and percentages use the entire suite in each row. Expanded success requires passing both test sets.")
    columns = [("Both pass",1.82),("IQ3 only",2.89),("NVFP4 only",3.96),("Neither",5.03),("Either passes",6.38)]
    width=.99
    ax.set_xlim(0,7.02)
    ax.set_ylim(-.25,4.77)
    ax.axis("off")
    for label, x in columns:
        ax.text(x,4.47,label,ha="center",va="center",weight="bold",size=10.3)
    ax.plot([5.72,5.72],[.04,4.28],color=GRID,lw=1)
    ax.text(0,4.47,"Suite and tests",va="center",size=10.3,weight="bold")
    row_ix=0
    for suite,(name,n) in SUITES.items():
        for field,suffix in (("base","original"),("expanded","expanded")):
            y=3.7-row_ix
            cells=[sum((r["iq3"][field],r["nvfp4"][field])==pair for r in rows[suite])
                   for pair in [(True,True),(True,False),(False,True),(False,False)]]
            cells.append(n-cells[3])
            ax.text(0,y+.10,f"{name} · {suffix}",size=10.4,weight="bold",va="center")
            ax.text(0,y-.18,f"{n} tasks",size=9.4,va="center",color=MUTED)
            for j,((_,x),k) in enumerate(zip(columns,cells)):
                share=k/n
                base=colors.to_rgb("#15617F" if j<4 else "#285E52")
                tint=[1-(1-c)*(.07+.92*share) for c in base]
                fg="#FFFFFF" if sum(w*c for w,c in zip((.2126,.7152,.0722),tint))<.53 else INK
                ax.add_patch(Rectangle((x-width/2,y-.395),width,.79,facecolor=tint,linewidth=0))
                ax.text(x,y+.10,f"{k}",ha="center",va="center",color=fg,weight="bold",size=14)
                ax.text(x,y-.19,f"{share:.1%}",ha="center",va="center",color=fg,size=9.7)
            row_ix+=1
    fig.text(.085,.075,"The first four columns partition the task IDs. “Either passes” adds the first three columns and assumes a perfect selector.",
             size=9.2,color=MUTED)
    save(fig,output,"paired-correctness.png")

def duration_figure(rows, output):
    fig,ax=plt.subplots(figsize=(11.5,5.3))
    fig.subplots_adjust(left=.205,right=.97,top=.69,bottom=.21)
    heading(fig,"Task duration from the median to the long tail",
            "Each marker shows an observed percentile of elapsed request time on the local RTX 4070.")
    style_axis(ax)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y",length=0,pad=9)
    ticks=[10,20,40,80,160,320]
    ax.set_xscale("log",base=2)
    ax.set_xticks(ticks,[str(x) for x in ticks])
    ax.set_xlim(8,305)
    ax.set_ylim(-.45,3.85)
    ax.grid(axis="x",color=GRID,lw=.8)
    y_values=[]
    names=[]
    selected=[("P50",50,"o"),("P90",90,"s"),("P99",99,"D")]
    for si,(suite,(suite_name,_)) in enumerate(SUITES.items()):
        for mi,(model,(label,color,_,_)) in enumerate(MODELS.items()):
            y=3.17-2.07*si-.78*mi
            values=quantiles([r[model]["seconds"] for r in rows[suite]],n=100,method="inclusive")
            points=[values[p-1] for _,p,_ in selected]
            ax.plot([points[0],points[-1]],[y,y],color=color,lw=2)
            for value,(_,_,marker) in zip(points,selected):
                ax.plot(value,y,marker=marker,ms=6.6,lw=0,color=color)
                ax.annotate(f"{value:.1f}",(value,y),xytext=(0,8),textcoords="offset points",
                            ha="center",size=9,color=INK)
            y_values.append(y)
            names.append(f"{suite_name}+  ·  {label}")
    ax.set_yticks(y_values,names)
    ax.set_xlabel("Elapsed request time in seconds (log scale)")
    handles=[Line2D([],[],color=INK,marker=marker,lw=0,markersize=6.5,label=label) for label,_,marker in selected]
    fig.legend(handles=handles,loc="upper left",bbox_to_anchor=(.077,.803),ncol=3,frameon=False,
               handletextpad=.2,columnspacing=1.3)
    fig.text(.085,.058,"Full-budget attempts include truncations. Timings exclude model loading, warm-up and grading. "
             "Percentiles use linear interpolation.",size=9,color=MUTED)
    save(fig,output,"task-duration-percentiles.png")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks",type=Path,default=ROOT/"results/paired-20261211/paired-tasks.csv")
    parser.add_argument("--output",type=Path,default=ROOT/"figures/paired-20261211")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    rows=read_tasks(args.tasks)
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"text.color":INK,"axes.labelcolor":INK,
                         "axes.titlecolor":INK,"xtick.color":MUTED,"ytick.color":MUTED,"axes.labelpad":8})
    budget_figure(rows,args.output)
    outcome_figure(rows,args.output)
    duration_figure(rows,args.output)

if __name__ == "__main__":
    main()
