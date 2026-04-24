from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np
from matplotlib.colors import TwoSlopeNorm

from config import CONFIG, JPEG_OUTPUT, MERGED_OUTPUT, PDF_OUTPUT
from density import compute_density


plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def read_variable(dataset: nc.Dataset, name: str) -> np.ndarray:
    values = dataset.variables[name][:]
    if np.ma.isMaskedArray(values):
        values = values.filled(np.nan)
    return np.asarray(values, dtype=np.float32)


def compute_bathymetry(temp_4d: np.ndarray, depth_1d: np.ndarray) -> np.ndarray:
    valid = np.any(np.isfinite(temp_4d), axis=0)
    depth_3d = depth_1d[:, None, None]
    bathymetry = np.where(valid, depth_3d, -np.inf)
    bathymetry = np.max(bathymetry, axis=0)
    bathymetry[bathymetry == -np.inf] = np.nan
    return bathymetry.astype(np.float32)


def nanmean_no_warning(values: np.ndarray, axis: int | tuple[int, ...]) -> np.ndarray:
    valid_count = np.sum(np.isfinite(values), axis=axis)
    total = np.nansum(values, axis=axis)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_values = total / valid_count
    mean_values = np.where(valid_count > 0, mean_values, np.nan)
    return mean_values.astype(np.float32)


def robust_limits(values: np.ndarray, *, symmetric: bool = False) -> tuple[float, float]:
    finite_values = values[np.isfinite(values)]
    low, high = np.nanpercentile(finite_values, [2, 98])
    if symmetric:
        bound = float(max(abs(low), abs(high)))
        return -bound, bound
    if np.isclose(low, high):
        low -= 1.0
        high += 1.0
    return float(low), float(high)


def add_common_map_layers(
    ax: plt.Axes,
    lon2d: np.ndarray,
    lat2d: np.ndarray,
    land_mask: np.ndarray,
    bathymetry: np.ndarray,
) -> None:
    ax.contourf(
        lon2d,
        lat2d,
        land_mask.astype(float),
        levels=[0.5, 1.5],
        colors=["#d9d4c7"],
        alpha=1.0,
        zorder=3,
    )
    ax.contour(
        lon2d,
        lat2d,
        land_mask.astype(float),
        levels=[0.5],
        colors="#444444",
        linewidths=0.8,
        zorder=4,
    )

    finite_bathy = bathymetry[np.isfinite(bathymetry)]
    if finite_bathy.size > 0:
        contour_levels = [level for level in (200, 1000, 3000) if level <= float(np.nanmax(finite_bathy))]
        if contour_levels:
            contour = ax.contour(
                lon2d,
                lat2d,
                bathymetry,
                levels=contour_levels,
                colors="#3f5873",
                linewidths=0.8,
                alpha=0.65,
                zorder=2,
            )
            ax.clabel(contour, fmt="%d m", fontsize=7)


def add_quiver(
    ax: plt.Axes,
    lon2d: np.ndarray,
    lat2d: np.ndarray,
    u_field: np.ndarray,
    v_field: np.ndarray,
    *,
    add_key: bool = False,
):
    step = 6
    lon_sub = lon2d[::step, ::step]
    lat_sub = lat2d[::step, ::step]
    u_sub = u_field[::step, ::step]
    v_sub = v_field[::step, ::step]

    valid = np.isfinite(u_sub) & np.isfinite(v_sub)
    lon_points = lon_sub[valid]
    lat_points = lat_sub[valid]
    u_points = u_sub[valid]
    v_points = v_sub[valid]

    quiver = ax.quiver(
        lon_points,
        lat_points,
        u_points,
        v_points,
        color="#222222",
        scale=18,
        width=0.0022,
        headwidth=3.3,
        zorder=5,
    )
    if add_key:
        ax.quiverkey(quiver, 0.85, 1.04, 1.0, "1 m/s", labelpos="E", coordinates="axes")
    return quiver


def make_panel(
    ax: plt.Axes,
    lon: np.ndarray,
    lat: np.ndarray,
    field: np.ndarray,
    *,
    title: str,
    colorbar_label: str,
    cmap: str,
    u_surface: np.ndarray,
    v_surface: np.ndarray,
    land_mask: np.ndarray,
    bathymetry: np.ndarray,
    symmetric: bool = False,
    center_zero: bool = False,
    add_key: bool = False,
) -> None:
    lon2d, lat2d = np.meshgrid(lon, lat)
    vmin, vmax = robust_limits(field, symmetric=symmetric)
    norm = TwoSlopeNorm(vcenter=0.0, vmin=vmin, vmax=vmax) if center_zero else None

    image = ax.pcolormesh(
        lon2d,
        lat2d,
        field,
        shading="auto",
        cmap=cmap,
        vmin=None if center_zero else vmin,
        vmax=None if center_zero else vmax,
        norm=norm,
        zorder=1,
    )

    add_common_map_layers(ax, lon2d, lat2d, land_mask, bathymetry)
    add_quiver(ax, lon2d, lat2d, u_surface, v_surface, add_key=add_key)

    ax.set_xlim(CONFIG.west, CONFIG.east)
    ax.set_ylim(CONFIG.south, CONFIG.north)
    ax.set_xlabel("Longitude (degE)")
    ax.set_ylabel("Latitude (degN)")
    ax.set_title(title, fontsize=12, weight="bold")
    ax.grid(True, linewidth=0.35, color="#999999", alpha=0.3)

    colorbar = plt.colorbar(image, ax=ax, fraction=0.046, pad=0.03)
    colorbar.set_label(colorbar_label)


def build_figure(nc_path: Path) -> None:
    with nc.Dataset(nc_path) as dataset:
        lon = read_variable(dataset, "lon")
        lat = read_variable(dataset, "lat")
        depth = read_variable(dataset, "depth")
        zeta = read_variable(dataset, "zeta")
        temp = read_variable(dataset, "temp")
        salt = read_variable(dataset, "salt")
        u = read_variable(dataset, "u")
        v = read_variable(dataset, "v")

    bathymetry = compute_bathymetry(temp, depth)

    zeta_mean = nanmean_no_warning(zeta, axis=0)
    temp_surface = nanmean_no_warning(temp[:, 0, :, :], axis=0)
    salt_surface = nanmean_no_warning(salt[:, 0, :, :], axis=0)
    density_surface = compute_density(temp_surface, salt_surface)
    u_surface = nanmean_no_warning(u[:, 0, :, :], axis=0)
    v_surface = nanmean_no_warning(v[:, 0, :, :], axis=0)
    land_mask = ~np.isfinite(temp_surface)

    fig, axes = plt.subplots(2, 2, figsize=(14, 10), constrained_layout=True)

    make_panel(
        axes[0, 0],
        lon,
        lat,
        zeta_mean,
        title="(a) Mean Sea Surface Height",
        colorbar_label="m",
        cmap="RdBu_r",
        u_surface=u_surface,
        v_surface=v_surface,
        land_mask=land_mask,
        bathymetry=bathymetry,
        symmetric=True,
        center_zero=True,
        add_key=True,
    )
    make_panel(
        axes[0, 1],
        lon,
        lat,
        temp_surface,
        title="(b) Mean Surface Temperature",
        colorbar_label="degC",
        cmap="turbo",
        u_surface=u_surface,
        v_surface=v_surface,
        land_mask=land_mask,
        bathymetry=bathymetry,
    )
    make_panel(
        axes[1, 0],
        lon,
        lat,
        salt_surface,
        title="(c) Mean Surface Salinity",
        colorbar_label="psu",
        cmap="YlGnBu",
        u_surface=u_surface,
        v_surface=v_surface,
        land_mask=land_mask,
        bathymetry=bathymetry,
    )
    make_panel(
        axes[1, 1],
        lon,
        lat,
        density_surface,
        title="(d) Mean Surface Density",
        colorbar_label="kg/m^3",
        cmap="cividis",
        u_surface=u_surface,
        v_surface=v_surface,
        land_mask=land_mask,
        bathymetry=bathymetry,
    )

    fig.suptitle(
        f"HYCOM Surface Diagnostics for {CONFIG.region_name}\n"
        f"{CONFIG.time_summary} (4-day mean, surface currents as vectors)",
        fontsize=15,
        weight="bold",
    )

    JPEG_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(JPEG_OUTPUT, dpi=400, bbox_inches="tight")
    fig.savefig(PDF_OUTPUT, dpi=400, bbox_inches="tight")
    plt.close(fig)
    print(f"[plot] Saved {JPEG_OUTPUT.name} and {PDF_OUTPUT.name}")


def main() -> None:
    build_figure(MERGED_OUTPUT)


if __name__ == "__main__":
    main()
