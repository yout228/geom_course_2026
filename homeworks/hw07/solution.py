from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from mpl_toolkits.mplot3d import Axes3D # noqa: F401 



FIRST_EPOCH = 0
SECOND_EPOCH = 6

VMIN, VMAX = 17.0, 170.0
CAMERA = (25, -60)         
CAMERA_ALTERNATIVE = (25, 35)
CMAP = "viridis"


def find_control_points(active_frame, temperature_frame, x_m, z_m):
    active_rows = np.flatnonzero(active_frame.any(axis=1))
    if len(active_rows) == 0:
        raise ValueError("В выбранной эпохе нет активных ячеек.")
    row_ids = [active_rows[0], active_rows[len(active_rows) // 2], active_rows[-1]]
    points = []
    for label, j in zip("ABC", row_ids):
        cols = np.flatnonzero(active_frame[j])
        i = int(cols[len(cols) // 2])
        points.append({
            "label": label, "j": int(j), "i": i,
            "x": float(x_m[i]), "z": float(z_m[j]),
            "T": float(temperature_frame[j, i]),
        })
    return points


def add_points_2d(ax, points):
    for p in points:
        ax.scatter(p["x"], p["z"], s=35, edgecolor="black",
                   linewidth=0.7, zorder=5)
        ax.annotate(p["label"], (p["x"], p["z"]),
                    xytext=(5, 5), textcoords="offset points",
                    color="black", fontsize=9, weight="bold")


def add_points_3d(ax, points):
    for p in points:
        ax.scatter(p["x"], p["z"], p["T"], s=35, edgecolor="black",
                   linewidth=0.7, depthshade=False)
        ax.text(p["x"], p["z"], p["T"], f' {p["label"]}', fontsize=9)


def set_3d_geometry(ax, x_m, z_m):
    ax.set_xlim(float(x_m.min()), float(x_m.max()))
    ax.set_ylim(float(z_m.max()), float(z_m.min()))
    ax.set_zlim(VMIN, VMAX)
    ax.set_box_aspect((
        float(np.ptp(x_m)),
        float(np.ptp(z_m)),
        (VMAX - VMIN)*10
    ))
    ax.view_init(elev=CAMERA[0], azim=CAMERA[1])
    ax.set_xlabel("x, m", labelpad=5)
    ax.set_ylabel("z, m", labelpad=5)
    ax.set_zlabel("Temperature, °C", labelpad=5)


def main():
    here = Path(__file__).resolve().parent
    data_path = here / "data" / "thermal_history.npz"
    if not data_path.exists():
        raise FileNotFoundError(
            f"Не найден файл данных: {data_path}\n"
            "Положите thermal_history.npz в папку homeworks/hw07/data/."
        )

    repo_root = here.parent.parent
    figures_dir = repo_root / "figures" / "hw07"
    figures_dir.mkdir(parents=True, exist_ok=True)
    answers_path = here / "answers.md"

    with np.load(data_path, allow_pickle=False) as data:
        x_m = data["x_m"]
        z_m = data["z_m"]
        ages_ma = data["ages_ma"]
        temperature_C = data["temperature_C"]
        active = data["active"]

    expected = (len(ages_ma), len(z_m), len(x_m))
    assert temperature_C.shape == expected, (temperature_C.shape, expected)
    assert active.shape == expected, (active.shape, expected)
    assert x_m.ndim == z_m.ndim == ages_ma.ndim == 1
    assert np.all(np.diff(x_m) > 0), "x_m должен строго возрастать"
    assert np.all(np.diff(z_m) > 0), "z_m должен строго возрастать"
    assert np.all(np.diff(ages_ma) < 0), "ages_ma должен строго убывать"
    assert np.all(np.isin(np.unique(active), [0, 1])), "Маска должна быть 0/1"
    assert np.all(np.isfinite(temperature_C[active == 1]))
    assert np.all(np.isnan(temperature_C[active == 0]))

    n_epochs = len(ages_ma)
    k1, k2 = FIRST_EPOCH, SECOND_EPOCH

    X, Z = np.meshgrid(x_m, z_m, indexing="xy")
    assert X.shape == Z.shape == (len(z_m), len(x_m))
    for j, i in [(0, 0), (len(z_m) - 1, len(x_m) - 1)]:
        assert X[j, i] == x_m[i]
        assert Z[j, i] == z_m[j]

    selected = [k1, k2]
    frames = {}
    points_by_epoch = {}
    for k in selected:
        frames[k] = np.where(active[k] == 1, temperature_C[k], np.nan)
        points_by_epoch[k] = find_control_points(
            active[k] == 1, temperature_C[k], x_m, z_m
        )

    xlim = (float(x_m.min()), float(x_m.max()))
    zlim = (float(z_m.max()), float(z_m.min()))
    fig = plt.figure(figsize=(17, 10), constrained_layout=True)
    map_axes = []
    for row, k in enumerate(selected):
        T = frames[k]
        pts = points_by_epoch[k]

        ax_map = fig.add_subplot(2, 3, row * 3 + 1)
        map_axes.append(ax_map)
        mesh = ax_map.pcolormesh(
            X, Z, T, shading="nearest", cmap=CMAP,
            vmin=VMIN, vmax=VMAX
        )
        add_points_2d(ax_map, pts)
        ax_map.set_xlim(*xlim)
        ax_map.set_ylim(*zlim)
        ax_map.set_aspect("equal")
        ax_map.set_xlabel("x, m")
        ax_map.set_ylabel("z, m")
        ax_map.set_title(f"Карта — {ages_ma[k]:g} Ma")

        ax_surface = fig.add_subplot(2, 3, row * 3 + 2, projection="3d")
        surf = ax_surface.plot_surface(
            X, Z, T, cmap=CMAP, vmin=VMIN, vmax=VMAX,
            rcount=len(z_m), ccount=len(x_m),
            linewidth=0, antialiased=True
        )
        add_points_3d(ax_surface, pts)
        set_3d_geometry(ax_surface, x_m, z_m)
        ax_surface.set_title(f"Поверхность — {ages_ma[k]:g} Ma", pad=12)
        fig.colorbar(surf, ax=ax_surface, shrink=0.62, pad=0.10,
                     label="Temperature, °C")

        ax_wire = fig.add_subplot(2, 3, row * 3 + 3, projection="3d")
        ax_wire.plot_wireframe(
            X, Z, T, rstride=1, cstride=1,
            color="slategray", linewidth=0.35
        )
        set_3d_geometry(ax_wire, x_m, z_m)
        ax_wire.set_title(f"Каркас — {ages_ma[k]:g} Ma", pad=12)

    fig.colorbar(mesh, ax=map_axes,
                 shrink=0.72, pad=0.02, label="Temperature, °C")
    fig.savefig(figures_dir / "comparison.png", dpi=180)
    fig.savefig(figures_dir / "comparison.svg")
    plt.close(fig)

    k_cam = k2
    T_cam = frames[k_cam]
    fig = plt.figure(figsize=(13, 6), constrained_layout=True)
    for n, camera in enumerate([CAMERA, CAMERA_ALTERNATIVE], start=1):
        ax = fig.add_subplot(1, 2, n, projection="3d")
        s = ax.plot_surface(
            X, Z, T_cam, cmap=CMAP, vmin=VMIN, vmax=VMAX,
            rcount=len(z_m), ccount=len(x_m), linewidth=0
        )
        add_points_3d(ax, points_by_epoch[k_cam])
        set_3d_geometry(ax, x_m, z_m)
        ax.view_init(elev=camera[0], azim=camera[1])
        ax.set_title(f"elev={camera[0]}°, azim={camera[1]}°")
    fig.colorbar(s, ax=fig.axes, shrink=0.65, label="Temperature, °C")
    fig.savefig(figures_dir / "camera.png", dpi=180)
    plt.close(fig)

    T_correct = frames[k_cam]
    T_zero = np.where(active[k_cam] == 1, temperature_C[k_cam], 0.0)
    inactive_cells = np.argwhere(active[k_cam] == 0)
    if len(inactive_cells) == 0:
        raise ValueError("В выбранной эпохе нет неактивных ячеек для эксперимента.")
    j0, i0 = map(int, inactive_cells[0])

    fig = plt.figure(figsize=(13, 6), constrained_layout=True)
    for n, (T_plot, title) in enumerate([
        (T_correct, "Корректно: вне области NaN"),
        (T_zero, "Ошибочный вариант: вне области T = 0"),
    ], start=1):
        ax = fig.add_subplot(1, 2, n, projection="3d")
        s = ax.plot_surface(
            X, Z, T_plot, cmap=CMAP, vmin=0, vmax=170,
            rcount=len(z_m), ccount=len(x_m), linewidth=0
        )
        ax.set_xlim(*xlim)
        ax.set_ylim(*zlim)
        ax.set_zlim(0, 170)
        ax.set_box_aspect((float(np.ptp(x_m)), float(np.ptp(z_m)), 170*10))
        ax.view_init(elev=CAMERA[0], azim=CAMERA[1])
        ax.set_xlabel("x, m")
        ax.set_ylabel("z, m")
        ax.set_zlabel("Temperature, °C")
        ax.set_title(title)
        ax.scatter([x_m[i0]], [z_m[j0]], [0], color="red", s=28)
    fig.colorbar(s, ax=fig.axes, shrink=0.65, label="Temperature, °C")
    fig.savefig(figures_dir / "mask_error.png", dpi=180)
    plt.close(fig)

    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")

    def draw_frame(k):
        ax.clear()
        T = np.where(active[k] == 1, temperature_C[k], np.nan)
        ax.plot_surface(
            X, Z, T, cmap=CMAP, vmin=VMIN, vmax=VMAX,
            rcount=len(z_m), ccount=len(x_m), linewidth=0
        )
        ax.set_xlim(*xlim)
        ax.set_ylim(*zlim)
        ax.set_zlim(VMIN, VMAX)
        ax.set_box_aspect((
            float(np.ptp(x_m)), float(np.ptp(z_m)), (VMAX - VMIN)*10
        ))
        ax.view_init(elev=CAMERA[0], azim=CAMERA[1])
        ax.set_xlabel("x, m")
        ax.set_ylabel("z, m")
        ax.set_zlabel("Temperature, °C")
        ax.set_title(f"Thermal field — {ages_ma[k]:g} Ma")
        return []

    animation = FuncAnimation(fig, draw_frame, frames=range(n_epochs),
                              interval=500, blit=False)
    animation.save(figures_dir / "thermal_history.gif",
                   writer=PillowWriter(fps=2))
    plt.close(fig)

    def epoch_stats(k):
        vals = temperature_C[k][active[k] == 1]
        return int(vals.size), float(vals.min()), float(vals.max())

    common = (active[k1] == 1) & (active[k2] == 1)
    if not common.any():
        raise ValueError("У выбранной пары эпох нет общих активных ячеек.")
    delta = np.where(common, np.abs(temperature_C[k2] - temperature_C[k1]), -np.inf)
    jd, id_ = np.unravel_index(np.argmax(delta), delta.shape)
    t1 = float(temperature_C[k1, jd, id_])
    t2 = float(temperature_C[k2, jd, id_])


    print(f"Готово. Рисунки: {figures_dir}")


if __name__ == "__main__":
    main()
