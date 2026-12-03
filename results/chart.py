from dataclasses import dataclass
from itertools import chain
from pathlib import Path
import re

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MultipleLocator

RESULTS_DIR = Path(__file__).parent
NAME_REPLACEMENTS = {
    r"[-_]+": " ",
    r"ble": "BLE",
    r"usb": "USB",
    r"lightspeed": "Lightspeed",
    r"(?<=\d)hz": " Hz",
}


@dataclass
class Sample:
    firmware: str
    keyboard: str
    settings: str
    latency: float


def cleanup_filename(name: str):
    for pattern, replacement in NAME_REPLACEMENTS.items():
        name = re.sub(pattern, replacement, name)

    return name


def get_file_metadata(path: Path) -> tuple[str, str, str]:
    relative_path = path.relative_to(RESULTS_DIR)
    parts = relative_path.with_suffix("").parts
    if len(parts) != 3:
        raise Exception(
            f'Expected "results/firmware/keyboard/settings.csv" but got {relative_path}'
        )

    return (cleanup_filename(x) for x in parts)


def get_data():
    def read_csv(path: Path):
        firmware, keyboard, settings = get_file_metadata(path)
        data = pd.read_csv(path)["Latency (ms)"]

        return [Sample(firmware, keyboard, settings, latency) for latency in data]

    csv_files = RESULTS_DIR.rglob("*.csv")
    
    df = pd.DataFrame(chain.from_iterable(read_csv(csv) for csv in csv_files))

    grouped = df.groupby(["settings", "keyboard", "firmware"])
    df = pd.DataFrame({", ".join(col): vals["latency"] for col, vals in grouped})
    medians = df.median().sort_values()

    return df[medians.index]


def plot_latency(df, *, x_max=None):
    with sns.axes_style("whitegrid"):
        fig, ax = plt.subplots(figsize=(14, max(3, 0.39 * len(df.columns) + 1)), layout="constrained")
        sns.boxplot(ax=ax, data=df, orient="h", palette="Spectral_r")

    sns.despine(ax=ax, left=True)
    ax.set_xlabel("Key-down latency (ms)")
    ax.set_ylabel("")
    ax.set_xlim(left=0, right=x_max)
    ax.set_title("Key-down latency", loc="left")
    if x_max is not None:
        ax.xaxis.set_major_locator(MultipleLocator(5))
        ax.xaxis.set_minor_locator(MultipleLocator(1))
        ax.xaxis.grid(True, which="minor", linewidth=0.4)

    medians = df.median()
    median_axis = ax.secondary_yaxis("right")
    median_axis.set_yticks(
        ax.get_yticks(), [f"{medians[tick.get_text()]:.2f} ms" for tick in ax.get_yticklabels()]
    )
    median_axis.tick_params(length=0, pad=8)
    median_axis.spines["right"].set_visible(False)
    return fig
