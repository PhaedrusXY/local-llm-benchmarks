"""Build publication figures using the operator's existing local Matplotlib installation."""
from pathlib import Path
import argparse
import os
import tempfile

from analyze import CONDITIONS as CONFIGURATIONS, read_csv as csvrows

LABELS={"nvfp4-high":"Qwen NVFP4 • High", "nvfp4-off":"Qwen NVFP4 • Off",
        "iq3-xxs-high":"Qwen IQ3_XXS • High", "iq3-xxs-off":"Qwen IQ3_XXS • Off",
        "iq3-s-high":"Qwen IQ3_S • High", "iq3-s-off":"Qwen IQ3_S • Off",
        "mellum-off":"Mellum Instruct","mellum-thinking":"Mellum Thinking"}
COLORS={"reason":"#326891","final":"#cb720b","pass":"#367f64","fail":"#b2473b","neutral":"#a8b4c3"}


def figures(tables, dest):
    # Keep matplotlib cache outside the frozen benchmark installation.
    os.environ["MPLCONFIGDIR"]=str(Path(tempfile.gettempdir())/"repetition-report-matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.grid":False,"axes.labelcolor":"#152638","axes.titlecolor":"#152638",
                         "text.color":"#152638","figure.facecolor":"#ffffff"})
    dest.mkdir(parents=True,exist_ok=True)

    def save(fig,name):
        fig.savefig(dest/f"{name}.png",dpi=170,bbox_inches="tight",facecolor="white")
        plt.close(fig)

    lookup={r["condition"]:r for r in csvrows(tables/"comparison.csv")}
    ordered=[lookup[k] for k in CONFIGURATIONS]
    fig,ax=plt.subplots(figsize=(10,5.5))
    y=list(range(len(ordered)))
    n=[int(r["n"]) for r in ordered]
    reason=[int(r["reason_p_rep"])/t for r,t in zip(ordered,n)]
    finals=[(int(r["strong_raw"])-int(r["reason_p_rep"]))/t for r,t in zip(ordered,n)]
    ax.barh(y,reason,color=COLORS["reason"],height=.66,label="Reasoning field")
    ax.barh(y,finals,left=reason,color=COLORS["final"],height=.66,label="Final field only")
    for i,(r,t) in enumerate(zip(ordered,n)):
        p=int(r["strong_raw"])/t
        lo,hi=float(r["strong_raw_lo"]),float(r["strong_raw_hi"])
        ax.errorbar(p,i,xerr=[[p-lo],[hi-p]],color="#14263a",linewidth=1,capsize=3,fmt="none")
        ax.text(hi+.005,i,f'{r["strong_raw"]}/{t}',va="center",color="#14263a",fontsize=9)
    ax.set_yticks(y,[LABELS[k] for k in CONFIGURATIONS]);ax.invert_yaxis()
    ax.set_xlim(0,.271);ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xlabel("Responses flagged by the published rules")
    ax.set_title("Most raw alerts came from reasoning or Python source",loc="left",fontweight="bold")
    ax.legend(loc="upper right",frameon=False)
    ax.grid(axis="x",alpha=.2);ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig,"model-and-reasoning-alerts")

    strategies=[r for r in csvrows(tables/"simulation_summary.csv")
                if r["condition"]=="all" and r["partition"]=="all"]
    strategies.sort(key=lambda r:r["strategy"])
    names={"A":"Observed","C":"Verbatim","D":"Verbatim + P","E":"Guarded","F":"Guarded + confirmation"}
    fig,(left,right)=plt.subplots(1,2,figsize=(12,4.25),gridspec_kw={"width_ratios":[1,1.1]})
    y=list(range(len(strategies)))
    pass_counts=[int(r["eventual_pass"]) for r in strategies]
    fail_counts=[int(r["eventual_fail"]) for r in strategies]
    left.barh(y,[float(r["saved_fraction"]) for r in strategies],height=.62,color=COLORS["reason"])
    left.set_yticks(y,[names[r["strategy"]] for r in strategies]);left.invert_yaxis();left.set_xlim(0,.115)
    left.xaxis.set_major_formatter(PercentFormatter(1))
    left.set_title("Estimated tokens avoided",loc="left",fontweight="bold")
    for i,r in enumerate(strategies):
        left.text(float(r["saved_fraction"])+.002,i,f'{100*float(r["saved_fraction"]):.2f}%',va="center",fontsize=9)
    right.barh(y,pass_counts,height=.62,color=COLORS["pass"],label="Eventual pass")
    right.barh(y,fail_counts,left=pass_counts,height=.62,color=COLORS["fail"],label="Eventual failure")
    right.set_yticks(y,[] if not y else [""]*len(y));right.invert_yaxis();right.set_xlim(0,255)
    right.set_title("Responses interrupted",loc="left",fontweight="bold")
    for i,(a,b) in enumerate(zip(pass_counts,fail_counts)):
        right.text(a+b+4,i,str(a+b),va="center",fontsize=9)
    handles,labels=right.get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower right",frameon=False,ncol=2)
    fig.tight_layout(rect=(0,.08,1,1));save(fig,"early-stop-tradeoffs")

    caps=[r for r in ordered if int(r["caps"])]
    fig,ax=plt.subplots(figsize=(10,4.65))
    y=list(range(len(caps)))
    total=[int(r["caps"]) for r in caps]
    alerted=[int(r["caps_raw_flag"]) for r in caps]
    ax.barh(y,total,color="#d7e0e8",height=.65,label="Reached limit")
    ax.barh(y,alerted,color=COLORS["reason"],height=.65,label="Also fired published rule")
    ax.set_yticks(y,[LABELS[r["condition"]] for r in caps]);ax.invert_yaxis()
    ax.set_xticks(range(0,max(total)+2));ax.set_xlabel("Responses")
    ax.set_title("A token-limit stop did not always contain a repetition signal",loc="left",fontweight="bold")
    ax.legend(loc="lower right",frameon=False)
    ax.grid(axis="x",alpha=.2);ax.set_axisbelow(True)
    fig.tight_layout();save(fig,"generation-ceilings")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tables", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    figures(args.tables, args.out)
