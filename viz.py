from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def _apply_clean_style(ax, grid_axis: str = "y"):
    """Apply minimal, publication-style axes formatting."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors="#334155", labelsize=9.5)
    ax.grid(axis=grid_axis, linestyle=":", alpha=0.45, color="#cbd5e1")
    ax.set_axisbelow(True)


def plot_headline_and_weekly_lift(
    df: pd.DataFrame,
    ci_bounds_pp: tuple[float, float],
    save_path: str | None = "figures/fig1_headline_and_weekly_lift.png",
    show: bool = True,
) -> None:
    """
    2-panel figure:
      Left:  Overall 14-day conversion rate (Control vs. Treatment) with lift & 95% Newcombe CI.
      Right: Weekly treatment lift (+/- 95% CI) across all 6 assignment weeks.
    """
    data = df.copy()
    data["assignment_date"] = pd.to_datetime(data["assignment_date"])
    data["week_start"] = data["assignment_date"].dt.to_period("W-SUN").dt.start_time

    # Overall metrics
    overall = data.groupby("variant")["is_converted"].mean() * 100
    ctrl_cvr = overall.loc["control"]
    trt_cvr = overall.loc["treatment"]
    obs_lift = trt_cvr - ctrl_cvr
    rel_lift = (obs_lift / ctrl_cvr) * 100
    ci_low, ci_high = ci_bounds_pp

    # Weekly metrics + 95% Wald CI
    wk = (
        data.groupby(["week_start", "variant"])["is_converted"]
        .agg(["count", "mean"])
        .unstack("variant")
        .sort_index()
    )
    n_c, n_t = wk[("count", "control")], wk[("count", "treatment")]
    p_c, p_t = wk[("mean", "control")], wk[("mean", "treatment")]
    wk_lift = (p_t - p_c) * 100
    wk_err = 1.96 * np.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t) * 100

    fig, axes = plt.subplots(
        1, 2, figsize=(13.4, 5.0), gridspec_kw={"width_ratios": [1, 1.38]}
    )
    fig.patch.set_facecolor("white")

    # --- Panel 1: Overall CVR ---
    ax0 = axes[0]
    _apply_clean_style(ax0, grid_axis="y")
    bars = ax0.bar(
        ["Control", "Treatment"],
        [ctrl_cvr, trt_cvr],
        color=["#64748b", "#2563eb"],
        width=0.46,
        zorder=3,
    )
    for bar in bars:
        h = bar.get_height()
        ax0.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.28,
            f"{h:.2f}%",
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=11,
            color="#0f172a",
        )

    ax0.set_ylim(0, max(ctrl_cvr, trt_cvr) * 1.28)
    ax0.set_ylabel("14-Day Conversion Rate (%)", fontsize=10, color="#1e293b", labelpad=8)
    ax0.set_title(
        f"Overall Conversion Rate\n"
        f"Lift: +{obs_lift:.2f} pp (+{rel_lift:.1f}% rel) | 95% CI: [+{ci_low:.2f}, +{ci_high:.2f}] pp",
        fontsize=10.5,
        fontweight="bold",
        color="#0f172a",
        pad=20,
    )

    # --- Panel 2: Weekly Lift Stability ---
    ax1 = axes[1]
    _apply_clean_style(ax1, grid_axis="y")
    x_pos = np.arange(len(wk_lift))
    week_labels = [f"W{i + 1}\n({dt.strftime('%b %d')})" for i, dt in enumerate(wk_lift.index)]

    ax1.axhline(0, color="#94a3b8", linestyle=":", linewidth=1.2, zorder=1)
    ax1.axhline(
        obs_lift,
        color="#0f172a",
        linestyle="--",
        linewidth=1.3,
        label=f"Global Lift (+{obs_lift:.2f} pp)",
        zorder=2,
    )
    ax1.errorbar(
        x_pos,
        wk_lift.values,
        yerr=wk_err.values,
        fmt="o-",
        color="#2563eb",
        ecolor="#60a5fa",
        elinewidth=1.8,
        capsize=4,
        linewidth=2.0,
        markersize=6.5,
        zorder=4,
        label="Weekly Lift (±95% CI)",
    )

    for x, y, err in zip(x_pos, wk_lift.values, wk_err.values):
        sign = "+" if y >= 0 else ""
        ax1.text(
            x,
            y + err + 0.12,
            f"{sign}{y:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color="#1e293b",
            fontweight="bold",
        )

    y_min = min(-0.25, (wk_lift - wk_err).min() - 0.35)
    y_max = (wk_lift + wk_err).max() + 0.65
    ax1.set_ylim(y_min, y_max)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(week_labels, fontsize=9)
    ax1.set_ylabel("Treatment Lift (percentage points)", fontsize=10, color="#1e293b", labelpad=8)
    ax1.set_title(
        "Weekly Lift Stability Across 6-Week Assignment Window",
        fontsize=10.5,
        fontweight="bold",
        color="#0f172a",
        pad=26,
    )
    ax1.legend(
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.09),
        ncol=2,
        fontsize=9,
    )

    plt.tight_layout(w_pad=2.5)
    if save_path:
        out = Path(save_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    if show:
        plt.show()
    plt.close(fig)


def plot_segment_lift_overview(
    df: pd.DataFrame,
    wald_p: float,
    save_path: str | None = "figures/fig2_segment_lift_overview.png",
    show: bool = True,
) -> None:
    """
    Horizontal forest plot showing descriptive segment lifts (+/- 95% CI) across
    Country, OS, and User History against the global treatment lift line.
    """
    data = df.copy()
    data["T"] = (data["variant"] == "treatment").astype(int)
    data["y"] = data["is_converted"].astype(int)
    data["is_existing_user_str"] = data["is_existing_user"].astype(str)

    global_lift = (
        data.loc[data["T"] == 1, "y"].mean() - data.loc[data["T"] == 0, "y"].mean()
    ) * 100

    dim_specs = [
        ("country", "Country", None),
        ("os", "OS", {"other": "Other"}),
        (
            "is_existing_user_str",
            "User History",
            {
                "1.0": "Existing User",
                "1": "Existing User",
                "0.0": "New User",
                "0": "New User",
                "Missing": "Missing History",
            },
        ),
    ]

    rows = []
    for col, group_title, label_map in dim_specs:
        order = data[col].value_counts().index.tolist()
        for val in order:
            grp = data[data[col] == val]
            c_y = grp.loc[grp["T"] == 0, "y"]
            t_y = grp.loc[grp["T"] == 1, "y"]
            pc, pt = c_y.mean(), t_y.mean()
            lift = (pt - pc) * 100
            err = 1.96 * np.sqrt(pc * (1 - pc) / len(c_y) + pt * (1 - pt) / len(t_y)) * 100
            clean_val = label_map.get(str(val), str(val)) if label_map else str(val)
            rows.append({
                "group": group_title,
                "label": f"{clean_val}  (n={len(grp):,})",
                "lift_pp": lift,
                "err_pp": err,
            })

    seg_df = pd.DataFrame(rows).iloc[::-1].reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(10.2, 6.2))
    fig.patch.set_facecolor("white")
    _apply_clean_style(ax, grid_axis="x")

    ax.axvline(0, color="#94a3b8", linestyle=":", linewidth=1.2, zorder=1, label="No Effect (0.00 pp)")
    ax.axvline(
        global_lift,
        color="#0f172a",
        linestyle="--",
        linewidth=1.4,
        zorder=2,
        label=f"Global Lift (+{global_lift:.2f} pp)",
    )

    ax.errorbar(
        seg_df["lift_pp"],
        seg_df.index,
        xerr=seg_df["err_pp"],
        fmt="o",
        color="#2563eb",
        ecolor="#60a5fa",
        elinewidth=1.8,
        capsize=4,
        markersize=6.5,
        zorder=4,
        label="Segment Lift (±95% CI)",
    )

    x_left = min(-0.6, (seg_df["lift_pp"] - seg_df["err_pp"]).min() - 0.5)
    x_right = (seg_df["lift_pp"] + seg_df["err_pp"]).max() + 1.4
    ax.set_xlim(x_left, x_right)

    # Subtle horizontal dividers between Country, OS, and User History
    for i in range(1, len(seg_df)):
        if seg_df.loc[i, "group"] != seg_df.loc[i - 1, "group"]:
            ax.axhline(i - 0.5, color="#e2e8f0", linestyle="-", linewidth=1.0, zorder=0)

    for idx, row in seg_df.iterrows():
        sign = "+" if row["lift_pp"] >= 0 else ""
        ax.text(
            row["lift_pp"] + row["err_pp"] + 0.12,
            idx,
            f"{sign}{row['lift_pp']:.2f} pp",
            va="center",
            ha="left",
            fontsize=8.5,
            color="#334155",
        )

    ax.set_yticks(seg_df.index)
    ax.set_yticklabels(seg_df["label"], fontsize=9.5, color="#1e293b")
    ax.set_xlabel("Treatment Lift (percentage points, ±95% CI)", fontsize=10, color="#1e293b", labelpad=8)
    ax.set_title(
        f"Descriptive Segment Lifts vs. Global Lift (Global HTE Joint Wald p = {wald_p:.3f})",
        fontsize=11,
        fontweight="bold",
        color="#0f172a",
        pad=28,
    )
    ax.legend(
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.07),
        ncol=3,
        fontsize=9,
    )

    plt.tight_layout()
    if save_path:
        out = Path(save_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    if show:
        plt.show()
    plt.close(fig)